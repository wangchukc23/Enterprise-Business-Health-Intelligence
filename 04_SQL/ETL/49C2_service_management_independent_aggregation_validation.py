
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
Charles River Home Furnishings

Script 49C2
Independent Service Management Aggregation
and Reconciliation Validation

Version: 1.0

Purpose:
    Independently reconstruct and validate the remaining
    nine Service Management analytical views.

Method:
    Python aggregation from original production source tables.
    Exact scale-100 integer arithmetic for numerical amounts.
    Decimal-based reference calculations for ratios.
    Complete cell-by-cell comparison with development views.

Safety:
    All databases remain read-only.
    No source data or SQL definitions are modified.
    No production promotion is performed.
    No employee-level or customer-level records are exported.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sqlite3
import sys
import time

from collections import Counter, defaultdict
from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP, localcontext
from pathlib import Path


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

SCRIPT = "49C2"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DATABASE_DIR = ROOT / "04_SQL" / "Database"
DEVELOPMENT_DIR = DATABASE_DIR / "Development"
BACKUP_DIR = DATABASE_DIR / "Backups"

PRODUCTION_DB = (
    DATABASE_DIR / "enterprise_business_health.db"
)

DEVELOPMENT_DB = (
    DEVELOPMENT_DIR
    / "enterprise_business_health_service_dev.db"
)

PREVIOUS_RUN_ID = "20261213_140834_275935"

PREVIOUS_ARCHIVE = (
    BACKUP_DIR
    / "Service_Management_Independent_Source_Validation_Runs"
    / PREVIOUS_RUN_ID
)

PREVIOUS_SUMMARY = (
    PREVIOUS_ARCHIVE
    / "1114_service_independent_source_summary.json"
)

PREVIOUS_SUMMARY_SHA256 = (
    "FDBDCC09CD9D0DD8546C3B37DD2331EBD"
    "9FE0883AE258AB08A48A9116656CB5F"
)

DEVELOPMENT_ARCHIVE = (
    BACKUP_DIR
    / "Service_Management_SQL_Development_Runs"
    / "20261213_135319_790089"
)

PRODUCTION_SHA256 = (
    "2267A169252079702BE02C02DAF7230C5"
    "B66EC13FF7CA65580AA2C8BC6638A81"
)

DEVELOPMENT_SHA256 = (
    "FED032A4D6BF040637E0C0CDC765C18CA"
    "14D68CF4FC2D920C290E7397AC63427"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    BACKUP_DIR
    / "Service_Management_Independent_Aggregation_Validation_Runs"
    / RUN_ID
)

LOCK_FILE = (
    DATABASE_DIR
    / "49C2_service_independent_aggregation_validation.lock"
)

EXPECTED_TABLES = 85
EXPECTED_RECORDS = 2270350

EXPECTED_PRODUCTION_VIEWS = 148
EXPECTED_DEVELOPMENT_VIEWS = 164

EXPECTED_SOURCE_COUNTS = {
    "ServiceEngagement": 239,
    "ServiceEngagementAssignment": 561,
    "ServiceTimeEntry": 2872,
    "ServiceBillingLine": 439,
}

EXPECTED_VIEW_COUNTS = {
    "vw_service_assignment_reconciliation": 561,
    "vw_service_engagement_hours": 239,
    "vw_service_billing_period_reconciliation": 439,
    "vw_service_engagement_contribution": 239,
    "vw_service_monthly_labor": 36,
    "vw_service_monthly_billing": 36,
    "vw_service_role_diagnostic": 3,
    "vw_service_operational_exceptions": 6,
    "vw_service_enterprise_overview": 1,
}

EXPECTED_VIEW_COLUMNS = {
    "vw_service_assignment_reconciliation": 13,
    "vw_service_engagement_hours": 14,
    "vw_service_billing_period_reconciliation": 10,
    "vw_service_engagement_contribution": 6,
    "vw_service_monthly_labor": 8,
    "vw_service_monthly_billing": 5,
    "vw_service_role_diagnostic": 9,
    "vw_service_operational_exceptions": 3,
    "vw_service_enterprise_overview": 16,
}

EXPECTED_VIEW_KEYS = {
    "vw_service_assignment_reconciliation":
        "ServiceEngagementAssignmentID",

    "vw_service_engagement_hours":
        "ServiceEngagementID",

    "vw_service_billing_period_reconciliation":
        "ServiceBillingLineID",

    "vw_service_engagement_contribution":
        "ServiceEngagementID",

    "vw_service_monthly_labor":
        "WorkMonth",

    "vw_service_monthly_billing":
        "BillingPeriodEndMonth",

    "vw_service_role_diagnostic":
        "AssignedRole",

    "vw_service_operational_exceptions":
        "ExceptionCode",

    "vw_service_enterprise_overview":
        "SummaryID",
}

RATIO_COLUMNS = {
    "DiagnosticContributionRatio",
    "BillableShareOfRecordedHours",
}

# Maximum permitted absolute difference for dimensionless ratios.
# Monetary and hour values do not use this tolerance.
RATIO_TOLERANCE = Decimal("1E-15")

START_TIME = time.perf_counter()

CONTROLS = []
EVENTS = []
EVIDENCE = []

VIEW_RESULTS = []
COLUMN_RESULTS = []
RATIO_RESULTS = []
RECONCILIATION_RESULTS = []
EXCEPTION_RESULTS = []
SCHEMA_RESULTS = []
GOVERNANCE = []

DATABASE_PRESERVATION = []
FILE_PRESERVATION = []

PROTECTED_DATABASES = {}
PROTECTED_FILES = {}

RECONSTRUCTED_VIEWS = {}

PHASE = "Initialization"

EXECUTION_ERROR = None
LOCK_ACQUIRED = False

PRODUCTION_CONNECTION = None
DEVELOPMENT_CONNECTION = None

BASELINE_VERIFIED = False
SQL_DEFINITIONS_VERIFIED = False
PREVIOUS_VALIDATION_AUTHENTICATED = False
COMBINED_COVERAGE_VERIFIED = False
PRESERVATION_VERIFIED = False

ARCHIVE.mkdir(
    parents=True,
    exist_ok=False,
)


# ============================================================
# 2. GENERAL UTILITIES
# ============================================================

def sha256_file(path):
    digest = hashlib.sha256()

    with Path(path).open("rb") as handle:
        for block in iter(
            lambda: handle.read(1024 * 1024),
            b"",
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def sha256_text(value):
    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest().upper()


def valid_sha256(value):
    return (
        isinstance(value, str)
        and re.fullmatch(
            r"[0-9A-Fa-f]{64}",
            value,
        ) is not None
    )


def read_json(path):
    with Path(path).open(
        "r",
        encoding="utf-8-sig",
    ) as handle:
        return json.load(handle)


def read_jsonl(path):
    with Path(path).open(
        "r",
        encoding="utf-8-sig",
    ) as handle:
        return [
            json.loads(line)
            for line in handle
            if line.strip()
        ]


def write_json(path, content):
    with Path(path).open(
        "w",
        encoding="utf-8",
        newline="\n",
    ) as handle:
        json.dump(
            content,
            handle,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
            default=str,
        )

        handle.write("\n")


def append_jsonl(path, record):
    with Path(path).open(
        "a",
        encoding="utf-8",
        newline="\n",
    ) as handle:
        handle.write(
            json.dumps(
                record,
                ensure_ascii=False,
                allow_nan=False,
                default=str,
            )
            + "\n"
        )


def log(message):
    elapsed = round(
        time.perf_counter() - START_TIME,
        2,
    )

    record = {
        "Timestamp": datetime.now().isoformat(),
        "Elapsed_Seconds": elapsed,
        "Phase": PHASE,
        "Message": str(message),
    }

    EVENTS.append(record)

    append_jsonl(
        ARCHIVE / "events.jsonl",
        record,
    )

    print(
        f"[{elapsed:.2f}s] {message}",
        flush=True,
    )


def phase(number, title):
    global PHASE

    PHASE = f"{number}. {title}"

    log("=" * 72)
    log(PHASE)


def control(description, expected, actual, fatal=True):
    passed = expected == actual

    record = {
        "Control_ID": len(CONTROLS) + 1,
        "Phase": PHASE,
        "Control": description,
        "Expected": str(expected),
        "Actual": str(actual),
        "Status": "PASS" if passed else "FAIL",
    }

    CONTROLS.append(record)

    append_jsonl(
        ARCHIVE / "controls.jsonl",
        record,
    )

    if not passed and fatal:
        raise RuntimeError(
            f"Control failed: {description}; "
            f"expected={expected}; actual={actual}"
        )

    return passed


def quote_identifier(value):
    return '"' + str(value).replace('"', '""') + '"'


def scalar(connection, sql, parameters=()):
    row = connection.execute(
        sql,
        parameters,
    ).fetchone()

    if row is None:
        raise RuntimeError(
            "Expected scalar query returned no records."
        )

    return row[0]


def table_rows(connection, name):
    return [
        dict(row)
        for row in connection.execute(
            f"SELECT * FROM {quote_identifier(name)}"
        )
    ]


def table_columns(connection, name):
    return [
        row["name"]
        for row in connection.execute(
            f"PRAGMA table_info({quote_identifier(name)})"
        )
    ]


def assert_no_sidecars(path, fatal=True):
    for suffix in ("-wal", "-shm", "-journal"):
        sidecar = Path(str(path) + suffix)

        control(
            f"Database sidecar absent: {sidecar.name}",
            False,
            sidecar.exists(),
            fatal=fatal,
        )


def readonly_connection(path):
    connection = sqlite3.connect(
        Path(path).resolve().as_uri() + "?mode=ro",
        uri=True,
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA foreign_keys = ON")

    control(
        f"Read-only query mode: {Path(path).name}",
        1,
        scalar(connection, "PRAGMA query_only"),
    )

    return connection


# ============================================================
# 3. EXACT NUMERICAL UTILITIES
# ============================================================

def scale100(value):
    if value is None:
        raise ValueError(
            "Unexpected NULL source numerical value."
        )

    result = Decimal(str(value))

    if not result.is_finite():
        raise ValueError(
            "Non-finite source numerical value."
        )

    result *= Decimal("100")

    if result != result.to_integral_value():
        raise ValueError(
            "Source value exceeds registered precision."
        )

    integer = int(result)

    if integer < 0:
        raise ValueError(
            "Unexpected negative source numerical value."
        )

    if integer > 9223372036854775807:
        raise OverflowError(
            "SQLite integer range exceeded."
        )

    return integer


def reconstruct_amount(hours, rate):
    with localcontext() as context:
        context.prec = 50

        amount = (
            Decimal(hours)
            * Decimal(rate)
            / Decimal("100")
        )

        return int(
            amount.quantize(
                Decimal("1"),
                rounding=ROUND_HALF_UP,
            )
        )


def ratio(numerator, denominator):
    if denominator == 0:
        return None

    with localcontext() as context:
        context.prec = 50

        return (
            Decimal(numerator)
            / Decimal(denominator)
        )


def parse_date(value):
    if value is None:
        raise ValueError(
            "Unexpected NULL source date."
        )

    return date.fromisoformat(
        str(value)[:10]
    )


def month_key(value):
    return parse_date(value).strftime("%Y-%m")


def sum_field(rows, field):
    return sum(
        row[field]
        for row in rows
    )


def select_fields(row, fields):
    return {
        field: row[field]
        for field in fields
    }


def group_records(rows, field):
    result = defaultdict(list)

    for row in rows:
        result[row[field]].append(row)

    return result


def index_records(rows, key, label):
    result = {}

    for row in rows:
        identifier = row[key]

        if identifier is None:
            raise RuntimeError(
                f"NULL analytical key: {label}"
            )

        if identifier in result:
            raise RuntimeError(
                f"Duplicate analytical key: {label}"
            )

        result[identifier] = row

    control(
        f"Unique analytical keys: {label}",
        len(rows),
        len(result),
    )

    return result


# ============================================================
# 4. EXECUTION PROTECTION
# ============================================================

def execution_preflight():
    global LOCK_ACQUIRED

    phase(1, "Execution protection and preflight")

    for path in (
        PRODUCTION_DB,
        DEVELOPMENT_DB,
        PREVIOUS_SUMMARY,
    ):
        control(
            f"Required file exists: {path.name}",
            True,
            path.is_file(),
        )

    for label, fingerprint in (
        ("Previous summary", PREVIOUS_SUMMARY_SHA256),
        ("Production database", PRODUCTION_SHA256),
        ("Development database", DEVELOPMENT_SHA256),
    ):
        control(
            f"Valid SHA256 format: {label}",
            True,
            valid_sha256(fingerprint),
        )

    descriptor = os.open(
        str(LOCK_FILE),
        os.O_CREAT | os.O_EXCL | os.O_WRONLY,
    )

    LOCK_ACQUIRED = True

    with os.fdopen(
        descriptor,
        "w",
        encoding="utf-8",
    ) as handle:
        handle.write(
            f"Script={SCRIPT}\n"
            f"Version={VERSION}\n"
            f"Run_ID={RUN_ID}\n"
            f"PID={os.getpid()}\n"
        )

    log("Exclusive execution lock acquired.")

    assert_no_sidecars(PRODUCTION_DB)
    assert_no_sidecars(DEVELOPMENT_DB)


# ============================================================
# 5. HISTORICAL EVIDENCE AUTHENTICATION
# ============================================================

def authenticate_file(path, expected_hash):
    path = Path(path)

    control(
        f"Evidence exists: {path.name}",
        True,
        path.is_file(),
    )

    control(
        f"Evidence fingerprint format: {path.name}",
        True,
        valid_sha256(expected_hash),
    )

    actual_hash = sha256_file(path)

    control(
        f"Evidence SHA256: {path.name}",
        expected_hash.upper(),
        actual_hash,
    )

    if path in PROTECTED_FILES:
        control(
            f"Consistent evidence fingerprint: {path.name}",
            PROTECTED_FILES[path],
            actual_hash,
        )

    else:
        PROTECTED_FILES[path] = actual_hash

        EVIDENCE.append({
            "File": str(path),
            "SHA256": actual_hash,
            "Verified": True,
        })


def authenticate_previous():
    global PREVIOUS_VALIDATION_AUTHENTICATED

    phase(2, "Script 49C1 historical evidence authentication")

    authenticate_file(
        PREVIOUS_SUMMARY,
        PREVIOUS_SUMMARY_SHA256,
    )

    summary = read_json(PREVIOUS_SUMMARY)

    requirements = {
        "Run_ID": PREVIOUS_RUN_ID,
        "Script": "49C1",
        "Version": "1.0",

        "Production_SHA256": PRODUCTION_SHA256,
        "Development_SHA256": DEVELOPMENT_SHA256,

        "Controls_Assessed": 1255,
        "Controls_Passed": 1255,
        "Controls_Failed": 0,

        "Historical_Evidence_Files": 91,
        "Protected_Databases": 11,

        "Enterprise_Baseline_Verified": True,
        "Registered_SQL_Definitions_Verified": True,

        "Service_Source_Records": 4111,

        "Independent_Views_Validated": 7,
        "Independent_Columns_Validated": 58,
        "Independent_Rows_Validated": 10294,
        "Independent_Cells_Compared": 100817,

        "Independent_Cell_Differences": 0,
        "Independent_Type_Differences": 0,
        "Independent_NULL_Differences": 0,
        "Independent_Null_Keys": 0,
        "Independent_Duplicate_Keys": 0,

        "Relationship_Controls": 10,
        "Exception_Assessments": 4,
        "Governance_Rules": 29,

        "All_Databases_Unchanged": True,
        "All_Protected_Files_Unchanged": True,

        "Source_Data_Modifications": 0,
        "SQL_Views_Created": 0,
        "SQL_Views_Modified": 0,

        "Employee_Level_Records_Exported": 0,
        "Customer_Level_Records_Exported": 0,

        "Remaining_Aggregation_Views": 9,
        "Aggregation_Validation_Completed": False,

        "Independent_Source_Validation_Passed": True,
        "Ready_For_Script_49C2": True,

        "Production_Database_Promoted": False,
        "Execution_Error": None,
    }

    for field, expected in requirements.items():
        control(
            f"Previous summary: {field}",
            expected,
            summary.get(field),
        )

    registry = summary["Report_SHA256"]

    control(
        "Registered Script 49C1 supporting reports",
        13,
        len(registry),
    )

    for filename, expected_hash in registry.items():
        control(
            "Registered report uses local filename",
            filename,
            Path(filename).name,
        )

        authenticate_file(
            PREVIOUS_ARCHIVE / filename,
            expected_hash,
        )

    previous_controls = read_json(
        PREVIOUS_ARCHIVE
        / "1112_service_independent_source_controls.json"
    )

    previous_events = read_json(
        PREVIOUS_ARCHIVE
        / "1113_service_independent_source_events.json"
    )

    control(
        "Previous control count",
        1255,
        len(previous_controls),
    )

    control(
        "Previous failed controls",
        0,
        sum(
            row["Status"] != "PASS"
            for row in previous_controls
        ),
    )

    control(
        "Previous sequential control identifiers",
        True,
        [
            row["Control_ID"]
            for row in previous_controls
        ] == list(range(1, 1256)),
    )

    control(
        "Previous control JSONL equivalence",
        True,
        read_jsonl(
            PREVIOUS_ARCHIVE / "controls.jsonl"
        ) == previous_controls,
    )

    control(
        "Previous event JSONL equivalence",
        True,
        read_jsonl(
            PREVIOUS_ARCHIVE / "events.jsonl"
        ) == previous_events,
    )

    PREVIOUS_VALIDATION_AUTHENTICATED = True

    log("Script 49C1 evidence authenticated.")

    return summary


def protect_inherited_evidence():
    phase(3, "Inherited historical evidence preservation")

    records = read_json(
        PREVIOUS_ARCHIVE
        / "1111_service_independent_file_preservation.json"
    )

    control(
        "Inherited evidence records",
        91,
        len(records),
    )

    for record in records:
        control(
            "Historical evidence previously unchanged",
            True,
            record["Unchanged"],
        )

        control(
            "Historical before/after fingerprint agreement",
            record["Before_SHA256"],
            record["After_SHA256"],
        )

        authenticate_file(
            Path(record["File"]),
            record["After_SHA256"],
        )

    control(
        "Total unique protected historical files",
        105,
        len(PROTECTED_FILES),
    )


# ============================================================
# 6. DATABASE AUTHENTICATION
# ============================================================

def protect_databases():
    phase(4, "Protected database authentication")

    records = read_json(
        PREVIOUS_ARCHIVE
        / "1110_service_independent_database_preservation.json"
    )

    control(
        "Inherited protected database records",
        11,
        len(records),
    )

    for record in records:
        path = Path(record["Database"])

        control(
            f"Previously unchanged database: {path.name}",
            True,
            record["Unchanged"],
        )

        control(
            f"Previous database fingerprint agreement: {path.name}",
            record["Before_SHA256"],
            record["After_SHA256"],
        )

        PROTECTED_DATABASES[path] = record["After_SHA256"]

    control(
        "Production database fingerprint continuity",
        PRODUCTION_SHA256,
        PROTECTED_DATABASES.get(PRODUCTION_DB),
    )

    control(
        "Development database fingerprint continuity",
        DEVELOPMENT_SHA256,
        PROTECTED_DATABASES.get(DEVELOPMENT_DB),
    )

    control(
        "Unique protected databases",
        11,
        len(PROTECTED_DATABASES),
    )

    for path, expected_hash in PROTECTED_DATABASES.items():
        control(
            f"Protected database exists: {path.name}",
            True,
            path.is_file(),
        )

        assert_no_sidecars(path)

        control(
            f"Database fingerprint format: {path.name}",
            True,
            valid_sha256(expected_hash),
        )

        control(
            f"Database SHA256: {path.name}",
            expected_hash,
            sha256_file(path),
        )

        log(f"Authenticated: {path.name}")


# ============================================================
# 7. ENTERPRISE BASELINE
# ============================================================

def database_schema(connection):
    return {
        (row["type"], row["name"]): (
            row["tbl_name"],
            row["sql"],
        )
        for row in connection.execute("""
            SELECT type, name, tbl_name, sql
            FROM sqlite_master
            WHERE name NOT LIKE 'sqlite_%'
            ORDER BY type, name
        """)
    }


def verify_baseline():
    global BASELINE_VERIFIED

    phase(5, "Enterprise baseline verification")

    for label, connection, expected_views in (
        (
            "Production",
            PRODUCTION_CONNECTION,
            EXPECTED_PRODUCTION_VIEWS,
        ),
        (
            "Development",
            DEVELOPMENT_CONNECTION,
            EXPECTED_DEVELOPMENT_VIEWS,
        ),
    ):
        tables = [
            row["name"]
            for row in connection.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                  AND name NOT LIKE 'sqlite_%'
                ORDER BY name
            """)
        ]

        control(
            f"{label} enterprise tables",
            EXPECTED_TABLES,
            len(tables),
        )

        total_records = sum(
            scalar(
                connection,
                f"SELECT COUNT(*) FROM "
                f"{quote_identifier(table)}",
            )
            for table in tables
        )

        control(
            f"{label} enterprise records",
            EXPECTED_RECORDS,
            total_records,
        )

        control(
            f"{label} SQL views",
            expected_views,
            scalar(
                connection,
                """
                SELECT COUNT(*)
                FROM sqlite_master
                WHERE type = 'view'
                """,
            ),
        )

        control(
            f"{label} integrity check",
            ["ok"],
            [
                row[0]
                for row in connection.execute(
                    "PRAGMA integrity_check"
                )
            ],
        )

        control(
            f"{label} foreign key violations",
            0,
            sum(
                1
                for _ in connection.execute(
                    "PRAGMA foreign_key_check"
                )
            ),
        )

    production_schema = database_schema(
        PRODUCTION_CONNECTION
    )

    development_schema = database_schema(
        DEVELOPMENT_CONNECTION
    )

    for key, definition in production_schema.items():
        unchanged = (
            development_schema.get(key) == definition
        )

        control(
            f"Existing schema preserved: {key[1]}",
            True,
            unchanged,
        )

        SCHEMA_RESULTS.append({
            "Object_Type": key[0],
            "Object_Name": key[1],
            "Unchanged": unchanged,
        })

    new_objects = (
        set(development_schema)
        - set(production_schema)
    )

    control(
        "New development schema objects",
        16,
        len(new_objects),
    )

    control(
        "New development objects are views only",
        True,
        all(
            kind == "view"
            for kind, _ in new_objects
        ),
    )

    BASELINE_VERIFIED = True


# ============================================================
# 8. REGISTERED SQL DEFINITION AUTHENTICATION
# ============================================================

def verify_sql_definitions():
    global SQL_DEFINITIONS_VERIFIED

    phase(6, "Registered SQL definition authentication")

    definitions = read_json(
        DEVELOPMENT_ARCHIVE
        / "1093_service_sql_definitions.json"
    )

    inventory = read_json(
        DEVELOPMENT_ARCHIVE
        / "1090_service_sql_view_inventory.json"
    )

    columns = read_json(
        DEVELOPMENT_ARCHIVE
        / "1091_service_sql_column_inventory.json"
    )

    control(
        "Registered SQL definitions",
        16,
        len(definitions),
    )

    control(
        "Registered analytical views",
        16,
        len(inventory),
    )

    control(
        "Registered analytical columns",
        142,
        len(columns),
    )

    registered_views = {
        record["View"]
        for record in inventory
    }

    control(
        "Unique registered views",
        16,
        len(registered_views),
    )

    control(
        "Definition and inventory agreement",
        True,
        {
            record["View"]
            for record in definitions
        } == registered_views,
    )

    for record in definitions:
        name = record["View"]

        registered_sql = record["SQL_Definition"]
        registered_hash = record["Definition_SHA256"]

        control(
            f"Registered SQL fingerprint: {name}",
            registered_hash,
            sha256_text(registered_sql),
        )

        actual_sql = scalar(
            DEVELOPMENT_CONNECTION,
            """
            SELECT sql
            FROM sqlite_master
            WHERE type = 'view'
              AND name = ?
            """,
            (name,),
        )

        control(
            f"Development SQL definition: {name}",
            registered_sql,
            actual_sql,
        )

        control(
            f"Development SQL fingerprint: {name}",
            registered_hash,
            sha256_text(actual_sql),
        )

        expected_columns = [
            row["Column"]
            for row in sorted(
                (
                    row
                    for row in columns
                    if row["View"] == name
                ),
                key=lambda row: row["Ordinal"],
            )
        ]

        control(
            f"Registered column order: {name}",
            expected_columns,
            table_columns(
                DEVELOPMENT_CONNECTION,
                name,
            ),
        )

    SQL_DEFINITIONS_VERIFIED = True

    return inventory, columns


# ============================================================
# 9. INDEPENDENT SOURCE RECONSTRUCTION
# ============================================================

def load_sources():
    phase(7, "Independent source reconstruction")

    sources = {}

    for name, expected_count in EXPECTED_SOURCE_COUNTS.items():
        production_rows = table_rows(
            PRODUCTION_CONNECTION,
            name,
        )

        development_rows = table_rows(
            DEVELOPMENT_CONNECTION,
            name,
        )

        control(
            f"Production source records: {name}",
            expected_count,
            len(production_rows),
        )

        control(
            f"Development source records: {name}",
            expected_count,
            len(development_rows),
        )

        def typed_row(row):
            return tuple(
                (
                    column,
                    type(value).__name__,
                    repr(value),
                )
                for column, value in row.items()
            )

        control(
            f"Source preservation: {name}",
            True,
            Counter(
                typed_row(row)
                for row in production_rows
            ) == Counter(
                typed_row(row)
                for row in development_rows
            ),
        )

        sources[name] = production_rows

    engagements = [
        {
            "ServiceEngagementID":
                row["ServiceEngagementID"],

            "EngagementStatus":
                row["Status"],

            "PlannedHours_S100":
                scale100(row["PlannedHours"]),

            "EngagementHourlyRate_S100":
                scale100(row["HourlyRate"]),
        }
        for row in sources["ServiceEngagement"]
    ]

    assignments = [
        {
            "ServiceEngagementAssignmentID":
                row["ServiceEngagementAssignmentID"],

            "ServiceEngagementID":
                row["ServiceEngagementID"],

            "EmployeeID":
                row["EmployeeID"],

            "AssignedRole":
                row["AssignedRole"],

            "AssignmentStatus":
                row["Status"],

            "AssignedHours_S100":
                scale100(row["AssignedHours"]),
        }
        for row in sources["ServiceEngagementAssignment"]
    ]

    labor = []

    for row in sources["ServiceTimeEntry"]:
        billable = scale100(row["BillableHours"])

        nonbillable = scale100(
            row["NonBillableHours"]
        )

        labor.append({
            "ServiceTimeEntryID":
                row["ServiceTimeEntryID"],

            "ServiceEngagementAssignmentID":
                row["ServiceEngagementAssignmentID"],

            "ServiceEngagementID":
                row["ServiceEngagementID"],

            "EmployeeID":
                row["EmployeeID"],

            "WorkDate":
                row["WorkDate"],

            "BillingStatus":
                row["BillingStatus"],

            "BillableHours_S100":
                billable,

            "NonBillableHours_S100":
                nonbillable,

            "RecordedHours_S100":
                billable + nonbillable,

            "CostRate_S100":
                scale100(row["CostRateUsed"]),

            "RecordedLaborCost_S100":
                scale100(row["ExtendedCost"]),
        })

    billing = [
        {
            "ServiceBillingLineID":
                row["ServiceBillingLineID"],

            "ServiceEngagementID":
                row["ServiceEngagementID"],

            "SalesInvoiceLineID":
                row["SalesInvoiceLineID"],

            "BillingPeriodStartDate":
                row["BillingPeriodStartDate"],

            "BillingPeriodEndDate":
                row["BillingPeriodEndDate"],

            "BillingLineStatus":
                row["Status"],

            "BilledHours_S100":
                scale100(row["BilledHours"]),

            "BillingHourlyRate_S100":
                scale100(row["HourlyRate"]),

            "RecordedBilling_S100":
                scale100(row["LineAmount"]),
        }
        for row in sources["ServiceBillingLine"]
    ]

    engagement_index = index_records(
        engagements,
        "ServiceEngagementID",
        "Source engagements",
    )

    assignment_index = index_records(
        assignments,
        "ServiceEngagementAssignmentID",
        "Source assignments",
    )

    index_records(
        labor,
        "ServiceTimeEntryID",
        "Source labor",
    )

    index_records(
        billing,
        "ServiceBillingLineID",
        "Source billing",
    )

    control(
        "Assignments without parent engagement",
        0,
        sum(
            row["ServiceEngagementID"]
            not in engagement_index
            for row in assignments
        ),
    )

    control(
        "Labor without parent assignment",
        0,
        sum(
            row["ServiceEngagementAssignmentID"]
            not in assignment_index
            for row in labor
        ),
    )

    control(
        "Labor without parent engagement",
        0,
        sum(
            row["ServiceEngagementID"]
            not in engagement_index
            for row in labor
        ),
    )

    control(
        "Billing without parent engagement",
        0,
        sum(
            row["ServiceEngagementID"]
            not in engagement_index
            for row in billing
        ),
    )

    control(
        "Labor assignment engagement inconsistencies",
        0,
        sum(
            assignment_index[
                row["ServiceEngagementAssignmentID"]
            ]["ServiceEngagementID"]
            != row["ServiceEngagementID"]
            for row in labor
        ),
    )

    control(
        "Labor assignment employee inconsistencies",
        0,
        sum(
            assignment_index[
                row["ServiceEngagementAssignmentID"]
            ]["EmployeeID"]
            != row["EmployeeID"]
            for row in labor
        ),
    )

    control(
        "Total independently reconstructed source records",
        4111,
        sum(
            len(rows)
            for rows in (
                engagements,
                assignments,
                labor,
                billing,
            )
        ),
    )

    return engagements, assignments, labor, billing


# ============================================================
# 10. INDEPENDENT CELL COMPARISON ENGINE
# ============================================================

def validate_view(name, expected_rows, registered_columns):
    actual_rows = table_rows(
        DEVELOPMENT_CONNECTION,
        name,
    )

    key = EXPECTED_VIEW_KEYS[name]

    control(
        f"Expected reconstructed records: {name}",
        EXPECTED_VIEW_COUNTS[name],
        len(expected_rows),
    )

    control(
        f"Actual analytical records: {name}",
        EXPECTED_VIEW_COUNTS[name],
        len(actual_rows),
    )

    columns = [
        row["Column"]
        for row in sorted(
            (
                row
                for row in registered_columns
                if row["View"] == name
            ),
            key=lambda row: row["Ordinal"],
        )
    ]

    control(
        f"Registered analytical columns: {name}",
        EXPECTED_VIEW_COLUMNS[name],
        len(columns),
    )

    expected_index = index_records(
        expected_rows,
        key,
        f"Expected {name}",
    )

    actual_index = index_records(
        actual_rows,
        key,
        f"Actual {name}",
    )

    control(
        f"Complete analytical key coverage: {name}",
        True,
        set(expected_index) == set(actual_index),
    )

    control(
        f"Complete reconstructed column coverage: {name}",
        True,
        all(
            set(row) == set(columns)
            for row in expected_rows
        ),
    )

    total_differences = 0
    total_cells = 0

    for column in columns:
        differences = 0
        type_differences = 0

        expected_nulls = 0
        actual_nulls = 0

        ratio_positions = 0
        ratio_differences = 0

        maximum_ratio_error = Decimal("0")

        for identifier, expected_row in expected_index.items():
            expected = expected_row[column]
            actual = actual_index[identifier][column]

            expected_nulls += expected is None
            actual_nulls += actual is None

            if expected is None or actual is None:
                matched = (
                    expected is None
                    and actual is None
                )

                if not matched:
                    differences += 1
                    type_differences += 1

                    if column in RATIO_COLUMNS:
                        ratio_differences += 1

                continue

            if column in RATIO_COLUMNS:
                ratio_positions += 1

                if (
                    not isinstance(expected, Decimal)
                    or type(actual) is not float
                    or not math.isfinite(actual)
                ):
                    type_differences += 1
                    differences += 1
                    ratio_differences += 1

                    continue

                with localcontext() as context:
                    context.prec = 60

                    absolute_error = abs(
                        expected
                        - Decimal.from_float(actual)
                    )

                maximum_ratio_error = max(
                    maximum_ratio_error,
                    absolute_error,
                )

                if absolute_error > RATIO_TOLERANCE:
                    differences += 1
                    ratio_differences += 1

            else:
                if type(expected) is not type(actual):
                    type_differences += 1
                    differences += 1

                elif expected != actual:
                    differences += 1

        total_differences += differences
        total_cells += len(expected_rows)

        COLUMN_RESULTS.append({
            "View": name,
            "Column": column,
            "Cells_Compared": len(expected_rows),
            "Differences": differences,
            "Type_Differences": type_differences,
            "Expected_NULLs": expected_nulls,
            "Actual_NULLs": actual_nulls,
            "Comparison_Method": (
                "DECIMAL_RATIO_TOLERANCE"
                if column in RATIO_COLUMNS
                else "EXACT_VALUE_AND_TYPE"
            ),
            "Passed": differences == 0,
        })

        control(
            f"Independent column differences: {name}.{column}",
            0,
            differences,
            fatal=False,
        )

        control(
            f"Independent NULL agreement: {name}.{column}",
            expected_nulls,
            actual_nulls,
            fatal=False,
        )

        control(
            f"Independent storage-type differences: {name}.{column}",
            0,
            type_differences,
            fatal=False,
        )

        if column in RATIO_COLUMNS:
            RATIO_RESULTS.append({
                "View": name,
                "Column": column,
                "Non_NULL_Positions": ratio_positions,
                "NULL_Positions": expected_nulls,
                "Differences": ratio_differences,
                "Maximum_Absolute_Error":
                    str(maximum_ratio_error),
                "Absolute_Tolerance":
                    str(RATIO_TOLERANCE),
                "Passed": ratio_differences == 0,
            })

    VIEW_RESULTS.append({
        "View": name,
        "Rows": len(expected_rows),
        "Columns": len(columns),
        "Cells_Compared": total_cells,
        "Differences": total_differences,
        "Null_Keys": 0,
        "Duplicate_Keys": 0,
        "Passed": total_differences == 0,
    })

    RECONSTRUCTED_VIEWS[name] = expected_rows

    log(
        f"{name}: "
        f"{len(expected_rows):,} rows; "
        f"{len(columns)} columns; "
        f"{total_cells:,} cells; "
        f"{total_differences} differences"
    )


# ============================================================
# 11. ASSIGNMENT RECONCILIATION
# ============================================================

def reconstruct_assignment_reconciliation(
    assignments,
    labor,
    columns,
):
    phase(8, "Independent assignment reconciliation")

    labor_groups = group_records(
        labor,
        "ServiceEngagementAssignmentID",
    )

    expected = []

    for assignment in assignments:
        identifier = assignment[
            "ServiceEngagementAssignmentID"
        ]

        entries = labor_groups.get(
            identifier,
            [],
        )

        billable = sum_field(
            entries,
            "BillableHours_S100",
        )

        nonbillable = sum_field(
            entries,
            "NonBillableHours_S100",
        )

        recorded = sum_field(
            entries,
            "RecordedHours_S100",
        )

        assigned = assignment["AssignedHours_S100"]

        expected.append({
            **assignment,

            "TimeEntryCount":
                len(entries),

            "BillableHours_S100":
                billable,

            "NonBillableHours_S100":
                nonbillable,

            "RecordedHours_S100":
                recorded,

            "RecordedLaborCost_S100":
                sum_field(
                    entries,
                    "RecordedLaborCost_S100",
                ),

            "BillableAssignedVariance_S100":
                billable - assigned,

            "RecordedAssignedVariance_S100":
                recorded - assigned,
        })

    validate_view(
        "vw_service_assignment_reconciliation",
        expected,
        columns,
    )

    return expected


# ============================================================
# 12. ENGAGEMENT HOURS
# ============================================================

def reconstruct_engagement_hours(
    engagements,
    assignments,
    labor,
    billing,
    columns,
):
    phase(9, "Independent engagement hours")

    assignment_groups = group_records(
        assignments,
        "ServiceEngagementID",
    )

    labor_groups = group_records(
        labor,
        "ServiceEngagementID",
    )

    billing_groups = group_records(
        billing,
        "ServiceEngagementID",
    )

    expected = []

    for engagement in engagements:
        identifier = engagement[
            "ServiceEngagementID"
        ]

        assigned_rows = assignment_groups.get(
            identifier,
            [],
        )

        labor_rows = labor_groups.get(
            identifier,
            [],
        )

        billing_rows = billing_groups.get(
            identifier,
            [],
        )

        planned = engagement["PlannedHours_S100"]

        assigned = sum_field(
            assigned_rows,
            "AssignedHours_S100",
        )

        billable = sum_field(
            labor_rows,
            "BillableHours_S100",
        )

        billed = sum_field(
            billing_rows,
            "BilledHours_S100",
        )

        expected.append({
            "ServiceEngagementID":
                identifier,

            "EngagementStatus":
                engagement["EngagementStatus"],

            "PlannedHours_S100":
                planned,

            "AssignmentCount":
                len(assigned_rows),

            "AssignedHours_S100":
                assigned,

            "TimeEntryCount":
                len(labor_rows),

            "BillableHours_S100":
                billable,

            "NonBillableHours_S100":
                sum_field(
                    labor_rows,
                    "NonBillableHours_S100",
                ),

            "RecordedHours_S100":
                sum_field(
                    labor_rows,
                    "RecordedHours_S100",
                ),

            "BillingLineCount":
                len(billing_rows),

            "BilledHours_S100":
                billed,

            "AssignedPlannedVariance_S100":
                assigned - planned,

            "BillableAssignedVariance_S100":
                billable - assigned,

            "BilledBillableVariance_S100":
                billed - billable,
        })

    validate_view(
        "vw_service_engagement_hours",
        expected,
        columns,
    )

    return expected


# ============================================================
# 13. BILLING PERIOD RECONCILIATION
# ============================================================

def reconstruct_billing_periods(
    labor,
    billing,
    columns,
):
    phase(10, "Independent billing-period reconciliation")

    billing_groups = group_records(
        billing,
        "ServiceEngagementID",
    )

    allocations = defaultdict(list)

    unmatched = []
    ambiguous = []

    for entry in labor:
        work_date = parse_date(
            entry["WorkDate"]
        )

        matches = []

        for bill in billing_groups.get(
            entry["ServiceEngagementID"],
            [],
        ):
            start = parse_date(
                bill["BillingPeriodStartDate"]
            )

            end = parse_date(
                bill["BillingPeriodEndDate"]
            )

            if start > end:
                raise RuntimeError(
                    "Invalid billing-period chronology."
                )

            if start <= work_date <= end:
                matches.append(
                    bill["ServiceBillingLineID"]
                )

        if len(matches) == 1:
            allocations[matches[0]].append(entry)

        elif len(matches) == 0:
            unmatched.append(entry)

        else:
            ambiguous.append(entry)

    expected = []

    for bill in billing:
        identifier = bill[
            "ServiceBillingLineID"
        ]

        entries = allocations.get(
            identifier,
            [],
        )

        allocated_billable = sum_field(
            entries,
            "BillableHours_S100",
        )

        expected.append({
            **select_fields(
                bill,
                (
                    "ServiceBillingLineID",
                    "ServiceEngagementID",
                    "BillingPeriodStartDate",
                    "BillingPeriodEndDate",
                    "BilledHours_S100",
                    "RecordedBilling_S100",
                ),
            ),

            "AllocatedTimeEntryCount":
                len(entries),

            "AllocatedBillableHours_S100":
                allocated_billable,

            "AllocatedNonBillableHours_S100":
                sum_field(
                    entries,
                    "NonBillableHours_S100",
                ),

            "BillingHoursVariance_S100":
                bill["BilledHours_S100"]
                - allocated_billable,
        })

    validate_view(
        "vw_service_billing_period_reconciliation",
        expected,
        columns,
    )

    allocation_statistics = {
        "Unique": sum(
            len(rows)
            for rows in allocations.values()
        ),

        "Unmatched": len(unmatched),

        "Ambiguous": len(ambiguous),

        "Unmatched_Billable_Hours_S100":
            sum_field(
                unmatched,
                "BillableHours_S100",
            ),

        "Unmatched_NonBillable_Hours_S100":
            sum_field(
                unmatched,
                "NonBillableHours_S100",
            ),
    }

    for field, target in {
        "Unique": 2871,
        "Unmatched": 1,
        "Ambiguous": 0,
        "Unmatched_Billable_Hours_S100": 0,
        "Unmatched_NonBillable_Hours_S100": 0,
    }.items():
        control(
            f"Independent allocation statistic: {field}",
            target,
            allocation_statistics[field],
        )

    control(
        "Complete time-entry allocation accounting",
        len(labor),
        (
            allocation_statistics["Unique"]
            + allocation_statistics["Unmatched"]
            + allocation_statistics["Ambiguous"]
        ),
    )

    return expected, allocation_statistics


# ============================================================
# 14. ENGAGEMENT CONTRIBUTION
# ============================================================

def reconstruct_engagement_contribution(
    engagements,
    labor,
    billing,
    columns,
):
    phase(11, "Independent engagement contribution")

    labor_groups = group_records(
        labor,
        "ServiceEngagementID",
    )

    billing_groups = group_records(
        billing,
        "ServiceEngagementID",
    )

    expected = []

    for engagement in engagements:
        identifier = engagement[
            "ServiceEngagementID"
        ]

        recorded_billing = sum_field(
            billing_groups.get(identifier, []),
            "RecordedBilling_S100",
        )

        recorded_cost = sum_field(
            labor_groups.get(identifier, []),
            "RecordedLaborCost_S100",
        )

        contribution = (
            recorded_billing - recorded_cost
        )

        expected.append({
            "ServiceEngagementID":
                identifier,

            "EngagementStatus":
                engagement["EngagementStatus"],

            "RecordedBilling_S100":
                recorded_billing,

            "RecordedLaborCost_S100":
                recorded_cost,

            "DiagnosticContribution_S100":
                contribution,

            "DiagnosticContributionRatio":
                ratio(
                    contribution,
                    recorded_billing,
                ),
        })

    validate_view(
        "vw_service_engagement_contribution",
        expected,
        columns,
    )

    return expected


# ============================================================
# 15. MONTHLY LABOR
# ============================================================

def reconstruct_monthly_labor(labor, columns):
    phase(12, "Independent monthly labor aggregation")

    groups = defaultdict(list)

    for row in labor:
        groups[
            month_key(row["WorkDate"])
        ].append(row)

    expected = []

    for month, entries in sorted(groups.items()):
        billable = sum_field(
            entries,
            "BillableHours_S100",
        )

        recorded = sum_field(
            entries,
            "RecordedHours_S100",
        )

        expected.append({
            "WorkMonth":
                month,

            "TimeEntryCount":
                len(entries),

            "ActiveEngagementCount":
                len({
                    row["ServiceEngagementID"]
                    for row in entries
                }),

            "BillableHours_S100":
                billable,

            "NonBillableHours_S100":
                sum_field(
                    entries,
                    "NonBillableHours_S100",
                ),

            "RecordedHours_S100":
                recorded,

            "RecordedLaborCost_S100":
                sum_field(
                    entries,
                    "RecordedLaborCost_S100",
                ),

            "BillableShareOfRecordedHours":
                ratio(
                    billable,
                    recorded,
                ),
        })

    validate_view(
        "vw_service_monthly_labor",
        expected,
        columns,
    )

    return expected


# ============================================================
# 16. MONTHLY BILLING
# ============================================================

def reconstruct_monthly_billing(billing, columns):
    phase(13, "Independent monthly billing aggregation")

    groups = defaultdict(list)

    for row in billing:
        groups[
            month_key(
                row["BillingPeriodEndDate"]
            )
        ].append(row)

    expected = []

    for month, entries in sorted(groups.items()):
        expected.append({
            "BillingPeriodEndMonth":
                month,

            "BillingLineCount":
                len(entries),

            "BilledEngagementCount":
                len({
                    row["ServiceEngagementID"]
                    for row in entries
                }),

            "BilledHours_S100":
                sum_field(
                    entries,
                    "BilledHours_S100",
                ),

            "RecordedBilling_S100":
                sum_field(
                    entries,
                    "RecordedBilling_S100",
                ),
        })

    validate_view(
        "vw_service_monthly_billing",
        expected,
        columns,
    )

    return expected


# ============================================================
# 17. ROLE DIAGNOSTIC
# ============================================================

def reconstruct_role_diagnostic(
    assignment_reconciliation,
    columns,
):
    phase(14, "Independent role diagnostic aggregation")

    groups = group_records(
        assignment_reconciliation,
        "AssignedRole",
    )

    expected = []

    fields = (
        "AssignedHours_S100",
        "BillableHours_S100",
        "NonBillableHours_S100",
        "RecordedHours_S100",
        "RecordedLaborCost_S100",
        "BillableAssignedVariance_S100",
    )

    for role, entries in groups.items():
        expected.append({
            "AssignedRole":
                role,

            "AssignmentCount":
                len(entries),

            "ObservedEmployeeCount":
                len({
                    row["EmployeeID"]
                    for row in entries
                }),

            **{
                field: sum_field(entries, field)
                for field in fields
            },
        })

    validate_view(
        "vw_service_role_diagnostic",
        expected,
        columns,
    )

    return expected


# ============================================================
# 18. OPERATIONAL EXCEPTIONS
# ============================================================

def reconstruct_operational_exceptions(
    assignment_reconciliation,
    labor,
    billing,
    billing_periods,
    allocation_statistics,
    columns,
):
    phase(15, "Independent operational exception validation")

    labor_variances = [
        row["RecordedLaborCost_S100"]
        - reconstruct_amount(
            row["RecordedHours_S100"],
            row["CostRate_S100"],
        )
        for row in labor
    ]

    billing_variances = [
        row["RecordedBilling_S100"]
        - reconstruct_amount(
            row["BilledHours_S100"],
            row["BillingHourlyRate_S100"],
        )
        for row in billing
    ]

    exception_records = [
        (
            "SRV-D01",
            "Assigned versus billable variance",
            sum(
                row["BillableAssignedVariance_S100"] != 0
                for row in assignment_reconciliation
            ),
            1,
        ),

        (
            "SRV-D02",
            "Recorded labor reconstruction variance",
            sum(
                value != 0
                for value in labor_variances
            ),
            14,
        ),

        (
            "SRV-D03",
            "Unmatched billing-period allocation",
            allocation_statistics["Unmatched"],
            1,
        ),

        (
            "SRV-D04",
            "Ambiguous billing-period allocation",
            allocation_statistics["Ambiguous"],
            0,
        ),

        (
            "SRV-D05",
            "Billing-period hours variance",
            sum(
                row["BillingHoursVariance_S100"] != 0
                for row in billing_periods
            ),
            0,
        ),

        (
            "SRV-D06",
            "Billing formula reconstruction variance",
            sum(
                value != 0
                for value in billing_variances
            ),
            0,
        ),
    ]

    expected = []

    for code, description, observed, target in exception_records:
        control(
            f"Preserved operational exception: {code}",
            target,
            observed,
        )

        expected.append({
            "ExceptionCode": code,
            "ExceptionDescription": description,
            "ObservedOccurrences": observed,
        })

        EXCEPTION_RESULTS.append({
            "ExceptionCode": code,
            "ExceptionDescription": description,
            "ExpectedOccurrences": target,
            "ObservedOccurrences": observed,
            "Preserved": target == observed,
            "Business_Approval": False,
        })

    control(
        "Labor reconstruction signed variance S100",
        -14,
        sum(labor_variances),
    )

    control(
        "Labor reconstruction absolute variance S100",
        14,
        sum(
            abs(value)
            for value in labor_variances
        ),
    )

    control(
        "Maximum labor reconstruction variance S100",
        1,
        max(
            abs(value)
            for value in labor_variances
        ),
    )

    control(
        "Assignment-to-recorded-hours difference count",
        560,
        sum(
            row["RecordedAssignedVariance_S100"] != 0
            for row in assignment_reconciliation
        ),
    )

    control(
        "Assignment-to-recorded-hours signed variance S100",
        94919,
        sum_field(
            assignment_reconciliation,
            "RecordedAssignedVariance_S100",
        ),
    )

    validate_view(
        "vw_service_operational_exceptions",
        expected,
        columns,
    )

    return expected


# ============================================================
# 19. ENTERPRISE OVERVIEW
# ============================================================

def reconstruct_enterprise_overview(
    engagements,
    assignments,
    labor,
    billing,
    columns,
):
    phase(16, "Independent enterprise service overview")

    planned = sum_field(
        engagements,
        "PlannedHours_S100",
    )

    assigned = sum_field(
        assignments,
        "AssignedHours_S100",
    )

    billable = sum_field(
        labor,
        "BillableHours_S100",
    )

    nonbillable = sum_field(
        labor,
        "NonBillableHours_S100",
    )

    recorded = sum_field(
        labor,
        "RecordedHours_S100",
    )

    billed = sum_field(
        billing,
        "BilledHours_S100",
    )

    recorded_billing = sum_field(
        billing,
        "RecordedBilling_S100",
    )

    recorded_cost = sum_field(
        labor,
        "RecordedLaborCost_S100",
    )

    contribution = (
        recorded_billing - recorded_cost
    )

    expected = [{
        "SummaryID": 1,

        "EngagementCount":
            len(engagements),

        "AssignmentCount":
            len(assignments),

        "TimeEntryCount":
            len(labor),

        "BillingLineCount":
            len(billing),

        "PlannedHours_S100":
            planned,

        "AssignedHours_S100":
            assigned,

        "BillableHours_S100":
            billable,

        "NonBillableHours_S100":
            nonbillable,

        "RecordedHours_S100":
            recorded,

        "BilledHours_S100":
            billed,

        "RecordedBilling_S100":
            recorded_billing,

        "RecordedLaborCost_S100":
            recorded_cost,

        "DiagnosticContribution_S100":
            contribution,

        "BillableShareOfRecordedHours":
            ratio(
                billable,
                recorded,
            ),

        "DiagnosticContributionRatio":
            ratio(
                contribution,
                recorded_billing,
            ),
    }]

    validate_view(
        "vw_service_enterprise_overview",
        expected,
        columns,
    )

    return expected[0]


# ============================================================
# 20. CROSS-VIEW AGGREGATION RECONCILIATION
# ============================================================

def reconcile(description, expected, actual):
    passed = control(
        description,
        expected,
        actual,
        fatal=False,
    )

    RECONCILIATION_RESULTS.append({
        "Reconciliation": description,
        "Expected": expected,
        "Actual": actual,
        "Difference": (
            actual - expected
            if type(expected) is int
            and type(actual) is int
            else None
        ),
        "Passed": passed,
    })


def validate_cross_view_reconciliation(overview):
    phase(17, "Cross-view aggregation and conservation controls")

    historical_totals = {
        "EngagementCount": 239,
        "AssignmentCount": 561,
        "TimeEntryCount": 2872,
        "BillingLineCount": 439,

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

    for field, expected in historical_totals.items():
        reconcile(
            f"Enterprise historical total: {field}",
            expected,
            overview[field],
        )

    mappings = {
        "vw_service_assignment_reconciliation": (
            "TimeEntryCount",
            "AssignedHours_S100",
            "BillableHours_S100",
            "NonBillableHours_S100",
            "RecordedHours_S100",
            "RecordedLaborCost_S100",
        ),

        "vw_service_engagement_hours": (
            "AssignmentCount",
            "TimeEntryCount",
            "BillingLineCount",
            "PlannedHours_S100",
            "AssignedHours_S100",
            "BillableHours_S100",
            "NonBillableHours_S100",
            "RecordedHours_S100",
            "BilledHours_S100",
        ),

        "vw_service_engagement_contribution": (
            "RecordedBilling_S100",
            "RecordedLaborCost_S100",
            "DiagnosticContribution_S100",
        ),

        "vw_service_monthly_labor": (
            "TimeEntryCount",
            "BillableHours_S100",
            "NonBillableHours_S100",
            "RecordedHours_S100",
            "RecordedLaborCost_S100",
        ),

        "vw_service_monthly_billing": (
            "BillingLineCount",
            "BilledHours_S100",
            "RecordedBilling_S100",
        ),

        "vw_service_role_diagnostic": (
            "AssignmentCount",
            "AssignedHours_S100",
            "BillableHours_S100",
            "NonBillableHours_S100",
            "RecordedHours_S100",
            "RecordedLaborCost_S100",
        ),

        "vw_service_billing_period_reconciliation": (
            "BilledHours_S100",
            "RecordedBilling_S100",
        ),
    }

    for name, fields in mappings.items():
        actual_rows = table_rows(
            DEVELOPMENT_CONNECTION,
            name,
        )

        for field in fields:
            reconcile(
                f"Actual cross-view total: {name}.{field}",
                overview[field],
                sum_field(
                    actual_rows,
                    field,
                ),
            )

    actual_assignment = table_rows(
        DEVELOPMENT_CONNECTION,
        "vw_service_assignment_reconciliation",
    )

    actual_engagement = table_rows(
        DEVELOPMENT_CONNECTION,
        "vw_service_engagement_hours",
    )

    actual_periods = table_rows(
        DEVELOPMENT_CONNECTION,
        "vw_service_billing_period_reconciliation",
    )

    reconcile(
        "Assignment analytical grain conservation",
        overview["AssignmentCount"],
        len(actual_assignment),
    )

    reconcile(
        "Engagement analytical grain conservation",
        overview["EngagementCount"],
        len(actual_engagement),
    )

    reconcile(
        "Billing analytical grain conservation",
        overview["BillingLineCount"],
        len(actual_periods),
    )

    reconcile(
        "Unique allocated time-entry conservation",
        2871,
        sum_field(
            actual_periods,
            "AllocatedTimeEntryCount",
        ),
    )

    reconcile(
        "Allocated billable-hour conservation",
        overview["BillableHours_S100"],
        sum_field(
            actual_periods,
            "AllocatedBillableHours_S100",
        ),
    )

    reconcile(
        "Allocated nonbillable-hour conservation",
        overview["NonBillableHours_S100"],
        sum_field(
            actual_periods,
            "AllocatedNonBillableHours_S100",
        ),
    )

    reconcile(
        "Engagement planned-assigned differences",
        0,
        sum(
            row["AssignedPlannedVariance_S100"] != 0
            for row in actual_engagement
        ),
    )

    reconcile(
        "Engagement billed-billable differences",
        0,
        sum(
            row["BilledBillableVariance_S100"] != 0
            for row in actual_engagement
        ),
    )

    reconcile(
        "Billing-period hours differences",
        0,
        sum(
            row["BillingHoursVariance_S100"] != 0
            for row in actual_periods
        ),
    )

    reconcile(
        "Enterprise recorded-hours identity",
        overview["RecordedHours_S100"],
        (
            overview["BillableHours_S100"]
            + overview["NonBillableHours_S100"]
        ),
    )

    reconcile(
        "Enterprise diagnostic contribution identity",
        overview["DiagnosticContribution_S100"],
        (
            overview["RecordedBilling_S100"]
            - overview["RecordedLaborCost_S100"]
        ),
    )

    reconcile(
        "Assignment-to-billable signed variance",
        -1705,
        sum_field(
            actual_assignment,
            "BillableAssignedVariance_S100",
        ),
    )

    reconcile(
        "Assignment-to-recorded signed variance",
        94919,
        sum_field(
            actual_assignment,
            "RecordedAssignedVariance_S100",
        ),
    )

    control(
        "Cross-view reconciliation failures",
        0,
        sum(
            not row["Passed"]
            for row in RECONCILIATION_RESULTS
        ),
    )

    log(
        f"Cross-view reconciliation controls: "
        f"{len(RECONCILIATION_RESULTS)}"
    )


# ============================================================
# 21. COMBINED INDEPENDENT COVERAGE
# ============================================================

def validate_combined_coverage(
    inventory,
    registered_columns,
):
    global COMBINED_COVERAGE_VERIFIED

    phase(18, "Combined independent analytical coverage")

    previous_views = read_json(
        PREVIOUS_ARCHIVE
        / "1106_service_independent_view_validation.json"
    )

    previous_columns = read_json(
        PREVIOUS_ARCHIVE
        / "1107_service_independent_column_validation.json"
    )

    control(
        "Previous independently validated views",
        7,
        len(previous_views),
    )

    control(
        "Previous independently validated columns",
        58,
        len(previous_columns),
    )

    control(
        "Current independently validated views",
        9,
        len(VIEW_RESULTS),
    )

    control(
        "Current independently validated columns",
        84,
        len(COLUMN_RESULTS),
    )

    control(
        "Current independently validated rows",
        1560,
        sum(
            row["Rows"]
            for row in VIEW_RESULTS
        ),
    )

    control(
        "Current independent cell comparisons",
        16992,
        sum(
            row["Cells_Compared"]
            for row in COLUMN_RESULTS
        ),
    )

    previous_view_names = {
        row["View"]
        for row in previous_views
    }

    current_view_names = {
        row["View"]
        for row in VIEW_RESULTS
    }

    control(
        "No duplicated independent view coverage",
        0,
        len(
            previous_view_names
            & current_view_names
        ),
    )

    control(
        "Combined registered view coverage",
        True,
        (
            previous_view_names
            | current_view_names
        ) == {
            row["View"]
            for row in inventory
        },
    )

    previous_column_pairs = {
        (row["View"], row["Column"])
        for row in previous_columns
    }

    current_column_pairs = {
        (row["View"], row["Column"])
        for row in COLUMN_RESULTS
    }

    control(
        "No duplicated independent column coverage",
        0,
        len(
            previous_column_pairs
            & current_column_pairs
        ),
    )

    registered_pairs = {
        (row["View"], row["Column"])
        for row in registered_columns
    }

    control(
        "Complete combined registered column coverage",
        True,
        (
            previous_column_pairs
            | current_column_pairs
        ) == registered_pairs,
    )

    combined_views = (
        previous_views + VIEW_RESULTS
    )

    combined_columns = (
        previous_columns + COLUMN_RESULTS
    )

    control(
        "Combined independently validated views",
        16,
        len(combined_views),
    )

    control(
        "Combined independently validated columns",
        142,
        len(combined_columns),
    )

    control(
        "Combined independently validated rows",
        11854,
        sum(
            row["Rows"]
            for row in combined_views
        ),
    )

    control(
        "Combined independent cell comparisons",
        117809,
        sum(
            row["Cells_Compared"]
            for row in combined_columns
        ),
    )

    control(
        "Combined independent cell differences",
        0,
        sum(
            row["Differences"]
            for row in combined_columns
        ),
    )

    control(
        "Combined independent type differences",
        0,
        sum(
            row["Type_Differences"]
            for row in combined_columns
        ),
    )

    control(
        "Combined independent NULL count differences",
        0,
        sum(
            abs(
                row["Expected_NULLs"]
                - row["Actual_NULLs"]
            )
            for row in combined_columns
        ),
    )

    control(
        "Combined analytical null keys",
        0,
        sum(
            row["Null_Keys"]
            for row in combined_views
        ),
    )

    control(
        "Combined analytical duplicate keys",
        0,
        sum(
            row["Duplicate_Keys"]
            for row in combined_views
        ),
    )

    control(
        "Combined passed analytical views",
        16,
        sum(
            row["Passed"]
            for row in combined_views
        ),
    )

    control(
        "Combined passed analytical columns",
        142,
        sum(
            row["Passed"]
            for row in combined_columns
        ),
    )

    control(
        "Registered ratio fields independently assessed",
        4,
        len(RATIO_RESULTS),
    )

    control(
        "Independent ratio differences",
        0,
        sum(
            row["Differences"]
            for row in RATIO_RESULTS
        ),
    )

    COMBINED_COVERAGE_VERIFIED = True

    return combined_views, combined_columns


# ============================================================
# 22. GOVERNANCE
# ============================================================

def register_governance():
    phase(19, "Independent aggregation governance")

    rules = {
        "Production opened read-only": True,

        "Development opened read-only": True,

        "Previous independent validation authenticated":
            PREVIOUS_VALIDATION_AUTHENTICATED,

        "Enterprise baseline verified":
            BASELINE_VERIFIED,

        "Registered SQL definitions authenticated":
            SQL_DEFINITIONS_VERIFIED,

        "Independent Python aggregation completed":
            len(VIEW_RESULTS) == 9,

        "Exact scale-100 arithmetic used": True,

        "Ratio precision independently assessed":
            len(RATIO_RESULTS) == 4,

        "Complete combined analytical coverage":
            COMBINED_COVERAGE_VERIFIED,

        "Recorded labor costs preserved": True,

        "Recorded billing amounts preserved": True,

        "Operational exceptions preserved": True,

        "Cross-view reconciliation completed":
            bool(RECONCILIATION_RESULTS),

        "Employee-level validation records exported": False,

        "Customer-level validation records exported": False,

        "Source data modified": False,

        "SQL views created": False,

        "SQL views modified": False,

        "New foreign keys created": False,

        "Currency confirmed": False,

        "Monetary unit confirmed": False,

        "Historical rounding algorithm confirmed": False,

        "Business rounding policy approved": False,

        "Recognized revenue certified": False,

        "Service profitability certified": False,

        "Service-to-finance reconciliation certified": False,

        "Employee utilization certified": False,

        "Business KPIs certified": False,

        "Business approval completed": False,

        "Public release approved": False,

        "Production promotion performed": False,
    }

    for rule, status in rules.items():
        GOVERNANCE.append({
            "Rule": rule,
            "Status": status,
        })

    control(
        "Governance rules registered",
        31,
        len(GOVERNANCE),
    )


# ============================================================
# 23. FINAL PRESERVATION
# ============================================================

def final_preservation():
    global PRESERVATION_VERIFIED

    phase(20, "Final database and evidence preservation")

    DATABASE_PRESERVATION.clear()
    FILE_PRESERVATION.clear()

    for path, before_hash in PROTECTED_DATABASES.items():
        after_hash = (
            sha256_file(path)
            if path.is_file()
            else None
        )

        unchanged = before_hash == after_hash

        DATABASE_PRESERVATION.append({
            "Database": str(path),
            "Before_SHA256": before_hash,
            "After_SHA256": after_hash,
            "Unchanged": unchanged,
        })

        control(
            f"Final database preservation: {path.name}",
            before_hash,
            after_hash,
            fatal=False,
        )

        assert_no_sidecars(
            path,
            fatal=False,
        )

    for path, before_hash in PROTECTED_FILES.items():
        after_hash = (
            sha256_file(path)
            if path.is_file()
            else None
        )

        unchanged = before_hash == after_hash

        FILE_PRESERVATION.append({
            "File": str(path),
            "Before_SHA256": before_hash,
            "After_SHA256": after_hash,
            "Unchanged": unchanged,
        })

        control(
            f"Final evidence preservation: {path.name}",
            before_hash,
            after_hash,
            fatal=False,
        )

    PRESERVATION_VERIFIED = (
        len(DATABASE_PRESERVATION) == 11

        and len(FILE_PRESERVATION) == 105

        and all(
            row["Unchanged"]
            for row in DATABASE_PRESERVATION
        )

        and all(
            row["Unchanged"]
            for row in FILE_PRESERVATION
        )
    )

    control(
        "Complete final preservation assessment",
        True,
        PRESERVATION_VERIFIED,
        fatal=False,
    )

    log("Final preservation assessment completed.")


# ============================================================
# 24. REPORT GENERATION
# ============================================================

def generate_reports(
    combined_views,
    combined_columns,
    overview,
):
    phase(21, "Independent aggregation report generation")

    failed_controls = sum(
        row["Status"] != "PASS"
        for row in CONTROLS
    )

    passed = (
        EXECUTION_ERROR is None

        and failed_controls == 0

        and PREVIOUS_VALIDATION_AUTHENTICATED

        and BASELINE_VERIFIED

        and SQL_DEFINITIONS_VERIFIED

        and COMBINED_COVERAGE_VERIFIED

        and PRESERVATION_VERIFIED

        and len(VIEW_RESULTS) == 9

        and len(COLUMN_RESULTS) == 84

        and len(combined_views) == 16

        and len(combined_columns) == 142

        and len(RATIO_RESULTS) == 4

        and len(GOVERNANCE) == 31
    )

    reports = {
        "1115_service_independent_aggregation_evidence.json":
            EVIDENCE,

        "1116_service_independent_aggregation_schema.json":
            SCHEMA_RESULTS,

        "1117_service_independent_aggregation_views.json":
            VIEW_RESULTS,

        "1118_service_independent_aggregation_columns.json":
            COLUMN_RESULTS,

        "1119_service_independent_ratio_validation.json":
            RATIO_RESULTS,

        "1120_service_cross_view_reconciliation.json":
            RECONCILIATION_RESULTS,

        "1121_service_independent_operational_exceptions.json":
            EXCEPTION_RESULTS,

        "1122_service_combined_independent_views.json":
            combined_views,

        "1123_service_combined_independent_columns.json":
            combined_columns,

        "1124_service_independent_enterprise_overview.json":
            overview,

        "1125_service_independent_aggregation_governance.json":
            GOVERNANCE,

        "1126_service_independent_aggregation_database_preservation.json":
            DATABASE_PRESERVATION,

        "1127_service_independent_aggregation_file_preservation.json":
            FILE_PRESERVATION,
    }

    report_hashes = {}

    for filename, content in reports.items():
        path = ARCHIVE / filename

        write_json(path, content)

        report_hashes[filename] = sha256_file(path)

    log("Supporting aggregation validation reports written.")

    for filename, records in (
        (
            "1128_service_independent_aggregation_controls.json",
            CONTROLS,
        ),
        (
            "1129_service_independent_aggregation_events.json",
            EVENTS,
        ),
    ):
        path = ARCHIVE / filename

        write_json(path, records)

        report_hashes[filename] = sha256_file(path)

    for filename in (
        "controls.jsonl",
        "events.jsonl",
    ):
        path = ARCHIVE / filename

        if path.exists():
            report_hashes[filename] = sha256_file(path)

    summary = {
        "Run_ID": RUN_ID,
        "Script": SCRIPT,
        "Version": VERSION,

        "Previous_Run_ID": PREVIOUS_RUN_ID,

        "Previous_Summary_SHA256":
            PREVIOUS_SUMMARY_SHA256,

        "Production_SHA256":
            PRODUCTION_SHA256,

        "Development_SHA256":
            DEVELOPMENT_SHA256,

        "Controls_Assessed":
            len(CONTROLS),

        "Controls_Passed":
            len(CONTROLS) - failed_controls,

        "Controls_Failed":
            failed_controls,

        "Historical_Evidence_Files":
            len(PROTECTED_FILES),

        "Protected_Databases":
            len(PROTECTED_DATABASES),

        "Previous_Validation_Authenticated":
            PREVIOUS_VALIDATION_AUTHENTICATED,

        "Enterprise_Baseline_Verified":
            BASELINE_VERIFIED,

        "Registered_SQL_Definitions_Verified":
            SQL_DEFINITIONS_VERIFIED,

        "Independent_Aggregation_Views":
            len(VIEW_RESULTS),

        "Independent_Aggregation_Columns":
            len(COLUMN_RESULTS),

        "Independent_Aggregation_Rows":
            sum(
                row["Rows"]
                for row in VIEW_RESULTS
            ),

        "Independent_Aggregation_Cells":
            sum(
                row["Cells_Compared"]
                for row in COLUMN_RESULTS
            ),

        "Independent_Aggregation_Differences":
            sum(
                row["Differences"]
                for row in COLUMN_RESULTS
            ),

        "Independent_Ratio_Fields":
            len(RATIO_RESULTS),

        "Independent_Ratio_Positions":
            sum(
                row["Non_NULL_Positions"]
                for row in RATIO_RESULTS
            ),

        "Independent_Ratio_NULLs":
            sum(
                row["NULL_Positions"]
                for row in RATIO_RESULTS
            ),

        "Independent_Ratio_Differences":
            sum(
                row["Differences"]
                for row in RATIO_RESULTS
            ),

        "Ratio_Absolute_Tolerance":
            str(RATIO_TOLERANCE),

        "Maximum_Ratio_Absolute_Error":
            str(
                max(
                    (
                        Decimal(
                            row["Maximum_Absolute_Error"]
                        )
                        for row in RATIO_RESULTS
                    ),
                    default=Decimal("0"),
                )
            ),

        "Cross_View_Reconciliation_Controls":
            len(RECONCILIATION_RESULTS),

        "Cross_View_Reconciliation_Failures":
            sum(
                not row["Passed"]
                for row in RECONCILIATION_RESULTS
            ),

        "Operational_Exception_Categories":
            len(EXCEPTION_RESULTS),

        "Combined_Independent_Views":
            len(combined_views),

        "Combined_Independent_Columns":
            len(combined_columns),

        "Combined_Independent_Rows":
            sum(
                row["Rows"]
                for row in combined_views
            ),

        "Combined_Independent_Cells":
            sum(
                row["Cells_Compared"]
                for row in combined_columns
            ),

        "Combined_Independent_Cell_Differences":
            sum(
                row["Differences"]
                for row in combined_columns
            ),

        "Combined_Independent_Type_Differences":
            sum(
                row["Type_Differences"]
                for row in combined_columns
            ),

        "Combined_Independent_NULL_Differences":
            sum(
                abs(
                    row["Expected_NULLs"]
                    - row["Actual_NULLs"]
                )
                for row in combined_columns
            ),

        "Combined_Independent_Null_Keys":
            sum(
                row["Null_Keys"]
                for row in combined_views
            ),

        "Combined_Independent_Duplicate_Keys":
            sum(
                row["Duplicate_Keys"]
                for row in combined_views
            ),

        "Full_Independent_Column_Coverage":
            COMBINED_COVERAGE_VERIFIED,

        "Governance_Rules":
            len(GOVERNANCE),

        "All_Databases_Unchanged":
            len(DATABASE_PRESERVATION) == 11

            and all(
                row["Unchanged"]
                for row in DATABASE_PRESERVATION
            ),

        "All_Protected_Files_Unchanged":
            len(FILE_PRESERVATION) == 105

            and all(
                row["Unchanged"]
                for row in FILE_PRESERVATION
            ),

        "Source_Data_Modifications": 0,
        "SQL_Views_Created": 0,
        "SQL_Views_Modified": 0,
        "New_Foreign_Keys": 0,

        "Employee_Level_Records_Exported": 0,
        "Customer_Level_Records_Exported": 0,

        "Currency_Confirmed": False,
        "Monetary_Unit_Confirmed": False,

        "Historical_Rounding_Algorithm_Confirmed":
            False,

        "Business_Rounding_Policy_Approved":
            False,

        "Recognized_Revenue_Certified": False,

        "Service_Profitability_Certified": False,

        "Service_To_Finance_Reconciled": False,

        "Employee_Utilization_Certified": False,

        "Business_KPIs_Certified": 0,

        "Business_Approval_Completed": False,

        "Public_Release_Approved": False,

        "Independent_Aggregation_Validation_Passed":
            passed,

        "Combined_Independent_Validation_Passed":
            passed,

        "Ready_For_Independent_Evidence_Review":
            passed,

        "Ready_For_Script_49C3":
            passed,

        "Production_Database_Promoted":
            False,

        "Execution_Error":
            EXECUTION_ERROR,

        "Execution_Time_Seconds":
            round(
                time.perf_counter() - START_TIME,
                2,
            ),

        "Archive":
            str(ARCHIVE),

        "Report_SHA256":
            report_hashes,
    }

    summary_path = (
        ARCHIVE
        / "1130_service_independent_aggregation_summary.json"
    )

    write_json(
        summary_path,
        summary,
    )

    print("\n" + "=" * 75)

    print(
        "SERVICE MANAGEMENT INDEPENDENT "
        "AGGREGATION VALIDATION"
    )

    print("=" * 75)

    for key, value in summary.items():
        if key != "Report_SHA256":
            print(f"{key}: {value}")

    print("\nAGGREGATION VIEW VALIDATION")

    for row in VIEW_RESULTS:
        print(
            f"{row['View']}: "
            f"{row['Rows']:,} rows; "
            f"{row['Columns']} columns; "
            f"{row['Cells_Compared']:,} cells; "
            f"{row['Differences']} differences"
        )

    print("\nRATIO VALIDATION")

    for row in RATIO_RESULTS:
        print(
            f"{row['View']}.{row['Column']}: "
            f"{row['Non_NULL_Positions']} positions; "
            f"{row['Differences']} differences; "
            f"maximum error="
            f"{row['Maximum_Absolute_Error']}"
        )

    print("\nENTERPRISE SERVICE DIAGNOSTIC TOTALS")

    for key, value in overview.items():
        print(f"{key}: {value}")

    print("\nFINAL SUMMARY")

    print(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
        )
    )

    print(
        "\nSummary SHA256:",
        sha256_file(summary_path),
    )

    print("=" * 75)

    return passed


# ============================================================
# 25. MAIN EXECUTION
# ============================================================

def main():
    global PRODUCTION_CONNECTION
    global DEVELOPMENT_CONNECTION
    global EXECUTION_ERROR

    combined_views = []
    combined_columns = []

    overview = {}

    passed = False

    try:
        execution_preflight()

        authenticate_previous()

        protect_inherited_evidence()

        protect_databases()

        PRODUCTION_CONNECTION = readonly_connection(
            PRODUCTION_DB
        )

        DEVELOPMENT_CONNECTION = readonly_connection(
            DEVELOPMENT_DB
        )

        verify_baseline()

        inventory, columns = verify_sql_definitions()

        (
            engagements,
            assignments,
            labor,
            billing,
        ) = load_sources()

        assignment_reconciliation = (
            reconstruct_assignment_reconciliation(
                assignments,
                labor,
                columns,
            )
        )

        reconstruct_engagement_hours(
            engagements,
            assignments,
            labor,
            billing,
            columns,
        )

        (
            billing_periods,
            allocation_statistics,
        ) = reconstruct_billing_periods(
            labor,
            billing,
            columns,
        )

        reconstruct_engagement_contribution(
            engagements,
            labor,
            billing,
            columns,
        )

        reconstruct_monthly_labor(
            labor,
            columns,
        )

        reconstruct_monthly_billing(
            billing,
            columns,
        )

        reconstruct_role_diagnostic(
            assignment_reconciliation,
            columns,
        )

        reconstruct_operational_exceptions(
            assignment_reconciliation,
            labor,
            billing,
            billing_periods,
            allocation_statistics,
            columns,
        )

        overview = reconstruct_enterprise_overview(
            engagements,
            assignments,
            labor,
            billing,
            columns,
        )

        validate_cross_view_reconciliation(
            overview
        )

        (
            combined_views,
            combined_columns,
        ) = validate_combined_coverage(
            inventory,
            columns,
        )

        register_governance()

    except Exception as error:
        EXECUTION_ERROR = (
            f"{type(error).__name__}: {error}"
        )

        log(EXECUTION_ERROR)

        write_json(
            ARCHIVE / "execution_error.json",
            {
                "Script": SCRIPT,
                "Run_ID": RUN_ID,
                "Phase": PHASE,
                "Error": EXECUTION_ERROR,
            },
        )

    finally:
        try:
            for connection in (
                PRODUCTION_CONNECTION,
                DEVELOPMENT_CONNECTION,
            ):
                if connection is not None:
                    connection.close()

            final_preservation()

        except Exception as error:
            message = (
                f"Preservation error: "
                f"{type(error).__name__}: {error}"
            )

            if EXECUTION_ERROR is None:
                EXECUTION_ERROR = message

            else:
                EXECUTION_ERROR += "; " + message

            log(message)

        try:
            passed = generate_reports(
                combined_views,
                combined_columns,
                overview,
            )

        finally:
            if LOCK_ACQUIRED and LOCK_FILE.exists():
                LOCK_FILE.unlink()

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
