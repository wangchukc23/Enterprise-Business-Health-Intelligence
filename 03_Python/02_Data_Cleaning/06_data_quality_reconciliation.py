
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 3.6: Enterprise Data Quality Reconciliation
# ============================================================

from pathlib import Path
from datetime import date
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

RAW_DIR = ROOT / "02_Data" / "Raw"

REFERENCE_DIR = ROOT / "02_Data" / "Reference"

QUALITY_DIR = (
    ROOT / "02_Data" / "Data_Quality_Reports"
)

PROCESSED_DIR = (
    ROOT
    / "02_Data"
    / "Processed"
    / "02_Analysis_Ready"
)

EXPECTED_TABLES = 82
EXPECTED_COLUMNS = 922
EXPECTED_RECORDS = 2270230
EXPECTED_CELLS = 28842985
EXPECTED_MISSING = 1050272
EXPECTED_IDENTIFIER_CHANGES = 1119239

print("=" * 70)
print("ENTERPRISE DATA QUALITY RECONCILIATION")
print("=" * 70)

print("Project root:", ROOT)


# ============================================================
# 2. LOAD PREVIOUS STAGE EVIDENCE
# ============================================================

def load_report(filename):

    return pd.read_csv(
        QUALITY_DIR / filename,
        keep_default_na=False
    )


raw_manifest = load_report(
    "40_raw_data_integrity_manifest.csv"
)

policies = load_report(
    "41_column_transformation_policy.csv"
)

table_plan = load_report(
    "42_table_cleaning_plan.csv"
)

acceptance_criteria = load_report(
    "44_data_quality_acceptance_criteria.csv"
)

identifier_log = load_report(
    "47_identifier_transformation_log.csv"
)

type_mapping = load_report(
    "58_final_data_type_mapping.csv"
)

treatment_rules = load_report(
    "59_data_type_treatment_rules.csv"
)

transformation_log = load_report(
    "63_enterprise_transformation_log.csv"
)

processed_manifest = load_report(
    "64_processed_dataset_manifest.csv"
)

primary_validation = load_report(
    "69_final_primary_key_validation.csv"
)

relationship_validation = load_report(
    "70_post_cleaning_relationship_validation.csv"
)

relationship_register = load_report(
    "73_sql_relationship_register.csv"
)

relationship_exceptions = load_report(
    "74_relationship_validation_exceptions.csv"
)

standardisation_rules = pd.read_csv(
    REFERENCE_DIR
    / "27_key_standardisation_rules.csv",
    keep_default_na=False
)


def is_true(value):

    return str(value).strip().lower() == "true"


def column_keys(data):

    return set(
        data[["Table_Name", "Column_Name"]]
        .itertuples(index=False, name=None)
    )


# ============================================================
# 3. VALIDATE METADATA COMPLETENESS
# ============================================================

for name, data in [

    ("Raw manifest", raw_manifest),
    ("Processed manifest", processed_manifest),
    ("Table plan", table_plan),
    ("Primary validation", primary_validation)
]:

    if len(data) != EXPECTED_TABLES:

        raise ValueError(
            f"{name}: expected 82 records."
        )

    if data["Table_Name"].duplicated().any():

        raise ValueError(
            f"{name}: duplicate table names."
        )


for name, data in [

    ("Column policies", policies),
    ("Type mapping", type_mapping),
    ("Treatment rules", treatment_rules),
    ("Transformation log", transformation_log)
]:

    if len(data) != EXPECTED_COLUMNS:

        raise ValueError(
            f"{name}: expected 922 records."
        )

    if data.duplicated(
        ["Table_Name", "Column_Name"]
    ).any():

        raise ValueError(
            f"{name}: duplicate column records."
        )


if not (

    column_keys(policies)

    == column_keys(type_mapping)

    == column_keys(treatment_rules)

    == column_keys(transformation_log)
):

    raise ValueError(
        "Column metadata files do not reconcile."
    )


if len(acceptance_criteria) != 16:

    raise ValueError(
        "Expected 16 acceptance controls."
    )


expected_control_ids = {
    f"DQ{i:03d}" for i in range(1, 17)
}

if set(
    acceptance_criteria["Control_ID"]
) != expected_control_ids:

    raise ValueError(
        "Unexpected acceptance control identifiers."
    )


if len(identifier_log) != 12:

    raise ValueError(
        "Expected 12 identifier transformation records."
    )


if identifier_log.duplicated(
    ["Table_Name", "Column_Name"]
).any():

    raise ValueError(
        "Duplicate identifier transformation records."
    )


# ============================================================
# 4. BUILD METADATA LOOKUPS
# ============================================================

table_lookup = (
    table_plan
    .set_index("Table_Name")
    .to_dict("index")
)

type_lookup = (
    type_mapping
    .set_index(["Table_Name", "Column_Name"])
    .to_dict("index")
)

rule_lookup = (
    treatment_rules
    .set_index(["Table_Name", "Column_Name"])
    .to_dict("index")
)

identifier_lookup = (
    identifier_log
    .set_index(["Table_Name", "Column_Name"])
    .to_dict("index")
)

transformation_lookup = (
    transformation_log
    .set_index(["Table_Name", "Column_Name"])
    .to_dict("index")
)


# ============================================================
# 5. VERIFY AUTHORISED IDENTIFIER RULES
# ============================================================

authorised_identifier_columns = set(

    policies.loc[

        policies[
            "Identifier_Standardisation_Required"
        ].map(is_true),

        ["Table_Name", "Column_Name"]

    ].itertuples(index=False, name=None)
)

planned_identifier_columns = set()

approved_rules = standardisation_rules[

    standardisation_rules["Planning_Status"]

    == "Conditionally approved"
]

for _, row in approved_rules.iterrows():

    if int(row["Parent_Changed_Rows"]) > 0:

        planned_identifier_columns.add((
            row["Parent_Table"],
            row["Parent_Key"]
        ))

    if int(row["Child_Changed_Rows"]) > 0:

        planned_identifier_columns.add((
            row["Child_Table"],
            row["Foreign_Key"]
        ))


if not (

    authorised_identifier_columns

    == planned_identifier_columns

    == set(identifier_lookup)
):

    raise ValueError(
        "Authorised identifier rules do not reconcile."
    )


if len(authorised_identifier_columns) != 12:

    raise ValueError(
        "Expected 12 authorised identifier columns."
    )

print("Metadata and transformation rules verified.")


# ============================================================
# 6. DISCOVER RAW AND PROCESSED DATASETS
# ============================================================

raw_files = {}

for file in RAW_DIR.rglob("*.csv"):

    if file.stem in raw_files:

        raise ValueError(
            f"Duplicate raw table name: {file.stem}"
        )

    raw_files[file.stem] = file


processed_files = {

    file.stem: file

    for file in PROCESSED_DIR.glob("*.csv")
}


if not (

    set(raw_files)

    == set(processed_files)

    == set(raw_manifest["Table_Name"])

    == set(processed_manifest["Table_Name"])

    == set(table_plan["Table_Name"])
):

    raise ValueError(
        "Raw and processed table names do not reconcile."
    )


if len(raw_files) != EXPECTED_TABLES:

    raise ValueError(
        "Expected 82 raw and processed tables."
    )


# ============================================================
# 7. FILE INTEGRITY FUNCTIONS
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


def read_csv_safe(file_path):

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


def missing_mask(series):

    return (

        series.isna()

        | series.str.strip().eq("").fillna(False)
    )


def changed_mask(before, after):

    return (

        before.fillna("").ne(after.fillna(""))

        | before.isna().ne(after.isna())
    )


# ============================================================
# 8. VERIFY ORIGINAL AND PROCESSED FILE INTEGRITY
# ============================================================

integrity_records = []

raw_hash_lookup = (

    raw_manifest.set_index("Table_Name")

    ["SHA256"].to_dict()
)

processed_hash_lookup = (

    processed_manifest.set_index("Table_Name")

    ["Processed_SHA256"].to_dict()
)

print("\nVerifying raw and processed files...\n")

for table in sorted(raw_files):

    raw_hash = calculate_sha256(
        raw_files[table]
    )

    processed_hash = calculate_sha256(
        processed_files[table]
    )

    integrity_records.append({

        "Table_Name": table,

        "Raw_Expected_SHA256":
            raw_hash_lookup[table],

        "Raw_Current_SHA256":
            raw_hash,

        "Raw_Integrity_Verified":
            raw_hash == raw_hash_lookup[table],

        "Processed_Expected_SHA256":
            processed_hash_lookup[table],

        "Processed_Current_SHA256":
            processed_hash,

        "Processed_Integrity_Verified":
            processed_hash
            == processed_hash_lookup[table]
    })


integrity_df = pd.DataFrame(integrity_records)

integrity_df.to_csv(

    QUALITY_DIR
    / "77_source_integrity_reconciliation.csv",

    index=False
)


if not (

    integrity_df["Raw_Integrity_Verified"].all()

    and integrity_df[
        "Processed_Integrity_Verified"
    ].all()
):

    raise ValueError(
        "Source integrity verification failed."
    )


# ============================================================
# 9. INDEPENDENT TRANSFORMATION FUNCTIONS
# ============================================================

def expected_identifier(series):

    # Reproduce only the authorised transformation.
    # Do not trim whitespace or remove leading zeros.

    result = series.copy()

    mask = series.str.fullmatch(

        r"[0-9]+\.0+",

        na=False
    )

    result.loc[mask] = (

        series.loc[mask]

        .str.replace(
            r"\.0+$",
            "",
            regex=True
        )
    )

    return result


def expected_date(series):

    result = series.copy()

    populated = series[~missing_mask(series)]

    for value in populated.unique():

        stripped = value.strip()

        if pd.Series([stripped]).str.fullmatch(

            r"[0-9]{4}/[0-9]{2}/[0-9]{2}"

        ).iloc[0]:

            converted = date.fromisoformat(

                stripped.replace("/", "-")

            ).isoformat()

            leading = value[
                :len(value) - len(value.lstrip())
            ]

            trailing = value[
                len(value.rstrip()):
            ]

            result.loc[series.eq(value)] = (

                leading + converted + trailing
            )

        else:

            date.fromisoformat(stripped)

    return result


# ============================================================
# 10. INITIALISE RECONCILIATION REGISTERS
# ============================================================

table_records = []
column_records = []
authorised_records = []
numeric_records = []
missing_records = []
exceptions = []

total_cells = 0
total_records = 0
total_columns = 0

total_identifier_changes = 0
total_date_changes = 0
total_actual_changes = 0
total_unauthorised_changes = 0

total_raw_missing = 0
total_processed_missing = 0

total_empty_columns = 0


def add_exception(
    table,
    column,
    issue,
    affected_rows,
    details
):

    exceptions.append({

        "Table_Name": table,

        "Column_Name": column,

        "Issue_Type": issue,

        "Affected_Rows": affected_rows,

        "Details": details,

        "Priority": "Critical"
    })


# ============================================================
# 11. INDEPENDENT CELL-LEVEL RECONCILIATION
# ============================================================

print("\nBeginning cell-level reconciliation...\n")

for number, table in enumerate(

    sorted(raw_files),

    start=1
):

    print(f"[{number}/82] Reconciling {table}")

    raw = read_csv_safe(raw_files[table])

    processed = read_csv_safe(
        processed_files[table]
    )

    expected_rows = int(

        table_lookup[table]
        ["Expected_Record_Count"]
    )

    expected_columns = int(

        table_lookup[table]
        ["Expected_Column_Count"]
    )

    if raw.shape != processed.shape:

        raise ValueError(
            f"Raw and processed shape mismatch: {table}"
        )

    if raw.shape != (
        expected_rows,
        expected_columns
    ):

        raise ValueError(
            f"Unexpected table dimensions: {table}"
        )

    if list(raw.columns) != list(processed.columns):

        raise ValueError(
            f"Column order or schema changed: {table}"
        )

    expected_fields = {

        column

        for table_name, column in type_lookup

        if table_name == table
    }

    if set(raw.columns) != expected_fields:

        raise ValueError(
            f"Metadata schema mismatch: {table}"
        )

    rows, columns = raw.shape

    table_changes = 0

    table_unauthorised = 0

    table_raw_missing = 0

    table_processed_missing = 0

    table_missing_positions_preserved = True

    table_numeric_preserved = True

    table_temporal_preserved = True

    # --------------------------------------------------------
    # Compare each source column with the processed column
    # --------------------------------------------------------

    for column in raw.columns:

        key = (table, column)

        before = raw[column]

        after = processed[column]

        sql_type = str(

            type_lookup[key]["Recommended_SQL_Type"]
        )

        inferred_type = str(

            type_lookup[key]["Original_Inferred_Type"]
        )

        action = str(

            rule_lookup[key]["Transformation_Action"]
        )

        expected = before.copy()

        identifier_changes = 0

        date_changes = 0

        log_reconciled = True

        # ----------------------------------------------------
        # Independently reconstruct authorised changes
        # ----------------------------------------------------

        if key in authorised_identifier_columns:

            expected = expected_identifier(before)

            identifier_changes = int(

                changed_mask(before, expected).sum()
            )

            logged_changes = int(

                identifier_lookup[key]
                ["Actual_Changed_Rows"]
            )

            log_reconciled = (

                identifier_changes == logged_changes

                and is_true(

                    identifier_lookup[key]
                    ["Transformation_Applied"]
                )
            )

            if not log_reconciled:

                add_exception(

                    table,

                    column,

                    "Identifier transformation log mismatch",

                    abs(
                        identifier_changes
                        - logged_changes
                    ),

                    "Independent transformation count "
                    "does not reconcile with Stage 3.2."
                )

        if action == (
            "Convert verified year-first slash dates to ISO"
        ):

            if inferred_type != "Date candidate":

                raise ValueError(
                    f"Invalid date transformation: {key}"
                )

            if key in authorised_identifier_columns:

                raise ValueError(
                    f"Conflicting transformation rules: {key}"
                )

            expected = expected_date(before)

            date_changes = int(

                changed_mask(before, expected).sum()
            )

        logged_date_changes = int(

            transformation_lookup[key]["Changed_Cells"]
        )

        date_log_reconciled = (

            date_changes == logged_date_changes
        )

        if not date_log_reconciled:

            add_exception(

                table,

                column,

                "Stage 3.4 transformation log mismatch",

                abs(date_changes - logged_date_changes),

                "Independent date transformation count "
                "does not reconcile with Stage 3.4."
            )

        # ----------------------------------------------------
        # Compare actual and expected values
        # ----------------------------------------------------

        actual_changes = int(

            changed_mask(before, after).sum()
        )

        unauthorised_changes = int(

            changed_mask(expected, after).sum()
        )

        exact_reconciliation = (

            expected.equals(after)
        )

        if not exact_reconciliation:

            add_exception(

                table,

                column,

                "Unexpected processed values",

                unauthorised_changes,

                "Processed values differ from independently "
                "reconstructed authorised values."
            )

        # ----------------------------------------------------
        # Reconcile missing-value positions
        # ----------------------------------------------------

        before_missing_mask = missing_mask(before)

        after_missing_mask = missing_mask(after)

        raw_missing = int(
            before_missing_mask.sum()
        )

        processed_missing = int(
            after_missing_mask.sum()
        )

        missing_positions_changed = int(

            before_missing_mask.ne(
                after_missing_mask
            ).sum()
        )

        missing_positions_preserved = (

            missing_positions_changed == 0
        )

        if not missing_positions_preserved:

            table_missing_positions_preserved = False

            add_exception(

                table,

                column,

                "Missing-value positions changed",

                missing_positions_changed,

                "Potential unauthorised imputation "
                "or loss of populated values."
            )

        if processed_missing == rows:

            total_empty_columns += 1

        missing_records.append({

            "Table_Name": table,

            "Column_Name": column,

            "Raw_Missing_Count": raw_missing,

            "Processed_Missing_Count": processed_missing,

            "Missing_Count_Preserved":
                raw_missing == processed_missing,

            "Missing_Positions_Changed":
                missing_positions_changed,

            "Missing_Positions_Preserved":
                missing_positions_preserved
        })

        # ----------------------------------------------------
        # Verify exact numeric value preservation
        # ----------------------------------------------------

        if inferred_type in [

            "Decimal candidate",

            "Integer candidate"
        ]:

            numeric_preserved = before.equals(after)

            numeric_records.append({

                "Table_Name": table,

                "Column_Name": column,

                "Recommended_SQL_Type": sql_type,

                "Populated_Rows":
                    rows - raw_missing,

                "Numeric_Representations_Changed":
                    actual_changes,

                "Exact_Numeric_Text_Preserved":
                    numeric_preserved,

                "Precision_Loss_Detected":
                    not numeric_preserved
            })

            if not numeric_preserved:

                table_numeric_preserved = False

                add_exception(

                    table,

                    column,

                    "Numeric representation changed",

                    actual_changes,

                    "Numeric source text was not "
                    "preserved exactly."
                )

        # ----------------------------------------------------
        # Verify temporal value preservation
        # ----------------------------------------------------

        if inferred_type in [

            "Date candidate",

            "Timestamp candidate"
        ]:

            if not exact_reconciliation:

                table_temporal_preserved = False

        # ----------------------------------------------------
        # Record authorised transformation evidence
        # ----------------------------------------------------

        if (

            key in authorised_identifier_columns

            or date_changes > 0
        ):

            authorised_records.append({

                "Table_Name": table,

                "Column_Name": column,

                "Transformation_Type":

                    "Identifier decimal suffix removal"

                    if key in authorised_identifier_columns

                    else "Verified ISO date conversion",

                "Expected_Identifier_Changes":
                    identifier_changes,

                "Expected_Date_Changes":
                    date_changes,

                "Actual_Changed_Cells":
                    actual_changes,

                "Unexpected_Changed_Cells":
                    unauthorised_changes,

                "Transformation_Log_Reconciled":
                    log_reconciled
                    and date_log_reconciled,

                "Expected_Values_Reconciled":
                    exact_reconciliation
            })

        column_records.append({

            "Table_Name": table,

            "Column_Name": column,

            "Inferred_Data_Type": inferred_type,

            "Total_Cells_Assessed": rows,

            "Actual_Changed_Cells":
                actual_changes,

            "Expected_Identifier_Changes":
                identifier_changes,

            "Expected_Date_Changes":
                date_changes,

            "Unexpected_Changed_Cells":
                unauthorised_changes,

            "Expected_Values_Reconciled":
                exact_reconciliation,

            "Transformation_Log_Reconciled":
                log_reconciled
                and date_log_reconciled,

            "Missing_Positions_Preserved":
                missing_positions_preserved
        })

        total_identifier_changes += identifier_changes

        total_date_changes += date_changes

        total_actual_changes += actual_changes

        total_unauthorised_changes += unauthorised_changes

        table_changes += actual_changes

        table_unauthorised += unauthorised_changes

        table_raw_missing += raw_missing

        table_processed_missing += processed_missing

    # --------------------------------------------------------
    # Independently verify processed primary keys
    # --------------------------------------------------------

    primary_key = table_lookup[table]["Primary_Key"]

    pk = processed[primary_key].str.strip()

    pk = pk.replace("", pd.NA)

    primary_key_valid = (

        len(pk) > 0

        and pk.isna().sum() == 0

        and pk.is_unique
    )

    if not primary_key_valid:

        add_exception(

            table,

            primary_key,

            "Primary-key integrity failure",

            int(pk.isna().sum())
            + int(pk.dropna().duplicated().sum()),

            "Independent primary-key validation failed."
        )

    # --------------------------------------------------------
    # Verify exact duplicate rows
    # --------------------------------------------------------

    raw_duplicates = int(
        raw.duplicated().sum()
    )

    processed_duplicates = int(
        processed.duplicated().sum()
    )

    if raw_duplicates != processed_duplicates:

        add_exception(

            table,

            "",

            "Duplicate row count changed",

            abs(raw_duplicates - processed_duplicates),

            "Investigate unexpected duplicate-row changes."
        )

    # --------------------------------------------------------
    # Record table-level reconciliation
    # --------------------------------------------------------

    table_records.append({

        "Table_Name": table,

        "Business_Process":
            table_lookup[table]["Business_Process"],

        "Raw_Record_Count": len(raw),

        "Processed_Record_Count": len(processed),

        "Raw_Column_Count": len(raw.columns),

        "Processed_Column_Count":
            len(processed.columns),

        "Cells_Assessed": rows * columns,

        "Actual_Changed_Cells": table_changes,

        "Unexpected_Changed_Cells":
            table_unauthorised,

        "Raw_Missing_Cells": table_raw_missing,

        "Processed_Missing_Cells":
            table_processed_missing,

        "Raw_Duplicate_Rows": raw_duplicates,

        "Processed_Duplicate_Rows":
            processed_duplicates,

        "Record_Count_Preserved":
            len(raw) == len(processed),

        "Schema_Preserved":
            list(raw.columns)
            == list(processed.columns),

        "Missing_Positions_Preserved":
            table_missing_positions_preserved,

        "Numeric_Values_Preserved":
            table_numeric_preserved,

        "Temporal_Values_Reconciled":
            table_temporal_preserved,

        "Primary_Key_Valid":
            primary_key_valid,

        "Table_Reconciliation_Passed": (

            table_unauthorised == 0

            and table_missing_positions_preserved

            and table_numeric_preserved

            and table_temporal_preserved

            and primary_key_valid

            and raw_duplicates == processed_duplicates
        )
    })

    total_cells += rows * columns

    total_records += rows

    total_columns += columns

    total_raw_missing += table_raw_missing

    total_processed_missing += table_processed_missing

    del raw
    del processed


# ============================================================
# 12. CONSOLIDATE RECONCILIATION RESULTS
# ============================================================

table_df = pd.DataFrame(table_records)

column_df = pd.DataFrame(column_records)

authorised_df = pd.DataFrame(authorised_records)

numeric_df = pd.DataFrame(numeric_records)

missing_df = pd.DataFrame(missing_records)

exception_df = pd.DataFrame(

    exceptions,

    columns=[

        "Table_Name",

        "Column_Name",

        "Issue_Type",

        "Affected_Rows",

        "Details",

        "Priority"
    ]
)

valid_primary_keys = int(

    table_df["Primary_Key_Valid"].sum()
)

all_numeric_preserved = (

    len(numeric_df) == 203

    and numeric_df[
        "Exact_Numeric_Text_Preserved"
    ].all()
)

all_missing_preserved = (

    len(missing_df) == 922

    and missing_df[
        "Missing_Positions_Preserved"
    ].all()

    and total_raw_missing
        == total_processed_missing
        == EXPECTED_MISSING
)

all_logs_reconciled = (

    column_df[
        "Transformation_Log_Reconciled"
    ].all()
)

all_values_reconciled = (

    column_df[
        "Expected_Values_Reconciled"
    ].all()
)


# ============================================================
# 13. REVERIFY FILE INTEGRITY
# ============================================================

raw_integrity_preserved = all(

    calculate_sha256(raw_files[table])

    == raw_hash_lookup[table]

    for table in raw_files
)

processed_integrity_preserved = all(

    calculate_sha256(processed_files[table])

    == processed_hash_lookup[table]

    for table in processed_files
)


# ============================================================
# 14. RECONCILE RELATIONSHIP VALIDATION EVIDENCE
# ============================================================

relationship_columns = [

    "Parent_Table",

    "Parent_Key",

    "Child_Table",

    "Foreign_Key"
]

existing = relationship_validation[

    relationship_validation["Previous_Status"]

    == "Existing approved"
]

conditional = relationship_validation[

    relationship_validation["Previous_Status"]

    == "Conditional"
]

pending = relationship_register[

    relationship_register["Previous_Status"]

    == "Pending"
]

existing_passed = int(

    existing["Technical_Candidate"]
    .map(is_true)
    .sum()
)

conditional_passed = int(

    conditional["Technical_Candidate"]
    .map(is_true)
    .sum()
)

pending_keys = set(

    pending[relationship_columns]

    .itertuples(index=False, name=None)
)

documented_pending = relationship_exceptions[

    relationship_exceptions["Issue_Type"]

    == "Previously unresolved relationship"
]

documented_pending_keys = set(

    documented_pending[relationship_columns]

    .itertuples(index=False, name=None)
)

selected_register = relationship_register[

    relationship_register["Previous_Status"].isin(

        ["Existing approved", "Conditional"]
    )
]

relationship_evidence_valid = (

    len(relationship_validation) == 110

    and len(relationship_register) == 201

    and not relationship_validation.duplicated(
        relationship_columns
    ).any()

    and not relationship_register.duplicated(
        relationship_columns
    ).any()

    and set(

        selected_register[relationship_columns]

        .itertuples(index=False, name=None)

    ) == set(

        relationship_validation[relationship_columns]

        .itertuples(index=False, name=None)
    )

    and len(existing) == 98

    and len(conditional) == 12

    and len(pending) == 91

    and existing_passed == 98

    and conditional_passed == 12

    and pending_keys == documented_pending_keys

    and not relationship_register[
        "Enforce_SQL_Constraint_Immediately"
    ].map(is_true).any()

    and processed_integrity_preserved
)


# ============================================================
# 15. EVALUATE 16 DATA QUALITY ACCEPTANCE CONTROLS
# ============================================================

control_results = {

    "DQ001": (

        raw_integrity_preserved,

        "All 82 raw file fingerprints reverified."
    ),

    "DQ002": (

        len(table_df) == 82
        and processed_integrity_preserved,

        "All 82 processed tables verified."
    ),

    "DQ003": (

        total_columns == 922

        and table_df["Schema_Preserved"].all(),

        "Source columns and column order preserved."
    ),

    "DQ004": (

        total_records == EXPECTED_RECORDS

        and table_df[
            "Record_Count_Preserved"
        ].all(),

        "Original record counts reconciled."
    ),

    "DQ005": (

        valid_primary_keys == 82,

        "Independent primary-key checks include "
        "missing-value validation."
    ),

    "DQ006": (

        valid_primary_keys == 82,

        "Independent primary-key checks include "
        "uniqueness validation."
    ),

    "DQ007": (

        total_unauthorised_changes == 0

        and all_values_reconciled,

        "Every processed cell reconciled against "
        "authorised transformation rules."
    ),

    "DQ008": (

        relationship_evidence_valid

        and existing_passed == 98,

        "Stage 3.5 relationship evidence reconciled "
        "against unchanged processed files."
    ),

    "DQ009": (

        relationship_evidence_valid

        and conditional_passed == 12,

        "Recovered relationships technically validated; "
        "business approval remains outstanding."
    ),

    "DQ010": (

        all_numeric_preserved,

        "All 203 numeric source representations "
        "preserved exactly."
    ),

    "DQ011": (

        all_missing_preserved,

        "Missing-value positions preserved; "
        "no imputation detected."
    ),

    "DQ012": (

        table_df["Raw_Duplicate_Rows"].eq(

            table_df["Processed_Duplicate_Rows"]

        ).all()

        and all_values_reconciled,

        "Duplicate-row counts and expected "
        "source records preserved."
    ),

    "DQ013": (

        table_df[
            "Temporal_Values_Reconciled"
        ].all(),

        "Temporal values preserved or reconciled "
        "against authorised date rules."
    ),

    "DQ014": (

        relationship_evidence_valid,

        "All 91 pending relationships documented; "
        "12 recovered relationships remain under review."
    ),

    "DQ015": (

        all_logs_reconciled

        and total_identifier_changes
            == EXPECTED_IDENTIFIER_CHANGES

        and total_actual_changes
            == total_identifier_changes
            + total_date_changes,

        "Independent transformation counts reconcile "
        "with previous transformation logs."
    ),

    "DQ016": (

        exception_df.empty

        and table_df[
            "Table_Reconciliation_Passed"
        ].all(),

        "No unresolved reconciliation failures detected."
    )
}


control_records = []

for _, row in acceptance_criteria.iterrows():

    control_id = row["Control_ID"]

    passed, evidence = control_results[control_id]

    control_records.append({

        "Control_ID": control_id,

        "Quality_Dimension":
            row["Quality_Dimension"],

        "Acceptance_Criterion":
            row["Acceptance_Criterion"],

        "Priority":
            row["Priority"],

        "Validation_Status":
            "Passed" if passed else "Failed",

        "Evidence": evidence
    })


controls_df = pd.DataFrame(control_records)

controls_passed = int(

    controls_df["Validation_Status"]
    .eq("Passed")
    .sum()
)

controls_failed = len(controls_df) - controls_passed


# ============================================================
# 16. FINAL RECONCILIATION DECISION
# ============================================================

reconciliation_complete = (

    len(table_df) == 82

    and len(column_df) == 922

    and total_records == EXPECTED_RECORDS

    and total_columns == EXPECTED_COLUMNS

    and total_cells == EXPECTED_CELLS

    and len(numeric_df) == 203

    and len(missing_df) == 922

    and len(controls_df) == 16
)

blocking_controls_passed = (

    reconciliation_complete

    and controls_failed == 0

    and exception_df.empty

    and total_empty_columns == 5

    and total_unauthorised_changes == 0

    and all_values_reconciled

    and all_logs_reconciled

    and raw_integrity_preserved

    and processed_integrity_preserved
)


# ============================================================
# 17. EXPORT RECONCILIATION REPORTS
# ============================================================

outputs = {

    "78_table_level_reconciliation.csv":
        table_df,

    "79_column_level_reconciliation.csv":
        column_df,

    "80_authorised_transformation_reconciliation.csv":
        authorised_df,

    "81_numeric_value_reconciliation.csv":
        numeric_df,

    "82_missing_value_reconciliation.csv":
        missing_df,

    "83_data_quality_control_results.csv":
        controls_df,

    "84_data_quality_reconciliation_exceptions.csv":
        exception_df
}

for filename, data in outputs.items():

    data.to_csv(

        QUALITY_DIR / filename,

        index=False
    )

    print(f"Saved: {filename}")


# ============================================================
# 18. GENERATE CONSOLIDATED SUMMARY
# ============================================================

summary = f"""
ENTERPRISE DATA QUALITY RECONCILIATION
=======================================

PROJECT INFORMATION
-------------------
Project: Enterprise Business Health Intelligence

SOURCE INTEGRITY
-----------------
Raw files verified: {len(raw_files)}
Processed files verified: {len(processed_files)}

Raw source integrity preserved:
{raw_integrity_preserved}

Processed source integrity preserved:
{processed_integrity_preserved}

DATASET RECONCILIATION
-----------------------
Tables reconciled: {len(table_df)}
Columns reconciled: {total_columns}
Records reconciled: {total_records:,}
Total cells assessed: {total_cells:,}

Tables passing reconciliation:
{int(table_df["Table_Reconciliation_Passed"].sum())}

TRANSFORMATION RECONCILIATION
-------------------------------
Authorised identifier columns:
{len(authorised_identifier_columns)}

Expected identifier changes:
{EXPECTED_IDENTIFIER_CHANGES:,}

Independently reconciled identifier changes:
{total_identifier_changes:,}

Independently reconciled date changes:
{total_date_changes:,}

Actual changed cells:
{total_actual_changes:,}

Unexpected or unauthorised cell changes:
{total_unauthorised_changes:,}

All transformation logs reconciled:
{all_logs_reconciled}

All expected values reconciled:
{all_values_reconciled}

NUMERIC VALUE PRESERVATION
---------------------------
Numeric columns reconciled: {len(numeric_df)}

Numeric columns preserved exactly:
{int(numeric_df["Exact_Numeric_Text_Preserved"].sum())}

All numeric representations preserved:
{all_numeric_preserved}

MISSING-VALUE RECONCILIATION
-----------------------------
Original missing cells:
{total_raw_missing:,}

Processed missing cells:
{total_processed_missing:,}

Missing-value positions preserved:
{all_missing_preserved}

Entirely empty columns retained:
{total_empty_columns}

PRIMARY-KEY VALIDATION
----------------------
Valid primary-key candidates:
{valid_primary_keys}

RELATIONSHIP EVIDENCE RECONCILIATION
-------------------------------------
Existing relationships technically passed:
{existing_passed}

Recovered relationships technically passed:
{conditional_passed}

Pending relationships documented:
{len(pending)}

Relationship evidence reconciled:
{relationship_evidence_valid}

DATA QUALITY ACCEPTANCE CONTROLS
--------------------------------
Acceptance controls assessed:
{len(controls_df)}

Acceptance controls passed:
{controls_passed}

Acceptance controls failed:
{controls_failed}

EXCEPTION MANAGEMENT
---------------------
Reconciliation exceptions:
{len(exception_df)}

FINAL VALIDATION STATUS
------------------------
Reconciliation complete:
{reconciliation_complete}

Blocking controls passed:
{blocking_controls_passed}

Source datasets modified by this script: 0

DATA QUALITY CONTROL RESULTS
------------------------------
"""

summary += (

    controls_df[

        [

            "Control_ID",

            "Quality_Dimension",

            "Validation_Status"
        ]

    ].to_string(index=False)
)

summary += """

METHODOLOGICAL NOTES
--------------------
1. Raw and processed files were independently
   compared at the cell level.

2. Authorised identifier transformations were
   reconstructed from original source values.

3. Transformation counts were reconciled with
   previous processing logs.

4. Numeric source representations were compared
   exactly without floating-point conversion.

5. Missing-value counts and positions were assessed.

6. Source records and schemas were preserved.

7. Original and processed primary keys were not
   modified during reconciliation.

8. Relationship validation evidence was reconciled
   from Stage 3.5 rather than rerunning every join.

9. The 12 recovered relationships remain subject
   to final business-model review.

10. The 91 pending relationships remain documented
    and excluded from automatic enforcement.

11. SQL-engine compatibility and business metric
    validation remain outstanding.

12. Final quality certification will be performed
    in Stage 3.7.

OUTPUT FILES
------------
77_source_integrity_reconciliation.csv
78_table_level_reconciliation.csv
79_column_level_reconciliation.csv
80_authorised_transformation_reconciliation.csv
81_numeric_value_reconciliation.csv
82_missing_value_reconciliation.csv
83_data_quality_control_results.csv
84_data_quality_reconciliation_exceptions.csv
85_data_quality_reconciliation_summary.txt
"""

summary += (

    "\nStage 3.6 completed successfully.\n"

    if blocking_controls_passed

    else "\nStage 3.6 requires further review.\n"
)

summary_path = (

    QUALITY_DIR

    / "85_data_quality_reconciliation_summary.txt"
)

summary_path.write_text(

    summary,

    encoding="utf-8"
)

print("\n" + summary)

print("\nOutput directory:", QUALITY_DIR)
