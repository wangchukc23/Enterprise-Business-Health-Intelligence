"""
Enterprise Business Health Intelligence
Script 41A2: HR Supplementary Source Validation
Version: 1.0

Execution mode: READ ONLY
Dependencies: Python standard library
"""

from pathlib import Path
from datetime import datetime, date, time
from decimal import Decimal, InvalidOperation
from collections import Counter, defaultdict
from itertools import combinations
import csv
import hashlib
import json
import re
import sqlite3
import sys
import time as timer


# ============================================================
# 1. CONFIGURATION
# ============================================================

VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DB_DIR = ROOT / "04_SQL" / "Database"
DEV_DIR = DB_DIR / "Development"
VALIDATION_DIR = ROOT / "04_SQL" / "Validation"

PREVIOUS_RUN = "20261212_140725_644363"

PREVIOUS_ARCHIVE = (
    DB_DIR / "Backups"
    / "HR_Source_Assessment_Runs"
    / PREVIOUS_RUN
)

EXPECTED_SUMMARY_HASH = (
    "BC76AE3F3AA64961E779BC05A20E11231"
    "E7F4CD2ECA0E6E4173818DA9B8EA16A"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    DB_DIR / "Backups"
    / "HR_Supplementary_Validation_Runs"
    / RUN_ID
)

ARCHIVE.mkdir(parents=True, exist_ok=False)

DATABASES = {
    "Production":
        DB_DIR / "enterprise_business_health.db",

    "Finance Development":
        DEV_DIR / "enterprise_business_health_dev.db",

    "Sales Development":
        DEV_DIR / "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DEV_DIR / "enterprise_business_health_procurement_dev.db",

    "Manufacturing Development":
        DEV_DIR / "enterprise_business_health_manufacturing_dev.db",

    "Inventory Development":
        DEV_DIR / "enterprise_business_health_inventory_dev.db",
}

CORE_TABLES = [
    "Employee",
    "CostCenter",
    "AttendanceException",
    "EmployeeAbsence",
    "EmployeeShiftAssignment",
    "EmployeeShiftRoster",
    "ShiftDefinition",
    "TimeClockEntry",
    "TimeClockPunch",
    "OvertimeApproval",
    "LaborTimeEntry",
    "ServiceEngagementAssignment",
    "ServiceTimeEntry",
]

START = timer.perf_counter()

CONTROLS = []
EVIDENCE = []
DATE_RESULTS = []
NUMERIC_RESULTS = []
RELATIONSHIP_RESULTS = []
KEY_RESULTS = []
DIAGNOSTICS = []
DESIGN_RESULTS = []
PRESERVATION = []

BEFORE = {}
AFTER = {}

ERROR = None
CONNECTION = None
PREVIOUS = {}

HOUR_TOLERANCE = Decimal("0.02")


# ============================================================
# 2. COMMON UTILITIES
# ============================================================

def log(message):
    print(
        f"[{datetime.now():%H:%M:%S}] {message}",
        flush=True
    )


def sha256_file(path):
    digest = hashlib.sha256()

    with path.open("rb") as stream:
        for block in iter(
            lambda: stream.read(1024 * 1024), b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def read_csv(name):
    with (PREVIOUS_ARCHIVE / name).open(
        "r", encoding="utf-8-sig", newline=""
    ) as stream:
        return list(csv.DictReader(stream))


def write_csv(name, rows):
    path = ARCHIVE / name

    with path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as stream:

        if not rows:
            stream.write("No_Records\n")
            return

        fields = list(dict.fromkeys(
            key for row in rows for key in row
        ))

        writer = csv.DictWriter(
            stream,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(rows)


def control(category, description, expected, actual):
    passed = expected == actual

    CONTROLS.append({
        "Control_ID": len(CONTROLS) + 1,
        "Category": category,
        "Description": description,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL"
    })

    return passed


def require(category, description, expected, actual):
    if not control(
        category, description, expected, actual
    ):
        raise RuntimeError(
            f"{description}: expected {expected!r}, "
            f"received {actual!r}"
        )


def diagnostic(area, description, count, interpretation):
    DIAGNOSTICS.append({
        "Area": area,
        "Diagnostic": description,
        "Records": count,
        "Interpretation": interpretation,
        "Business_Rule_Approved": False
    })


def q(identifier):
    return '"' + identifier.replace('"', '""') + '"'


def missing(value):
    return value is None or (
        isinstance(value, str) and not value.strip()
    )


def number(value):
    if missing(value):
        return None

    try:
        result = Decimal(str(value).strip())

        return result if result.is_finite() else None

    except (InvalidOperation, ValueError):
        return None


def query(sql, parameters=()):
    return CONNECTION.execute(
        sql, parameters
    ).fetchall()


def scalar(sql, parameters=()):
    return CONNECTION.execute(
        sql, parameters
    ).fetchone()[0]


def records(table, columns):
    sql = (
        "SELECT "
        + ", ".join(q(c) for c in columns)
        + " FROM "
        + q(table)
    )

    return query(sql)


def count_rows(table):
    return scalar(
        f"SELECT COUNT(*) FROM {q(table)}"
    )


def canonical_integer(value):
    """
    Diagnostic normalization only.

    Never used to modify source keys or approve joins.
    """

    if missing(value):
        return None

    text = str(value).strip()

    if re.fullmatch(r"[+-]?\d+", text):
        return str(int(text))

    return None


# ============================================================
# 3. DATABASE PROTECTION
# ============================================================

def fingerprint_databases():
    result = {}

    for label, path in DATABASES.items():

        require(
            "Database protection",
            f"{label} exists",
            True,
            path.is_file()
        )

        for suffix in ("-wal", "-journal", "-shm"):
            require(
                "Database protection",
                f"{label}: no {suffix} sidecar",
                False,
                Path(str(path) + suffix).exists()
            )

        result[label] = sha256_file(path)

    return result


def open_read_only():
    connection = sqlite3.connect(
        DATABASES["Production"].resolve().as_uri()
        + "?mode=ro",
        uri=True
    )

    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# ============================================================
# 4. VERIFY PREVIOUS ASSESSMENT
# ============================================================

def verify_previous_assessment():
    global PREVIOUS

    path = (
        PREVIOUS_ARCHIVE
        / "782_hr_source_assessment_summary.json"
    )

    require(
        "Historical evidence",
        "Successful assessment summary fingerprint",
        EXPECTED_SUMMARY_HASH,
        sha256_file(path)
    )

    PREVIOUS = json.loads(
        path.read_text(encoding="utf-8-sig")
    )

    expected = {
        "Run_ID": PREVIOUS_RUN,
        "Script_Version": "1.1",
        "Controls_Assessed": 2769,
        "Controls_Passed": 2769,
        "Controls_Failed": 0,
        "HR_Candidate_Tables": 57,
        "Source_Columns_Profiled": 640,
        "Relationship_Candidates_Assessed": 193,
        "Key_Candidates_Assessed": 74,
        "Inventory_Publication_Pointer_Verified": True,
        "All_Databases_Unchanged": True,
        "HR_Source_Assessment_Passed": True,
        "Ready_For_Script_41A2": True,
        "Execution_Error": None
    }

    for field, value in expected.items():
        require(
            "Historical evidence",
            field,
            value,
            PREVIOUS.get(field)
        )

    require(
        "Historical evidence",
        "Supporting report count",
        16,
        len(PREVIOUS["Report_SHA256"])
    )

    for filename, expected_hash in (
        PREVIOUS["Report_SHA256"].items()
    ):
        actual = sha256_file(
            PREVIOUS_ARCHIVE / filename
        )

        require(
            "Historical evidence",
            filename,
            expected_hash,
            actual
        )

        EVIDENCE.append({
            "File": filename,
            "Expected_SHA256": expected_hash,
            "Actual_SHA256": actual,
            "Status": "PASS"
        })

    prior_controls = read_csv(
        "780_hr_source_assessment_controls.csv"
    )

    require(
        "Historical evidence",
        "Previous control records",
        2769,
        len(prior_controls)
    )

    require(
        "Historical evidence",
        "Previous failed controls",
        0,
        sum(
            row["Status"] != "PASS"
            for row in prior_controls
        )
    )


# ============================================================
# 5. ENTERPRISE CONTINUITY
# ============================================================

def validate_enterprise():
    tables = query("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
    """)

    views = query("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'view'
    """)

    require(
        "Enterprise continuity",
        "Source and audit tables",
        85,
        len(tables)
    )

    require(
        "Enterprise continuity",
        "Existing enterprise views",
        97,
        len(views)
    )

    require(
        "Enterprise continuity",
        "Source and audit rows",
        2270350,
        sum(count_rows(row[0]) for row in tables)
    )

    expected_views = {
        "vw_fin_": 8,
        "vw_sales_": 20,
        "vw_prc_": 20,
        "vw_mfg_": 24,
        "vw_inv_": 25
    }

    for prefix, expected in expected_views.items():
        require(
            "Enterprise continuity",
            f"Preserved views: {prefix}",
            expected,
            sum(
                row[0].startswith(prefix)
                for row in views
            )
        )

    require(
        "Enterprise continuity",
        "SQLite integrity check",
        "ok",
        scalar("PRAGMA integrity_check")
    )

    require(
        "Enterprise continuity",
        "Declared foreign key violations",
        0,
        len(query("PRAGMA foreign_key_check"))
    )


# ============================================================
# 6. TEMPORAL FORMAT CLASSIFICATION
# ============================================================

def classify_temporal(value):

    if missing(value):
        return "MISSING"

    text = str(value).strip()

    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        try:
            date.fromisoformat(text)
            return "ISO_DATE"
        except ValueError:
            return "INVALID"

    if re.match(
        r"^\d{4}-\d{2}-\d{2}[T ]", text
    ):
        try:
            datetime.fromisoformat(
                text.replace("Z", "+00:00")
            )
            return "ISO_TIMESTAMP"
        except ValueError:
            pass

    try:
        time.fromisoformat(text)
        return "ISO_TIME"
    except ValueError:
        pass

    formats = [
        "%Y/%m/%d",
        "%Y/%m/%d %H:%M:%S",
        "%m/%d/%Y",
        "%d/%m/%Y",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d %H:%M:%S.%f"
    ]

    interpretations = set()

    for pattern in formats:
        try:
            interpretations.add(
                datetime.strptime(text, pattern)
            )
        except ValueError:
            continue

    if len(interpretations) > 1:
        return "AMBIGUOUS_ALTERNATIVE"

    if interpretations:
        return "PARSEABLE_ALTERNATIVE"

    return "INVALID"


def validate_temporal_fields():

    prior = read_csv(
        "772_hr_date_coverage.csv"
    )

    require(
        "Temporal validation",
        "Previously assessed temporal fields",
        53,
        len(prior)
    )

    fields = {
        (row["Table"], row["Column"])
        for row in prior
    }

    # Additional clock and scheduling fields.
    fields.update({
        ("ShiftDefinition", "StartTime"),
        ("ShiftDefinition", "EndTime"),
        ("EmployeeShiftRoster", "ScheduledStartTime"),
        ("EmployeeShiftRoster", "ScheduledEndTime"),
        ("TimeClockEntry", "ClockInTime"),
        ("TimeClockEntry", "ClockOutTime"),
        ("TimeClockPunch", "PunchTimestamp")
    })

    for table, column in sorted(fields):

        counts = Counter(
            classify_temporal(row[0])
            for row in records(table, [column])
        )

        require(
            "Temporal validation",
            f"{table}.{column}: complete classification",
            count_rows(table),
            sum(counts.values())
        )

        DATE_RESULTS.append({
            "Table": table,
            "Column": column,
            "Rows": sum(counts.values()),
            "Missing": counts["MISSING"],
            "ISO_Date": counts["ISO_DATE"],
            "ISO_Timestamp": counts["ISO_TIMESTAMP"],
            "ISO_Time": counts["ISO_TIME"],
            "Parseable_Alternative":
                counts["PARSEABLE_ALTERNATIVE"],
            "Ambiguous_Alternative":
                counts["AMBIGUOUS_ALTERNATIVE"],
            "Invalid": counts["INVALID"],
            "Business_Date_Semantics_Approved": False
        })


# ============================================================
# 7. INDEPENDENT RELATIONSHIP RECONCILIATION
# ============================================================

def validate_relationships():

    prior = read_csv(
        "771_hr_relationship_candidates.csv"
    )

    require(
        "Relationship validation",
        "Relationship candidates",
        193,
        len(prior)
    )

    cache = {}

    def values(table, column):
        key = (table, column)

        if key not in cache:
            cache[key] = Counter(
                row[0]
                for row in records(table, [column])
            )

        return cache[key]

    for row in prior:

        st = row["Source_Table"]
        sc = row["Source_Column"]
        tt = row["Target_Table"]
        tc = row["Target_Column"]

        source = values(st, sc)
        target = values(tt, tc)

        trimmed = Counter()
        integer_keys = Counter()

        for value, frequency in target.items():

            if missing(value):
                continue

            trimmed[str(value).strip()] += frequency

            normalized = canonical_integer(value)

            if normalized is not None:
                integer_keys[normalized] += frequency

        absent = eligible = matched = unmatched = 0
        ambiguous = trim_recovered = int_recovered = 0

        for value, frequency in source.items():

            if missing(value):
                absent += frequency
                continue

            eligible += frequency
            matches = target.get(value, 0)

            if matches == 1:
                matched += frequency

            elif matches > 1:
                ambiguous += frequency

            else:
                unmatched += frequency

                if trimmed.get(
                    str(value).strip(), 0
                ) == 1:
                    trim_recovered += frequency

                normalized = canonical_integer(value)

                if (
                    normalized is not None
                    and integer_keys[normalized] == 1
                ):
                    int_recovered += frequency

        label = f"{st}.{sc} -> {tt}.{tc}"

        require(
            "Relationship validation",
            f"{label}: source coverage",
            count_rows(st),
            absent + eligible
        )

        require(
            "Relationship validation",
            f"{label}: eligible reconciliation",
            eligible,
            matched + unmatched + ambiguous
        )

        RELATIONSHIP_RESULTS.append({
            "Source_Table": st,
            "Source_Column": sc,
            "Target_Table": tt,
            "Target_Column": tc,
            "Discovery_Basis": row["Discovery_Basis"],
            "Missing": absent,
            "Eligible": eligible,
            "Exact_Unique_Matches": matched,
            "Exact_Unmatched": unmatched,
            "Exact_Ambiguous": ambiguous,
            "Previous_Unmatched":
                int(row["Unmatched_References"]),
            "Trimmed_Text_Recoverable": trim_recovered,
            "Integer_Normalization_Recoverable":
                int_recovered,
            "Full_Exact_Coverage":
                eligible > 0 and matched == eligible,
            "Relationship_Approved": False
        })


# ============================================================
# 8. ANALYTICAL GRAIN VALIDATION
# ============================================================

def validate_keys():

    prior = read_csv(
        "770_hr_key_assessment.csv"
    )

    require(
        "Grain validation",
        "Candidate keys",
        74,
        len(prior)
    )

    for row in prior:

        table = row["Table"]
        columns = row["Columns"].split("|")

        counts = Counter()
        missing_rows = 0

        for values in records(table, columns):

            if any(missing(v) for v in values):
                missing_rows += 1
            else:
                counts[tuple(values)] += 1

        eligible = sum(counts.values())
        duplicates = eligible - len(counts)

        duplicate_groups = sum(
            frequency > 1
            for frequency in counts.values()
        )

        label = f"{table}: {row['Columns']}"

        require(
            "Grain validation",
            f"{label}: total coverage",
            count_rows(table),
            missing_rows + eligible
        )

        require(
            "Grain validation",
            f"{label}: missing key reconciliation",
            int(row["Missing_Key_Rows"]),
            missing_rows
        )

        require(
            "Grain validation",
            f"{label}: duplicate reconciliation",
            int(row["Duplicate_Excess_Rows"]),
            duplicates
        )

        KEY_RESULTS.append({
            "Table": table,
            "Key_Type": row["Key_Type"],
            "Columns": row["Columns"],
            "Missing_Key_Rows": missing_rows,
            "Eligible_Rows": eligible,
            "Distinct_Keys": len(counts),
            "Duplicate_Excess_Rows": duplicates,
            "Duplicate_Groups": duplicate_groups,
            "Technically_Unique":
                missing_rows == 0 and duplicates == 0,
            "Approved_Analytical_Grain": False
        })


# ============================================================
# 9. NUMERIC AND MONETARY VALIDATION
# ============================================================

def validate_numeric_fields():

    prior = read_csv(
        "773_hr_numeric_profiles.csv"
    )

    require(
        "Numeric validation",
        "Previously assessed numeric fields",
        23,
        len(prior)
    )

    for row in prior:

        table = row["Table"]
        column = row["Column"]

        monetary = (
            row["Monetary_Field"] == "True"
        )

        counts = Counter()
        scales = Counter()

        for (value,) in records(table, [column]):

            if missing(value):
                counts["Missing"] += 1
                continue

            parsed = number(value)

            if parsed is None:
                counts["Invalid"] += 1
                continue

            counts["Valid"] += 1

            if parsed < 0:
                counts["Negative"] += 1

            if parsed == 0:
                counts["Zero"] += 1

            if parsed != parsed.to_integral_value():
                counts["Fractional"] += 1

            scale = max(
                0, -parsed.as_tuple().exponent
            )

            scales[scale] += 1

            if monetary:
                minor = parsed * Decimal("100")

                if minor != minor.to_integral_value():
                    counts["Beyond_Two_Decimals"] += 1

        require(
            "Numeric validation",
            f"{table}.{column}: complete coverage",
            count_rows(table),
            counts["Missing"]
            + counts["Invalid"]
            + counts["Valid"]
        )

        require(
            "Numeric validation",
            f"{table}.{column}: invalid values",
            int(row["Invalid_Numeric_Values"]),
            counts["Invalid"]
        )

        NUMERIC_RESULTS.append({
            "Table": table,
            "Column": column,
            "Monetary_Field": monetary,
            "Rows": count_rows(table),
            "Missing": counts["Missing"],
            "Valid": counts["Valid"],
            "Invalid": counts["Invalid"],
            "Negative": counts["Negative"],
            "Zero": counts["Zero"],
            "Fractional": counts["Fractional"],
            "Beyond_Two_Decimals":
                counts["Beyond_Two_Decimals"],
            "Decimal_Scales": "|".join(
                f"{key}:{value}"
                for key, value in sorted(scales.items())
            ),
            "Currency_Confirmed": False,
            "Monetary_Precision_Certified": False
        })


# ============================================================
# 10. EMPLOYEE HIERARCHY
# ============================================================

def validate_hierarchy():

    for table, key, parent in [
        ("Employee", "EmployeeID", "ManagerID"),
        ("CostCenter", "CostCenterID", "ParentCostCenterID")
    ]:

        mapping = dict(
            records(table, [key, parent])
        )

        roots = unresolved = cycles = 0
        missing_parents = self_references = 0

        for identifier, parent_id in mapping.items():

            if missing(parent_id):
                roots += 1

            elif parent_id not in mapping:
                missing_parents += 1

            if identifier == parent_id:
                self_references += 1

            current = identifier
            visited = set()

            while not missing(current):

                if current in visited:
                    cycles += 1
                    break

                if current not in mapping:
                    unresolved += 1
                    break

                visited.add(current)
                current = mapping[current]

        for description, count in [
            ("Root records", roots),
            ("Missing direct parents", missing_parents),
            ("Self references", self_references),
            ("Cycle affected records", cycles),
            ("Unresolved parent paths", unresolved)
        ]:
            diagnostic(
                table,
                description,
                count,
                "Recorded hierarchy only; "
                "management structure not approved."
            )


# ============================================================
# 11. EMPLOYMENT AND SHIFT INTERVALS
# ============================================================

def parse_date(value):

    if missing(value):
        return None

    try:
        return date.fromisoformat(str(value).strip())
    except ValueError:
        return None


def validate_employment():

    counts = Counter()

    for hire, termination, active in records(
        "Employee",
        ["HireDate", "TerminationDate", "IsActive"]
    ):

        h = parse_date(hire)
        t = parse_date(termination)

        if h is None:
            counts["Missing or invalid hire date"] += 1

        if h and t and t < h:
            counts["Termination before hire"] += 1

        if str(active) == "1" and t:
            counts["Active with termination"] += 1

        if str(active) == "0" and t is None:
            counts["Inactive without termination"] += 1

    for label in [
        "Missing or invalid hire date",
        "Termination before hire",
        "Active with termination",
        "Inactive without termination"
    ]:
        diagnostic(
            "Employment",
            label,
            counts[label],
            "Recorded employment lifecycle; "
            "historical completeness not established."
        )


def validate_shift_assignments():

    grouped = defaultdict(list)
    counts = Counter()

    columns = [
        "EmployeeID",
        "EffectiveStartDate",
        "EffectiveEndDate",
        "IsPrimary"
    ]

    for employee, start, end, primary in records(
        "EmployeeShiftAssignment", columns
    ):

        s = parse_date(start)
        e = parse_date(end)

        if s is None:
            counts["Invalid start"] += 1
            continue

        if missing(end):
            counts["Open ended"] += 1
            e = date.max

        elif e is None:
            counts["Invalid end"] += 1
            continue

        if e < s:
            counts["Reversed interval"] += 1
            continue

        if str(primary) == "1":
            grouped[employee].append((s, e))

    affected = 0
    overlaps = 0

    for intervals in grouped.values():

        employee_overlap = False

        for first, second in combinations(intervals, 2):

            if max(first[0], second[0]) <= min(
                first[1], second[1]
            ):
                overlaps += 1
                employee_overlap = True

        affected += int(employee_overlap)

    counts["Overlapping primary intervals"] = overlaps
    counts["Employees affected by overlap"] = affected

    for label in [
        "Invalid start",
        "Invalid end",
        "Open ended",
        "Reversed interval",
        "Overlapping primary intervals",
        "Employees affected by overlap"
    ]:
        diagnostic(
            "Shift assignment",
            label,
            counts[label],
            "Inclusive effective-date comparison."
        )


# ============================================================
# 12. CLOCK AND ROSTER RECONCILIATION
# ============================================================

def parse_clock(value, work_date):

    if missing(value):
        return None, False

    text = str(value).strip()

    try:
        if re.match(r"^\d{4}-\d{2}-\d{2}[T ]", text):
            return datetime.fromisoformat(
                text.replace("Z", "+00:00")
            ), False

        parsed_time = time.fromisoformat(text)
        parsed_date = parse_date(work_date)

        if parsed_date is None:
            return None, False

        return datetime.combine(
            parsed_date, parsed_time
        ), True

    except ValueError:
        return None, False


def validate_clock_entries():

    counts = Counter()

    columns = [
        "WorkDate",
        "ClockInTime",
        "ClockOutTime",
        "BreakMinutes",
        "RegularHours",
        "OvertimeHours"
    ]

    for day, start, end, breaks, regular, overtime in records(
        "TimeClockEntry", columns
    ):

        counts["Records assessed"] += 1

        if missing(start):
            counts["Missing clock in"] += 1

        if missing(end):
            counts["Missing clock out"] += 1

        a, a_time = parse_clock(start, day)
        b, b_time = parse_clock(end, day)

        if a is None or b is None:
            counts["Unavailable duration"] += 1
            continue

        try:
            seconds = Decimal(
                str((b - a).total_seconds())
            )
        except TypeError:
            counts["Incompatible timezone values"] += 1
            continue

        if seconds < 0:

            if a_time and b_time:
                counts["Potential overnight rollover"] += 1
                seconds += Decimal("86400")
            else:
                counts["Reversed explicit timestamps"] += 1
                continue

        br = number(breaks)
        reg = number(regular)
        ot = number(overtime)

        if any(v is None for v in (br, reg, ot)):
            counts["Unavailable numeric comparison"] += 1
            continue

        net_hours = (
            seconds / Decimal("3600")
            - br / Decimal("60")
        )

        if net_hours < 0:
            counts["Negative calculated duration"] += 1

        counts["Comparable durations"] += 1

        if abs(net_hours - reg - ot) > HOUR_TOLERANCE:
            counts["Recorded hours differ from duration"] += 1

    for label, count in counts.items():
        diagnostic(
            "Time clock",
            label,
            count,
            "Diagnostic duration comparison; "
            "overnight rollover and 0.02-hour "
            "tolerance are provisional."
        )


def validate_roster_links():

    roster = {
        row[0]: row[1:]
        for row in records(
            "EmployeeShiftRoster",
            [
                "EmployeeShiftRosterID",
                "EmployeeID",
                "RosterDate",
                "ShiftDefinitionID"
            ]
        )
    }

    for table, date_column in [
        ("TimeClockEntry", "WorkDate"),
        ("EmployeeAbsence", "AbsenceDate"),
        ("AttendanceException", "WorkDate"),
        ("OvertimeApproval", "WorkDate"),
        ("TimeClockPunch", "WorkDate")
    ]:

        counts = Counter()

        for roster_id, employee, work_date in records(
            table,
            [
                "EmployeeShiftRosterID",
                "EmployeeID",
                date_column
            ]
        ):

            counts["Records assessed"] += 1

            if missing(roster_id):
                counts["Missing roster reference"] += 1
                continue

            target = roster.get(roster_id)

            if target is None:
                counts["Unmatched roster"] += 1
                continue

            counts["Matched roster"] += 1

            if employee != target[0]:
                counts["Employee mismatch"] += 1

            if work_date != target[1]:
                counts["Work date mismatch"] += 1

        for label, count in counts.items():
            diagnostic(
                table,
                label,
                count,
                "Roster linkage checked independently."
            )


# ============================================================
# 13. PUNCH SEQUENCE VALIDATION
# ============================================================

def validate_punches():

    grouped = defaultdict(list)
    counts = Counter()

    clock_ids = {
        row[0]
        for row in records(
            "TimeClockEntry",
            ["TimeClockEntryID"]
        )
    }

    for clock_id, sequence, stamp in records(
        "TimeClockPunch",
        [
            "TimeClockEntryID",
            "SequenceNumber",
            "PunchTimestamp"
        ]
    ):

        counts["Punch records"] += 1

        if missing(clock_id):
            counts["Missing clock reference"] += 1
            continue

        if clock_id not in clock_ids:
            counts["Unmatched clock reference"] += 1

        grouped[clock_id].append(
            (number(sequence), stamp)
        )

    for punches in grouped.values():

        sequences = [
            sequence
            for sequence, _ in punches
            if sequence is not None
        ]

        if len(sequences) != len(set(sequences)):
            counts["Duplicate sequence groups"] += 1

        if sequences:
            expected = list(
                range(1, len(sequences) + 1)
            )

            if sorted(sequences) != expected:
                counts["Noncontiguous sequence groups"] += 1

        if len(punches) % 2:
            counts["Odd punch count groups"] += 1

    counts["Clock groups with punches"] = len(grouped)

    counts["Clock records without punches"] = len(
        clock_ids - set(grouped)
    )

    for label, count in counts.items():
        diagnostic(
            "Time clock punches",
            label,
            count,
            "Sequence diagnostics only; "
            "punch pairing semantics not certified."
        )


# ============================================================
# 14. OVERTIME AND ABSENCE
# ============================================================

def validate_overtime():

    counts = Counter()

    approvals = {}

    for identifier, employee, day, requested, approved in records(
        "OvertimeApproval",
        [
            "OvertimeApprovalID",
            "EmployeeID",
            "WorkDate",
            "RequestedHours",
            "ApprovedHours"
        ]
    ):

        req = number(requested)
        app = number(approved)

        approvals[identifier] = (
            employee, day, app
        )

        if req is None or app is None:
            counts["Unavailable comparison"] += 1
        else:
            counts["Comparable approvals"] += 1

            if app > req:
                counts["Approved exceeds requested"] += 1

    for identifier, employee, day, overtime in records(
        "TimeClockEntry",
        [
            "OvertimeApprovalID",
            "EmployeeID",
            "WorkDate",
            "OvertimeHours"
        ]
    ):

        ot = number(overtime)

        if ot is None or ot <= 0:
            continue

        counts["Positive recorded overtime"] += 1

        target = approvals.get(identifier)

        if target is None:
            counts["Overtime without exact approval"] += 1
            continue

        if employee != target[0]:
            counts["Approval employee mismatch"] += 1

        if day != target[1]:
            counts["Approval date mismatch"] += 1

        if target[2] is not None:
            if ot - target[2] > HOUR_TOLERANCE:
                counts["Recorded exceeds approved"] += 1

    for label, count in counts.items():
        diagnostic(
            "Overtime",
            label,
            count,
            "Approval status and eligibility "
            "remain subject to business review."
        )


def validate_absence():

    roster_hours = {
        row[0]: number(row[1])
        for row in records(
            "EmployeeShiftRoster",
            ["EmployeeShiftRosterID", "ScheduledHours"]
        )
    }

    counts = Counter()
    grouped = defaultdict(Decimal)

    for roster_id, hours in records(
        "EmployeeAbsence",
        ["EmployeeShiftRosterID", "HoursAbsent"]
    ):

        counts["Absence records"] += 1

        value = number(hours)

        if value is None:
            counts["Invalid absence hours"] += 1
            continue

        if value < 0:
            counts["Negative absence hours"] += 1

        if missing(roster_id):
            counts["Missing roster"] += 1
            continue

        grouped[roster_id] += value

    for roster_id, absent in grouped.items():

        scheduled = roster_hours.get(roster_id)

        if scheduled is None:
            counts["Unavailable scheduled hours"] += 1
            continue

        counts["Comparable roster groups"] += 1

        if absent - scheduled > HOUR_TOLERANCE:
            counts["Absence exceeds scheduled hours"] += 1

    for label, count in counts.items():
        diagnostic(
            "Absence",
            label,
            count,
            "No absence rate denominator approved."
        )


# ============================================================
# 15. LABOR ALLOCATION AND OVERLAP
# ============================================================

def validate_labor_allocation():

    clock_hours = defaultdict(Decimal)
    labor_hours = defaultdict(Decimal)
    service_hours = defaultdict(Decimal)

    for employee, day, regular, overtime in records(
        "TimeClockEntry",
        [
            "EmployeeID", "WorkDate",
            "RegularHours", "OvertimeHours"
        ]
    ):

        a = number(regular)
        b = number(overtime)

        if a is not None and b is not None:
            clock_hours[(employee, day)] += a + b

    for employee, day, regular, overtime in records(
        "LaborTimeEntry",
        [
            "EmployeeID", "WorkDate",
            "RegularHours", "OvertimeHours"
        ]
    ):

        a = number(regular)
        b = number(overtime)

        if a is not None and b is not None:
            labor_hours[(employee, day)] += a + b

    for employee, day, billable, nonbillable in records(
        "ServiceTimeEntry",
        [
            "EmployeeID", "WorkDate",
            "BillableHours", "NonBillableHours"
        ]
    ):

        a = number(billable)
        b = number(nonbillable)

        if a is not None and b is not None:
            service_hours[(employee, day)] += a + b

    clock_keys = set(clock_hours)
    labor_keys = set(labor_hours)
    service_keys = set(service_hours)

    comparisons = {
        "Clock employee-day groups": len(clock_keys),
        "Manufacturing employee-day groups": len(labor_keys),
        "Service employee-day groups": len(service_keys),

        "Clock and manufacturing overlap":
            len(clock_keys & labor_keys),

        "Clock and service overlap":
            len(clock_keys & service_keys),

        "Manufacturing and service overlap":
            len(labor_keys & service_keys),

        "All three source overlap":
            len(clock_keys & labor_keys & service_keys),

        "Manufacturing groups without clock":
            len(labor_keys - clock_keys),

        "Service groups without clock":
            len(service_keys - clock_keys),

        "Manufacturing hours exceed clock hours":
            sum(
                labor_hours[key] - clock_hours[key]
                > HOUR_TOLERANCE
                for key in labor_keys & clock_keys
            ),

        "Service hours exceed clock hours":
            sum(
                service_hours[key] - clock_hours[key]
                > HOUR_TOLERANCE
                for key in service_keys & clock_keys
            )
    }

    for label, count in comparisons.items():
        diagnostic(
            "Labor allocation",
            label,
            count,
            "Employee-day comparison only; "
            "hours from separate systems must not "
            "be added as total workforce hours."
        )


# ============================================================
# 16. ANALYTICAL DESIGN FEASIBILITY
# ============================================================

def prepare_design_recommendations():

    recommendations = {
        "HR01": "CONDITIONAL_RECORDED_POPULATION",
        "HR02": "CONDITIONAL_CURRENT_COST_CENTER",
        "HR03": "CONDITIONAL_EXPLICIT_AS_OF_DATE",
        "HR04": "CONDITIONAL_RECORDED_EVENTS",
        "HR05": "HOLD_HIERARCHY_UNRESOLVED",
        "HR06": "CONDITIONAL_EFFECTIVE_INTERVALS",
        "HR07": "CONDITIONAL_RECORDED_SCHEDULE",
        "HR08": "CONDITIONAL_CLOCK_AND_PUNCH_DETAIL",
        "HR09": "CONDITIONAL_ABSENCE_HOURS_ONLY",
        "HR10": "CONDITIONAL_EXCEPTION_COUNTS",
        "HR11": "CONDITIONAL_SEPARATE_OVERTIME_MEASURES",
        "HR12": "CONDITIONAL_MANUFACTURING_ALLOCATION",
        "HR13": "CONDITIONAL_SERVICE_ALLOCATION",
        "HR14": "HOLD_SCHEDULE_ADHERENCE_RATE",
        "HR15": "HOLD_RETENTION_AND_TURNOVER",
        "HR16": "HOLD_COMPENSATION_AND_PAYROLL",
        "HR17": "CONDITIONAL_ROLE_SPECIFIC_ACTIVITY",
        "HR18": "HOLD_RISK_SCORING_AND_THRESHOLDS"
    }

    opportunities = read_csv(
        "777_hr_analytical_opportunities.csv"
    )

    require(
        "Design feasibility",
        "Analytical opportunities",
        18,
        len(opportunities)
    )

    for row in opportunities:

        identifier = row["Opportunity_ID"]

        DESIGN_RESULTS.append({
            "Opportunity_ID": identifier,
            "Analytical_Area": row["Analytical_Area"],
            "Candidate_Sources": row["Candidate_Sources"],
            "Proposed_Capability": row["Proposed_Capability"],
            "Required_Validation": row["Required_Validation"],
            "Provisional_Disposition":
                recommendations[identifier],
            "Final_SQL_Design_Approved": False,
            "Business_KPI_Approved": False
        })


# ============================================================
# 17. REPORT GENERATION
# ============================================================

def generate_reports():

    reports = {
        "783_hr_supplementary_evidence.csv": EVIDENCE,

        "784_hr_temporal_format_validation.csv":
            DATE_RESULTS,

        "785_hr_relationship_reconciliation.csv":
            RELATIONSHIP_RESULTS,

        "786_hr_analytical_grain_validation.csv":
            KEY_RESULTS,

        "787_hr_numeric_monetary_validation.csv":
            NUMERIC_RESULTS,

        "788_hr_workforce_reconciliation.csv":
            DIAGNOSTICS,

        "789_hr_analytical_design_feasibility.csv":
            DESIGN_RESULTS,

        "790_hr_database_preservation.csv":
            PRESERVATION,

        "791_hr_supplementary_controls.csv":
            CONTROLS
    }

    for name, rows in reports.items():
        write_csv(name, rows)

    hashes = {
        name: sha256_file(ARCHIVE / name)
        for name in reports
    }

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    unchanged = (
        len(BEFORE) == len(DATABASES)
        and BEFORE == AFTER
    )

    passed = (
        ERROR is None
        and failed == 0
        and unchanged
    )

    summary = {
        "Run_ID": RUN_ID,
        "Script": "41A2",
        "Script_Version": VERSION,

        "Previous_Run_ID": PREVIOUS_RUN,

        "Previous_Summary_SHA256":
            EXPECTED_SUMMARY_HASH,

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Temporal_Fields_Assessed":
            len(DATE_RESULTS),

        "Unparseable_Temporal_Values":
            sum(r["Invalid"] for r in DATE_RESULTS),

        "Ambiguous_Alternative_Temporal_Values":
            sum(
                r["Ambiguous_Alternative"]
                for r in DATE_RESULTS
            ),

        "Relationship_Candidates_Assessed":
            len(RELATIONSHIP_RESULTS),

        "Relationships_With_Full_Exact_Coverage":
            sum(
                r["Full_Exact_Coverage"]
                for r in RELATIONSHIP_RESULTS
            ),

        "Relationships_With_Exact_Unmatched":
            sum(
                r["Exact_Unmatched"] > 0
                for r in RELATIONSHIP_RESULTS
            ),

        "Relationships_With_Exact_Ambiguity":
            sum(
                r["Exact_Ambiguous"] > 0
                for r in RELATIONSHIP_RESULTS
            ),

        "Candidate_Keys_Assessed":
            len(KEY_RESULTS),

        "Technically_Unique_Keys":
            sum(
                r["Technically_Unique"]
                for r in KEY_RESULTS
            ),

        "Numeric_Fields_Assessed":
            len(NUMERIC_RESULTS),

        "Numeric_Positions_Assessed":
            sum(r["Rows"] for r in NUMERIC_RESULTS),

        "Invalid_Numeric_Values":
            sum(r["Invalid"] for r in NUMERIC_RESULTS),

        "Monetary_Fields_Assessed":
            sum(
                r["Monetary_Field"]
                for r in NUMERIC_RESULTS
            ),

        "Workforce_Diagnostics":
            len(DIAGNOSTICS),

        "Analytical_Opportunities_Assessed":
            len(DESIGN_RESULTS),

        "Controls_Assessed": len(CONTROLS),

        "Controls_Passed": len(CONTROLS) - failed,

        "Controls_Failed": failed,

        "Database_SHA256_Before": BEFORE,
        "Database_SHA256_After": AFTER,

        "All_Databases_Unchanged": unchanged,

        "Employee_Level_Personal_Records_Exported": 0,
        "Source_Data_Modifications": 0,
        "Analytical_Views_Created": 0,
        "Foreign_Keys_Created": 0,
        "Relationships_Approved": 0,
        "Business_KPIs_Certified": 0,

        "Currency_Confirmed": False,
        "Management_Hierarchy_Approved": False,
        "Historical_Headcount_Completeness_Confirmed": False,
        "Employment_Status_Mapping_Approved": False,
        "Workforce_Turnover_Certified": False,
        "Absence_Rate_Certified": False,
        "Overtime_Rate_Certified": False,
        "Workforce_Utilization_Certified": False,
        "Compensation_Approved": False,
        "Full_Monetary_Precision_Certified": False,
        "Final_HR_SQL_Design_Approved": False,
        "Business_Approval_Completed": False,

        "HR_Supplementary_Validation_Passed": passed,

        "Ready_For_Script_41B_Design_Review": passed,

        "Ready_For_Unconditional_SQL_Development": False,

        "Production_Database_Promoted": False,

        "Execution_Error": ERROR,

        "Execution_Time_Seconds": round(
            timer.perf_counter() - START, 2
        ),

        "Run_Archive": str(ARCHIVE),

        "Report_SHA256": hashes
    }

    path = (
        ARCHIVE / "792_hr_supplementary_summary.json"
    )

    path.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8"
    )

    return summary


# ============================================================
# 18. MAIN EXECUTION
# ============================================================

def main():

    global BEFORE, AFTER, CONNECTION, ERROR

    print("=" * 75)
    print("HR SUPPLEMENTARY SOURCE VALIDATION")
    print("=" * 75)
    print(f"Run ID: {RUN_ID}")
    print(f"Script version: {VERSION}")
    print("Execution mode: READ ONLY")
    print("=" * 75)

    try:

        log("Checking database protection...")
        BEFORE = fingerprint_databases()

        log("Verifying successful Script 41A evidence...")
        verify_previous_assessment()

        require(
            "Database protection",
            "All database fingerprints match Script 41A",
            PREVIOUS["Database_SHA256_After"],
            BEFORE
        )

        CONNECTION = open_read_only()

        log("Validating enterprise continuity...")
        validate_enterprise()

        log("Classifying temporal source formats...")
        validate_temporal_fields()

        log("Independently reconciling relationships...")
        validate_relationships()

        log("Validating analytical candidate grains...")
        validate_keys()

        log("Validating numeric and monetary fields...")
        validate_numeric_fields()

        log("Investigating organizational hierarchy...")
        validate_hierarchy()

        log("Validating employment lifecycle...")
        validate_employment()

        log("Validating effective shift assignments...")
        validate_shift_assignments()

        log("Reconciling clock durations...")
        validate_clock_entries()

        log("Reconciling roster references...")
        validate_roster_links()

        log("Validating punch sequences...")
        validate_punches()

        log("Reconciling overtime approvals...")
        validate_overtime()

        log("Reconciling absence and roster hours...")
        validate_absence()

        log("Investigating labor allocation overlap...")
        validate_labor_allocation()

        log("Preparing analytical design recommendations...")
        prepare_design_recommendations()

    except Exception as exc:

        ERROR = f"{type(exc).__name__}: {exc}"
        log(ERROR)

    finally:

        if CONNECTION is not None:
            CONNECTION.close()

        try:

            log("Verifying final database fingerprints...")
            AFTER = fingerprint_databases()

            for label in DATABASES:

                before = BEFORE.get(label)
                after = AFTER.get(label)

                preserved = (
                    before is not None
                    and before == after
                )

                control(
                    "Database preservation",
                    label,
                    True,
                    preserved
                )

                PRESERVATION.append({
                    "Database": label,
                    "SHA256_Before": before,
                    "SHA256_After": after,
                    "Unchanged": preserved
                })

        except Exception as exc:

            message = f"{type(exc).__name__}: {exc}"

            ERROR = (
                f"{ERROR}; {message}"
                if ERROR else message
            )

    log("Generating supplementary validation reports...")

    summary = generate_reports()

    print()
    print("=" * 75)
    print("HR SUPPLEMENTARY VALIDATION COMPLETION")
    print("=" * 75)

    for key, value in summary.items():

        if key in {
            "Database_SHA256_Before",
            "Database_SHA256_After",
            "Report_SHA256"
        }:
            continue

        print(f"{key.replace('_', ' ')}: {value}")

    print("=" * 75)

    return (
        0
        if summary["HR_Supplementary_Validation_Passed"]
        else 1
    )


if __name__ == "__main__":
    sys.exit(main())
