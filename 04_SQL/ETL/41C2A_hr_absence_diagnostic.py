
"""
Enterprise Business Health Intelligence
Script 41C2A: Targeted HR Absence Diagnostic
Version: 1.0

Read-only diagnostic.
No database or source modifications.
No employee-level personal records exported.
"""

from pathlib import Path
from datetime import datetime
from collections import defaultdict, Counter
from decimal import Decimal
import sqlite3
import hashlib
import csv
import json
import math

# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DB = (
    ROOT
    / "04_SQL"
    / "Database"
    / "Development"
    / "enterprise_business_health_hr_dev.db"
)

EXPECTED_HASH = (
    "737345E8B2F1A6685F23FF4D57F574AC5841D01B719162131EBF794A8634E0E1"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    ROOT
    / "04_SQL"
    / "Database"
    / "Backups"
    / "HR_Absence_Diagnostic_Runs"
    / RUN_ID
)

ABS_TOLERANCE = 0.000001
REL_TOLERANCE = 0.000000000001

FIELDS = [
    "RecordedPaidAbsenceHours",
    "RecordedUnpaidAbsenceHours",
    "UnknownPaymentStatusHours"
]

# ============================================================
# 2. UTILITIES
# ============================================================

def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as stream:

        for block in iter(
            lambda: stream.read(1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def nullable_sum(values):

    values = [
        Decimal(str(value))
        for value in values
        if value is not None
    ]

    if not values:
        return None

    return sum(values, Decimal("0"))


def equal(expected, actual):

    if expected is None or actual is None:
        return expected is None and actual is None

    if not isinstance(actual, (int, float)):
        return False

    return math.isclose(
        float(expected),
        float(actual),
        rel_tol=REL_TOLERANCE,
        abs_tol=ABS_TOLERANCE
    )


def write_csv(path, rows):

    if not rows:
        path.write_text(
            "No_Records\n",
            encoding="utf-8-sig"
        )
        return

    fields = list(dict.fromkeys(
        key
        for row in rows
        for key in row
    ))

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as stream:

        writer = csv.DictWriter(
            stream,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(rows)


# ============================================================
# 3. DATABASE PROTECTION
# ============================================================

print("=" * 75)
print("HR TARGETED ABSENCE DIAGNOSTIC")
print("=" * 75)
print("Run ID:", RUN_ID)
print("Database access: READ ONLY")

if not DB.is_file():
    raise FileNotFoundError(DB)

for suffix in ("-wal", "-shm", "-journal"):

    if Path(str(DB) + suffix).exists():
        raise RuntimeError(
            f"Unexpected database sidecar: {suffix}"
        )

before_hash = sha256_file(DB)

if before_hash != EXPECTED_HASH:

    raise RuntimeError(
        "HR development database fingerprint mismatch"
    )

print("Database fingerprint: PASS")

ARCHIVE.mkdir(
    parents=True,
    exist_ok=False
)

connection = sqlite3.connect(
    DB.resolve().as_uri() + "?mode=ro",
    uri=True
)

connection.row_factory = sqlite3.Row
connection.execute("PRAGMA query_only = ON")

diagnostics = []
status_profile = []
differences = []
error = None

# ============================================================
# 4. INSPECT ACTUAL SQL DEFINITIONS
# ============================================================

try:

    print()
    print("[1/5] Inspecting SQL definitions")

    definitions = connection.execute("""
        SELECT name, sql
        FROM sqlite_master
        WHERE type = 'view'
          AND name IN (
              'vw_hr_absence',
              'vw_hr_monthly_absence'
          )
        ORDER BY name
    """).fetchall()

    if len(definitions) != 2:
        raise RuntimeError(
            "Required absence views not found"
        )

    sql_text = "\n\n".join(
        row["sql"]
        for row in definitions
    )

    print(sql_text)

    (ARCHIVE / "822_hr_absence_sql_definitions.sql").write_text(
        sql_text,
        encoding="utf-8"
    )

    # ========================================================
    # 5. PAYMENT STATUS STORAGE TYPES
    # ========================================================

    print()
    print("[2/5] Profiling payment status storage types")

    records = connection.execute("""
        SELECT
            typeof(IsPaid) AS StorageType,
            quote(IsPaid) AS RecordedValue,
            COUNT(*) AS RecordCount,
            SUM(HoursAbsent) AS RecordedHours
        FROM vw_hr_absence
        GROUP BY
            typeof(IsPaid),
            quote(IsPaid)
        ORDER BY
            StorageType,
            RecordedValue
    """).fetchall()

    status_profile = [
        dict(row)
        for row in records
    ]

    for row in status_profile:
        print(row)

    write_csv(
        ARCHIVE / "823_hr_absence_payment_status_profile.csv",
        status_profile
    )

    # ========================================================
    # 6. RECONSTRUCT MONTHLY ABSENCE
    # ========================================================

    print()
    print("[3/5] Independently reconstructing monthly values")

    rows = connection.execute("""
        SELECT
            AbsenceDate,
            IsPaid,
            HoursAbsent
        FROM vw_hr_absence
    """).fetchall()

    if len(rows) != 38:

        raise RuntimeError(
            f"Expected 38 absence records, found {len(rows)}"
        )

    groups = defaultdict(list)

    for record in rows:

        row = dict(record)
        value = row["AbsenceDate"]

        if value is None or str(value).strip() == "":
            month = "__UNKNOWN__"

        else:

            parsed = datetime.fromisoformat(value)
            month = parsed.strftime("%Y-%m")

        groups[month].append(row)

    if len(groups) != 28:

        raise RuntimeError(
            f"Expected 28 months, found {len(groups)}"
        )

    actual_rows = connection.execute("""
        SELECT *
        FROM vw_hr_monthly_absence
        ORDER BY YearMonth
    """).fetchall()

    actual_index = {
        row["YearMonth"]: dict(row)
        for row in actual_rows
    }

    if len(actual_rows) != len(actual_index):
        raise RuntimeError(
            "Duplicate monthly analytical keys"
        )

    if set(actual_index) != set(groups):
        raise RuntimeError(
            "Monthly analytical key mismatch"
        )

    # ========================================================
    # 7. COMPARE VALUES AND TYPES
    # ========================================================

    print()
    print("[4/5] Comparing monthly absence classifications")

    for month, records in sorted(groups.items()):

        expected = {

            "RecordedPaidAbsenceHours":
                nullable_sum(
                    row["HoursAbsent"]
                    if row["IsPaid"] == 1
                    else 0
                    for row in records
                ),

            "RecordedUnpaidAbsenceHours":
                nullable_sum(
                    row["HoursAbsent"]
                    if row["IsPaid"] == 0
                    else 0
                    for row in records
                ),

            "UnknownPaymentStatusHours":
                nullable_sum(
                    row["HoursAbsent"]
                    if row["IsPaid"] not in (0, 1)
                    else 0
                    for row in records
                )
        }

        actual = actual_index[month]

        for field in FIELDS:

            left = expected[field]
            right = actual[field]

            passed = equal(left, right)

            record = {

                "YearMonth": month,

                "Column": field,

                "Expected_Value": repr(left),

                "Actual_Value": repr(right),

                "Expected_Type": type(left).__name__,

                "Actual_Type": type(right).__name__,

                "Monthly_Absence_Records": len(records),

                "Payment_Status_Distribution": json.dumps(
                    dict(Counter(
                        repr(row["IsPaid"])
                        for row in records
                    )),
                    sort_keys=True
                ),

                "Status": "PASS" if passed else "FAIL"
            }

            diagnostics.append(record)

            if not passed:

                differences.append(record)

                print(
                    month,
                    field,
                    "Expected:", repr(left),
                    "Actual:", repr(right),
                    "Types:",
                    type(left).__name__,
                    type(right).__name__
                )

    write_csv(
        ARCHIVE / "824_hr_absence_monthly_comparisons.csv",
        diagnostics
    )

    write_csv(
        ARCHIVE / "825_hr_absence_detailed_differences.csv",
        differences
    )

except Exception as exc:

    error = f"{type(exc).__name__}: {exc}"

    print("DIAGNOSTIC ERROR:", error)

finally:

    connection.close()

# ============================================================
# 8. FINAL DATABASE PRESERVATION
# ============================================================

print()
print("[5/5] Verifying database preservation")

after_hash = sha256_file(DB)

unchanged = (
    before_hash == after_hash == EXPECTED_HASH
)

sidecars_absent = all(
    not Path(str(DB) + suffix).exists()
    for suffix in ("-wal", "-shm", "-journal")
)

difference_counts = Counter(
    row["Column"]
    for row in differences
)

# ============================================================
# 9. FINAL DIAGNOSTIC SUMMARY
# ============================================================

summary = {

    "Run_ID": RUN_ID,

    "Script": "41C2A",

    "Script_Version": "1.0",

    "Comparisons": len(diagnostics),

    "Differences": len(differences),

    "Differences_By_Column": dict(difference_counts),

    "Payment_Status_Profile": status_profile,

    "Database_SHA256_Before": before_hash,

    "Database_SHA256_After": after_hash,

    "HR_Development_Database_Unchanged": unchanged,

    "Database_Sidecars_Absent": sidecars_absent,

    "Source_Data_Modifications": 0,

    "Employee_Level_Personal_Records_Exported": 0,

    "Production_Database_Promoted": False,

    "Diagnostic_Completed": (
        error is None
        and unchanged
        and sidecars_absent
        and len(diagnostics) == 84
    ),

    "Ready_For_Script_41D": False,

    "Execution_Error": error,

    "Run_Archive": str(ARCHIVE)
}

summary["Report_SHA256"] = {
    path.name: sha256_file(path)
    for path in sorted(ARCHIVE.iterdir())
    if path.is_file()
}

(ARCHIVE / "826_hr_absence_diagnostic_summary.json").write_text(
    json.dumps(
        summary,
        indent=2,
        default=str
    ),
    encoding="utf-8"
)

print()
print("=" * 75)
print("HR ABSENCE DIAGNOSTIC COMPLETION")
print("=" * 75)

print(json.dumps(
    summary,
    indent=2,
    default=str
))

print("=" * 75)

if not summary["Diagnostic_Completed"]:
    raise SystemExit(1)
