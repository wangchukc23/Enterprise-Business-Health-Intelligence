
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
===============================================================
Script: 45D_fix_production_promotion.py
Version: 1.0

Purpose:
    Correct the CSV field-size limitation in Script 45D.

Protection:
    Preserve the original script.
    Preserve production promotion acceptance criteria.
    Preserve numerical tolerances.
    Preserve historical evidence.
    No database modifications.
===============================================================
"""

from pathlib import Path
import ast
import csv
import hashlib
import io


# =============================================================
# 1. CONFIGURATION
# =============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

ETL = ROOT / "04_SQL" / "ETL"

ORIGINAL = (
    ETL
    / "45D_payroll_controlled_production_promotion.py"
)

CORRECTED = (
    ETL
    / "45D_payroll_controlled_production_promotion_v1_1.py"
)

CSV_FIELD_LIMIT = 64 * 1024 * 1024

CONTROLS = []


# =============================================================
# 2. VALIDATION UTILITIES
# =============================================================

def check(name, condition):

    CONTROLS.append({
        "Control": name,
        "Passed": bool(condition),
    })

    if not condition:

        print(f"FAIL: {name}")

        raise RuntimeError(
            f"Correction control failed: {name}"
        )

    print(f"PASS: {name}")


def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as handle:

        for block in iter(
            lambda: handle.read(1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def function_registry(tree):

    return {
        node.name: ast.dump(
            node,
            include_attributes=False,
        )
        for node in tree.body
        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef)
        )
    }


def configuration_registry(tree):

    return [
        ast.dump(
            node,
            include_attributes=False,
        )
        for node in tree.body
        if isinstance(
            node,
            (ast.Assign, ast.AnnAssign)
        )
    ]


# =============================================================
# 3. EXECUTION HEADER
# =============================================================

print("=" * 76)
print("PAYROLL PRODUCTION PROMOTION CORRECTION")
print("=" * 76)

check(
    "Original script exists",
    ORIGINAL.is_file(),
)

check(
    "Corrected script does not already exist",
    not CORRECTED.exists(),
)

original_hash = sha256(ORIGINAL)

original_text = ORIGINAL.read_text(
    encoding="utf-8-sig"
)

original_tree = ast.parse(original_text)


# =============================================================
# 4. CONTROLLED CSV READER CORRECTION
# =============================================================

old_reader = '''def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as handle:

        return list(csv.DictReader(handle))
'''

new_reader = '''def read_csv(path):

    # Historical validation reports may contain large
    # SQL definitions and serialized validation evidence.
    # Increase the parser limit without changing data.

    previous_limit = csv.field_size_limit()

    try:

        csv.field_size_limit(
            max(
                previous_limit,
                64 * 1024 * 1024,
            )
        )

        with path.open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as handle:

            return list(csv.DictReader(handle))

    finally:

        csv.field_size_limit(previous_limit)
'''

check(
    "Exactly one original CSV reader identified",
    original_text.count(old_reader) == 1,
)

corrected_text = original_text.replace(
    old_reader,
    new_reader,
    1,
)

print(
    "Correction 1: CSV field-size limitation — PASS"
)


# =============================================================
# 5. VERSION IDENTIFICATION
# =============================================================

check(
    "Expected version labels identified",
    corrected_text.count("Version: 1.0") == 2,
)

corrected_text = corrected_text.replace(
    "Version: 1.0",
    "Version: 1.1",
)

check(
    "Expected summary version identified",
    corrected_text.count(
        '"Script_Version": "1.0"'
    ) == 1,
)

corrected_text = corrected_text.replace(
    '"Script_Version": "1.0"',
    '"Script_Version": "1.1"',
    1,
)

print(
    "Correction 2: Version identification — PASS"
)


# =============================================================
# 6. SYNTHETIC CSV REGRESSION TESTS
# =============================================================

original_limit = csv.field_size_limit()

try:

    csv.field_size_limit(131072)

    oversized_value = "X" * 200000

    sample = (
        "Control,Expected,Status\n"
        f"Large evidence,{oversized_value},PASS\n"
    )

    original_failure_reproduced = False

    try:

        list(
            csv.DictReader(
                io.StringIO(sample)
            )
        )

    except csv.Error:

        original_failure_reproduced = True

    check(
        "Original CSV field-size failure reproduced",
        original_failure_reproduced,
    )

    csv.field_size_limit(CSV_FIELD_LIMIT)

    parsed = list(
        csv.DictReader(
            io.StringIO(sample)
        )
    )

    check(
        "Large CSV field parsed successfully",
        len(parsed) == 1,
    )

    check(
        "Large CSV field length preserved",
        len(parsed[0]["Expected"]) == 200000,
    )

    check(
        "Large CSV field content preserved",
        parsed[0]["Expected"] == oversized_value,
    )

    check(
        "Historical control status preserved",
        parsed[0]["Status"] == "PASS",
    )

    # Test ordinary CSV content.

    ordinary = list(
        csv.DictReader(
            io.StringIO(
                "Control,Expected,Status\n"
                "Integrity,ok,PASS\n"
            )
        )
    )

    check(
        "Ordinary CSV parsing preserved",
        ordinary == [{
            "Control": "Integrity",
            "Expected": "ok",
            "Status": "PASS",
        }],
    )

    # Test embedded commas, quotation marks,
    # line breaks and Unicode content.

    special_value = (
        'SELECT "Amount", "EmployeeID"\n'
        "FROM PayrollRegister;\n"
        "Validation — complete"
    )

    buffer = io.StringIO(newline="")

    writer = csv.DictWriter(
        buffer,
        fieldnames=[
            "Control",
            "Expected",
            "Status",
        ],
    )

    writer.writeheader()

    writer.writerow({
        "Control": "SQL evidence",
        "Expected": special_value,
        "Status": "PASS",
    })

    buffer.seek(0)

    special = list(
        csv.DictReader(buffer)
    )

    check(
        "Quoted multiline SQL preserved",
        special[0]["Expected"] == special_value,
    )

    check(
        "Unicode content preserved",
        "—" in special[0]["Expected"],
    )

    # Test a field exceeding one million characters.

    large_value = "A" * 1000000

    large_sample = (
        "Expected\n"
        + large_value
        + "\n"
    )

    large_result = list(
        csv.DictReader(
            io.StringIO(large_sample)
        )
    )

    check(
        "One-million-character field preserved",
        large_result[0]["Expected"] == large_value,
    )

finally:

    csv.field_size_limit(original_limit)

check(
    "Original parser limit restored",
    csv.field_size_limit() == original_limit,
)


# =============================================================
# 7. TEST THE ACTUAL CORRECTED FUNCTION
# =============================================================

import tempfile

namespace = {
    "csv": csv,
}

exec(
    compile(
        new_reader,
        "<corrected_csv_reader>",
        "exec",
    ),
    namespace,
)

corrected_reader = namespace["read_csv"]

with tempfile.TemporaryDirectory() as folder:

    test_file = (
        Path(folder)
        / "synthetic_validation.csv"
    )

    test_value = "Z" * 300000

    test_file.write_text(
        "Control,Expected,Status\n"
        f"Large evidence,{test_value},PASS\n",
        encoding="utf-8-sig",
    )

    previous_limit = csv.field_size_limit()

    try:

        csv.field_size_limit(131072)

        result = corrected_reader(test_file)

        check(
            "Actual corrected reader handles oversized field",
            result[0]["Expected"] == test_value,
        )

        check(
            "Actual corrected reader preserves status",
            result[0]["Status"] == "PASS",
        )

        check(
            "Actual corrected reader restores parser limit",
            csv.field_size_limit() == 131072,
        )

        missing_file = (
            Path(folder)
            / "missing.csv"
        )

        missing_error = False

        try:

            corrected_reader(missing_file)

        except FileNotFoundError:

            missing_error = True

        check(
            "Missing file errors remain visible",
            missing_error,
        )

        check(
            "Parser limit restored after exception",
            csv.field_size_limit() == 131072,
        )

    finally:

        csv.field_size_limit(previous_limit)


# =============================================================
# 8. PROTECT ORIGINAL PROMOTION LOGIC
# =============================================================

corrected_tree = ast.parse(corrected_text)

original_functions = function_registry(
    original_tree
)

corrected_functions = function_registry(
    corrected_tree
)

check(
    "Function registry unchanged",
    set(original_functions)
    == set(corrected_functions),
)

changed_functions = {
    name
    for name in original_functions
    if original_functions[name]
    != corrected_functions[name]
}

check(
    "Only authorized functions modified",
    changed_functions == {
        "read_csv",
        "main",
    },
)

protected_functions = (
    set(original_functions)
    - {"read_csv", "main"}
)

check(
    "All protected functions unchanged",
    all(
        original_functions[name]
        == corrected_functions[name]
        for name in protected_functions
    ),
)

check(
    "All configuration assignments unchanged",
    configuration_registry(original_tree)
    == configuration_registry(corrected_tree),
)


# =============================================================
# 9. VERIFY MAIN CHANGES ARE VERSION-ONLY
# =============================================================

def get_function_source(text, tree, name):

    node = next(
        item
        for item in tree.body
        if isinstance(item, ast.FunctionDef)
        and item.name == name
    )

    return ast.get_source_segment(
        text,
        node,
    )


original_main = get_function_source(
    original_text,
    original_tree,
    "main",
)

corrected_main = get_function_source(
    corrected_text,
    corrected_tree,
    "main",
)

expected_main = original_main.replace(
    "Version: 1.0",
    "Version: 1.1",
).replace(
    '"Script_Version": "1.0"',
    '"Script_Version": "1.1"',
)

check(
    "Main execution changes limited to version labels",
    corrected_main == expected_main,
)


# =============================================================
# 10. VERIFY CRITICAL FUNCTIONS
# =============================================================

critical_functions = [
    "verify_history",
    "protect_databases",
    "authenticate",
    "check_sidecars",
    "normalized_sql",
    "validate_candidate",
    "create_backup",
    "values_equal",
    "exact_value_equal",
    "compare_source_tables",
    "load_grains",
    "compare_payroll_views",
    "compare_existing_views",
    "promote_views",
    "validate_enterprise",
    "verify_protected_files",
    "register_governance",
]

for name in critical_functions:

    check(
        f"Protected function: {name}",
        name in original_functions
        and original_functions[name]
        == corrected_functions.get(name),
    )


# =============================================================
# 11. SYNTAX AND PUBLICATION
# =============================================================

compile(
    corrected_text,
    str(CORRECTED),
    "exec",
)

check(
    "Corrected script syntax valid",
    True,
)

check(
    "Original script unchanged before publication",
    sha256(ORIGINAL) == original_hash,
)

# Exclusive creation prevents accidental overwriting.

with CORRECTED.open(
    "x",
    encoding="utf-8",
    newline="\n",
) as handle:

    handle.write(corrected_text)

check(
    "Corrected script published",
    CORRECTED.is_file(),
)

check(
    "Published script content verified",
    CORRECTED.read_text(
        encoding="utf-8"
    ) == corrected_text,
)

check(
    "Original script unchanged after publication",
    sha256(ORIGINAL) == original_hash,
)

corrected_hash = sha256(CORRECTED)


# =============================================================
# 12. FINAL CORRECTION SUMMARY
# =============================================================

passed = sum(
    item["Passed"]
    for item in CONTROLS
)

failed = len(CONTROLS) - passed

print()
print("=" * 76)
print("CORRECTION COMPLETION")
print("=" * 76)

print(f"Original script: {ORIGINAL}")
print(f"Corrected script: {CORRECTED}")

print(f"Original SHA256: {original_hash}")
print(f"Corrected SHA256: {corrected_hash}")

print(f"Validation controls assessed: {len(CONTROLS)}")
print(f"Validation controls passed: {passed}")
print(f"Validation controls failed: {failed}")

print(
    "Protected functions unchanged:",
    len(protected_functions),
)

print(
    "CSV field-size limit:",
    f"{CSV_FIELD_LIMIT:,}",
)

print("Original script unchanged: True")
print("Historical authentication logic unchanged: True")
print("Production promotion logic unchanged: True")
print("Transaction protection unchanged: True")
print("Rollback logic unchanged: True")
print("Numerical tolerances unchanged: True")
print("Acceptance criteria unchanged: True")
print("Historical evidence modifications: 0")
print("Database modifications: 0")
print("Corrected script syntax valid: True")

print("=" * 76)

if failed == 0:

    print("CORRECTION COMPLETED SUCCESSFULLY.")
    print("SCRIPT 45D VERSION 1.1 CREATED.")
    print("CORRECTION EVIDENCE READY FOR REVIEW.")

else:

    print("CORRECTION REQUIRES REVIEW.")

print("=" * 76)
