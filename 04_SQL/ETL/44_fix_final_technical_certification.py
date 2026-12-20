
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE

Script 44 Correction Utility
Version: 1.0

Purpose:
    Generate Script 44 version 1.1 from version 1.0.

Confirmed root cause:
    Script 43 uses the reserved CSV NULL token:
    __EBHI_SQL_NULL__

    Script 44 version 1.0 does not recognize this token.

Correction scope:
    - Correct CSV NULL recognition.
    - Reject reserved NULL token collisions.
    - Count actual CSV NULL tokens independently.
    - Update script version.
    - Preserve all other validation functions.
    - Preserve all numerical tolerances.
    - Preserve historical evidence requirements.
    - Preserve all certification acceptance criteria.

No database or analytical export modifications.
"""

from pathlib import Path
from decimal import Decimal, InvalidOperation
import ast
import hashlib
import re
import csv
import io


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

ETL_DIR = ROOT / "04_SQL" / "ETL"

ORIGINAL_SCRIPT = (
    ETL_DIR
    / "44_hr_final_technical_certification.py"
)

EXPORT_SCRIPT = (
    ETL_DIR
    / "43_hr_analytical_dataset_export.py"
)

CORRECTED_SCRIPT = (
    ETL_DIR
    / "44_hr_final_technical_certification_v1_1.py"
)

EXPECTED_NULL_TOKEN = "__EBHI_SQL_NULL__"


# ============================================================
# 2. GENERAL UTILITIES
# ============================================================

def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()


def require(condition, message):

    if not condition:

        raise RuntimeError(message)


def find_function(tree, name):

    matches = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == name
    ]

    require(
        len(matches) == 1,
        f"Expected exactly one function: {name}"
    )

    return matches[0]


def function_registry(tree):

    return {
        node.name: ast.dump(
            node,
            include_attributes=False
        )
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
    }


def replace_once(source, old, new):

    require(
        source.count(old) == 1,
        "Expected exactly one occurrence of "
        f"the correction target: {old!r}"
    )

    return source.replace(old, new, 1)


def get_assignment(tree, name):

    values = []

    for node in tree.body:

        if isinstance(node, ast.Assign):

            for target in node.targets:

                if (
                    isinstance(target, ast.Name)
                    and target.id == name
                ):

                    values.append(
                        ast.literal_eval(node.value)
                    )

    require(
        len(values) == 1,
        f"Expected exactly one assignment: {name}"
    )

    return values[0]


# ============================================================
# 3. VERIFY ORIGINAL EXPORT CONTRACT
# ============================================================

def verify_export_contract():

    require(
        EXPORT_SCRIPT.is_file(),
        f"Script 43 not found: {EXPORT_SCRIPT}"
    )

    source = EXPORT_SCRIPT.read_text(
        encoding="utf-8-sig"
    )

    tree = ast.parse(source)

    actual_token = get_assignment(
        tree,
        "NULL_TOKEN"
    )

    require(
        actual_token == EXPECTED_NULL_TOKEN,
        "Unexpected CSV NULL token in Script 43."
    )

    print(
        "Script 43 NULL token:",
        repr(actual_token)
    )

    print(
        "Export contract verification: PASS"
    )

    return actual_token


# ============================================================
# 4. REPLACE CSV COMPARISON FUNCTION
# ============================================================

def correct_csv_comparison(source, null_token):

    tree = ast.parse(source)

    function = find_function(
        tree,
        "csv_value_equal"
    )

    lines = source.splitlines(
        keepends=True
    )

    original_function = "".join(
        lines[
            function.lineno - 1:
            function.end_lineno
        ]
    )

    require(
        "if expected is None:" in original_function,
        "Original CSV comparison function "
        "does not match expected implementation."
    )

    require(
        "numeric_equal(expected, actual)"
        in original_function,
        "Original numerical comparison logic "
        "was not found."
    )

    replacement = f'''def csv_value_equal(expected, actual):

    # Script 43 reserves this exact token for SQL NULL.
    null_token = {null_token!r}

    if expected is None:

        return actual == null_token

    # A reserved NULL token must never represent
    # a non-null source value.
    if actual == null_token:

        return False

    if isinstance(expected, str):

        return expected == actual

    if isinstance(expected, (int, float)):

        return numeric_equal(expected, actual)

    return str(expected) == actual
'''

    corrected_lines = (
        lines[:function.lineno - 1]
        + [replacement]
        + lines[function.end_lineno:]
    )

    return "".join(corrected_lines)


# ============================================================
# 5. CORRECT INDEPENDENT CSV NULL COUNTING
# ============================================================

def correct_csv_null_counting(source, null_token):

    pattern = (
        r"(?m)^([ \t]+)if expected is None:"
        r"\n[ \t]*\n"
        r"[ \t]+stats\[\"Source_Nulls\"\] \+= 1"
        r"\n[ \t]*\n"
        r"[ \t]+if matched:"
        r"\n[ \t]*\n"
        r"[ \t]+stats\[\"CSV_Nulls\"\] \+= 1"
    )

    matches = list(
        re.finditer(pattern, source)
    )

    require(
        len(matches) == 1,
        "Expected exactly one original "
        "CSV NULL counting block."
    )

    match = matches[0]

    indent = match.group(1)

    replacement = (
        f"{indent}if expected is None:\n"
        f"\n"
        f'{indent}    stats["Source_Nulls"] += 1\n'
        f"\n"
        f"{indent}if actual == {null_token!r}:\n"
        f"\n"
        f'{indent}    stats["CSV_Nulls"] += 1'
    )

    return (
        source[:match.start()]
        + replacement
        + source[match.end():]
    )


# ============================================================
# 6. VALIDATE CORRECTION SCOPE
# ============================================================

def validate_correction_scope(original, corrected):

    original_tree = ast.parse(original)

    corrected_tree = ast.parse(corrected)

    original_functions = function_registry(
        original_tree
    )

    corrected_functions = function_registry(
        corrected_tree
    )

    require(
        set(original_functions)
        == set(corrected_functions),
        "Function registry changed unexpectedly."
    )

    changed_functions = sorted(
        name
        for name in original_functions
        if (
            original_functions[name]
            != corrected_functions[name]
        )
    )

    require(
        changed_functions == [
            "csv_value_equal",
            "reconcile_dataset"
        ],
        f"Unexpected function changes: "
        f"{changed_functions}"
    )

    protected_assignments = [

        "ROOT",

        "PREVIOUS_RUN_ID",

        "PREVIOUS_SUMMARY_SHA256",

        "NUMERICAL_RUN_ID",

        "NUMERICAL_SUMMARY_SHA256",

        "PROMOTION_RUN_ID",

        "PROMOTION_SUMMARY_SHA256",

        "INDEPENDENT_RUN_ID",

        "INDEPENDENT_SUMMARY_SHA256",

        "ABS_TOLERANCE",

        "REL_TOLERANCE",

        "EXPECTED_VIEWS",

        "EXPECTED_ROWS",

        "EXPECTED_COLUMNS",

        "EXPECTED_CELLS",

        "EXPECTED_NULLS",

        "EXPECTED_ENTERPRISE_VIEWS",

        "EXPECTED_ENTERPRISE_ROWS",

        "EXPECTED_ENTERPRISE_CELLS",

        "EXPECTED_SOURCE_TABLES",

        "EXPECTED_SOURCE_ROWS",

        "EXPECTED_EXPORT_FILES",

        "EXPECTED_EXPORT_COMPARISONS",

        "EXPECTED_RESTRICTED_DATASETS",

        "EXPECTED_RESTRICTED_ROWS",

        "EXPECTED_INTERNAL_DATASETS",

        "EXPECTED_INTERNAL_ROWS",

        "DATABASES",

        "REGISTRY"
    ]

    def assignment_signature(tree, name):

        matches = []

        for node in tree.body:

            if isinstance(node, ast.Assign):

                for target in node.targets:

                    if (
                        isinstance(target, ast.Name)
                        and target.id == name
                    ):

                        matches.append(
                            ast.dump(
                                node.value,
                                include_attributes=False
                            )
                        )

        require(
            len(matches) == 1,
            f"Protected assignment not found: {name}"
        )

        return matches[0]

    for name in protected_assignments:

        require(
            assignment_signature(
                original_tree,
                name
            )
            == assignment_signature(
                corrected_tree,
                name
            ),
            f"Protected configuration changed: {name}"
        )

    require(
        get_assignment(
            corrected_tree,
            "SCRIPT_VERSION"
        ) == "1.1",
        "Corrected version is not 1.1."
    )

    print(
        "Changed functions:",
        ", ".join(changed_functions)
    )

    print(
        "Protected configuration assignments:",
        len(protected_assignments)
    )

    print(
        "All other functions unchanged: PASS"
    )

    print(
        "Numerical tolerances unchanged: PASS"
    )

    print(
        "Historical evidence requirements unchanged: PASS"
    )

    print(
        "Certification acceptance criteria unchanged: PASS"
    )

    return corrected_tree


# ============================================================
# 7. UNIT TESTS
# ============================================================

def run_unit_tests(tree, null_token):

    namespace = {

        "Decimal": Decimal,

        "InvalidOperation": InvalidOperation,

        "ABS_TOLERANCE": get_assignment(
            tree,
            "ABS_TOLERANCE"
        ),

        "REL_TOLERANCE": get_assignment(
            tree,
            "REL_TOLERANCE"
        )
    }

    functions = [

        find_function(
            tree,
            "numeric_equal"
        ),

        find_function(
            tree,
            "csv_value_equal"
        )
    ]

    test_module = ast.Module(
        body=functions,
        type_ignores=[]
    )

    ast.fix_missing_locations(
        test_module
    )

    exec(
        compile(
            test_module,
            "<correction_unit_tests>",
            "exec"
        ),
        namespace
    )

    compare = namespace[
        "csv_value_equal"
    ]

    tests = [

        (
            "SQL NULL with reserved token",
            None,
            null_token,
            True
        ),

        (
            "SQL NULL with empty text",
            None,
            "",
            False
        ),

        (
            "SQL NULL with literal NULL",
            None,
            "NULL",
            False
        ),

        (
            "SQL NULL with alternative token",
            None,
            "__NULL__",
            False
        ),

        (
            "SQL NULL with zero",
            None,
            "0",
            False
        ),

        (
            "Empty text preservation",
            "",
            "",
            True
        ),

        (
            "Empty text with reserved token",
            "",
            null_token,
            False
        ),

        (
            "Literal NULL text preservation",
            "NULL",
            "NULL",
            True
        ),

        (
            "Integer zero preservation",
            0,
            "0",
            True
        ),

        (
            "Integer zero with NULL token",
            0,
            null_token,
            False
        ),

        (
            "Integer preservation",
            125,
            "125",
            True
        ),

        (
            "Integer mismatch",
            125,
            "126",
            False
        ),

        (
            "Floating-point preservation",
            8.25,
            "8.25",
            True
        ),

        (
            "Floating-point tolerance",
            8.25,
            "8.25000001",
            True
        ),

        (
            "Floating-point mismatch",
            8.25,
            "8.26",
            False
        ),

        (
            "Text preservation",
            "Active",
            "Active",
            True
        ),

        (
            "Text mismatch",
            "Active",
            "Inactive",
            False
        ),

        (
            "Reserved token collision",
            null_token,
            null_token,
            False
        ),

        (
            "Whitespace is not SQL NULL",
            None,
            " ",
            False
        ),

        (
            "Token with extra whitespace",
            None,
            null_token + " ",
            False
        )
    ]

    passed = 0

    for description, expected, actual, result in tests:

        observed = compare(
            expected,
            actual
        )

        require(
            observed is result,
            f"Unit test failed: {description}"
        )

        passed += 1

        print(
            f"  PASS: {description}"
        )

    print(
        f"Unit tests: {passed}/{len(tests)} PASS"
    )

    return passed


# ============================================================
# 8. SYNTHETIC CSV ROUND-TRIP TEST
# ============================================================

def run_csv_roundtrip_test(tree, null_token):

    namespace = {

        "Decimal": Decimal,

        "InvalidOperation": InvalidOperation,

        "ABS_TOLERANCE": get_assignment(
            tree,
            "ABS_TOLERANCE"
        ),

        "REL_TOLERANCE": get_assignment(
            tree,
            "REL_TOLERANCE"
        )
    }

    module = ast.Module(

        body=[
            find_function(
                tree,
                "numeric_equal"
            ),

            find_function(
                tree,
                "csv_value_equal"
            )
        ],

        type_ignores=[]
    )

    ast.fix_missing_locations(module)

    exec(
        compile(
            module,
            "<csv_roundtrip_test>",
            "exec"
        ),
        namespace
    )

    compare = namespace[
        "csv_value_equal"
    ]

    source_rows = [

        (1, None, "", 0),

        (2, "NULL", None, 8.25),

        (3, "Active", "Text", None),

        (4, "", "0", 12.5),

        (5, None, None, None)
    ]

    buffer = io.StringIO(
        newline=""
    )

    writer = csv.writer(buffer)

    for row in source_rows:

        writer.writerow([

            null_token
            if value is None

            else repr(value)
            if type(value) is float

            else str(value)

            for value in row
        ])

    buffer.seek(0)

    exported_rows = list(
        csv.reader(buffer)
    )

    require(
        len(source_rows)
        == len(exported_rows),
        "Synthetic CSV row count mismatch."
    )

    source_nulls = 0
    csv_nulls = 0
    comparisons = 0
    differences = 0

    for expected_row, actual_row in zip(
        source_rows,
        exported_rows
    ):

        require(
            len(expected_row)
            == len(actual_row),
            "Synthetic CSV column count mismatch."
        )

        for expected, actual in zip(
            expected_row,
            actual_row
        ):

            comparisons += 1

            if expected is None:

                source_nulls += 1

            if actual == null_token:

                csv_nulls += 1

            if not compare(
                expected,
                actual
            ):

                differences += 1

    require(
        comparisons == 20,
        "Unexpected synthetic comparison count."
    )

    require(
        source_nulls == 6,
        "Unexpected synthetic source NULL count."
    )

    require(
        csv_nulls == source_nulls,
        "Synthetic CSV NULL preservation failed."
    )

    require(
        differences == 0,
        "Synthetic CSV reconciliation failed."
    )

    print(
        "Synthetic CSV cell comparisons:",
        comparisons
    )

    print(
        "Synthetic source NULL values:",
        source_nulls
    )

    print(
        "Synthetic CSV NULL values:",
        csv_nulls
    )

    print(
        "Synthetic CSV differences:",
        differences
    )

    print(
        "Synthetic CSV round-trip test: PASS"
    )


# ============================================================
# 9. MAIN EXECUTION
# ============================================================

def main():

    print("=" * 75)

    print(
        "HR FINAL TECHNICAL CERTIFICATION "
        "CORRECTION UTILITY"
    )

    print("=" * 75)

    require(
        ORIGINAL_SCRIPT.is_file(),
        f"Original Script 44 not found: "
        f"{ORIGINAL_SCRIPT}"
    )

    require(
        not CORRECTED_SCRIPT.exists(),
        f"Corrected script already exists: "
        f"{CORRECTED_SCRIPT}"
    )

    original_hash = sha256_file(
        ORIGINAL_SCRIPT
    )

    export_script_hash = sha256_file(
        EXPORT_SCRIPT
    )

    original = ORIGINAL_SCRIPT.read_text(
        encoding="utf-8-sig"
    )

    original_tree = ast.parse(
        original
    )

    require(
        get_assignment(
            original_tree,
            "SCRIPT_VERSION"
        ) == "1.0",
        "Original Script 44 must be version 1.0."
    )

    print()
    print("[1/7] Verifying Script 43 export contract")

    null_token = verify_export_contract()

    print()
    print("[2/7] Updating script version")

    corrected = replace_once(

        original,

        'SCRIPT_VERSION = "1.0"',

        'SCRIPT_VERSION = "1.1"'
    )

    corrected = corrected.replace(
        "Version: 1.0",
        "Version: 1.1",
        1
    )

    print()
    print("[3/7] Correcting CSV NULL comparison")

    corrected = correct_csv_comparison(
        corrected,
        null_token
    )

    print()
    print("[4/7] Correcting independent NULL counting")

    corrected = correct_csv_null_counting(
        corrected,
        null_token
    )

    print()
    print("[5/7] Verifying correction scope")

    corrected_tree = validate_correction_scope(
        original,
        corrected
    )

    print()
    print("[6/7] Executing correction tests")

    tests_passed = run_unit_tests(
        corrected_tree,
        null_token
    )

    run_csv_roundtrip_test(
        corrected_tree,
        null_token
    )

    compile(
        corrected,
        str(CORRECTED_SCRIPT),
        "exec"
    )

    print(
        "Complete corrected script syntax: PASS"
    )

    print()
    print("[7/7] Saving corrected Script 44")

    require(
        sha256_file(ORIGINAL_SCRIPT)
        == original_hash,
        "Original Script 44 changed unexpectedly."
    )

    require(
        sha256_file(EXPORT_SCRIPT)
        == export_script_hash,
        "Original Script 43 changed unexpectedly."
    )

    with CORRECTED_SCRIPT.open(
        "x",
        encoding="utf-8",
        newline="\n"
    ) as file:

        file.write(corrected)

    corrected_hash = sha256_file(
        CORRECTED_SCRIPT
    )

    require(
        sha256_file(ORIGINAL_SCRIPT)
        == original_hash,
        "Original Script 44 was modified."
    )

    require(
        sha256_file(EXPORT_SCRIPT)
        == export_script_hash,
        "Original Script 43 was modified."
    )

    print()
    print("=" * 75)

    print(
        "HR FINAL CERTIFICATION "
        "CORRECTION COMPLETION"
    )

    print("=" * 75)

    print(
        "Original script version: 1.0"
    )

    print(
        "Corrected script version: 1.1"
    )

    print(
        "Confirmed CSV NULL token:",
        null_token
    )

    print(
        "Functions corrected: 2"
    )

    print(
        "Unit tests passed:",
        tests_passed
    )

    print(
        "Synthetic CSV round-trip: PASS"
    )

    print(
        "Original Script 44 unchanged: True"
    )

    print(
        "Original Script 43 unchanged: True"
    )

    print(
        "Database modifications: 0"
    )

    print(
        "Analytical export modifications: 0"
    )

    print(
        "Historical evidence modifications: 0"
    )

    print(
        "Numerical tolerances modified: False"
    )

    print(
        "Acceptance criteria modified: False"
    )

    print(
        "Original script SHA256:",
        original_hash
    )

    print(
        "Corrected script SHA256:",
        corrected_hash
    )

    print(
        "Corrected script lines:",
        len(corrected.splitlines())
    )

    print(
        "Corrected script:",
        CORRECTED_SCRIPT
    )

    print(
        "Correction completed: True"
    )

    print(
        "Ready to execute Script 44 version 1.1: True"
    )

    print("=" * 75)


if __name__ == "__main__":

    main()
