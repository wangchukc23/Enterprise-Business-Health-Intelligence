
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 3.3: Missing-Value and Data-Type Treatment
# ============================================================

from pathlib import Path
from decimal import Decimal, InvalidOperation
from datetime import date, datetime
import hashlib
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
            / "41_column_transformation_policy.csv"
        )

        if required_file.is_file():
            return path

    raise FileNotFoundError(
        "Project root could not be located."
    )

ROOT = find_project_root()

REFERENCE_DIR = ROOT / "02_Data" / "Reference"

QUALITY_DIR = (
    ROOT / "02_Data" / "Data_Quality_Reports"
)

STANDARDISED_DIR = (
    ROOT
    / "02_Data"
    / "Processed"
    / "01_Standardised"
)

QUALITY_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 65)
print("ENTERPRISE DATA-TYPE AND MISSING-VALUE ASSESSMENT")
print("=" * 65)

print("Project root:", ROOT)

# ============================================================
# 2. LOAD PREVIOUS STAGE OUTPUTS
# ============================================================

policies = pd.read_csv(
    QUALITY_DIR
    / "41_column_transformation_policy.csv"
)

table_plan = pd.read_csv(
    QUALITY_DIR
    / "42_table_cleaning_plan.csv"
)

manifest = pd.read_csv(
    QUALITY_DIR
    / "50_identifier_processing_manifest.csv"
)

column_dictionary = pd.read_csv(
    REFERENCE_DIR
    / "34_enterprise_column_dictionary.csv"
)

if len(policies) != 922:
    raise ValueError("Expected 922 column policies.")

if len(table_plan) != 82:
    raise ValueError("Expected 82 table plans.")

if len(manifest) != 82:
    raise ValueError("Expected 82 standardised tables.")

if policies.duplicated(
    ["Table_Name", "Column_Name"]
).any():

    raise ValueError(
        "Duplicate column policies detected."
    )

if column_dictionary.duplicated(
    ["Table_Name", "Column_Name"]
).any():

    raise ValueError(
        "Duplicate column dictionary entries."
    )

if table_plan["Table_Name"].duplicated().any():
    raise ValueError("Duplicate table plans.")

if manifest["Table_Name"].duplicated().any():
    raise ValueError("Duplicate manifest entries.")

table_lookup = (
    table_plan.set_index("Table_Name")
    .to_dict("index")
)

column_lookup = (
    column_dictionary
    .set_index(["Table_Name", "Column_Name"])
    .to_dict("index")
)

policy_keys = set(
    policies[["Table_Name", "Column_Name"]]
    .itertuples(index=False, name=None)
)

if policy_keys != set(column_lookup):
    raise ValueError(
        "Column policies and dictionary do not reconcile."
    )

# ============================================================
# 3. VERIFY STANDARDISED DATA INTEGRITY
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

standardised_files = {
    file.stem: file
    for file in STANDARDISED_DIR.glob("*.csv")
}

if len(standardised_files) != 82:

    raise ValueError(
        "Expected 82 standardised CSV files."
    )

if set(standardised_files) != set(
    manifest["Table_Name"]
):

    raise ValueError(
        "Standardised files do not match manifest."
    )

if set(standardised_files) != set(table_lookup):
    raise ValueError(
        "Standardised files do not match table plans."
    )

print("\nVerifying standardised data integrity...")

for _, row in manifest.iterrows():

    table = row["Table_Name"]

    file_path = standardised_files[table]

    current_hash = calculate_sha256(file_path)

    if current_hash != str(row["Processed_SHA256"]):

        raise ValueError(
            f"Standardised file integrity failure: {table}"
        )

print("All 82 standardised file hashes verified.")

# ============================================================
# 4. DATA LOADING FUNCTIONS
# ============================================================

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

def comparison_values(series):

    return (
        series.astype("string")
        .str.strip()
        .replace("", pd.NA)
    )

# ============================================================
# 5. NUMERIC VALIDATION FUNCTIONS
# ============================================================

NUMERIC_PATTERN = re.compile(
    r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)"
    r"(?:[eE][+-]?[0-9]+)?"
)

INTEGER_PATTERN = re.compile(r"[+-]?[0-9]+")

BIGINT_MIN = -(2 ** 63)
BIGINT_MAX = (2 ** 63) - 1

# Conservative provisional DECIMAL precision limit.
MAX_DECIMAL_PRECISION = 38

def decimal_dimensions(number):

    parts = number.as_tuple()

    digits = len(parts.digits)

    exponent = parts.exponent

    scale = max(-exponent, 0)

    integer_digits = max(
        digits + exponent,
        0
    )

    return integer_digits, scale

def assess_numeric(values, inferred_type):

    frequencies = values.dropna().value_counts()

    valid_rows = 0
    invalid_rows = 0
    out_of_range_rows = 0

    maximum_integer_digits = 0
    maximum_scale = 0

    minimum_value = None
    maximum_value = None

    invalid_examples = []

    for value, frequency in frequencies.items():

        frequency = int(frequency)

        try:

            if not NUMERIC_PATTERN.fullmatch(value):
                raise ValueError("Invalid numeric format")

            if inferred_type == "Integer candidate":

                if not INTEGER_PATTERN.fullmatch(value):
                    raise ValueError("Invalid integer format")

            number = Decimal(value)

            if not number.is_finite():
                raise ValueError("Non-finite number")

            integer_digits, scale = decimal_dimensions(
                number
            )

            maximum_integer_digits = max(
                maximum_integer_digits,
                integer_digits
            )

            maximum_scale = max(
                maximum_scale,
                scale
            )

            if inferred_type == "Integer candidate":

                if number < BIGINT_MIN or number > BIGINT_MAX:

                    out_of_range_rows += frequency

            valid_rows += frequency

            if minimum_value is None or number < minimum_value:

                minimum_value = number

            if maximum_value is None or number > maximum_value:

                maximum_value = number

        except (
            InvalidOperation,
            ValueError,
            OverflowError
        ):

            invalid_rows += frequency

            if len(invalid_examples) < 5:
                invalid_examples.append(str(value))

    required_precision = max(
        1,
        maximum_integer_digits + maximum_scale
    )

    if inferred_type == "Integer candidate":

        recommended_type = "BIGINT"

        precision_supported = (
            out_of_range_rows == 0
        )

    else:

        recommended_type = (
            f"DECIMAL({required_precision},"
            f"{maximum_scale})"
        )

        precision_supported = (
            required_precision
            <= MAX_DECIMAL_PRECISION
        )

    populated_rows = int(values.notna().sum())

    passed = (

        populated_rows > 0

        and invalid_rows == 0

        and out_of_range_rows == 0

        and precision_supported
    )

    return {

        "Populated_Rows": populated_rows,

        "Valid_Numeric_Rows": valid_rows,

        "Invalid_Numeric_Rows": invalid_rows,

        "Out_Of_Range_Rows": out_of_range_rows,

        "Maximum_Integer_Digits":
            maximum_integer_digits,

        "Maximum_Decimal_Scale":
            maximum_scale,

        "Required_Precision":
            required_precision,

        "Minimum_Value":
            str(minimum_value)
            if minimum_value is not None else "",

        "Maximum_Value":
            str(maximum_value)
            if maximum_value is not None else "",

        "Recommended_SQL_Type":
            recommended_type if passed else "TEXT",

        "Numeric_Validation_Passed": passed,

        "Invalid_Examples":
            " | ".join(invalid_examples)
    }

# ============================================================
# 6. DATE AND TIMESTAMP VALIDATION FUNCTIONS
# ============================================================

ISO_DATE_PATTERN = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
)

YEAR_FIRST_SLASH_PATTERN = re.compile(
    r"[0-9]{4}/[0-9]{2}/[0-9]{2}"
)

ISO_TIMESTAMP_PATTERN = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
    r"[T ][0-9]{2}:[0-9]{2}"
    r"(?::[0-9]{2}(?:\.[0-9]+)?)?"
    r"(?:Z|[+-][0-9]{2}:[0-9]{2})?"
)

def assess_temporal(values, inferred_type):

    frequencies = values.dropna().value_counts()

    valid_rows = 0
    invalid_rows = 0

    iso_rows = 0
    slash_date_rows = 0

    timezone_rows = 0
    timezone_free_rows = 0

    maximum_fractional_digits = 0

    invalid_examples = []
    formats = set()

    minimum_date = None
    maximum_date = None

    for value, frequency in frequencies.items():

        frequency = int(frequency)

        try:

            if inferred_type == "Date candidate":

                if ISO_DATE_PATTERN.fullmatch(value):

                    parsed = date.fromisoformat(value)

                    formats.add("YYYY-MM-DD")

                    iso_rows += frequency

                elif YEAR_FIRST_SLASH_PATTERN.fullmatch(value):

                    parsed = date.fromisoformat(
                        value.replace("/", "-")
                    )

                    formats.add("YYYY/MM/DD")

                    slash_date_rows += frequency

                else:

                    raise ValueError(
                        "Unconfirmed date format"
                    )

                current_date = parsed.isoformat()

            else:

                if not ISO_TIMESTAMP_PATTERN.fullmatch(value):

                    raise ValueError(
                        "Unconfirmed timestamp format"
                    )

                parsed = datetime.fromisoformat(
                    value.replace("Z", "+00:00")
                )

                if parsed.tzinfo is not None:

                    timezone_rows += frequency

                    formats.add("ISO timestamp with timezone")

                else:

                    timezone_free_rows += frequency

                    formats.add("ISO timestamp without timezone")

                fractional_match = re.search(
                    r":[0-9]{2}\.([0-9]+)",
                    value
                )

                if fractional_match:

                    maximum_fractional_digits = max(

                        maximum_fractional_digits,

                        len(fractional_match.group(1))
                    )

                current_date = parsed.date().isoformat()

                iso_rows += frequency

            valid_rows += frequency

            if minimum_date is None or current_date < minimum_date:

                minimum_date = current_date

            if maximum_date is None or current_date > maximum_date:

                maximum_date = current_date

        except (ValueError, OverflowError):

            invalid_rows += frequency

            if len(invalid_examples) < 5:

                invalid_examples.append(str(value))

    populated_rows = int(values.notna().sum())

    passed = (

        populated_rows > 0

        and invalid_rows == 0
    )

    mixed_timezone = (

        timezone_rows > 0

        and timezone_free_rows > 0
    )

    if not passed:

        target_type = "TEXT"

        action = "Preserve pending temporal format review"

    elif inferred_type == "Date candidate":

        target_type = "DATE"

        if slash_date_rows > 0:

            action = "Convert verified year-first slash dates to ISO"

        else:

            action = "Preserve validated ISO dates"

    elif mixed_timezone:

        target_type = "TEXT"

        action = "Preserve mixed timezone timestamps"

    elif maximum_fractional_digits > 6:

        target_type = "TEXT"

        action = "Preserve high-precision timestamp text"

    elif timezone_rows > 0:

        target_type = "TIMESTAMP WITH TIME ZONE"

        action = "Preserve timestamp and timezone representation"

    else:

        target_type = "TIMESTAMP"

        action = "Preserve validated timestamp representation"

    return {

        "Populated_Rows": populated_rows,

        "Valid_Temporal_Rows": valid_rows,

        "Invalid_Temporal_Rows": invalid_rows,

        "ISO_Format_Rows": iso_rows,

        "Year_First_Slash_Date_Rows":
            slash_date_rows,

        "Detected_Formats":
            " | ".join(sorted(formats)),

        "Timezone_Aware_Rows": timezone_rows,

        "Timezone_Free_Rows": timezone_free_rows,

        "Mixed_Timezone_Representation":
            mixed_timezone,

        "Maximum_Fractional_Second_Digits":
            maximum_fractional_digits,

        "Minimum_Calendar_Date":
            minimum_date or "",

        "Maximum_Calendar_Date":
            maximum_date or "",

        "Recommended_SQL_Type": target_type,

        "Recommended_Action": action,

        "Temporal_Validation_Passed": passed,

        "Invalid_Examples":
            " | ".join(invalid_examples)
    }

# ============================================================
# 7. CATEGORICAL VALUE ASSESSMENT
# ============================================================

def assess_categories(values):

    populated = values.dropna()

    distinct = populated.drop_duplicates()

    comparison = pd.DataFrame({

        "Original_Category": distinct,

        "Comparison_Category":
            distinct.str.casefold()

    })

    counts = (

        comparison.groupby("Comparison_Category")

        ["Original_Category"]

        .nunique()
    )

    possible_variants = counts[counts > 1]

    return {

        "Distinct_Categories":
            populated.nunique(),

        "Potential_Case_Variant_Groups":
            len(possible_variants),

        "Most_Frequent_Category_Count":
            int(populated.value_counts().iloc[0])
            if len(populated) else 0,

        "Automatic_Category_Merging":
            False,

        "Recommended_Action":
            "Review case variants without automatic merging"
            if len(possible_variants)
            else "Preserve existing categories"
    }

# ============================================================
# 8. INITIALISE OUTPUT REGISTERS
# ============================================================

missing_records = []
numeric_records = []
temporal_records = []
categorical_records = []
undetermined_records = []
type_mapping = []
treatment_rules = []
exceptions = []

processed_tables = 0
processed_records = 0
processed_columns = 0

total_missing_before = 0
total_missing_current = 0

# ============================================================
# 9. ASSESS ALL ENTERPRISE TABLES
# ============================================================

print("\nAssessing enterprise attributes...\n")

for number, (table, file_path) in enumerate(
    sorted(standardised_files.items()),
    start=1
):

    print(f"[{number}/82] Assessing {table}")

    df = read_csv_safe(file_path)

    rows, columns = df.shape

    expected_rows = int(
        table_lookup[table]["Expected_Record_Count"]
    )

    expected_columns = int(
        table_lookup[table]["Expected_Column_Count"]
    )

    if rows != expected_rows:

        raise ValueError(
            f"Unexpected record count: {table}"
        )

    if columns != expected_columns:

        raise ValueError(
            f"Unexpected column count: {table}"
        )

    table_policies = policies[
        policies["Table_Name"] == table
    ]

    if set(table_policies["Column_Name"]) != set(df.columns):

        raise ValueError(
            f"Schema mismatch: {table}"
        )

    for _, policy in table_policies.iterrows():

        column = policy["Column_Name"]

        inferred_type = policy["Inferred_Data_Type"]

        key_role = str(policy["Key_Role"])

        values = comparison_values(df[column])

        missing_count = int(values.isna().sum())

        populated_count = int(values.notna().sum())

        previous_missing = int(

            column_lookup[(table, column)]
            ["Missing_Count"]
        )

        total_missing_before += previous_missing

        total_missing_current += missing_count

        missing_percentage = (

            missing_count / rows * 100

            if rows else 0
        )

        identity = {

            "Table_Name": table,

            "Column_Name": column
        }

        target_type = "TEXT"

        action = "Preserve source representation"

        status = "Preserve"

        # ----------------------------------------------------
        # Missing-value assessment
        # ----------------------------------------------------

        is_primary_key = "Primary key" in key_role

        is_foreign_key = "Foreign key" in key_role

        if is_primary_key:

            missing_policy = (
                "Missing primary keys prohibited"
            )

        elif is_foreign_key:

            missing_policy = (
                "Preserve missing foreign keys; "
                "confirm business optionality"
            )

        else:

            missing_policy = (
                "Preserve missing values without imputation"
            )

        missing_records.append({

            **identity,

            "Key_Role": key_role,

            "Total_Rows": rows,

            "Populated_Rows": populated_count,

            "Missing_Count_Before": previous_missing,

            "Missing_Count_Current": missing_count,

            "Missing_Percentage":
                round(missing_percentage, 6),

            "Missing_Count_Changed":
                missing_count != previous_missing,

            "Entirely_Empty_Column":
                populated_count == 0,

            "Missing_Value_Policy":
                missing_policy,

            "Imputation_Allowed": False,

            "Row_Deletion_Allowed": False
        })

        if missing_count != previous_missing:

            exceptions.append({

                **identity,

                "Issue_Type":
                    "Missing-value reconciliation failure",

                "Affected_Rows":
                    abs(missing_count - previous_missing),

                "Priority": "Critical",

                "Recommended_Action":
                    "Investigate unexpected null-count change"
            })

        if is_primary_key and missing_count > 0:

            exceptions.append({

                **identity,

                "Issue_Type":
                    "Missing primary key",

                "Affected_Rows": missing_count,

                "Priority": "Critical",

                "Recommended_Action":
                    "Investigate primary-key integrity"
            })

        # ----------------------------------------------------
        # Identifier preservation
        # ----------------------------------------------------

        if inferred_type == "Identifier":

            target_type = "TEXT"

            action = (
                "Preserve standardised identifier exactly"
            )

            status = "Validated preservation policy"

        # ----------------------------------------------------
        # Decimal and integer assessment
        # ----------------------------------------------------

        elif inferred_type in [

            "Decimal candidate",

            "Integer candidate"
        ]:

            result = assess_numeric(
                values,
                inferred_type
            )

            numeric_records.append({

                **identity,

                "Inferred_Data_Type": inferred_type,

                **result
            })

            target_type = result["Recommended_SQL_Type"]

            if result["Numeric_Validation_Passed"]:

                action = (
                    "Preserve exact numeric text in CSV; "
                    "apply validated type during database loading"
                )

                status = "Validated numeric candidate"

            else:

                action = (
                    "Preserve source text pending numeric review"
                )

                status = "Review required"

                exceptions.append({

                    **identity,

                    "Issue_Type":
                        "Numeric type or precision review",

                    "Affected_Rows":
                        result["Invalid_Numeric_Rows"]
                        + result["Out_Of_Range_Rows"],

                    "Priority": "High",

                    "Recommended_Action":
                        "Review numeric format, range or precision"
                })

        # ----------------------------------------------------
        # Date and timestamp assessment
        # ----------------------------------------------------

        elif inferred_type in [

            "Date candidate",

            "Timestamp candidate"
        ]:

            result = assess_temporal(
                values,
                inferred_type
            )

            temporal_records.append({

                **identity,

                "Inferred_Data_Type": inferred_type,

                **result
            })

            target_type = result["Recommended_SQL_Type"]

            action = result["Recommended_Action"]

            if target_type != "TEXT":

                status = "Validated temporal candidate"

            else:

                status = "Review required"

                exceptions.append({

                    **identity,

                    "Issue_Type":
                        "Temporal representation review",

                    "Affected_Rows":
                        result["Invalid_Temporal_Rows"],

                    "Priority": "High",

                    "Recommended_Action": action
                })

        # ----------------------------------------------------
        # Categorical assessment
        # ----------------------------------------------------

        elif inferred_type == "Categorical text":

            result = assess_categories(values)

            categorical_records.append({

                **identity,

                **result
            })

            target_type = "TEXT"

            action = result["Recommended_Action"]

            status = "Validated preservation policy"

            if result["Potential_Case_Variant_Groups"] > 0:

                status = "Category review required"

                exceptions.append({

                    **identity,

                    "Issue_Type":
                        "Potential categorical case variants",

                    "Affected_Rows": None,

                    "Priority": "Medium",

                    "Recommended_Action":
                        "Confirm category semantics before merging"
                })

        # ----------------------------------------------------
        # Undetermined attributes
        # ----------------------------------------------------

        elif inferred_type == "Undetermined":

            undetermined_records.append({

                **identity,

                "Total_Rows": rows,

                "Populated_Rows": populated_count,

                "Missing_Count": missing_count,

                "Distinct_Nonblank_Values":
                    values.nunique(),

                "Entirely_Empty":
                    populated_count == 0,

                "Recommended_SQL_Type": "TEXT",

                "Recommended_Action":
                    "Retain attribute without inventing values"
            })

            target_type = "TEXT"

            action = "Preserve undetermined attribute"

            status = "Definition review required"

        # ----------------------------------------------------
        # General text preservation
        # ----------------------------------------------------

        elif inferred_type == "Text":

            target_type = "TEXT"

            action = "Preserve original text"

            status = "Validated preservation policy"

        else:

            status = "Unsupported type requires review"

            exceptions.append({

                **identity,

                "Issue_Type":
                    "Unsupported inferred data type",

                "Affected_Rows": populated_count,

                "Priority": "Medium",

                "Recommended_Action":
                    "Review attribute and preserve source text"
            })

        # ----------------------------------------------------
        # Final data-type mapping
        # ----------------------------------------------------

        type_mapping.append({

            **identity,

            "Business_Process":
                policy["Business_Process"],

            "Original_Inferred_Type":
                inferred_type,

            "Previous_Proposed_SQL_Type":
                policy["Proposed_Target_Type"],

            "Recommended_SQL_Type":
                target_type,

            "Key_Role": key_role,

            "Observed_Nullable":
                missing_count > 0,

            "Required_Nullability_Confirmed":
                False,

            "Validation_Status": status,

            "Database_Compatibility_Confirmed":
                False
        })

        # ----------------------------------------------------
        # Treatment rule for Stage 3.4
        # ----------------------------------------------------

        treatment_rules.append({

            **identity,

            "Recommended_SQL_Type": target_type,

            "Transformation_Action": action,

            "Missing_Value_Action":
                "Preserve source missing values",

            "Automatic_Imputation_Allowed": False,

            "Automatic_Row_Deletion_Allowed": False,

            "Automatic_Category_Merging_Allowed": False,

            "Automatic_Whitespace_Trimming_Allowed": False,

            "Validation_Status": status,

            "Implementation_Status":
                "Pending Stage 3.4"
        })

    processed_tables += 1

    processed_records += rows

    processed_columns += columns

    del df

# ============================================================
# 10. CREATE OUTPUT DATAFRAMES
# ============================================================

missing_df = pd.DataFrame(missing_records)

numeric_df = pd.DataFrame(numeric_records)

temporal_df = pd.DataFrame(temporal_records)

categorical_df = pd.DataFrame(categorical_records)

undetermined_df = pd.DataFrame(undetermined_records)

mapping_df = pd.DataFrame(type_mapping)

rules_df = pd.DataFrame(treatment_rules)

exceptions_df = pd.DataFrame(

    exceptions,

    columns=[

        "Table_Name",

        "Column_Name",

        "Issue_Type",

        "Affected_Rows",

        "Priority",

        "Recommended_Action"
    ]
)

# ============================================================
# 11. VALIDATE ASSESSMENT COMPLETENESS
# ============================================================

numeric_passed = int(

    numeric_df["Numeric_Validation_Passed"].sum()
)

temporal_passed = int(

    temporal_df["Temporal_Validation_Passed"].sum()
)

columns_with_missing = int(

    missing_df["Missing_Count_Current"].gt(0).sum()
)

empty_columns = int(

    missing_df["Entirely_Empty_Column"].sum()
)

missing_count_changes = int(

    missing_df["Missing_Count_Changed"].sum()
)

critical_exceptions = int(

    exceptions_df["Priority"].eq("Critical").sum()
)

standardised_integrity_preserved = all(

    calculate_sha256(
        standardised_files[row["Table_Name"]]
    ) == str(row["Processed_SHA256"])

    for _, row in manifest.iterrows()
)

assessment_complete = (

    processed_tables == 82

    and processed_records == 2270230

    and processed_columns == 922

    and len(mapping_df) == 922

    and len(rules_df) == 922

    and len(missing_df) == 922

    and len(numeric_df) == 203

    and len(temporal_df) == 119

    and len(categorical_df) == 143

    and len(undetermined_df) == 3

    and not mapping_df.duplicated(
        ["Table_Name", "Column_Name"]
    ).any()

    and missing_count_changes == 0

    and total_missing_current == total_missing_before

    and critical_exceptions == 0

    and standardised_integrity_preserved
)

# ============================================================
# 12. EXPORT QUALITY ASSESSMENT FILES
# ============================================================

outputs = {

    "53_missing_value_assessment.csv":
        missing_df,

    "54_numeric_precision_validation.csv":
        numeric_df,

    "55_temporal_format_validation.csv":
        temporal_df,

    "56_categorical_value_assessment.csv":
        categorical_df,

    "57_undetermined_attribute_review.csv":
        undetermined_df,

    "58_final_data_type_mapping.csv":
        mapping_df,

    "59_data_type_treatment_rules.csv":
        rules_df,

    "60_data_type_validation_exceptions.csv":
        exceptions_df
}

for filename, data in outputs.items():

    data.to_csv(

        QUALITY_DIR / filename,

        index=False
    )

    print(f"Saved: {filename}")

# ============================================================
# 13. GENERATE CONSOLIDATED SUMMARY
# ============================================================

summary = f"""
ENTERPRISE DATA-TYPE AND MISSING-VALUE ASSESSMENT
=================================================

PROJECT INFORMATION
-------------------
Project: Enterprise Business Health Intelligence

DATASET COVERAGE
----------------
Tables assessed: {processed_tables}
Columns assessed: {processed_columns}
Records assessed: {processed_records:,}

SOURCE INTEGRITY
----------------
Standardised files verified: {len(manifest)}
Standardised data integrity preserved:
{standardised_integrity_preserved}

MISSING-VALUE ASSESSMENT
------------------------
Columns assessed: {len(missing_df)}
Columns containing missing values: {columns_with_missing}
Entirely empty columns: {empty_columns}

Missing cells before standardisation:
{total_missing_before:,}

Missing cells after standardisation:
{total_missing_current:,}

Columns with changed missing-value counts:
{missing_count_changes}

Missing values imputed: 0
Records deleted: 0

NUMERIC VALIDATION
------------------
Numeric columns assessed: {len(numeric_df)}
Numeric columns passed: {numeric_passed}
Numeric columns requiring review:
{len(numeric_df) - numeric_passed}

TEMPORAL VALIDATION
-------------------
Date and timestamp columns assessed:
{len(temporal_df)}

Temporal format checks passed:
{temporal_passed}

Temporal format checks failed:
{len(temporal_df) - temporal_passed}

CATEGORICAL ASSESSMENT
----------------------
Categorical columns assessed: {len(categorical_df)}

Columns with potential case variants:
{categorical_df["Potential_Case_Variant_Groups"].gt(0).sum()}

UNDETERMINED ATTRIBUTES
-----------------------
Undetermined columns assessed:
{len(undetermined_df)}

DATA-TYPE MAPPING
------------------
Column mappings generated: {len(mapping_df)}
Treatment rules generated: {len(rules_df)}

EXCEPTION MANAGEMENT
---------------------
Total exceptions recorded: {len(exceptions_df)}
Critical exceptions: {critical_exceptions}

ASSESSMENT VALIDATION
----------------------
Record count reconciled:
{processed_records == 2270230}

Column count reconciled:
{processed_columns == 922}

Missing-value counts reconciled:
{missing_count_changes == 0}

Assessment complete:
{assessment_complete}

RECOMMENDED SQL DATA TYPE DISTRIBUTION
--------------------------------------
"""

summary += (

    mapping_df["Recommended_SQL_Type"]

    .value_counts()

    .to_string()
)

summary += """

VALIDATION STATUS DISTRIBUTION
------------------------------
"""

summary += (

    mapping_df["Validation_Status"]

    .value_counts()

    .to_string()
)

summary += """

EXCEPTION DISTRIBUTION
-----------------------
"""

if exceptions_df.empty:

    summary += "No exceptions recorded."

else:

    summary += (

        exceptions_df["Issue_Type"]

        .value_counts()

        .to_string()
    )

summary += """

METHODOLOGICAL NOTES
--------------------
1. Standardised source files were not modified.

2. Missing values were preserved without imputation.

3. Numeric validation used exact Decimal arithmetic.

4. Integer values were assessed against the signed
   64-bit integer range.

5. Decimal precision and scale were calculated from
   observed source representations.

6. A provisional maximum decimal precision of 38
   digits was used for screening.

7. Ambiguous temporal formats were not automatically
   converted.

8. Timestamp precision and timezone information
   were assessed and preserved in source text.

9. Categorical variants were not automatically merged.

10. Undetermined attributes were retained.

11. Recommended SQL types remain subject to database
    engine compatibility checks.

12. No final data transformation was performed.

13. Assessment completion does not mean every
    attribute has passed type validation.

14. Unresolved attributes are retained as TEXT
    pending further review where necessary.

OUTPUT FILES
------------
53_missing_value_assessment.csv
54_numeric_precision_validation.csv
55_temporal_format_validation.csv
56_categorical_value_assessment.csv
57_undetermined_attribute_review.csv
58_final_data_type_mapping.csv
59_data_type_treatment_rules.csv
60_data_type_validation_exceptions.csv
61_data_type_and_missing_values_summary.txt
"""

summary += (

    "\nStage 3.3 assessment completed successfully.\n"

    if assessment_complete

    else "\nStage 3.3 requires further review.\n"
)

summary_path = (

    QUALITY_DIR

    / "61_data_type_and_missing_values_summary.txt"
)

summary_path.write_text(

    summary,

    encoding="utf-8"
)

print("\n" + summary)

print("\nOutput directory:", QUALITY_DIR)