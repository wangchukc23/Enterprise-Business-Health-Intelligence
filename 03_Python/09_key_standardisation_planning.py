
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 2.7.2: Key Standardisation Planning
# ============================================================

from pathlib import Path
from functools import lru_cache
from collections import defaultdict

import pandas as pd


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
            path
            / "02_Data"
            / "Reference"
            / "25_refined_approved_relationships.csv"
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
print("ENTERPRISE KEY STANDARDISATION PLANNING")
print("=" * 65)

print("Project root:", PROJECT_ROOT)


# ============================================================
# 2. LOAD PREVIOUS VALIDATION RESULTS
# ============================================================

validation = pd.read_csv(
    REFERENCE_DIR
    / "17_final_relationship_validation.csv"
)

diagnostics = pd.read_csv(
    REFERENCE_DIR
    / "23_relationship_exception_analysis.csv"
)

approved = pd.read_csv(
    REFERENCE_DIR
    / "25_refined_approved_relationships.csv"
)

relationship_columns = [
    "Parent_Table",
    "Parent_Key",
    "Child_Table",
    "Foreign_Key"
]

raw_files = {}

for file in RAW_DIR.rglob("*.csv"):

    if file.stem in raw_files:
        raise ValueError(
            f"Duplicate table filename: {file.stem}"
        )

    raw_files[file.stem] = file

if not raw_files:

    raise FileNotFoundError(
        "No original CSV files found."
    )

print("Raw tables:", len(raw_files))
print("Existing approved relationships:", len(approved))
print("Diagnostic relationships:", len(diagnostics))


# ============================================================
# 3. KEY COLUMN LOADING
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
        f"Unable to read {table}.{column}"
    )


def clean_key(values):

    return (
        values.astype("string")
        .str.strip()
        .replace("", pd.NA)
    )


# ============================================================
# 4. SAFE NUMERIC IDENTIFIER STANDARDISATION
# ============================================================

def standardise_numeric_key(values):

    cleaned = clean_key(values)

    # Remove decimal suffixes only when the identifier
    # represents a non-negative integer.
    #
    # Examples:
    # 1001.0  -> 1001
    # 1001.00 -> 1001
    #
    # Leading zeros are deliberately preserved.
    # Alphanumeric identifiers are not changed.

    numeric_mask = cleaned.str.fullmatch(
        r"\d+\.0+",
        na=False
    )

    result = cleaned.copy()

    result.loc[numeric_mask] = (

        cleaned.loc[numeric_mask]

        .str.replace(
            r"\.0+$",
            "",
            regex=True
        )
    )

    return result


# ============================================================
# 5. KEY COLLISION ASSESSMENT
# ============================================================

def assess_collisions(original, standardised):

    original = clean_key(original)

    pairs = pd.DataFrame({

        "Original_Key": original,

        "Standardised_Key": standardised

    }).dropna().drop_duplicates()

    grouped = (

        pairs.groupby("Standardised_Key")

        ["Original_Key"]

        .nunique()
    )

    collisions = grouped[grouped > 1]

    return {

        "Original_Distinct_Keys":
            original.nunique(),

        "Standardised_Distinct_Keys":
            standardised.nunique(),

        "Collision_Count":
            len(collisions),

        "Collision_Examples":
            " | ".join(
                collisions.head(5)
                .index.astype(str)
            )
    }


# ============================================================
# 6. REFERENTIAL INTEGRITY VALIDATION
# ============================================================

def assess_relationship(parent, child):

    parent_nonblank = parent.dropna()

    child_nonblank = child.dropna()

    parent_valid = (

        len(parent) > 0

        and parent.isna().sum() == 0

        and parent_nonblank.is_unique
    )

    matched_mask = child_nonblank.isin(
        set(parent_nonblank)
    )

    matched_rows = int(
        matched_mask.sum()
    )

    unmatched_rows = int(
        (~matched_mask).sum()
    )

    match_rate = (

        matched_rows
        / len(child_nonblank)
        * 100

        if len(child_nonblank) > 0

        else None
    )

    if not parent_valid:

        cardinality = "Invalid parent key"

    elif len(child_nonblank) == 0:

        cardinality = "Undetermined"

    elif child_nonblank.is_unique:

        cardinality = "Observed one-to-one"

    else:

        cardinality = "Observed one-to-many"

    orphan_examples = (

        child_nonblank[~matched_mask]

        .drop_duplicates()

        .head(5)

        .tolist()
    )

    return {

        "Parent_Key_Valid":
            parent_valid,

        "Parent_Null_Count":
            int(parent.isna().sum()),

        "Parent_Duplicate_Count":
            int(parent_nonblank.duplicated().sum()),

        "Child_Null_Count":
            int(child.isna().sum()),

        "Child_Nonblank_Count":
            len(child_nonblank),

        "Matched_Rows":
            matched_rows,

        "Unmatched_Rows":
            unmatched_rows,

        "Match_Rate_Percentage":
            round(match_rate, 6)
            if match_rate is not None else None,

        "Observed_Cardinality":
            cardinality,

        "Orphan_Key_Examples":
            " | ".join(map(str, orphan_examples))
    }


# ============================================================
# 7. PROPOSED BUSINESS RELATIONSHIPS
# ============================================================

# These rules identify relationships with defensible
# business purposes.
#
# They do not represent an official database schema.
# A complete key match alone is insufficient.

business_rules = {

    # Finance and accounting

    ("CostCenter", "GLEntry", "CostCenterID"),

    ("CostCenter", "BudgetLine", "CostCenterID"),

    ("JournalEntry", "GLEntry", "JournalEntryID"),

    ("Budget", "BudgetLine", "BudgetID"),

    # Manufacturing and workforce

    ("WorkOrder", "LaborTimeEntry", "WorkOrderID"),

    ("WorkOrder", "PayrollRegisterLine", "WorkOrderID"),

    (
        "LaborTimeEntry",
        "PayrollRegisterLine",
        "LaborTimeEntryID"
    ),

    (
        "WorkOrderOperation",
        "LaborTimeEntry",
        "WorkOrderOperationID"
    ),

    (
        "WorkOrderOperation",
        "TimeClockEntry",
        "WorkOrderOperationID"
    ),

    ("WorkCenter", "TimeClockPunch", "WorkCenterID"),

    # Sales and promotion management

    ("PromotionProgram", "SalesOrderLine", "PromotionID"),

    ("PromotionProgram", "SalesInvoiceLine", "PromotionID"),

    (
        "PriceOverrideApproval",
        "SalesOrderLine",
        "PriceOverrideApprovalID"
    ),

    (
        "PriceOverrideApproval",
        "SalesInvoiceLine",
        "PriceOverrideApprovalID"
    ),

    (
        "ShipmentLine",
        "SalesInvoiceLine",
        "ShipmentLineID"
    ),

    (
        "PriceListLine",
        "SalesInvoiceLine",
        "PriceListLineID"
    ),

    (
        "PriceListLine",
        "SalesOrderLine",
        "PriceListLineID"
    ),

    # Procurement

    (
        "PurchaseRequisition",
        "PurchaseOrder",
        "RequisitionID"
    ),

    (
        "PurchaseRequisition",
        "PurchaseOrderLine",
        "RequisitionID"
    )
}


# ============================================================
# 8. INVESTIGATE STANDARDISATION OPPORTUNITIES
# ============================================================

rules = []
collision_records = []
recovered = []
unresolved = []

print("\nEvaluating standardisation opportunities...\n")

for number, (_, row) in enumerate(
    diagnostics.iterrows(),
    start=1
):

    parent_table = row["Parent_Table"]
    parent_key = row["Parent_Key"]

    child_table = row["Child_Table"]
    foreign_key = row["Foreign_Key"]

    identity = {

        "Parent_Table": parent_table,

        "Parent_Key": parent_key,

        "Child_Table": child_table,

        "Foreign_Key": foreign_key
    }

    try:

        parent_original = clean_key(
            load_key(parent_table, parent_key)
        )

        child_original = clean_key(
            load_key(child_table, foreign_key)
        )

        parent_standardised = standardise_numeric_key(
            parent_original
        )

        child_standardised = standardise_numeric_key(
            child_original
        )

        before = assess_relationship(

            parent_original,

            child_original
        )

        after = assess_relationship(

            parent_standardised,

            child_standardised
        )

        parent_collision = assess_collisions(

            parent_original,

            parent_standardised
        )

        child_collision = assess_collisions(

            child_original,

            child_standardised
        )

        parent_changed = int(

            parent_original.ne(parent_standardised)

            .fillna(False)

            .sum()
        )

        child_changed = int(

            child_original.ne(child_standardised)

            .fillna(False)

            .sum()
        )

        business_valid = (

            parent_table,

            child_table,

            foreign_key

        ) in business_rules

        same_key_name = (
            parent_key == foreign_key
        )

        collision_free = (

            parent_collision["Collision_Count"] == 0

            and child_collision["Collision_Count"] == 0
        )

        transformation_needed = (

            parent_changed > 0

            or child_changed > 0
        )

        eligible = (

            after["Parent_Key_Valid"]

            and after["Child_Nonblank_Count"] > 0

            and after["Unmatched_Rows"] == 0

            and collision_free

            and business_valid

            and same_key_name

            and transformation_needed
        )

        if not collision_free:

            status = "Review - key collision detected"

        elif not after["Parent_Key_Valid"]:

            status = "Review - invalid standardised parent"

        elif after["Child_Nonblank_Count"] == 0:

            status = "Review - empty foreign key"

        elif after["Unmatched_Rows"] > 0:

            status = "Review - unmatched keys remain"

        elif not business_valid or not same_key_name:

            status = "Review - business semantics pending"

        elif not transformation_needed:

            status = "Review - no transformation required"

        else:

            status = "Conditionally approved"

        rules.append({

            **identity,

            "Transformation":
                "Remove integer decimal suffix",

            "Preserve_Leading_Zeros":
                True,

            "Parent_Changed_Rows":
                parent_changed,

            "Child_Changed_Rows":
                child_changed,

            "Original_Match_Rate":
                before["Match_Rate_Percentage"],

            "Standardised_Match_Rate":
                after["Match_Rate_Percentage"],

            "Business_Rule_Available":
                business_valid,

            "Collision_Free":
                collision_free,

            "Planning_Status":
                status,

            "Raw_Data_Modified":
                False
        })

        collision_records.append({

            **identity,

            "Parent_Original_Distinct":
                parent_collision["Original_Distinct_Keys"],

            "Parent_Standardised_Distinct":
                parent_collision["Standardised_Distinct_Keys"],

            "Parent_Collision_Count":
                parent_collision["Collision_Count"],

            "Parent_Collision_Examples":
                parent_collision["Collision_Examples"],

            "Child_Original_Distinct":
                child_collision["Original_Distinct_Keys"],

            "Child_Standardised_Distinct":
                child_collision["Standardised_Distinct_Keys"],

            "Child_Collision_Count":
                child_collision["Collision_Count"],

            "Child_Collision_Examples":
                child_collision["Collision_Examples"],

            "Collision_Free":
                collision_free
        })

        relationship_result = {

            **identity,

            **after,

            "Original_Match_Rate":
                before["Match_Rate_Percentage"],

            "Required_Transformation":
                "Remove integer decimal suffix",

            "Validation_Status":
                status,

            "Approval_Source":
                "Stage 2.7.2",

            "Approved_For_SQL_Model":
                False,

            "Conditional_Approval":
                eligible,

            "Raw_Data_Modified":
                False
        }

        if eligible:

            recovered.append(
                relationship_result
            )

        else:

            unresolved.append(
                relationship_result
            )

        print(

            f"[{number}/{len(diagnostics)}] "

            f"{parent_table} -> {child_table}: "

            f"{status}"
        )

    except Exception as error:

        unresolved.append({

            **identity,

            "Validation_Status":
                "Investigation error",

            "Review_Notes":
                str(error),

            "Conditional_Approval":
                False,

            "Approved_For_SQL_Model":
                False
        })

        print(
            f"ERROR: {parent_table} -> "
            f"{child_table}: {error}"
        )


# ============================================================
# 9. CREATE STANDARDISATION OUTPUTS
# ============================================================

rules_df = pd.DataFrame(rules)

collision_df = pd.DataFrame(collision_records)

recovered_df = pd.DataFrame(recovered)

unresolved_df = pd.DataFrame(unresolved)

if recovered_df.empty:

    recovered_df = pd.DataFrame(
        columns=relationship_columns + [
            "Validation_Status",
            "Conditional_Approval",
            "Approved_For_SQL_Model"
        ]
    )

if unresolved_df.empty:

    unresolved_df = pd.DataFrame(
        columns=relationship_columns + [
            "Validation_Status",
            "Conditional_Approval",
            "Approved_For_SQL_Model"
        ]
    )


# ============================================================
# 10. CONSOLIDATE THE RELATIONSHIP REGISTER
# ============================================================

# Retain all original candidates, including unresolved
# relationships, for a complete audit trail.

register = validation.copy()

register["Model_Status"] = "Pending review"

register["Conditional_Approval"] = False

register["Approved_For_SQL_Model"] = False

register["Required_Transformation"] = "None"

register["Standardised_Match_Rate"] = pd.NA

register["Final_Review_Notes"] = ""

approved_lookup = {

    tuple(row[column] for column in relationship_columns)

    for _, row in approved.iterrows()
}

recovered_lookup = {

    tuple(row[column] for column in relationship_columns): row

    for _, row in recovered_df.iterrows()
}

unresolved_lookup = {

    tuple(row[column] for column in relationship_columns): row

    for _, row in unresolved_df.iterrows()
}

for index, row in register.iterrows():

    key = tuple(

        row[column]

        for column in relationship_columns
    )

    if key in approved_lookup:

        register.loc[index, "Model_Status"] = (
            "Approved - existing"
        )

        register.loc[
            index,
            "Approved_For_SQL_Model"
        ] = True

    elif key in recovered_lookup:

        recovered_row = recovered_lookup[key]

        register.loc[index, "Model_Status"] = (
            "Conditionally approved - transformation required"
        )

        register.loc[
            index,
            "Conditional_Approval"
        ] = True

        register.loc[
            index,
            "Required_Transformation"
        ] = "Remove integer decimal suffix"

        register.loc[
            index,
            "Standardised_Match_Rate"
        ] = recovered_row["Match_Rate_Percentage"]

        register.loc[
            index,
            "Final_Review_Notes"
        ] = (
            "Revalidate after Stage 3 transformation."
        )

    elif key in unresolved_lookup:

        unresolved_row = unresolved_lookup[key]

        register.loc[
            index,
            "Model_Status"
        ] = unresolved_row["Validation_Status"]

        register.loc[
            index,
            "Standardised_Match_Rate"
        ] = unresolved_row.get(
            "Match_Rate_Percentage",
            pd.NA
        )


# ============================================================
# 11. RECHECK POTENTIAL CIRCULAR DEPENDENCIES
# ============================================================

eligible_register = register[

    register["Approved_For_SQL_Model"]

    | register["Conditional_Approval"]
]

graph = defaultdict(set)

for _, row in eligible_register.iterrows():

    graph[row["Parent_Table"]].add(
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


register["Circular_Dependency_Flag"] = False

for index, row in eligible_register.iterrows():

    register.loc[
        index,
        "Circular_Dependency_Flag"
    ] = has_path(

        row["Child_Table"],

        row["Parent_Table"]
    )

cycle_count = int(

    register["Circular_Dependency_Flag"].sum()
)


# ============================================================
# 12. TABLE CONNECTIVITY ASSESSMENT
# ============================================================

connected_before = set(

    approved["Parent_Table"]

).union(

    approved["Child_Table"]
)

potentially_connected = set(

    eligible_register["Parent_Table"]

).union(

    eligible_register["Child_Table"]
)

newly_connected = sorted(

    potentially_connected - connected_before
)

remaining_tables = sorted(

    set(raw_files) - potentially_connected
)

potential_connectivity = (

    len(potentially_connected)

    / len(raw_files)

    * 100
)

approved_count = int(

    register["Approved_For_SQL_Model"].sum()
)

conditional_count = int(

    register["Conditional_Approval"].sum()
)

pending_count = (

    len(register)

    - approved_count

    - conditional_count
)

collision_count = (

    int((~collision_df["Collision_Free"]).sum())

    if not collision_df.empty

    else 0
)

error_count = int(

    unresolved_df["Validation_Status"]

    .eq("Investigation error")

    .sum()
)


# ============================================================
# 13. EXPORT OUTPUT FILES
# ============================================================

rules_df.to_csv(

    REFERENCE_DIR
    / "27_key_standardisation_rules.csv",

    index=False
)

collision_df.to_csv(

    REFERENCE_DIR
    / "28_key_collision_assessment.csv",

    index=False
)

recovered_df.to_csv(

    REFERENCE_DIR
    / "29_recovered_relationships.csv",

    index=False
)

unresolved_df.to_csv(

    REFERENCE_DIR
    / "30_unresolved_key_exceptions.csv",

    index=False
)

register.to_csv(

    REFERENCE_DIR
    / "31_final_enterprise_relationship_register.csv",

    index=False
)


# ============================================================
# 14. GENERATE SUMMARY REPORT
# ============================================================

summary = f"""
ENTERPRISE KEY STANDARDISATION PLANNING
========================================

PROJECT INFORMATION
-------------------
Project: Enterprise Business Health Intelligence

Total raw tables: {len(raw_files)}

STANDARDISATION INVESTIGATION
-----------------------------
Relationships investigated: {len(diagnostics)}
Standardisation rules generated: {len(rules_df)}
Collision assessments completed: {len(collision_df)}
Relationships with key collisions: {collision_count}
Conditionally recovered relationships: {len(recovered_df)}
Unresolved key exceptions: {len(unresolved_df)}
Investigation errors: {error_count}

CONSOLIDATED RELATIONSHIP REGISTER
---------------------------------
Total original relationship candidates: {len(register)}
Existing approved relationships: {approved_count}
Conditionally approved relationships: {conditional_count}
Remaining pending relationships: {pending_count}
Potential circular dependencies: {cycle_count}

TABLE CONNECTIVITY
------------------
Currently connected tables: {len(connected_before)}
Potentially connected tables: {len(potentially_connected)}
Potentially newly connected tables: {len(newly_connected)}
Remaining unconnected tables: {len(remaining_tables)}
Potential table participation rate: {potential_connectivity:.2f}%

POTENTIALLY NEWLY CONNECTED TABLES
--------------------------------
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

    "\n".join(remaining_tables)

    if remaining_tables

    else "None"
)

summary += """

STANDARDISATION REVIEW STATUS
-----------------------------
"""

if not rules_df.empty:

    summary += (

        rules_df["Planning_Status"]

        .value_counts()

        .to_string()
    )

summary += """

VALIDATION NOTES
----------------
1. Original CSV files were not modified.

2. Numeric identifiers were processed as strings
   to prevent floating-point precision loss.

3. Integer decimal suffixes were removed only
   for diagnostic and planning purposes.

4. Leading zeros were preserved.

5. Parent and child key collisions were assessed.

6. Conditionally approved relationships require
   implementation and revalidation in Stage 3.

7. Existing approved relationships must also
   be revalidated after data transformation.

8. Business rules represent proposed relationships,
   not an official source database schema.

9. Unresolved records must not be deleted
   automatically.

10. Potential Power BI filter-path ambiguity
    requires separate assessment.

11. Alternative key suggestions from Stage 2.7.1
    remain outside automatic approval.

OUTPUT FILES
------------
27_key_standardisation_rules.csv
28_key_collision_assessment.csv
29_recovered_relationships.csv
30_unresolved_key_exceptions.csv
31_final_enterprise_relationship_register.csv
32_key_standardisation_summary.txt

Stage 2.7.2 planning completed.
"""

summary_path = (

    REFERENCE_DIR

    / "32_key_standardisation_summary.txt"
)

summary_path.write_text(

    summary,

    encoding="utf-8"
)

print("\n" + summary)

load_key.cache_clear()

print("\nAll outputs saved successfully.")
print("Output directory:", REFERENCE_DIR)
