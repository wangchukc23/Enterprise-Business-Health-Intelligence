
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 3.4: Enterprise Data Transformation
# ============================================================

from pathlib import Path
from datetime import date
from decimal import Decimal
import hashlib
import shutil
import tempfile
import re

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
            / "59_data_type_treatment_rules.csv"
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

PROCESSED_DIR = (
    ROOT / "02_Data" / "Processed"
)

INPUT_DIR = (
    PROCESSED_DIR / "01_Standardised"
)

OUTPUT_DIR = (
    PROCESSED_DIR / "02_Analysis_Ready"
)

QUALITY_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 65)
print("ENTERPRISE DATA TRANSFORMATION")
print("=" * 65)

print("Project root:", ROOT)


# ============================================================
# 2. LOAD VALIDATED METADATA
# ============================================================

manifest = pd.read_csv(
    QUALITY_DIR
    / "50_identifier_processing_manifest.csv"
)

table_plan = pd.read_csv(
    QUALITY_DIR
    / "42_table_cleaning_plan.csv"
)

missing_assessment = pd.read_csv(
    QUALITY_DIR
    / "53_missing_value_assessment.csv"
)

type_mapping = pd.read_csv(
    QUALITY_DIR
    / "58_final_data_type_mapping.csv"
)

rules = pd.read_csv(
    QUALITY_DIR
    / "59_data_type_treatment_rules.csv"
)


def is_true(value):

    return str(value).strip().lower() == "true"


# ============================================================
# 3. VALIDATE METADATA COMPLETENESS
# ============================================================

EXPECTED_TABLES = 82
EXPECTED_COLUMNS = 922
EXPECTED_RECORDS = 2270230
EXPECTED_MISSING = 1050272

if len(manifest) != EXPECTED_TABLES:

    raise ValueError(
        "Expected 82 standardised manifest records."
    )

if len(table_plan) != EXPECTED_TABLES:

    raise ValueError(
        "Expected 82 table plans."
    )

if manifest["Table_Name"].duplicated().any():

    raise ValueError(
        "Duplicate manifest records."
    )

if table_plan["Table_Name"].duplicated().any():

    raise ValueError(
        "Duplicate table plans."
    )

metadata_files = {

    "Missing assessment": missing_assessment,

    "Type mapping": type_mapping,

    "Treatment rules": rules
}

for name, data in metadata_files.items():

    if len(data) != EXPECTED_COLUMNS:

        raise ValueError(
            f"{name}: expected 922 records."
        )

    if data.duplicated(
        ["Table_Name", "Column_Name"]
    ).any():

        raise ValueError(
            f"{name}: duplicate column definitions."
        )


def column_keys(data):

    return set(

        data[["Table_Name", "Column_Name"]]

        .itertuples(index=False, name=None)
    )


if not (

    column_keys(rules)

    == column_keys(type_mapping)

    == column_keys(missing_assessment)
):

    raise ValueError(
        "Column metadata files do not reconcile."
    )

for control in [

    "Automatic_Imputation_Allowed",

    "Automatic_Row_Deletion_Allowed",

    "Automatic_Category_Merging_Allowed",

    "Automatic_Whitespace_Trimming_Allowed"
]:

    if not rules[control].map(
        lambda value:
        str(value).strip().lower() == "false"
    ).all():

        raise ValueError(
            f"Unexpected transformation policy: {control}"
        )


table_lookup = (

    table_plan.set_index("Table_Name")

    .to_dict("index")
)

missing_lookup = (

    missing_assessment

    .set_index(["Table_Name", "Column_Name"])

    .to_dict("index")
)

mapping_lookup = (

    type_mapping

    .set_index(["Table_Name", "Column_Name"])

    .to_dict("index")
)

print("Metadata validation passed.")


# ============================================================
# 4. DATA INTEGRITY AND LOADING FUNCTIONS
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


def comparison_key(series):

    return (

        series.astype("string")

        .str.strip()

        .replace("", pd.NA)
    )


# ============================================================
# 5. DISCOVER AND VERIFY INPUT DATASETS
# ============================================================

input_files = {

    file.stem: file

    for file in INPUT_DIR.glob("*.csv")
}

if len(input_files) != EXPECTED_TABLES:

    raise ValueError(
        "Expected 82 standardised CSV files."
    )

if not (

    set(input_files)

    == set(manifest["Table_Name"])

    == set(table_plan["Table_Name"])

    == set(rules["Table_Name"])
):

    raise ValueError(
        "Input table names do not reconcile."
    )

integrity_records = []

print("\nVerifying standardised data integrity...\n")

for _, row in manifest.iterrows():

    table = row["Table_Name"]

    file_path = input_files[table]

    expected_hash = str(
        row["Processed_SHA256"]
    )

    current_hash = calculate_sha256(
        file_path
    )

    verified = (
        current_hash == expected_hash
    )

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


integrity_df = pd.DataFrame(
    integrity_records
)

integrity_df.to_csv(

    QUALITY_DIR
    / "62_standardised_integrity_verification.csv",

    index=False
)

if not integrity_df["Integrity_Verified"].all():

    raise ValueError(
        "Standardised data integrity verification failed."
    )


# ============================================================
# 6. CONTROLLED DATE TRANSFORMATION
# ============================================================

SLASH_DATE_PATTERN = re.compile(
    r"[0-9]{4}/[0-9]{2}/[0-9]{2}"
)

ISO_DATE_PATTERN = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
)


def standardise_verified_dates(series):

    result = series.copy()

    populated = series[
        ~missing_mask(series)
    ]

    # Validate every distinct populated value.

    conversion_lookup = {}

    for original in populated.unique():

        value = original.strip()

        if SLASH_DATE_PATTERN.fullmatch(value):

            converted = date.fromisoformat(

                value.replace("/", "-")

            ).isoformat()

            # Preserve surrounding whitespace.
            # No general whitespace trimming is authorised.

            leading = original[
                :len(original) - len(original.lstrip())
            ]

            trailing = original[
                len(original.rstrip()):
            ]

            conversion_lookup[original] = (

                leading + converted + trailing
            )

        elif ISO_DATE_PATTERN.fullmatch(value):

            date.fromisoformat(value)

        else:

            raise ValueError(
                f"Unapproved date format: {original}"
            )

    if conversion_lookup:

        result = result.replace(
            conversion_lookup
        )

    return result


# ============================================================
# 7. NUMERIC PRECISION VERIFICATION
# ============================================================

DECIMAL_TYPE_PATTERN = re.compile(
    r"DECIMAL\(([0-9]+),([0-9]+)\)"
)

NUMERIC_PATTERN = re.compile(
    r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)"
    r"(?:[eE][+-]?[0-9]+)?"
)

INTEGER_PATTERN = re.compile(
    r"[+-]?[0-9]+"
)


def verify_numeric_values(series, sql_type):

    populated = comparison_key(
        series
    ).dropna()

    decimal_match = DECIMAL_TYPE_PATTERN.fullmatch(
        sql_type
    )

    for value in populated.unique():

        if not NUMERIC_PATTERN.fullmatch(value):

            return False

        number = Decimal(value)

        if not number.is_finite():

            return False

        if sql_type == "BIGINT":

            if not INTEGER_PATTERN.fullmatch(value):

                return False

            if not (

                -(2 ** 63)

                <= number

                <= (2 ** 63) - 1
            ):

                return False

        elif decimal_match:

            precision = int(
                decimal_match.group(1)
            )

            scale = int(
                decimal_match.group(2)
            )

            parts = number.as_tuple()

            observed_scale = max(
                -parts.exponent,
                0
            )

            integer_digits = max(

                len(parts.digits)
                + parts.exponent,

                0
            )

            if observed_scale > scale:

                return False

            if integer_digits > precision - scale:

                return False

        else:

            return False

    return True


# ============================================================
# 8. PREPARE TEMPORARY OUTPUT DIRECTORY
# ============================================================

if OUTPUT_DIR.exists() and any(
    OUTPUT_DIR.iterdir()
):

    raise FileExistsError(

        f"{OUTPUT_DIR} already contains files. "

        "Archive or rename the directory "
        "before rerunning this stage."
    )


temporary_dir = Path(

    tempfile.mkdtemp(

        prefix="enterprise_transform_",

        dir=PROCESSED_DIR
    )
)

transformation_records = []

processed_manifest = []

reconciliation_records = []

exceptions = []

print("\nTemporary output:", temporary_dir)


# ============================================================
# 9. TRANSFORM ALL ENTERPRISE TABLES
# ============================================================

try:

    for number, (table, source) in enumerate(

        sorted(input_files.items()),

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

        table_rules = rules[
            rules["Table_Name"] == table
        ]

        if set(table_rules["Column_Name"]) != set(
            df.columns
        ):

            raise ValueError(
                f"Schema mismatch: {table}"
            )

        original_schema = list(df.columns)

        table_changed_cells = 0

        table_missing_before = 0

        table_missing_after = 0

        table_numeric_checks = 0

        table_empty_columns = 0

        table_changed_columns = []

        # ----------------------------------------------------
        # Apply column-level treatment rules
        # ----------------------------------------------------

        for _, rule in table_rules.iterrows():

            column = rule["Column_Name"]

            sql_type = str(
                rule["Recommended_SQL_Type"]
            )

            action = str(
                rule["Transformation_Action"]
            )

            key = (table, column)

            mapped_type = str(

                mapping_lookup[key]
                ["Recommended_SQL_Type"]
            )

            if sql_type != mapped_type:

                raise ValueError(
                    f"Type mapping mismatch: {table}.{column}"
                )

            original = df[column].copy()

            transformed = original.copy()

            before_mask = missing_mask(original)

            missing_before = int(
                before_mask.sum()
            )

            expected_missing = int(

                missing_lookup[key]
                ["Missing_Count_Current"]
            )

            if missing_before != expected_missing:

                raise ValueError(
                    f"Missing-value baseline mismatch: "
                    f"{table}.{column}"
                )

            numeric_verified = None

            applied_action = "Preserved source values"

            # ------------------------------------------------
            # Authorised date standardisation
            # ------------------------------------------------

            if action == (
                "Convert verified year-first slash dates to ISO"
            ):

                if sql_type != "DATE":

                    raise ValueError(
                        f"Invalid date rule: {table}.{column}"
                    )

                if mapping_lookup[key][
                    "Original_Inferred_Type"
                ] != "Date candidate":

                    raise ValueError(
                        f"Unapproved date attribute: "
                        f"{table}.{column}"
                    )

                transformed = standardise_verified_dates(
                    original
                )

                applied_action = (
                    "Verified slash dates converted to ISO"
                )

            # ------------------------------------------------
            # Exact numeric value protection
            # ------------------------------------------------

            elif (

                sql_type == "BIGINT"

                or sql_type.startswith("DECIMAL(")
            ):

                numeric_verified = verify_numeric_values(

                    original,

                    sql_type
                )

                table_numeric_checks += 1

                if not numeric_verified:

                    raise ValueError(
                        f"Numeric precision validation failed: "
                        f"{table}.{column}"
                    )

                applied_action = (
                    "Exact numeric text preserved"
                )

            # ------------------------------------------------
            # Preserve identifiers, text and timestamps
            # ------------------------------------------------

            else:

                transformed = original.copy()

            # ------------------------------------------------
            # Missing-value reconciliation
            # ------------------------------------------------

            after_mask = missing_mask(
                transformed
            )

            missing_after = int(
                after_mask.sum()
            )

            missing_positions_preserved = (

                before_mask.equals(after_mask)
            )

            if not missing_positions_preserved:

                raise ValueError(
                    f"Missing-value positions changed: "
                    f"{table}.{column}"
                )

            changed_rows = int(

                original.ne(transformed)

                .fillna(False)

                .sum()
            )

            # Only the approved date action may change values.

            if changed_rows > 0 and action != (
                "Convert verified year-first slash dates to ISO"
            ):

                raise ValueError(
                    f"Unauthorised transformation: "
                    f"{table}.{column}"
                )

            df[column] = transformed

            table_changed_cells += changed_rows

            table_missing_before += missing_before

            table_missing_after += missing_after

            if changed_rows > 0:

                table_changed_columns.append(
                    column
                )

            if missing_after == original_rows:

                table_empty_columns += 1

            transformation_records.append({

                "Table_Name": table,

                "Column_Name": column,

                "Recommended_SQL_Type": sql_type,

                "Planned_Transformation": action,

                "Applied_Action": applied_action,

                "Changed_Cells": changed_rows,

                "Missing_Before": missing_before,

                "Missing_After": missing_after,

                "Missing_Positions_Preserved":
                    missing_positions_preserved,

                "Numeric_Precision_Verified":
                    numeric_verified,

                "Transformation_Status":
                    "Transformed"
                    if changed_rows > 0
                    else "Preserved"
            })

        # ----------------------------------------------------
        # Validate primary-key integrity
        # ----------------------------------------------------

        primary_key = table_lookup[table][
            "Primary_Key"
        ]

        if primary_key not in df.columns:

            raise KeyError(
                f"Primary key not found: {table}.{primary_key}"
            )

        pk = comparison_key(
            df[primary_key]
        )

        missing_pk = int(
            pk.isna().sum()
        )

        duplicate_pk = int(

            pk.dropna()

            .duplicated()

            .sum()
        )

        pk_valid = (

            len(pk) > 0

            and missing_pk == 0

            and duplicate_pk == 0
        )

        if not pk_valid:

            raise ValueError(
                f"Primary-key integrity failure: {table}"
            )

        # ----------------------------------------------------
        # Export processed dataset
        # ----------------------------------------------------

        destination = (

            temporary_dir / f"{table}.csv"
        )

        if table_changed_cells == 0:

            # Preserve unchanged tables byte-for-byte.

            shutil.copy2(

                source,

                destination
            )

        else:

            df.to_csv(

                destination,

                index=False,

                encoding="utf-8-sig"
            )

        # ----------------------------------------------------
        # Reload and reconcile exported data
        # ----------------------------------------------------

        exported = read_csv_safe(
            destination
        )

        record_count_preserved = (

            len(exported) == original_rows
        )

        schema_preserved = (

            list(exported.columns)
            == original_schema
        )

        exported_values_reconciled = (

            df.equals(exported)
        )

        exported_missing = sum(

            int(missing_mask(exported[column]).sum())

            for column in exported.columns
        )

        missing_values_preserved = (

            table_missing_before

            == table_missing_after

            == exported_missing
        )

        if not all([

            record_count_preserved,

            schema_preserved,

            exported_values_reconciled,

            missing_values_preserved
        ]):

            raise ValueError(
                f"Export reconciliation failed: {table}"
            )

        # ----------------------------------------------------
        # Record processed table metadata
        # ----------------------------------------------------

        processed_manifest.append({

            "Table_Name": table,

            "Business_Process":

                table_lookup[table]
                ["Business_Process"],

            "Processed_File":
                f"{table}.csv",

            "Record_Count":
                len(exported),

            "Column_Count":
                len(exported.columns),

            "Primary_Key":
                primary_key,

            "Primary_Key_Valid":
                pk_valid,

            "Missing_Cells":
                exported_missing,

            "Entirely_Empty_Columns":
                table_empty_columns,

            "Changed_Cells":
                table_changed_cells,

            "Changed_Columns":
                " | ".join(table_changed_columns),

            "Numeric_Columns_Verified":
                table_numeric_checks,

            "File_Size_Bytes":
                destination.stat().st_size,

            "Processed_SHA256":
                calculate_sha256(destination),

            "Certification_Status":
                "Pending final quality certification"
        })

        reconciliation_records.append({

            "Table_Name": table,

            "Original_Record_Count":
                original_rows,

            "Processed_Record_Count":
                len(exported),

            "Original_Column_Count":
                original_columns,

            "Processed_Column_Count":
                len(exported.columns),

            "Missing_Before":
                table_missing_before,

            "Missing_After":
                exported_missing,

            "Record_Count_Preserved":
                record_count_preserved,

            "Schema_Preserved":
                schema_preserved,

            "Missing_Values_Preserved":
                missing_values_preserved,

            "Primary_Key_Valid":
                pk_valid,

            "Export_Values_Reconciled":
                exported_values_reconciled
        })

        del df
        del exported

except Exception as error:

    exceptions.append({

        "Issue_Type": "Processing failure",

        "Details": str(error),

        "Priority": "Critical",

        "Status": "Processing stopped"
    })

    pd.DataFrame(exceptions).to_csv(

        QUALITY_DIR
        / "66_transformation_exceptions.csv",

        index=False
    )

    print("\nPROCESSING STOPPED")
    print("Reason:", error)
    print("Temporary directory:", temporary_dir)

    raise


# ============================================================
# 10. CONSOLIDATE TRANSFORMATION RESULTS
# ============================================================

transformation_df = pd.DataFrame(
    transformation_records
)

processed_df = pd.DataFrame(
    processed_manifest
)

reconciliation_df = pd.DataFrame(
    reconciliation_records
)

exception_df = pd.DataFrame(

    exceptions,

    columns=[

        "Issue_Type",

        "Details",

        "Priority",

        "Status"
    ]
)

total_records = int(

    processed_df["Record_Count"].sum()
)

total_columns = int(

    processed_df["Column_Count"].sum()
)

total_missing = int(

    processed_df["Missing_Cells"].sum()
)

total_changed_cells = int(

    processed_df["Changed_Cells"].sum()
)

changed_columns = int(

    transformation_df["Changed_Cells"].gt(0).sum()
)

numeric_columns_verified = int(

    processed_df["Numeric_Columns_Verified"].sum()
)

empty_columns = int(

    processed_df["Entirely_Empty_Columns"].sum()
)

valid_primary_keys = int(

    processed_df["Primary_Key_Valid"].sum()
)


# ============================================================
# 11. REVERIFY STANDARDISED SOURCE INTEGRITY
# ============================================================

standardised_integrity_preserved = all(

    calculate_sha256(

        input_files[row["Table_Name"]]

    ) == str(row["Processed_SHA256"])

    for _, row in manifest.iterrows()
)


# ============================================================
# 12. VALIDATE ENTERPRISE TRANSFORMATION
# ============================================================

blocking_controls_passed = (

    len(processed_df) == EXPECTED_TABLES

    and total_records == EXPECTED_RECORDS

    and total_columns == EXPECTED_COLUMNS

    and total_missing == EXPECTED_MISSING

    and len(transformation_df) == EXPECTED_COLUMNS

    and not transformation_df.duplicated(
        ["Table_Name", "Column_Name"]
    ).any()

    and column_keys(transformation_df)
        == column_keys(rules)

    and valid_primary_keys == EXPECTED_TABLES

    and numeric_columns_verified == 203

    and empty_columns == 5

    and standardised_integrity_preserved

    and reconciliation_df[
        "Record_Count_Preserved"
    ].all()

    and reconciliation_df[
        "Schema_Preserved"
    ].all()

    and reconciliation_df[
        "Missing_Values_Preserved"
    ].all()

    and reconciliation_df[
        "Export_Values_Reconciled"
    ].all()

    and transformation_df[
        "Missing_Positions_Preserved"
    ].all()

    and exception_df.empty
)


# ============================================================
# 13. EXPORT QUALITY REPORTS
# ============================================================

outputs = {

    "63_enterprise_transformation_log.csv":
        transformation_df,

    "64_processed_dataset_manifest.csv":
        processed_df,

    "65_transformation_reconciliation.csv":
        reconciliation_df,

    "66_transformation_exceptions.csv":
        exception_df
}

for filename, data in outputs.items():

    data.to_csv(

        QUALITY_DIR / filename,

        index=False
    )

    print(f"Saved: {filename}")


# ============================================================
# 14. PUBLISH PROCESSED DATASETS
# ============================================================

published = False

if blocking_controls_passed:

    if OUTPUT_DIR.exists():

        OUTPUT_DIR.rmdir()

    temporary_dir.rename(
        OUTPUT_DIR
    )

    published = True

    print(
        "\nProcessed datasets published successfully."
    )

else:

    print(
        "\nBlocking validation controls failed."
    )

    print(
        "Datasets retained in temporary directory."
    )


# ============================================================
# 15. GENERATE TRANSFORMATION SUMMARY
# ============================================================

summary = f"""
ENTERPRISE DATA TRANSFORMATION
===============================

PROJECT INFORMATION
-------------------
Project: Enterprise Business Health Intelligence

SOURCE DATA INTEGRITY
---------------------
Standardised source files verified:
{len(integrity_df)}

Standardised source integrity preserved:
{standardised_integrity_preserved}

DATASET PROCESSING
------------------
Tables processed: {len(processed_df)}
Columns preserved: {total_columns}
Records preserved: {total_records:,}

Column treatment rules processed:
{len(transformation_df)}

IDENTIFIER AND NUMERIC PROTECTION
---------------------------------
Valid primary-key candidates:
{valid_primary_keys}

Numeric columns verified:
{numeric_columns_verified}

MISSING-VALUE PRESERVATION
--------------------------
Missing cells preserved:
{total_missing:,}

Entirely empty columns retained:
{empty_columns}

Missing values imputed: 0
Records deleted: 0

TRANSFORMATION RESULTS
-----------------------
Columns with actual value changes:
{changed_columns}

Total cells changed in Stage 3.4:
{total_changed_cells:,}

Columns preserved without value changes:
{len(transformation_df) - changed_columns}

DATA QUALITY VALIDATION
------------------------
Record counts reconciled:
{reconciliation_df["Record_Count_Preserved"].all()}

Schemas preserved:
{reconciliation_df["Schema_Preserved"].all()}

Missing-value counts preserved:
{reconciliation_df["Missing_Values_Preserved"].all()}

Missing-value positions preserved:
{transformation_df["Missing_Positions_Preserved"].all()}

All primary keys valid:
{valid_primary_keys == EXPECTED_TABLES}

Export values reconciled:
{reconciliation_df["Export_Values_Reconciled"].all()}

Transformation exceptions:
{len(exception_df)}

Blocking controls passed:
{blocking_controls_passed}

Processed datasets published:
{published}

OUTPUT DIRECTORY
-----------------
{OUTPUT_DIR if published else temporary_dir}

TRANSFORMATION STATUS DISTRIBUTION
-----------------------------------
"""

summary += (

    transformation_df["Transformation_Status"]

    .value_counts()

    .to_string()
)

summary += """

APPLIED TREATMENT DISTRIBUTION
-------------------------------
"""

summary += (

    transformation_df["Applied_Action"]

    .value_counts()

    .to_string()
)

summary += """

METHODOLOGICAL NOTES
--------------------
1. Standardised source files were not overwritten.

2. Only verified and authorised date-format
   transformations were permitted.

3. Numeric values were preserved as exact text
   in CSV files.

4. Numeric precision and integer range were
   revalidated without floating-point conversion.

5. Standardised identifiers were preserved.

6. Missing-value counts and positions were preserved.

7. Entirely empty columns were retained.

8. No automatic category merging was performed.

9. No general whitespace trimming was performed.

10. No records were intentionally deleted.

11. All exported tables were reloaded and reconciled.

12. CSV files do not enforce database data types.

13. Database-specific typing will be implemented
    during Stage 4.

14. Post-transformation relationship validation
    remains necessary.

15. Final quality certification has not yet
    been completed.

OUTPUT FILES
------------
62_standardised_integrity_verification.csv
63_enterprise_transformation_log.csv
64_processed_dataset_manifest.csv
65_transformation_reconciliation.csv
66_transformation_exceptions.csv
67_enterprise_transformation_summary.txt
"""

summary += (

    "\nStage 3.4 completed successfully.\n"

    if published

    else "\nStage 3.4 requires further review.\n"
)

summary_path = (

    QUALITY_DIR

    / "67_enterprise_transformation_summary.txt"
)

summary_path.write_text(

    summary,

    encoding="utf-8"
)

print("\n" + summary)
