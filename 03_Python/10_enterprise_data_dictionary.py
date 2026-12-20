
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 2.8: Enterprise Data Dictionary and Metadata
# ============================================================

from pathlib import Path
from collections import defaultdict
import pandas as pd
import re


# ============================================================
# 1. PROJECT DIRECTORY CONFIGURATION
# ============================================================

def find_project_root():

    possible_paths = [
        Path.cwd(),
        *Path(__file__).resolve().parents,
        Path(
            r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
        )
    ]

    for path in possible_paths:

        reference_file = (
            path / "02_Data" / "Reference"
            / "31_final_enterprise_relationship_register.csv"
        )

        if reference_file.is_file():
            return path

    raise FileNotFoundError(
        "Project root could not be located."
    )


PROJECT_ROOT = find_project_root()

RAW_DIR = PROJECT_ROOT / "02_Data" / "Raw"
REFERENCE_DIR = PROJECT_ROOT / "02_Data" / "Reference"

REFERENCE_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 65)
print("ENTERPRISE DATA DICTIONARY AND METADATA")
print("=" * 65)

print("Project root:", PROJECT_ROOT)


# ============================================================
# 2. LOAD EXISTING REFERENCE FILES
# ============================================================

mapping = pd.read_csv(
    REFERENCE_DIR
    / "10_table_process_mapping.csv"
)

relationships = pd.read_csv(
    REFERENCE_DIR
    / "31_final_enterprise_relationship_register.csv"
)

standardisation = pd.read_csv(
    REFERENCE_DIR
    / "27_key_standardisation_rules.csv"
)

mapping_lookup = (
    mapping.set_index("Table_Name")
    .to_dict("index")
)


def is_true(value):

    return str(value).strip().lower() == "true"


# ============================================================
# 3. DISCOVER ORIGINAL TABLES
# ============================================================

raw_files = {}

for file in RAW_DIR.rglob("*.csv"):

    if file.stem in raw_files:

        raise ValueError(
            f"Duplicate table filename: {file.stem}"
        )

    raw_files[file.stem] = file

if not raw_files:

    raise FileNotFoundError(
        "No original CSV files discovered."
    )

print("Raw tables discovered:", len(raw_files))
print("Relationship candidates:", len(relationships))


# ============================================================
# 4. DATA LOADING FUNCTION
# ============================================================

def read_table(file_path):

    for encoding in ["utf-8-sig", "cp1252"]:

        try:

            return pd.read_csv(
                file_path,
                dtype="string",
                keep_default_na=False,
                encoding=encoding
            )

        except UnicodeDecodeError:

            continue

    raise ValueError(
        f"Unable to read {file_path.name}"
    )


# ============================================================
# 5. CANONICAL PRIMARY KEY DEFINITIONS
# ============================================================

# These overrides follow the canonical key naming
# approach established during Stage 2.4.

primary_key_overrides = {

    "PromotionProgram": "PromotionID",

    "PurchaseRequisition": "RequisitionID",

    "PurchaseOrderLine": "POLineID",

    "PurchaseInvoiceLine": "PILineID",

    "DisbursementPayment": "DisbursementID",

    "BillOfMaterial": "BOMID",

    "BillOfMaterialLine": "BOMLineID"
}


def get_primary_key(table):

    return primary_key_overrides.get(
        table,
        f"{table}ID"
    )


# ============================================================
# 6. BUILD RELATIONSHIP LOOKUPS
# ============================================================

approved_fk = defaultdict(list)
conditional_fk = defaultdict(list)
pending_fk = defaultdict(list)

parent_relationships = defaultdict(list)
child_relationships = defaultdict(list)

relationship_dictionary = []

for _, row in relationships.iterrows():

    parent = row["Parent_Table"]
    parent_key = row["Parent_Key"]

    child = row["Child_Table"]
    foreign_key = row["Foreign_Key"]

    target = f"{parent}.{parent_key}"

    approved = is_true(
        row["Approved_For_SQL_Model"]
    )

    conditional = is_true(
        row["Conditional_Approval"]
    )

    if approved:

        approved_fk[
            (child, foreign_key)
        ].append(target)

        status = "Approved"

    elif conditional:

        conditional_fk[
            (child, foreign_key)
        ].append(target)

        status = "Conditional"

    else:

        pending_fk[
            (child, foreign_key)
        ].append(target)

        status = "Pending"

    parent_relationships[parent].append(status)

    child_relationships[child].append(status)

    relationship_dictionary.append({

        "Parent_Table": parent,

        "Parent_Key": parent_key,

        "Child_Table": child,

        "Foreign_Key": foreign_key,

        "Relationship_Status": status,

        "Observed_Cardinality_Before_Cleaning":
            row.get(
                "Observed_Cardinality",
                ""
            ),

        "Original_Match_Rate":
            row.get(
                "Match_Rate_Percentage",
                None
            ),

        "Standardised_Match_Rate":
            row.get(
                "Standardised_Match_Rate",
                None
            ),

        "Required_Transformation":
            row.get(
                "Required_Transformation",
                "None"
            ),

        "Model_Status":
            row.get(
                "Model_Status",
                ""
            ),

        "Circular_Dependency_Flag":
            row.get(
                "Circular_Dependency_Flag",
                False
            ),

        "Post_Cleaning_Validation_Required":
            approved or conditional
    })


# ============================================================
# 7. BUILD STANDARDISATION LOOKUP
# ============================================================

transformation_lookup = defaultdict(set)

for _, row in standardisation.iterrows():

    if row["Planning_Status"] != "Conditionally approved":

        continue

    if row["Parent_Changed_Rows"] > 0:

        transformation_lookup[
            (
                row["Parent_Table"],
                row["Parent_Key"]
            )
        ].add(
            "Remove integer decimal suffix"
        )

    if row["Child_Changed_Rows"] > 0:

        transformation_lookup[
            (
                row["Child_Table"],
                row["Foreign_Key"]
            )
        ].add(
            "Remove integer decimal suffix"
        )


# ============================================================
# 8. COLUMN NAME INTERPRETATION
# ============================================================

def split_column_name(name):

    name = re.sub(
        r"([A-Z]+)([A-Z][a-z])",
        r"\1 \2",
        name
    )

    name = re.sub(
        r"([a-z0-9])([A-Z])",
        r"\1 \2",
        name
    )

    return name.replace("_", " ").strip()


def describe_column(column, role):

    readable = split_column_name(column)

    if "Primary key" in role:

        return (
            f"Proposed unique record identifier: "
            f"{readable}."
        )

    if "Foreign key" in role:

        return (
            f"Reference identifier associated with "
            f"{readable}."
        )

    return (
        f"Attribute representing {readable.lower()}. "
        "Business definition requires confirmation."
    )


# ============================================================
# 9. DATA TYPE CLASSIFICATION
# ============================================================

def infer_data_type(values, column, key_role):

    populated = values.dropna()

    name = column.lower()

    if (
        key_role != "Non-key attribute"
        or re.search(
            r"(id|key|code|number|no)$",
            column,
            re.IGNORECASE
        )
    ):

        return "Identifier", "TEXT"

    if len(populated) == 0:

        return "Undetermined", "TEXT"

    # Boolean candidate

    boolean_values = {
        "true", "false",
        "yes", "no"
    }

    if set(
        populated.str.lower().unique()
    ).issubset(boolean_values):

        return "Boolean candidate", "BOOLEAN"

    # Date and timestamp candidate

    if any(
        token in name
        for token in ["date", "timestamp", "datetime"]
    ):

        parsed = pd.to_datetime(
            populated,
            errors="coerce",
            format="mixed"
        )

        if parsed.notna().all():

            has_time = populated.str.contains(
                r"\d{1,2}:\d{2}",
                regex=True
            ).any()

            if has_time:

                return "Timestamp candidate", "TIMESTAMP"

            return "Date candidate", "DATE"

        return "Date format review", "TEXT"

    # Integer candidate

    if populated.str.fullmatch(
        r"[+-]?\d+",
        na=False
    ).all():

        return "Integer candidate", "BIGINT"

    # Decimal candidate

    if populated.str.fullmatch(
        r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)"
        r"(?:[eE][+-]?\d+)?",
        na=False
    ).all():

        return "Decimal candidate", "DECIMAL"

    # Text or categorical candidate

    distinct_count = populated.nunique()

    if distinct_count <= 30:

        return "Categorical text", "TEXT"

    return "Text", "TEXT"


# ============================================================
# 10. ANALYTICAL ATTRIBUTE CLASSIFICATION
# ============================================================

def analytical_role(column, inferred_type, key_role):

    name = column.lower()

    if key_role != "Non-key attribute":

        return "Relationship and record identification"

    if inferred_type == "Identifier":

        return "Identifier or business reference"

    if any(
        token in name
        for token in [
            "amount", "revenue", "cost",
            "price", "salary", "wage",
            "payment", "balance", "tax"
        ]
    ):

        return "Potential financial measure"

    if any(
        token in name
        for token in [
            "quantity", "hours", "duration",
            "capacity", "volume", "units"
        ]
    ):

        return "Potential operational measure"

    if inferred_type in [
        "Date candidate",
        "Timestamp candidate"
    ]:

        return "Time-based analysis"

    if inferred_type == "Categorical text":

        return "Segmentation and filtering"

    return "Descriptive or supporting attribute"


# ============================================================
# 11. PROFILE TABLES AND COLUMNS
# ============================================================

table_dictionary = []
column_dictionary = []
cleaning_requirements = []
inspection_errors = []

table_schemas = {}

print("\nGenerating enterprise metadata...\n")

for number, (table, file_path) in enumerate(
    sorted(raw_files.items()),
    start=1
):

    print(
        f"[{number}/{len(raw_files)}] "
        f"Profiling {table}"
    )

    try:

        df = read_table(file_path)

        table_schemas[table] = set(df.columns)

        row_count, column_count = df.shape

        table_info = mapping_lookup.get(
            table,
            {}
        )

        process = table_info.get(
            "Business_Process",
            "Unclassified"
        )

        expected_pk = get_primary_key(table)

        pk_found = expected_pk in df.columns

        pk_valid = False

        if pk_found:

            pk = (
                df[expected_pk]
                .str.strip()
                .replace("", pd.NA)
            )

            pk_valid = (

                len(pk) > 0

                and pk.isna().sum() == 0

                and pk.is_unique
            )

        duplicate_rows = int(
            df.duplicated().sum()
        )

        table_missing_cells = 0

        # ----------------------------------------------------
        # Column-level metadata
        # ----------------------------------------------------

        for column in df.columns:

            original = df[column]

            values = (
                original.str.strip()
                .replace("", pd.NA)
            )

            populated = values.dropna()

            missing_count = int(
                values.isna().sum()
            )

            table_missing_cells += missing_count

            missing_percentage = (

                missing_count / row_count * 100

                if row_count > 0

                else 0
            )

            whitespace_count = int(

                original.ne(
                    original.str.strip()
                )

                .fillna(False)

                .sum()
            )

            distinct_count = populated.nunique()

            key = (table, column)

            key_roles = []

            if column == expected_pk:

                key_roles.append("Primary key candidate")

            if key in approved_fk:

                key_roles.append("Foreign key - approved")

            if key in conditional_fk:

                key_roles.append("Foreign key - conditional")

            if key in pending_fk:

                key_roles.append("Foreign key - pending")

            key_role = (

                " | ".join(key_roles)

                if key_roles

                else "Non-key attribute"
            )

            inferred_type, sql_type = infer_data_type(
                values,
                column,
                key_role
            )

            transformations = sorted(
                transformation_lookup.get(
                    key,
                    set()
                )
            )

            column_dictionary.append({

                "Table_Name": table,

                "Business_Process": process,

                "Column_Name": column,

                "Column_Description":
                    describe_column(
                        column,
                        key_role
                    ),

                "Description_Status":
                    "Provisional - name based",

                "Inferred_Data_Type":
                    inferred_type,

                "Proposed_SQL_Type":
                    sql_type,

                "Key_Role":
                    key_role,

                "Approved_FK_Targets":
                    " | ".join(
                        sorted(set(approved_fk[key]))
                    ),

                "Conditional_FK_Targets":
                    " | ".join(
                        sorted(set(conditional_fk[key]))
                    ),

                "Pending_FK_Targets":
                    " | ".join(
                        sorted(set(pending_fk[key]))
                    ),

                "Total_Rows":
                    row_count,

                "Missing_Count":
                    missing_count,

                "Missing_Percentage":
                    round(missing_percentage, 4),

                "Distinct_Nonblank_Values":
                    distinct_count,

                "Whitespace_Rows":
                    whitespace_count,

                "Maximum_Text_Length":
                    int(populated.str.len().max())
                    if len(populated) else 0,

                "Analytical_Role":
                    analytical_role(
                        column,
                        inferred_type,
                        key_role
                    ),

                "Required_Transformation":
                    " | ".join(transformations)
                    if transformations else "None identified",

                "Business_Definition_Confirmed":
                    False
            })

            # ------------------------------------------------
            # Missing-value assessment
            # ------------------------------------------------

            if missing_count > 0:

                if column == expected_pk:

                    priority = "Critical"

                elif key in approved_fk or key in conditional_fk:

                    priority = "High"

                elif missing_percentage >= 20:

                    priority = "High"

                else:

                    priority = "Medium"

                cleaning_requirements.append({

                    "Table_Name": table,

                    "Column_Name": column,

                    "Issue_Type":
                        "Missing or blank values",

                    "Affected_Rows":
                        missing_count,

                    "Affected_Percentage":
                        round(missing_percentage, 4),

                    "Priority":
                        priority,

                    "Recommended_Action":
                        "Assess whether missing values "
                        "are legitimate or erroneous. "
                        "Do not automatically impute or delete.",

                    "Status":
                        "Pending Stage 3"
                })

            # ------------------------------------------------
            # Whitespace assessment
            # ------------------------------------------------

            if whitespace_count > 0:

                cleaning_requirements.append({

                    "Table_Name": table,

                    "Column_Name": column,

                    "Issue_Type":
                        "Leading or trailing whitespace",

                    "Affected_Rows":
                        whitespace_count,

                    "Affected_Percentage":
                        round(
                            whitespace_count
                            / row_count * 100,
                            4
                        ) if row_count else 0,

                    "Priority":
                        "High"
                        if key_role != "Non-key attribute"
                        else "Medium",

                    "Recommended_Action":
                        "Review whitespace trimming "
                        "and validate key collisions.",

                    "Status":
                        "Pending Stage 3"
                })

            # ------------------------------------------------
            # Approved transformation requirements
            # ------------------------------------------------

            if transformations:

                changed_rows = int(

                    values.str.fullmatch(
                        r"\d+\.0+",
                        na=False
                    ).sum()
                )

                cleaning_requirements.append({

                    "Table_Name": table,

                    "Column_Name": column,

                    "Issue_Type":
                        "Identifier standardisation",

                    "Affected_Rows":
                        changed_rows,

                    "Affected_Percentage":
                        round(
                            changed_rows
                            / row_count * 100,
                            4
                        ) if row_count else 0,

                    "Priority":
                        "Critical",

                    "Recommended_Action":
                        "Remove integer decimal suffixes "
                        "while preserving leading zeros. "
                        "Revalidate all affected relationships.",

                    "Status":
                        "Pending Stage 3"
                })

            if inferred_type == "Date format review":

                cleaning_requirements.append({

                    "Table_Name": table,

                    "Column_Name": column,

                    "Issue_Type":
                        "Potential date format inconsistency",

                    "Affected_Rows":
                        None,

                    "Affected_Percentage":
                        None,

                    "Priority":
                        "Medium",

                    "Recommended_Action":
                        "Confirm source date format and "
                        "investigate unparseable values.",

                    "Status":
                        "Pending Stage 3"
                })

        # ----------------------------------------------------
        # Duplicate record assessment
        # ----------------------------------------------------

        if duplicate_rows > 0:

            cleaning_requirements.append({

                "Table_Name": table,

                "Column_Name": "ALL_COLUMNS",

                "Issue_Type":
                    "Exact duplicate records",

                "Affected_Rows":
                    duplicate_rows,

                "Affected_Percentage":
                    round(
                        duplicate_rows
                        / row_count * 100,
                        4
                    ) if row_count else 0,

                "Priority":
                    "High",

                "Recommended_Action":
                    "Confirm table grain before "
                    "removing duplicate records.",

                "Status":
                    "Pending Stage 3"
            })

        if not pk_valid:

            cleaning_requirements.append({

                "Table_Name": table,

                "Column_Name": expected_pk,

                "Issue_Type":
                    "Primary key validation required",

                "Affected_Rows":
                    None,

                "Affected_Percentage":
                    None,

                "Priority":
                    "Critical",

                "Recommended_Action":
                    "Investigate missing, duplicate or "
                    "incorrect primary key definition.",

                "Status":
                    "Pending Stage 3"
            })

        # ----------------------------------------------------
        # Table-level metadata
        # ----------------------------------------------------

        all_statuses = (

            parent_relationships[table]

            + child_relationships[table]
        )

        table_dictionary.append({

            "Table_Name":
                table,

            "Source_File":
                str(
                    file_path.relative_to(RAW_DIR)
                ),

            "Business_Process":
                process,

            "Business_Purpose":
                table_info.get(
                    "Business_Purpose",
                    "Requires business review"
                ),

            "Potential_Analytical_Use":
                table_info.get(
                    "Potential_Analytical_Use",
                    "Requires business review"
                ),

            "Record_Count":
                row_count,

            "Column_Count":
                column_count,

            "Primary_Key_Candidate":
                expected_pk,

            "Primary_Key_Found":
                pk_found,

            "Primary_Key_Valid":
                pk_valid,

            "Proposed_Table_Grain":
                f"One record per {expected_pk}"
                if pk_valid
                else "Requires confirmation",

            "Missing_Cells":
                table_missing_cells,

            "Missing_Percentage":
                round(
                    table_missing_cells
                    / (row_count * column_count)
                    * 100,
                    4
                ) if row_count * column_count else 0,

            "Exact_Duplicate_Rows":
                duplicate_rows,

            "Approved_Relationships":
                all_statuses.count("Approved"),

            "Conditional_Relationships":
                all_statuses.count("Conditional"),

            "Pending_Relationships":
                all_statuses.count("Pending"),

            "Source_Data_Modified":
                False
        })

        del df

    except Exception as error:

        inspection_errors.append({

            "Table_Name": table,

            "Error": str(error)
        })

        print(
            f"ERROR: {table}: {error}"
        )


# ============================================================
# 12. DOCUMENT UNRESOLVED RELATIONSHIPS
# ============================================================

for _, row in relationships.iterrows():

    approved = is_true(
        row["Approved_For_SQL_Model"]
    )

    conditional = is_true(
        row["Conditional_Approval"]
    )

    if approved or conditional:

        continue

    cleaning_requirements.append({

        "Table_Name":
            row["Child_Table"],

        "Column_Name":
            row["Foreign_Key"],

        "Issue_Type":
            "Unresolved relationship candidate",

        "Affected_Rows":
            row.get("Unmatched_Rows", None),

        "Affected_Percentage":
            None,

        "Priority":
            "High"
            if "collision" in str(
                row.get("Model_Status", "")
            ).lower()
            else "Medium",

        "Recommended_Action":
            f"Review relationship with "
            f"{row['Parent_Table']}."
            f"{row['Parent_Key']}. "
            "Do not enforce an unapproved foreign key.",

        "Status":
            "Pending semantic or integrity review"
    })


# ============================================================
# 13. BUSINESS METRIC CANDIDATES
# ============================================================

# These are proposed KPIs, not calculated results.
# Table and field availability will be screened.
# Exact formulas and accounting definitions will be
# established during departmental KPI development.

metric_definitions = [

    (
        "Finance",
        "Total Revenue",
        ["SalesInvoiceLine", "Account", "GLEntry"],
        "Revenue recognition and financial performance",
        ["amount", "revenue", "net", "credit"]
    ),

    (
        "Finance",
        "Operating Expenses",
        ["Account", "GLEntry"],
        "Operating cost assessment",
        ["amount", "debit", "credit", "expense"]
    ),

    (
        "Finance",
        "Budget Variance",
        ["BudgetLine", "GLEntry", "Account"],
        "Actual versus planned financial performance",
        ["amount", "budget", "debit", "credit"]
    ),

    (
        "Finance",
        "Accounts Receivable",
        ["SalesInvoice", "CashReceiptApplication"],
        "Outstanding customer balances",
        ["amount", "total", "balance", "applied"]
    ),

    (
        "Finance",
        "Debt Outstanding",
        ["DebtAgreement", "DebtScheduleLine"],
        "Debt exposure and financial obligations",
        ["principal", "balance", "amount"]
    ),

    (
        "Sales",
        "Total Sales Orders",
        ["SalesOrder"],
        "Sales activity and demand",
        ["salesorderid"]
    ),

    (
        "Sales",
        "Average Order Value",
        ["SalesOrder", "SalesOrderLine"],
        "Average customer transaction value",
        ["amount", "total", "price", "quantity"]
    ),

    (
        "Sales",
        "Customer Return Rate",
        ["SalesReturnLine", "SalesInvoiceLine"],
        "Product return performance",
        ["quantity", "qty"]
    ),

    (
        "Sales",
        "Promotion Performance",
        ["PromotionProgram", "SalesOrderLine"],
        "Promotional sales assessment",
        ["promotion", "discount", "amount"]
    ),

    (
        "Sales",
        "Price Override Frequency",
        ["PriceOverrideApproval", "SalesOrderLine"],
        "Pricing governance",
        ["override", "approval"]
    ),

    (
        "Manufacturing",
        "Production Output",
        ["ProductionCompletionLine"],
        "Manufacturing output assessment",
        ["quantity", "qty", "units"]
    ),

    (
        "Manufacturing",
        "Work Order Completion Rate",
        ["WorkOrder", "WorkOrderClose"],
        "Production execution performance",
        ["status", "workorderid", "close"]
    ),

    (
        "Manufacturing",
        "Labour Hours per Work Order",
        ["LaborTimeEntry", "WorkOrder"],
        "Production labour efficiency",
        ["hours", "minutes", "duration"]
    ),

    (
        "Manufacturing",
        "Material Consumption",
        ["MaterialIssueLine"],
        "Production material utilisation",
        ["quantity", "qty", "cost"]
    ),

    (
        "Human Resources",
        "Employee Headcount",
        ["Employee"],
        "Workforce size",
        ["employeeid", "status"]
    ),

    (
        "Human Resources",
        "Absenteeism Rate",
        ["EmployeeAbsence", "EmployeeShiftRoster"],
        "Workforce attendance performance",
        ["hours", "date", "duration"]
    ),

    (
        "Human Resources",
        "Overtime Hours",
        ["OvertimeApproval", "TimeClockEntry"],
        "Workforce utilisation",
        ["overtime", "hours"]
    ),

    (
        "Human Resources",
        "Payroll Cost",
        ["PayrollRegister", "PayrollRegisterLine"],
        "Workforce expenditure",
        ["gross", "amount", "pay", "cost"]
    ),

    (
        "Procurement",
        "Purchase Order Value",
        ["PurchaseOrderLine"],
        "Procurement expenditure commitments",
        ["amount", "quantity", "price", "cost"]
    ),

    (
        "Procurement",
        "Supplier Delivery Lead Time",
        ["PurchaseOrder", "GoodsReceipt"],
        "Supplier delivery performance",
        ["date", "receipt", "delivery"]
    ),

    (
        "Procurement",
        "Requisition Conversion Rate",
        ["PurchaseRequisition", "PurchaseOrderLine"],
        "Procurement process efficiency",
        ["requisitionid"]
    ),

    (
        "Inventory and Planning",
        "Forecast Demand",
        ["DemandForecast"],
        "Expected product demand",
        ["forecast", "quantity", "qty"]
    ),

    (
        "Inventory and Planning",
        "Material Requirements",
        ["MaterialRequirementPlan"],
        "Material planning requirements",
        ["requirement", "quantity", "qty"]
    ),

    (
        "Inventory and Planning",
        "Capacity Utilisation",
        ["RoughCutCapacityPlan"],
        "Production capacity planning",
        ["capacity", "hours", "load"]
    ),

    (
        "Inventory and Planning",
        "Supply Plan Recommendations",
        ["SupplyPlanRecommendation"],
        "Supply planning assessment",
        ["quantity", "qty", "recommendation"]
    )
]

metric_candidates = []

for (
    department,
    metric,
    required_tables,
    objective,
    keywords
) in metric_definitions:

    available_tables = [

        table

        for table in required_tables

        if table in table_schemas
    ]

    missing_tables = [

        table

        for table in required_tables

        if table not in table_schemas
    ]

    candidate_fields = []

    for table in available_tables:

        for column in sorted(
            table_schemas[table]
        ):

            if any(

                keyword in column.lower()

                for keyword in keywords
            ):

                candidate_fields.append(
                    f"{table}.{column}"
                )

    if missing_tables:

        status = "Required tables unavailable"

    elif not candidate_fields:

        status = "Required fields need investigation"

    else:

        status = "Candidate - feasibility review required"

    metric_candidates.append({

        "Department": department,

        "Metric_Name": metric,

        "Business_Objective": objective,

        "Proposed_Source_Tables":
            " | ".join(required_tables),

        "Available_Tables":
            " | ".join(available_tables),

        "Missing_Tables":
            " | ".join(missing_tables),

        "Candidate_Source_Fields":
            " | ".join(candidate_fields),

        "Feasibility_Status":
            status,

        "Formula_Status":
            "Pending KPI development",

        "Metric_Validated":
            False
    })


# ============================================================
# 14. CREATE OUTPUT DATAFRAMES
# ============================================================

tables_df = pd.DataFrame(
    table_dictionary
)

columns_df = pd.DataFrame(
    column_dictionary
)

keys_df = pd.DataFrame(
    relationship_dictionary
)

cleaning_df = pd.DataFrame(
    cleaning_requirements
)

metrics_df = pd.DataFrame(
    metric_candidates
)

errors_df = pd.DataFrame(
    inspection_errors,
    columns=["Table_Name", "Error"]
)

if tables_df.empty or columns_df.empty:

    raise ValueError(
        "Metadata generation failed. "
        "No successfully profiled tables."
    )

# Add primary-key records to the key dictionary.

primary_key_records = []

for _, row in tables_df.iterrows():

    primary_key_records.append({

        "Parent_Table":
            row["Table_Name"],

        "Parent_Key":
            row["Primary_Key_Candidate"],

        "Child_Table":
            "",

        "Foreign_Key":
            "",

        "Relationship_Status":
            "Primary key candidate",

        "Model_Status":
            "Valid candidate"
            if row["Primary_Key_Valid"]
            else "Requires review",

        "Post_Cleaning_Validation_Required":
            True
    })

keys_df = pd.concat(

    [
        pd.DataFrame(primary_key_records),
        keys_df
    ],

    ignore_index=True
)


# ============================================================
# 15. VALIDATE METADATA COMPLETENESS
# ============================================================

total_tables = len(tables_df)

total_columns = len(columns_df)

total_records = int(
    tables_df["Record_Count"].sum()
)

total_missing = int(
    tables_df["Missing_Cells"].sum()
)

total_cells = int(

    (
        tables_df["Record_Count"]
        * tables_df["Column_Count"]
    ).sum()
)

missing_rate = (

    total_missing / total_cells * 100

    if total_cells else 0
)

duplicate_rows = int(

    tables_df["Exact_Duplicate_Rows"].sum()
)

valid_primary_keys = int(

    tables_df["Primary_Key_Valid"].sum()
)

approved_count = int(

    relationships["Approved_For_SQL_Model"]
    .map(is_true)
    .sum()
)

conditional_count = int(

    relationships["Conditional_Approval"]
    .map(is_true)
    .sum()
)

pending_count = (

    len(relationships)

    - approved_count

    - conditional_count
)

duplicate_metadata = int(

    columns_df.duplicated(
        subset=["Table_Name", "Column_Name"]
    ).sum()
)

expected_inventory_match = (

    total_tables == 82

    and total_columns == 922

    and total_records == 2270230
)

metadata_complete = (

    total_tables == len(raw_files)

    and total_columns
        == tables_df["Column_Count"].sum()

    and duplicate_metadata == 0

    and len(errors_df) == 0
)


# ============================================================
# 16. EXPORT METADATA FILES
# ============================================================

outputs = {

    "33_enterprise_table_dictionary.csv":
        tables_df,

    "34_enterprise_column_dictionary.csv":
        columns_df,

    "35_key_and_relationship_dictionary.csv":
        keys_df,

    "36_data_cleaning_requirements.csv":
        cleaning_df,

    "37_business_metric_candidates.csv":
        metrics_df,

    "39_metadata_inspection_errors.csv":
        errors_df
}

for filename, data in outputs.items():

    data.to_csv(

        REFERENCE_DIR / filename,

        index=False
    )

    print(
        f"Saved: {filename}"
    )


# ============================================================
# 17. GENERATE CONSOLIDATED SUMMARY
# ============================================================

summary = f"""
ENTERPRISE DATA DICTIONARY AND METADATA
=======================================

PROJECT INFORMATION
-------------------
Project: Enterprise Business Health Intelligence

DATASET COVERAGE
----------------
Raw tables discovered: {len(raw_files)}
Tables documented: {total_tables}
Columns documented: {total_columns}
Total records: {total_records:,}
Total cells: {total_cells:,}
Missing or blank cells: {total_missing:,}
Overall missing percentage: {missing_rate:.4f}%
Exact duplicate rows: {duplicate_rows:,}

KEY AND RELATIONSHIP DOCUMENTATION
----------------------------------
Valid primary-key candidates: {valid_primary_keys}
Original relationship candidates: {len(relationships)}
Approved relationships: {approved_count}
Conditional relationships: {conditional_count}
Pending relationships: {pending_count}
Key dictionary records: {len(keys_df)}

DATA QUALITY AND CLEANING
-------------------------
Cleaning and review requirements: {len(cleaning_df)}

BUSINESS METRIC DEVELOPMENT
---------------------------
Proposed business metrics: {len(metrics_df)}
Validated business metrics: 0

METADATA VALIDATION
-------------------
Duplicate column metadata records: {duplicate_metadata}
Inspection errors: {len(errors_df)}
Original inventory totals matched: {expected_inventory_match}
Metadata coverage complete: {metadata_complete}

BUSINESS PROCESS COVERAGE
-------------------------
"""

summary += (

    tables_df.groupby("Business_Process")

    .agg(

        Tables=("Table_Name", "count"),

        Records=("Record_Count", "sum"),

        Columns=("Column_Count", "sum")
    )

    .to_string()
)

summary += """

INFERRED DATA TYPE DISTRIBUTION
-------------------------------
"""

summary += (

    columns_df["Inferred_Data_Type"]

    .value_counts()

    .to_string()
)

summary += """

CLEANING REQUIREMENTS BY PRIORITY
---------------------------------
"""

if not cleaning_df.empty:

    summary += (

        cleaning_df["Priority"]

        .value_counts()

        .to_string()
    )

summary += """

CLEANING REQUIREMENTS BY ISSUE
------------------------------
"""

if not cleaning_df.empty:

    summary += (

        cleaning_df["Issue_Type"]

        .value_counts()

        .to_string()
    )

summary += """

PROPOSED METRICS BY DEPARTMENT
------------------------------
"""

summary += (

    metrics_df["Department"]

    .value_counts()

    .to_string()
)

summary += """

METRIC FEASIBILITY SCREENING
----------------------------
"""

summary += (

    metrics_df["Feasibility_Status"]

    .value_counts()

    .to_string()
)

summary += """

METHODOLOGICAL NOTES
--------------------
1. Original CSV files were not modified.

2. Data types are inferred and require confirmation
   before SQL implementation.

3. Column descriptions are provisional and generated
   from column names and key roles.

4. Primary keys are validated candidates rather than
   official source database constraints.

5. Conditional relationships require transformation
   and post-cleaning validation.

6. Missing values include empty and whitespace-only
   strings under this profiling method.

7. Missing values are not automatically treated
   as data errors.

8. Business metrics are proposed candidates.
   Field-name matching does not prove KPI feasibility.

9. Cleaning requirements may overlap and their
   affected-row counts must not be added together.

10. Exact duplicate records require grain validation
    before removal.

11. SQL data types are proposed logical types.
    Database-specific precision, range and constraints
    will be established during implementation.

12. The dataset represents an educational business
    case rather than verified company internal records.

OUTPUT FILES
------------
33_enterprise_table_dictionary.csv
34_enterprise_column_dictionary.csv
35_key_and_relationship_dictionary.csv
36_data_cleaning_requirements.csv
37_business_metric_candidates.csv
38_enterprise_metadata_summary.txt
39_metadata_inspection_errors.csv
"""

summary += (

    "\nStage 2.8 metadata generation completed.\n"

    if metadata_complete

    else "\nStage 2.8 requires further review.\n"
)

summary_path = (

    REFERENCE_DIR
    / "38_enterprise_metadata_summary.txt"
)

summary_path.write_text(

    summary,

    encoding="utf-8"
)

print("\n" + summary)

print("\nOutput directory:", REFERENCE_DIR)
