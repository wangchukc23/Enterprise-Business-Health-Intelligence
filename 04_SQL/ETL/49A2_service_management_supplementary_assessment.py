
"""
========================================================================
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
========================================================================
Script: 49A2_service_management_supplementary_assessment.py
Version: 1.0
Department: Service Management
Stage: Supplementary Source and Business Logic Assessment

Read-only assessment.
No source modifications.
No SQL view creation.
No employee-level or customer-level record exports.
No business KPI certification.

Dependencies: Python standard library.
========================================================================
"""

from pathlib import Path
from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP, ROUND_HALF_EVEN
from collections import Counter, defaultdict
import hashlib
import sqlite3
import json
import csv
import time
import os
import traceback


# ======================================================================
# 1. CONFIGURATION
# ======================================================================

SCRIPT = "49A2"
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

PREVIOUS_RUN = "20261213_124040_748216"

PREVIOUS_ARCHIVE = (
    BACKUPS
    / "Service_Management_Source_Assessment_Runs"
    / PREVIOUS_RUN
)

PREVIOUS_SUMMARY = (
    PREVIOUS_ARCHIVE
    / "1041_service_source_assessment_summary.json"
)

PREVIOUS_SHA256 = (
    "DB54800B4D77B9C37EC16E5A968AA846"
    "801A9192EB5A8BF5427CE452EF74CF5E"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    BACKUPS
    / "Service_Management_Supplementary_Assessment_Runs"
    / RUN_ID
)

LOCK = BACKUPS / "49A2_service_assessment.lock"

EXPECTED_ROWS = {
    "ServiceEngagement": 239,
    "ServiceEngagementAssignment": 561,
    "ServiceTimeEntry": 2872,
    "ServiceBillingLine": 439,
}

EXPECTED_COLUMNS = {
    "ServiceEngagement": 12,
    "ServiceEngagementAssignment": 6,
    "ServiceTimeEntry": 12,
    "ServiceBillingLine": 9,
}

NUMERICAL_FIELDS = {
    "ServiceEngagement": {
        "PlannedHours": "HOURS",
        "HourlyRate": "BILLING_RATE",
    },
    "ServiceEngagementAssignment": {
        "AssignedHours": "HOURS",
    },
    "ServiceTimeEntry": {
        "BillableHours": "HOURS",
        "NonBillableHours": "HOURS",
        "CostRateUsed": "LABOR_COST_RATE",
        "ExtendedCost": "RECORDED_LABOR_COST",
    },
    "ServiceBillingLine": {
        "BilledHours": "HOURS",
        "HourlyRate": "BILLING_RATE",
        "LineAmount": "RECORDED_BILLING",
    },
}

EXPECTED_VIEWS = {
    "vw_hr_service_assignment": (
        "ServiceEngagementAssignment",
        561, 6
    ),
    "vw_hr_service_labor": (
        "ServiceTimeEntry",
        2872, 9
    ),
    "vw_sales_service_billing": (
        "ServiceBillingLine",
        439, 17
    ),
    "vw_sales_service_engagement_summary": (
        "ServiceEngagement",
        239, 24
    ),
    "vw_sales_service_time": (
        "ServiceTimeEntry",
        2872, 21
    ),
}

REQUIRED_SCHEMA = {
    "ServiceEngagement": {
        "ServiceEngagementID",
        "CustomerID",
        "SalesOrderID",
        "SalesOrderLineID",
        "ItemID",
        "LeadEmployeeID",
        "StartDate",
        "EndDate",
        "PlannedHours",
        "HourlyRate",
        "Status",
    },
    "ServiceEngagementAssignment": {
        "ServiceEngagementAssignmentID",
        "ServiceEngagementID",
        "EmployeeID",
        "AssignedRole",
        "AssignedHours",
        "Status",
    },
    "ServiceTimeEntry": {
        "ServiceTimeEntryID",
        "ServiceEngagementID",
        "ServiceEngagementAssignmentID",
        "EmployeeID",
        "WorkDate",
        "BillableHours",
        "NonBillableHours",
        "CostRateUsed",
        "ExtendedCost",
        "ApprovedByEmployeeID",
        "ApprovedDate",
        "BillingStatus",
    },
    "ServiceBillingLine": {
        "ServiceBillingLineID",
        "ServiceEngagementID",
        "SalesInvoiceLineID",
        "BillingPeriodStartDate",
        "BillingPeriodEndDate",
        "BilledHours",
        "HourlyRate",
        "LineAmount",
        "Status",
    },
}


# ======================================================================
# 2. EXECUTION REGISTRIES
# ======================================================================

START = time.perf_counter()
PHASE = "Initialization"

CONTROLS = []
EVENTS = []
EVIDENCE = []
NUMERICAL = []
RECONCILIATIONS = []
FORMULAS = []
RELATIONSHIPS = []
TEMPORAL = []
CATEGORIES = []
VIEW_RESULTS = []
VIEW_COLUMN_RESULTS = []
FEASIBILITY = []
GOVERNANCE = []
FINDINGS = []

DATABASE_BEFORE = {}
FILES_BEFORE = {}

DATABASE_PRESERVATION = []
FILE_PRESERVATION = []

REPORT_HASHES = {}

DATA = {}
INDEX = {}

ERROR = None
LOCK_ACQUIRED = False
ASSESSMENT_COMPLETED = False

SCHEMA_BEFORE = None
SCHEMA_AFTER = None


# ======================================================================
# 3. GENERAL UTILITIES
# ======================================================================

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


def qi(name):
    return '"' + str(name).replace('"', '""') + '"'


def read_json(path):

    with path.open(
        "r", encoding="utf-8-sig"
    ) as handle:
        return json.load(handle)


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as handle:
        return list(csv.DictReader(handle))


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


def stable(value):

    if isinstance(value, set):
        return sorted(value)

    return value


def control(name, expected, actual):

    expected = stable(expected)
    actual = stable(actual)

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


def finding(
    category,
    description,
    affected,
    severity="REVIEW"
):

    FINDINGS.append({
        "Category": category,
        "Description": description,
        "Affected_Count": affected,
        "Severity": severity,
        "Resolved": False,
        "Source_Modified": False,
    })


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

    FILES_BEFORE[path] = actual

    EVIDENCE.append({
        "File": str(path),
        "SHA256": actual,
        "Verified": True,
    })


def decimal_value(value):

    if value is None:
        raise ValueError("Unexpected NULL numerical value")

    number = Decimal(str(value).strip())

    if not number.is_finite():
        raise ValueError("Non-finite numerical value")

    return number


def scaled(value):

    number = decimal_value(value) * 100

    if number != number.to_integral_value():
        raise ValueError("Non-exact scale-100 value")

    return int(number)


def decimal_text(integer):

    return format(
        Decimal(integer) / Decimal(100),
        ".2f"
    )


def temporal_value(value):

    text = str(value).strip()

    try:
        return date.fromisoformat(text)

    except ValueError:

        return datetime.fromisoformat(
            text.replace("Z", "+00:00")
        ).date()


def scalar(connection, sql, parameters=()):

    return connection.execute(
        sql, parameters
    ).fetchone()[0]


def columns(connection, table):

    return [
        row["name"]
        for row in connection.execute(
            f"PRAGMA table_info({qi(table)})"
        )
    ]


def schema_snapshot(connection):

    return [
        tuple(row)
        for row in connection.execute("""
            SELECT type, name, tbl_name, sql
            FROM sqlite_master
            ORDER BY type, name
        """)
    ]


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


# ======================================================================
# 4. PREFLIGHT
# ======================================================================

def preflight():

    global LOCK_ACQUIRED

    phase("1. Execution protection and preflight")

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
        descriptor, "w", encoding="utf-8"
    ) as handle:

        json.dump({
            "Run_ID": RUN_ID,
            "PID": os.getpid(),
        }, handle)


# ======================================================================
# 5. HISTORICAL EVIDENCE AUTHENTICATION
# ======================================================================

def authenticate_history():

    phase("2. Script 49A evidence authentication")

    authenticate(
        PREVIOUS_SUMMARY,
        PREVIOUS_SHA256
    )

    summary = read_json(PREVIOUS_SUMMARY)

    expected = {
        "Run_ID": PREVIOUS_RUN,
        "Script": "49A",
        "Version": "1.0",
        "Production_SHA256": PRODUCTION_SHA256,
        "Controls_Assessed": 310,
        "Controls_Passed": 310,
        "Controls_Failed": 0,
        "Dedicated_Service_Tables": 4,
        "Dedicated_Service_Records": 4111,
        "Service_Columns_Profiled": 39,
        "Technically_Valid_Key_Candidates": 4,
        "Relationship_Candidates_Assessed": 11,
        "Complete_Observed_Relationship_Matches": 11,
        "Numerical_Candidate_Fields": 10,
        "Numerical_Candidate_Positions": 13844,
        "Invalid_Numerical_Candidate_Values": 0,
        "Data_Quality_Findings": 0,
        "Protected_Databases": 10,
        "All_Databases_Unchanged": True,
        "All_Protected_Files_Unchanged": True,
        "Database_Schema_Unchanged": True,
        "Payroll_Certificate_Authenticated": True,
        "Payroll_Certification_Manifest_Authenticated": True,
        "Service_Source_Assessment_Passed": True,
        "Ready_For_Script_49A2": True,
        "Execution_Error": None,
    }

    for key, value in expected.items():

        control(
            f"Historical summary: {key}",
            value,
            summary.get(key)
        )

    registry = summary["Report_SHA256"]

    control(
        "Registered supporting reports",
        18,
        len(registry)
    )

    for filename, digest in registry.items():

        control(
            f"Safe filename: {filename}",
            filename,
            Path(filename).name
        )

        authenticate(
            PREVIOUS_ARCHIVE / filename,
            digest
        )

    empty_findings = (
        PREVIOUS_ARCHIVE
        / "1034_service_data_quality_findings.csv"
    )

    control(
        "Historical empty findings report size",
        0,
        empty_findings.stat().st_size
    )

    previous_controls = read_json(
        PREVIOUS_ARCHIVE
        / "1039_service_assessment_controls.json"
    )

    control(
        "Historical control count",
        310,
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
        "Historical control value discrepancies",
        0,
        sum(
            row["Expected"] != row["Actual"]
            for row in previous_controls
        )
    )

    for filename, reference in [
        (
            "controls.jsonl",
            "1039_service_assessment_controls.json"
        ),
        (
            "events.jsonl",
            "1040_service_assessment_events.json"
        ),
    ]:

        path = PREVIOUS_ARCHIVE / filename

        with path.open(
            "r", encoding="utf-8-sig"
        ) as handle:

            rows = [
                json.loads(line)
                for line in handle
                if line.strip()
            ]

        control(
            f"Historical log consistency: {filename}",
            True,
            rows == read_json(
                PREVIOUS_ARCHIVE / reference
            )
        )

        FILES_BEFORE[path] = sha256(path)

    log("All 18 registered supporting reports authenticated.")


# ======================================================================
# 6. DATABASE PROTECTION
# ======================================================================

def check_sidecars(path):

    for suffix in ("-journal", "-wal", "-shm"):

        control(
            f"Inactive sidecar: {path.name}{suffix}",
            False,
            Path(str(path) + suffix).exists()
        )


def protect_databases():

    phase("3. Protected database authentication")

    registry = read_csv(
        PREVIOUS_ARCHIVE
        / "1037_service_database_preservation.csv"
    )

    control(
        "Protected database registry size",
        10,
        len(registry)
    )

    control(
        "Unique protected database paths",
        10,
        len({
            str(Path(row["Database"]).resolve())
            for row in registry
        })
    )

    for row in registry:

        path = Path(row["Database"]).resolve()

        control(
            f"Database inside project: {path.name}",
            True,
            path.is_relative_to(ROOT.resolve())
        )

        control(
            f"Historical preservation: {path.name}",
            row["Before_SHA256"],
            row["After_SHA256"]
        )

        check_sidecars(path)

        actual = sha256(path)

        DATABASE_BEFORE[path] = actual

        control(
            f"Database SHA256: {path.name}",
            row["After_SHA256"],
            actual
        )

        log(f"Protected database: {path.name}")

    control(
        "Production registered",
        True,
        PRODUCTION.resolve() in DATABASE_BEFORE
    )

    control(
        "Production baseline fingerprint",
        PRODUCTION_SHA256,
        DATABASE_BEFORE[PRODUCTION.resolve()]
    )


# ======================================================================
# 7. SOURCE SCHEMA AND DATA LOADING
# ======================================================================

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

    phase("4. Source schema and baseline verification")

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

    total = sum(
        scalar(
            connection,
            f"SELECT COUNT(*) FROM {qi(table)}"
        )
        for table in tables
    )

    control(
        "Enterprise source and audit records",
        2270350,
        total
    )

    historical_columns = read_csv(
        PREVIOUS_ARCHIVE
        / "1026_service_column_profile.csv"
    )

    for table, expected in EXPECTED_ROWS.items():

        actual_columns = columns(
            connection, table
        )

        registered_columns = [
            row["Column"]
            for row in historical_columns
            if row["Table"] == table
        ]

        control(
            f"Historical column registry: {table}",
            registered_columns,
            actual_columns
        )

        control(
            f"Column count: {table}",
            EXPECTED_COLUMNS[table],
            len(actual_columns)
        )

        control(
            f"Required schema: {table}",
            True,
            REQUIRED_SCHEMA[table].issubset(
                set(actual_columns)
            )
        )

        rows = [
            dict(row)
            for row in connection.execute(
                f"SELECT * FROM {qi(table)}"
            )
        ]

        control(
            f"Source records: {table}",
            expected,
            len(rows)
        )

        key = table + "ID"

        control(
            f"Source key completeness: {table}",
            0,
            sum(
                row[key] is None
                or not str(row[key]).strip()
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

        log(f"Loaded internally: {table}; {len(rows)} rows")

    control(
        "Total service source records",
        4111,
        sum(len(rows) for rows in DATA.values())
    )


# ======================================================================
# 8. EXACT NUMERICAL PRECISION
# ======================================================================

def assess_numerical_precision():

    phase("5. Exact numerical precision assessment")

    historical = read_csv(
        PREVIOUS_ARCHIVE
        / "1029_service_numerical_assessment.csv"
    )

    historical_lookup = {
        (row["Table"], row["Column"]): row
        for row in historical
    }

    for table, fields in NUMERICAL_FIELDS.items():

        for column, role in fields.items():

            values = [
                scaled(row[column])
                for row in DATA[table]
            ]

            absolute_sum = sum(
                abs(value)
                for value in values
            )

            control(
                f"Numerical positions: {table}.{column}",
                int(
                    historical_lookup[
                        (table, column)
                    ]["Positions"]
                ),
                len(values)
            )

            control(
                f"Exact scale-100 absolute sum: "
                f"{table}.{column}",
                int(
                    historical_lookup[
                        (table, column)
                    ]["Scale_100_Absolute_Integer_Sum"]
                ),
                absolute_sum
            )

            control(
                f"Scale-100 integer safety: {table}.{column}",
                True,
                absolute_sum <= 2**63 - 1
            )

            NUMERICAL.append({
                "Table": table,
                "Column": column,
                "Corrected_Role": role,
                "Scale": 100,
                "Positions": len(values),
                "NULLs": 0,
                "Non_Exact_Values": 0,
                "Negative_Values": sum(
                    value < 0 for value in values
                ),
                "Zero_Values": values.count(0),
                "Minimum_S100": min(values),
                "Maximum_S100": max(values),
                "Signed_Sum_S100": sum(values),
                "Absolute_Sum_S100": absolute_sum,
                "Observed_Precision_Validated": True,
                "Business_Unit_Approved": False,
            })

    control(
        "Numerical field coverage",
        10,
        len(NUMERICAL)
    )

    control(
        "Numerical position coverage",
        13844,
        sum(row["Positions"] for row in NUMERICAL)
    )

    log("All ten numerical fields validated at scale 100.")


# ======================================================================
# 9. STATUS AND CATEGORY ASSESSMENT
# ======================================================================

def assess_categories():

    phase("6. Lifecycle and category assessment")

    fields = {
        "ServiceEngagement": ["Status"],
        "ServiceEngagementAssignment": [
            "Status", "AssignedRole"
        ],
        "ServiceTimeEntry": ["BillingStatus"],
        "ServiceBillingLine": ["Status"],
    }

    for table, names in fields.items():

        for column in names:

            counts = Counter(
                str(row[column])
                for row in DATA[table]
            )

            control(
                f"Category coverage: {table}.{column}",
                len(DATA[table]),
                sum(counts.values())
            )

            for category, count in sorted(counts.items()):

                CATEGORIES.append({
                    "Table": table,
                    "Column": column,
                    "Observed_Category": category,
                    "Records": count,
                    "Business_Mapping_Approved": False,
                })

    log("Observed status and role categories profiled.")


# ======================================================================
# 10. AGGREGATE RECONCILIATION UTILITIES
# ======================================================================

def compare_groups(name, expected, actual):

    keys = set(expected) | set(actual)

    differences = [
        actual.get(key, 0) - expected.get(key, 0)
        for key in keys
    ]

    expected_total = sum(expected.values())
    actual_total = sum(actual.values())

    mismatches = sum(
        difference != 0
        for difference in differences
    )

    RECONCILIATIONS.append({
        "Reconciliation": name,
        "Groups_Assessed": len(keys),
        "Matching_Groups": len(keys) - mismatches,
        "Different_Groups": mismatches,
        "Expected_Total_S100": expected_total,
        "Actual_Total_S100": actual_total,
        "Signed_Difference_S100": sum(differences),
        "Absolute_Difference_S100": sum(
            abs(value) for value in differences
        ),
        "Maximum_Absolute_Difference_S100": max(
            (abs(value) for value in differences),
            default=0
        ),
        "Business_Reconciliation_Certified": False,
    })

    control(
        f"Reconciliation difference accounting: {name}",
        actual_total - expected_total,
        sum(differences)
    )

    if mismatches:

        finding(
            "Reconciliation exception",
            name,
            mismatches,
            "HIGH"
        )


def grouped_sum(rows, key, value):

    result = defaultdict(int)

    for row in rows:

        result[row[key]] += scaled(row[value])

    return dict(result)


# ======================================================================
# 11. ENGAGEMENT HOURS RECONCILIATION
# ======================================================================

def reconcile_engagement_hours():

    phase("7. Engagement hours reconciliation")

    engagement = DATA["ServiceEngagement"]
    assignment = DATA["ServiceEngagementAssignment"]
    entries = DATA["ServiceTimeEntry"]
    billing = DATA["ServiceBillingLine"]

    planned = grouped_sum(
        engagement,
        "ServiceEngagementID",
        "PlannedHours"
    )

    assigned = grouped_sum(
        assignment,
        "ServiceEngagementID",
        "AssignedHours"
    )

    billable = grouped_sum(
        entries,
        "ServiceEngagementID",
        "BillableHours"
    )

    billed = grouped_sum(
        billing,
        "ServiceEngagementID",
        "BilledHours"
    )

    compare_groups(
        "Planned versus assigned hours by engagement",
        planned,
        assigned
    )

    compare_groups(
        "Recorded billable versus billed hours by engagement",
        billable,
        billed
    )

    control(
        "Historical planned hours total",
        1964454,
        sum(planned.values())
    )

    control(
        "Historical assigned hours total",
        1964454,
        sum(assigned.values())
    )

    control(
        "Historical billable hours total",
        1962749,
        sum(billable.values())
    )

    control(
        "Historical billed hours total",
        1962749,
        sum(billed.values())
    )

    assigned_by_assignment = grouped_sum(
        assignment,
        "ServiceEngagementAssignmentID",
        "AssignedHours"
    )

    recorded_by_assignment = defaultdict(int)

    for row in entries:

        recorded_by_assignment[
            row["ServiceEngagementAssignmentID"]
        ] += (
            scaled(row["BillableHours"])
            + scaled(row["NonBillableHours"])
        )

    compare_groups(
        "Assigned versus recorded total hours by assignment",
        assigned_by_assignment,
        dict(recorded_by_assignment)
    )

    log("Engagement and assignment hour comparisons completed.")


# ======================================================================
# 12. ASSIGNMENT AND EMPLOYEE CONSISTENCY
# ======================================================================

def relationship_result(name, assessed, mismatches):

    RELATIONSHIPS.append({
        "Assessment": name,
        "Records_Assessed": assessed,
        "Matching_Records": assessed - mismatches,
        "Different_Records": mismatches,
        "Business_Relationship_Approved": False,
    })

    control(
        f"Relationship accounting: {name}",
        True,
        0 <= mismatches <= assessed
    )

    if mismatches:

        finding(
            "Relationship exception",
            name,
            mismatches,
            "HIGH"
        )


def assess_assignment_consistency(connection):

    phase("8. Assignment and employee consistency")

    assignments = INDEX[
        "ServiceEngagementAssignment"
    ]

    engagements = INDEX["ServiceEngagement"]

    entries = DATA["ServiceTimeEntry"]

    missing = 0
    employee_mismatch = 0
    engagement_mismatch = 0
    matched = 0

    for row in entries:

        assignment = assignments.get(
            row["ServiceEngagementAssignmentID"]
        )

        if assignment is None:

            missing += 1
            continue

        matched += 1

        employee_mismatch += int(
            row["EmployeeID"]
            != assignment["EmployeeID"]
        )

        engagement_mismatch += int(
            row["ServiceEngagementID"]
            != assignment["ServiceEngagementID"]
        )

    relationship_result(
        "Time entry assignment reference",
        len(entries),
        missing
    )

    relationship_result(
        "Time entry employee agrees with assignment",
        matched,
        employee_mismatch
    )

    relationship_result(
        "Time entry engagement agrees with assignment",
        matched,
        engagement_mismatch
    )

    employees = {
        row[0]
        for row in connection.execute(
            "SELECT EmployeeID FROM Employee"
        )
    }

    relationship_result(
        "Lead employee exists",
        len(engagements),
        sum(
            row["LeadEmployeeID"] not in employees
            for row in engagements.values()
        )
    )

    relationship_result(
        "Approving employee exists",
        len(entries),
        sum(
            row["ApprovedByEmployeeID"] not in employees
            for row in entries
        )
    )

    assigned_pairs = {
        (
            row["ServiceEngagementID"],
            row["EmployeeID"]
        )
        for row in assignments.values()
    }

    relationship_result(
        "Lead employee has engagement assignment",
        len(engagements),
        sum(
            (
                row["ServiceEngagementID"],
                row["LeadEmployeeID"]
            ) not in assigned_pairs
            for row in engagements.values()
        )
    )


# ======================================================================
# 13. BILLING AND LABOR COST FORMULAS
# ======================================================================

def assess_formula(name, records):

    modes = {
        "ROUND_HALF_UP": ROUND_HALF_UP,
        "ROUND_HALF_EVEN": ROUND_HALF_EVEN,
    }

    records = list(records)

    for mode_name, mode in modes.items():

        differences = []
        ties = 0

        for exact_product, recorded in records:

            expected = exact_product.quantize(
                Decimal("0.01"),
                rounding=mode
            )

            difference = scaled(recorded - expected)

            differences.append(difference)

            scaled_product = exact_product * 100

            if abs(
                scaled_product
                - scaled_product.to_integral_value(
                    rounding="ROUND_DOWN"
                )
            ) == Decimal("0.5"):

                ties += 1

        mismatches = sum(
            value != 0 for value in differences
        )

        FORMULAS.append({
            "Formula": name,
            "Rounding_Mode": mode_name,
            "Records_Assessed": len(records),
            "Exact_Matches": len(records) - mismatches,
            "Different_Records": mismatches,
            "Half_Cent_Ties": ties,
            "Signed_Difference_S100": sum(differences),
            "Absolute_Difference_S100": sum(
                abs(value) for value in differences
            ),
            "Maximum_Absolute_Difference_S100": max(
                (abs(value) for value in differences),
                default=0
            ),
            "Observed_Formula_Matches_All":
                mismatches == 0,
            "Business_Rounding_Policy_Approved": False,
        })

        control(
            f"Formula coverage: {name}; {mode_name}",
            len(records),
            len(differences)
        )

    if not any(
        row["Observed_Formula_Matches_All"]
        for row in FORMULAS
        if row["Formula"] == name
    ):

        finding(
            "Formula exception",
            name + " does not fully match tested rounding modes.",
            min(
                row["Different_Records"]
                for row in FORMULAS
                if row["Formula"] == name
            ),
            "HIGH"
        )


def assess_formulas():

    phase("9. Billing and labor cost identities")

    billing = DATA["ServiceBillingLine"]
    entries = DATA["ServiceTimeEntry"]

    assess_formula(
        "BilledHours x HourlyRate = LineAmount",
        [
            (
                decimal_value(row["BilledHours"])
                * decimal_value(row["HourlyRate"]),
                decimal_value(row["LineAmount"])
            )
            for row in billing
        ]
    )

    assess_formula(
        "Total recorded hours x CostRateUsed = ExtendedCost",
        [
            (
                (
                    decimal_value(row["BillableHours"])
                    + decimal_value(row["NonBillableHours"])
                )
                * decimal_value(row["CostRateUsed"]),
                decimal_value(row["ExtendedCost"])
            )
            for row in entries
        ]
    )

    log("Billing and labor formulas tested under two rounding modes.")


# ======================================================================
# 14. BILLING PERIOD RECONCILIATION
# ======================================================================

def reconcile_billing_periods():

    phase("10. Billing-period reconciliation")

    billing_groups = defaultdict(int)
    periods_by_engagement = defaultdict(set)

    for row in DATA["ServiceBillingLine"]:

        start = temporal_value(
            row["BillingPeriodStartDate"]
        )

        end = temporal_value(
            row["BillingPeriodEndDate"]
        )

        key = (
            row["ServiceEngagementID"],
            start,
            end
        )

        billing_groups[key] += scaled(
            row["BilledHours"]
        )

        periods_by_engagement[
            row["ServiceEngagementID"]
        ].add((start, end))

    recorded_groups = defaultdict(int)

    unmatched_entries = 0
    ambiguous_entries = 0
    unmatched_hours = 0
    ambiguous_hours = 0
    allocated_hours = 0
    allocated_entries = 0

    for row in DATA["ServiceTimeEntry"]:

        work_date = temporal_value(
            row["WorkDate"]
        )

        engagement = row["ServiceEngagementID"]

        hours = scaled(row["BillableHours"])

        candidates = [
            (start, end)
            for start, end in periods_by_engagement.get(
                engagement, set()
            )
            if start <= work_date <= end
        ]

        if len(candidates) == 0:

            unmatched_entries += 1
            unmatched_hours += hours

        elif len(candidates) > 1:

            ambiguous_entries += 1
            ambiguous_hours += hours

        else:

            start, end = candidates[0]

            recorded_groups[
                (engagement, start, end)
            ] += hours

            allocated_entries += 1
            allocated_hours += hours

    control(
        "Billing period allocation row accounting",
        len(DATA["ServiceTimeEntry"]),
        allocated_entries
        + unmatched_entries
        + ambiguous_entries
    )

    control(
        "Billing period allocation hour accounting",
        sum(
            scaled(row["BillableHours"])
            for row in DATA["ServiceTimeEntry"]
        ),
        allocated_hours
        + unmatched_hours
        + ambiguous_hours
    )

    compare_groups(
        "Uniquely allocated billable hours versus billed hours "
        "by engagement and billing period",
        dict(recorded_groups),
        dict(billing_groups)
    )

    RELATIONSHIPS.append({
        "Assessment": "Billing period allocation",
        "Records_Assessed": len(DATA["ServiceTimeEntry"]),
        "Uniquely_Allocated_Entries": allocated_entries,
        "Unmatched_Entries": unmatched_entries,
        "Ambiguous_Entries": ambiguous_entries,
        "Allocated_Hours_S100": allocated_hours,
        "Unmatched_Hours_S100": unmatched_hours,
        "Ambiguous_Hours_S100": ambiguous_hours,
        "Business_Relationship_Approved": False,
    })

    if unmatched_entries:

        finding(
            "Billing period coverage",
            "Time entries outside all observed billing periods",
            unmatched_entries
        )

    if ambiguous_entries:

        finding(
            "Billing period ambiguity",
            "Time entries match multiple distinct billing periods",
            ambiguous_entries,
            "HIGH"
        )

    log("Billing-period allocation completed without double counting.")


# ======================================================================
# 15. TEMPORAL CONSISTENCY
# ======================================================================

def temporal_result(name, assessed, exceptions):

    TEMPORAL.append({
        "Assessment": name,
        "Records_Assessed": assessed,
        "Consistent_Records": assessed - exceptions,
        "Exception_Records": exceptions,
        "Business_Date_Semantics_Approved": False,
    })

    control(
        f"Temporal accounting: {name}",
        True,
        0 <= exceptions <= assessed
    )

    if exceptions:

        finding(
            "Temporal exception",
            name,
            exceptions
        )


def assess_temporal_consistency():

    phase("11. Chronological consistency")

    engagements = INDEX["ServiceEngagement"]
    entries = DATA["ServiceTimeEntry"]
    billing = DATA["ServiceBillingLine"]

    temporal_result(
        "Engagement start date precedes or equals end date",
        len(engagements),
        sum(
            temporal_value(row["StartDate"])
            > temporal_value(row["EndDate"])
            for row in engagements.values()
        )
    )

    temporal_result(
        "Approval date is not before work date",
        len(entries),
        sum(
            temporal_value(row["ApprovedDate"])
            < temporal_value(row["WorkDate"])
            for row in entries
        )
    )

    temporal_result(
        "Billing period start precedes or equals end",
        len(billing),
        sum(
            temporal_value(row["BillingPeriodStartDate"])
            > temporal_value(row["BillingPeriodEndDate"])
            for row in billing
        )
    )

    work_outside = 0
    billing_outside = 0
    work_assessed = 0
    billing_assessed = 0

    for row in entries:

        parent = engagements.get(
            row["ServiceEngagementID"]
        )

        if parent is None:
            continue

        work_assessed += 1

        work = temporal_value(row["WorkDate"])

        work_outside += int(
            not (
                temporal_value(parent["StartDate"])
                <= work
                <= temporal_value(parent["EndDate"])
            )
        )

    for row in billing:

        parent = engagements.get(
            row["ServiceEngagementID"]
        )

        if parent is None:
            continue

        billing_assessed += 1

        billing_outside += int(
            temporal_value(row["BillingPeriodStartDate"])
            < temporal_value(parent["StartDate"])
            or temporal_value(row["BillingPeriodEndDate"])
            > temporal_value(parent["EndDate"])
        )

    temporal_result(
        "Work date within engagement dates",
        work_assessed,
        work_outside
    )

    temporal_result(
        "Billing period within engagement dates",
        billing_assessed,
        billing_outside
    )


# ======================================================================
# 16. SALES AND CUSTOMER INTEGRATION
# ======================================================================

def assess_sales_integration(connection):

    phase("12. Sales and customer integration")

    def lookup(table, key):

        return {
            row[key]: dict(row)
            for row in connection.execute(
                f"SELECT * FROM {qi(table)}"
            )
        }

    orders = lookup(
        "SalesOrder", "SalesOrderID"
    )

    order_lines = lookup(
        "SalesOrderLine", "SalesOrderLineID"
    )

    invoice_lines = lookup(
        "SalesInvoiceLine", "SalesInvoiceLineID"
    )

    invoices = lookup(
        "SalesInvoice", "SalesInvoiceID"
    )

    engagements = INDEX["ServiceEngagement"]

    order_missing = 0
    order_customer_difference = 0
    line_missing = 0
    line_order_difference = 0
    line_item_difference = 0

    matched_orders = 0
    matched_lines = 0

    for row in engagements.values():

        order = orders.get(row["SalesOrderID"])

        line = order_lines.get(
            row["SalesOrderLineID"]
        )

        if order is None:

            order_missing += 1

        else:

            matched_orders += 1

            order_customer_difference += int(
                row["CustomerID"]
                != order["CustomerID"]
            )

        if line is None:

            line_missing += 1

        else:

            matched_lines += 1

            line_order_difference += int(
                row["SalesOrderID"]
                != line["SalesOrderID"]
            )

            line_item_difference += int(
                row["ItemID"] != line["ItemID"]
            )

    relationship_result(
        "Engagement sales order reference",
        len(engagements),
        order_missing
    )

    relationship_result(
        "Engagement customer agrees with sales order",
        matched_orders,
        order_customer_difference
    )

    relationship_result(
        "Engagement sales order line reference",
        len(engagements),
        line_missing
    )

    relationship_result(
        "Engagement sales order agrees with order line",
        matched_lines,
        line_order_difference
    )

    relationship_result(
        "Engagement item agrees with order line",
        matched_lines,
        line_item_difference
    )

    billing = DATA["ServiceBillingLine"]

    missing_invoice_lines = 0
    missing_invoices = 0
    customer_differences = 0
    customer_assessed = 0
    invoice_line_matches = 0

    invoice_reference_counts = Counter()

    billing_by_invoice_line = defaultdict(int)

    for row in billing:

        line_id = row["SalesInvoiceLineID"]

        line = invoice_lines.get(line_id)

        if line is None:

            missing_invoice_lines += 1
            continue

        invoice_line_matches += 1

        invoice_reference_counts[line_id] += 1

        billing_by_invoice_line[line_id] += scaled(
            row["LineAmount"]
        )

        invoice = invoices.get(
            line.get("SalesInvoiceID")
        )

        if invoice is None:

            missing_invoices += 1
            continue

        engagement = engagements.get(
            row["ServiceEngagementID"]
        )

        if (
            engagement is not None
            and "CustomerID" in invoice
        ):

            customer_assessed += 1

            customer_differences += int(
                engagement["CustomerID"]
                != invoice["CustomerID"]
            )

    relationship_result(
        "Service billing invoice line reference",
        len(billing),
        missing_invoice_lines
    )

    relationship_result(
        "Referenced invoice header exists",
        invoice_line_matches,
        missing_invoices
    )

    relationship_result(
        "Engagement customer agrees with invoice customer",
        customer_assessed,
        customer_differences
    )

    repeated = sum(
        count > 1
        for count in invoice_reference_counts.values()
    )

    RELATIONSHIPS.append({
        "Assessment": "Invoice line reuse",
        "Distinct_Referenced_Invoice_Lines":
            len(invoice_reference_counts),
        "Repeated_Invoice_Line_References": repeated,
        "Maximum_References_Per_Invoice_Line": max(
            invoice_reference_counts.values(),
            default=0
        ),
        "Business_Relationship_Approved": False,
    })

    if repeated:

        finding(
            "Invoice line reuse",
            "Multiple service billing records reference "
            "the same invoice line; aggregate before joining.",
            repeated
        )

    # Compare recorded service billing against invoice
    # line totals only when the required field exists.
    # Differences are diagnostic, not accounting errors.

    invoice_amounts = {}
    comparable_billing = {}

    for key, amount in billing_by_invoice_line.items():

        line = invoice_lines[key]

        if line.get("LineTotal") is None:
            continue

        try:

            invoice_amounts[key] = scaled(
                line["LineTotal"]
            )

            comparable_billing[key] = amount

        except (ValueError, ArithmeticError):

            finding(
                "Invoice precision",
                "Referenced invoice line total is not "
                "eligible for exact scale-100 comparison.",
                1
            )

    if invoice_amounts:

        compare_groups(
            "Recorded service billing versus referenced "
            "invoice line totals",
            invoice_amounts,
            comparable_billing
        )

    log("Sales and customer consistency assessment completed.")


# ======================================================================
# 17. EXISTING ANALYTICAL VIEW RECONCILIATION
# ======================================================================

def equivalent(expected, actual):

    if expected is None or actual is None:
        return expected is None and actual is None

    return expected == actual


def reconcile_existing_views(connection):

    phase("13. Existing Sales and HR analytical views")

    historical = read_csv(
        PREVIOUS_ARCHIVE
        / "1032_service_existing_view_inventory.csv"
    )

    historical_lookup = {
        row["View"]: row
        for row in historical
    }

    for view, specification in EXPECTED_VIEWS.items():

        source_table, expected_rows, expected_cols = (
            specification
        )

        definition = scalar(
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
            f"Existing view definition present: {view}",
            True,
            bool(definition)
        )

        definition_hash = hashlib.sha256(
            definition.encode("utf-8")
        ).hexdigest().upper()

        control(
            f"Historical view definition: {view}",
            historical_lookup[view]["Definition_SHA256"],
            definition_hash
        )

        rows = [
            dict(row)
            for row in connection.execute(
                f"SELECT * FROM {qi(view)}"
            )
        ]

        view_columns = columns(connection, view)

        control(
            f"View rows: {view}",
            expected_rows,
            len(rows)
        )

        control(
            f"View columns: {view}",
            expected_cols,
            len(view_columns)
        )

        key = source_table + "ID"

        control(
            f"View grain available: {view}",
            True,
            key in view_columns
        )

        source = INDEX[source_table]

        control(
            f"View key uniqueness: {view}",
            expected_rows,
            len({row[key] for row in rows})
        )

        control(
            f"View source key coverage: {view}",
            True,
            {row[key] for row in rows} == set(source)
        )

        source_columns = set(
            DATA[source_table][0]
        )

        common = sorted(
            source_columns & set(view_columns)
        )

        comparisons = 0
        differences = 0

        for column in common:

            column_differences = sum(
                not equivalent(
                    source[row[key]][column],
                    row[column]
                )
                for row in rows
            )

            comparisons += len(rows)
            differences += column_differences

            VIEW_COLUMN_RESULTS.append({
                "View": view,
                "Column": column,
                "Validation_Type":
                    "DIRECT_SOURCE_COLUMN_COMPARISON",
                "Cells_Compared": len(rows),
                "Differences": column_differences,
            })

        VIEW_RESULTS.append({
            "View": view,
            "Rows": len(rows),
            "Columns": len(view_columns),
            "Direct_Source_Columns_Compared": len(common),
            "Direct_Source_Cell_Comparisons": comparisons,
            "Direct_Source_Cell_Differences": differences,
            "Definition_SHA256": definition_hash,
            "Existing_View_Modified": False,
            "Full_Derived_Column_Certification": False,
        })

        if differences:

            finding(
                "Existing view discrepancy",
                view + " direct source column differences",
                differences,
                "HIGH"
            )

        log(
            f"Existing view reviewed: {view}; "
            f"{comparisons:,} direct comparisons"
        )

    control(
        "Existing service views reviewed",
        5,
        len(VIEW_RESULTS)
    )


# ======================================================================
# 18. EXISTING ENGAGEMENT SUMMARY DERIVED VALUES
# ======================================================================

def reconcile_summary_view(connection):

    phase("14. Engagement summary derived calculations")

    billing = DATA["ServiceBillingLine"]
    entries = DATA["ServiceTimeEntry"]

    bill_counts = Counter(
        row["ServiceEngagementID"]
        for row in billing
    )

    time_counts = Counter(
        row["ServiceEngagementID"]
        for row in entries
    )

    billed = grouped_sum(
        billing,
        "ServiceEngagementID",
        "BilledHours"
    )

    amounts = grouped_sum(
        billing,
        "ServiceEngagementID",
        "LineAmount"
    )

    billable = grouped_sum(
        entries,
        "ServiceEngagementID",
        "BillableHours"
    )

    nonbillable = grouped_sum(
        entries,
        "ServiceEngagementID",
        "NonBillableHours"
    )

    costs = grouped_sum(
        entries,
        "ServiceEngagementID",
        "ExtendedCost"
    )

    rows = [
        dict(row)
        for row in connection.execute(
            "SELECT * FROM "
            "vw_sales_service_engagement_summary"
        )
    ]

    mappings = {
        "BillingLineCount": bill_counts,
        "TimeEntryCount": time_counts,
        "BilledHours": billed,
        "RecordedBillableHours": billable,
        "RecordedNonBillableHours": nonbillable,
        "RecordedBillingMinor": amounts,
        "RecordedLabourCostMinor": costs,
    }

    hour_fields = {
        "BilledHours",
        "RecordedBillableHours",
        "RecordedNonBillableHours",
    }

    for column, expected in mappings.items():

        control(
            f"Derived summary column available: {column}",
            True,
            column in rows[0]
        )

        differences = 0

        for row in rows:

            key = row["ServiceEngagementID"]

            value = row[column]

            expected_value = expected.get(key, 0)

            if column in hour_fields:

                # Existing view uses floating-point SUM.
                # Compare at the registered scale while
                # allowing negligible binary float noise.

                observed = decimal_value(value) * 100

                different = (
                    abs(
                        observed - Decimal(expected_value)
                    ) > Decimal("0.000001")
                )

            else:

                different = value != expected_value

            differences += int(different)

        VIEW_COLUMN_RESULTS.append({
            "View": "vw_sales_service_engagement_summary",
            "Column": column,
            "Validation_Type":
                "INDEPENDENT_SOURCE_AGGREGATION",
            "Cells_Compared": len(rows),
            "Differences": differences,
        })

        if differences:

            finding(
                "Derived view discrepancy",
                column,
                differences,
                "HIGH"
            )

    contribution_differences = sum(
        row["DiagnosticLabourContributionMinor"]
        != (
            amounts.get(row["ServiceEngagementID"], 0)
            - costs.get(row["ServiceEngagementID"], 0)
        )
        for row in rows
    )

    VIEW_COLUMN_RESULTS.append({
        "View": "vw_sales_service_engagement_summary",
        "Column": "DiagnosticLabourContributionMinor",
        "Validation_Type":
            "INDEPENDENT_SOURCE_AGGREGATION",
        "Cells_Compared": len(rows),
        "Differences": contribution_differences,
    })

    if contribution_differences:

        finding(
            "Derived view discrepancy",
            "Diagnostic labor contribution",
            contribution_differences,
            "HIGH"
        )

    log("Eight engagement summary derived fields assessed.")


# ======================================================================
# 19. SERVICE ANALYTICAL FEASIBILITY
# ======================================================================

def establish_feasibility():

    phase("15. Service analytical feasibility")

    billing = DATA["ServiceBillingLine"]
    entries = DATA["ServiceTimeEntry"]

    billable = sum(
        scaled(row["BillableHours"])
        for row in entries
    )

    nonbillable = sum(
        scaled(row["NonBillableHours"])
        for row in entries
    )

    recorded_billing = sum(
        scaled(row["LineAmount"])
        for row in billing
    )

    labor_cost = sum(
        scaled(row["ExtendedCost"])
        for row in entries
    )

    contribution = recorded_billing - labor_cost

    control(
        "Historical recorded nonbillable hours",
        96624,
        nonbillable
    )

    control(
        "Historical recorded billing",
        351980555,
        recorded_billing
    )

    control(
        "Historical recorded labor cost",
        65177365,
        labor_cost
    )

    measures = [
        (
            "Recorded billable hours",
            decimal_text(billable),
            "SOURCE_SUPPORTED"
        ),
        (
            "Recorded nonbillable hours",
            decimal_text(nonbillable),
            "SOURCE_SUPPORTED"
        ),
        (
            "Total recorded hours",
            decimal_text(billable + nonbillable),
            "SOURCE_SUPPORTED"
        ),
        (
            "Recorded billing",
            decimal_text(recorded_billing),
            "SOURCE_SUPPORTED_CURRENCY_UNCONFIRMED"
        ),
        (
            "Recorded labor cost",
            decimal_text(labor_cost),
            "SOURCE_SUPPORTED_CURRENCY_UNCONFIRMED"
        ),
        (
            "Diagnostic labor contribution",
            decimal_text(contribution),
            "NOT_FULL_SERVICE_PROFIT"
        ),
        (
            "Recorded billable share percent",
            str(round(
                Decimal(billable)
                / Decimal(billable + nonbillable)
                * 100,
                4
            )) if billable + nonbillable else None,
            "NOT_EMPLOYEE_UTILIZATION"
        ),
        (
            "Diagnostic labor contribution percent",
            str(round(
                Decimal(contribution)
                / Decimal(recorded_billing)
                * 100,
                4
            )) if recorded_billing else None,
            "NOT_CERTIFIED_PROFIT_MARGIN"
        ),
    ]

    for name, value, status in measures:

        FEASIBILITY.append({
            "Measure": name,
            "Observed_Value": value,
            "Assessment": status,
            "Business_KPI_Certified": False,
        })

    unsupported = {
        "Full service profitability":
            "Complete attributable costs not established",

        "Recognized service revenue":
            "Revenue recognition policy not established",

        "Actual service cash receipts":
            "Payment allocation not independently validated",

        "Employee utilization":
            "Available capacity denominator not established",

        "Service SLA compliance":
            "Approved SLA targets not established",

        "Customer satisfaction":
            "Actual satisfaction measurements not established",

        "Warranty performance":
            "Warranty classification and coverage not established",

        "Service backlog":
            "Approved lifecycle mapping and as-of basis required",

        "Service-to-finance reconciliation":
            "Ledger attribution not independently established",
    }

    for name, reason in unsupported.items():

        FEASIBILITY.append({
            "Measure": name,
            "Observed_Value": None,
            "Assessment": "NOT_CERTIFIED",
            "Limitation": reason,
            "Business_KPI_Certified": False,
        })

    log(
        "Recorded billing: "
        + decimal_text(recorded_billing)
    )

    log(
        "Recorded labor cost: "
        + decimal_text(labor_cost)
    )

    log(
        "Diagnostic labor contribution: "
        + decimal_text(contribution)
    )


# ======================================================================
# 20. GOVERNANCE AND DEVELOPMENT REQUIREMENTS
# ======================================================================

def establish_governance():

    phase("16. Governance and development requirements")

    rules = {
        "Read-only source assessment": True,
        "Historical evidence authenticated": True,
        "Observed scale-100 precision assessed": True,
        "HourlyRate classification corrected": True,
        "Source records modified": False,
        "SQL views modified": False,
        "New foreign keys created": False,
        "Employee-level records exported": False,
        "Customer-level records exported": False,
        "Currency confirmed": False,
        "Monetary unit confirmed": False,
        "Service time unit independently approved": False,
        "Business rounding policy approved": False,
        "Service billing completeness certified": False,
        "Service revenue recognition certified": False,
        "Full service profitability certified": False,
        "Employee utilization denominator approved": False,
        "Service SLA definitions approved": False,
        "Customer satisfaction certified": False,
        "Warranty coverage certified": False,
        "Service-to-finance reconciliation certified": False,
        "Historical service completeness certified": False,
        "Business relationship approval completed": False,
        "Business KPI certification completed": False,
        "Operating system permissions verified": False,
        "Anonymization certified": False,
        "Unconditional SQL development approved": False,
        "Production database promoted": False,
        "Public release approved": False,
    }

    for rule, status in rules.items():

        GOVERNANCE.append({
            "Rule": rule,
            "Status": status,
        })

    requirements = [
        "Use validated scale-100 numerical representations.",
        "Preserve original recorded values.",
        "Do not silently replace missing values with zero.",
        "Aggregate billing and labor independently before joining.",
        "Prevent repeated invoice-line amounts from being counted twice.",
        "Distinguish billable share from employee utilization.",
        "Distinguish recorded billing from recognized revenue.",
        "Distinguish diagnostic labor contribution from full profit.",
        "Preserve all existing Sales and HR analytical views.",
        "Investigate all material reconciliation exceptions.",
        "Restrict customer and employee-level analytical outputs.",
        "Require independent source validation before production promotion.",
    ]

    return [
        {
            "Requirement_ID": f"SRV-SUP-{i:02d}",
            "Requirement": requirement,
            "Business_Approval_Completed": False,
        }
        for i, requirement in enumerate(
            requirements, start=1
        )
    ]


# ======================================================================
# 21. FINAL PRESERVATION
# ======================================================================

def verify_preservation():

    phase("17. Final database and evidence preservation")

    for path, before in DATABASE_BEFORE.items():

        after = sha256(path) if path.is_file() else None

        DATABASE_PRESERVATION.append({
            "Database": str(path),
            "Before_SHA256": before,
            "After_SHA256": after,
            "Unchanged": before == after,
        })

    for path, before in FILES_BEFORE.items():

        after = sha256(path) if path.is_file() else None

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
        "Changed historical evidence files",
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
            "Historical evidence preservation coverage",
            21,
            len(FILE_PRESERVATION)
        )

        control(
            "Production schema unchanged",
            True,
            SCHEMA_BEFORE == SCHEMA_AFTER
        )

        for path in DATABASE_BEFORE:

            check_sidecars(path)


# ======================================================================
# 22. REPORT GENERATION
# ======================================================================

def generate_reports(requirements):

    phase("18. Supplementary assessment report generation")

    reports = {
        "1042_service_supplementary_evidence.json":
            EVIDENCE,

        "1043_service_exact_numerical_precision.json":
            NUMERICAL,

        "1044_service_category_assessment.json":
            CATEGORIES,

        "1045_service_hours_reconciliation.json":
            RECONCILIATIONS,

        "1046_service_formula_assessment.json":
            FORMULAS,

        "1047_service_relationship_consistency.json":
            RELATIONSHIPS,

        "1048_service_temporal_consistency.json":
            TEMPORAL,

        "1049_service_existing_view_assessment.json":
            VIEW_RESULTS,

        "1050_service_view_column_comparisons.json":
            VIEW_COLUMN_RESULTS,

        "1051_service_analytical_feasibility.json":
            FEASIBILITY,

        "1052_service_supplementary_findings.json":
            FINDINGS,

        "1053_service_development_requirements.json":
            requirements,

        "1054_service_supplementary_governance.json":
            GOVERNANCE,

        "1055_service_database_preservation.json":
            DATABASE_PRESERVATION,

        "1056_service_file_preservation.json":
            FILE_PRESERVATION,
    }

    for filename, data in reports.items():

        write_report(filename, data)

    log(
        f"Supporting reports written: {len(reports)}"
    )

    write_report(
        "1057_service_supplementary_controls.json",
        CONTROLS
    )

    write_report(
        "1058_service_supplementary_events.json",
        EVENTS
    )


# ======================================================================
# 23. FINAL SUMMARY
# ======================================================================

def generate_summary():

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    all_databases_unchanged = (
        len(DATABASE_PRESERVATION) == 10
        and all(
            row["Unchanged"]
            for row in DATABASE_PRESERVATION
        )
    )

    all_files_unchanged = (
        len(FILE_PRESERVATION) == 21
        and all(
            row["Unchanged"]
            for row in FILE_PRESERVATION
        )
    )

    high_priority = sum(
        row["Severity"] == "HIGH"
        for row in FINDINGS
    )

    passed = (
        ERROR is None
        and ASSESSMENT_COMPLETED
        and failed == 0
        and all_databases_unchanged
        and all_files_unchanged
        and SCHEMA_BEFORE is not None
        and SCHEMA_BEFORE == SCHEMA_AFTER
    )

    summary = {
        "Run_ID": RUN_ID,
        "Script": SCRIPT,
        "Version": VERSION,
        "Previous_Run_ID": PREVIOUS_RUN,
        "Previous_Summary_SHA256": PREVIOUS_SHA256,
        "Production_SHA256": PRODUCTION_SHA256,

        "Controls_Assessed": len(CONTROLS),
        "Controls_Passed": len(CONTROLS) - failed,
        "Controls_Failed": failed,

        "Historical_Evidence_Files":
            len(FILE_PRESERVATION),

        "Service_Tables_Assessed": len(DATA),

        "Service_Source_Records":
            sum(len(rows) for rows in DATA.values()),

        "Numerical_Fields_Validated": len(NUMERICAL),

        "Numerical_Positions_Validated":
            sum(row["Positions"] for row in NUMERICAL),

        "Observed_Scale_100_Precision_Validated":
            len(NUMERICAL) == 10
            and sum(
                row["Positions"] for row in NUMERICAL
            ) == 13844,

        "Category_Groups_Profiled": len(CATEGORIES),

        "Reconciliation_Assessments":
            len(RECONCILIATIONS),

        "Reconciliation_Groups_Assessed":
            sum(
                row["Groups_Assessed"]
                for row in RECONCILIATIONS
            ),

        "Reconciliation_Group_Differences":
            sum(
                row["Different_Groups"]
                for row in RECONCILIATIONS
            ),

        "Formula_Rounding_Tests": len(FORMULAS),

        "Relationship_Assessments":
            len(RELATIONSHIPS),

        "Temporal_Assessments": len(TEMPORAL),

        "Temporal_Exception_Occurrences":
            sum(
                row["Exception_Records"]
                for row in TEMPORAL
            ),

        "Existing_Service_Views_Assessed":
            len(VIEW_RESULTS),

        "Existing_View_Cell_Comparisons":
            sum(
                row["Cells_Compared"]
                for row in VIEW_COLUMN_RESULTS
            ),

        "Existing_View_Cell_Differences":
            sum(
                row["Differences"]
                for row in VIEW_COLUMN_RESULTS
            ),

        "Data_Quality_Findings": len(FINDINGS),

        "High_Priority_Findings": high_priority,

        "Governance_Rules": len(GOVERNANCE),

        "Protected_Databases":
            len(DATABASE_PRESERVATION),

        "All_Databases_Unchanged":
            all_databases_unchanged,

        "All_Protected_Files_Unchanged":
            all_files_unchanged,

        "Database_Schema_Unchanged":
            SCHEMA_BEFORE is not None
            and SCHEMA_BEFORE == SCHEMA_AFTER,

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
        "Service_To_Finance_Reconciled": False,
        "Business_KPIs_Certified": 0,
        "Business_Approval_Completed": False,
        "Public_Release_Approved": False,

        "Supplementary_Assessment_Passed": passed,

        "Ready_For_Independent_Evidence_Review": passed,

        "Exception_Investigation_Required":
            bool(FINDINGS),

        "High_Priority_Exception_Review_Required":
            high_priority > 0,

        "Ready_For_Script_49B": False,

        "Ready_For_Unconditional_SQL_Development": False,

        "Production_Database_Promoted": False,

        "Execution_Error": ERROR,
        "Execution_Time_Seconds": elapsed(),
        "Archive": str(ARCHIVE),
        "Report_SHA256": dict(REPORT_HASHES),
    }

    path = ARCHIVE / (
        "1059_service_supplementary_assessment_summary.json"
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
        "SERVICE MANAGEMENT SUPPLEMENTARY "
        "ASSESSMENT COMPLETION"
    )

    print("=" * 75)

    for key, value in summary.items():

        if key != "Report_SHA256":
            print(f"{key}: {value}")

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


# ======================================================================
# 24. MAIN EXECUTION
# ======================================================================

def main():

    global ERROR
    global SCHEMA_AFTER
    global ASSESSMENT_COMPLETED

    connection = None
    requirements = []
    passed = False

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False
    )

    try:

        preflight()

        authenticate_history()

        protect_databases()

        connection = connect_readonly()

        connection.execute("BEGIN")

        load_sources(connection)

        assess_numerical_precision()

        assess_categories()

        reconcile_engagement_hours()

        assess_assignment_consistency(connection)

        assess_formulas()

        reconcile_billing_periods()

        assess_temporal_consistency()

        assess_sales_integration(connection)

        reconcile_existing_views(connection)

        reconcile_summary_view(connection)

        establish_feasibility()

        requirements = establish_governance()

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

            generate_reports(requirements)

            passed = generate_summary()

        finally:

            if LOCK_ACQUIRED:

                LOCK.unlink(missing_ok=True)

    if not passed:

        raise SystemExit(1)


if __name__ == "__main__":

    main()
