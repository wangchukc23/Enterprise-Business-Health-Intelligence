
"""
Enterprise Business Health Intelligence
Script 48 Correction Utility

Purpose:
    Create the complete Script 48 v1.1 from v1.0.
    Correct historical set comparison.
    Preserve all existing certification controls.

No database or historical evidence modifications.
"""

from pathlib import Path
import ast
import re
import hashlib


ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

ETL = ROOT / "04_SQL" / "ETL"

SOURCE = (
    ETL / "48_payroll_final_technical_certification.py"
)

TARGET = (
    ETL / "48_payroll_final_technical_certification_v1_1.py"
)


def sha256(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest().upper()


def main():

    print("=" * 70)
    print("SCRIPT 48 CORRECTION UTILITY")
    print("=" * 70)

    if not SOURCE.is_file():

        raise FileNotFoundError(
            f"Original script not found: {SOURCE}"
        )

    original_sha = sha256(SOURCE)

    source = SOURCE.read_text(
        encoding="utf-8-sig"
    )

    original_tree = ast.parse(source)

    original_lines = len(
        source.splitlines()
    )

    print("Original script:", SOURCE)
    print("Original lines:", original_lines)
    print("Original SHA256:", original_sha)

    # Confirm the original script is complete.

    main_exists = any(

        isinstance(node, ast.FunctionDef)
        and node.name == "main"

        for node in original_tree.body
    )

    if not main_exists:

        raise RuntimeError(
            "Original script does not contain main()."
        )

    if original_lines < 500:

        raise RuntimeError(
            "Original certification script appears incomplete."
        )

    # --------------------------------------------------------
    # Correction 1: Update version
    # --------------------------------------------------------

    source, version_changes = re.subn(

        r'(?m)^VERSION\s*=\s*"1\.0"\s*$',

        'VERSION = "1.1"',

        source
    )

    if version_changes != 1:

        raise RuntimeError(
            "Expected exactly one version declaration."
        )

    print("Version updated: 1.0 -> 1.1")

    # --------------------------------------------------------
    # Correction 2: Add AST import
    # --------------------------------------------------------

    source, import_changes = re.subn(

        r"(?m)^import csv\s*$",

        "import csv\nimport ast",

        source
    )

    if import_changes != 1:

        raise RuntimeError(
            "Expected exactly one CSV import."
        )

    # --------------------------------------------------------
    # Correction 3: Insert semantic comparison function
    # --------------------------------------------------------

    helper = '''

def historical_values_equal(expected, actual):
    """
    Preserve strict historical control comparisons.

    Permit semantic equality only when both values
    represent Python sets with identical elements.
    """

    if expected == actual:
        return True

    if not isinstance(expected, str):
        return False

    if not isinstance(actual, str):
        return False

    try:

        expected_value = ast.literal_eval(expected)
        actual_value = ast.literal_eval(actual)

        if (
            type(expected_value) is set
            and type(actual_value) is set
        ):

            return expected_value == actual_value

    except (ValueError, SyntaxError, TypeError):

        pass

    return False


'''

    marker = "def main():"

    if source.count(marker) != 1:

        raise RuntimeError(
            "Expected exactly one main() function."
        )

    source = source.replace(

        marker,

        helper + marker,

        1
    )

    # --------------------------------------------------------
    # Correction 4: Replace historical comparison
    # --------------------------------------------------------

    old_comparison = (
        'row["Expected"] != row["Actual"]'
    )

    new_comparison = (
        'not historical_values_equal('
        'row["Expected"], row["Actual"])'
    )

    occurrences = source.count(
        old_comparison
    )

    if occurrences != 1:

        raise RuntimeError(
            "Expected exactly one historical comparison; "
            f"found {occurrences}."
        )

    source = source.replace(

        old_comparison,

        new_comparison,

        1
    )

    print("Historical comparison corrected.")

    # --------------------------------------------------------
    # Correction 5: Update documentation version
    # --------------------------------------------------------

    source = source.replace(

        "Version: 1.0",

        "Version: 1.1",

        1
    )

    # --------------------------------------------------------
    # Validate complete corrected script
    # --------------------------------------------------------

    corrected_tree = ast.parse(source)

    compile(

        source,

        str(TARGET),

        "exec"
    )

    helper_node = next(

        node

        for node in corrected_tree.body

        if isinstance(node, ast.FunctionDef)

        and node.name == "historical_values_equal"
    )

    test_module = ast.Module(

        body=[helper_node],

        type_ignores=[]
    )

    namespace = {"ast": ast}

    exec(

        compile(
            test_module,
            "<comparison_test>",
            "exec"
        ),

        namespace
    )

    compare = namespace[
        "historical_values_equal"
    ]

    tests = [

        (
            "Identical text",
            "PASS",
            "PASS",
            True
        ),

        (
            "Equivalent sets in different order",
            "{'Finance', 'Payroll', 'Sales'}",
            "{'Sales', 'Finance', 'Payroll'}",
            True
        ),

        (
            "Different set members",
            "{'Finance', 'Payroll'}",
            "{'Finance', 'Sales'}",
            False
        ),

        (
            "Different numerical values",
            "100",
            "101",
            False
        ),

        (
            "Different ordered lists",
            "[1, 2, 3]",
            "[3, 2, 1]",
            False
        ),

        (
            "Invalid literal",
            "Invalid",
            "Different",
            False
        ),

        (
            "Different data types",
            100,
            "100",
            False
        ),

        (
            "Different Boolean values",
            True,
            False,
            False
        )
    ]

    passed_tests = 0

    for name, expected, actual, result in tests:

        observed = compare(
            expected,
            actual
        )

        if observed != result:

            raise RuntimeError(
                f"Correction test failed: {name}"
            )

        passed_tests += 1

        print(f"PASS: {name}")

    # --------------------------------------------------------
    # Preserve any existing incomplete v1.1 file
    # --------------------------------------------------------

    if TARGET.exists():

        from datetime import datetime

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        backup = TARGET.with_name(

            TARGET.stem

            + "_previous_"

            + timestamp

            + ".py.bak"
        )

        TARGET.rename(backup)

        print(
            "Previous v1.1 preserved:",
            backup
        )

    # --------------------------------------------------------
    # Save complete corrected script
    # --------------------------------------------------------

    TARGET.write_text(

        source,

        encoding="utf-8"
    )

    corrected_lines = len(
        source.splitlines()
    )

    if sha256(SOURCE) != original_sha:

        raise RuntimeError(
            "Original script fingerprint changed."
        )

    print("\n" + "=" * 70)
    print("CORRECTION COMPLETED SUCCESSFULLY")
    print("=" * 70)

    print("Original version: 1.0")
    print("Corrected version: 1.1")

    print(
        "Correction tests passed:",
        f"{passed_tests}/{len(tests)}"
    )

    print(
        "Original script lines:",
        original_lines
    )

    print(
        "Corrected script lines:",
        corrected_lines
    )

    print("Python syntax validation: PASS")
    print("Original script unchanged: True")
    print("Historical evidence modified: False")
    print("Databases modified: False")

    print(
        "Corrected script SHA256:",
        sha256(TARGET)
    )

    print(
        "Corrected script:",
        TARGET
    )

    print(
        "Ready to execute Script 48 v1.1: True"
    )

    print("=" * 70)


if __name__ == "__main__":

    main()
