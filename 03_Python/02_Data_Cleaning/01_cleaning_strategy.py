
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 3.1: Data Cleaning Strategy and Transformation Rules
# ============================================================

from pathlib import Path
from collections import defaultdict

import pandas as pd
import hashlib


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
            / "34_enterprise_column_dictionary.csv"
        )

        if reference_file.is_file():
            return path

    raise FileNotFoundError(
        "Project root could not be located."
    )


PROJECT_ROOT = find_project_root()

RAW_DIR = PROJECT_ROOT / "02_Data" / "Raw"

PROCESSED_DIR = PROJECT_ROOT / "02_Data" / "Processed"

REFERENCE_DIR = PROJECT_ROOT / "02_Data" / "Reference"

QUALITY_DIR = (
    PROJECT_ROOT / "02_Data" / "Data_Quality_Reports"
)

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
QUALITY_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 65)
print("ENTERPRISE DATA CLEANING STRATEGY")
print("=" * 65)

print("Project root:", PROJECT_ROOT)


# ============================================================
# 2. LOAD ENTERPRISE METADATA
# ============================================================

tables = pd.read_csv(
    REFERENCE_DIR
    / "33_enterprise_table_dictionary.csv"
)

columns = pd.read_csv(
    REFERENCE_DIR
    / "34_enterprise_column_dictionary.csv"
)

requirements = pd.read_csv(
    REFERENCE_DIR
    / "36_data_cleaning_requirements.csv"
)

relationships = pd.read_csv(
    REFERENCE_DIR
    / "31_final_enterprise_relationship_register.csv"
)

standardisation = pd.read_csv(
    REFERENCE_DIR
    / "27_key_standardisation_rules.csv"
)


def is_true(value):

    return str(value).strip().lower() == "true"


# ============================================================
# 3. VALIDATE INPUT METADATA
# ============================================================

expected_tables = 82
expected_columns = 922
expected_records = 2270230

if len(tables) != expected_tables:

    raise ValueError(
        "Table dictionary count does not match "
        "the established dataset inventory."
    )

if len(columns) != expected_columns:

    raise ValueError(
        "Column dictionary count does not match "
        "the established dataset inventory."
    )

if tables["Record_Count"].sum() != expected_records:

    raise ValueError(
        "Record count does not match "
        "the established dataset inventory."
    )

if tables["Table_Name"].duplicated().any():

    raise ValueError(
        "Duplicate table metadata detected."
    )

if columns.duplicated(
    ["Table_Name", "Column_Name"]
).any():

    raise ValueError(
        "Duplicate column metadata detected."
    )

if set(columns["Table_Name"]) != set(tables["Table_Name"]):

    raise ValueError(
        "Table and column metadata do not reconcile."
    )

if relationships.duplicated([
    "Parent_Table",
    "Parent_Key",
    "Child_Table",
    "Foreign_Key"
]).any():

    raise ValueError(
        "Duplicate relationship definitions detected."
    )

print("Input metadata validation passed.")


# ============================================================
# 4. CREATE RAW DATA INTEGRITY MANIFEST
# ============================================================

def calculate_sha256(file_path):

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            sha256.update(block)

    return sha256.hexdigest()


raw_files = {}

for file in RAW_DIR.rglob("*.csv"):

    if file.stem in raw_files:

        raise ValueError(
            f"Duplicate raw table: {file.stem}"
        )

    raw_files[file.stem] = file

if len(raw_files) != expected_tables:

    raise ValueError(
        f"Expected 82 raw tables, "
        f"found {len(raw_files)}."
    )

if set(raw_files) != set(tables["Table_Name"]):

    raise ValueError(
        "Raw filenames do not reconcile "
        "with the table dictionary."
    )

raw_manifest = []

print("\nCreating raw data integrity manifest...\n")

for number, (table, file_path) in enumerate(
    sorted(raw_files.items()),
    start=1
):

    print(
        f"[{number}/{len(raw_files)}] "
        f"Hashing {table}"
    )

    raw_manifest.append({

        "Table_Name": table,

        "Source_File": str(
            file_path.relative_to(RAW_DIR)
        ),

        "File_Size_Bytes":
            file_path.stat().st_size,

        "SHA256":
            calculate_sha256(file_path),

        "Protection_Policy":
            "Preserve original file",

        "Source_Data_Modified":
            False
    })

manifest_df = pd.DataFrame(raw_manifest)


# ============================================================
# 5. IDENTIFIER TRANSFORMATION LOOKUP
# ============================================================

identifier_rules = defaultdict(set)

conditional_relationships = relationships[
    relationships["Conditional_Approval"].map(is_true)
]

conditional_keys = set(

    conditional_relationships[[
        "Parent_Table",
        "Parent_Key",
        "Child_Table",
        "Foreign_Key"
    ]].itertuples(index=False, name=None)
)

for _, row in standardisation.iterrows():

    if row["Planning_Status"] != "Conditionally approved":

        continue

    relationship_key = (

        row["Parent_Table"],

        row["Parent_Key"],

        row["Child_Table"],

        row["Foreign_Key"]
    )

    if relationship_key not in conditional_keys:

        raise ValueError(
            "Standardisation rule does not match "
            "a conditional relationship."
        )

    if row["Parent_Changed_Rows"] > 0:

        identifier_rules[(
            row["Parent_Table"],
            row["Parent_Key"]
        )].add(
            "Remove integer decimal suffix"
        )

    if row["Child_Changed_Rows"] > 0:

        identifier_rules[(
            row["Child_Table"],
            row["Foreign_Key"]
        )].add(
            "Remove integer decimal suffix"
        )

known_columns = set(

    columns[[
        "Table_Name",
        "Column_Name"
    ]].itertuples(index=False, name=None)
)

unknown_rule_columns = (

    set(identifier_rules) - known_columns
)

if unknown_rule_columns:

    raise ValueError(
        f"Unknown transformation columns: "
        f"{unknown_rule_columns}"
    )


# ============================================================
# 6. BUILD DATA QUALITY REQUIREMENT LOOKUP
# ============================================================

requirement_lookup = defaultdict(list)

for _, row in requirements.iterrows():

    key = (
        row["Table_Name"],
        row["Column_Name"]
    )

    requirement_lookup[key].append({

        "Issue_Type": row["Issue_Type"],

        "Priority": row["Priority"]
    })

priority_rank = {

    "Critical": 3,

    "High": 2,

    "Medium": 1,

    "Low": 0
}


# ============================================================
# 7. CREATE COLUMN-LEVEL TRANSFORMATION POLICIES
# ============================================================

transformation_policies = []

for _, row in columns.iterrows():

    table = row["Table_Name"]

    column = row["Column_Name"]

    inferred_type = row["Inferred_Data_Type"]

    key_role = str(row["Key_Role"])

    missing_count = int(row["Missing_Count"])

    key = (table, column)

    is_primary_key = (
        "Primary key" in key_role
    )

    is_foreign_key = (
        "Foreign key" in key_role
    )

    is_identifier = (

        inferred_type == "Identifier"

        or is_primary_key

        or is_foreign_key
    )

    has_standardisation = (
        key in identifier_rules
    )

    issues = requirement_lookup.get(
        key, []
    )

    priorities = [

        issue["Priority"]

        for issue in issues
    ]

    priority = max(

        priorities,

        key=lambda value:
            priority_rank.get(value, -1)

    ) if priorities else "Low"

    # --------------------------------------------------------
    # Identifier policy
    # --------------------------------------------------------

    if is_identifier:

        target_type = "TEXT"

        if has_standardisation:

            action = (
                "Controlled integer decimal "
                "suffix removal"
            )

            review_status = (
                "Conditional - validate before applying"
            )

            priority = "Critical"

        else:

            action = "Preserve identifier representation"

            review_status = "Preserve"

        precision_policy = (
            "Preserve leading zeros; "
            "no floating-point conversion"
        )

    # --------------------------------------------------------
    # Decimal policy
    # --------------------------------------------------------

    elif inferred_type == "Decimal candidate":

        target_type = "DECIMAL"

        action = "Validate decimal representation"

        review_status = "Precision review required"

        precision_policy = (
            "Preserve exact decimal values; "
            "avoid binary floating-point conversion "
            "for financial attributes"
        )

    # --------------------------------------------------------
    # Integer policy
    # --------------------------------------------------------

    elif inferred_type == "Integer candidate":

        target_type = "BIGINT"

        action = "Validate integer representation"

        review_status = "Range validation required"

        precision_policy = (
            "Check integer range before SQL conversion"
        )

    # --------------------------------------------------------
    # Date policy
    # --------------------------------------------------------

    elif inferred_type == "Date candidate":

        target_type = "DATE"

        action = "Validate and plan ISO date conversion"

        review_status = "Source date format review required"

        precision_policy = "Preserve calendar date"

    # --------------------------------------------------------
    # Timestamp policy
    # --------------------------------------------------------

    elif inferred_type == "Timestamp candidate":

        target_type = "TIMESTAMP"

        action = "Validate timestamp representation"

        review_status = "Timestamp format review required"

        precision_policy = (
            "Preserve time, fractional seconds "
            "and timezone information"
        )

    # --------------------------------------------------------
    # Boolean policy
    # --------------------------------------------------------

    elif inferred_type == "Boolean candidate":

        target_type = "BOOLEAN"

        action = "Validate Boolean value mapping"

        review_status = "Business meaning review required"

        precision_policy = "Preserve logical meaning"

    # --------------------------------------------------------
    # Categorical policy
    # --------------------------------------------------------

    elif inferred_type == "Categorical text":

        target_type = "TEXT"

        action = "Preserve business categories"

        review_status = "Category review if required"

        precision_policy = (
            "Do not merge distinct category values"
        )

    # --------------------------------------------------------
    # Undetermined attributes
    # --------------------------------------------------------

    elif inferred_type == "Undetermined":

        target_type = "TEXT"

        action = "Preserve source values"

        review_status = "Data type investigation required"

        precision_policy = (
            "Do not infer unavailable information"
        )

    # --------------------------------------------------------
    # General text policy
    # --------------------------------------------------------

    else:

        target_type = "TEXT"

        action = "Preserve source text"

        review_status = "Preserve"

        precision_policy = "Preserve original text meaning"

    # --------------------------------------------------------
    # Missing-value policy
    # --------------------------------------------------------

    if is_primary_key:

        missing_policy = (
            "Missing values prohibited; "
            "investigate and report"
        )

    elif is_foreign_key:

        missing_policy = (
            "Preserve nulls; confirm relationship "
            "optionality before enforcement"
        )

    else:

        missing_policy = (
            "Preserve missing values; "
            "no automatic imputation"
        )

    transformation_policies.append({

        "Table_Name": table,

        "Business_Process":
            row["Business_Process"],

        "Column_Name": column,

        "Key_Role": key_role,

        "Inferred_Data_Type": inferred_type,

        "Proposed_Target_Type": target_type,

        "Transformation_Action": action,

        "Missing_Value_Policy": missing_policy,

        "Precision_Policy": precision_policy,

        "Whitespace_Policy":
            "Review before trimming; "
            "check identifier collisions",

        "Missing_Count_Before":
            missing_count,

        "Missing_Percentage_Before":
            row["Missing_Percentage"],

        "Identifier_Standardisation_Required":
            has_standardisation,

        "Automatic_Imputation_Allowed":
            False,

        "Automatic_Row_Deletion_Allowed":
            False,

        "Review_Priority":
            priority,

        "Review_Status":
            review_status,

        "Implementation_Status":
            "Not yet implemented"
    })

policies_df = pd.DataFrame(
    transformation_policies
)


# ============================================================
# 8. CREATE TABLE-LEVEL CLEANING PLAN
# ============================================================

table_cleaning_plan = []

for _, row in tables.iterrows():

    table = row["Table_Name"]

    table_policies = policies_df[
        policies_df["Table_Name"] == table
    ]

    table_requirements = requirements[
        requirements["Table_Name"] == table
    ]

    table_cleaning_plan.append({

        "Table_Name": table,

        "Business_Process":
            row["Business_Process"],

        "Expected_Record_Count":
            int(row["Record_Count"]),

        "Expected_Column_Count":
            int(row["Column_Count"]),

        "Primary_Key":
            row["Primary_Key_Candidate"],

        "Primary_Key_Valid_Before":
            row["Primary_Key_Valid"],

        "Missing_Cells_Before":
            int(row["Missing_Cells"]),

        "Missing_Percentage_Before":
            row["Missing_Percentage"],

        "Exact_Duplicate_Rows_Before":
            int(row["Exact_Duplicate_Rows"]),

        "Cleaning_Requirements":
            len(table_requirements),

        "Identifier_Columns_To_Standardise":
            int(
                table_policies[
                    "Identifier_Standardisation_Required"
                ].sum()
            ),

        "Critical_Requirements":
            int(
                table_requirements["Priority"]
                .eq("Critical").sum()
            ),

        "High_Requirements":
            int(
                table_requirements["Priority"]
                .eq("High").sum()
            ),

        "Expected_Processed_File":
            f"{table}.csv",

        "Record_Preservation_Required":
            True,

        "Primary_Key_Revalidation_Required":
            True,

        "Processing_Status":
            "Pending transformation"
    })

table_plan_df = pd.DataFrame(
    table_cleaning_plan
)


# ============================================================
# 9. RELATIONSHIP REVALIDATION PLAN
# ============================================================

relationship_plan = []

for _, row in relationships.iterrows():

    approved = is_true(
        row["Approved_For_SQL_Model"]
    )

    conditional = is_true(
        row["Conditional_Approval"]
    )

    if approved:

        status = "Existing approved"

        action = (
            "Revalidate after all transformations"
        )

    elif conditional:

        status = "Conditional"

        action = (
            "Validate transformed identifiers, "
            "collisions and referential integrity"
        )

    else:

        status = "Pending"

        action = (
            "Retain in exception register; "
            "do not enforce automatically"
        )

    relationship_plan.append({

        "Parent_Table":
            row["Parent_Table"],

        "Parent_Key":
            row["Parent_Key"],

        "Child_Table":
            row["Child_Table"],

        "Foreign_Key":
            row["Foreign_Key"],

        "Relationship_Status":
            status,

        "Required_Transformation":
            row.get(
                "Required_Transformation",
                "None"
            ),

        "Validation_Action":
            action,

        "Post_Cleaning_Validation_Required":
            approved or conditional,

        "Enforce_In_SQL_Immediately":
            False,

        "Implementation_Status":
            "Pending"
    })

relationship_plan_df = pd.DataFrame(
    relationship_plan
)


# ============================================================
# 10. ENTERPRISE DATA QUALITY ACCEPTANCE CRITERIA
# ============================================================

acceptance_criteria = [

    (
        "DQ001",
        "Raw data integrity",
        "All 82 source file hashes unchanged",
        "Critical"
    ),

    (
        "DQ002",
        "Table completeness",
        "82 processed tables",
        "Critical"
    ),

    (
        "DQ003",
        "Column completeness",
        "922 source columns preserved",
        "Critical"
    ),

    (
        "DQ004",
        "Record completeness",
        "2,270,230 records preserved",
        "Critical"
    ),

    (
        "DQ005",
        "Primary-key completeness",
        "Zero missing primary keys",
        "Critical"
    ),

    (
        "DQ006",
        "Primary-key uniqueness",
        "Zero duplicate primary keys",
        "Critical"
    ),

    (
        "DQ007",
        "Identifier integrity",
        "No unapproved key transformations",
        "Critical"
    ),

    (
        "DQ008",
        "Relationship integrity",
        "All approved relationships revalidated",
        "Critical"
    ),

    (
        "DQ009",
        "Conditional relationships",
        "Each relationship validated or withheld",
        "High"
    ),

    (
        "DQ010",
        "Financial precision",
        "No unintended monetary precision loss",
        "Critical"
    ),

    (
        "DQ011",
        "Missing-value integrity",
        "No unapproved missing-value imputation",
        "High"
    ),

    (
        "DQ012",
        "Duplicate records",
        "No unapproved duplicate removal",
        "High"
    ),

    (
        "DQ013",
        "Date integrity",
        "No silent loss of valid dates",
        "High"
    ),

    (
        "DQ014",
        "Exception management",
        "All unresolved issues documented",
        "High"
    ),

    (
        "DQ015",
        "Transformation auditability",
        "All applied transformations logged",
        "Critical"
    ),

    (
        "DQ016",
        "Processing errors",
        "Zero unresolved processing errors",
        "Critical"
    )
]

acceptance_df = pd.DataFrame(

    acceptance_criteria,

    columns=[

        "Control_ID",

        "Quality_Dimension",

        "Acceptance_Criterion",

        "Priority"
    ]
)

acceptance_df["Validation_Status"] = (
    "Not yet tested"
)


# ============================================================
# 11. VALIDATE CLEANING PLAN COMPLETENESS
# ============================================================

policy_count = len(policies_df)

table_count = len(table_plan_df)

planned_records = int(

    table_plan_df[
        "Expected_Record_Count"
    ].sum()
)

standardisation_columns = int(

    policies_df[
        "Identifier_Standardisation_Required"
    ].sum()
)

approved_count = int(

    relationship_plan_df[
        "Relationship_Status"
    ].eq("Existing approved").sum()
)

conditional_count = int(

    relationship_plan_df[
        "Relationship_Status"
    ].eq("Conditional").sum()
)

pending_count = int(

    relationship_plan_df[
        "Relationship_Status"
    ].eq("Pending").sum()
)

relationships_to_revalidate = int(

    relationship_plan_df[
        "Post_Cleaning_Validation_Required"
    ].sum()
)

plan_complete = (

    table_count == expected_tables

    and policy_count == expected_columns

    and planned_records == expected_records

    and len(manifest_df) == expected_tables

    and len(relationship_plan_df) == 201

    and approved_count == 98

    and conditional_count == 12

    and pending_count == 91

    and not policies_df.duplicated(
        ["Table_Name", "Column_Name"]
    ).any()
)


# ============================================================
# 12. EXPORT STRATEGY FILES
# ============================================================

outputs = {

    "40_raw_data_integrity_manifest.csv":
        manifest_df,

    "41_column_transformation_policy.csv":
        policies_df,

    "42_table_cleaning_plan.csv":
        table_plan_df,

    "43_relationship_revalidation_plan.csv":
        relationship_plan_df,

    "44_data_quality_acceptance_criteria.csv":
        acceptance_df
}

for filename, data in outputs.items():

    data.to_csv(

        QUALITY_DIR / filename,

        index=False
    )

    print(f"Saved: {filename}")


# ============================================================
# 13. GENERATE CLEANING STRATEGY SUMMARY
# ============================================================

summary = f"""
ENTERPRISE DATA CLEANING STRATEGY
=================================

PROJECT INFORMATION
-------------------
Project: Enterprise Business Health Intelligence

DATASET BASELINE
----------------
Raw tables: {len(raw_files)}
Planned processed tables: {table_count}
Column transformation policies: {policy_count}
Records to preserve: {planned_records:,}
Original cleaning requirements: {len(requirements)}

RAW DATA PROTECTION
-------------------
Source files fingerprinted: {len(manifest_df)}
Hash algorithm: SHA-256
Raw files modified: 0

IDENTIFIER STANDARDISATION
---------------------------
Columns requiring controlled standardisation:
{standardisation_columns}

RELATIONSHIP VALIDATION PLAN
----------------------------
Existing approved relationships: {approved_count}
Conditional relationships: {conditional_count}
Pending relationships: {pending_count}
Relationships requiring revalidation:
{relationships_to_revalidate}

DATA QUALITY CONTROLS
---------------------
Acceptance criteria established: {len(acceptance_df)}
Automatic missing-value imputation: Disabled
Automatic row deletion: Disabled
Financial precision protection: Required

STRATEGY VALIDATION
-------------------
Table count reconciled:
{table_count == expected_tables}

Column count reconciled:
{policy_count == expected_columns}

Record count reconciled:
{planned_records == expected_records}

Cleaning strategy complete: {plan_complete}

TRANSFORMATION POLICY DISTRIBUTION
-----------------------------------
"""

summary += (

    policies_df["Transformation_Action"]

    .value_counts()

    .to_string()
)

summary += """

REVIEW PRIORITY DISTRIBUTION
----------------------------
"""

summary += (

    policies_df["Review_Priority"]

    .value_counts()

    .to_string()
)

summary += """

PROPOSED TARGET DATA TYPES
---------------------------
"""

summary += (

    policies_df["Proposed_Target_Type"]

    .value_counts()

    .to_string()
)

summary += """

METHODOLOGICAL NOTES
--------------------
1. Original source files were not modified.

2. SHA-256 fingerprints establish a source
   integrity baseline for later comparison.

3. Transformation policies are planning rules,
   not completed transformations.

4. Missing values will not be automatically
   replaced with zero or estimated values.

5. Conditional identifier transformations
   require collision and integrity validation.

6. All existing approved relationships must
   be revalidated after cleaning.

7. Pending relationships will not be enforced
   automatically.

8. Financial values require precision checks.

9. Inferred data types remain provisional.

10. Data quality acceptance criteria have
    been defined but not yet tested.

OUTPUT FILES
------------
40_raw_data_integrity_manifest.csv
41_column_transformation_policy.csv
42_table_cleaning_plan.csv
43_relationship_revalidation_plan.csv
44_data_quality_acceptance_criteria.csv
45_data_cleaning_strategy_summary.txt
"""

summary += (

    "\nStage 3.1 planning completed successfully.\n"

    if plan_complete

    else "\nStage 3.1 requires further review.\n"
)

summary_path = (

    QUALITY_DIR

    / "45_data_cleaning_strategy_summary.txt"
)

summary_path.write_text(

    summary,

    encoding="utf-8"
)

print("\n" + summary)

print("Output directory:", QUALITY_DIR)
