
"""
Enterprise Business Health Intelligence
Script 41C2 Correction Utility
Upgrade Version 1.0 to Version 1.1

Preserves original validation script.
Adds detailed absence discrepancy diagnostics.
Corrects premature consolidated validation termination.

No database modifications.
No source data modifications.
No production promotion.
"""

from pathlib import Path
import hashlib
import ast

# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

ETL_DIR = ROOT / "04_SQL" / "ETL"

SOURCE_FILE = (
    ETL_DIR
    / "41C2_hr_independent_aggregation_validation.py"
)

TARGET_FILE = (
    ETL_DIR
    / "41C2_hr_independent_aggregation_validation_v1_1.py"
)


# ============================================================
# 2. UTILITIES
# ============================================================

def sha256_file(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest().upper()


def replace_once(text, old, new, description):

    count = text.count(old)

    if count != 1:
        raise RuntimeError(
            f"{description}: expected one matching "
            f"code block, found {count}"
        )

    print(f"PASS: {description}")

    return text.replace(old, new, 1)


# ============================================================
# 3. VERIFY ORIGINAL SCRIPT
# ============================================================

print("=" * 75)
print("HR AGGREGATION VALIDATION CORRECTION")
print("=" * 75)

if not SOURCE_FILE.is_file():
    raise FileNotFoundError(SOURCE_FILE)

if TARGET_FILE.exists():
    raise FileExistsError(
        f"Target already exists: {TARGET_FILE}"
    )

original_hash = sha256_file(SOURCE_FILE)

original = SOURCE_FILE.read_text(
    encoding="utf-8-sig"
)

ast.parse(original)

print("Original Python syntax: PASS")
print("Original SHA256:", original_hash)

code = original


# ============================================================
# 4. UPDATE VERSION
# ============================================================

code = replace_once(
    code,
    "Version: 1.0",
    "Version: 1.1",
    "Documentation version"
)

code = replace_once(
    code,
    'VERSION = "1.0"',
    'VERSION = "1.1"',
    "Execution version"
)


# ============================================================
# 5. ADD DETAILED ABSENCE DIAGNOSTICS
# ============================================================

old = '''            if not equal(left, right):

                profile["Differences"] += 1'''

new = '''            if not equal(left, right):

                profile["Differences"] += 1

                # Aggregate monthly values only.
                # No employee identifiers exported.

                if view == "vw_hr_monthly_absence":

                    EXCEPTIONS.append({

                        "View": view,

                        "Column": field,

                        "Exception_Type":
                            "MONTHLY_ABSENCE_VALUE_DIFFERENCE",

                        "Affected_Count": 1,

                        "YearMonth": key[0],

                        "Expected_Value": repr(left),

                        "Actual_Value": repr(right),

                        "Expected_Type":
                            type(left).__name__,

                        "Actual_Type":
                            type(right).__name__

                    })'''

code = replace_once(
    code,
    old,
    new,
    "Detailed monthly absence diagnostics"
)


# ============================================================
# 6. CORRECT CONSOLIDATED REPORTING
# ============================================================

tree = ast.parse(code)

functions = [
    node
    for node in tree.body
    if isinstance(node, ast.FunctionDef)
    and node.name == "consolidate_validation"
]

if len(functions) != 1:

    raise RuntimeError(
        "Unable to identify the consolidation function"
    )

function = functions[0]

lines = code.splitlines(keepends=True)

start = function.lineno - 1
end = function.end_lineno

original_function = "".join(
    lines[start:end]
)

require_count = original_function.count(
    "require("
)

if require_count != 18:

    raise RuntimeError(
        "Unexpected consolidation structure: "
        f"{require_count} require calls"
    )

corrected_function = original_function.replace(
    "require(",
    "control("
)

lines[start:end] = [
    corrected_function
]

code = "".join(lines)

print(
    "PASS: Consolidated reporting corrected"
)

print(
    "Consolidated controls updated:",
    require_count
)


# ============================================================
# 7. SEPARATE ASSESSED AND VALIDATED COVERAGE
# ============================================================

old = '''        "Combined_Validated_Views":
            combined_views,'''

new = '''        "Combined_Views_Assessed":
            combined_views,

        "Combined_Validated_Views":
            sum(
                row["Status"] == "PASS"
                for row in CONSOLIDATED
            ),'''

code = replace_once(
    code,
    old,
    new,
    "Combined view coverage reporting"
)

old = '''        "Combined_Validated_Columns":
            combined_columns,'''

new = '''        "Combined_Columns_Assessed":
            combined_columns,

        "Combined_Validated_Columns":
            sum(
                row["Status"] == "PASS"
                for row in PRIOR_COLUMN_RESULTS
            )
            + supplementary_columns,'''

code = replace_once(
    code,
    old,
    new,
    "Combined column coverage reporting"
)


# ============================================================
# 8. IMPROVE EXCEPTION REPORTING
# ============================================================

old = '''        "Exception_Categories":
            len(EXCEPTIONS),'''

new = '''        "Exception_Categories":
            len({
                (
                    row["View"],
                    row["Column"],
                    row["Exception_Type"]
                )
                for row in EXCEPTIONS
            }),

        "Exception_Report_Rows":
            len(EXCEPTIONS),'''

code = replace_once(
    code,
    old,
    new,
    "Exception reporting"
)


# ============================================================
# 9. VALIDATE CORRECTED SCRIPT
# ============================================================

ast.parse(code)

compile(
    code,
    str(TARGET_FILE),
    "exec"
)

print("Corrected Python syntax: PASS")

if sha256_file(SOURCE_FILE) != original_hash:

    raise RuntimeError(
        "Original script changed unexpectedly"
    )


# ============================================================
# 10. SAVE CORRECTED VERSION
# ============================================================

with TARGET_FILE.open(
    "x",
    encoding="utf-8",
    newline="\n"
) as stream:

    stream.write(code)

target_hash = sha256_file(TARGET_FILE)

original_unchanged = (
    sha256_file(SOURCE_FILE)
    == original_hash
)

if not original_unchanged:

    raise RuntimeError(
        "Original script preservation failed"
    )


# ============================================================
# 11. COMPLETION REPORT
# ============================================================

print()
print("=" * 75)
print("HR AGGREGATION VALIDATION CORRECTION COMPLETED")
print("=" * 75)

print("Original version: 1.0")
print("Corrected version: 1.1")
print("Original script preserved:", original_unchanged)
print("Original SHA256:", original_hash)
print("Corrected SHA256:", target_hash)
print("Consolidated controls corrected:", require_count)
print("Detailed absence diagnostics added: True")
print("Assessed coverage reporting added: True")
print("Numerical tolerances changed: False")
print("Numeric comparison logic changed: False")
print("Absence calculation logic changed: False")
print("Historical evidence modified: False")
print("Database modifications: 0")
print("Source data modifications: 0")
print("Production database promoted: False")
print("Python syntax validation passed: True")
print("Corrected script created: True")
print("Ready to execute Version 1.1: True")
print()
print("Corrected script:")
print(TARGET_FILE)
print("=" * 75)
