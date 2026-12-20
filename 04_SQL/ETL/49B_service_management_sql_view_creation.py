
"""
=======================================================================
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
=======================================================================
Script: 49B_service_management_sql_view_creation.py
Version: 1.0
Department: Service Management

Purpose:
    Authenticate the accepted Script 49A4 evidence.
    Create an isolated service development database.
    Develop complementary service analytical SQL views.
    Validate source preservation and numerical reconciliation.
    Preserve all existing enterprise SQL definitions.

Production database modifications: Prohibited.
Dependencies: Python standard library.
=======================================================================
"""

from pathlib import Path
from datetime import datetime
from decimal import Decimal
from collections import Counter
import hashlib
import sqlite3
import shutil
import json
import os
import time
import traceback


# =====================================================================
# 1. CONFIGURATION
# =====================================================================

SCRIPT = "49B"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DB_ROOT = ROOT / "04_SQL" / "Database"
DEV_ROOT = DB_ROOT / "Development"
BACKUPS = DB_ROOT / "Backups"

PRODUCTION = DB_ROOT / "enterprise_business_health.db"

DEVELOPMENT = (
    DEV_ROOT
    / "enterprise_business_health_service_dev.db"
)

PRODUCTION_SHA256 = (
    "2267A169252079702BE02C02DAF7230C5"
    "B66EC13FF7CA65580AA2C8BC6638A81"
)

PREVIOUS_RUN_ID = "20261213_133529_606812"

PREVIOUS_ARCHIVE = (
    BACKUPS
    / "Service_HR_Transformation_Resolution_Runs"
    / PREVIOUS_RUN_ID
)

PREVIOUS_SUMMARY = (
    PREVIOUS_ARCHIVE
    / "1088_service_hr_resolution_summary.json"
)

PREVIOUS_SHA256 = (
    "6CE0B6A3DE4DE6D09936C5154B65435F"
    "6A7042B63313362C5A7CDA4D756B546C"
)

PREVIOUS_LOG_HASHES = {
    "controls.jsonl": (
        "998424836840A3F5477C3D576A93F1A52"
        "CB72D38CB33EAF80F54BE46C1A53AC1"
    ),
    "events.jsonl": (
        "B1BB9940E9DD98803E6C8F58103FBD7A"
        "3AD932E353CD447E469DF42E17980"
    ),
}

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    BACKUPS
    / "Service_Management_SQL_Development_Runs"
    / RUN_ID
)

CANDIDATE = (
    ARCHIVE
    / "enterprise_business_health_service_candidate.db"
)

LOCK = BACKUPS / "49B_service_sql_development.lock"

EXPECTED_TABLES = 85
EXPECTED_RECORDS = 2270350
EXPECTED_EXISTING_VIEWS = 148
EXPECTED_NEW_VIEWS = 16

SOURCE_COUNTS = {
    "ServiceEngagement": 239,
    "ServiceEngagementAssignment": 561,
    "ServiceTimeEntry": 2872,
    "ServiceBillingLine": 439,
}

EXPECTED_TOTALS = {
    "PlannedHours_S100": 1964454,
    "AssignedHours_S100": 1964454,
    "BillableHours_S100": 1962749,
    "NonBillableHours_S100": 96624,
    "RecordedHours_S100": 2059373,
    "BilledHours_S100": 1962749,
    "RecordedBilling_S100": 351980555,
    "RecordedLaborCost_S100": 65177365,
    "DiagnosticContribution_S100": 286803190,
}


# =====================================================================
# 2. EXECUTION REGISTRIES
# =====================================================================

START = time.perf_counter()
PHASE = "Initialization"

CONTROLS = []
EVENTS = []
EVIDENCE = []

VIEW_INVENTORY = []
VIEW_COLUMNS = []
VIEW_DEPENDENCIES = []
VIEW_DEFINITIONS = []

SOURCE_COMPARISONS = []
NUMERICAL_CONTROLS = []
GRAIN_CONTROLS = []

GOVERNANCE = []

DATABASE_BEFORE = {}
FILE_BEFORE = {}

DATABASE_PRESERVATION = []
FILE_PRESERVATION = []

REPORT_HASHES = {}

ERROR = None
LOCK_ACQUIRED = False

CANDIDATE_COMMITTED = False
DEVELOPMENT_PUBLISHED = False
SOURCE_PRESERVED = False
EXISTING_SCHEMA_PRESERVED = False

DEVELOPMENT_SHA256 = None
SQL_REGISTRY = {}


# =====================================================================
# 3. GENERAL UTILITIES
# =====================================================================

def elapsed():

    return round(
        time.perf_counter() - START,
        2
    )


def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as handle:

        for block in iter(
            lambda: handle.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()


def text_sha256(value):

    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest().upper()


def read_json(path):

    with path.open(
        "r",
        encoding="utf-8-sig"
    ) as handle:

        return json.load(handle)


def read_jsonl(path):

    with path.open(
        "r",
        encoding="utf-8-sig"
    ) as handle:

        return [
            json.loads(line)
            for line in handle
            if line.strip()
        ]


def append_log(filename, row):

    with (ARCHIVE / filename).open(
        "a",
        encoding="utf-8"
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

    append_log(
        "events.jsonl",
        row
    )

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

    append_log(
        "controls.jsonl",
        row
    )

    if not passed:

        raise RuntimeError(
            f"Control failed: {name}; "
            f"expected={expected}; actual={actual}"
        )


def qi(name):

    return (
        '"'
        + str(name).replace('"', '""')
        + '"'
    )


def scalar(connection, sql, parameters=()):

    return connection.execute(
        sql,
        parameters
    ).fetchone()[0]


def exact_s100(value):

    if value is None:

        raise ValueError(
            "Unexpected numerical NULL"
        )

    number = Decimal(
        str(value).strip()
    )

    if not number.is_finite():

        raise ValueError(
            "Non-finite numerical value"
        )

    scaled = number * 100

    if scaled != scaled.to_integral_value():

        raise ValueError(
            "Unsupported scale-100 precision"
        )

    return int(scaled)


def write_report(filename, data):

    path = ARCHIVE / filename

    with path.open(
        "w",
        encoding="utf-8"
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


def authenticate(path, expected):

    path = path.resolve()

    control(
        f"Evidence inside project: {path.name}",
        True,
        path.is_relative_to(ROOT.resolve())
    )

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

    if path in FILE_BEFORE:

        control(
            f"Repeated evidence: {path.name}",
            FILE_BEFORE[path],
            actual
        )

    FILE_BEFORE[path] = actual

    EVIDENCE.append({
        "File": str(path),
        "SHA256": actual,
        "Verified": True,
    })


def check_sidecars(path):

    for suffix in (
        "-journal",
        "-wal",
        "-shm"
    ):

        control(
            f"Inactive sidecar: {path.name}{suffix}",
            False,
            Path(str(path) + suffix).exists()
        )


def connect_readonly(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA query_only = ON"
    )

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    return connection


def schema_snapshot(connection):

    return {
        (row["type"], row["name"]): (
            row["tbl_name"],
            row["sql"]
        )
        for row in connection.execute("""
            SELECT type, name, tbl_name, sql
            FROM sqlite_master
            ORDER BY type, name
        """)
    }


def object_names(connection, object_type):

    return [
        row[0]
        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = ?
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """, (object_type,))
    ]


# =====================================================================
# 4. EXECUTION PROTECTION
# =====================================================================

def preflight():

    global LOCK_ACQUIRED

    phase("1. Execution protection and preflight")

    control(
        "Production database exists",
        True,
        PRODUCTION.is_file()
    )

    control(
        "Development database does not exist",
        False,
        DEVELOPMENT.exists()
    )

    DEV_ROOT.mkdir(
        parents=True,
        exist_ok=True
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
            "Script": SCRIPT,
            "Run_ID": RUN_ID,
            "PID": os.getpid(),
        }, handle)

    check_sidecars(PRODUCTION)

    log("Exclusive execution lock acquired.")


# =====================================================================
# 5. SCRIPT 49A4 AUTHENTICATION
# =====================================================================

def authenticate_previous():

    phase("2. Accepted Script 49A4 authentication")

    authenticate(
        PREVIOUS_SUMMARY,
        PREVIOUS_SHA256
    )

    summary = read_json(
        PREVIOUS_SUMMARY
    )

    expected = {
        "Run_ID": PREVIOUS_RUN_ID,
        "Script": "49A4",
        "Version": "1.0",
        "Controls_Assessed": 510,
        "Controls_Passed": 510,
        "Controls_Failed": 0,
        "Historical_Evidence_Files": 58,
        "Production_SHA256": PRODUCTION_SHA256,
        "Direct_Numerical_Positions": 6305,
        "Derived_Numerical_Positions": 2872,
        "Total_Numerical_Positions": 9177,
        "Type_Only_Differences_Explained": 6305,
        "Direct_Decimal_Numerical_Differences": 0,
        "Direct_Exact_Scale_100_Differences": 0,
        "Derived_Scale_100_Differences": 0,
        "Derived_Floating_Point_Formula_Differences": 0,
        "Technical_Transformation_Categories_Resolved": 2,
        "Technical_Transformation_Categories_Unresolved": 0,
        "Exception_Categories_Accepted_With_Limitations": 3,
        "Protected_Databases": 10,
        "All_Databases_Unchanged": True,
        "All_Protected_Files_Unchanged": True,
        "Database_Schema_Unchanged": True,
        "HR_Transformation_Resolution_Passed": True,
        "Technical_Prerequisites_For_Script_49B_Satisfied": True,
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
        "Registered Script 49A4 reports",
        13,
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

    historical_controls = read_json(
        PREVIOUS_ARCHIVE
        / "1086_service_hr_resolution_controls.json"
    )

    historical_events = read_json(
        PREVIOUS_ARCHIVE
        / "1087_service_hr_resolution_events.json"
    )

    control(
        "Historical control coverage",
        510,
        len(historical_controls)
    )

    control(
        "Historical failed controls",
        0,
        sum(
            row["Status"] != "PASS"
            for row in historical_controls
        )
    )

    control(
        "Historical control discrepancies",
        0,
        sum(
            row["Expected"] != row["Actual"]
            for row in historical_controls
        )
    )

    control(
        "Historical sequential identifiers",
        list(range(1, 511)),
        [
            row["Control_ID"]
            for row in historical_controls
        ]
    )

    for filename, rows in [
        ("controls.jsonl", historical_controls),
        ("events.jsonl", historical_events),
    ]:

        path = PREVIOUS_ARCHIVE / filename

        authenticate(
            path,
            PREVIOUS_LOG_HASHES[filename]
        )

        control(
            f"Independent log agreement: {filename}",
            True,
            read_jsonl(path) == rows
        )

    dispositions = read_json(
        PREVIOUS_ARCHIVE
        / "1081_service_consolidated_exception_dispositions.json"
    )

    control(
        "Historical exception dispositions",
        5,
        len(dispositions)
    )

    control(
        "Accepted technical dispositions",
        5,
        sum(
            row["Technical_Acceptance"]
            for row in dispositions
        )
    )

    log(
        "Script 49A4 and independent evidence "
        "review fingerprints authenticated."
    )


# =====================================================================
# 6. HISTORICAL EVIDENCE PRESERVATION
# =====================================================================

def protect_historical_files():

    phase("3. Historical evidence preservation")

    rows = read_json(
        PREVIOUS_ARCHIVE
        / "1085_service_hr_file_preservation.json"
    )

    control(
        "Inherited historical evidence files",
        58,
        len(rows)
    )

    for row in rows:

        control(
            "Inherited evidence unchanged",
            True,
            row["Unchanged"]
        )

        control(
            "Inherited fingerprint continuity",
            row["Before_SHA256"],
            row["After_SHA256"]
        )

        authenticate(
            Path(row["File"]),
            row["After_SHA256"]
        )

    control(
        "Unique historical evidence files",
        74,
        len(FILE_BEFORE)
    )

    log(
        f"Historical evidence protected: "
        f"{len(FILE_BEFORE)} files"
    )


# =====================================================================
# 7. PROTECTED DATABASE AUTHENTICATION
# =====================================================================

def protect_databases():

    phase("4. Protected database authentication")

    rows = read_json(
        PREVIOUS_ARCHIVE
        / "1084_service_hr_database_preservation.json"
    )

    control(
        "Inherited database inventory",
        10,
        len(rows)
    )

    for row in rows:

        path = Path(
            row["Database"]
        ).resolve()

        control(
            f"Database inside project: {path.name}",
            True,
            path.is_relative_to(ROOT.resolve())
        )

        control(
            f"Database exists: {path.name}",
            True,
            path.is_file()
        )

        control(
            f"Historical database unchanged: {path.name}",
            True,
            row["Unchanged"]
        )

        control(
            f"Database fingerprint continuity: {path.name}",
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

        log(f"Protected: {path.name}")

    control(
        "Unique protected databases",
        10,
        len(DATABASE_BEFORE)
    )

    control(
        "Production database SHA256",
        PRODUCTION_SHA256,
        DATABASE_BEFORE.get(
            PRODUCTION.resolve()
        )
    )


# =====================================================================
# 8. ENTERPRISE BASELINE
# =====================================================================

def verify_baseline(connection):

    phase("5. Enterprise baseline verification")

    tables = object_names(
        connection,
        "table"
    )

    views = object_names(
        connection,
        "view"
    )

    control(
        "Enterprise tables",
        EXPECTED_TABLES,
        len(tables)
    )

    control(
        "Existing enterprise views",
        EXPECTED_EXISTING_VIEWS,
        len(views)
    )

    records = sum(
        scalar(
            connection,
            f"SELECT COUNT(*) FROM {qi(table)}"
        )
        for table in tables
    )

    control(
        "Enterprise source and audit records",
        EXPECTED_RECORDS,
        records
    )

    control(
        "Production database integrity",
        ["ok"],
        [
            row[0]
            for row in connection.execute(
                "PRAGMA integrity_check"
            )
        ]
    )

    control(
        "Production foreign key violations",
        0,
        len(list(connection.execute(
            "PRAGMA foreign_key_check"
        )))
    )

    for table, expected in SOURCE_COUNTS.items():

        control(
            f"Service source records: {table}",
            expected,
            scalar(
                connection,
                f"SELECT COUNT(*) FROM {qi(table)}"
            )
        )

    return schema_snapshot(connection)


# =====================================================================
# 9. REQUIRED SOURCE COLUMN VALIDATION
# =====================================================================

def validate_source_columns(connection):

    phase("6. Source schema compatibility")

    required = {
        "ServiceEngagement": [
            "ServiceEngagementID",
            "PlannedHours",
            "HourlyRate",
            "Status",
        ],
        "ServiceEngagementAssignment": [
            "ServiceEngagementAssignmentID",
            "ServiceEngagementID",
            "EmployeeID",
            "AssignedHours",
            "AssignedRole",
            "Status",
        ],
        "ServiceTimeEntry": [
            "ServiceTimeEntryID",
            "ServiceEngagementAssignmentID",
            "ServiceEngagementID",
            "EmployeeID",
            "WorkDate",
            "BillableHours",
            "NonBillableHours",
            "CostRateUsed",
            "ExtendedCost",
            "BillingStatus",
        ],
        "ServiceBillingLine": [
            "ServiceBillingLineID",
            "ServiceEngagementID",
            "BillingPeriodStartDate",
            "BillingPeriodEndDate",
            "BilledHours",
            "HourlyRate",
            "LineAmount",
            "SalesInvoiceLineID",
            "Status",
        ],
    }

    for table, columns in required.items():

        actual = {
            row["name"]
            for row in connection.execute(
                f"PRAGMA table_info({qi(table)})"
            )
        }

        for column in columns:

            control(
                f"Required source column: {table}.{column}",
                True,
                column in actual
            )

    log("Required source schema verified.")


# =====================================================================
# 10. SOURCE NUMERICAL PRECISION
# =====================================================================

def validate_source_precision(connection):

    phase("7. Source numerical precision verification")

    fields = {
        "ServiceEngagement": [
            "PlannedHours",
            "HourlyRate",
        ],
        "ServiceEngagementAssignment": [
            "AssignedHours",
        ],
        "ServiceTimeEntry": [
            "BillableHours",
            "NonBillableHours",
            "CostRateUsed",
            "ExtendedCost",
        ],
        "ServiceBillingLine": [
            "BilledHours",
            "HourlyRate",
            "LineAmount",
        ],
    }

    positions = 0

    for table, columns in fields.items():

        for column in columns:

            rows = connection.execute(
                f"SELECT {qi(column)} "
                f"FROM {qi(table)}"
            )

            invalid = 0
            count = 0

            for row in rows:

                count += 1

                try:

                    exact_s100(row[0])

                except (
                    ValueError,
                    ArithmeticError
                ):

                    invalid += 1

            positions += count

            control(
                f"Exact scale-100 values: {table}.{column}",
                0,
                invalid
            )

    control(
        "Numerical source positions",
        13844,
        positions
    )


# =====================================================================
# 11. CREATE ISOLATED DATABASE CANDIDATE
# =====================================================================

def create_candidate():

    phase("8. Isolated development database creation")

    control(
        "Candidate database does not exist",
        False,
        CANDIDATE.exists()
    )

    shutil.copy2(
        PRODUCTION,
        CANDIDATE
    )

    control(
        "Candidate initial fingerprint",
        PRODUCTION_SHA256,
        sha256(CANDIDATE)
    )

    control(
        "Production fingerprint after copying",
        PRODUCTION_SHA256,
        sha256(PRODUCTION)
    )

    log(
        "Byte-identical production copy "
        "created in the execution archive."
    )


# =====================================================================
# 12. SQL VIEW REGISTRY
# =====================================================================

def register_view(
    name,
    grain,
    keys,
    dependencies,
    classification,
    sql
):

    if name in SQL_REGISTRY:

        raise ValueError(
            f"Duplicate SQL view: {name}"
        )

    SQL_REGISTRY[name] = {
        "Grain": grain,
        "Keys": keys,
        "Dependencies": dependencies,
        "Classification": classification,
        "SQL": sql.strip(),
    }


def build_sql_registry():

    phase("9. Service SQL analytical design")

    # -------------------------------------------------------------
    # VIEW 01: Service engagement base
    # -------------------------------------------------------------

    register_view(
        "vw_service_engagement_base",
        "One row per service engagement",
        ["ServiceEngagementID"],
        ["ServiceEngagement"],
        "INTERNAL",
        """
        SELECT
            ServiceEngagementID,
            Status AS EngagementStatus,

            CAST(
                ROUND(
                    CAST(PlannedHours AS REAL) * 100,
                    0
                ) AS INTEGER
            ) AS PlannedHours_S100,

            CAST(
                ROUND(
                    CAST(HourlyRate AS REAL) * 100,
                    0
                ) AS INTEGER
            ) AS EngagementHourlyRate_S100

        FROM ServiceEngagement
        """
    )

    # -------------------------------------------------------------
    # VIEW 02: Service assignment base
    # -------------------------------------------------------------

    register_view(
        "vw_service_assignment_base",
        "One row per service assignment",
        ["ServiceEngagementAssignmentID"],
        ["ServiceEngagementAssignment"],
        "RESTRICTED_EMPLOYEE",
        """
        SELECT
            ServiceEngagementAssignmentID,
            ServiceEngagementID,
            EmployeeID,
            AssignedRole,
            Status AS AssignmentStatus,

            CAST(
                ROUND(
                    CAST(AssignedHours AS REAL) * 100,
                    0
                ) AS INTEGER
            ) AS AssignedHours_S100

        FROM ServiceEngagementAssignment
        """
    )

    # -------------------------------------------------------------
    # VIEW 03: Service labor base
    # -------------------------------------------------------------

    register_view(
        "vw_service_labor_base",
        "One row per service time entry",
        ["ServiceTimeEntryID"],
        ["ServiceTimeEntry"],
        "RESTRICTED_EMPLOYEE",
        """
        SELECT
            ServiceTimeEntryID,
            ServiceEngagementAssignmentID,
            ServiceEngagementID,
            EmployeeID,
            WorkDate,
            BillingStatus,

            CAST(
                ROUND(
                    CAST(BillableHours AS REAL) * 100,
                    0
                ) AS INTEGER
            ) AS BillableHours_S100,

            CAST(
                ROUND(
                    CAST(NonBillableHours AS REAL) * 100,
                    0
                ) AS INTEGER
            ) AS NonBillableHours_S100,

            CAST(
                ROUND(
                    CAST(BillableHours AS REAL) * 100,
                    0
                ) AS INTEGER
            )
            +
            CAST(
                ROUND(
                    CAST(NonBillableHours AS REAL) * 100,
                    0
                ) AS INTEGER
            ) AS RecordedHours_S100,

            CAST(
                ROUND(
                    CAST(CostRateUsed AS REAL) * 100,
                    0
                ) AS INTEGER
            ) AS CostRate_S100,

            CAST(
                ROUND(
                    CAST(ExtendedCost AS REAL) * 100,
                    0
                ) AS INTEGER
            ) AS RecordedLaborCost_S100

        FROM ServiceTimeEntry
        """
    )

    # -------------------------------------------------------------
    # VIEW 04: Service billing base
    # -------------------------------------------------------------

    register_view(
        "vw_service_billing_base",
        "One row per service billing line",
        ["ServiceBillingLineID"],
        ["ServiceBillingLine"],
        "RESTRICTED_COMMERCIAL",
        """
        SELECT
            ServiceBillingLineID,
            ServiceEngagementID,
            SalesInvoiceLineID,
            BillingPeriodStartDate,
            BillingPeriodEndDate,
            Status AS BillingLineStatus,

            CAST(
                ROUND(
                    CAST(BilledHours AS REAL) * 100,
                    0
                ) AS INTEGER
            ) AS BilledHours_S100,

            CAST(
                ROUND(
                    CAST(HourlyRate AS REAL) * 100,
                    0
                ) AS INTEGER
            ) AS BillingHourlyRate_S100,

            CAST(
                ROUND(
                    CAST(LineAmount AS REAL) * 100,
                    0
                ) AS INTEGER
            ) AS RecordedBilling_S100

        FROM ServiceBillingLine
        """
    )

    # -------------------------------------------------------------
    # VIEW 05: Assignment hours reconciliation
    # -------------------------------------------------------------

    register_view(
        "vw_service_assignment_reconciliation",
        "One row per service assignment",
        ["ServiceEngagementAssignmentID"],
        [
            "vw_service_assignment_base",
            "vw_service_labor_base",
        ],
        "RESTRICTED_EMPLOYEE",
        """
        WITH labor AS (
            SELECT
                ServiceEngagementAssignmentID,
                COUNT(*) AS TimeEntryCount,
                SUM(BillableHours_S100)
                    AS BillableHours_S100,
                SUM(NonBillableHours_S100)
                    AS NonBillableHours_S100,
                SUM(RecordedHours_S100)
                    AS RecordedHours_S100,
                SUM(RecordedLaborCost_S100)
                    AS RecordedLaborCost_S100

            FROM vw_service_labor_base

            GROUP BY ServiceEngagementAssignmentID
        )
        SELECT
            a.ServiceEngagementAssignmentID,
            a.ServiceEngagementID,
            a.EmployeeID,
            a.AssignedRole,
            a.AssignmentStatus,
            a.AssignedHours_S100,

            COALESCE(l.TimeEntryCount, 0)
                AS TimeEntryCount,

            COALESCE(l.BillableHours_S100, 0)
                AS BillableHours_S100,

            COALESCE(l.NonBillableHours_S100, 0)
                AS NonBillableHours_S100,

            COALESCE(l.RecordedHours_S100, 0)
                AS RecordedHours_S100,

            COALESCE(l.RecordedLaborCost_S100, 0)
                AS RecordedLaborCost_S100,

            COALESCE(l.BillableHours_S100, 0)
                - a.AssignedHours_S100
                AS BillableAssignedVariance_S100,

            COALESCE(l.RecordedHours_S100, 0)
                - a.AssignedHours_S100
                AS RecordedAssignedVariance_S100

        FROM vw_service_assignment_base a

        LEFT JOIN labor l
          ON a.ServiceEngagementAssignmentID
           = l.ServiceEngagementAssignmentID
        """
    )

    # -------------------------------------------------------------
    # VIEW 06: Engagement hours reconciliation
    # -------------------------------------------------------------

    register_view(
        "vw_service_engagement_hours",
        "One row per service engagement",
        ["ServiceEngagementID"],
        [
            "vw_service_engagement_base",
            "vw_service_assignment_base",
            "vw_service_labor_base",
            "vw_service_billing_base",
        ],
        "INTERNAL",
        """
        WITH assignments AS (
            SELECT
                ServiceEngagementID,
                COUNT(*) AS AssignmentCount,
                SUM(AssignedHours_S100)
                    AS AssignedHours_S100

            FROM vw_service_assignment_base

            GROUP BY ServiceEngagementID
        ),
        labor AS (
            SELECT
                ServiceEngagementID,
                COUNT(*) AS TimeEntryCount,
                SUM(BillableHours_S100)
                    AS BillableHours_S100,
                SUM(NonBillableHours_S100)
                    AS NonBillableHours_S100,
                SUM(RecordedHours_S100)
                    AS RecordedHours_S100

            FROM vw_service_labor_base

            GROUP BY ServiceEngagementID
        ),
        billing AS (
            SELECT
                ServiceEngagementID,
                COUNT(*) AS BillingLineCount,
                SUM(BilledHours_S100)
                    AS BilledHours_S100

            FROM vw_service_billing_base

            GROUP BY ServiceEngagementID
        )
        SELECT
            e.ServiceEngagementID,
            e.EngagementStatus,
            e.PlannedHours_S100,

            COALESCE(a.AssignmentCount, 0)
                AS AssignmentCount,

            COALESCE(a.AssignedHours_S100, 0)
                AS AssignedHours_S100,

            COALESCE(l.TimeEntryCount, 0)
                AS TimeEntryCount,

            COALESCE(l.BillableHours_S100, 0)
                AS BillableHours_S100,

            COALESCE(l.NonBillableHours_S100, 0)
                AS NonBillableHours_S100,

            COALESCE(l.RecordedHours_S100, 0)
                AS RecordedHours_S100,

            COALESCE(b.BillingLineCount, 0)
                AS BillingLineCount,

            COALESCE(b.BilledHours_S100, 0)
                AS BilledHours_S100,

            COALESCE(a.AssignedHours_S100, 0)
                - e.PlannedHours_S100
                AS AssignedPlannedVariance_S100,

            COALESCE(l.BillableHours_S100, 0)
                - COALESCE(a.AssignedHours_S100, 0)
                AS BillableAssignedVariance_S100,

            COALESCE(b.BilledHours_S100, 0)
                - COALESCE(l.BillableHours_S100, 0)
                AS BilledBillableVariance_S100

        FROM vw_service_engagement_base e

        LEFT JOIN assignments a
          ON e.ServiceEngagementID
           = a.ServiceEngagementID

        LEFT JOIN labor l
          ON e.ServiceEngagementID
           = l.ServiceEngagementID

        LEFT JOIN billing b
          ON e.ServiceEngagementID
           = b.ServiceEngagementID
        """
    )

    # -------------------------------------------------------------
    # VIEW 07: Labor cost reconstruction
    # -------------------------------------------------------------

    register_view(
        "vw_service_labor_cost_diagnostic",
        "One row per service time entry",
        ["ServiceTimeEntryID"],
        ["vw_service_labor_base"],
        "RESTRICTED_EMPLOYEE",
        """
        WITH calculation AS (
            SELECT
                ServiceTimeEntryID,
                ServiceEngagementAssignmentID,
                ServiceEngagementID,
                EmployeeID,
                WorkDate,
                RecordedHours_S100,
                CostRate_S100,
                RecordedLaborCost_S100,

                CAST(
                    (
                        RecordedHours_S100
                        * CostRate_S100
                        + 50
                    ) / 100
                    AS INTEGER
                ) AS ReconstructedLaborCost_S100

            FROM vw_service_labor_base
        )
        SELECT
            *,
            RecordedLaborCost_S100
                - ReconstructedLaborCost_S100
                AS LaborCostVariance_S100

        FROM calculation
        """
    )

    # -------------------------------------------------------------
    # VIEW 08: Billing formula reconstruction
    # -------------------------------------------------------------

    register_view(
        "vw_service_billing_formula_diagnostic",
        "One row per service billing line",
        ["ServiceBillingLineID"],
        ["vw_service_billing_base"],
        "RESTRICTED_COMMERCIAL",
        """
        WITH calculation AS (
            SELECT
                ServiceBillingLineID,
                ServiceEngagementID,
                SalesInvoiceLineID,
                BilledHours_S100,
                BillingHourlyRate_S100,
                RecordedBilling_S100,

                CAST(
                    (
                        BilledHours_S100
                        * BillingHourlyRate_S100
                        + 50
                    ) / 100
                    AS INTEGER
                ) AS ReconstructedBilling_S100

            FROM vw_service_billing_base
        )
        SELECT
            *,
            RecordedBilling_S100
                - ReconstructedBilling_S100
                AS BillingFormulaVariance_S100

        FROM calculation
        """
    )

    # -------------------------------------------------------------
    # VIEW 09: Time entry billing-period allocation
    # -------------------------------------------------------------

    register_view(
        "vw_service_time_billing_allocation",
        "One row per service time entry",
        ["ServiceTimeEntryID"],
        [
            "vw_service_labor_base",
            "vw_service_billing_base",
        ],
        "RESTRICTED_EMPLOYEE",
        """
        WITH matches AS (
            SELECT
                t.ServiceTimeEntryID,
                COUNT(b.ServiceBillingLineID)
                    AS BillingPeriodMatchCount,
                MIN(b.ServiceBillingLineID)
                    AS CandidateBillingLineID

            FROM vw_service_labor_base t

            LEFT JOIN vw_service_billing_base b
              ON t.ServiceEngagementID
               = b.ServiceEngagementID

             AND DATE(t.WorkDate)
                 BETWEEN DATE(b.BillingPeriodStartDate)
                     AND DATE(b.BillingPeriodEndDate)

            GROUP BY t.ServiceTimeEntryID
        )
        SELECT
            t.ServiceTimeEntryID,
            t.ServiceEngagementID,
            t.WorkDate,
            t.BillingStatus,
            t.BillableHours_S100,
            t.NonBillableHours_S100,
            t.RecordedHours_S100,

            m.BillingPeriodMatchCount,

            CASE
                WHEN m.BillingPeriodMatchCount = 1
                THEN m.CandidateBillingLineID
                ELSE NULL
            END AS AllocatedBillingLineID,

            CASE
                WHEN m.BillingPeriodMatchCount = 0
                    THEN 'UNMATCHED'
                WHEN m.BillingPeriodMatchCount = 1
                    THEN 'UNIQUE'
                ELSE 'AMBIGUOUS'
            END AS AllocationStatus

        FROM vw_service_labor_base t

        JOIN matches m
          ON t.ServiceTimeEntryID
           = m.ServiceTimeEntryID
        """
    )

    # -------------------------------------------------------------
    # VIEW 10: Billing-period reconciliation
    # -------------------------------------------------------------

    register_view(
        "vw_service_billing_period_reconciliation",
        "One row per service billing line",
        ["ServiceBillingLineID"],
        [
            "vw_service_billing_base",
            "vw_service_time_billing_allocation",
        ],
        "RESTRICTED_COMMERCIAL",
        """
        WITH allocated AS (
            SELECT
                AllocatedBillingLineID,
                COUNT(*) AS AllocatedTimeEntryCount,
                SUM(BillableHours_S100)
                    AS AllocatedBillableHours_S100,
                SUM(NonBillableHours_S100)
                    AS AllocatedNonBillableHours_S100

            FROM vw_service_time_billing_allocation

            WHERE AllocationStatus = 'UNIQUE'

            GROUP BY AllocatedBillingLineID
        )
        SELECT
            b.ServiceBillingLineID,
            b.ServiceEngagementID,
            b.BillingPeriodStartDate,
            b.BillingPeriodEndDate,
            b.BilledHours_S100,
            b.RecordedBilling_S100,

            COALESCE(a.AllocatedTimeEntryCount, 0)
                AS AllocatedTimeEntryCount,

            COALESCE(a.AllocatedBillableHours_S100, 0)
                AS AllocatedBillableHours_S100,

            COALESCE(a.AllocatedNonBillableHours_S100, 0)
                AS AllocatedNonBillableHours_S100,

            b.BilledHours_S100
                - COALESCE(
                    a.AllocatedBillableHours_S100,
                    0
                )
                AS BillingHoursVariance_S100

        FROM vw_service_billing_base b

        LEFT JOIN allocated a
          ON b.ServiceBillingLineID
           = a.AllocatedBillingLineID
        """
    )

    # -------------------------------------------------------------
    # VIEW 11: Engagement diagnostic contribution
    # -------------------------------------------------------------

    register_view(
        "vw_service_engagement_contribution",
        "One row per service engagement",
        ["ServiceEngagementID"],
        [
            "vw_service_engagement_base",
            "vw_service_labor_base",
            "vw_service_billing_base",
        ],
        "RESTRICTED_COMMERCIAL",
        """
        WITH labor AS (
            SELECT
                ServiceEngagementID,
                SUM(RecordedLaborCost_S100)
                    AS RecordedLaborCost_S100

            FROM vw_service_labor_base

            GROUP BY ServiceEngagementID
        ),
        billing AS (
            SELECT
                ServiceEngagementID,
                SUM(RecordedBilling_S100)
                    AS RecordedBilling_S100

            FROM vw_service_billing_base

            GROUP BY ServiceEngagementID
        )
        SELECT
            e.ServiceEngagementID,
            e.EngagementStatus,

            COALESCE(b.RecordedBilling_S100, 0)
                AS RecordedBilling_S100,

            COALESCE(l.RecordedLaborCost_S100, 0)
                AS RecordedLaborCost_S100,

            COALESCE(b.RecordedBilling_S100, 0)
                - COALESCE(l.RecordedLaborCost_S100, 0)
                AS DiagnosticContribution_S100,

            CASE
                WHEN COALESCE(
                    b.RecordedBilling_S100, 0
                ) = 0
                THEN NULL

                ELSE
                    1.0 * (
                        b.RecordedBilling_S100
                        - COALESCE(
                            l.RecordedLaborCost_S100, 0
                        )
                    )
                    / b.RecordedBilling_S100

            END AS DiagnosticContributionRatio

        FROM vw_service_engagement_base e

        LEFT JOIN labor l
          ON e.ServiceEngagementID
           = l.ServiceEngagementID

        LEFT JOIN billing b
          ON e.ServiceEngagementID
           = b.ServiceEngagementID
        """
    )

    # -------------------------------------------------------------
    # VIEW 12: Monthly recorded labor
    # -------------------------------------------------------------

    register_view(
        "vw_service_monthly_labor",
        "One row per work month",
        ["WorkMonth"],
        ["vw_service_labor_base"],
        "RESTRICTED_INTERNAL",
        """
        SELECT
            STRFTIME('%Y-%m', WorkDate)
                AS WorkMonth,

            COUNT(*) AS TimeEntryCount,

            COUNT(DISTINCT ServiceEngagementID)
                AS ActiveEngagementCount,

            SUM(BillableHours_S100)
                AS BillableHours_S100,

            SUM(NonBillableHours_S100)
                AS NonBillableHours_S100,

            SUM(RecordedHours_S100)
                AS RecordedHours_S100,

            SUM(RecordedLaborCost_S100)
                AS RecordedLaborCost_S100,

            CASE
                WHEN SUM(RecordedHours_S100) = 0
                THEN NULL

                ELSE
                    1.0 * SUM(BillableHours_S100)
                    / SUM(RecordedHours_S100)

            END AS BillableShareOfRecordedHours

        FROM vw_service_labor_base

        GROUP BY STRFTIME('%Y-%m', WorkDate)
        """
    )

    # -------------------------------------------------------------
    # VIEW 13: Monthly billing-period-end activity
    # -------------------------------------------------------------

    register_view(
        "vw_service_monthly_billing",
        "One row per billing-period-end month",
        ["BillingPeriodEndMonth"],
        ["vw_service_billing_base"],
        "RESTRICTED_COMMERCIAL",
        """
        SELECT
            STRFTIME(
                '%Y-%m',
                BillingPeriodEndDate
            ) AS BillingPeriodEndMonth,

            COUNT(*) AS BillingLineCount,

            COUNT(DISTINCT ServiceEngagementID)
                AS BilledEngagementCount,

            SUM(BilledHours_S100)
                AS BilledHours_S100,

            SUM(RecordedBilling_S100)
                AS RecordedBilling_S100

        FROM vw_service_billing_base

        GROUP BY STRFTIME(
            '%Y-%m',
            BillingPeriodEndDate
        )
        """
    )

    # -------------------------------------------------------------
    # VIEW 14: Assignment role diagnostics
    # -------------------------------------------------------------

    register_view(
        "vw_service_role_diagnostic",
        "One row per observed assigned role",
        ["AssignedRole"],
        ["vw_service_assignment_reconciliation"],
        "RESTRICTED_INTERNAL",
        """
        SELECT
            AssignedRole,
            COUNT(*) AS AssignmentCount,

            COUNT(DISTINCT EmployeeID)
                AS ObservedEmployeeCount,

            SUM(AssignedHours_S100)
                AS AssignedHours_S100,

            SUM(BillableHours_S100)
                AS BillableHours_S100,

            SUM(NonBillableHours_S100)
                AS NonBillableHours_S100,

            SUM(RecordedHours_S100)
                AS RecordedHours_S100,

            SUM(RecordedLaborCost_S100)
                AS RecordedLaborCost_S100,

            SUM(BillableAssignedVariance_S100)
                AS BillableAssignedVariance_S100

        FROM vw_service_assignment_reconciliation

        GROUP BY AssignedRole
        """
    )

    # -------------------------------------------------------------
    # VIEW 15: Operational exception summary
    # -------------------------------------------------------------

    register_view(
        "vw_service_operational_exceptions",
        "One row per diagnostic exception category",
        ["ExceptionCode"],
        [
            "vw_service_assignment_reconciliation",
            "vw_service_labor_cost_diagnostic",
            "vw_service_time_billing_allocation",
            "vw_service_billing_period_reconciliation",
            "vw_service_billing_formula_diagnostic",
        ],
        "RESTRICTED_INTERNAL",
        """
        SELECT
            'SRV-D01' AS ExceptionCode,
            'Assigned versus billable variance'
                AS ExceptionDescription,
            COUNT(*) AS ObservedOccurrences

        FROM vw_service_assignment_reconciliation

        WHERE BillableAssignedVariance_S100 <> 0

        UNION ALL

        SELECT
            'SRV-D02',
            'Recorded labor reconstruction variance',
            COUNT(*)

        FROM vw_service_labor_cost_diagnostic

        WHERE LaborCostVariance_S100 <> 0

        UNION ALL

        SELECT
            'SRV-D03',
            'Unmatched billing-period allocation',
            COUNT(*)

        FROM vw_service_time_billing_allocation

        WHERE AllocationStatus = 'UNMATCHED'

        UNION ALL

        SELECT
            'SRV-D04',
            'Ambiguous billing-period allocation',
            COUNT(*)

        FROM vw_service_time_billing_allocation

        WHERE AllocationStatus = 'AMBIGUOUS'

        UNION ALL

        SELECT
            'SRV-D05',
            'Billing-period hours variance',
            COUNT(*)

        FROM vw_service_billing_period_reconciliation

        WHERE BillingHoursVariance_S100 <> 0

        UNION ALL

        SELECT
            'SRV-D06',
            'Billing formula reconstruction variance',
            COUNT(*)

        FROM vw_service_billing_formula_diagnostic

        WHERE BillingFormulaVariance_S100 <> 0
        """
    )

    # -------------------------------------------------------------
    # VIEW 16: Enterprise service overview
    # -------------------------------------------------------------

    register_view(
        "vw_service_enterprise_overview",
        "One row for the observed service population",
        ["SummaryID"],
        [
            "vw_service_engagement_hours",
            "vw_service_engagement_contribution",
        ],
        "RESTRICTED_INTERNAL",
        """
        WITH hours AS (
            SELECT
                COUNT(*) AS EngagementCount,
                SUM(AssignmentCount)
                    AS AssignmentCount,
                SUM(TimeEntryCount)
                    AS TimeEntryCount,
                SUM(BillingLineCount)
                    AS BillingLineCount,
                SUM(PlannedHours_S100)
                    AS PlannedHours_S100,
                SUM(AssignedHours_S100)
                    AS AssignedHours_S100,
                SUM(BillableHours_S100)
                    AS BillableHours_S100,
                SUM(NonBillableHours_S100)
                    AS NonBillableHours_S100,
                SUM(RecordedHours_S100)
                    AS RecordedHours_S100,
                SUM(BilledHours_S100)
                    AS BilledHours_S100

            FROM vw_service_engagement_hours
        ),
        amounts AS (
            SELECT
                SUM(RecordedBilling_S100)
                    AS RecordedBilling_S100,
                SUM(RecordedLaborCost_S100)
                    AS RecordedLaborCost_S100,
                SUM(DiagnosticContribution_S100)
                    AS DiagnosticContribution_S100

            FROM vw_service_engagement_contribution
        )
        SELECT
            1 AS SummaryID,
            h.*,
            a.*,

            CASE
                WHEN h.RecordedHours_S100 = 0
                THEN NULL

                ELSE
                    1.0 * h.BillableHours_S100
                    / h.RecordedHours_S100

            END AS BillableShareOfRecordedHours,

            CASE
                WHEN a.RecordedBilling_S100 = 0
                THEN NULL

                ELSE
                    1.0 * a.DiagnosticContribution_S100
                    / a.RecordedBilling_S100

            END AS DiagnosticContributionRatio

        FROM hours h

        CROSS JOIN amounts a
        """
    )

    control(
        "Registered service SQL views",
        EXPECTED_NEW_VIEWS,
        len(SQL_REGISTRY)
    )

    log(
        f"Registered {len(SQL_REGISTRY)} "
        "service analytical views."
    )


# =====================================================================
# 13. CREATE SQL VIEWS
# =====================================================================

def create_sql_views(connection):

    phase("10. Transactional SQL view creation")

    existing = set(
        object_names(connection, "view")
    )

    for name, specification in SQL_REGISTRY.items():

        control(
            f"New SQL view name: {name}",
            False,
            name in existing
        )

        for dependency in specification["Dependencies"]:

            control(
                f"Dependency exists: {name} -> {dependency}",
                1,
                scalar(
                    connection,
                    """
                    SELECT COUNT(*)
                    FROM sqlite_master
                    WHERE name = ?
                      AND type IN ('table', 'view')
                    """,
                    (dependency,)
                )
            )

            VIEW_DEPENDENCIES.append({
                "View": name,
                "Dependency": dependency,
            })

        sql = (
            f"CREATE VIEW {qi(name)} AS\n"
            + specification["SQL"]
        )

        connection.execute(sql)

        definition = scalar(
            connection,
            """
            SELECT sql
            FROM sqlite_master
            WHERE type = 'view'
              AND name = ?
            """,
            (name,)
        )

        VIEW_DEFINITIONS.append({
            "View": name,
            "SQL_Definition": definition,
            "Definition_SHA256":
                text_sha256(definition),
        })

        log(f"Created: {name}")

    control(
        "Total enterprise SQL views",
        EXPECTED_EXISTING_VIEWS
        + EXPECTED_NEW_VIEWS,
        len(object_names(connection, "view"))
    )


# =====================================================================
# 14. VIEW INVENTORY AND GRAIN VALIDATION
# =====================================================================

def validate_view_grains(connection):

    phase("11. SQL view inventory and grain validation")

    expected_counts = {
        "vw_service_engagement_base": 239,
        "vw_service_assignment_base": 561,
        "vw_service_labor_base": 2872,
        "vw_service_billing_base": 439,
        "vw_service_assignment_reconciliation": 561,
        "vw_service_engagement_hours": 239,
        "vw_service_labor_cost_diagnostic": 2872,
        "vw_service_billing_formula_diagnostic": 439,
        "vw_service_time_billing_allocation": 2872,
        "vw_service_billing_period_reconciliation": 439,
        "vw_service_engagement_contribution": 239,
        "vw_service_role_diagnostic": 3,
        "vw_service_operational_exceptions": 6,
        "vw_service_enterprise_overview": 1,
    }

    for name, specification in SQL_REGISTRY.items():

        row_count = scalar(
            connection,
            f"SELECT COUNT(*) FROM {qi(name)}"
        )

        columns = [
            dict(row)
            for row in connection.execute(
                f"PRAGMA table_info({qi(name)})"
            )
        ]

        if name in expected_counts:

            control(
                f"View record count: {name}",
                expected_counts[name],
                row_count
            )

        keys = specification["Keys"]

        key_sql = ", ".join(
            qi(key)
            for key in keys
        )

        null_sql = " OR ".join(
            f"{qi(key)} IS NULL"
            for key in keys
        )

        null_keys = scalar(
            connection,
            f"""
            SELECT COUNT(*)
            FROM {qi(name)}
            WHERE {null_sql}
            """
        )

        duplicate_keys = scalar(
            connection,
            f"""
            SELECT COUNT(*)
            FROM (
                SELECT {key_sql}
                FROM {qi(name)}
                GROUP BY {key_sql}
                HAVING COUNT(*) > 1
            )
            """
        )

        control(
            f"Null analytical keys: {name}",
            0,
            null_keys
        )

        control(
            f"Duplicate analytical keys: {name}",
            0,
            duplicate_keys
        )

        VIEW_INVENTORY.append({
            "View": name,
            "Grain": specification["Grain"],
            "Rows": row_count,
            "Columns": len(columns),
            "Classification":
                specification["Classification"],
            "Key_Columns": keys,
        })

        GRAIN_CONTROLS.append({
            "View": name,
            "Rows": row_count,
            "Null_Keys": null_keys,
            "Duplicate_Keys": duplicate_keys,
            "Passed": (
                null_keys == 0
                and duplicate_keys == 0
            ),
        })

        for column in columns:

            VIEW_COLUMNS.append({
                "View": name,
                "Column": column["name"],
                "Declared_Type": column["type"],
                "Ordinal": column["cid"],
            })

        log(
            f"Validated grain: {name}; "
            f"{row_count:,} rows; "
            f"{len(columns)} columns"
        )


# =====================================================================
# 15. SOURCE-TO-VIEW NUMERICAL COMPARISON
# =====================================================================

def validate_base_values(connection):

    phase("12. Base view numerical equivalence")

    specifications = [
        (
            "ServiceEngagement",
            "vw_service_engagement_base",
            "ServiceEngagementID",
            {
                "PlannedHours": "PlannedHours_S100",
                "HourlyRate": "EngagementHourlyRate_S100",
            }
        ),
        (
            "ServiceEngagementAssignment",
            "vw_service_assignment_base",
            "ServiceEngagementAssignmentID",
            {
                "AssignedHours": "AssignedHours_S100",
            }
        ),
        (
            "ServiceTimeEntry",
            "vw_service_labor_base",
            "ServiceTimeEntryID",
            {
                "BillableHours": "BillableHours_S100",
                "NonBillableHours":
                    "NonBillableHours_S100",
                "CostRateUsed": "CostRate_S100",
                "ExtendedCost":
                    "RecordedLaborCost_S100",
            }
        ),
        (
            "ServiceBillingLine",
            "vw_service_billing_base",
            "ServiceBillingLineID",
            {
                "BilledHours": "BilledHours_S100",
                "HourlyRate": "BillingHourlyRate_S100",
                "LineAmount": "RecordedBilling_S100",
            }
        ),
    ]

    total_positions = 0

    for table, view, key, fields in specifications:

        source = {
            row[key]: dict(row)
            for row in connection.execute(
                f"SELECT * FROM {qi(table)}"
            )
        }

        observed = {
            row[key]: dict(row)
            for row in connection.execute(
                f"SELECT * FROM {qi(view)}"
            )
        }

        control(
            f"Source/view key agreement: {view}",
            True,
            set(source) == set(observed)
        )

        for source_column, view_column in fields.items():

            differences = 0

            for identifier in source:

                expected = exact_s100(
                    source[identifier][source_column]
                )

                actual = observed[
                    identifier
                ][view_column]

                differences += int(
                    type(actual) is not int
                    or expected != actual
                )

            total_positions += len(source)

            SOURCE_COMPARISONS.append({
                "Source_Table": table,
                "Source_Column": source_column,
                "View": view,
                "View_Column": view_column,
                "Cells_Compared": len(source),
                "Differences": differences,
            })

            control(
                f"Numerical agreement: {view}.{view_column}",
                0,
                differences
            )

    control(
        "Base numerical positions compared",
        13844,
        total_positions
    )


# =====================================================================
# 16. AGGREGATION AND RECONCILIATION CONTROLS
# =====================================================================

def numerical_control(name, expected, actual):

    NUMERICAL_CONTROLS.append({
        "Measure": name,
        "Expected": expected,
        "Actual": actual,
        "Passed": expected == actual,
    })

    control(
        name,
        expected,
        actual
    )


def validate_aggregations(connection):

    phase("13. Numerical and reconciliation controls")

    overview = dict(
        connection.execute("""
            SELECT *
            FROM vw_service_enterprise_overview
        """).fetchone()
    )

    for field, expected in EXPECTED_TOTALS.items():

        numerical_control(
            f"Enterprise service total: {field}",
            expected,
            overview[field]
        )

    for field, expected in {
        "EngagementCount": 239,
        "AssignmentCount": 561,
        "TimeEntryCount": 2872,
        "BillingLineCount": 439,
    }.items():

        numerical_control(
            f"Enterprise service count: {field}",
            expected,
            overview[field]
        )

    tests = [
        (
            "Assignment billable variances",
            1,
            """
            SELECT COUNT(*)
            FROM vw_service_assignment_reconciliation
            WHERE BillableAssignedVariance_S100 <> 0
            """
        ),
        (
            "Completed assignment billable variances",
            0,
            """
            SELECT COUNT(*)
            FROM vw_service_assignment_reconciliation
            WHERE AssignmentStatus = 'Completed'
              AND BillableAssignedVariance_S100 <> 0
            """
        ),
        (
            "Assigned versus recorded variances",
            560,
            """
            SELECT COUNT(*)
            FROM vw_service_assignment_reconciliation
            WHERE RecordedAssignedVariance_S100 <> 0
            """
        ),
        (
            "Total assigned-to-billable variance",
            -1705,
            """
            SELECT SUM(BillableAssignedVariance_S100)
            FROM vw_service_assignment_reconciliation
            """
        ),
        (
            "Engagement planned assignment variances",
            0,
            """
            SELECT COUNT(*)
            FROM vw_service_engagement_hours
            WHERE AssignedPlannedVariance_S100 <> 0
            """
        ),
        (
            "Engagement billed billable variances",
            0,
            """
            SELECT COUNT(*)
            FROM vw_service_engagement_hours
            WHERE BilledBillableVariance_S100 <> 0
            """
        ),
        (
            "Labor reconstruction differences",
            14,
            """
            SELECT COUNT(*)
            FROM vw_service_labor_cost_diagnostic
            WHERE LaborCostVariance_S100 <> 0
            """
        ),
        (
            "Signed labor reconstruction variance",
            -14,
            """
            SELECT SUM(LaborCostVariance_S100)
            FROM vw_service_labor_cost_diagnostic
            """
        ),
        (
            "Absolute labor reconstruction variance",
            14,
            """
            SELECT SUM(ABS(LaborCostVariance_S100))
            FROM vw_service_labor_cost_diagnostic
            """
        ),
        (
            "Billing formula differences",
            0,
            """
            SELECT COUNT(*)
            FROM vw_service_billing_formula_diagnostic
            WHERE BillingFormulaVariance_S100 <> 0
            """
        ),
        (
            "Unique billing-period allocations",
            2871,
            """
            SELECT COUNT(*)
            FROM vw_service_time_billing_allocation
            WHERE AllocationStatus = 'UNIQUE'
            """
        ),
        (
            "Unmatched billing-period allocations",
            1,
            """
            SELECT COUNT(*)
            FROM vw_service_time_billing_allocation
            WHERE AllocationStatus = 'UNMATCHED'
            """
        ),
        (
            "Ambiguous billing-period allocations",
            0,
            """
            SELECT COUNT(*)
            FROM vw_service_time_billing_allocation
            WHERE AllocationStatus = 'AMBIGUOUS'
            """
        ),
        (
            "Unmatched billable hours",
            0,
            """
            SELECT COALESCE(SUM(BillableHours_S100), 0)
            FROM vw_service_time_billing_allocation
            WHERE AllocationStatus = 'UNMATCHED'
            """
        ),
        (
            "Unmatched nonbillable hours",
            0,
            """
            SELECT COALESCE(SUM(NonBillableHours_S100), 0)
            FROM vw_service_time_billing_allocation
            WHERE AllocationStatus = 'UNMATCHED'
            """
        ),
        (
            "Billing-period reconciliation differences",
            0,
            """
            SELECT COUNT(*)
            FROM vw_service_billing_period_reconciliation
            WHERE BillingHoursVariance_S100 <> 0
            """
        ),
        (
            "Derived recorded hours differences",
            0,
            """
            SELECT COUNT(*)
            FROM vw_service_labor_base
            WHERE RecordedHours_S100 <>
                BillableHours_S100
                + NonBillableHours_S100
            """
        ),
    ]

    for name, expected, sql in tests:

        numerical_control(
            name,
            expected,
            scalar(connection, sql)
        )

    for view, fields in {
        "vw_service_monthly_labor": [
            "BillableHours_S100",
            "NonBillableHours_S100",
            "RecordedHours_S100",
            "RecordedLaborCost_S100",
        ],
        "vw_service_monthly_billing": [
            "BilledHours_S100",
            "RecordedBilling_S100",
        ],
        "vw_service_role_diagnostic": [
            "AssignedHours_S100",
            "BillableHours_S100",
            "NonBillableHours_S100",
            "RecordedHours_S100",
            "RecordedLaborCost_S100",
        ],
    }.items():

        for field in fields:

            actual = scalar(
                connection,
                f"""
                SELECT SUM({qi(field)})
                FROM {qi(view)}
                """
            )

            numerical_control(
                f"Aggregation reconciliation: {view}.{field}",
                EXPECTED_TOTALS[field],
                actual
            )

    log("Service numerical controls completed.")


# =====================================================================
# 17. EXACT SOURCE TABLE PRESERVATION
# =====================================================================

def row_fingerprint(row):

    digest = hashlib.sha256()

    for value in row:

        if value is None:

            encoded = b"N"

        elif isinstance(value, int):

            encoded = (
                b"I"
                + str(value).encode("ascii")
            )

        elif isinstance(value, float):

            encoded = (
                b"F"
                + value.hex().encode("ascii")
            )

        elif isinstance(value, bytes):

            encoded = b"B" + value

        elif isinstance(value, str):

            encoded = (
                b"T"
                + value.encode("utf-8")
            )

        else:

            raise TypeError(
                "Unsupported SQLite value type"
            )

        digest.update(
            len(encoded).to_bytes(
                8,
                byteorder="big"
            )
        )

        digest.update(encoded)

    return digest.digest()


def table_multiset(connection, table):

    return Counter(
        row_fingerprint(row)
        for row in connection.execute(
            f"SELECT * FROM {qi(table)}"
        )
    )


def verify_source_preservation(
    production_connection,
    development_connection
):

    global SOURCE_PRESERVED

    phase("14. Enterprise source table preservation")

    source_tables = object_names(
        production_connection,
        "table"
    )

    candidate_tables = object_names(
        development_connection,
        "table"
    )

    control(
        "Source table inventory unchanged",
        source_tables,
        candidate_tables
    )

    total_records = 0

    for table in source_tables:

        expected = table_multiset(
            production_connection,
            table
        )

        actual = table_multiset(
            development_connection,
            table
        )

        source_rows = sum(
            expected.values()
        )

        candidate_rows = sum(
            actual.values()
        )

        control(
            f"Source row count preserved: {table}",
            source_rows,
            candidate_rows
        )

        control(
            f"Source row fingerprints preserved: {table}",
            True,
            expected == actual
        )

        total_records += source_rows

        log(
            f"Source preserved: {table}; "
            f"{source_rows:,} records"
        )

    control(
        "Total source records compared",
        EXPECTED_RECORDS,
        total_records
    )

    SOURCE_PRESERVED = True


# =====================================================================
# 18. EXISTING SCHEMA PRESERVATION
# =====================================================================

def verify_schema_preservation(
    connection,
    original_schema
):

    global EXISTING_SCHEMA_PRESERVED

    phase("15. Existing SQL schema preservation")

    current_schema = schema_snapshot(
        connection
    )

    for key, expected in original_schema.items():

        control(
            f"Existing schema preserved: {key[1]}",
            expected,
            current_schema.get(key)
        )

    added = set(current_schema) - set(original_schema)

    expected_added = {
        ("view", name)
        for name in SQL_REGISTRY
    }

    control(
        "Only registered service views added",
        True,
        added == expected_added
    )

    control(
        "Candidate integrity",
        ["ok"],
        [
            row[0]
            for row in connection.execute(
                "PRAGMA integrity_check"
            )
        ]
    )

    control(
        "Candidate foreign key violations",
        0,
        len(list(connection.execute(
            "PRAGMA foreign_key_check"
        )))
    )

    EXISTING_SCHEMA_PRESERVED = True


# =====================================================================
# 19. GOVERNANCE REGISTRATION
# =====================================================================

def register_governance():

    phase("16. Service analytical governance")

    rules = {
        "Production database preserved": True,
        "Existing SQL definitions preserved": True,
        "Isolated development database used": True,
        "Source numerical precision validated": True,
        "Fixed-point analytical aggregation used": True,
        "Recorded labor costs preserved": True,
        "Labor reconstruction variance disclosed": True,
        "Assignment planned and actual measures separated": True,
        "Billing allocation ambiguity assessed": True,
        "Cross-grain double counting controlled": True,
        "Billing amounts are recognized revenue": False,
        "Diagnostic contribution is full profitability": False,
        "Billable share is employee utilization": False,
        "Currency confirmed": False,
        "Monetary unit confirmed": False,
        "Historical rounding algorithm confirmed": False,
        "Business rounding policy approved": False,
        "Service to general ledger reconciled": False,
        "Billing lifecycle semantics approved": False,
        "Historical source completeness certified": False,
        "Monthly accounting basis approved": False,
        "Employee-level analytical export approved": False,
        "Customer-level analytical export approved": False,
        "Operating system permissions verified": False,
        "Anonymization certified": False,
        "Independent source validation completed": False,
        "Independent aggregation validation completed": False,
        "Business KPI certification completed": False,
        "Business approval completed": False,
        "Production promotion completed": False,
        "Public release approved": False,
    }

    for rule, status in rules.items():

        GOVERNANCE.append({
            "Rule": rule,
            "Status": status,
        })

    control(
        "Governance rules registered",
        31,
        len(GOVERNANCE)
    )


# =====================================================================
# 20. DATABASE AND FILE PRESERVATION
# =====================================================================

def verify_preservation():

    phase("17. Final database and evidence preservation")

    DATABASE_PRESERVATION.clear()
    FILE_PRESERVATION.clear()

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
        "Changed protected historical files",
        0,
        sum(
            not row["Unchanged"]
            for row in FILE_PRESERVATION
        )
    )

    if CANDIDATE_COMMITTED:

        control(
            "Protected database coverage",
            10,
            len(DATABASE_PRESERVATION)
        )

        control(
            "Protected historical file coverage",
            74,
            len(FILE_PRESERVATION)
        )

        for path in DATABASE_BEFORE:

            check_sidecars(path)

    log("Preservation verification completed.")


# =====================================================================
# 21. CONTROLLED DEVELOPMENT PUBLICATION
# =====================================================================

def publish_development():

    global DEVELOPMENT_PUBLISHED
    global DEVELOPMENT_SHA256

    phase("18. Controlled development database publication")

    control(
        "Candidate transaction committed",
        True,
        CANDIDATE_COMMITTED
    )

    control(
        "Source preservation completed",
        True,
        SOURCE_PRESERVED
    )

    control(
        "Existing schema preserved",
        True,
        EXISTING_SCHEMA_PRESERVED
    )

    check_sidecars(CANDIDATE)

    expected_hash = sha256(CANDIDATE)

    control(
        "Development destination remains unused",
        False,
        DEVELOPMENT.exists()
    )

    # Exclusive creation prevents overwriting an
    # existing development database.

    created = False

    try:

        with DEVELOPMENT.open("xb") as destination:

            created = True

            with CANDIDATE.open("rb") as source:

                shutil.copyfileobj(
                    source,
                    destination,
                    length=1024 * 1024
                )

            destination.flush()
            os.fsync(destination.fileno())

        DEVELOPMENT_SHA256 = sha256(
            DEVELOPMENT
        )

        control(
            "Published development fingerprint",
            expected_hash,
            DEVELOPMENT_SHA256
        )

        connection = connect_readonly(
            DEVELOPMENT
        )

        try:

            control(
                "Published development tables",
                EXPECTED_TABLES,
                len(object_names(connection, "table"))
            )

            control(
                "Published development views",
                EXPECTED_EXISTING_VIEWS
                + EXPECTED_NEW_VIEWS,
                len(object_names(connection, "view"))
            )

            control(
                "Published development integrity",
                ["ok"],
                [
                    row[0]
                    for row in connection.execute(
                        "PRAGMA integrity_check"
                    )
                ]
            )

        finally:

            connection.close()

        control(
            "Published database fingerprint unchanged",
            expected_hash,
            sha256(DEVELOPMENT)
        )

        control(
            "Production database remains unchanged",
            PRODUCTION_SHA256,
            sha256(PRODUCTION)
        )

        DEVELOPMENT_PUBLISHED = True

    except Exception:

        if created and DEVELOPMENT.exists():

            DEVELOPMENT.unlink()

        raise

    log(
        "Service development database "
        "published successfully."
    )


# =====================================================================
# 22. REPORT GENERATION
# =====================================================================

def generate_reports():

    phase("19. SQL development report generation")

    reports = {
        "1089_service_sql_development_evidence.json":
            EVIDENCE,

        "1090_service_sql_view_inventory.json":
            VIEW_INVENTORY,

        "1091_service_sql_column_inventory.json":
            VIEW_COLUMNS,

        "1092_service_sql_dependencies.json":
            VIEW_DEPENDENCIES,

        "1093_service_sql_definitions.json":
            VIEW_DEFINITIONS,

        "1094_service_sql_base_value_validation.json":
            SOURCE_COMPARISONS,

        "1095_service_sql_numerical_controls.json":
            NUMERICAL_CONTROLS,

        "1096_service_sql_grain_validation.json":
            GRAIN_CONTROLS,

        "1097_service_sql_governance.json":
            GOVERNANCE,

        "1098_service_sql_database_preservation.json":
            DATABASE_PRESERVATION,

        "1099_service_sql_file_preservation.json":
            FILE_PRESERVATION,
    }

    for filename, data in reports.items():

        write_report(
            filename,
            data
        )

    sql_path = (
        ARCHIVE
        / "service_management_views.sql"
    )

    with sql_path.open(
        "w",
        encoding="utf-8"
    ) as handle:

        handle.write(
            "-- Service Management SQL analytical layer\n"
            "-- Apply only to an authenticated "
            "development database.\n\n"
        )

        handle.write("BEGIN TRANSACTION;\n\n")

        for name, specification in SQL_REGISTRY.items():

            handle.write(
                f"-- {specification['Grain']}\n"
                f"CREATE VIEW {qi(name)} AS\n"
                f"{specification['SQL']};\n\n"
            )

        handle.write("COMMIT;\n")

    REPORT_HASHES[
        sql_path.name
    ] = sha256(sql_path)

    log("Supporting development reports written.")

    write_report(
        "1100_service_sql_development_controls.json",
        CONTROLS
    )

    write_report(
        "1101_service_sql_development_events.json",
        EVENTS
    )


# =====================================================================
# 23. FINAL SUMMARY
# =====================================================================

def generate_summary():

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    database_preserved = (
        len(DATABASE_PRESERVATION) == 10
        and all(
            row["Unchanged"]
            for row in DATABASE_PRESERVATION
        )
    )

    files_preserved = (
        len(FILE_PRESERVATION) == 74
        and all(
            row["Unchanged"]
            for row in FILE_PRESERVATION
        )
    )

    passed = (
        ERROR is None
        and failed == 0
        and CANDIDATE_COMMITTED
        and DEVELOPMENT_PUBLISHED
        and SOURCE_PRESERVED
        and EXISTING_SCHEMA_PRESERVED
        and database_preserved
        and files_preserved
        and len(VIEW_INVENTORY)
            == EXPECTED_NEW_VIEWS
        and len(GRAIN_CONTROLS)
            == EXPECTED_NEW_VIEWS
        and sum(
            row["Cells_Compared"]
            for row in SOURCE_COMPARISONS
        ) == 13844
        and sum(
            row["Differences"]
            for row in SOURCE_COMPARISONS
        ) == 0
    )

    summary = {
        "Run_ID": RUN_ID,
        "Script": SCRIPT,
        "Version": VERSION,

        "Previous_Run_ID": PREVIOUS_RUN_ID,
        "Previous_Summary_SHA256": PREVIOUS_SHA256,

        "Production_SHA256": PRODUCTION_SHA256,
        "Development_SHA256": DEVELOPMENT_SHA256,

        "Controls_Assessed": len(CONTROLS),
        "Controls_Passed": len(CONTROLS) - failed,
        "Controls_Failed": failed,

        "Historical_Evidence_Files":
            len(FILE_PRESERVATION),

        "Protected_Databases":
            len(DATABASE_PRESERVATION),

        "Enterprise_Tables":
            EXPECTED_TABLES
            if SOURCE_PRESERVED else None,

        "Enterprise_Source_And_Audit_Records":
            EXPECTED_RECORDS
            if SOURCE_PRESERVED else None,

        "Existing_Enterprise_SQL_Views":
            EXPECTED_EXISTING_VIEWS
            if EXISTING_SCHEMA_PRESERVED else None,

        "Service_SQL_Views_Registered":
            len(SQL_REGISTRY),

        "Service_SQL_Views_Validated":
            len(VIEW_INVENTORY),

        "Service_SQL_Views_Committed":
            len(SQL_REGISTRY)
            if CANDIDATE_COMMITTED else 0,

        "Total_Development_SQL_Views":
            EXPECTED_EXISTING_VIEWS
            + EXPECTED_NEW_VIEWS
            if DEVELOPMENT_PUBLISHED else None,

        "Service_Analytical_Columns":
            len(VIEW_COLUMNS),

        "Service_Analytical_Rows":
            sum(
                row["Rows"]
                for row in VIEW_INVENTORY
            ),

        "Service_Analytical_Cells":
            sum(
                row["Rows"] * row["Columns"]
                for row in VIEW_INVENTORY
            ),

        "Dependency_Records":
            len(VIEW_DEPENDENCIES),

        "Base_Numerical_Columns_Validated":
            len(SOURCE_COMPARISONS),

        "Base_Numerical_Positions_Validated":
            sum(
                row["Cells_Compared"]
                for row in SOURCE_COMPARISONS
            ),

        "Base_Numerical_Differences":
            sum(
                row["Differences"]
                for row in SOURCE_COMPARISONS
            ),

        "Numerical_Controls":
            len(NUMERICAL_CONTROLS),

        "Numerical_Control_Failures":
            sum(
                not row["Passed"]
                for row in NUMERICAL_CONTROLS
            ),

        "Analytical_Grains_Validated":
            len(GRAIN_CONTROLS),

        "Analytical_Null_Keys":
            sum(
                row["Null_Keys"]
                for row in GRAIN_CONTROLS
            ),

        "Analytical_Duplicate_Keys":
            sum(
                row["Duplicate_Keys"]
                for row in GRAIN_CONTROLS
            ),

        "Governance_Rules":
            len(GOVERNANCE),

        "All_Protected_Databases_Unchanged":
            database_preserved,

        "All_Protected_Files_Unchanged":
            files_preserved,

        "Enterprise_Source_Preserved":
            SOURCE_PRESERVED,

        "Existing_SQL_Definitions_Preserved":
            EXISTING_SCHEMA_PRESERVED,

        "Source_Data_Modifications": 0,
        "Existing_SQL_View_Modifications": 0,
        "New_Foreign_Keys": 0,

        "Employee_Level_Records_Exported": 0,
        "Customer_Level_Records_Exported": 0,

        "Currency_Confirmed": False,
        "Monetary_Unit_Confirmed": False,
        "Historical_Rounding_Algorithm_Confirmed": False,
        "Business_Rounding_Policy_Approved": False,
        "Service_Profitability_Certified": False,
        "Service_To_Finance_Reconciled": False,
        "Employee_Utilization_Certified": False,
        "Business_KPIs_Certified": 0,
        "Business_Approval_Completed": False,
        "Public_Release_Approved": False,

        "Candidate_Transaction_Committed":
            CANDIDATE_COMMITTED,

        "Development_Database_Published":
            DEVELOPMENT_PUBLISHED,

        "Service_SQL_Development_Passed":
            passed,

        "Ready_For_Independent_Evidence_Review":
            passed,

        "Ready_For_Script_49C1":
            passed,

        "Production_Database_Promoted":
            False,

        "Execution_Error": ERROR,
        "Execution_Time_Seconds": elapsed(),

        "Archive": str(ARCHIVE),

        "Candidate_Database": str(CANDIDATE),

        "Development_Database":
            str(DEVELOPMENT)
            if DEVELOPMENT_PUBLISHED else None,

        "Report_SHA256": dict(REPORT_HASHES),
    }

    path = (
        ARCHIVE
        / "1102_service_sql_development_summary.json"
    )

    with path.open(
        "w",
        encoding="utf-8"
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
        "SERVICE MANAGEMENT SQL DEVELOPMENT COMPLETION"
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


# =====================================================================
# 24. MAIN EXECUTION
# =====================================================================

def main():

    global ERROR
    global CANDIDATE_COMMITTED

    production_connection = None
    candidate_connection = None

    passed = False

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False
    )

    try:

        preflight()

        authenticate_previous()

        protect_historical_files()

        protect_databases()

        production_connection = connect_readonly(
            PRODUCTION
        )

        original_schema = verify_baseline(
            production_connection
        )

        validate_source_columns(
            production_connection
        )

        validate_source_precision(
            production_connection
        )

        create_candidate()

        build_sql_registry()

        candidate_connection = sqlite3.connect(
            str(CANDIDATE),
            timeout=30
        )

        candidate_connection.row_factory = sqlite3.Row

        candidate_connection.execute(
            "PRAGMA foreign_keys = ON"
        )

        candidate_connection.execute(
            "PRAGMA journal_mode = DELETE"
        )

        candidate_connection.execute(
            "PRAGMA synchronous = FULL"
        )

        candidate_connection.execute(
            "BEGIN IMMEDIATE"
        )

        create_sql_views(
            candidate_connection
        )

        validate_view_grains(
            candidate_connection
        )

        validate_base_values(
            candidate_connection
        )

        validate_aggregations(
            candidate_connection
        )

        verify_source_preservation(
            production_connection,
            candidate_connection
        )

        verify_schema_preservation(
            candidate_connection,
            original_schema
        )

        register_governance()

        candidate_connection.commit()

        CANDIDATE_COMMITTED = True

        candidate_connection.close()
        candidate_connection = None

        production_connection.close()
        production_connection = None

        verify_preservation()

        publish_development()

        verify_preservation()

    except Exception as exception:

        ERROR = (
            f"{type(exception).__name__}: "
            f"{exception}"
        )

        log(ERROR)

        with (
            ARCHIVE / "execution_error.txt"
        ).open(
            "w",
            encoding="utf-8"
        ) as handle:

            handle.write(
                traceback.format_exc()
            )

    finally:

        if candidate_connection is not None:

            try:

                candidate_connection.rollback()

            finally:

                candidate_connection.close()

        if production_connection is not None:

            production_connection.close()

        if ERROR is not None:

            try:

                verify_preservation()

            except Exception as exception:

                ERROR += (
                    "; Preservation error: "
                    + str(exception)
                )

                log(ERROR)

        try:

            generate_reports()

            passed = generate_summary()

        finally:

            if LOCK_ACQUIRED:

                LOCK.unlink(
                    missing_ok=True
                )

    if not passed:

        raise SystemExit(1)


if __name__ == "__main__":

    main()
