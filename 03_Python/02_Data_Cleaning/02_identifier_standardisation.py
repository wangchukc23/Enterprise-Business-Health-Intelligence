
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 3.2: Enterprise Identifier Standardisation
# ============================================================

from pathlib import Path
from collections import defaultdict
from functools import lru_cache

import pandas as pd
import hashlib
import shutil
import tempfile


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
            / "41_column_transformation_policy.csv"
        )

        if required_file.is_file():
            return path

    raise FileNotFoundError(
        "Project root could not be located."
    )


ROOT = find_project_root()

RAW_DIR = ROOT / "02_Data" / "Raw"

REFERENCE_DIR = ROOT / "02_Data" / "Reference"

QUALITY_DIR = ROOT / "02_Data" / "Data_Quality_Reports"

PROCESSED_DIR = ROOT / "02_Data" / "Processed"

OUTPUT_DIR = PROCESSED_DIR / "01_Standardised"

QUALITY_DIR.mkdir(parents=True, exist_ok=True)

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 65)
print("ENTERPRISE IDENTIFIER STANDARDISATION")
print("=" * 65)

print("Project root:", ROOT)


# ============================================================
# 2. LOAD PREVIOUS STAGE OUTPUTS
# ============================================================

manifest = pd.read_csv(
    QUALITY_DIR
    / "40_raw_data_integrity_manifest.csv"
)

policies = pd.read_csv(
    QUALITY_DIR
    / "41_column_transformation_policy.csv"
)

table_plan = pd.read_csv(
    QUALITY_DIR
    / "42_table_cleaning_plan.csv"
)

relationship_plan = pd.read_csv(
    QUALITY_DIR
    / "43_relationship_revalidation_plan.csv"
)

rules = pd.read_csv(
    REFERENCE_DIR
    / "27_key_standardisation_rules.csv"
)


def is_true(value):

    return str(value).strip().lower() == "true"


# ============================================================
# 3. DISCOVER ORIGINAL DATA FILES
# ============================================================

raw_files = {}

for file in RAW_DIR.rglob("*.csv"):

    if file.stem in raw_files:

        raise ValueError(
            f"Duplicate source table: {file.stem}"
        )

    raw_files[file.stem] = file

if len(raw_files) != 82:

    raise ValueError(
        f"Expected 82 raw tables; "
        f"found {len(raw_files)}."
    )

if set(raw_files) != set(manifest["Table_Name"]):

    raise ValueError(
        "Raw tables do not match integrity manifest."
    )

if set(raw_files) != set(table_plan["Table_Name"]):

    raise ValueError(
        "Raw tables do not match table cleaning plan."
    )


# ============================================================
# 4. SOURCE FILE INTEGRITY VERIFICATION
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

print("\nVerifying original file integrity...\n")

for _, row in manifest.iterrows():

    table = row["Table_Name"]

    file_path = raw_files[table]

    current_hash = calculate_sha256(file_path)

    expected_hash = str(row["SHA256"])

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
    / "46_raw_integrity_verification.csv",

    index=False
)

if not integrity_df["Integrity_Verified"].all():

    raise ValueError(
        "Raw file integrity verification failed. "
        "Transformation stopped."
    )


# ============================================================
# 5. IDENTIFY AUTHORISED TRANSFORMATION COLUMNS
# ============================================================

authorised = policies[

    policies[
        "Identifier_Standardisation_Required"
    ].map(is_true)
].copy()

if len(authorised) != 12:

    raise ValueError(
        f"Expected 12 authorised columns; "
        f"found {len(authorised)}."
    )

if authorised.duplicated(
    ["Table_Name", "Column_Name"]
).any():

    raise ValueError(
        "Duplicate transformation policies detected."
    )

authorised_columns = defaultdict(set)

for _, row in authorised.iterrows():

    authorised_columns[
        row["Table_Name"]
    ].add(
        row["Column_Name"]
    )

# Confirm that authorised fields agree with
# the conditional relationship rules.

rule_columns = set()

for _, row in rules.iterrows():

    if row["Planning_Status"] != "Conditionally approved":

        continue

    if row["Parent_Changed_Rows"] > 0:

        rule_columns.add((
            row["Parent_Table"],
            row["Parent_Key"]
        ))

    if row["Child_Changed_Rows"] > 0:

        rule_columns.add((
            row["Child_Table"],
            row["Foreign_Key"]
        ))

policy_columns = set(

    authorised[[
        "Table_Name",
        "Column_Name"
    ]].itertuples(index=False, name=None)
)

if rule_columns != policy_columns:

    raise ValueError(
        "Authorised columns do not match "
        "conditional standardisation rules."
    )

print("\nAuthorised transformation columns:")

for table, column_names in sorted(
    authorised_columns.items()
):

    for column in sorted(column_names):

        print(f"  {table}.{column}")


# ============================================================
# 6. DATA LOADING AND KEY FUNCTIONS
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


def comparison_key(values):

    return (

        values.astype("string")

        .str.strip()

        .replace("", pd.NA)
    )


def standardise_identifier(values):

    result = values.astype("string").copy()

    # Transform only integer-valued decimal strings.
    # Leading zeros remain unchanged.
    #
    # 123.0   -> 123
    # 001.00  -> 001
    # ABC123  -> ABC123
    # 123.45  -> 123.45

    mask = result.str.fullmatch(
        r"[0-9]+\.0+",
        na=False
    )

    result.loc[mask] = (

        result.loc[mask]

        .str.replace(
            r"\.0+$",
            "",
            regex=True
        )
    )

    return result


# ============================================================
# 7. COLLISION VALIDATION
# ============================================================

def assess_collisions(original, transformed):

    pairs = pd.DataFrame({

        "Original_Key":
            comparison_key(original),

        "Transformed_Key":
            comparison_key(transformed)

    }).dropna().drop_duplicates()

    counts = (

        pairs.groupby("Transformed_Key")

        ["Original_Key"]

        .nunique()
    )

    collisions = counts[counts > 1]

    return {

        "Original_Distinct_Keys":
            comparison_key(original).nunique(),

        "Transformed_Distinct_Keys":
            comparison_key(transformed).nunique(),

        "Collision_Count":
            len(collisions),

        "Collision_Examples":
            " | ".join(
                collisions.head(5)
                .index.astype(str)
            )
    }


# ============================================================
# 8. PREPARE TEMPORARY PROCESSING DIRECTORY
# ============================================================

# Existing processed data will not be overwritten
# automatically.

if OUTPUT_DIR.exists() and any(OUTPUT_DIR.iterdir()):

    raise FileExistsError(
        f"{OUTPUT_DIR} already contains files. "
        "Archive or rename the existing directory "
        "before rerunning this stage."
    )

temporary_dir = Path(

    tempfile.mkdtemp(

        prefix="identifier_stage_",

        dir=PROCESSED_DIR
    )
)

transformation_log = []

collision_log = []

processing_manifest = []

exceptions = []

relationship_results = []

table_lookup = (

    table_plan.set_index("Table_Name")

    .to_dict("index")
)


# ============================================================
# 9. TRANSFORM ENTERPRISE TABLES
# ============================================================

print("\nProcessing enterprise tables...\n")

try:

    for number, (table, source) in enumerate(
        sorted(raw_files.items()),
        start=1
    ):

        print(
            f"[{number}/82] Processing {table}"
        )

        df = read_csv_safe(source)

        original_rows, original_columns = df.shape

        expected_rows = int(

            table_lookup[table]
            ["Expected_Record_Count"]
        )

        expected_columns = int(

            table_lookup[table]
            ["Expected_Column_Count"]
        )

        if original_rows != expected_rows:

            raise ValueError(
                f"Unexpected row count: {table}"
            )

        if original_columns != expected_columns:

            raise ValueError(
                f"Unexpected column count: {table}"
            )

        changed_cells = 0

        transformed_columns = []

        # ----------------------------------------------------
        # Transform authorised identifier fields only
        # ----------------------------------------------------

        for column in sorted(
            authorised_columns.get(table, set())
        ):

            if column not in df.columns:

                raise KeyError(
                    f"Missing authorised column: "
                    f"{table}.{column}"
                )

            original = df[column].copy()

            transformed = standardise_identifier(
                original
            )

            collision = assess_collisions(

                original,

                transformed
            )

            changes = int(

                original.ne(transformed)

                .fillna(False)

                .sum()
            )

            missing_before = int(

                comparison_key(original)

                .isna().sum()
            )

            missing_after = int(

                comparison_key(transformed)

                .isna().sum()
            )

            collision_free = (

                collision["Collision_Count"] == 0
            )

            collision_log.append({

                "Table_Name": table,

                "Column_Name": column,

                **collision,

                "Collision_Free": collision_free
            })

            if not collision_free:

                exceptions.append({

                    "Table_Name": table,

                    "Column_Name": column,

                    "Issue_Type":
                        "Identifier collision",

                    "Details":
                        collision["Collision_Examples"],

                    "Status":
                        "Transformation withheld"
                })

                applied = False

            elif missing_before != missing_after:

                exceptions.append({

                    "Table_Name": table,

                    "Column_Name": column,

                    "Issue_Type":
                        "Missing-value count changed",

                    "Details":
                        "Transformation would alter "
                        "missing-value integrity.",

                    "Status":
                        "Transformation withheld"
                })

                applied = False

            else:

                df[column] = transformed

                changed_cells += changes

                transformed_columns.append(column)

                applied = True

            transformation_log.append({

                "Table_Name": table,

                "Column_Name": column,

                "Transformation":
                    "Remove integer decimal suffix",

                "Potential_Changed_Rows":
                    changes,

                "Actual_Changed_Rows":
                    changes if applied else 0,

                "Missing_Before":
                    missing_before,

                "Missing_After":
                    missing_after if applied
                    else missing_before,

                "Transformation_Applied":
                    applied,

                "Leading_Zeros_Preserved":
                    True
            })

        # ----------------------------------------------------
        # Validate primary key
        # ----------------------------------------------------

        primary_key = table_lookup[table]["Primary_Key"]

        if primary_key not in df.columns:

            raise KeyError(
                f"Primary key not found: "
                f"{table}.{primary_key}"
            )

        pk = comparison_key(df[primary_key])

        pk_missing = int(pk.isna().sum())

        pk_duplicates = int(

            pk.dropna().duplicated().sum()
        )

        pk_valid = (

            len(pk) > 0

            and pk_missing == 0

            and pk_duplicates == 0
        )

        if not pk_valid:

            exceptions.append({

                "Table_Name": table,

                "Column_Name": primary_key,

                "Issue_Type":
                    "Primary key integrity failure",

                "Details":
                    f"Missing={pk_missing}; "
                    f"Duplicates={pk_duplicates}",

                "Status":
                    "Blocking error"
            })

        # ----------------------------------------------------
        # Save intermediate CSV
        # ----------------------------------------------------

        destination = temporary_dir / f"{table}.csv"

        if changed_cells == 0:

            # Preserve unchanged files byte-for-byte.

            shutil.copy2(source, destination)

        else:

            df.to_csv(

                destination,

                index=False,

                encoding="utf-8-sig"
            )

        # ----------------------------------------------------
        # Validate exported data
        # ----------------------------------------------------

        exported = read_csv_safe(destination)

        same_schema = (

            list(df.columns)
            == list(exported.columns)
        )

        same_values = df.equals(exported)

        if not same_schema or not same_values:

            raise ValueError(
                f"Export reconciliation failed: {table}"
            )

        processing_manifest.append({

            "Table_Name": table,

            "Processed_File": f"{table}.csv",

            "Original_Rows": original_rows,

            "Processed_Rows": len(exported),

            "Original_Columns": original_columns,

            "Processed_Columns":
                len(exported.columns),

            "Transformed_Columns":
                " | ".join(transformed_columns),

            "Changed_Cells": changed_cells,

            "Primary_Key": primary_key,

            "Primary_Key_Valid": pk_valid,

            "Schema_Preserved": same_schema,

            "Export_Values_Reconciled":
                same_values,

            "Record_Count_Preserved":
                original_rows == len(exported),

            "Processed_SHA256":
                calculate_sha256(destination)
        })

        del df
        del exported


    # ========================================================
    # 10. REVALIDATE APPROVED AND CONDITIONAL RELATIONSHIPS
    # ========================================================

    @lru_cache(maxsize=24)
    def load_processed_key(table, column):

        file_path = temporary_dir / f"{table}.csv"

        values = read_csv_safe(

            file_path,

            usecols=[column]
        )[column]

        return comparison_key(values)


    selected_relationships = relationship_plan[

        relationship_plan[
            "Post_Cleaning_Validation_Required"
        ].map(is_true)
    ]

    if len(selected_relationships) != 110:

        raise ValueError(
            "Expected 110 relationships "
            "for revalidation."
        )

    print("\nRevalidating enterprise relationships...\n")

    for number, (_, row) in enumerate(

        selected_relationships.iterrows(),

        start=1
    ):

        parent_table = row["Parent_Table"]

        parent_key = row["Parent_Key"]

        child_table = row["Child_Table"]

        foreign_key = row["Foreign_Key"]

        previous_status = row["Relationship_Status"]

        parent = load_processed_key(

            parent_table,

            parent_key
        )

        child = load_processed_key(

            child_table,

            foreign_key
        )

        parent_values = parent.dropna()

        child_values = child.dropna()

        parent_valid = (

            len(parent) > 0

            and parent.isna().sum() == 0

            and parent_values.is_unique
        )

        matched = child_values.isin(

            set(parent_values)
        )

        matched_rows = int(matched.sum())

        unmatched_rows = int((~matched).sum())

        child_nonblank = len(child_values)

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

        elif child_values.is_unique:

            cardinality = "Observed one-to-one"

        else:

            cardinality = "Observed one-to-many"

        relationship_results.append({

            "Parent_Table": parent_table,

            "Parent_Key": parent_key,

            "Child_Table": child_table,

            "Foreign_Key": foreign_key,

            "Previous_Status": previous_status,

            "Parent_Key_Valid": parent_valid,

            "Child_Null_Count":
                int(child.isna().sum()),

            "Child_Nonblank_Count":
                child_nonblank,

            "Matched_Rows": matched_rows,

            "Unmatched_Rows": unmatched_rows,

            "Match_Rate_Percentage":
                round(match_rate, 6)
                if match_rate is not None else None,

            "Observed_Cardinality":
                cardinality,

            "Technical_Validation_Passed":
                passed,

            "Validation_Status":
                "Passed" if passed else "Failed",

            "Orphan_Key_Examples":
                " | ".join(

                    child_values[~matched]

                    .drop_duplicates()

                    .head(5)

                    .astype(str)
                )
        })

        if not passed:

            exceptions.append({

                "Table_Name": child_table,

                "Column_Name": foreign_key,

                "Issue_Type":
                    "Relationship validation failure",

                "Details":
                    f"{parent_table}.{parent_key}; "
                    f"Unmatched rows={unmatched_rows}",

                "Status":
                    "Requires review"
            })

        print(

            f"[{number}/110] "

            f"{parent_table} -> {child_table}: "

            f"{'PASS' if passed else 'FAIL'}"
        )

    load_processed_key.cache_clear()


    # ========================================================
    # 11. CONSOLIDATE VALIDATION RESULTS
    # ========================================================

    transformation_df = pd.DataFrame(
        transformation_log
    )

    collision_df = pd.DataFrame(
        collision_log
    )

    processing_df = pd.DataFrame(
        processing_manifest
    )

    relationship_df = pd.DataFrame(
        relationship_results
    )

    exception_df = pd.DataFrame(

        exceptions,

        columns=[
            "Table_Name",
            "Column_Name",
            "Issue_Type",
            "Details",
            "Status"
        ]
    )

    existing = relationship_df[

        relationship_df["Previous_Status"]
        == "Existing approved"
    ]

    conditional = relationship_df[

        relationship_df["Previous_Status"]
        == "Conditional"
    ]

    existing_passed = int(

        existing[
            "Technical_Validation_Passed"
        ].sum()
    )

    conditional_passed = int(

        conditional[
            "Technical_Validation_Passed"
        ].sum()
    )

    total_records = int(

        processing_df["Processed_Rows"].sum()
    )

    total_columns = int(

        processing_df["Processed_Columns"].sum()
    )

    total_changed_cells = int(

        processing_df["Changed_Cells"].sum()
    )

    applied_columns = int(

        transformation_df[
            "Transformation_Applied"
        ].sum()
    )

    collision_cases = int(

        (~collision_df["Collision_Free"]).sum()
    )

    valid_primary_keys = int(

        processing_df["Primary_Key_Valid"].sum()
    )


    # ========================================================
    # 12. RECHECK ORIGINAL SOURCE FILES
    # ========================================================

    raw_integrity_preserved = all(

        calculate_sha256(
            raw_files[row["Table_Name"]]
        ) == str(row["SHA256"])

        for _, row in manifest.iterrows()
    )

    # Existing relationships are blocking controls.
    # Conditional failures remain documented and
    # must not be automatically approved.

    blocking_controls_passed = (

        raw_integrity_preserved

        and len(processing_df) == 82

        and total_records == 2270230

        and total_columns == 922

        and valid_primary_keys == 82

        and len(existing) == 98

        and existing_passed == 98

        and len(conditional) == 12

        and len(transformation_df) == 12

        and applied_columns == 12

        and collision_cases == 0

        and processing_df[
            "Export_Values_Reconciled"
        ].all()

        and processing_df[
            "Record_Count_Preserved"
        ].all()
    )


    # ========================================================
    # 13. EXPORT QUALITY REPORTS
    # ========================================================

    outputs = {

        "47_identifier_transformation_log.csv":
            transformation_df,

        "48_identifier_collision_validation.csv":
            collision_df,

        "49_identifier_relationship_validation.csv":
            relationship_df,

        "50_identifier_processing_manifest.csv":
            processing_df,

        "51_identifier_transformation_exceptions.csv":
            exception_df
    }

    for filename, data in outputs.items():

        data.to_csv(

            QUALITY_DIR / filename,

            index=False
        )

        print(f"Saved: {filename}")


    # ========================================================
    # 14. PUBLISH VALIDATED INTERMEDIATE DATA
    # ========================================================

    if blocking_controls_passed:

        if OUTPUT_DIR.exists():

            OUTPUT_DIR.rmdir()

        temporary_dir.rename(OUTPUT_DIR)

        published = True

    else:

        published = False


    # ========================================================
    # 15. GENERATE SUMMARY REPORT
    # ========================================================

    summary = f"""
ENTERPRISE IDENTIFIER STANDARDISATION
======================================

PROJECT INFORMATION
-------------------
Project: Enterprise Business Health Intelligence

RAW DATA INTEGRITY
------------------
Source files verified: {len(integrity_df)}
Original source integrity preserved:
{raw_integrity_preserved}

DATASET PROCESSING
------------------
Tables processed: {len(processing_df)}
Columns preserved: {total_columns}
Records preserved: {total_records:,}
Valid primary-key candidates: {valid_primary_keys}

IDENTIFIER TRANSFORMATION
--------------------------
Authorised transformation columns: {len(authorised)}
Transformation columns processed: {len(transformation_df)}
Transformation columns applied: {applied_columns}
Total identifier cells changed: {total_changed_cells:,}
Columns with identifier collisions: {collision_cases}

RELATIONSHIP REVALIDATION
--------------------------
Existing approved relationships tested: {len(existing)}
Existing approved relationships passed: {existing_passed}
Existing approved relationships failed:
{len(existing) - existing_passed}

Conditional relationships tested: {len(conditional)}
Conditional relationships technically passed:
{conditional_passed}

Conditional relationships failed:
{len(conditional) - conditional_passed}

Total technically validated relationships:
{existing_passed + conditional_passed}

Pending relationships not enforced: 91

DATA QUALITY VALIDATION
------------------------
Record count preserved:
{total_records == 2270230}

Column count preserved:
{total_columns == 922}

All primary keys valid:
{valid_primary_keys == 82}

All exports reconciled:
{processing_df["Export_Values_Reconciled"].all()}

Exceptions recorded: {len(exception_df)}

Blocking controls passed:
{blocking_controls_passed}

Intermediate datasets published:
{published}

OUTPUT DIRECTORY
-----------------
{OUTPUT_DIR if published else temporary_dir}

METHODOLOGICAL NOTES
--------------------
1. Original CSV files were not overwritten.

2. Only authorised identifier columns were
   eligible for transformation.

3. Leading zeros were preserved.

4. No floating-point conversion was performed.

5. No records were intentionally deleted.

6. No missing values were imputed.

7. Existing approved relationships were revalidated.

8. Conditional relationships that pass technical
   validation remain subject to final model review.

9. Pending relationships were not enforced.

10. Intermediate CSV files are not yet the final
    analysis-ready enterprise datasets.

OUTPUT FILES
------------
46_raw_integrity_verification.csv
47_identifier_transformation_log.csv
48_identifier_collision_validation.csv
49_identifier_relationship_validation.csv
50_identifier_processing_manifest.csv
51_identifier_transformation_exceptions.csv
52_identifier_standardisation_summary.txt
"""

    summary += (

        "\nStage 3.2 completed successfully.\n"

        if published

        else "\nStage 3.2 requires further review.\n"
    )

    summary_path = (

        QUALITY_DIR

        / "52_identifier_standardisation_summary.txt"
    )

    summary_path.write_text(

        summary,

        encoding="utf-8"
    )

    print("\n" + summary)


except Exception as error:

    print("\nPROCESSING STOPPED")
    print("Reason:", error)
    print("Temporary directory:", temporary_dir)

    raise
