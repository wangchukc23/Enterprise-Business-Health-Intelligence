
"""
Enterprise Business Health Intelligence
Script 41C2 - Version 1.2 Generation

Corrects confirmed HR absence classification discrepancies
and consolidated independent validation reporting.

No database modifications.
No source data modifications.
No production promotion.
"""

from pathlib import Path
import ast
import hashlib
import sqlite3

# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

ETL_DIR = ROOT / "04_SQL" / "ETL"

SOURCE = (
    ETL_DIR
    / "41C2_hr_independent_aggregation_validation.py"
)

TARGET = (
    ETL_DIR
    / "41C2_hr_independent_aggregation_validation_v1_2.py"
)

# ============================================================
# 2. UTILITIES
# ============================================================

def sha256_file(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest().upper()


def replace_once(text, old, new):

    count = text.count(old)

    if count != 1:
        raise RuntimeError(
            f"Expected one matching code block, found {count}: "
            f"{old[:100]}"
        )

    return text.replace(old, new, 1)


def get_function(text, name):

    tree = ast.parse(text)

    matches = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == name
    ]

    if len(matches) != 1:
        raise RuntimeError(
            f"Expected one function named {name}"
        )

    node = matches[0]

    lines = text.splitlines(keepends=True)

    start = node.lineno - 1
    end = node.end_lineno

    return lines, start, end


def replace_function(text, name, transform):

    lines, start, end = get_function(text, name)

    original = "".join(lines[start:end])

    corrected = transform(original)

    lines[start:end] = [corrected]

    return "".join(lines)


# ============================================================
# 3. VERIFY ORIGINAL SCRIPT
# ============================================================

print("=" * 75)
print("HR AGGREGATION VALIDATION VERSION 1.2 GENERATION")
print("=" * 75)

if not SOURCE.is_file():
    raise FileNotFoundError(SOURCE)

original_hash = sha256_file(SOURCE)

original = SOURCE.read_text(
    encoding="utf-8-sig"
)

ast.parse(original)

if 'VERSION = "1.0"' not in original:
    raise RuntimeError(
        "Source is not the original Version 1.0 script"
    )

print("Original script syntax: PASS")
print("Original SHA256:", original_hash)

code = original

# ============================================================
# 4. UPDATE VERSION
# ============================================================

code = replace_once(
    code,
    "Version: 1.0",
    "Version: 1.2"
)

code = replace_once(
    code,
    'VERSION = "1.0"',
    'VERSION = "1.2"'
)

print("Version updated: PASS")

# ============================================================
# 5. CORRECT ABSENCE PAYMENT CLASSIFICATION
# ============================================================

def correct_absence(function):

    function = replace_once(
        function,
        'if row["IsPaid"] == 1',
        'if row["IsPaid"] in (1, "1")'
    )

    function = replace_once(
        function,
        'if row["IsPaid"] == 0',
        'if row["IsPaid"] in (0, "0")'
    )

    function = replace_once(
        function,
        'if row["IsPaid"] not in (0, 1)',
        'if row["IsPaid"] not in (0, 1, "0", "1")'
    )

    return function


code = replace_function(
    code,
    "validate_monthly_absence",
    correct_absence
)

print("Paid absence classification: CORRECTED")
print("Unpaid absence classification: CORRECTED")
print("Unknown payment classification: CORRECTED")

# ============================================================
# 6. CORRECT PREMATURE CONSOLIDATION TERMINATION
# ============================================================

def correct_consolidation(function):

    count = function.count("require(")

    if count == 0:
        raise RuntimeError(
            "No consolidation controls identified"
        )

    print(
        "Consolidation controls updated:",
        count
    )

    return function.replace(
        "require(",
        "control("
    )


code = replace_function(
    code,
    "consolidate_validation",
    correct_consolidation
)

print("Consolidated reporting: CORRECTED")

# ============================================================
# 7. CORRECT VIEW COVERAGE REPORTING
# ============================================================

code = replace_once(
    code,

    '''        "Combined_Validated_Views":
            combined_views,''',

    '''        "Combined_Views_Assessed":
            combined_views,

        "Combined_Validated_Views":
            sum(
                row["Status"] == "PASS"
                for row in CONSOLIDATED
            ),'''
)

print("Combined view coverage: CORRECTED")

# ============================================================
# 8. CORRECT COLUMN COVERAGE REPORTING
# ============================================================

code = replace_once(
    code,

    '''        "Combined_Validated_Columns":
            combined_columns,''',

    '''        "Combined_Columns_Assessed":
            combined_columns,

        "Combined_Validated_Columns":
            sum(
                row["Status"] == "PASS"
                for row in PRIOR_COLUMN_RESULTS
            )
            + supplementary_columns,'''
)

print("Combined column coverage: CORRECTED")

# ============================================================
# 9. SYNTHETIC PAYMENT CLASSIFICATION TEST
# ============================================================

def classify(value):

    if value in (1, "1"):
        return "PAID"

    if value in (0, "0"):
        return "UNPAID"

    return "UNKNOWN"


test_cases = [
    ("1", "PAID"),
    ("0", "UNPAID"),
    (1, "PAID"),
    (0, "UNPAID"),
    (None, "UNKNOWN"),
    ("", "UNKNOWN"),
    ("2", "UNKNOWN"),
    ("01", "UNKNOWN"),
    (" 1", "UNKNOWN"),
    ("Invalid", "UNKNOWN")
]

for value, expected in test_cases:

    actual = classify(value)

    if actual != expected:

        raise RuntimeError(
            f"Classification test failed: {value!r}"
        )

print(
    "Python classification tests:",
    f"{len(test_cases)}/{len(test_cases)} PASS"
)

# ============================================================
# 10. SQLITE TEXT AFFINITY TEST
# ============================================================

connection = sqlite3.connect(":memory:")

try:

    connection.execute("""
        CREATE TABLE absence_test (
            IsPaid TEXT,
            HoursAbsent REAL
        )
    """)

    connection.executemany(
        """
        INSERT INTO absence_test
        VALUES (?, ?)
        """,
        [
            ("1", 9.1),
            ("0", 8.0),
            ("1", 16.0),
            (None, 2.0),
            ("Invalid", 3.0)
        ]
    )

    rows = connection.execute("""
        SELECT
            IsPaid,
            HoursAbsent
        FROM absence_test
    """).fetchall()

    python_paid = sum(
        hours
        for status, hours in rows
        if classify(status) == "PAID"
    )

    python_unpaid = sum(
        hours
        for status, hours in rows
        if classify(status) == "UNPAID"
    )

    python_unknown = sum(
        hours
        for status, hours in rows
        if classify(status) == "UNKNOWN"
    )

    sql_result = connection.execute("""
        SELECT
            SUM(
                CASE
                    WHEN IsPaid = 1
                    THEN HoursAbsent
                    ELSE 0
                END
            ),

            SUM(
                CASE
                    WHEN IsPaid = 0
                    THEN HoursAbsent
                    ELSE 0
                END
            ),

            SUM(
                CASE
                    WHEN IsPaid IS NULL
                      OR IsPaid NOT IN (0, 1)
                    THEN HoursAbsent
                    ELSE 0
                END
            )

        FROM absence_test
    """).fetchone()

    python_result = (
        python_paid,
        python_unpaid,
        python_unknown
    )

    for expected, actual in zip(
        python_result,
        sql_result
    ):

        if abs(expected - actual) > 0.000001:

            raise RuntimeError(
                "SQLite classification reconciliation failed"
            )

    print("Synthetic SQLite reconciliation: PASS")

finally:

    connection.close()

# ============================================================
# 11. VALIDATE COMPLETE CORRECTED SCRIPT
# ============================================================

ast.parse(code)

compile(
    code,
    str(TARGET),
    "exec"
)

print("Complete corrected script syntax: PASS")

if sha256_file(SOURCE) != original_hash:

    raise RuntimeError(
        "Original validation script changed unexpectedly"
    )

# ============================================================
# 12. CREATE CORRECTED SCRIPT
# ============================================================

if TARGET.exists():

    existing = TARGET.read_text(
        encoding="utf-8-sig"
    )

    if existing == code:

        print(
            "Identical corrected script already exists."
        )

    else:

        # Preserve the existing file.
        # Use a different filename rather than overwrite.

        index = 1

        while True:

            alternative = (
                ETL_DIR
                / (
                    "41C2_hr_independent_aggregation_"
                    f"validation_v1_2_{index}.py"
                )
            )

            if not alternative.exists():

                TARGET = alternative
                break

            index += 1

        with TARGET.open(
            "x",
            encoding="utf-8",
            newline="\n"
        ) as stream:

            stream.write(code)

else:

    with TARGET.open(
        "x",
        encoding="utf-8",
        newline="\n"
    ) as stream:

        stream.write(code)

# ============================================================
# 13. VERIFY SAVED SCRIPT
# ============================================================

saved = TARGET.read_text(
    encoding="utf-8-sig"
)

if saved != code:

    raise RuntimeError(
        "Saved script differs from validated code"
    )

compile(
    saved,
    str(TARGET),
    "exec"
)

original_unchanged = (
    sha256_file(SOURCE) == original_hash
)

if not original_unchanged:

    raise RuntimeError(
        "Original script preservation failed"
    )

corrected_hash = sha256_file(TARGET)

# ============================================================
# 14. COMPLETION REPORT
# ============================================================

print()
print("=" * 75)
print("HR AGGREGATION VALIDATION VERSION 1.2 CREATED")
print("=" * 75)

print("Original version: 1.0")
print("Corrected version: 1.2")
print("Original script preserved:", original_unchanged)
print("Original SHA256:", original_hash)
print("Corrected SHA256:", corrected_hash)
print("Corrected script lines:", len(saved.splitlines()))
print("Payment classification corrected: True")
print("Consolidated reporting corrected: True")
print("View coverage reporting corrected: True")
print("Column coverage reporting corrected: True")
print("Python syntax validation passed: True")
print("Synthetic SQLite tests passed: True")
print("Numeric tolerances changed: False")
print("Historical evidence modified: False")
print("Database modifications: 0")
print("Source data modifications: 0")
print("Production database promoted: False")
print("Corrected validation script created: True")

print()
print("CORRECTED SCRIPT LOCATION:")
print(TARGET)

print()
print("COPY AND EXECUTE THIS POWERSHELL COMMAND:")
print(
    '& "C:\\Users\\HP\\AppData\\Local\\Python\\'
    'pythoncore-3.15-64\\python.exe" '
    f'"{TARGET}"'
)

print("=" * 75)
