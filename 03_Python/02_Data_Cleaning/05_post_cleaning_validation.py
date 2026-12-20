
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 3.5: Post-Cleaning Relationship Validation
# ============================================================

from pathlib import Path
from functools import lru_cache
from collections import defaultdict, deque

import hashlib
import pandas as pd


# ============================================================
# 1. PROJECT DIRECTORY CONFIGURATION
# ============================================================

def find_project_root():

    candidates = [
        Path.cwd(),
        *Path(__file__).resolve().parents,
        Path(
            r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
        )
    ]

    for path in candidates:

        required_file = (
            path
            / "02_Data"
            / "Data_Quality_Reports"
            / "64_processed_dataset_manifest.csv"
        )

        if required_file.is_file():
            return path

    raise FileNotFoundError(
        "Project root could not be located."
    )


ROOT = find_project_root()

QUALITY_DIR = (
    ROOT / "02_Data" / "Data_Quality_Reports"
)

REFERENCE_DIR = (
    ROOT / "02_Data" / "Reference"
)

PROCESSED_DIR = (
    ROOT
    / "02_Data"
    / "Processed"
    / "02_Analysis_Ready"
)

QUALITY_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 65)
print("POST-CLEANING RELATIONSHIP VALIDATION")
print("=" * 65)

print("Project root:", ROOT)


# ============================================================
# 2. LOAD PREVIOUS STAGE OUTPUTS
# ============================================================

manifest = pd.read_csv(
    QUALITY_DIR
    / "64_processed_dataset_manifest.csv"
)

relationship_plan = pd.read_csv(
    QUALITY_DIR
    / "43_relationship_revalidation_plan.csv"
)

previous_validation = pd.read_csv(
    QUALITY_DIR
    / "49_identifier_relationship_validation.csv"
)

table_plan = pd.read_csv(
    QUALITY_DIR
    / "42_table_cleaning_plan.csv"
)

type_mapping = pd.read_csv(
    QUALITY_DIR
    / "58_final_data_type_mapping.csv"
)

relationship_columns = [
    "Parent_Table",
    "Parent_Key",
    "Child_Table",
    "Foreign_Key"
]

EXPECTED_TABLES = 82
EXPECTED_COLUMNS = 922
EXPECTED_RECORDS = 2270230
EXPECTED_RELATIONSHIPS = 201

if len(manifest) != EXPECTED_TABLES:
    raise ValueError("Expected 82 processed tables.")

if len(table_plan) != EXPECTED_TABLES:
    raise ValueError("Expected 82 table plans.")

if len(type_mapping) != EXPECTED_COLUMNS:
    raise ValueError("Expected 922 column mappings.")

if len(relationship_plan) != EXPECTED_RELATIONSHIPS:
    raise ValueError("Expected 201 relationship candidates.")

if len(previous_validation) != 110:
    raise ValueError("Expected 110 previous validations.")

for name, data in [
    ("Manifest", manifest),
    ("Table plan", table_plan)
]:

    if data["Table_Name"].duplicated().any():
        raise ValueError(f"{name}: duplicate table names.")

for name, data in [
    ("Relationship plan", relationship_plan),
    ("Previous validation", previous_validation)
]:

    if data.duplicated(relationship_columns).any():
        raise ValueError(f"{name}: duplicate relationships.")

if type_mapping.duplicated(
    ["Table_Name", "Column_Name"]
).any():
    raise ValueError("Duplicate column mappings.")

status_counts = (
    relationship_plan["Relationship_Status"]
    .value_counts()
    .to_dict()
)

if status_counts != {
    "Existing approved": 98,
    "Conditional": 12,
    "Pending": 91
}:
    raise ValueError("Unexpected relationship distribution.")

selected_plan = relationship_plan[
    relationship_plan["Relationship_Status"].isin(
        ["Existing approved", "Conditional"]
    )
]

selected_keys = set(
    selected_plan[relationship_columns]
    .itertuples(index=False, name=None)
)

previous_keys = set(
    previous_validation[relationship_columns]
    .itertuples(index=False, name=None)
)

if selected_keys != previous_keys:
    raise ValueError(
        "Previous and current relationship plans do not match."
    )

table_lookup = (
    table_plan.set_index("Table_Name")
    .to_dict("index")
)

type_lookup = (
    type_mapping
    .set_index(["Table_Name", "Column_Name"])
    ["Recommended_SQL_Type"]
    .to_dict()
)

previous_lookup = (
    previous_validation
    .set_index(relationship_columns)
    .to_dict("index")
)


# ============================================================
# 3. DISCOVER PROCESSED DATASETS
# ============================================================

processed_files = {
    file.stem: file
    for file in PROCESSED_DIR.glob("*.csv")
}

if len(processed_files) != EXPECTED_TABLES:

    raise ValueError(
        f"Expected 82 processed CSV files; "
        f"found {len(processed_files)}."
    )

if not (
    set(processed_files)
    == set(manifest["Table_Name"])
    == set(table_plan["Table_Name"])
    == set(type_mapping["Table_Name"])
):
    raise ValueError("Processed table names do not reconcile.")


# ============================================================
# 4. FILE INTEGRITY VERIFICATION
# ============================================================

def calculate_sha256(file_path):

    digest = hashlib.sha256()

    with open(file_path, "rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest()


integrity_records = []

print("\nVerifying processed dataset integrity...\n")

for _, row in manifest.iterrows():

    table = row["Table_Name"]

    current_hash = calculate_sha256(
        processed_files[table]
    )

    expected_hash = str(row["Processed_SHA256"])

    verified = current_hash == expected_hash

    integrity_records.append({
        "Table_Name": table,
        "Expected_SHA256": expected_hash,
        "Current_SHA256": current_hash,
        "Integrity_Verified": verified
    })

    print(
        f"{table}: "
        f"{'PASS' if verified else 'FAIL'}"
    )

integrity_df = pd.DataFrame(integrity_records)

integrity_df.to_csv(
    QUALITY_DIR
    / "68_processed_integrity_verification.csv",
    index=False
)

if not integrity_df["Integrity_Verified"].all():

    raise ValueError(
        "Processed file integrity verification failed."
    )


# ============================================================
# 5. DATA LOADING AND KEY FUNCTIONS
# ============================================================

def read_csv_safe(file_path, usecols=None):

    for encoding in ["utf-8-sig", "cp1252"]:

        try:

            return pd.read_csv(
                file_path,
                usecols=usecols,
                dtype="string",
                keep_default_na=False,
                encoding=encoding
            )

        except UnicodeDecodeError:
            continue

    raise ValueError(
        f"Unable to read {file_path.name}"
    )


@lru_cache(maxsize=24)
def load_key(table, column):

    return read_csv_safe(
        processed_files[table],
        usecols=[column]
    )[column]


def blank_mask(values):

    return (
        values.isna()
        | values.str.strip().eq("").fillna(False)
    )


def exact_key(values):

    # Preserve exact populated strings.
    # Blank and whitespace-only values are treated
    # as missing for validation purposes.

    return values.mask(
        blank_mask(values),
        pd.NA
    )


def normalised_key(values):

    return (
        values.str.strip()
        .replace("", pd.NA)
    )


def whitespace_count(values):

    return int(
        (
            values.ne(values.str.strip())
            & ~blank_mask(values)
        ).fillna(False).sum()
    )


def is_true(value):

    return str(value).strip().lower() == "true"


# ============================================================
# 6. INITIALISE VALIDATION REGISTERS
# ============================================================

primary_key_records = []
relationship_records = []
exact_join_records = []
cardinality_records = []
sql_register_records = []
exceptions = []

total_records = 0
total_columns = 0


# ============================================================
# 7. VALIDATE PRIMARY KEYS AND TABLE COVERAGE
# ============================================================

print("\nValidating enterprise primary keys...\n")

for number, (table, source) in enumerate(
    sorted(processed_files.items()),
    start=1
):

    primary_key = table_lookup[table]["Primary_Key"]

    header = read_csv_safe_header = None

    # Read only the header for schema verification.

    for encoding in ["utf-8-sig", "cp1252"]:

        try:

            header = pd.read_csv(
                source,
                nrows=0,
                encoding=encoding
            )

            break

        except UnicodeDecodeError:
            continue

    if header is None:
        raise ValueError(f"Unable to read schema: {table}")

    expected_fields = set(
        type_mapping.loc[
            type_mapping["Table_Name"] == table,
            "Column_Name"
        ]
    )

    if set(header.columns) != expected_fields:
        raise ValueError(f"Schema mismatch: {table}")

    raw_key = load_key(table, primary_key)

    exact = exact_key(raw_key)

    normalised = normalised_key(raw_key)

    row_count = len(raw_key)

    column_count = len(header.columns)

    expected_rows = int(
        table_lookup[table]["Expected_Record_Count"]
    )

    expected_columns = int(
        table_lookup[table]["Expected_Column_Count"]
    )

    if row_count != expected_rows:
        raise ValueError(f"Record count mismatch: {table}")

    if column_count != expected_columns:
        raise ValueError(f"Column count mismatch: {table}")

    missing_count = int(exact.isna().sum())

    exact_duplicates = int(
        exact.dropna().duplicated().sum()
    )

    normalised_duplicates = int(
        normalised.dropna().duplicated().sum()
    )

    exact_valid = (
        row_count > 0
        and missing_count == 0
        and exact_duplicates == 0
    )

    normalised_valid = (
        row_count > 0
        and missing_count == 0
        and normalised_duplicates == 0
    )

    sql_type = type_lookup.get(
        (table, primary_key),
        "UNMAPPED"
    )

    primary_key_records.append({
        "Table_Name": table,
        "Primary_Key": primary_key,
        "Record_Count": row_count,
        "Column_Count": column_count,
        "Missing_Primary_Keys": missing_count,
        "Exact_Duplicate_Keys": exact_duplicates,
        "Normalised_Duplicate_Keys": normalised_duplicates,
        "Whitespace_Affected_Rows": whitespace_count(raw_key),
        "Exact_Primary_Key_Valid": exact_valid,
        "Normalised_Primary_Key_Valid": normalised_valid,
        "Proposed_SQL_Type": sql_type
    })

    if not exact_valid or not normalised_valid:

        exceptions.append({
            "Parent_Table": table,
            "Parent_Key": primary_key,
            "Child_Table": "",
            "Foreign_Key": "",
            "Issue_Type": "Primary-key validation failure",
            "Priority": "Critical",
            "Details": (
                f"Missing={missing_count}; "
                f"Exact duplicates={exact_duplicates}; "
                f"Normalised duplicates={normalised_duplicates}"
            ),
            "Recommended_Action": "Investigate before SQL loading"
        })

    total_records += row_count

    total_columns += column_count

    print(
        f"[{number}/82] {table}: "
        f"{'PASS' if exact_valid and normalised_valid else 'FAIL'}"
    )


# ============================================================
# 8. RELATIONSHIP VALIDATION FUNCTION
# ============================================================

def assess_relationship(parent, child):

    parent_populated = parent.dropna()

    child_populated = child.dropna()

    parent_valid = (
        len(parent) > 0
        and parent.isna().sum() == 0
        and parent_populated.is_unique
    )

    matched_mask = child_populated.isin(
        set(parent_populated)
    )

    matched_rows = int(matched_mask.sum())

    unmatched_rows = int((~matched_mask).sum())

    child_nonblank = len(child_populated)

    match_rate = (
        matched_rows / child_nonblank * 100
        if child_nonblank else None
    )

    passed = (
        parent_valid
        and child_nonblank > 0
        and unmatched_rows == 0
    )

    if not parent_valid:

        cardinality = "Invalid parent key"

    elif child_nonblank == 0:

        cardinality = "Undetermined"

    elif child_populated.is_unique:

        cardinality = "Observed one-to-one"

    else:

        cardinality = "Observed one-to-many"

    return {
        "Parent_Key_Valid": parent_valid,
        "Parent_Missing_Count": int(parent.isna().sum()),
        "Parent_Duplicate_Count": int(
            parent_populated.duplicated().sum()
        ),
        "Child_Null_Count": int(child.isna().sum()),
        "Child_Nonblank_Count": child_nonblank,
        "Child_Distinct_Count": child_populated.nunique(),
        "Matched_Rows": matched_rows,
        "Unmatched_Rows": unmatched_rows,
        "Match_Rate": (
            round(match_rate, 6)
            if match_rate is not None else None
        ),
        "Cardinality": cardinality,
        "Passed": passed,
        "Orphan_Key_Examples": " | ".join(
            child_populated[~matched_mask]
            .drop_duplicates()
            .head(5)
            .astype(str)
        )
    }


# ============================================================
# 9. VALIDATE ENTERPRISE RELATIONSHIPS
# ============================================================

print("\nValidating 110 selected relationships...\n")

for number, (_, row) in enumerate(
    selected_plan.iterrows(),
    start=1
):

    parent_table = row["Parent_Table"]
    parent_column = row["Parent_Key"]
    child_table = row["Child_Table"]
    child_column = row["Foreign_Key"]

    previous_status = row["Relationship_Status"]

    identity = {
        "Parent_Table": parent_table,
        "Parent_Key": parent_column,
        "Child_Table": child_table,
        "Foreign_Key": child_column
    }

    identity_tuple = (
        parent_table,
        parent_column,
        child_table,
        child_column
    )

    parent_raw = load_key(
        parent_table,
        parent_column
    )

    child_raw = load_key(
        child_table,
        child_column
    )

    exact_result = assess_relationship(
        exact_key(parent_raw),
        exact_key(child_raw)
    )

    normalised_result = assess_relationship(
        normalised_key(parent_raw),
        normalised_key(child_raw)
    )

    parent_type = type_lookup.get(
        (parent_table, parent_column),
        "UNMAPPED"
    )

    child_type = type_lookup.get(
        (child_table, child_column),
        "UNMAPPED"
    )

    type_compatible = (
        parent_type == child_type == "TEXT"
    )

    exact_passed = exact_result["Passed"]

    normalised_passed = normalised_result["Passed"]

    technical_candidate = (
        exact_passed
        and normalised_passed
        and type_compatible
    )

    previous_passed = is_true(
        previous_lookup[identity_tuple][
            "Technical_Validation_Passed"
        ]
    )

    regression = (
        previous_passed
        and not normalised_passed
    )

    if technical_candidate:

        validation_status = "Technically validated"

    elif normalised_passed and not exact_passed:

        validation_status = "Exact join review required"

    elif not type_compatible:

        validation_status = "Key type compatibility review"

    else:

        validation_status = "Relationship validation failed"

    relationship_records.append({
        **identity,
        "Previous_Status": previous_status,
        "Previous_Technical_Validation_Passed": previous_passed,
        "Exact_Parent_Key_Valid":
            exact_result["Parent_Key_Valid"],
        "Normalised_Parent_Key_Valid":
            normalised_result["Parent_Key_Valid"],
        "Child_Null_Count":
            exact_result["Child_Null_Count"],
        "Child_Nonblank_Count":
            exact_result["Child_Nonblank_Count"],
        "Exact_Matched_Rows":
            exact_result["Matched_Rows"],
        "Exact_Unmatched_Rows":
            exact_result["Unmatched_Rows"],
        "Exact_Match_Rate":
            exact_result["Match_Rate"],
        "Normalised_Match_Rate":
            normalised_result["Match_Rate"],
        "Exact_Validation_Passed": exact_passed,
        "Normalised_Validation_Passed": normalised_passed,
        "Proposed_Key_Types_Compatible": type_compatible,
        "Technical_Candidate": technical_candidate,
        "Regression_Detected": regression,
        "Validation_Status": validation_status
    })

    exact_join_records.append({
        **identity,
        "Parent_SQL_Type": parent_type,
        "Child_SQL_Type": child_type,
        "Parent_Whitespace_Rows":
            whitespace_count(parent_raw),
        "Child_Whitespace_Rows":
            whitespace_count(child_raw),
        "Exact_Matched_Rows":
            exact_result["Matched_Rows"],
        "Normalised_Matched_Rows":
            normalised_result["Matched_Rows"],
        "Exact_Unmatched_Rows":
            exact_result["Unmatched_Rows"],
        "Normalised_Unmatched_Rows":
            normalised_result["Unmatched_Rows"],
        "Exact_Match_Rate":
            exact_result["Match_Rate"],
        "Normalised_Match_Rate":
            normalised_result["Match_Rate"],
        "Exact_Join_Compatible": exact_passed,
        "Whitespace_Normalisation_Required": (
            normalised_passed and not exact_passed
        ),
        "Exact_Orphan_Key_Examples":
            exact_result["Orphan_Key_Examples"],
        "Database_Engine_Test_Completed": False
    })

    cardinality_records.append({
        **identity,
        "Child_Nonblank_Count":
            exact_result["Child_Nonblank_Count"],
        "Child_Distinct_Count":
            exact_result["Child_Distinct_Count"],
        "Child_Null_Count":
            exact_result["Child_Null_Count"],
        "Exact_Observed_Cardinality":
            exact_result["Cardinality"],
        "Normalised_Observed_Cardinality":
            normalised_result["Cardinality"],
        "Referential_Integrity_Passed": exact_passed,
        "Business_Cardinality_Confirmed": False,
        "Unique_Child_Constraint_Authorised": False
    })

    if technical_candidate:

        if previous_status == "Existing approved":

            model_status = "Existing approved - revalidated"

        else:

            model_status = (
                "Recovered - final business review required"
            )

    else:

        model_status = "Withheld - technical review required"

    sql_register_records.append({
        **identity,
        "Previous_Status": previous_status,
        "Model_Status": model_status,
        "Exact_Join_Compatible": exact_passed,
        "Normalised_Join_Compatible": normalised_passed,
        "Proposed_Key_Types_Compatible": type_compatible,
        "Technical_Candidate": technical_candidate,
        "Observed_Cardinality": exact_result["Cardinality"],
        "Eligible_For_Proposed_SQL_Model": (
            technical_candidate
            and previous_status == "Existing approved"
        ),
        "Final_Business_Review_Required": (
            previous_status == "Conditional"
        ),
        "Database_Engine_Test_Completed": False,
        "Enforce_SQL_Constraint_Immediately": False
    })

    if not technical_candidate:

        exceptions.append({
            **identity,
            "Issue_Type": validation_status,
            "Priority": (
                "Critical"
                if previous_status == "Existing approved"
                else "High"
            ),
            "Details": (
                f"Exact unmatched="
                f"{exact_result['Unmatched_Rows']}; "
                f"Normalised unmatched="
                f"{normalised_result['Unmatched_Rows']}"
            ),
            "Recommended_Action": (
                "Withhold relationship until reviewed"
            )
        })

    print(
        f"[{number}/110] "
        f"{parent_table} -> {child_table}: "
        f"{validation_status}"
    )


# ============================================================
# 10. DOCUMENT PENDING RELATIONSHIPS
# ============================================================

pending_plan = relationship_plan[
    relationship_plan["Relationship_Status"] == "Pending"
]

for _, row in pending_plan.iterrows():

    identity = {
        column: row[column]
        for column in relationship_columns
    }

    sql_register_records.append({
        **identity,
        "Previous_Status": "Pending",
        "Model_Status": "Pending - not automatically enforced",
        "Exact_Join_Compatible": None,
        "Normalised_Join_Compatible": None,
        "Proposed_Key_Types_Compatible": None,
        "Technical_Candidate": False,
        "Observed_Cardinality": "Not reassessed",
        "Eligible_For_Proposed_SQL_Model": False,
        "Final_Business_Review_Required": True,
        "Database_Engine_Test_Completed": False,
        "Enforce_SQL_Constraint_Immediately": False
    })

    exceptions.append({
        **identity,
        "Issue_Type": "Previously unresolved relationship",
        "Priority": "Review",
        "Details": "Excluded from automatic enforcement",
        "Recommended_Action": (
            "Retain in relationship register for manual review"
        )
    })


# ============================================================
# 11. CREATE VALIDATION DATAFRAMES
# ============================================================

primary_df = pd.DataFrame(primary_key_records)

relationship_df = pd.DataFrame(relationship_records)

exact_df = pd.DataFrame(exact_join_records)

cardinality_df = pd.DataFrame(cardinality_records)

register_df = pd.DataFrame(sql_register_records)

exception_df = pd.DataFrame(exceptions)

technical_df = register_df[
    register_df["Technical_Candidate"]
].copy()

approved_df = register_df[
    register_df["Eligible_For_Proposed_SQL_Model"]
].copy()


# ============================================================
# 12. ENTERPRISE CONNECTIVITY ASSESSMENT
# ============================================================

def build_graph(relationships):

    directed = {
        table: set()
        for table in processed_files
    }

    undirected = {
        table: set()
        for table in processed_files
    }

    for _, row in relationships.iterrows():

        parent = row["Parent_Table"]

        child = row["Child_Table"]

        directed[parent].add(child)

        undirected[parent].add(child)

        undirected[child].add(parent)

    return directed, undirected


def connected_components(graph):

    visited = set()

    components = []

    for table in sorted(graph):

        if table in visited:
            continue

        queue = deque([table])

        visited.add(table)

        component = []

        while queue:

            current = queue.popleft()

            component.append(current)

            for neighbour in sorted(graph[current]):

                if neighbour not in visited:

                    visited.add(neighbour)

                    queue.append(neighbour)

        components.append(sorted(component))

    return components


def detect_cycle_members(graph):

    # A node is a cycle member if a directed path
    # from one of its children returns to that node.

    cycle_members = set()

    for start in graph:

        queue = deque(graph[start])

        visited = set()

        while queue:

            current = queue.popleft()

            if current == start:

                cycle_members.add(start)

                break

            if current in visited:
                continue

            visited.add(current)

            queue.extend(graph[current] - visited)

    return cycle_members


approved_directed, approved_graph = build_graph(
    approved_df
)

technical_directed, technical_graph = build_graph(
    technical_df
)

approved_components = connected_components(
    approved_graph
)

technical_components = connected_components(
    technical_graph
)

approved_cycles = detect_cycle_members(
    approved_directed
)

technical_cycles = detect_cycle_members(
    technical_directed
)

component_lookup = {}

for component_id, component in enumerate(
    technical_components,
    start=1
):

    for table in component:

        component_lookup[table] = (
            component_id,
            len(component)
        )

connectivity_records = []

for table in sorted(processed_files):

    component_id, component_size = component_lookup[table]

    connectivity_records.append({
        "Table_Name": table,
        "Business_Process":
            table_lookup[table]["Business_Process"],
        "Existing_Approved_Neighbours":
            len(approved_graph[table]),
        "Technical_Candidate_Neighbours":
            len(technical_graph[table]),
        "Participates_In_Approved_Model":
            len(approved_graph[table]) > 0,
        "Participates_In_Technical_Model":
            len(technical_graph[table]) > 0,
        "Technical_Component_ID": component_id,
        "Technical_Component_Size": component_size,
        "Approved_Model_Cycle_Member":
            table in approved_cycles,
        "Technical_Model_Cycle_Member":
            table in technical_cycles
    })

connectivity_df = pd.DataFrame(connectivity_records)

register_df["Potential_Cycle_Review_Required"] = (
    register_df["Technical_Candidate"]
    & register_df["Parent_Table"].isin(technical_cycles)
    & register_df["Child_Table"].isin(technical_cycles)
)

# Do not automatically propose cyclic relationships
# for SQL implementation.

register_df.loc[
    register_df["Potential_Cycle_Review_Required"],
    "Eligible_For_Proposed_SQL_Model"
] = False


# ============================================================
# 13. CONSOLIDATE VALIDATION RESULTS
# ============================================================

existing = relationship_df[
    relationship_df["Previous_Status"]
    == "Existing approved"
]

conditional = relationship_df[
    relationship_df["Previous_Status"]
    == "Conditional"
]

existing_passed = int(
    existing["Technical_Candidate"].sum()
)

conditional_passed = int(
    conditional["Technical_Candidate"].sum()
)

exact_passed_count = int(
    relationship_df["Exact_Validation_Passed"].sum()
)

normalised_passed_count = int(
    relationship_df["Normalised_Validation_Passed"].sum()
)

valid_primary_keys = int(
    (
        primary_df["Exact_Primary_Key_Valid"]
        & primary_df["Normalised_Primary_Key_Valid"]
    ).sum()
)

regressions = int(
    relationship_df["Regression_Detected"].sum()
)

approved_participation = int(
    connectivity_df[
        "Participates_In_Approved_Model"
    ].sum()
)

technical_participation = int(
    connectivity_df[
        "Participates_In_Technical_Model"
    ].sum()
)

critical_exceptions = int(
    exception_df["Priority"].eq("Critical").sum()
)

source_integrity_preserved = all(
    calculate_sha256(
        processed_files[row["Table_Name"]]
    ) == str(row["Processed_SHA256"])
    for _, row in manifest.iterrows()
)

register_keys = set(
    register_df[relationship_columns]
    .itertuples(index=False, name=None)
)

plan_keys = set(
    relationship_plan[relationship_columns]
    .itertuples(index=False, name=None)
)

assessment_complete = (
    len(primary_df) == EXPECTED_TABLES
    and total_records == EXPECTED_RECORDS
    and total_columns == EXPECTED_COLUMNS
    and len(relationship_df) == 110
    and len(register_df) == 201
    and len(connectivity_df) == 82
    and register_keys == plan_keys
    and not register_df.duplicated(
        relationship_columns
    ).any()
    and source_integrity_preserved
)

blocking_controls_passed = (
    assessment_complete
    and valid_primary_keys == 82
    and existing_passed == 98
    and regressions == 0
    and critical_exceptions == 0
    and len(approved_cycles) == 0
    and len(technical_cycles) == 0
)

load_key.cache_clear()


# ============================================================
# 14. EXPORT QUALITY REPORTS
# ============================================================

outputs = {
    "69_final_primary_key_validation.csv":
        primary_df,

    "70_post_cleaning_relationship_validation.csv":
        relationship_df,

    "71_exact_join_compatibility.csv":
        exact_df,

    "72_final_cardinality_assessment.csv":
        cardinality_df,

    "73_sql_relationship_register.csv":
        register_df,

    "74_relationship_validation_exceptions.csv":
        exception_df,

    "75_enterprise_connectivity_assessment.csv":
        connectivity_df
}

for filename, data in outputs.items():

    data.to_csv(
        QUALITY_DIR / filename,
        index=False
    )

    print(f"Saved: {filename}")


# ============================================================
# 15. GENERATE CONSOLIDATED SUMMARY
# ============================================================

summary = f"""
POST-CLEANING RELATIONSHIP VALIDATION
=====================================

PROJECT INFORMATION
-------------------
Project: Enterprise Business Health Intelligence

PROCESSED DATA INTEGRITY
------------------------
Processed files verified: {len(integrity_df)}

Processed source integrity preserved:
{source_integrity_preserved}

DATASET COVERAGE
----------------
Tables validated: {len(primary_df)}
Columns preserved: {total_columns}
Records preserved: {total_records:,}

PRIMARY-KEY VALIDATION
----------------------
Primary-key candidates tested: {len(primary_df)}
Valid primary-key candidates: {valid_primary_keys}
Invalid primary-key candidates:
{len(primary_df) - valid_primary_keys}

RELATIONSHIP VALIDATION
------------------------
Original relationship candidates: {len(register_df)}

Existing approved relationships tested: {len(existing)}
Existing approved relationships technically passed:
{existing_passed}

Conditional relationships tested: {len(conditional)}
Conditional relationships technically passed:
{conditional_passed}

Total technically validated relationships:
{len(technical_df)}

Pending relationships documented:
{len(pending_plan)}

Relationship regressions detected:
{regressions}

EXACT JOIN COMPATIBILITY
-------------------------
Exact join validations passed:
{exact_passed_count}

Normalised join validations passed:
{normalised_passed_count}

Relationships requiring whitespace normalisation review:
{int(exact_df["Whitespace_Normalisation_Required"].sum())}

Relationships requiring proposed key type review:
{int((~relationship_df["Proposed_Key_Types_Compatible"]).sum())}

SQL RELATIONSHIP REGISTER
--------------------------
Total register records: {len(register_df)}

Relationships eligible for proposed SQL model:
{int(register_df["Eligible_For_Proposed_SQL_Model"].sum())}

Recovered relationships requiring final business review:
{conditional_passed}

SQL constraints automatically enforced: 0

ENTERPRISE CONNECTIVITY
------------------------
Tables participating in existing approved model:
{approved_participation}

Tables participating in technical candidate model:
{technical_participation}

Technical table participation rate:
{technical_participation / 82 * 100:.2f}%

Tables without technical candidate connections:
{82 - technical_participation}

Existing approved model connected components:
{len(approved_components)}

Technical candidate model connected components:
{len(technical_components)}

Tables participating in approved-model directed cycles:
{len(approved_cycles)}

Tables participating in technical-model directed cycles:
{len(technical_cycles)}

EXCEPTION MANAGEMENT
---------------------
Total exception register records:
{len(exception_df)}

Previously pending relationship records:
{len(pending_plan)}

New technical validation exception records:
{len(exception_df) - len(pending_plan)}

Critical exceptions:
{critical_exceptions}

VALIDATION STATUS
------------------
Assessment complete:
{assessment_complete}

Blocking controls passed:
{blocking_controls_passed}

Processed datasets modified: 0

OBSERVED CARDINALITY DISTRIBUTION
---------------------------------
"""

summary += (
    cardinality_df["Exact_Observed_Cardinality"]
    .value_counts()
    .to_string()
)

summary += """

RELATIONSHIP MODEL STATUS DISTRIBUTION
---------------------------------------
"""

summary += (
    register_df["Model_Status"]
    .value_counts()
    .to_string()
)

summary += """

TABLES WITHOUT TECHNICAL CONNECTIONS
-------------------------------------
"""

unconnected = connectivity_df.loc[
    ~connectivity_df["Participates_In_Technical_Model"],
    "Table_Name"
].tolist()

summary += (
    "\n".join(unconnected)
    if unconnected else "None"
)

summary += """

METHODOLOGICAL NOTES
--------------------
1. Processed datasets were not modified.

2. Exact matching preserved populated key strings.

3. Empty and whitespace-only keys were treated as
   missing during validation.

4. Whitespace-normalised matching was assessed
   separately from exact matching.

5. No automatic identifier transformations were applied.

6. All 98 existing approved and 12 conditional
   relationships were reassessed.

7. The 91 previously pending relationships were
   documented but not automatically enforced.

8. Technical validation does not establish official
   business semantics.

9. Observed cardinality does not automatically
   establish database uniqueness constraints.

10. Recovered relationships require final business
    model review before enforcement.

11. Table participation does not necessarily mean
    that the enterprise model forms one connected graph.

12. Actual SQL collation, null handling and constraint
    compatibility require database-engine testing.

13. Final data quality certification remains pending.

OUTPUT FILES
------------
68_processed_integrity_verification.csv
69_final_primary_key_validation.csv
70_post_cleaning_relationship_validation.csv
71_exact_join_compatibility.csv
72_final_cardinality_assessment.csv
73_sql_relationship_register.csv
74_relationship_validation_exceptions.csv
75_enterprise_connectivity_assessment.csv
76_post_cleaning_validation_summary.txt
"""

summary += (
    "\nStage 3.5 completed successfully.\n"
    if blocking_controls_passed
    else "\nStage 3.5 requires further review.\n"
)

summary_path = (
    QUALITY_DIR
    / "76_post_cleaning_validation_summary.txt"
)

summary_path.write_text(
    summary,
    encoding="utf-8"
)

print("\n" + summary)
