# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 4.7.1: Analytical Feasibility and Metric Mapping
# PURPOSE: Establish the enterprise analytical foundation
# ============================================================

from pathlib import Path
from datetime import datetime
from decimal import Decimal, InvalidOperation

import sqlite3
import re
import pandas as pd


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

candidates = [
    Path.cwd(),
    *Path(__file__).resolve().parents,
    Path(
        r"D:\Academic\Project"
        r"\Enterprise_Business_Health_Intelligence"
    )
]

ROOT = next(
    (
        p for p in candidates
        if (
            p / "02_Data"
            / "Data_Quality_Reports"
            / "64_processed_dataset_manifest.csv"
        ).is_file()
    ),
    None
)

if ROOT is None:
    raise FileNotFoundError(
        "Project root could not be located."
    )

DATABASE = (
    ROOT / "04_SQL" / "Database"
    / "enterprise_business_health.db"
)

QUALITY = ROOT / "02_Data" / "Data_Quality_Reports"
VALIDATION = ROOT / "04_SQL" / "Validation"
REFERENCE = ROOT / "02_Data" / "Reference"

VALIDATION.mkdir(parents=True, exist_ok=True)

if not DATABASE.is_file():
    raise FileNotFoundError(DATABASE)

print("=" * 72)
print("ENTERPRISE ANALYTICAL FEASIBILITY ASSESSMENT")
print("Stage 4.7.1")
print("=" * 72)

print(f"Project root: {ROOT}")
print(f"Database: {DATABASE}")


# ============================================================
# 2. SUPPORT FUNCTIONS
# ============================================================

def require(condition, message):

    if not condition:
        raise ValueError(message)


def quote_identifier(value):

    return '"' + str(value).replace('"', '""') + '"'


def normalise_name(value):

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(value).lower()
    )


def classify_attribute(
    column,
    logical_type,
    is_pk,
    is_fk
):

    name = normalise_name(column)
    dtype = str(logical_type).upper()

    if is_pk:
        return "Primary identifier"

    if is_fk:
        return "Foreign identifier"

    if dtype.startswith(
        ("DATE", "TIMESTAMP", "DATETIME")
    ):
        return "Temporal attribute"

    if name.endswith(
        ("id", "key", "code")
    ):
        return "Other identifier"

    if dtype.startswith(
        ("DECIMAL", "BIGINT", "INTEGER")
    ):

        if any(
            token in name
            for token in [
                "amount",
                "price",
                "cost",
                "revenue",
                "salary",
                "wage",
                "payment",
                "balance",
                "expense",
                "debit",
                "credit",
                "tax",
                "value"
            ]
        ):
            return "Potential monetary measure"

        if any(
            token in name
            for token in [
                "quantity",
                "qty",
                "units",
                "volume",
                "weight",
                "count"
            ]
        ):
            return "Potential quantity measure"

        if any(
            token in name
            for token in [
                "hour",
                "minute",
                "duration",
                "days",
                "second"
            ]
        ):
            return "Potential time measure"

        if any(
            token in name
            for token in [
                "rate",
                "percent",
                "ratio",
                "margin",
                "discount"
            ]
        ):
            return "Potential rate measure"

        return "Other numeric measure"

    if any(
        token in name
        for token in [
            "status",
            "category",
            "type",
            "class",
            "department",
            "reason",
            "method",
            "group"
        ]
    ):
        return "Categorical dimension"

    return "Descriptive attribute"


# ============================================================
# 3. LOAD VALIDATED PROJECT METADATA
# ============================================================

manifest = pd.read_csv(
    QUALITY / "64_processed_dataset_manifest.csv"
)

type_mapping = pd.read_csv(
    VALIDATION / "06_sqlite_column_type_mapping.csv"
)

approved_fk = pd.read_csv(
    VALIDATION / "07_generated_foreign_key_register.csv"
)

require(
    len(manifest) == 82
    and manifest["Table_Name"].is_unique,
    "Invalid enterprise table manifest."
)

require(
    len(type_mapping) == 922
    and not type_mapping.duplicated(
        ["Table_Name", "Column_Name"]
    ).any(),
    "Invalid column type mapping."
)

require(
    manifest["Record_Count"].sum() == 2270230,
    "Unexpected manifest record count."
)

IDENTITY = [
    "Parent_Table",
    "Parent_Key",
    "Child_Table",
    "Foreign_Key"
]

require(
    len(approved_fk) == 98
    and not approved_fk.duplicated(IDENTITY).any(),
    "Invalid implemented relationship register."
)

expected_tables = set(
    manifest["Table_Name"]
)

department_map = manifest.set_index(
    "Table_Name"
)["Business_Process"].to_dict()

record_map = manifest.set_index(
    "Table_Name"
)["Record_Count"].to_dict()

pk_map = manifest.set_index(
    "Table_Name"
)["Primary_Key"].to_dict()

logical_type_map = {
    (row.Table_Name, row.Column_Name):
        row.Validated_Source_Type

    for row in type_mapping.itertuples(
        index=False
    )
}

expected_relationships = set(
    approved_fk[IDENTITY].itertuples(
        index=False,
        name=None
    )
)


# ============================================================
# 4. OPEN DATABASE IN READ-ONLY MODE
# ============================================================

connection = sqlite3.connect(
    DATABASE.resolve().as_uri() + "?mode=ro",
    uri=True,
    timeout=60
)

table_profiles = []
attribute_profiles = []
temporal_profiles = []
numeric_profiles = []
relationship_profiles = []

actual_relationships = set()

try:

    connection.execute(
        "PRAGMA query_only = ON"
    )

    connection.execute("BEGIN")

    actual_tables = {
        row[0]
        for row in connection.execute("""
            SELECT name
            FROM main.sqlite_master
            WHERE type = 'table'
              AND name NOT GLOB 'sqlite_*'
        """)
    }

    audit_tables = {
        "audit_project_metadata",
        "audit_data_loading",
        "audit_database_validation"
    }

    require(
        actual_tables == expected_tables | audit_tables,
        "Database table inventory mismatch."
    )


    # ========================================================
    # 5. PROFILE ALL BUSINESS TABLES
    # ========================================================

    for index, table in enumerate(
        sorted(expected_tables),
        start=1
    ):

        qt = quote_identifier(table)

        schema = connection.execute(
            f"PRAGMA main.table_info({qt})"
        ).fetchall()

        foreign_keys = connection.execute(
            f"PRAGMA main.foreign_key_list({qt})"
        ).fetchall()

        fk_columns = {
            row[3] for row in foreign_keys
        }

        actual_count = connection.execute(
            f"SELECT COUNT(*) FROM {qt}"
        ).fetchone()[0]

        require(
            actual_count == int(record_map[table]),
            f"Record count mismatch: {table}"
        )

        declared_pk = [
            row[1]
            for row in schema
            if row[5] > 0
        ]

        require(
            declared_pk == [pk_map[table]],
            f"Primary-key mismatch: {table}"
        )

        expected_schema = type_mapping[
            type_mapping["Table_Name"] == table
        ].sort_values("Column_Position")

        require(
            [row[1] for row in schema]
            == list(expected_schema["Column_Name"]),
            f"Column identity mismatch: {table}"
        )

        require(
            [row[2].upper() for row in schema]
            == list(
                expected_schema["SQLite_Type"]
                .astype(str)
                .str.upper()
            ),
            f"Column type mismatch: {table}"
        )

        print(
            f"[{index:02d}/82] "
            f"Profiling {table}: "
            f"{actual_count:,} records"
        )

        table_missing = 0
        table_numeric = 0
        table_temporal = 0
        table_empty = 0
        table_monetary = 0


        # ====================================================
        # 6. PROFILE INDIVIDUAL ATTRIBUTES
        # ====================================================

        for cid, column, dtype, notnull, default, pk in schema:

            qc = quote_identifier(column)

            logical_type = logical_type_map[
                (table, column)
            ]

            is_pk = pk > 0
            is_fk = column in fk_columns

            role = classify_attribute(
                column,
                logical_type,
                is_pk,
                is_fk
            )

            populated, distinct = connection.execute(
                f"""
                SELECT
                    COUNT({qc}),
                    COUNT(DISTINCT {qc})
                FROM {qt}
                """
            ).fetchone()

            missing = actual_count - populated

            missing_pct = (
                missing / actual_count * 100
                if actual_count else 0
            )

            table_missing += missing

            entirely_empty = populated == 0

            if entirely_empty:
                table_empty += 1

            if role == "Potential monetary measure":
                table_monetary += 1

            if entirely_empty:

                readiness = "Unavailable - entirely empty"

            elif is_pk or is_fk:

                readiness = "Identifier - join or grain"

            elif missing > 0:

                readiness = "Available - missing-value review"

            else:

                readiness = "Available - definition review"

            attribute_profiles.append({
                "Table_Name": table,
                "Business_Process": department_map[table],
                "Column_Name": column,
                "SQLite_Type": dtype,
                "Logical_Type": logical_type,
                "Primary_Key": is_pk,
                "Implemented_Foreign_Key": is_fk,
                "Analytical_Role": role,
                "Record_Count": actual_count,
                "Populated_Values": populated,
                "Missing_Values": missing,
                "Missing_Percentage": round(
                    missing_pct, 4
                ),
                "Distinct_Populated_Values": distinct,
                "Entirely_Empty": entirely_empty,
                "Analytical_Readiness": readiness,
                "Business_Definition_Confirmed": False
            })


            # ================================================
            # 7. TEMPORAL COVERAGE
            # ================================================

            logical_upper = str(
                logical_type
            ).upper()

            if logical_upper.startswith(
                ("DATE", "TIMESTAMP", "DATETIME")
            ):

                table_temporal += 1

                min_date, max_date, invalid = (
                    connection.execute(
                        f"""
                        SELECT
                            MIN(DATE({qc})),
                            MAX(DATE({qc})),
                            SUM(
                                CASE
                                    WHEN {qc} IS NOT NULL
                                    AND DATE({qc}) IS NULL
                                    THEN 1
                                    ELSE 0
                                END
                            )
                        FROM {qt}
                        """
                    ).fetchone()
                )

                year_count = connection.execute(
                    f"""
                    SELECT COUNT(
                        DISTINCT STRFTIME('%Y', {qc})
                    )
                    FROM {qt}
                    """
                ).fetchone()[0]

                temporal_profiles.append({
                    "Table_Name": table,
                    "Business_Process": (
                        department_map[table]
                    ),
                    "Column_Name": column,
                    "Logical_Type": logical_type,
                    "Populated_Values": populated,
                    "Missing_Values": missing,
                    "Earliest_SQLite_Date": min_date,
                    "Latest_SQLite_Date": max_date,
                    "Distinct_Years": year_count,
                    "SQLite_Date_Parse_Failures": (
                        invalid or 0
                    ),
                    "Reporting_Date_Confirmed": False
                })


            # ================================================
            # 8. EXACT NUMERIC RANGE PROFILING
            # ================================================

            if logical_upper.startswith(
                ("DECIMAL", "BIGINT", "INTEGER")
            ):

                table_numeric += 1

                minimum = None
                maximum = None

                invalid_numeric = 0
                negative_count = 0
                zero_count = 0
                positive_count = 0

                cursor = connection.execute(
                    f"""
                    SELECT {qc}
                    FROM {qt}
                    WHERE {qc} IS NOT NULL
                    """
                )

                while True:

                    batch = cursor.fetchmany(20000)

                    if not batch:
                        break

                    for (value,) in batch:

                        try:

                            number = Decimal(
                                str(value)
                            )

                            if not number.is_finite():
                                raise InvalidOperation

                            if (
                                minimum is None
                                or number < minimum
                            ):
                                minimum = number

                            if (
                                maximum is None
                                or number > maximum
                            ):
                                maximum = number

                            if number < 0:
                                negative_count += 1

                            elif number == 0:
                                zero_count += 1

                            else:
                                positive_count += 1

                        except (
                            InvalidOperation,
                            ValueError
                        ):

                            invalid_numeric += 1

                numeric_profiles.append({
                    "Table_Name": table,
                    "Business_Process": (
                        department_map[table]
                    ),
                    "Column_Name": column,
                    "Logical_Type": logical_type,
                    "Analytical_Role": role,
                    "Populated_Values": populated,
                    "Missing_Values": missing,
                    "Exact_Minimum": (
                        str(minimum)
                        if minimum is not None
                        else ""
                    ),
                    "Exact_Maximum": (
                        str(maximum)
                        if maximum is not None
                        else ""
                    ),
                    "Negative_Values": negative_count,
                    "Zero_Values": zero_count,
                    "Positive_Values": positive_count,
                    "Invalid_Numeric_Values": (
                        invalid_numeric
                    ),
                    "Aggregation_Approved": False,
                    "Unit_Of_Measure_Confirmed": False
                })


        # ====================================================
        # 9. TABLE-LEVEL ANALYTICAL PROFILE
        # ====================================================

        total_cells = actual_count * len(schema)

        table_profiles.append({
            "Table_Name": table,
            "Business_Process": department_map[table],
            "Record_Count": actual_count,
            "Column_Count": len(schema),
            "Primary_Key": pk_map[table],
            "Implemented_Foreign_Keys": len(
                foreign_keys
            ),
            "Numeric_Attributes": table_numeric,
            "Potential_Monetary_Attributes": (
                table_monetary
            ),
            "Temporal_Attributes": table_temporal,
            "Entirely_Empty_Attributes": table_empty,
            "Missing_Cells": table_missing,
            "Missing_Percentage": round(
                table_missing / total_cells * 100,
                4
            ) if total_cells else 0,
            "Technical_Grain": (
                f"One record per {pk_map[table]}"
            ),
            "Business_Grain_Confirmed": False
        })


        # ====================================================
        # 10. IMPLEMENTED RELATIONSHIP INVENTORY
        # ====================================================

        for fk in foreign_keys:

            (
                fk_id,
                sequence,
                parent_table,
                child_key,
                parent_key,
                on_update,
                on_delete,
                match_type
            ) = fk

            require(
                sequence == 0,
                "Unexpected composite foreign key."
            )

            identity = (
                parent_table,
                parent_key,
                table,
                child_key
            )

            actual_relationships.add(identity)

            relationship_profiles.append({
                "Parent_Table": parent_table,
                "Parent_Key": parent_key,
                "Child_Table": table,
                "Foreign_Key": child_key,
                "Parent_Department": (
                    department_map[parent_table]
                ),
                "Child_Department": (
                    department_map[table]
                ),
                "Cross_Department": (
                    department_map[parent_table]
                    != department_map[table]
                ),
                "Implemented_In_SQLite": True,
                "Analytical_Join_Approved": False,
                "Fanout_Assessment_Required": True,
                "Business_Semantics_Confirmed": False
            })

    integrity_passed = (
        connection.execute(
            "PRAGMA integrity_check"
        ).fetchall() == [("ok",)]
    )

    fk_violations = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

finally:

    connection.close()


# ============================================================
# 11. CONSOLIDATE ANALYTICAL PROFILES
# ============================================================

tables_df = pd.DataFrame(table_profiles)

attributes_df = pd.DataFrame(
    attribute_profiles
)

temporal_df = pd.DataFrame(
    temporal_profiles
)

numeric_df = pd.DataFrame(
    numeric_profiles
)

relationships_df = pd.DataFrame(
    relationship_profiles
)

require(
    len(tables_df) == 82,
    "Unexpected table profile count."
)

require(
    len(attributes_df) == 922,
    "Unexpected attribute profile count."
)

require(
    len(relationships_df) == 98
    and actual_relationships == expected_relationships,
    "Implemented relationship reconciliation failed."
)


# ============================================================
# 12. PROPOSED KPI CATALOGUE
# ============================================================

# Each table group is a preliminary source requirement.
# Table availability does not establish metric feasibility.

KPI_GROUPS = {

    "Finance, Accounting & Corporate Assets": [

        ("FIN01", "Total recognised revenue",
         ["Account", "GLEntry"]),

        ("FIN02", "Cost of goods sold",
         ["Account", "GLEntry"]),

        ("FIN03", "Gross profit",
         ["Account", "GLEntry"]),

        ("FIN04", "Gross profit margin",
         ["Account", "GLEntry"]),

        ("FIN05", "Operating expenses",
         ["Account", "GLEntry"]),

        ("FIN06", "Operating profit",
         ["Account", "GLEntry"]),

        ("FIN07", "Budget variance",
         ["Budget", "BudgetLine", "GLEntry", "Account"]),

        ("FIN08", "Accounts receivable outstanding",
         ["SalesInvoice", "CashReceiptApplication",
          "CreditMemo"]),

        ("FIN09", "Accounts payable outstanding",
         ["PurchaseInvoice", "DisbursementPayment"]),

        ("FIN10", "Cash balance",
         ["Account", "GLEntry"]),

        ("FIN11", "Outstanding debt",
         ["DebtAgreement", "DebtScheduleLine",
          "GLEntry"]),

        ("FIN12", "Current ratio",
         ["Account", "GLEntry"])
    ],

    "Sales, Customer & Service Management": [

        ("SAL01", "Total sales order value",
         ["SalesOrder", "SalesOrderLine"]),

        ("SAL02", "Total sales orders",
         ["SalesOrder"]),

        ("SAL03", "Average order value",
         ["SalesOrder", "SalesOrderLine"]),

        ("SAL04", "Sales growth rate",
         ["SalesOrder", "SalesOrderLine"]),

        ("SAL05", "Active customers",
         ["Customer", "SalesOrder"]),

        ("SAL06", "Repeat customer rate",
         ["Customer", "SalesOrder"]),

        ("SAL07", "Customer retention rate",
         ["Customer", "SalesOrder"]),

        ("SAL08", "Customer revenue concentration",
         ["Customer", "SalesInvoice",
          "SalesInvoiceLine"]),

        ("SAL09", "Sales return rate",
         ["SalesReturn", "SalesReturnLine",
          "SalesOrderLine"]),

        ("SAL10", "Sales discount rate",
         ["SalesOrderLine"]),

        ("SAL11", "Order fulfilment rate",
         ["SalesOrderLine", "ShipmentLine"]),

        ("SAL12", "Service billing revenue",
         ["ServiceBillingLine", "ServiceEngagement"])
    ],

    "Procurement & Accounts Payable": [

        ("PRC01", "Total purchase order value",
         ["PurchaseOrder", "PurchaseOrderLine"]),

        ("PRC02", "Total purchase orders",
         ["PurchaseOrder"]),

        ("PRC03", "Active suppliers",
         ["Supplier", "PurchaseOrder"]),

        ("PRC04", "Supplier expenditure concentration",
         ["Supplier", "PurchaseInvoice",
          "PurchaseInvoiceLine"]),

        ("PRC05", "Average supplier delivery lead time",
         ["PurchaseOrder", "PurchaseOrderLine",
          "GoodsReceipt", "GoodsReceiptLine"]),

        ("PRC06", "On-time supplier delivery rate",
         ["PurchaseOrderLine", "GoodsReceiptLine"]),

        ("PRC07", "Purchase order fulfilment rate",
         ["PurchaseOrderLine", "GoodsReceiptLine"]),

        ("PRC08", "Requisition conversion rate",
         ["PurchaseRequisition", "PurchaseOrderLine"]),

        ("PRC09", "Purchase price variance",
         ["PurchaseOrderLine", "PurchaseInvoiceLine"])
    ],

    "Manufacturing & Production": [

        ("MFG01", "Total production output",
         ["ProductionCompletion",
          "ProductionCompletionLine"]),

        ("MFG02", "Work order completion rate",
         ["WorkOrder", "WorkOrderClose"]),

        ("MFG03", "On-time production completion rate",
         ["WorkOrder", "WorkOrderClose"]),

        ("MFG04", "Average production cycle time",
         ["WorkOrder", "WorkOrderClose"]),

        ("MFG05", "Labour hours per work order",
         ["LaborTimeEntry", "WorkOrder"]),

        ("MFG06", "Material consumption",
         ["MaterialIssue", "MaterialIssueLine"]),

        ("MFG07", "Material usage variance",
         ["BillOfMaterialLine", "MaterialIssueLine",
          "WorkOrder"]),

        ("MFG08", "Production yield",
         ["ProductionCompletionLine", "WorkOrder"]),

        ("MFG09", "Work centre utilisation",
         ["WorkCenter", "WorkCenterCalendar",
          "WorkOrderOperation", "LaborTimeEntry"]),

        ("MFG10", "Manufacturing cost per unit",
         ["WorkOrderClose", "ProductionCompletionLine"])
    ],

    "Inventory, Demand & Supply Planning": [

        ("INV01", "Active inventory items",
         ["Item"]),

        ("INV02", "Inventory turnover",
         ["Account", "GLEntry"]),

        ("INV03", "Inventory valuation",
         ["Account", "GLEntry"]),

        ("INV04", "Forecast demand",
         ["DemandForecast"]),

        ("INV05", "Demand forecast accuracy",
         ["DemandForecast", "SalesOrderLine"]),

        ("INV06", "Material requirements",
         ["MaterialRequirementPlan"]),

        ("INV07", "Capacity utilisation",
         ["RoughCutCapacityPlan"]),

        ("INV08", "Supply plan recommendations",
         ["SupplyPlanRecommendation"])
    ],

    "Human Resources, Time & Payroll": [

        ("HR01", "Employee headcount",
         ["Employee"]),

        ("HR02", "Total payroll cost",
         ["PayrollRegister", "PayrollRegisterLine"]),

        ("HR03", "Average payroll cost per employee",
         ["Employee", "PayrollRegister",
          "PayrollRegisterLine"]),

        ("HR04", "Total working hours",
         ["TimeClockEntry"]),

        ("HR05", "Total overtime hours",
         ["TimeClockEntry", "OvertimeApproval"]),

        ("HR06", "Overtime rate",
         ["TimeClockEntry", "OvertimeApproval"]),

        ("HR07", "Absenteeism rate",
         ["EmployeeAbsence", "EmployeeShiftRoster"]),

        ("HR08", "Employee turnover rate",
         ["Employee"]),

        ("HR09", "Attendance exception rate",
         ["AttendanceException", "EmployeeShiftRoster"])
    ]
}


# ============================================================
# 13. PRELIMINARY KPI SOURCE SCREENING
# ============================================================

metric_records = []
metric_field_records = []

for department, metrics in KPI_GROUPS.items():

    for metric_id, metric_name, sources in metrics:

        available = [
            table for table in sources
            if table in expected_tables
        ]

        missing = [
            table for table in sources
            if table not in expected_tables
        ]

        fields = attributes_df[
            attributes_df["Table_Name"].isin(
                available
            )
        ].copy()

        populated_fields = fields[
            ~fields["Entirely_Empty"]
        ]

        numeric_fields = populated_fields[
            populated_fields["Analytical_Role"].isin([
                "Potential monetary measure",
                "Potential quantity measure",
                "Potential time measure",
                "Potential rate measure",
                "Other numeric measure"
            ])
        ]

        temporal_fields = populated_fields[
            populated_fields["Analytical_Role"]
            == "Temporal attribute"
        ]

        internal_joins = relationships_df[
            relationships_df["Parent_Table"].isin(
                available
            )
            &
            relationships_df["Child_Table"].isin(
                available
            )
        ]

        status = (
            "Required table unavailable"
            if missing
            else "Source tables available - definition pending"
        )

        metric_records.append({
            "Metric_ID": metric_id,
            "Business_Process": department,
            "Metric_Name": metric_name,
            "Proposed_Source_Tables": " | ".join(
                sources
            ),
            "Available_Source_Tables": " | ".join(
                available
            ),
            "Missing_Source_Tables": " | ".join(
                missing
            ),
            "Required_Table_Count": len(sources),
            "Available_Table_Count": len(available),
            "Potential_Numeric_Fields": len(
                numeric_fields
            ),
            "Potential_Temporal_Fields": len(
                temporal_fields
            ),
            "Implemented_Joins_Within_Source_Set": len(
                internal_joins
            ),
            "Feasibility_Status": status,
            "Formula_Confirmed": False,
            "Grain_Confirmed": False,
            "Join_Path_Confirmed": False,
            "Aggregation_Approved": False,
            "Metric_Validated": False,
            "SQL_View_Approved": False
        })

        for row in fields.itertuples(
            index=False
        ):

            metric_field_records.append({
                "Metric_ID": metric_id,
                "Metric_Name": metric_name,
                "Table_Name": row.Table_Name,
                "Column_Name": row.Column_Name,
                "Logical_Type": row.Logical_Type,
                "Analytical_Role": row.Analytical_Role,
                "Missing_Percentage": (
                    row.Missing_Percentage
                ),
                "Entirely_Empty": row.Entirely_Empty,
                "Field_Approved_For_Formula": False,
                "Mapping_Status": (
                    "Candidate source attribute"
                )
            })

metrics_df = pd.DataFrame(
    metric_records
)

metric_fields_df = pd.DataFrame(
    metric_field_records
)

require(
    len(metrics_df) == 60
    and metrics_df["Metric_ID"].is_unique,
    "Unexpected KPI catalogue size."
)


# ============================================================
# 14. DEPARTMENTAL ANALYTICAL READINESS
# ============================================================

department_records = []

for department, group in tables_df.groupby(
    "Business_Process"
):

    department_attributes = attributes_df[
        attributes_df["Business_Process"]
        == department
    ]

    department_metrics = metrics_df[
        metrics_df["Business_Process"]
        == department
    ]

    total_cells = int(
        (
            group["Record_Count"]
            * group["Column_Count"]
        ).sum()
    )

    missing_cells = int(
        group["Missing_Cells"].sum()
    )

    department_records.append({
        "Business_Process": department,
        "Business_Tables": len(group),
        "Business_Records": int(
            group["Record_Count"].sum()
        ),
        "Business_Attributes": len(
            department_attributes
        ),
        "Numeric_Attributes": int(
            group["Numeric_Attributes"].sum()
        ),
        "Potential_Monetary_Attributes": int(
            group[
                "Potential_Monetary_Attributes"
            ].sum()
        ),
        "Temporal_Attributes": int(
            group["Temporal_Attributes"].sum()
        ),
        "Entirely_Empty_Attributes": int(
            group["Entirely_Empty_Attributes"].sum()
        ),
        "Missing_Cells": missing_cells,
        "Missing_Percentage": round(
            missing_cells / total_cells * 100,
            4
        ) if total_cells else 0,
        "Proposed_KPIs": len(department_metrics),
        "KPIs_With_All_Source_Tables": int(
            (
                department_metrics[
                    "Available_Table_Count"
                ]
                ==
                department_metrics[
                    "Required_Table_Count"
                ]
            ).sum()
        ),
        "Validated_KPIs": 0,
        "Approved_SQL_Views": 0
    })

department_df = pd.DataFrame(
    department_records
)


# ============================================================
# 15. GENERATE ANALYTICAL REVIEW REGISTER
# ============================================================

review_records = []

for row in metrics_df.itertuples(
    index=False
):

    review_records.append({
        "Metric_ID": row.Metric_ID,
        "Business_Process": row.Business_Process,
        "Metric_Name": row.Metric_Name,
        "Review_Category": "Metric definition",
        "Required_Action": (
            "Confirm source fields, business meaning, "
            "formula, units, reporting period, grain "
            "and aggregation rules."
        ),
        "Priority": "High",
        "Review_Status": "Pending"
    })

    if row.Required_Table_Count > 1:

        review_records.append({
            "Metric_ID": row.Metric_ID,
            "Business_Process": row.Business_Process,
            "Metric_Name": row.Metric_Name,
            "Review_Category": "Join safety",
            "Required_Action": (
                "Validate join path, relationship "
                "semantics and potential fanout."
            ),
            "Priority": "High",
            "Review_Status": "Pending"
        })

    if (
        row.Available_Table_Count
        != row.Required_Table_Count
    ):

        review_records.append({
            "Metric_ID": row.Metric_ID,
            "Business_Process": row.Business_Process,
            "Metric_Name": row.Metric_Name,
            "Review_Category": "Missing source",
            "Required_Action": (
                "Identify a defensible alternative "
                "source or exclude the metric."
            ),
            "Priority": "Critical",
            "Review_Status": "Pending"
        })

review_df = pd.DataFrame(
    review_records
)


# ============================================================
# 16. FINAL TECHNICAL VALIDATION
# ============================================================

total_records = int(
    tables_df["Record_Count"].sum()
)

total_columns = len(attributes_df)

total_missing = int(
    attributes_df["Missing_Values"].sum()
)

empty_columns = int(
    attributes_df["Entirely_Empty"].sum()
)

invalid_numeric = int(
    numeric_df["Invalid_Numeric_Values"].sum()
)

date_parse_failures = int(
    temporal_df[
        "SQLite_Date_Parse_Failures"
    ].sum()
)

cross_relationships = int(
    relationships_df["Cross_Department"].sum()
)

all_source_tables_available = int(
    (
        metrics_df["Available_Table_Count"]
        ==
        metrics_df["Required_Table_Count"]
    ).sum()
)

overall_passed = all([
    len(tables_df) == 82,
    total_records == 2270230,
    total_columns == 922,
    total_missing == 1050272,
    empty_columns == 5,
    len(numeric_df) == 203,
    len(temporal_df) == 119,
    invalid_numeric == 0,
    len(relationships_df) == 98,
    cross_relationships == 21,
    actual_relationships == expected_relationships,
    len(department_df) == 6,
    len(metrics_df) == 60,
    integrity_passed,
    len(fk_violations) == 0
])


# ============================================================
# 17. EXPORT ANALYTICAL ASSESSMENT REPORTS
# ============================================================

reports = {

    "44_analytical_table_profile.csv":
        tables_df,

    "45_analytical_attribute_profile.csv":
        attributes_df,

    "46_temporal_coverage_assessment.csv":
        temporal_df,

    "47_numeric_measure_assessment.csv":
        numeric_df,

    "48_analytical_relationship_register.csv":
        relationships_df,

    "49_enterprise_kpi_catalogue.csv":
        metrics_df,

    "50_candidate_metric_field_mapping.csv":
        metric_fields_df,

    "51_departmental_analytical_readiness.csv":
        department_df,

    "52_analytical_review_register.csv":
        review_df
}

for filename, dataframe in reports.items():

    dataframe.to_csv(
        VALIDATION / filename,
        index=False
    )


# ============================================================
# 18. GENERATE FINAL SUMMARY
# ============================================================

summary = f"""
============================================================
ENTERPRISE ANALYTICAL FEASIBILITY ASSESSMENT
STAGE 4.7.1
============================================================

Assessment date: {datetime.now():%Y-%m-%d %H:%M:%S}

DATABASE ENVIRONMENT
------------------------------------------------------------
Database: {DATABASE.name}
Database integrity passed: {integrity_passed}
Foreign-key violations: {len(fk_violations)}

ENTERPRISE ANALYTICAL PROFILE
------------------------------------------------------------
Business tables assessed: {len(tables_df)}
Business records assessed: {total_records:,}
Business attributes assessed: {total_columns}
Business areas assessed: {len(department_df)}
Missing cells: {total_missing:,}
Entirely empty attributes: {empty_columns}

MEASURE AND TEMPORAL ASSESSMENT
------------------------------------------------------------
Numeric attributes assessed: {len(numeric_df)}
Potential monetary attributes: {int(tables_df["Potential_Monetary_Attributes"].sum())}
Temporal attributes assessed: {len(temporal_df)}
Invalid numeric values: {invalid_numeric}
SQLite date parse failures: {date_parse_failures}

RELATIONSHIP ASSESSMENT
------------------------------------------------------------
Implemented relationships assessed: {len(relationships_df)}
Cross-department relationships: {cross_relationships}
Relationship definitions reconciled: {actual_relationships == expected_relationships}
Analytical joins approved: 0

KPI FEASIBILITY SCREENING
------------------------------------------------------------
Proposed enterprise KPIs: {len(metrics_df)}
KPIs with all proposed source tables: {all_source_tables_available}
KPIs with missing proposed source tables: {len(metrics_df) - all_source_tables_available}
Candidate metric-field mappings: {len(metric_fields_df)}
Analytical review requirements: {len(review_df)}
Confirmed metric formulas: 0
Validated business KPIs: 0
Approved SQL views: 0

QUALITY CONTROL
------------------------------------------------------------
Database modified: False
Business records inserted: 0
Business records deleted: 0
SQL views created: 0

FINAL ASSESSMENT
------------------------------------------------------------
Overall technical profiling passed: {overall_passed}
Business metric validation required: True
Analytical join validation required: True
SQL view development ready: {overall_passed}

============================================================
"""

summary_path = (
    VALIDATION
    / "53_analytical_feasibility_summary.txt"
)

summary_path.write_text(
    summary,
    encoding="utf-8"
)

print(summary)

print("Analytical assessment reports saved.")
print(f"Output directory: {VALIDATION}")

if not overall_passed:
    raise SystemExit(1)