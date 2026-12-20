
"""
=======================================================================
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
=======================================================================
Script: 49A3_service_management_exception_resolution.py
Version: 1.0
Department: Service Management

Purpose:
    Investigate outstanding service management exceptions.
    Authenticate previous assessment evidence.
    Validate numerical transformations and historical calculations.
    Preserve all existing databases and SQL definitions.

Dependencies: Python standard library.
Execution mode: Strictly read-only.
=======================================================================
"""

from pathlib import Path
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP, ROUND_HALF_EVEN
from collections import Counter, defaultdict
import hashlib
import sqlite3
import json
import os
import re
import time
import traceback


# =====================================================================
# 1. CONFIGURATION
# =====================================================================

SCRIPT = "49A3"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DB_ROOT = ROOT / "04_SQL" / "Database"
BACKUPS = DB_ROOT / "Backups"

PRODUCTION = DB_ROOT / "enterprise_business_health.db"

PRODUCTION_SHA256 = (
    "2267A169252079702BE02C02DAF7230C5"
    "B66EC13FF7CA65580AA2C8BC6638A81"
)

PREVIOUS_ROOT = (
    BACKUPS
    / "Service_Management_Supplementary_Assessment_Runs"
)

PREVIOUS_SUMMARY_NAME = (
    "1059_service_supplementary_assessment_summary.json"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    BACKUPS
    / "Service_Management_Exception_Resolution_Runs"
    / RUN_ID
)

LOCK = BACKUPS / "49A3_service_exception_resolution.lock"

EXPECTED_ROWS = {
    "ServiceEngagement": 239,
    "ServiceEngagementAssignment": 561,
    "ServiceTimeEntry": 2872,
    "ServiceBillingLine": 439,
}

EXPECTED_VIEW_DIFFERENCES = {
    ("vw_hr_service_assignment", "AssignedHours"): 561,
    ("vw_hr_service_labor", "BillableHours"): 2872,
    ("vw_hr_service_labor", "NonBillableHours"): 2872,
}


# =====================================================================
# 2. EXECUTION REGISTRIES
# =====================================================================

START = time.perf_counter()

PHASE = "Initialization"

CONTROLS = []
EVENTS = []
EVIDENCE = []

ASSIGNMENT_RESULTS = []
ROUNDING_RESULTS = []
ROUNDING_DIAGNOSTICS = []
BILLING_RESULTS = []
TRANSFORMATION_RESULTS = []
SQL_DEFINITIONS = []
RESOLUTIONS = []
GOVERNANCE = []
REQUIREMENTS = []

DATABASE_BEFORE = {}
FILE_BEFORE = {}

DATABASE_PRESERVATION = []
FILE_PRESERVATION = []

REPORT_HASHES = {}

DATA = {}
INDEX = {}

PREVIOUS_SUMMARY = {}
PREVIOUS_ARCHIVE = None
PREVIOUS_SHA256 = None

SCHEMA_BEFORE = None
SCHEMA_AFTER = None

ERROR = None
LOCK_ACQUIRED = False
ASSESSMENT_COMPLETED = False


# =====================================================================
# 3. GENERAL UTILITIES
# =====================================================================

def elapsed():
    return round(time.perf_counter() - START, 2)


def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as handle:

        for block in iter(
            lambda: handle.read(1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def read_json(path):

    with path.open(
        "r", encoding="utf-8-sig"
    ) as handle:

        return json.load(handle)


def read_jsonl(path):

    with path.open(
        "r", encoding="utf-8-sig"
    ) as handle:

        return [
            json.loads(line)
            for line in handle
            if line.strip()
        ]


def append_log(filename, row):

    with (ARCHIVE / filename).open(
        "a", encoding="utf-8"
    ) as handle:

        handle.write(
            json.dumps(
                row,
                ensure_ascii=False,
                allow_nan=False
            ) + "\n"
        )


def log(message):

    row = {
        "Timestamp": datetime.now().isoformat(),
        "Elapsed_Seconds": elapsed(),
        "Phase": PHASE,
        "Message": str(message),
    }

    EVENTS.append(row)

    append_log("events.jsonl", row)

    print(
        f"[{elapsed():.2f}s] {message}",
        flush=True
    )


def phase(name):

    global PHASE

    PHASE = name

    log("=" * 72)
    log(name)


def control(name, expected, actual):

    passed = expected == actual

    row = {
        "Control_ID": len(CONTROLS) + 1,
        "Phase": PHASE,
        "Control": name,
        "Expected": str(expected),
        "Actual": str(actual),
        "Status": "PASS" if passed else "FAIL",
    }

    CONTROLS.append(row)

    append_log("controls.jsonl", row)

    if not passed:

        raise RuntimeError(
            f"Control failed: {name}"
        )


def qi(name):

    return '"' + str(name).replace('"', '""') + '"'


def scalar(connection, sql, parameters=()):

    return connection.execute(
        sql, parameters
    ).fetchone()[0]


def dec(value):

    if value is None:
        raise ValueError("Unexpected numerical NULL")

    number = Decimal(str(value))

    if not number.is_finite():
        raise ValueError("Non-finite numerical value")

    return number


def s100(value):

    number = dec(value) * 100

    if number != number.to_integral_value():
        raise ValueError("Non-exact scale-100 value")

    return int(number)


def money(value, mode=ROUND_HALF_UP):

    return int(
        (value * 100).quantize(
            Decimal("1"),
            rounding=mode
        )
    )


def date_value(value):

    return datetime.fromisoformat(
        str(value).replace("Z", "+00:00")
    ).date()


def schema_snapshot(connection):

    return [
        tuple(row)
        for row in connection.execute("""
            SELECT type, name, tbl_name, sql
            FROM sqlite_master
            ORDER BY type, name
        """)
    ]


def authenticate(path, expected):

    control(
        f"Evidence exists: {path.name}",
        True,
        path.is_file()
    )

    actual = sha256(path)

    control(
        f"Evidence SHA256: {path.name}",
        expected.upper(),
        actual
    )

    FILE_BEFORE[path.resolve()] = actual

    EVIDENCE.append({
        "File": str(path),
        "SHA256": actual,
        "Verified": True,
    })


def write_report(filename, data):

    path = ARCHIVE / filename

    with path.open(
        "w", encoding="utf-8"
    ) as handle:

        json.dump(
            data,
            handle,
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        )

        handle.write("\n")

    REPORT_HASHES[filename] = sha256(path)


def resolution(
    identifier,
    description,
    status,
    technical_basis,
    remaining_limitation
):

    RESOLUTIONS.append({
        "Exception_ID": identifier,
        "Description": description,
        "Disposition": status,
        "Technical_Basis": technical_basis,
        "Remaining_Limitation": remaining_limitation,
        "Business_Approval": False,
        "Source_Modified": False,
        "Existing_SQL_Modified": False,
    })


# =====================================================================
# 4. EXECUTION PROTECTION
# =====================================================================

def preflight():

    global LOCK_ACQUIRED

    phase("1. Execution protection")

    control(
        "Production database exists",
        True,
        PRODUCTION.is_file()
    )

    descriptor = os.open(
        str(LOCK),
        os.O_CREAT | os.O_EXCL | os.O_WRONLY
    )

    LOCK_ACQUIRED = True

    with os.fdopen(
        descriptor,
        "w",
        encoding="utf-8"
    ) as handle:

        json.dump({
            "Run_ID": RUN_ID,
            "PID": os.getpid(),
        }, handle)


# =====================================================================
# 5. AUTHENTICATE SCRIPT 49A2
# =====================================================================

def authenticate_previous_run():

    global PREVIOUS_ARCHIVE
    global PREVIOUS_SUMMARY
    global PREVIOUS_SHA256

    phase("2. Historical evidence authentication")

    print(
        "\nEnter the Summary SHA256 from the successful "
        "Script 49A2 terminal output."
    )

    expected_hash = input(
        "Script 49A2 Summary SHA256: "
    ).strip().upper()

    control(
        "Valid supplied SHA256 format",
        True,
        bool(
            re.fullmatch(
                r"[A-F0-9]{64}",
                expected_hash
            )
        )
    )

    candidates = []

    for path in PREVIOUS_ROOT.glob(
        f"*/{PREVIOUS_SUMMARY_NAME}"
    ):

        if sha256(path) == expected_hash:
            candidates.append(path)

    control(
        "Unique matching historical summary",
        1,
        len(candidates)
    )

    summary_path = candidates[0]

    PREVIOUS_ARCHIVE = summary_path.parent
    PREVIOUS_SHA256 = expected_hash

    authenticate(
        summary_path,
        expected_hash
    )

    PREVIOUS_SUMMARY = read_json(summary_path)

    expected = {
        "Script": "49A2",
        "Version": "1.0",
        "Production_SHA256": PRODUCTION_SHA256,
        "Controls_Assessed": 337,
        "Controls_Passed": 337,
        "Controls_Failed": 0,
        "Historical_Evidence_Files": 21,
        "Service_Tables_Assessed": 4,
        "Service_Source_Records": 4111,
        "Numerical_Fields_Validated": 10,
        "Numerical_Positions_Validated": 13844,
        "Observed_Scale_100_Precision_Validated": True,
        "Existing_Service_Views_Assessed": 5,
        "Existing_View_Cell_Comparisons": 69537,
        "Existing_View_Cell_Differences": 6305,
        "Data_Quality_Findings": 5,
        "High_Priority_Findings": 4,
        "Protected_Databases": 10,
        "All_Databases_Unchanged": True,
        "All_Protected_Files_Unchanged": True,
        "Database_Schema_Unchanged": True,
        "Supplementary_Assessment_Passed": True,
        "Source_Data_Modifications": 0,
        "SQL_Views_Modified": 0,
        "Business_KPIs_Certified": 0,
        "Execution_Error": None,
    }

    for key, value in expected.items():

        control(
            f"Historical summary: {key}",
            value,
            PREVIOUS_SUMMARY.get(key)
        )

    registry = PREVIOUS_SUMMARY["Report_SHA256"]

    control(
        "Registered supporting reports",
        17,
        len(registry)
    )

    for filename, digest in registry.items():

        control(
            f"Safe report filename: {filename}",
            filename,
            Path(filename).name
        )

        authenticate(
            PREVIOUS_ARCHIVE / filename,
            digest
        )

    previous_controls = read_json(
        PREVIOUS_ARCHIVE
        / "1057_service_supplementary_controls.json"
    )

    previous_events = read_json(
        PREVIOUS_ARCHIVE
        / "1058_service_supplementary_events.json"
    )

    control(
        "Historical control coverage",
        337,
        len(previous_controls)
    )

    control(
        "Historical failed controls",
        0,
        sum(
            row["Status"] != "PASS"
            for row in previous_controls
        )
    )

    control(
        "Historical expected/actual discrepancies",
        0,
        sum(
            row["Expected"] != row["Actual"]
            for row in previous_controls
        )
    )

    for filename, expected_rows in [
        ("controls.jsonl", previous_controls),
        ("events.jsonl", previous_events),
    ]:

        path = PREVIOUS_ARCHIVE / filename

        control(
            f"Historical incremental log: {filename}",
            True,
            read_jsonl(path) == expected_rows
        )

        FILE_BEFORE[path.resolve()] = sha256(path)

    findings = read_json(
        PREVIOUS_ARCHIVE
        / "1052_service_supplementary_findings.json"
    )

    control(
        "Historical findings",
        5,
        len(findings)
    )

    control(
        "Historical high-priority findings",
        4,
        sum(
            row["Severity"] == "HIGH"
            for row in findings
        )
    )

    log(
        "All registered Script 49A2 reports authenticated."
    )


# =====================================================================
# 6. PROTECT HISTORICAL EVIDENCE AND DATABASES
# =====================================================================

def check_sidecars(path):

    for suffix in ("-journal", "-wal", "-shm"):

        control(
            f"Inactive sidecar: {path.name}{suffix}",
            False,
            Path(str(path) + suffix).exists()
        )


def protect_previous_evidence():

    phase("3. Historical evidence preservation")

    rows = read_json(
        PREVIOUS_ARCHIVE
        / "1056_service_file_preservation.json"
    )

    control(
        "Inherited protected evidence files",
        21,
        len(rows)
    )

    for row in rows:

        path = Path(row["File"]).resolve()

        control(
            f"Evidence inside project: {path.name}",
            True,
            path.is_relative_to(ROOT.resolve())
        )

        control(
            f"Historical preservation: {path.name}",
            row["Before_SHA256"],
            row["After_SHA256"]
        )

        authenticate(
            path,
            row["After_SHA256"]
        )


def protect_databases():

    phase("4. Database fingerprint authentication")

    rows = read_json(
        PREVIOUS_ARCHIVE
        / "1055_service_database_preservation.json"
    )

    control(
        "Protected database registry",
        10,
        len(rows)
    )

    for row in rows:

        path = Path(row["Database"]).resolve()

        control(
            f"Database inside project: {path.name}",
            True,
            path.is_relative_to(ROOT.resolve())
        )

        control(
            f"Historical database preservation: {path.name}",
            row["Before_SHA256"],
            row["After_SHA256"]
        )

        check_sidecars(path)

        actual = sha256(path)

        DATABASE_BEFORE[path] = actual

        control(
            f"Database fingerprint: {path.name}",
            row["After_SHA256"],
            actual
        )

    control(
        "Unique protected databases",
        10,
        len(DATABASE_BEFORE)
    )

    control(
        "Production fingerprint",
        PRODUCTION_SHA256,
        DATABASE_BEFORE.get(PRODUCTION.resolve())
    )


# =====================================================================
# 7. READ-ONLY SOURCE LOADING
# =====================================================================

def connect_readonly():

    connection = sqlite3.connect(
        PRODUCTION.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def load_sources(connection):

    global SCHEMA_BEFORE

    phase("5. Source baseline verification")

    SCHEMA_BEFORE = schema_snapshot(connection)

    control(
        "Read-only query protection",
        1,
        scalar(connection, "PRAGMA query_only")
    )

    control(
        "Database integrity",
        ["ok"],
        [
            row[0]
            for row in connection.execute(
                "PRAGMA integrity_check"
            )
        ]
    )

    control(
        "Declared foreign key violations",
        0,
        len(list(connection.execute(
            "PRAGMA foreign_key_check"
        )))
    )

    tables = [
        row[1]
        for row in SCHEMA_BEFORE
        if row[0] == "table"
        and not row[1].startswith("sqlite_")
    ]

    views = [
        row[1]
        for row in SCHEMA_BEFORE
        if row[0] == "view"
    ]

    control("Enterprise tables", 85, len(tables))
    control("Enterprise views", 148, len(views))

    control(
        "Enterprise source and audit records",
        2270350,
        sum(
            scalar(
                connection,
                f"SELECT COUNT(*) FROM {qi(table)}"
            )
            for table in tables
        )
    )

    for table, expected in EXPECTED_ROWS.items():

        rows = [
            dict(row)
            for row in connection.execute(
                f"SELECT * FROM {qi(table)}"
            )
        ]

        control(
            f"Source rows: {table}",
            expected,
            len(rows)
        )

        key = table + "ID"

        control(
            f"Source key completeness: {table}",
            0,
            sum(
                row[key] is None
                for row in rows
            )
        )

        control(
            f"Source key uniqueness: {table}",
            expected,
            len({row[key] for row in rows})
        )

        DATA[table] = rows

        INDEX[table] = {
            row[key]: row
            for row in rows
        }

    control(
        "Dedicated service source records",
        4111,
        sum(len(rows) for rows in DATA.values())
    )


# =====================================================================
# 8. ASSIGNMENT HOURS SEMANTICS
# =====================================================================

def compare_assignment_measure(
    name,
    assigned,
    observed
):

    keys = set(assigned) | set(observed)

    differences = [
        observed.get(key, 0)
        - assigned.get(key, 0)
        for key in keys
    ]

    result = {
        "Comparison": name,
        "Assignments_Assessed": len(keys),
        "Exact_Matches": differences.count(0),
        "Different_Assignments": sum(
            value != 0
            for value in differences
        ),
        "Above_Assigned": sum(
            value > 0
            for value in differences
        ),
        "Below_Assigned": sum(
            value < 0
            for value in differences
        ),
        "Assigned_Total_S100": sum(
            assigned.values()
        ),
        "Observed_Total_S100": sum(
            observed.values()
        ),
        "Signed_Difference_S100": sum(differences),
        "Absolute_Difference_S100": sum(
            abs(value)
            for value in differences
        ),
        "Maximum_Absolute_Difference_S100": max(
            (abs(value) for value in differences),
            default=0
        ),
    }

    ASSIGNMENT_RESULTS.append(result)

    control(
        f"Assignment reconciliation accounting: {name}",
        sum(observed.values()) - sum(assigned.values()),
        sum(differences)
    )

    return result


def investigate_assignment_hours():

    phase("6. Assignment hours exception investigation")

    assignments = DATA["ServiceEngagementAssignment"]
    entries = DATA["ServiceTimeEntry"]

    assigned = {
        row["ServiceEngagementAssignmentID"]:
            s100(row["AssignedHours"])
        for row in assignments
    }

    billable = defaultdict(int)
    nonbillable = defaultdict(int)
    total = defaultdict(int)

    entry_counts = Counter()

    for row in entries:

        key = row["ServiceEngagementAssignmentID"]

        control(
            "Time entry has registered assignment",
            True,
            key in assigned
        )

        b = s100(row["BillableHours"])
        n = s100(row["NonBillableHours"])

        billable[key] += b
        nonbillable[key] += n
        total[key] += b + n

        entry_counts[key] += 1

    control(
        "Assigned hours baseline",
        1964454,
        sum(assigned.values())
    )

    control(
        "Billable hours baseline",
        1962749,
        sum(billable.values())
    )

    control(
        "Nonbillable hours baseline",
        96624,
        sum(nonbillable.values())
    )

    total_result = compare_assignment_measure(
        "Assigned versus total recorded hours",
        assigned,
        total
    )

    billable_result = compare_assignment_measure(
        "Assigned versus recorded billable hours",
        assigned,
        billable
    )

    control(
        "Historical total-hours differences reproduced",
        560,
        total_result["Different_Assignments"]
    )

    explained_by_nonbillable = 0
    remaining_billable_variance = 0

    for key in assigned:

        difference = (
            total.get(key, 0) - assigned[key]
        )

        if difference != 0:

            if difference == nonbillable.get(key, 0):

                explained_by_nonbillable += 1

            else:

                remaining_billable_variance += 1

    control(
        "Total-hours exception classification",
        560,
        explained_by_nonbillable
        + remaining_billable_variance
    )

    status_counts = defaultdict(Counter)

    for row in assignments:

        key = row["ServiceEngagementAssignmentID"]

        status = str(row["Status"])

        status_counts[status]["Assignments"] += 1

        status_counts[status]["Assigned_S100"] += (
            assigned[key]
        )

        status_counts[status]["Billable_S100"] += (
            billable.get(key, 0)
        )

        status_counts[status]["Nonbillable_S100"] += (
            nonbillable.get(key, 0)
        )

        status_counts[status]["Billable_Differences"] += int(
            assigned[key] != billable.get(key, 0)
        )

        status_counts[status]["No_Time_Entries"] += int(
            entry_counts[key] == 0
        )

    ASSIGNMENT_RESULTS.append({
        "Comparison": "Total-hours difference decomposition",
        "Historical_Differences": 560,
        "Exactly_Explained_By_Nonbillable_Hours":
            explained_by_nonbillable,
        "Remaining_Billable_Variance":
            remaining_billable_variance,
        "Status_Breakdown": {
            status: dict(counts)
            for status, counts in status_counts.items()
        },
        "Business_Semantics_Approved": False,
    })

    resolution(
        "SRV-EX-01",
        "Assigned versus recorded total hours",
        (
            "SUPPORTED_NUMERICAL_EXPLANATION"
            if remaining_billable_variance == 0
            else "RETAIN_SEPARATE_PLANNED_ACTUAL_MEASURES"
        ),
        (
            f"{explained_by_nonbillable} differences "
            "exactly explained by nonbillable hours; "
            f"{remaining_billable_variance} retain "
            "billable-hour variance."
        ),
        (
            "Assigned hours remain a planned measure. "
            "Actual hours are retained separately. "
            "Business definitions require approval."
        )
    )

    log(
        "Assignment billable-hour differences: "
        f"{billable_result['Different_Assignments']}"
    )


# =====================================================================
# 9. HISTORICAL LABOR COST ROUNDING
# =====================================================================

def investigate_rounding():

    phase("7. Labor cost rounding investigation")

    entries = DATA["ServiceTimeEntry"]

    methods = defaultdict(list)

    primary_exception_count = 0

    exception_patterns = Counter()

    for row in entries:

        b = dec(row["BillableHours"])
        n = dec(row["NonBillableHours"])
        rate = dec(row["CostRateUsed"])

        actual = s100(row["ExtendedCost"])

        exact = (b + n) * rate

        bf = float(b)
        nf = float(n)
        rf = float(rate)

        predictions = {
            "Decimal_total_half_up":
                money(exact, ROUND_HALF_UP),

            "Decimal_total_half_even":
                money(exact, ROUND_HALF_EVEN),

            "Decimal_separate_half_up":
                money(b * rate, ROUND_HALF_UP)
                + money(n * rate, ROUND_HALF_UP),

            "Decimal_separate_half_even":
                money(b * rate, ROUND_HALF_EVEN)
                + money(n * rate, ROUND_HALF_EVEN),

            "Python_float_total_round":
                s100(round((bf + nf) * rf, 2)),

            "Python_float_separate_round":
                s100(
                    round(
                        round(bf * rf, 2)
                        + round(nf * rf, 2),
                        2
                    )
                ),

            "Python_float_rounded_hours":
                s100(
                    round(
                        round(bf + nf, 2) * rf,
                        2
                    )
                ),

            "Binary_product_decimal_half_up":
                money(
                    Decimal.from_float(
                        (bf + nf) * rf
                    ),
                    ROUND_HALF_UP
                ),

            "Binary_product_decimal_half_even":
                money(
                    Decimal.from_float(
                        (bf + nf) * rf
                    ),
                    ROUND_HALF_EVEN
                ),
        }

        for method, predicted in predictions.items():

            methods[method].append(
                actual - predicted
            )

        primary_difference = (
            actual
            - predictions["Decimal_total_half_up"]
        )

        if primary_difference != 0:

            primary_exception_count += 1

            matching_methods = sorted(
                method
                for method, predicted in predictions.items()
                if predicted == actual
            )

            pattern = (
                primary_difference,
                tuple(matching_methods)
            )

            exception_patterns[pattern] += 1

    control(
        "Historical half-up exceptions reproduced",
        14,
        primary_exception_count
    )

    for method, differences in methods.items():

        result = {
            "Method": method,
            "Records_Assessed": len(differences),
            "Exact_Matches": differences.count(0),
            "Different_Records": sum(
                value != 0
                for value in differences
            ),
            "Signed_Difference_S100": sum(differences),
            "Absolute_Difference_S100": sum(
                abs(value)
                for value in differences
            ),
            "Maximum_Absolute_Difference_S100": max(
                abs(value)
                for value in differences
            ),
            "All_Records_Reproduced":
                all(value == 0 for value in differences),
            "Historical_Algorithm_Confirmed": False,
        }

        ROUNDING_RESULTS.append(result)

        control(
            f"Rounding method coverage: {method}",
            2872,
            len(differences)
        )

    half_even = next(
        row
        for row in ROUNDING_RESULTS
        if row["Method"] == "Decimal_total_half_even"
    )

    control(
        "Historical half-even differences reproduced",
        58,
        half_even["Different_Records"]
    )

    for pattern, count in exception_patterns.items():

        difference, matching_methods = pattern

        ROUNDING_DIAGNOSTICS.append({
            "Half_Up_Difference_S100": difference,
            "Alternative_Matching_Methods":
                list(matching_methods),
            "Records": count,
        })

    control(
        "Primary rounding exception coverage",
        14,
        sum(
            row["Records"]
            for row in ROUNDING_DIAGNOSTICS
        )
    )

    matching_algorithms = [
        row["Method"]
        for row in ROUNDING_RESULTS
        if row["All_Records_Reproduced"]
    ]

    best = min(
        ROUNDING_RESULTS,
        key=lambda row: (
            row["Different_Records"],
            row["Absolute_Difference_S100"]
        )
    )

    resolution(
        "SRV-EX-02",
        "Recorded labor cost rounding differences",
        (
            "HISTORICAL_VALUES_REPRODUCED"
            if matching_algorithms
            else "PRESERVE_RECORDED_COST_WITH_VARIANCE"
        ),
        (
            f"Best candidate: {best['Method']}; "
            f"remaining differences: "
            f"{best['Different_Records']}; "
            f"complete matching candidates: "
            f"{matching_algorithms}."
        ),
        (
            "Matching numerical behavior does not prove "
            "the historical calculation algorithm or "
            "approved business rounding policy."
        )
    )

    log(
        f"Best rounding candidate: {best['Method']}"
    )

    log(
        f"Remaining differences: "
        f"{best['Different_Records']}"
    )


# =====================================================================
# 10. BILLING PERIOD AND STATUS EXCEPTIONS
# =====================================================================

def investigate_billing_coverage():

    phase("8. Billing period and status investigation")

    entries = DATA["ServiceTimeEntry"]
    billing = DATA["ServiceBillingLine"]

    engagements = INDEX["ServiceEngagement"]
    assignments = INDEX["ServiceEngagementAssignment"]

    periods = defaultdict(set)

    billed_groups = defaultdict(int)

    for row in billing:

        start = date_value(
            row["BillingPeriodStartDate"]
        )

        end = date_value(
            row["BillingPeriodEndDate"]
        )

        engagement = row["ServiceEngagementID"]

        periods[engagement].add((start, end))

        billed_groups[
            (engagement, start, end)
        ] += s100(row["BilledHours"])

    recorded_groups = defaultdict(int)

    unmatched = []
    ambiguous = []
    non_billed_status = []

    status_summary = defaultdict(Counter)

    for row in entries:

        engagement = row["ServiceEngagementID"]

        work = date_value(row["WorkDate"])

        matches = [
            (start, end)
            for start, end in periods.get(
                engagement, set()
            )
            if start <= work <= end
        ]

        b = s100(row["BillableHours"])
        n = s100(row["NonBillableHours"])

        status = str(row["BillingStatus"])

        status_summary[status]["Records"] += 1
        status_summary[status]["Billable_S100"] += b
        status_summary[status]["Nonbillable_S100"] += n

        if status.strip().casefold() != "billed":

            non_billed_status.append(row)

        if not matches:

            unmatched.append(row)

        elif len(matches) > 1:

            ambiguous.append(row)

        else:

            start, end = matches[0]

            recorded_groups[
                (engagement, start, end)
            ] += b

    control(
        "Historical unmatched billing entries",
        1,
        len(unmatched)
    )

    control(
        "Historical ambiguous billing entries",
        0,
        len(ambiguous)
    )

    unmatched_billable = sum(
        s100(row["BillableHours"])
        for row in unmatched
    )

    control(
        "Unmatched billable hours",
        0,
        unmatched_billable
    )

    control(
        "Historical non-billed status entries",
        3,
        len(non_billed_status)
    )

    keys = set(recorded_groups) | set(billed_groups)

    differences = sum(
        recorded_groups.get(key, 0)
        != billed_groups.get(key, 0)
        for key in keys
    )

    control(
        "Billing-period reconciliation differences",
        0,
        differences
    )

    control(
        "Billing-period reconciliation groups",
        439,
        len(keys)
    )

    unmatched_context = Counter()

    for row in unmatched:

        engagement = engagements[
            row["ServiceEngagementID"]
        ]

        assignment = assignments[
            row["ServiceEngagementAssignmentID"]
        ]

        pattern = (
            str(row["BillingStatus"]),
            str(engagement["Status"]),
            str(assignment["Status"]),
            s100(row["BillableHours"]) == 0,
            s100(row["NonBillableHours"]) > 0,
        )

        unmatched_context[pattern] += 1

    BILLING_RESULTS.append({
        "Assessment": "Billing-period coverage",
        "Entries_Assessed": len(entries),
        "Uniquely_Allocated_Entries":
            len(entries) - len(unmatched) - len(ambiguous),
        "Unmatched_Entries": len(unmatched),
        "Ambiguous_Entries": len(ambiguous),
        "Unmatched_Billable_Hours_S100":
            unmatched_billable,
        "Unmatched_Nonbillable_Hours_S100": sum(
            s100(row["NonBillableHours"])
            for row in unmatched
        ),
        "Billing_Period_Groups": len(keys),
        "Billing_Period_Differences": differences,
    })

    for pattern, count in unmatched_context.items():

        (
            billing_status,
            engagement_status,
            assignment_status,
            zero_billable,
            positive_nonbillable
        ) = pattern

        BILLING_RESULTS.append({
            "Assessment": "Unmatched entry context",
            "Billing_Status": billing_status,
            "Engagement_Status": engagement_status,
            "Assignment_Status": assignment_status,
            "Zero_Billable_Hours": zero_billable,
            "Positive_Nonbillable_Hours":
                positive_nonbillable,
            "Records": count,
        })

    for status, counts in status_summary.items():

        BILLING_RESULTS.append({
            "Assessment": "Billing status distribution",
            "Billing_Status": status,
            **dict(counts),
        })

    BILLING_RESULTS.append({
        "Assessment": "Non-billed status entries",
        "Records": len(non_billed_status),
        "Billable_Hours_S100": sum(
            s100(row["BillableHours"])
            for row in non_billed_status
        ),
        "Nonbillable_Hours_S100": sum(
            s100(row["NonBillableHours"])
            for row in non_billed_status
        ),
        "Business_Status_Mapping_Approved": False,
    })

    resolution(
        "SRV-EX-03",
        "Time entry outside observed billing periods",
        "NO_UNMATCHED_BILLABLE_HOURS",
        (
            "One unmatched entry contains zero billable "
            "hours. All 439 observed billing-period "
            "groups reconcile."
        ),
        (
            "This establishes numerical billing-hour "
            "coverage, not complete historical billing "
            "or approved lifecycle semantics."
        )
    )


# =====================================================================
# 11. EXISTING HR VIEW TRANSFORMATIONS
# =====================================================================

def investigate_hr_transformations(connection):

    phase("9. Existing HR numerical transformation review")

    specifications = {
        "vw_hr_service_assignment": (
            "ServiceEngagementAssignment",
            ["AssignedHours"]
        ),

        "vw_hr_service_labor": (
            "ServiceTimeEntry",
            ["BillableHours", "NonBillableHours"]
        ),
    }

    historical_inventory = read_json(
        PREVIOUS_ARCHIVE
        / "1049_service_existing_view_assessment.json"
    )

    historical_hashes = {
        row["View"]: row["Definition_SHA256"]
        for row in historical_inventory
    }

    total_direct_differences = 0
    total_scaled_differences = 0

    for view, specification in specifications.items():

        table, fields = specification

        sql = scalar(
            connection,
            """
            SELECT sql
            FROM sqlite_master
            WHERE type = 'view'
              AND name = ?
            """,
            (view,)
        )

        control(
            f"Existing SQL definition available: {view}",
            True,
            bool(sql)
        )

        digest = hashlib.sha256(
            sql.encode("utf-8")
        ).hexdigest().upper()

        control(
            f"Existing SQL definition fingerprint: {view}",
            historical_hashes[view],
            digest
        )

        SQL_DEFINITIONS.append({
            "View": view,
            "Definition_SHA256": digest,
            "SQL_Definition": sql,
            "Modified": False,
        })

        rows = [
            dict(row)
            for row in connection.execute(
                f"SELECT * FROM {qi(view)}"
            )
        ]

        source = INDEX[table]

        key = table + "ID"

        control(
            f"Existing view row count: {view}",
            len(source),
            len(rows)
        )

        control(
            f"Existing view unique grain: {view}",
            len(source),
            len({row[key] for row in rows})
        )

        control(
            f"Existing view source key coverage: {view}",
            True,
            {row[key] for row in rows} == set(source)
        )

        view_results = []

        for column in fields:

            direct_differences = 0
            scaled_differences = 0
            scale_1000_differences = 0
            null_differences = 0

            observed_types = Counter()

            for row in rows:

                actual = row[column]

                expected = source[row[key]][column]

                observed_types[
                    type(actual).__name__
                ] += 1

                direct_differences += int(
                    actual != expected
                )

                if actual is None or expected is None:

                    null_differences += int(
                        actual is not None
                        or expected is not None
                    )

                    scaled_differences += int(
                        actual is not None
                        or expected is not None
                    )

                    scale_1000_differences += int(
                        actual is not None
                        or expected is not None
                    )

                    continue

                scaled_differences += int(
                    dec(actual) != dec(expected) * 100
                )

                scale_1000_differences += int(
                    dec(actual) != dec(expected) * 1000
                )

            control(
                f"Historical direct differences: "
                f"{view}.{column}",
                EXPECTED_VIEW_DIFFERENCES[
                    (view, column)
                ],
                direct_differences
            )

            result = {
                "View": view,
                "Column": column,
                "Cells_Compared": len(rows),
                "Direct_Differences": direct_differences,
                "Scale_100_Differences": scaled_differences,
                "Scale_1000_Differences":
                    scale_1000_differences,
                "NULL_Differences": null_differences,
                "Observed_Python_Types":
                    dict(observed_types),
                "Scale_100_Observed_Match":
                    scaled_differences == 0,
                "Scale_1000_Observed_Match":
                    scale_1000_differences == 0,
                "Existing_View_Modified": False,
            }

            TRANSFORMATION_RESULTS.append(result)

            view_results.append(result)

            total_direct_differences += direct_differences
            total_scaled_differences += scaled_differences

            log(
                f"{view}.{column}: "
                f"direct={direct_differences}, "
                f"scale100={scaled_differences}, "
                f"scale1000={scale_1000_differences}"
            )

        supported = all(
            row["Scale_100_Observed_Match"]
            or row["Scale_1000_Observed_Match"]
            for row in view_results
        )

        resolution(
            (
                "SRV-EX-04"
                if view == "vw_hr_service_assignment"
                else "SRV-EX-05"
            ),
            f"Numerical discrepancies in {view}",
            (
                "OBSERVED_SCALING_EXPLAINS_DIFFERENCES"
                if supported
                else "UNRESOLVED_TRANSFORMATION"
            ),
            (
                "Compared every affected source value "
                "against direct, scale-100 and "
                "scale-1000 representations."
            ),
            (
                "SQL definitions are preserved for "
                "semantic review. Observed equivalence "
                "alone does not certify every derived "
                "column or its intended business unit."
            )
        )

    control(
        "Historical HR direct differences reproduced",
        6305,
        total_direct_differences
    )

    control(
        "HR numerical columns assessed",
        3,
        len(TRANSFORMATION_RESULTS)
    )

    log(
        "Total differences after scale-100 comparison: "
        f"{total_scaled_differences}"
    )


# =====================================================================
# 12. DEVELOPMENT REQUIREMENTS AND GOVERNANCE
# =====================================================================

def establish_governance():

    phase("10. Governance and SQL development requirements")

    control(
        "Historical exception categories investigated",
        5,
        len(RESOLUTIONS)
    )

    requirements = [
        "Preserve original assigned hours.",
        "Preserve actual billable and nonbillable hours.",
        "Calculate planned-to-actual variances separately.",
        "Do not classify all planned-to-actual differences as errors.",
        "Preserve original recorded labor costs.",
        "Do not silently recalculate historical labor costs.",
        "Use exact fixed-point monetary representations.",
        "Document numerical scales explicitly.",
        "Normalize HR hours before cross-department comparison.",
        "Preserve existing HR and Sales SQL definitions.",
        "Retain nonbillable time outside billing periods.",
        "Prevent duplicate allocation across billing periods.",
        "Distinguish recorded billing from recognized revenue.",
        "Distinguish diagnostic contribution from full profit.",
        "Do not label billable share as employee utilization.",
        "Restrict employee-level and customer-level outputs.",
        "Require independent evidence review before Script 49B.",
    ]

    for number, requirement in enumerate(
        requirements,
        start=1
    ):

        REQUIREMENTS.append({
            "Requirement_ID": f"SRV-EX-R{number:02d}",
            "Requirement": requirement,
            "Business_Approval": False,
        })

    rules = {
        "Read-only investigation": True,
        "Historical evidence authenticated": True,
        "Five exception categories investigated": True,
        "Original source records preserved": True,
        "Existing SQL definitions preserved": True,
        "Historical labor algorithm confirmed": False,
        "Business rounding policy approved": False,
        "Assigned hours semantics approved": False,
        "HR numerical business units approved": False,
        "Billing lifecycle mapping approved": False,
        "Currency confirmed": False,
        "Monetary unit confirmed": False,
        "Full service profitability certified": False,
        "General ledger reconciliation certified": False,
        "Employee utilization certified": False,
        "Historical completeness certified": False,
        "Employee-level records exported": False,
        "Customer-level records exported": False,
        "Operating system permissions verified": False,
        "Anonymization certified": False,
        "Business KPI certification completed": False,
        "Production database promoted": False,
        "Public release approved": False,
    }

    for rule, status in rules.items():

        GOVERNANCE.append({
            "Rule": rule,
            "Status": status,
        })


# =====================================================================
# 13. FINAL PRESERVATION
# =====================================================================

def verify_preservation():

    phase("11. Final database and evidence preservation")

    for path, before in DATABASE_BEFORE.items():

        after = (
            sha256(path)
            if path.is_file()
            else None
        )

        DATABASE_PRESERVATION.append({
            "Database": str(path),
            "Before_SHA256": before,
            "After_SHA256": after,
            "Unchanged": before == after,
        })

    for path, before in FILE_BEFORE.items():

        after = (
            sha256(path)
            if path.is_file()
            else None
        )

        FILE_PRESERVATION.append({
            "File": str(path),
            "Before_SHA256": before,
            "After_SHA256": after,
            "Unchanged": before == after,
        })

    control(
        "Changed protected databases",
        0,
        sum(
            not row["Unchanged"]
            for row in DATABASE_PRESERVATION
        )
    )

    control(
        "Changed protected evidence files",
        0,
        sum(
            not row["Unchanged"]
            for row in FILE_PRESERVATION
        )
    )

    if ASSESSMENT_COMPLETED:

        control(
            "Protected database coverage",
            10,
            len(DATABASE_PRESERVATION)
        )

        control(
            "Protected evidence coverage",
            41,
            len(FILE_PRESERVATION)
        )

        control(
            "Production schema unchanged",
            True,
            SCHEMA_BEFORE == SCHEMA_AFTER
        )

        for path in DATABASE_BEFORE:

            check_sidecars(path)


# =====================================================================
# 14. REPORT GENERATION
# =====================================================================

def generate_reports():

    phase("12. Exception investigation report generation")

    reports = {
        "1060_service_exception_evidence.json":
            EVIDENCE,

        "1061_service_assignment_hours_investigation.json":
            ASSIGNMENT_RESULTS,

        "1062_service_labor_rounding_comparison.json":
            ROUNDING_RESULTS,

        "1063_service_rounding_exception_patterns.json":
            ROUNDING_DIAGNOSTICS,

        "1064_service_billing_exception_investigation.json":
            BILLING_RESULTS,

        "1065_service_hr_transformation_validation.json":
            TRANSFORMATION_RESULTS,

        "1066_service_existing_hr_sql_definitions.json":
            SQL_DEFINITIONS,

        "1067_service_exception_dispositions.json":
            RESOLUTIONS,

        "1068_service_sql_development_requirements.json":
            REQUIREMENTS,

        "1069_service_exception_governance.json":
            GOVERNANCE,

        "1070_service_database_preservation.json":
            DATABASE_PRESERVATION,

        "1071_service_file_preservation.json":
            FILE_PRESERVATION,
    }

    for filename, data in reports.items():

        write_report(filename, data)

    log("Supporting investigation reports written.")

    write_report(
        "1072_service_exception_controls.json",
        CONTROLS
    )

    write_report(
        "1073_service_exception_events.json",
        EVENTS
    )


# =====================================================================
# 15. FINAL SUMMARY
# =====================================================================

def generate_summary():

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    databases_unchanged = (
        len(DATABASE_PRESERVATION) == 10
        and all(
            row["Unchanged"]
            for row in DATABASE_PRESERVATION
        )
    )

    files_unchanged = (
        len(FILE_PRESERVATION) == 41
        and all(
            row["Unchanged"]
            for row in FILE_PRESERVATION
        )
    )

    schema_unchanged = (
        SCHEMA_BEFORE is not None
        and SCHEMA_BEFORE == SCHEMA_AFTER
    )

    passed = (
        ERROR is None
        and ASSESSMENT_COMPLETED
        and failed == 0
        and databases_unchanged
        and files_unchanged
        and schema_unchanged
        and len(RESOLUTIONS) == 5
    )

    matching_rounding_methods = [
        row["Method"]
        for row in ROUNDING_RESULTS
        if row["All_Records_Reproduced"]
    ]

    supported_transformations = sum(
        row["Scale_100_Observed_Match"]
        or row["Scale_1000_Observed_Match"]
        for row in TRANSFORMATION_RESULTS
    )

    unresolved_transformations = sum(
        row["Disposition"]
        == "UNRESOLVED_TRANSFORMATION"
        for row in RESOLUTIONS
    )

    summary = {
        "Run_ID": RUN_ID,
        "Script": SCRIPT,
        "Version": VERSION,

        "Previous_Run_ID":
            PREVIOUS_SUMMARY.get("Run_ID"),

        "Previous_Summary_SHA256":
            PREVIOUS_SHA256,

        "Production_SHA256":
            PRODUCTION_SHA256,

        "Controls_Assessed": len(CONTROLS),
        "Controls_Passed": len(CONTROLS) - failed,
        "Controls_Failed": failed,

        "Historical_Evidence_Files":
            len(FILE_PRESERVATION),

        "Service_Source_Records":
            sum(len(rows) for rows in DATA.values()),

        "Exception_Categories_Investigated":
            len(RESOLUTIONS),

        "Assignments_Assessed":
            len(DATA.get(
                "ServiceEngagementAssignment", []
            )),

        "Labor_Records_Assessed":
            len(DATA.get("ServiceTimeEntry", [])),

        "Rounding_Methods_Tested":
            len(ROUNDING_RESULTS),

        "Fully_Matching_Rounding_Methods":
            matching_rounding_methods,

        "Historical_Rounding_Algorithm_Confirmed":
            False,

        "HR_Numerical_Columns_Assessed":
            len(TRANSFORMATION_RESULTS),

        "HR_Numerical_Columns_With_Supported_Scaling":
            supported_transformations,

        "HR_Direct_Differences_Reproduced":
            sum(
                row["Direct_Differences"]
                for row in TRANSFORMATION_RESULTS
            ),

        "HR_Transformation_Categories_Unresolved":
            unresolved_transformations,

        "Governance_Rules": len(GOVERNANCE),

        "Protected_Databases":
            len(DATABASE_PRESERVATION),

        "All_Databases_Unchanged":
            databases_unchanged,

        "All_Protected_Files_Unchanged":
            files_unchanged,

        "Database_Schema_Unchanged":
            schema_unchanged,

        "Source_Data_Modifications": 0,
        "SQL_Views_Created": 0,
        "SQL_Views_Modified": 0,
        "New_Foreign_Keys": 0,

        "Employee_Level_Records_Exported": 0,
        "Customer_Level_Records_Exported": 0,

        "Currency_Confirmed": False,
        "Monetary_Unit_Confirmed": False,
        "Business_Rounding_Policy_Approved": False,
        "Service_Profitability_Certified": False,
        "Business_KPIs_Certified": 0,
        "Business_Approval_Completed": False,
        "Public_Release_Approved": False,

        "Exception_Investigation_Passed": passed,

        "Ready_For_Independent_Evidence_Review":
            passed,

        "Additional_Transformation_Review_Required":
            unresolved_transformations > 0,

        "Ready_For_Script_49B": False,

        "Production_Database_Promoted": False,

        "Execution_Error": ERROR,
        "Execution_Time_Seconds": elapsed(),

        "Archive": str(ARCHIVE),

        "Report_SHA256": dict(REPORT_HASHES),
    }

    path = (
        ARCHIVE
        / "1074_service_exception_resolution_summary.json"
    )

    with path.open(
        "w", encoding="utf-8"
    ) as handle:

        json.dump(
            summary,
            handle,
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        )

        handle.write("\n")

    print("\n" + "=" * 75)

    print(
        "SERVICE MANAGEMENT EXCEPTION "
        "INVESTIGATION COMPLETION"
    )

    print("=" * 75)

    for key, value in summary.items():

        if key != "Report_SHA256":
            print(f"{key}: {value}")

    print("\nEXCEPTION DISPOSITIONS")

    for row in RESOLUTIONS:

        print(
            f"{row['Exception_ID']}: "
            f"{row['Disposition']}"
        )

    print("\nFINAL SUMMARY")

    print(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False
        )
    )

    print(
        "\nSummary SHA256:",
        sha256(path)
    )

    print("=" * 75)

    return passed


# =====================================================================
# 16. MAIN EXECUTION
# =====================================================================

def main():

    global ERROR
    global SCHEMA_AFTER
    global ASSESSMENT_COMPLETED

    connection = None
    passed = False

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False
    )

    try:

        preflight()

        authenticate_previous_run()

        protect_previous_evidence()

        protect_databases()

        connection = connect_readonly()

        connection.execute("BEGIN")

        load_sources(connection)

        investigate_assignment_hours()

        investigate_rounding()

        investigate_billing_coverage()

        investigate_hr_transformations(connection)

        establish_governance()

        SCHEMA_AFTER = schema_snapshot(connection)

        connection.rollback()
        connection.close()

        connection = None

        ASSESSMENT_COMPLETED = True

    except Exception as exception:

        ERROR = (
            f"{type(exception).__name__}: "
            f"{exception}"
        )

        log(ERROR)

        with (
            ARCHIVE / "execution_error.txt"
        ).open("w", encoding="utf-8") as handle:

            handle.write(traceback.format_exc())

    finally:

        if connection is not None:

            try:

                SCHEMA_AFTER = schema_snapshot(
                    connection
                )

                connection.rollback()

            except Exception as exception:

                message = (
                    "Connection cleanup error: "
                    + str(exception)
                )

                ERROR = (
                    f"{ERROR}; {message}"
                    if ERROR else message
                )

                log(message)

            finally:

                connection.close()

        try:

            verify_preservation()

        except Exception as exception:

            message = (
                f"{type(exception).__name__}: "
                f"{exception}"
            )

            ERROR = (
                f"{ERROR}; {message}"
                if ERROR else message
            )

            log(message)

        try:

            generate_reports()

            passed = generate_summary()

        finally:

            if LOCK_ACQUIRED:

                LOCK.unlink(missing_ok=True)

    if not passed:

        raise SystemExit(1)


if __name__ == "__main__":

    main()
