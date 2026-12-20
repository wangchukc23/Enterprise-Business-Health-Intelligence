"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
======================================================================
Script 30A: Manufacturing Assessment Correction

Purpose:
    Correct Script 30 attribute classification logic.
    Introduce classification safeguards.
    Preserve the original Python script.
    Validate corrected code before execution.

Database modifications: None
Source data modifications: None
======================================================================
"""

from pathlib import Path
from datetime import datetime
from collections import Counter

import ast
import hashlib
import shutil
import re


# =====================================================================
# 1. CONFIGURATION
# =====================================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

TARGET = (
    ROOT
    / "04_SQL"
    / "ETL"
    / "30_manufacturing_data_assessment.py"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

BACKUP_DIRECTORY = (
    ROOT
    / "04_SQL"
    / "Database"
    / "Backups"
    / "Manufacturing_Script_Correction_Runs"
    / RUN_ID
)

BACKUP_DIRECTORY.mkdir(
    parents=True,
    exist_ok=False
)


# =====================================================================
# 2. SUPPORT FUNCTIONS
# =====================================================================

def sha256(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest().upper()


def require(condition, description):

    if not condition:

        raise RuntimeError(description)

    print(f"PASS: {description}")


# =====================================================================
# 3. VERIFY ORIGINAL SCRIPT
# =====================================================================

print("=" * 75)
print("SCRIPT 30 AUTOMATED CORRECTION")
print("=" * 75)

require(
    TARGET.is_file(),
    "Original Script 30 exists"
)

original_hash = sha256(TARGET)

source = TARGET.read_text(
    encoding="utf-8-sig"
)

ast.parse(source)

require(
    '"date" in inferred' in source,
    "Original classification defect identified"
)

require(
    source.count(
        "def classify_attribute("
    ) == 1,
    "Exactly one classification function identified"
)

require(
    "def validate_attribute_classification(" not in source,
    "No conflicting classification validation function"
)


# =====================================================================
# 4. PRESERVE ORIGINAL SCRIPT
# =====================================================================

backup = (
    BACKUP_DIRECTORY
    / "30_manufacturing_data_assessment_original.py"
)

shutil.copy2(
    TARGET,
    backup
)

require(
    sha256(backup) == original_hash,
    "Original script backup verified"
)

print(f"Backup location: {backup}")


# =====================================================================
# 5. CORRECT ATTRIBUTE CLASSIFICATION
# =====================================================================

replacement_function = '''
def classify_attribute(table, column, declared_type):

    metadata = COLUMN_METADATA[(table, column)]

    inferred_type = get_field(
        metadata,
        [
            "Inferred_Data_Type",
            "Inferred_Type",
            "Logical_Data_Type",
            "Data_Type"
        ],
        required=False
    )

    inferred = str(inferred_type).strip().lower()

    # Remove metadata qualifiers before classification.

    inferred = re.sub(
        r"\\bcandidate\\b",
        "",
        inferred
    ).strip()

    inferred = re.sub(
        r"\\s+",
        " ",
        inferred
    )

    tokens = set(
        re.findall(
            r"[a-z]+",
            inferred
        )
    )

    name = normalize(column)

    sql_type = declared_type.strip().upper()

    if "identifier" in tokens:

        category = "Identifier"

    elif tokens.intersection({
        "decimal",
        "integer",
        "numeric",
        "number",
        "float",
        "real",
        "double",
        "bigint",
        "smallint"
    }):

        category = "Numeric"

    elif tokens.intersection({
        "date",
        "datetime",
        "timestamp"
    }):

        category = "Temporal"

    elif tokens.intersection({
        "categorical",
        "category",
        "boolean",
        "bool"
    }):

        category = "Categorical"

    elif tokens.intersection({
        "text",
        "string"
    }):

        category = "Text"

    elif "undetermined" in tokens:

        category = "Undetermined"

    elif name.endswith("id"):

        category = "Identifier"

    elif sql_type in {
        "INTEGER",
        "REAL",
        "NUMERIC",
        "DECIMAL",
        "FLOAT",
        "BIGINT",
        "SMALLINT",
        "DOUBLE"
    }:

        category = "Numeric"

    elif sql_type in {
        "DATE",
        "DATETIME",
        "TIMESTAMP"
    }:

        category = "Temporal"

    else:

        category = "Unclassified"

    return category, inferred_type


'''

pattern = (
    r"(?ms)^def classify_attribute\\("
    r".*?(?=^def monetary_candidate\\()"
)

# Use literal regular-expression syntax.

pattern = (
    r"(?ms)^def classify_attribute\("
    r".*?(?=^def monetary_candidate\()"
)

source, replacements = re.subn(
    pattern,
    lambda match: replacement_function.lstrip(),
    source
)

require(
    replacements == 1,
    "Classification function successfully replaced"
)

require(
    '"date" in inferred' not in source,
    "Incorrect substring comparison removed"
)


# =====================================================================
# 6. INTRODUCE CLASSIFICATION SAFEGUARDS
# =====================================================================

validation_function = '''
def validate_attribute_classification():

    section("ATTRIBUTE CLASSIFICATION QUALITY CONTROL")

    classifications = Counter(
        row["Assessment_Classification"]
        for row in COLUMN_REGISTER
    )

    require(
        "All 131 manufacturing attributes classified",
        sum(classifications.values()) == 131
    )

    require(
        "No unclassified manufacturing attributes",
        classifications.get("Unclassified", 0) == 0
    )

    require(
        "Manufacturing numeric attributes identified",
        classifications.get("Numeric", 0) > 0
    )

    require(
        "Manufacturing temporal attributes identified",
        classifications.get("Temporal", 0) > 0
    )

    for row in COLUMN_REGISTER:

        inferred = str(
            row["Original_Inferred_Type"]
        ).lower()

        tokens = set(
            re.findall(r"[a-z]+", inferred)
        )

        category = row[
            "Assessment_Classification"
        ]

        if "identifier" in tokens:

            expected = "Identifier"

        elif tokens.intersection({
            "decimal",
            "integer",
            "numeric",
            "number",
            "float",
            "real",
            "double",
            "bigint",
            "smallint"
        }):

            expected = "Numeric"

        elif tokens.intersection({
            "date",
            "datetime",
            "timestamp"
        }):

            expected = "Temporal"

        else:

            continue

        require(
            f"{row['Table']}.{row['Column']}: "
            f"metadata classification reconciled",
            category == expected,
            f"Metadata={inferred}; "
            f"Expected={expected}; "
            f"Actual={category}"
        )

    profiles = {
        (row["Table"], row["Column"]): row
        for row in COLUMN_REGISTER
    }

    batch_quantity = profiles.get(
        ("BillOfMaterial", "StandardBatchQuantity"),
        {}
    )

    require(
        "StandardBatchQuantity classified as numeric",
        batch_quantity.get(
            "Assessment_Classification"
        ) == "Numeric"
    )

    METRICS[
        "Attribute_Classification_Validation_Passed"
    ] = True

    log("\\nCorrected attribute classifications:")

    for category, count in sorted(
        classifications.items()
    ):

        log(f"{category}: {count}")

    log(
        "Attribute classification validation completed."
    )


'''

anchor = "def assess_numeric_attributes(connection):"

require(
    source.count(anchor) == 1,
    "Numeric assessment function uniquely identified"
)

source = source.replace(
    anchor,
    validation_function.lstrip() + anchor,
    1
)


# =====================================================================
# 7. UPDATE MAIN EXECUTION SEQUENCE
# =====================================================================

main_pattern = (
    r"(?m)^([ \t]+)"
    r"assess_columns\(connection\)"
    r"\s*\n"
    r"[ \t]+assess_numeric_attributes\(connection\)"
)


def update_main(match):

    indentation = match.group(1)

    return (
        indentation
        + "assess_columns(connection)\n\n"
        + indentation
        + "validate_attribute_classification()\n\n"
        + indentation
        + "assess_numeric_attributes(connection)"
    )


source, replacements = re.subn(
    main_pattern,
    update_main,
    source
)

require(
    replacements == 1,
    "Classification safeguards added to main execution"
)


# =====================================================================
# 8. ADD COMPLETE ASSESSMENT COVERAGE CONTROLS
# =====================================================================

coverage_pattern = (
    r"(?m)^([ \t]+)"
    r"assess_categorical_attributes\(connection\)"
)


def update_coverage(match):

    indentation = match.group(1)

    additional_code = '''
require(
    "Complete numeric attribute assessment",
    METRICS["Numeric_Attributes_Assessed"]
    == sum(
        row["Assessment_Classification"] == "Numeric"
        for row in COLUMN_REGISTER
    )
    and METRICS["Numeric_Attributes_Assessed"] > 0
)

require(
    "Complete temporal attribute assessment",
    METRICS["Temporal_Attributes_Assessed"]
    == sum(
        row["Assessment_Classification"] == "Temporal"
        for row in COLUMN_REGISTER
    )
    and METRICS["Temporal_Attributes_Assessed"] > 0
)
'''

    formatted = "\n".join(
        indentation + line if line else ""
        for line in additional_code.strip().splitlines()
    )

    return (
        match.group(0)
        + "\n\n"
        + formatted
    )


source, replacements = re.subn(
    coverage_pattern,
    update_coverage,
    source
)

require(
    replacements == 1,
    "Numeric and temporal coverage controls added"
)


# =====================================================================
# 9. UPDATE VERSION INFORMATION
# =====================================================================

source = source.replace(
    "Version: 1.0",
    "Version: 1.1"
)

source = source.replace(
    "| Version | 1.0 |",
    "| Version | 1.1 |"
)

source = re.sub(
    r'("Version"\s*:\s*)"1\.0"',
    lambda match: match.group(1) + '"1.1"',
    source
)

require(
    "Version: 1.1" in source,
    "Script version updated to 1.1"
)


# =====================================================================
# 10. STATIC SYNTAX VALIDATION
# =====================================================================

tree = ast.parse(source)

compile(
    source,
    str(TARGET),
    "exec"
)

require(
    True,
    "Corrected script syntax validated"
)

functions = {
    node.name: node

    for node in tree.body

    if isinstance(node, ast.FunctionDef)
}

require(
    "classify_attribute" in functions,
    "Corrected classification function available"
)

require(
    "validate_attribute_classification" in functions,
    "Classification safeguards available"
)

require(
    "main" in functions,
    "Main execution function available"
)

main_calls = [

    node.func.id

    for node in ast.walk(functions["main"])

    if isinstance(node, ast.Call)

    and isinstance(node.func, ast.Name)
]

require(
    main_calls.count(
        "validate_attribute_classification"
    ) == 1,
    "Classification safeguards called exactly once"
)


# =====================================================================
# 11. INDEPENDENT CLASSIFICATION UNIT TESTS
# =====================================================================

# Execute only the classification function.
# Do not execute the assessment script or access its databases.

isolated_module = ast.Module(
    body=[functions["classify_attribute"]],
    type_ignores=[]
)

ast.fix_missing_locations(isolated_module)

test_metadata = {}


def test_get_field(row, aliases, required=True):

    for alias in aliases:

        if alias in row:

            return row[alias]

    return ""


def test_normalize(value):

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(value).lower()
    )


namespace = {
    "re": re,
    "COLUMN_METADATA": test_metadata,
    "get_field": test_get_field,
    "normalize": test_normalize
}

exec(
    compile(
        isolated_module,
        "<classification-unit-tests>",
        "exec"
    ),
    namespace
)

classify = namespace["classify_attribute"]

test_cases = [

    (
        "StandardBatchQuantity",
        "Decimal candidate",
        "TEXT",
        "Numeric"
    ),

    (
        "Quantity",
        "Integer candidate",
        "TEXT",
        "Numeric"
    ),

    (
        "Amount",
        "Numeric candidate",
        "TEXT",
        "Numeric"
    ),

    (
        "HourlyRate",
        "Float candidate",
        "TEXT",
        "Numeric"
    ),

    (
        "EffectiveStartDate",
        "Date candidate",
        "TEXT",
        "Temporal"
    ),

    (
        "CreatedAt",
        "Timestamp candidate",
        "TEXT",
        "Temporal"
    ),

    (
        "CompletedAt",
        "Datetime candidate",
        "TEXT",
        "Temporal"
    ),

    (
        "WorkOrderID",
        "Identifier",
        "TEXT",
        "Identifier"
    ),

    (
        "Status",
        "Categorical text",
        "TEXT",
        "Categorical"
    ),

    (
        "Description",
        "Text",
        "TEXT",
        "Text"
    ),

    (
        "UnknownField",
        "Undetermined",
        "TEXT",
        "Undetermined"
    ),

    (
        "IsActive",
        "Boolean candidate",
        "INTEGER",
        "Categorical"
    ),

    (
        "Quantity",
        "",
        "INTEGER",
        "Numeric"
    ),

    (
        "WorkOrderID",
        "",
        "TEXT",
        "Identifier"
    ),

    (
        "UnrecognisedField",
        "",
        "TEXT",
        "Unclassified"
    )
]

print("\nCLASSIFICATION UNIT TESTS")
print("-" * 75)

passed_tests = 0

for column, metadata_type, sql_type, expected in test_cases:

    test_metadata[
        ("TestTable", column)
    ] = {
        "Inferred_Data_Type": metadata_type
    }

    actual, original_type = classify(
        "TestTable",
        column,
        sql_type
    )

    require(
        actual == expected,
        f"{column} | {metadata_type!r} | "
        f"Expected={expected} | Actual={actual}"
    )

    passed_tests += 1


# =====================================================================
# 12. SAVE AND VERIFY CORRECTED SCRIPT
# =====================================================================

candidate = (
    BACKUP_DIRECTORY
    / "30_manufacturing_data_assessment_corrected.py"
)

candidate.write_text(
    source,
    encoding="utf-8"
)

require(
    sha256(TARGET) == original_hash,
    "Original script unchanged during patch preparation"
)

candidate_hash = sha256(candidate)

try:

    shutil.copy2(
        candidate,
        TARGET
    )

    require(
        sha256(TARGET) == candidate_hash,
        "Corrected Script 30 saved and checksum verified"
    )

    compile(
        TARGET.read_text(encoding="utf-8"),
        str(TARGET),
        "exec"
    )

except Exception:

    shutil.copy2(
        backup,
        TARGET
    )

    raise

corrected_hash = sha256(TARGET)

require(
    corrected_hash != original_hash,
    "Corrected script differs from original"
)


# =====================================================================
# 13. FINAL CORRECTION SUMMARY
# =====================================================================

summary = f"""
===========================================================================
SCRIPT 30 AUTOMATED CORRECTION SUMMARY
===========================================================================

Run ID: {RUN_ID}

Original Script:
{TARGET}

Original Backup:
{backup}

Original SHA256:
{original_hash}

Corrected SHA256:
{corrected_hash}

Classification Function Corrected: True
Incorrect Substring Comparison Removed: True
Classification Safeguards Added: True
Main Execution Updated: True
Numeric Assessment Coverage Control Added: True
Temporal Assessment Coverage Control Added: True
Syntax Validation Passed: True

Classification Unit Tests: {len(test_cases)}
Classification Unit Tests Passed: {passed_tests}
Classification Unit Tests Failed: {len(test_cases) - passed_tests}

Script Version: 1.1

Database Modifications Performed: False
Source Data Modifications Performed: False

Original Script Backup Verified: True
Corrected Script Checksum Verified: True

Ready To Execute Corrected Script 30: True

Status: CORRECTION COMPLETED SUCCESSFULLY

===========================================================================
"""

summary_path = (
    BACKUP_DIRECTORY
    / "manufacturing_script_correction_summary.txt"
)

summary_path.write_text(
    summary,
    encoding="utf-8"
)

print(summary)

print(
    "NEXT: Execute "
    "30_manufacturing_data_assessment.py"
)