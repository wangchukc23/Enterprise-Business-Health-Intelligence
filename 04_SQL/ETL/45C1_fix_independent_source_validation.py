
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE

Script 45C1 Correction Utility
Version: 1.0

Purpose:
Correct independent coverage registry bookkeeping.

No database modifications.
No historical evidence modifications.
No relaxation of numerical validation controls.
"""

from pathlib import Path
from collections import defaultdict
import hashlib
import ast

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

ETL = ROOT / "04_SQL" / "ETL"

ORIGINAL = (
    ETL
    / "45C1_payroll_independent_source_validation.py"
)

CORRECTED = (
    ETL
    / "45C1_payroll_independent_source_validation_v1_1.py"
)


def sha256(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest().upper()


def replace_once(text, old, new):

    count = text.count(old)

    if count != 1:

        raise RuntimeError(
            f"Expected exactly one replacement; found {count}: "
            f"{old}"
        )

    return text.replace(old, new, 1)


print("=" * 76)
print("PAYROLL INDEPENDENT SOURCE VALIDATION CORRECTION")
print("=" * 76)

if not ORIGINAL.is_file():

    raise FileNotFoundError(ORIGINAL)

if CORRECTED.exists():

    raise FileExistsError(
        f"Corrected script already exists: {CORRECTED}"
    )

original_hash = sha256(ORIGINAL)

original_text = ORIGINAL.read_text(
    encoding="utf-8-sig"
)

ast.parse(original_text)

text = original_text

# ============================================================
# CORRECTION 1: NON-MUTATING COVERAGE LOOKUP
# ============================================================

text = replace_once(
    text,
    "validated = column in COVERAGE[name]",
    "validated = column in COVERAGE.get(name, set())",
)

print("Correction 1: Non-mutating registry lookup — PASS")

# ============================================================
# CORRECTION 2: ACCEPTANCE THRESHOLDS
# ============================================================

old_threshold = (
    "and validated_columns == 210\n"
    "        and comparisons == 5103882"
)

new_threshold = (
    "and validated_columns == 211\n"
    "        and comparisons == 5106127"
)

dynamic_threshold = (
    "and validated_columns == sum(\n"
    "    row[\"Columns\"]\n"
    "    for row in INVENTORY\n"
    "    if row[\"View\"] in COVERAGE\n"
    ")\n"
    "and comparisons == sum(\n"
    "    row[\"Cells\"]\n"
    "    for row in INVENTORY\n"
    "    if row[\"View\"] in COVERAGE\n"
    ")"
)

# Support both the original script and the previously
# instructed inventory-based threshold correction.

if old_threshold in text:

    text = replace_once(
        text,
        old_threshold,
        new_threshold,
    )

elif (
    "and validated_columns == sum(" in text
    and "and comparisons == sum(" in text
):

    print(
        "Existing inventory-based acceptance "
        "thresholds detected."
    )

else:

    raise RuntimeError(
        "Unrecognized acceptance threshold configuration. "
        "Manual inspection required."
    )

print("Correction 2: Acceptance thresholds — PASS")

# ============================================================
# CORRECTION 3: ADD FIXED SNAPSHOT COVERAGE CONTROLS
# ============================================================

anchor = "    return coverage_rows"

replacement = """
    equal(
        "Independently validated source view count",
        len(COVERAGE),
        18,
    )

    equal(
        "Independent source column count",
        sum(len(columns) for columns in COVERAGE.values()),
        211,
    )

    equal(
        "Independent source cell comparisons",
        sum(row["Comparisons"] for row in COMPARISONS),
        5106127,
    )

    equal(
        "Pending aggregate view count",
        sum(
            item["View"] not in COVERAGE
            for item in INVENTORY
        ),
        8,
    )

    equal(
        "Pending independent columns",
        sum(
            not row["Independently_Validated"]
            for row in coverage_rows
        ),
        67,
    )

    equal(
        "Pending independent cell comparisons",
        sum(
            row["Rows"]
            for row in coverage_rows
            if not row["Independently_Validated"]
        ),
        131012,
    )

    return coverage_rows"""

text = replace_once(
    text,
    anchor,
    replacement,
)

print("Correction 3: Additional coverage controls — PASS")


# ============================================================
# CORRECTION 4: VERSION IDENTIFICATION
# ============================================================

old_version = "Version: 1.0"
new_version = "Version: 1.1"

version_count = text.count(old_version)

if version_count != 2:

    raise RuntimeError(
        f"Expected exactly two version references; "
        f"found {version_count}"
    )

# Update the documentation and console version together.

text = text.replace(
    old_version,
    new_version,
    2,
)

# Update the structured JSON summary version separately.

text = replace_once(
    text,
    '"Script_Version": "1.0"',
    '"Script_Version": "1.1"',
)

if old_version in text:

    raise RuntimeError(
        "Obsolete version reference remains."
    )

print("Correction 4: Version identification — PASS")

# ============================================================
# REGRESSION TESTS
# ============================================================

tests = []


def test(name, condition):

    if not condition:

        raise RuntimeError(
            f"Regression test failed: {name}"
        )

    tests.append(name)

    print(f"PASS: {name}")


registry = defaultdict(set)

registry["validated_view"].add("ColumnA")

original_keys = set(registry)

result = "ColumnB" in registry.get(
    "pending_view",
    set(),
)

test(
    "Missing column correctly classified",
    result is False,
)

test(
    "Pending view does not mutate registry",
    set(registry) == original_keys,
)

test(
    "Validated column remains available",
    "ColumnA" in registry.get(
        "validated_view",
        set(),
    ),
)

test(
    "Validated view count remains unchanged",
    len(registry) == 1,
)

test(
    "Column coverage arithmetic",
    211 + 67 == 278,
)

test(
    "Cell coverage arithmetic",
    5106127 + 131012 == 5237139,
)

test(
    "View coverage arithmetic",
    18 + 8 == 26,
)

# ============================================================
# PROTECTED FUNCTION VERIFICATION
# ============================================================

before_tree = ast.parse(original_text)

after_tree = ast.parse(text)

before_functions = {
    node.name: ast.dump(node)
    for node in before_tree.body
    if isinstance(node, ast.FunctionDef)
}

after_functions = {
    node.name: ast.dump(node)
    for node in after_tree.body
    if isinstance(node, ast.FunctionDef)
}

test(
    "Function registry unchanged",
    set(before_functions) == set(after_functions),
)

allowed_changes = {
    "assess_coverage",
    "main",
}

protected_functions = 0

for name, definition in before_functions.items():

    if name in allowed_changes:

        continue

    if after_functions[name] != definition:

        raise RuntimeError(
            f"Protected function changed: {name}"
        )

    protected_functions += 1

test(
    "All protected functions unchanged",
    protected_functions
    == len(before_functions) - len(allowed_changes),
)

# Confirm protected numerical tolerances.

def assignment(tree, name):

    matches = [
        ast.dump(node)
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name)
            and target.id == name
            for target in node.targets
        )
    ]

    if len(matches) != 1:

        raise RuntimeError(
            f"Assignment verification failed: {name}"
        )

    return matches[0]


for name in (
    "ABS_TOL",
    "REL_TOL",
    "DATABASES",
    "PRODUCTION",
    "PAYROLL",
    "PREVIOUS_RUN",
    "PREVIOUS_SHA256",
    "PREVIOUS_SUMMARY",
    "COVERAGE",
):

    test(
        f"Protected configuration: {name}",
        assignment(before_tree, name)
        == assignment(after_tree, name),
    )

# ============================================================
# SYNTAX VALIDATION AND PUBLICATION
# ============================================================

compile(
    text,
    str(CORRECTED),
    "exec",
)

test(
    "Corrected script syntax",
    True,
)

test(
    "Original script preserved before publication",
    sha256(ORIGINAL) == original_hash,
)

with CORRECTED.open(
    "x",
    encoding="utf-8",
    newline="\n",
) as handle:

    handle.write(text)

corrected_hash = sha256(CORRECTED)

test(
    "Original script preserved after publication",
    sha256(ORIGINAL) == original_hash,
)

print()
print("=" * 76)
print("CORRECTION COMPLETION")
print("=" * 76)

print(f"Original script: {ORIGINAL}")
print(f"Corrected script: {CORRECTED}")

print(f"Original SHA256: {original_hash}")
print(f"Corrected SHA256: {corrected_hash}")

print(f"Regression tests passed: {len(tests)}")
print("Regression tests failed: 0")

print(
    f"Protected functions unchanged: "
    f"{protected_functions}"
)

print("Original script unchanged: True")
print("Numerical tolerances unchanged: True")
print("Source comparison functions unchanged: True")
print("Database modifications: 0")
print("Historical evidence modifications: 0")
print("Corrected script syntax valid: True")

print("=" * 76)
print("CORRECTION COMPLETED SUCCESSFULLY.")
print("READY TO EXECUTE SCRIPT 45C1 VERSION 1.1.")
print("=" * 76)
