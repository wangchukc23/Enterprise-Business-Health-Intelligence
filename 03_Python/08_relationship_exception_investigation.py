
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 2.7.1: Relationship Exception Investigation
# ============================================================

from pathlib import Path
from functools import lru_cache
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
            / "19_relationship_exceptions.csv"
        )

        if reference_file.is_file():
            return path

    raise FileNotFoundError(
        "Project root could not be located."
    )


PROJECT_ROOT = find_project_root()

RAW_DIR = PROJECT_ROOT / "02_Data" / "Raw"
REFERENCE_DIR = PROJECT_ROOT / "02_Data" / "Reference"

print("=" * 65)
print("RELATIONSHIP EXCEPTION INVESTIGATION")
print("=" * 65)

print("Project root:", PROJECT_ROOT)


# ============================================================
# 2. LOAD PREVIOUS VALIDATION RESULTS
# ============================================================

validation = pd.read_csv(
    REFERENCE_DIR
    / "17_final_relationship_validation.csv"
)

approved = pd.read_csv(
    REFERENCE_DIR
    / "18_approved_relationships.csv"
)

exceptions = pd.read_csv(
    REFERENCE_DIR
    / "19_relationship_exceptions.csv"
)

required_columns = [
    "Parent_Table",
    "Parent_Key",
    "Child_Table",
    "Foreign_Key",
    "Validation_Status",
    "Unmatched_Rows"
]

for column in required_columns:

    if column not in exceptions.columns:

        raise ValueError(
            f"Required column missing: {column}"
        )

raw_files = {}

for file in RAW_DIR.rglob("*.csv"):

    if file.stem in raw_files:

        raise ValueError(
            f"Duplicate table filename: {file.stem}"
        )

    raw_files[file.stem] = file

if not raw_files:

    raise FileNotFoundError(
        "No raw CSV files discovered."
    )

print("Raw tables:", len(raw_files))
print("Existing approved relationships:", len(approved))
print("Relationship exceptions:", len(exceptions))


# ============================================================
# 3. DATA LOADING FUNCTIONS
# ============================================================

@lru_cache(maxsize=32)
def load_key(table, column):

    if table not in raw_files:

        raise FileNotFoundError(
            f"Table not found: {table}"
        )

    for encoding in ["utf-8-sig", "cp1252"]:

        try:

            data = pd.read_csv(
                raw_files[table],
                usecols=[column],
                dtype="string",
                keep_default_na=False,
                encoding=encoding
            )

            return data[column]

        except UnicodeDecodeError:

            continue

    raise ValueError(
        f"Unable to decode {table}"
    )


@lru_cache(maxsize=82)
def get_columns(table):

    for encoding in ["utf-8-sig", "cp1252"]:

        try:

            return pd.read_csv(
                raw_files[table],
                nrows=0,
                encoding=encoding
            ).columns.tolist()

        except UnicodeDecodeError:

            continue

    raise ValueError(
        f"Unable to read columns: {table}"
    )


def clean_key(values):

    return (
        values.astype("string")
        .str.strip()
        .replace("", pd.NA)
    )


# ============================================================
# 4. IDENTIFIER FORMAT PROFILING
# ============================================================

def profile_key(table, column):

    original = load_key(table, column)

    cleaned = clean_key(original)

    populated = cleaned.dropna()

    lengths = populated.str.len()

    prefixes = populated.str.extract(
        r"^([A-Za-z]+)",
        expand=False
    ).dropna()

    return {

        "Table_Name": table,

        "Column_Name": column,

        "Total_Rows": len(original),

        "Blank_Rows": int(
            cleaned.isna().sum()
        ),

        "Distinct_Values": populated.nunique(),

        "Duplicate_Values": int(
            populated.duplicated().sum()
        ),

        "Whitespace_Rows": int(
            original.ne(original.str.strip())
            .fillna(False)
            .sum()
        ),

        "Minimum_Length":
            int(lengths.min())
            if len(lengths) else None,

        "Maximum_Length":
            int(lengths.max())
            if len(lengths) else None,

        "Common_Prefixes":
            " | ".join(
                prefixes.value_counts()
                .head(5)
                .index.astype(str)
            ),

        "Sample_Values":
            " | ".join(
                populated.drop_duplicates()
                .head(5)
                .astype(str)
            )
    }


# ============================================================
# 5. KEY MATCHING FUNCTIONS
# ============================================================

def calculate_match_rate(parent, child):

    parent = parent.dropna()
    child = child.dropna()

    if len(child) == 0:

        return None, 0, 0

    matched = child.isin(set(parent))

    matched_rows = int(matched.sum())

    unmatched_rows = int(
        (~matched).sum()
    )

    rate = (
        matched_rows / len(child) * 100
    )

    return (
        round(rate, 4),
        matched_rows,
        unmatched_rows
    )


def normalise_case(values):

    return clean_key(values).str.upper()


def normalise_separators(values):

    return (
        normalise_case(values)
        .str.replace(
            r"[\s_\-]+",
            "",
            regex=True
        )
        .replace("", pd.NA)
    )


def normalise_numeric(values):

    cleaned = clean_key(values)

    numeric_mask = cleaned.str.fullmatch(
        r"\d+(?:\.0+)?",
        na=False
    )

    numeric_values = (
        cleaned[numeric_mask]
        .str.replace(
            r"\.0+$",
            "",
            regex=True
        )
        .str.lstrip("0")
        .replace("", "0")
    )

    result = cleaned.copy()

    result.loc[numeric_mask] = numeric_values

    return result


# ============================================================
# 6. ADDITIONAL BUSINESS RELATIONSHIP RULES
# ============================================================

# These are proposed table-level business relationships.
# Approval additionally requires:
# - matching canonical key names
# - valid parent key
# - complete populated foreign-key matching
#
# Alternative column names remain pending manual review.

additional_rules = {

    ("CostCenter", "Employee"),

    ("CostCenter", "SalesOrder"),

    ("CostCenter", "WorkOrder"),

    ("CostCenter", "PayrollRegister"),

    ("Account", "Budget"),

    ("Customer", "CustomerRefund"),

    ("CreditMemo", "CustomerRefund"),

    ("JournalEntry", "FixedAssetEvent"),

    ("JournalEntry", "DebtScheduleLine"),

    ("PurchaseRequisition", "PurchaseOrderLine"),

    ("PayrollPeriod", "PayrollLiabilityRemittance"),

    ("ShiftDefinition", "EmployeeShiftRoster"),

    ("ShiftDefinition", "TimeClockEntry"),

    ("SalesInvoice", "SalesCommissionAccrual"),

    ("SalesCommissionRate", "SalesCommissionAccrual"),

    ("SalesCommissionAccrual", "SalesCommissionAdjustment")
}


# ============================================================
# 7. INVESTIGATE UNMATCHED RELATIONSHIPS
# ============================================================

unmatched = exceptions[
    exceptions["Validation_Status"]
    == "Review - unmatched foreign keys"
].copy()

diagnostics = []
exception_analysis = []
alternative_candidates = []

profiled_keys = set()

print("\nInvestigating unmatched relationships...")

for number, (_, row) in enumerate(
    unmatched.iterrows(),
    start=1
):

    parent_table = row["Parent_Table"]
    parent_key = row["Parent_Key"]

    child_table = row["Child_Table"]
    foreign_key = row["Foreign_Key"]

    print(
        f"[{number}/{len(unmatched)}] "
        f"{parent_table} -> {child_table}"
    )

    try:

        parent_raw = load_key(
            parent_table,
            parent_key
        )

        child_raw = load_key(
            child_table,
            foreign_key
        )

        parent = clean_key(parent_raw)
        child = clean_key(child_raw)

        # Profile each unique identifier column.

        for table, column in [
            (parent_table, parent_key),
            (child_table, foreign_key)
        ]:

            if (table, column) not in profiled_keys:

                diagnostics.append(
                    profile_key(table, column)
                )

                profiled_keys.add(
                    (table, column)
                )

        original_rate, _, original_unmatched = (
            calculate_match_rate(parent, child)
        )

        transformations = {

            "Case_Normalisation":
                normalise_case,

            "Separator_Normalisation":
                normalise_separators,

            "Numeric_Normalisation":
                normalise_numeric
        }

        best_method = "Original"
        best_rate = original_rate or 0

        transformation_results = {}

        for method, transform in transformations.items():

            transformed_parent = transform(parent)
            transformed_child = transform(child)

            populated_parent = (
                transformed_parent.dropna()
            )

            parent_valid = (

                len(transformed_parent) > 0

                and transformed_parent.isna().sum() == 0

                and populated_parent.is_unique
            )

            rate, _, _ = calculate_match_rate(
                transformed_parent,
                transformed_child
            )

            transformation_results[
                f"{method}_Match_Rate"
            ] = rate

            transformation_results[
                f"{method}_Parent_Valid"
            ] = parent_valid

            if (

                parent_valid

                and rate is not None

                and rate > best_rate
            ):

                best_rate = rate
                best_method = method

        improvement = round(
            best_rate - (original_rate or 0),
            4
        )

        if best_rate == 100 and improvement > 0:

            diagnosis = (
                "Possible formatting inconsistency"
            )

        elif improvement > 0:

            diagnosis = (
                "Partial improvement after normalisation"
            )

        elif original_rate == 0:

            diagnosis = (
                "No matching identifiers - "
                "investigate key domain or relationship"
            )

        else:

            diagnosis = (
                "Unresolved referential integrity issue"
            )

        exception_analysis.append({

            "Parent_Table": parent_table,

            "Parent_Key": parent_key,

            "Child_Table": child_table,

            "Foreign_Key": foreign_key,

            "Original_Match_Rate": original_rate,

            "Original_Unmatched_Rows":
                original_unmatched,

            **transformation_results,

            "Best_Diagnostic_Method":
                best_method,

            "Best_Diagnostic_Match_Rate":
                best_rate,

            "Improvement_Percentage_Points":
                improvement,

            "Potential_Root_Cause":
                diagnosis,

            "Remediation_Status":
                "Pending manual confirmation",

            "Raw_Data_Modified": False
        })

        # ----------------------------------------------------
        # Test alternative identifier columns in child table.
        # These are diagnostic candidates only.
        # ----------------------------------------------------

        candidate_columns = [

            column

            for column in get_columns(child_table)

            if re.search(
                r"(id|key|code|number|no)$",
                column,
                flags=re.IGNORECASE
            )

            and column != foreign_key
        ]

        for candidate in candidate_columns:

            candidate_values = clean_key(
                load_key(
                    child_table,
                    candidate
                )
            )

            rate, matched, unmatched_count = (
                calculate_match_rate(
                    parent,
                    candidate_values
                )
            )

            if (

                rate is not None

                and rate >= 95

                and rate > (original_rate or 0)
            ):

                alternative_candidates.append({

                    "Review_Type":
                        "Alternative foreign key",

                    "Parent_Table":
                        parent_table,

                    "Parent_Key":
                        parent_key,

                    "Child_Table":
                        child_table,

                    "Original_Foreign_Key":
                        foreign_key,

                    "Proposed_Foreign_Key":
                        candidate,

                    "Match_Rate_Percentage":
                        rate,

                    "Matched_Rows":
                        matched,

                    "Unmatched_Rows":
                        unmatched_count,

                    "Review_Status":
                        "Manual semantic review required",

                    "Approved_For_SQL_Model":
                        False
                })

    except Exception as error:

        exception_analysis.append({

            "Parent_Table": parent_table,

            "Parent_Key": parent_key,

            "Child_Table": child_table,

            "Foreign_Key": foreign_key,

            "Potential_Root_Cause":
                str(error),

            "Remediation_Status":
                "Investigation error",

            "Raw_Data_Modified":
                False
        })


# ============================================================
# 8. REVIEW PENDING BUSINESS RELATIONSHIPS
# ============================================================

pending_business = exceptions[

    exceptions["Validation_Status"]
    == "Review - business logic pending"

].copy()

business_review = []
new_approved = []

print("\nReviewing pending business relationships...")

for _, row in pending_business.iterrows():

    parent_table = row["Parent_Table"]
    parent_key = row["Parent_Key"]

    child_table = row["Child_Table"]
    foreign_key = row["Foreign_Key"]

    proposed_rule = (

        parent_table,

        child_table

    ) in additional_rules

    same_key_name = (
        parent_key == foreign_key
    )

    parent_valid = (
        str(row["Parent_Key_Valid"])
        .strip()
        .lower() == "true"
    )

    complete_match = (

        row["Unmatched_Rows"] == 0

        and row["Child_Nonblank_Count"] > 0
    )

    eligible = (

        proposed_rule

        and same_key_name

        and parent_valid

        and complete_match
    )

    if eligible:

        status = "Approved - additional business rule"

        approved_row = row.to_dict()

        approved_row[
            "Validation_Status"
        ] = "Approved"

        approved_row[
            "Business_Logic_Status"
        ] = "Additional business rule"

        approved_row[
            "Approved_For_SQL_Model"
        ] = True

        approved_row[
            "Approval_Source"
        ] = "Stage 2.7.1"

        new_approved.append(
            approved_row
        )

    else:

        status = "Manual review required"

    business_review.append({

        "Review_Type":
            "Business logic review",

        "Parent_Table":
            parent_table,

        "Parent_Key":
            parent_key,

        "Child_Table":
            child_table,

        "Original_Foreign_Key":
            foreign_key,

        "Proposed_Foreign_Key":
            foreign_key,

        "Match_Rate_Percentage":
            row["Match_Rate_Percentage"],

        "Matched_Rows":
            row["Matched_Rows"],

        "Unmatched_Rows":
            row["Unmatched_Rows"],

        "Proposed_Business_Rule":
            proposed_rule,

        "Same_Key_Name":
            same_key_name,

        "Review_Status":
            status,

        "Approved_For_SQL_Model":
            eligible
    })


# ============================================================
# 9. CREATE REFINED RELATIONSHIP REGISTER
# ============================================================

approved["Approval_Source"] = "Stage 2.7"

refined = pd.concat(

    [
        approved,
        pd.DataFrame(new_approved)
    ],

    ignore_index=True
)

relationship_columns = [

    "Parent_Table",

    "Parent_Key",

    "Child_Table",

    "Foreign_Key"
]

refined = refined.drop_duplicates(

    subset=relationship_columns

).reset_index(drop=True)


# ============================================================
# 10. RECHECK CIRCULAR DEPENDENCIES
# ============================================================

graph = {}

for _, row in refined.iterrows():

    graph.setdefault(

        row["Parent_Table"],

        set()

    ).add(
        row["Child_Table"]
    )


def has_path(start, target, visited=None):

    if visited is None:

        visited = set()

    if start == target:

        return True

    if start in visited:

        return False

    visited.add(start)

    return any(

        has_path(node, target, visited)

        for node in graph.get(start, set())
    )


refined["Circular_Dependency_Flag"] = (

    refined.apply(

        lambda row: has_path(

            row["Child_Table"],

            row["Parent_Table"]
        ),

        axis=1
    )
)

cycle_count = int(

    refined["Circular_Dependency_Flag"].sum()
)


# ============================================================
# 11. TABLE CONNECTIVITY ASSESSMENT
# ============================================================

connected_before = set(

    approved["Parent_Table"]

).union(
    approved["Child_Table"]
)

connected_after = set(

    refined["Parent_Table"]

).union(
    refined["Child_Table"]
)

newly_connected = sorted(

    connected_after - connected_before
)

unconnected_tables = sorted(

    set(raw_files) - connected_after
)

connectivity_rate = (

    len(connected_after)

    / len(raw_files)

    * 100
)


# ============================================================
# 12. PREPARE OUTPUT DATAFRAMES
# ============================================================

diagnostics_df = pd.DataFrame(
    diagnostics
)

exception_df = pd.DataFrame(
    exception_analysis
)

additional_review_df = pd.DataFrame(

    business_review + alternative_candidates
)

remaining_relationships = (

    len(validation) - len(refined)
)

investigation_errors = int(

    exception_df["Remediation_Status"]

    .eq("Investigation error")

    .sum()

) if not exception_df.empty else 0


# ============================================================
# 13. EXPORT RESULTS
# ============================================================

diagnostics_df.to_csv(

    REFERENCE_DIR
    / "22_key_format_diagnostics.csv",

    index=False
)

exception_df.to_csv(

    REFERENCE_DIR
    / "23_relationship_exception_analysis.csv",

    index=False
)

additional_review_df.to_csv(

    REFERENCE_DIR
    / "24_additional_relationship_review.csv",

    index=False
)

refined.to_csv(

    REFERENCE_DIR
    / "25_refined_approved_relationships.csv",

    index=False
)


# ============================================================
# 14. GENERATE SUMMARY REPORT
# ============================================================

summary = f"""
RELATIONSHIP EXCEPTION INVESTIGATION
====================================

PROJECT INFORMATION
-------------------
Project: Enterprise Business Health Intelligence

Total raw tables: {len(raw_files)}

INITIAL RELATIONSHIP STATUS
---------------------------
Original relationship candidates: {len(validation)}
Previously approved relationships: {len(approved)}
Original exceptions: {len(exceptions)}

EXCEPTION INVESTIGATION
-----------------------
Unmatched relationships investigated: {len(unmatched)}
Identifier columns profiled: {len(diagnostics_df)}
Pending business relationships reviewed: {len(pending_business)}
Alternative key candidates identified: {len(alternative_candidates)}
Investigation errors: {investigation_errors}

REFINED RELATIONSHIP STATUS
----------------------------
Additional approved relationships: {len(new_approved)}
Total refined approved relationships: {len(refined)}
Original candidates remaining unresolved: {remaining_relationships}
Relationships flagged for circular dependencies: {cycle_count}

TABLE CONNECTIVITY
------------------
Previously connected tables: {len(connected_before)}
Currently connected tables: {len(connected_after)}
Newly connected tables: {len(newly_connected)}
Remaining unconnected tables: {len(unconnected_tables)}
Table participation rate: {connectivity_rate:.2f}%

NEWLY CONNECTED TABLES
---------------------
"""

summary += (

    "\n".join(newly_connected)

    if newly_connected

    else "None"
)

summary += """

REMAINING UNCONNECTED TABLES
----------------------------
"""

summary += (

    "\n".join(unconnected_tables)

    if unconnected_tables

    else "None"
)

summary += """

POTENTIAL ROOT CAUSES
---------------------
"""

if not exception_df.empty:

    summary += (

        exception_df["Potential_Root_Cause"]

        .value_counts()

        .to_string()
    )

summary += """

VALIDATION NOTES
----------------
1. Original CSV files were not modified.

2. Identifier normalisation was performed
   only for diagnostic purposes.

3. Improved matching does not establish
   a valid business relationship.

4. Alternative foreign-key candidates
   require manual semantic review.

5. Additional business rules represent
   proposed analytical relationships.

6. Unresolved relationships must not
   be forced into the SQL data model.

7. Circular dependencies require
   additional modelling review.

8. Observed cardinality does not establish
   permanent uniqueness constraints.

9. Power BI filter-path ambiguity requires
   separate assessment.

OUTPUT FILES
------------
22_key_format_diagnostics.csv
23_relationship_exception_analysis.csv
24_additional_relationship_review.csv
25_refined_approved_relationships.csv
26_relationship_remediation_summary.txt

Stage 2.7.1 investigation completed.
"""

summary_path = (

    REFERENCE_DIR
    / "26_relationship_remediation_summary.txt"
)

summary_path.write_text(

    summary,

    encoding="utf-8"
)

print("\n" + summary)

load_key.cache_clear()
get_columns.cache_clear()

print("\nAll outputs saved successfully.")
print("Output directory:", REFERENCE_DIR)
