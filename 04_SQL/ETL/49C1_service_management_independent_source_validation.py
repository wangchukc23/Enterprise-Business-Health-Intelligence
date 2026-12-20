
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
Charles River Home Furnishings

Script 49C1:
Independent Service Management Source-to-View Validation

Version: 1.0

Purpose:
    Independently validate seven source-level Service Management
    analytical views using original production source records.

Safety:
    Production and development databases are opened read-only.
    No source records or SQL definitions are modified.
    No production promotion is performed.
    No employee-level or customer-level records are exported.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import sys
import time
import traceback

from collections import Counter, defaultdict
from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

SCRIPT = "49C1"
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

PREVIOUS_RUN_ID = "20261213_135319_790089"

PREVIOUS_ARCHIVE = (
    BACKUP_DIR
    / "Service_Management_SQL_Development_Runs"
    / PREVIOUS_RUN_ID
)

PREVIOUS_SUMMARY = (
    PREVIOUS_ARCHIVE
    / "1102_service_sql_development_summary.json"
)

PREVIOUS_SUMMARY_SHA256 = (
    "265F7097DA342E25AE23D71BCE93EA50E"
    "418342DB903A87AF7C2E064BBD68F69"
)

PRODUCTION_SHA256 = (
    "2267A169252079702BE02C02DAF7230C5"
    "B66EC13FF7CA65580AA2C8BC6638A81"
)

DEVELOPMENT_SHA256 = (
    "FED032A4D6BF040637E0C0CDC765C18CA"
    "14D68CF4FC2D920C290E7397AC63427"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    BACKUP_DIR
    / "Service_Management_Independent_Source_Validation_Runs"
    / RUN_ID
)

LOCK_FILE = (
    DATABASE_DIR
    / "49C1_service_independent_source_validation.lock"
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
    "vw_service_engagement_base": 239,
    "vw_service_assignment_base": 561,
    "vw_service_labor_base": 2872,
    "vw_service_billing_base": 439,
    "vw_service_labor_cost_diagnostic": 2872,
    "vw_service_billing_formula_diagnostic": 439,
    "vw_service_time_billing_allocation": 2872,
}

EXPECTED_VIEW_COLUMNS = {
    "vw_service_engagement_base": 4,
    "vw_service_assignment_base": 6,
    "vw_service_labor_base": 11,
    "vw_service_billing_base": 9,
    "vw_service_labor_cost_diagnostic": 10,
    "vw_service_billing_formula_diagnostic": 8,
    "vw_service_time_billing_allocation": 10,
}

EXPECTED_EXCEPTIONS = {
    "Labor_Cost_Reconstruction_Differences": 14,
    "Billing_Formula_Differences": 0,
    "Unique_Billing_Allocations": 2871,
    "Unmatched_Billing_Allocations": 1,
    "Ambiguous_Billing_Allocations": 0,
    "Unmatched_Billable_Hours_S100": 0,
    "Unmatched_NonBillable_Hours_S100": 0,
}

START_TIME = time.perf_counter()

CONTROLS = []
EVENTS = []
EVIDENCE = []
COLUMN_RESULTS = []
VIEW_RESULTS = []
RELATIONSHIP_RESULTS = []
EXCEPTION_RESULTS = []
SCHEMA_RESULTS = []
GOVERNANCE = []
DATABASE_PRESERVATION = []
FILE_PRESERVATION = []

PROTECTED_DATABASES = {}
PROTECTED_FILES = {}

PHASE = "Initialization"
EXECUTION_ERROR = None
LOCK_ACQUIRED = False

PRODUCTION_CONNECTION = None
DEVELOPMENT_CONNECTION = None

BASELINE_VERIFIED = False
SQL_DEFINITIONS_VERIFIED = False
PRESERVATION_VERIFIED = False
ALL_COMPARISONS_COMPLETED = False

ARCHIVE.mkdir(parents=True, exist_ok=False)


# ============================================================
# 2. GENERAL UTILITIES
# ============================================================

def sha256_file(path):
    digest = hashlib.sha256()

    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)

    return digest.hexdigest().upper()


def sha256_text(value):
    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest().upper()


def valid_sha256(value):
    return (
        isinstance(value, str)
        and re.fullmatch(r"[0-9A-Fa-f]{64}", value) is not None
    )


def read_json(path):
    with Path(path).open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def read_jsonl(path):
    with Path(path).open("r", encoding="utf-8-sig") as handle:
        return [
            json.loads(line)
            for line in handle
            if line.strip()
        ]


def write_json(path, content):
    with Path(path).open(
        "w", encoding="utf-8", newline="\n"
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
        "a", encoding="utf-8", newline="\n"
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
    elapsed = round(time.perf_counter() - START_TIME, 2)

    record = {
        "Timestamp": datetime.now().isoformat(),
        "Elapsed_Seconds": elapsed,
        "Phase": PHASE,
        "Message": str(message),
    }

    EVENTS.append(record)
    append_jsonl(ARCHIVE / "events.jsonl", record)

    print(f"[{elapsed:.2f}s] {message}", flush=True)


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
    append_jsonl(ARCHIVE / "controls.jsonl", record)

    if not passed and fatal:
        raise RuntimeError(
            f"Control failed: {description}; "
            f"expected={expected}; actual={actual}"
        )

    return passed


def quote_identifier(value):
    return '"' + str(value).replace('"', '""') + '"'


def scalar(connection, sql, parameters=()):
    return connection.execute(
        sql, parameters
    ).fetchone()[0]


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


def assert_no_sidecars(path):
    for suffix in ("-wal", "-shm", "-journal"):
        sidecar = Path(str(path) + suffix)

        control(
            f"No active database sidecar: {sidecar.name}",
            False,
            sidecar.exists(),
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
# 3. EXACT NUMERICAL RECONSTRUCTION
# ============================================================

def decimal_value(value):
    if value is None:
        raise ValueError("Unexpected NULL numerical value.")

    result = Decimal(str(value))

    if not result.is_finite():
        raise ValueError("Non-finite numerical value.")

    return result


def scale100(value):
    result = decimal_value(value) * Decimal("100")

    if result != result.to_integral_value():
        raise ValueError(
            "Source value exceeds registered scale-100 precision."
        )

    integer = int(result)

    if integer < 0:
        raise ValueError(
            "Unexpected negative source numerical value."
        )

    if integer > 9223372036854775807:
        raise OverflowError("SQLite integer range exceeded.")

    return integer


def reconstruct_amount(hours_s100, rate_s100):
    result = (
        Decimal(hours_s100)
        * Decimal(rate_s100)
        / Decimal("100")
    )

    return int(
        result.quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP,
        )
    )


def parse_date(value):
    if value is None:
        raise ValueError("Unexpected NULL source date.")

    return date.fromisoformat(str(value)[:10])


def exact_equal(expected, actual):
    if expected is None or actual is None:
        return expected is None and actual is None

    if type(expected) is int:
        return type(actual) is int and expected == actual

    return (
        type(expected) is type(actual)
        and expected == actual
    )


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

    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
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
            f"Consistent registered fingerprint: {path.name}",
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
    phase(2, "Script 49B historical evidence authentication")

    authenticate_file(
        PREVIOUS_SUMMARY,
        PREVIOUS_SUMMARY_SHA256,
    )

    summary = read_json(PREVIOUS_SUMMARY)

    required = {
        "Run_ID": PREVIOUS_RUN_ID,
        "Script": "49B",
        "Version": "1.1",
        "Production_SHA256": PRODUCTION_SHA256,
        "Development_SHA256": DEVELOPMENT_SHA256,
        "Controls_Assessed": 1323,
        "Controls_Passed": 1323,
        "Controls_Failed": 0,
        "Historical_Evidence_Files": 74,
        "Protected_Databases": 10,
        "Enterprise_Tables": 85,
        "Enterprise_Source_And_Audit_Records": 2270350,
        "Existing_Enterprise_SQL_Views": 148,
        "Service_SQL_Views_Committed": 16,
        "Total_Development_SQL_Views": 164,
        "Service_Analytical_Columns": 142,
        "Base_Numerical_Positions_Validated": 13844,
        "Base_Numerical_Differences": 0,
        "Numerical_Control_Failures": 0,
        "Analytical_Null_Keys": 0,
        "Analytical_Duplicate_Keys": 0,
        "All_Protected_Databases_Unchanged": True,
        "All_Protected_Files_Unchanged": True,
        "Enterprise_Source_Preserved": True,
        "Existing_SQL_Definitions_Preserved": True,
        "Source_Data_Modifications": 0,
        "Existing_SQL_View_Modifications": 0,
        "Candidate_Transaction_Committed": True,
        "Development_Database_Published": True,
        "Service_SQL_Development_Passed": True,
        "Ready_For_Script_49C1": True,
        "Production_Database_Promoted": False,
        "Execution_Error": None,
    }

    for field, expected in required.items():
        control(
            f"Previous summary: {field}",
            expected,
            summary.get(field),
        )

    registry = summary["Report_SHA256"]

    control(
        "Registered historical supporting reports",
        14,
        len(registry),
    )

    for filename, expected_hash in registry.items():
        control(
            "Registered report uses a local filename",
            filename,
            Path(filename).name,
        )

        authenticate_file(
            PREVIOUS_ARCHIVE / filename,
            expected_hash,
        )

    previous_controls = read_json(
        PREVIOUS_ARCHIVE
        / "1100_service_sql_development_controls.json"
    )

    previous_events = read_json(
        PREVIOUS_ARCHIVE
        / "1101_service_sql_development_events.json"
    )

    control(
        "Previous control records",
        1323,
        len(previous_controls),
    )

    control(
        "Previous failed control records",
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
        ] == list(range(1, 1324)),
    )

    for filename, expected_records in (
        ("controls.jsonl", previous_controls),
        ("events.jsonl", previous_events),
    ):
        path = PREVIOUS_ARCHIVE / filename

        control(
            f"Incremental log equivalence: {filename}",
            True,
            read_jsonl(path) == expected_records,
        )

        authenticate_file(path, sha256_file(path))

    log("Script 49B evidence authenticated.")

    return summary


def protect_inherited_evidence():
    phase(3, "Inherited historical evidence preservation")

    records = read_json(
        PREVIOUS_ARCHIVE
        / "1099_service_sql_file_preservation.json"
    )

    control(
        "Inherited historical evidence records",
        74,
        len(records),
    )

    for record in records:
        control(
            "Historical evidence previously unchanged",
            True,
            record["Unchanged"],
        )

        control(
            "Historical evidence before/after agreement",
            record["Before_SHA256"],
            record["After_SHA256"],
        )

        authenticate_file(
            Path(record["File"]),
            record["After_SHA256"],
        )

    control(
        "Total unique protected historical files",
        91,
        len(PROTECTED_FILES),
    )

    log(
        f"Protected historical evidence files: "
        f"{len(PROTECTED_FILES)}"
    )


# ============================================================
# 6. DATABASE AUTHENTICATION
# ============================================================

def protect_databases():
    phase(4, "Protected database authentication")

    records = read_json(
        PREVIOUS_ARCHIVE
        / "1098_service_sql_database_preservation.json"
    )

    control(
        "Inherited protected database records",
        10,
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
        "Production database registered fingerprint",
        PRODUCTION_SHA256,
        PROTECTED_DATABASES.get(PRODUCTION_DB),
    )

    PROTECTED_DATABASES[DEVELOPMENT_DB] = DEVELOPMENT_SHA256

    control(
        "Protected database count",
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

    phase(5, "Enterprise database baseline verification")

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

        integrity = [
            row[0]
            for row in connection.execute(
                "PRAGMA integrity_check"
            )
        ]

        control(
            f"{label} integrity check",
            ["ok"],
            integrity,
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
        unchanged = development_schema.get(key) == definition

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
# 8. SQL DEFINITION AUTHENTICATION
# ============================================================

def verify_sql_definitions():
    global SQL_DEFINITIONS_VERIFIED

    phase(6, "Registered SQL definition authentication")

    definitions = read_json(
        PREVIOUS_ARCHIVE
        / "1093_service_sql_definitions.json"
    )

    inventory = read_json(
        PREVIOUS_ARCHIVE
        / "1090_service_sql_view_inventory.json"
    )

    columns = read_json(
        PREVIOUS_ARCHIVE
        / "1091_service_sql_column_inventory.json"
    )

    control("Registered SQL definitions", 16, len(definitions))
    control("Registered analytical views", 16, len(inventory))
    control("Registered analytical columns", 142, len(columns))

    registered_views = {
        record["View"]
        for record in inventory
    }

    control(
        "Unique registered analytical views",
        16,
        len(registered_views),
    )

    control(
        "Definition and inventory view agreement",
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
            WHERE type = 'view' AND name = ?
            """,
            (name,),
        )

        control(
            f"Development SQL definition: {name}",
            True,
            actual_sql == registered_sql,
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
            table_columns(DEVELOPMENT_CONNECTION, name),
        )

    SQL_DEFINITIONS_VERIFIED = True

    return inventory, columns


# ============================================================
# 9. SOURCE RECORDS AND RELATIONSHIPS
# ============================================================

def index_records(records, key, label):
    index = {}

    for record in records:
        value = record[key]

        if value is None:
            raise RuntimeError(
                f"NULL source key detected: {label}"
            )

        if value in index:
            raise RuntimeError(
                f"Duplicate source key detected: {label}"
            )

        index[value] = record

    control(
        f"Unique source keys: {label}",
        len(records),
        len(index),
    )

    return index


def relationship_control(name, records, predicate):
    failures = sum(
        not predicate(record)
        for record in records
    )

    RELATIONSHIP_RESULTS.append({
        "Relationship": name,
        "Records_Assessed": len(records),
        "Unmatched_Records": failures,
        "Passed": failures == 0,
        "Business_Relationship_Approved": False,
    })

    control(
        f"Observed relationship: {name}",
        0,
        failures,
    )


def load_sources():
    phase(7, "Independent source schema and relationship validation")

    sources = {}

    for name, expected_count in EXPECTED_SOURCE_COUNTS.items():
        production_rows = table_rows(
            PRODUCTION_CONNECTION, name
        )

        development_rows = table_rows(
            DEVELOPMENT_CONNECTION, name
        )

        control(
            f"Production source count: {name}",
            expected_count,
            len(production_rows),
        )

        control(
            f"Development source count: {name}",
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
            f"Source record preservation: {name}",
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

    engagements = sources["ServiceEngagement"]
    assignments = sources["ServiceEngagementAssignment"]
    labor = sources["ServiceTimeEntry"]
    billing = sources["ServiceBillingLine"]

    engagement_index = index_records(
        engagements,
        "ServiceEngagementID",
        "ServiceEngagement",
    )

    assignment_index = index_records(
        assignments,
        "ServiceEngagementAssignmentID",
        "ServiceEngagementAssignment",
    )

    index_records(
        labor,
        "ServiceTimeEntryID",
        "ServiceTimeEntry",
    )

    index_records(
        billing,
        "ServiceBillingLineID",
        "ServiceBillingLine",
    )

    employee_ids = {
        row[0]
        for row in PRODUCTION_CONNECTION.execute(
            "SELECT EmployeeID FROM Employee"
        )
    }

    invoice_line_ids = {
        row[0]
        for row in PRODUCTION_CONNECTION.execute(
            "SELECT SalesInvoiceLineID FROM SalesInvoiceLine"
        )
    }

    relationship_control(
        "Assignment to engagement",
        assignments,
        lambda row:
            row["ServiceEngagementID"] in engagement_index,
    )

    relationship_control(
        "Assignment to employee",
        assignments,
        lambda row:
            row["EmployeeID"] in employee_ids,
    )

    relationship_control(
        "Time entry to assignment",
        labor,
        lambda row:
            row["ServiceEngagementAssignmentID"]
            in assignment_index,
    )

    relationship_control(
        "Time entry to engagement",
        labor,
        lambda row:
            row["ServiceEngagementID"] in engagement_index,
    )

    relationship_control(
        "Time entry to employee",
        labor,
        lambda row:
            row["EmployeeID"] in employee_ids,
    )

    relationship_control(
        "Time entry assignment engagement consistency",
        labor,
        lambda row:
            assignment_index[
                row["ServiceEngagementAssignmentID"]
            ]["ServiceEngagementID"]
            == row["ServiceEngagementID"],
    )

    relationship_control(
        "Time entry assignment employee consistency",
        labor,
        lambda row:
            assignment_index[
                row["ServiceEngagementAssignmentID"]
            ]["EmployeeID"] == row["EmployeeID"],
    )

    relationship_control(
        "Billing line to engagement",
        billing,
        lambda row:
            row["ServiceEngagementID"] in engagement_index,
    )

    relationship_control(
        "Billing line to invoice line",
        billing,
        lambda row:
            row["SalesInvoiceLineID"] in invoice_line_ids,
    )

    relationship_control(
        "Billing period chronology",
        billing,
        lambda row:
            parse_date(row["BillingPeriodStartDate"])
            <= parse_date(row["BillingPeriodEndDate"]),
    )

    control(
        "Total service source records",
        4111,
        sum(len(rows) for rows in sources.values()),
    )

    return sources


# ============================================================
# 10. INDEPENDENT CELL-BY-CELL COMPARISON
# ============================================================

def validate_view(name, expected_rows, key, registered_columns):
    actual_rows = table_rows(
        DEVELOPMENT_CONNECTION, name
    )

    expected_count = EXPECTED_VIEW_COUNTS[name]

    control(
        f"Reconstructed row count: {name}",
        expected_count,
        len(expected_rows),
    )

    control(
        f"Actual row count: {name}",
        expected_count,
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
        f"Registered column count: {name}",
        EXPECTED_VIEW_COLUMNS[name],
        len(columns),
    )

    expected_index = index_records(
        expected_rows, key, f"Expected {name}"
    )

    actual_index = index_records(
        actual_rows, key, f"Actual {name}"
    )

    control(
        f"Complete analytical key coverage: {name}",
        True,
        set(expected_index) == set(actual_index),
    )

    control(
        f"Reconstructed column coverage: {name}",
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
        null_expected = 0
        null_actual = 0
        type_differences = 0

        for identifier, expected_row in expected_index.items():
            expected = expected_row[column]
            actual = actual_index[identifier][column]

            null_expected += expected is None
            null_actual += actual is None

            if type(expected) is not type(actual):
                type_differences += 1

            if not exact_equal(expected, actual):
                differences += 1

        total_differences += differences
        total_cells += len(expected_rows)

        COLUMN_RESULTS.append({
            "View": name,
            "Column": column,
            "Cells_Compared": len(expected_rows),
            "Differences": differences,
            "Type_Differences": type_differences,
            "Expected_NULLs": null_expected,
            "Actual_NULLs": null_actual,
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
            null_expected,
            null_actual,
            fatal=False,
        )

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

    log(
        f"{name}: "
        f"{len(expected_rows):,} rows; "
        f"{len(columns)} columns; "
        f"{total_cells:,} cells; "
        f"{total_differences:,} differences"
    )


# ============================================================
# 11. ENGAGEMENT BASE RECONSTRUCTION
# ============================================================

def reconstruct_engagements(sources, columns):
    phase(8, "Independent engagement base validation")

    expected = []

    for row in sources["ServiceEngagement"]:
        expected.append({
            "ServiceEngagementID":
                row["ServiceEngagementID"],
            "EngagementStatus":
                row["Status"],
            "PlannedHours_S100":
                scale100(row["PlannedHours"]),
            "EngagementHourlyRate_S100":
                scale100(row["HourlyRate"]),
        })

    validate_view(
        "vw_service_engagement_base",
        expected,
        "ServiceEngagementID",
        columns,
    )

    control(
        "Independent total planned hours S100",
        1964454,
        sum(row["PlannedHours_S100"] for row in expected),
    )

    return expected


# ============================================================
# 12. ASSIGNMENT BASE RECONSTRUCTION
# ============================================================

def reconstruct_assignments(sources, columns):
    phase(9, "Independent assignment base validation")

    expected = []

    for row in sources["ServiceEngagementAssignment"]:
        expected.append({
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
        })

    validate_view(
        "vw_service_assignment_base",
        expected,
        "ServiceEngagementAssignmentID",
        columns,
    )

    control(
        "Independent total assigned hours S100",
        1964454,
        sum(row["AssignedHours_S100"] for row in expected),
    )

    return expected


# ============================================================
# 13. LABOR BASE RECONSTRUCTION
# ============================================================

def reconstruct_labor(sources, columns):
    phase(10, "Independent labor base validation")

    expected = []

    for row in sources["ServiceTimeEntry"]:
        billable = scale100(row["BillableHours"])
        nonbillable = scale100(row["NonBillableHours"])

        expected.append({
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

    validate_view(
        "vw_service_labor_base",
        expected,
        "ServiceTimeEntryID",
        columns,
    )

    totals = {
        "BillableHours_S100": 1962749,
        "NonBillableHours_S100": 96624,
        "RecordedHours_S100": 2059373,
        "RecordedLaborCost_S100": 65177365,
    }

    for column, expected_total in totals.items():
        control(
            f"Independent labor total: {column}",
            expected_total,
            sum(row[column] for row in expected),
        )

    return expected


# ============================================================
# 14. BILLING BASE RECONSTRUCTION
# ============================================================

def reconstruct_billing(sources, columns):
    phase(11, "Independent billing base validation")

    expected = []

    for row in sources["ServiceBillingLine"]:
        expected.append({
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
        })

    validate_view(
        "vw_service_billing_base",
        expected,
        "ServiceBillingLineID",
        columns,
    )

    control(
        "Independent total billed hours S100",
        1962749,
        sum(row["BilledHours_S100"] for row in expected),
    )

    control(
        "Independent recorded billing S100",
        351980555,
        sum(row["RecordedBilling_S100"] for row in expected),
    )

    return expected


# ============================================================
# 15. LABOR COST DIAGNOSTIC
# ============================================================

def reconstruct_labor_cost(labor, columns):
    phase(12, "Independent labor cost reconstruction")

    expected = []

    for row in labor:
        reconstructed = reconstruct_amount(
            row["RecordedHours_S100"],
            row["CostRate_S100"],
        )

        recorded = row["RecordedLaborCost_S100"]

        expected.append({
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
            "RecordedHours_S100":
                row["RecordedHours_S100"],
            "CostRate_S100":
                row["CostRate_S100"],
            "RecordedLaborCost_S100":
                recorded,
            "ReconstructedLaborCost_S100":
                reconstructed,
            "LaborCostVariance_S100":
                recorded - reconstructed,
        })

    validate_view(
        "vw_service_labor_cost_diagnostic",
        expected,
        "ServiceTimeEntryID",
        columns,
    )

    variances = [
        row["LaborCostVariance_S100"]
        for row in expected
    ]

    control(
        "Preserved labor cost reconstruction exceptions",
        14,
        sum(value != 0 for value in variances),
    )

    control(
        "Labor reconstruction signed variance S100",
        -14,
        sum(variances),
    )

    control(
        "Labor reconstruction absolute variance S100",
        14,
        sum(abs(value) for value in variances),
    )

    control(
        "Maximum labor reconstruction variance S100",
        1,
        max(abs(value) for value in variances),
    )

    EXCEPTION_RESULTS.append({
        "Exception": "Labor cost reconstruction",
        "Observed_Occurrences": 14,
        "Signed_Variance_S100": sum(variances),
        "Absolute_Variance_S100":
            sum(abs(value) for value in variances),
        "Recorded_Cost_Preserved": True,
        "Historical_Rounding_Algorithm_Confirmed": False,
        "Business_Rounding_Policy_Approved": False,
    })

    return expected


# ============================================================
# 16. BILLING FORMULA DIAGNOSTIC
# ============================================================

def reconstruct_billing_formula(billing, columns):
    phase(13, "Independent billing formula reconstruction")

    expected = []

    for row in billing:
        reconstructed = reconstruct_amount(
            row["BilledHours_S100"],
            row["BillingHourlyRate_S100"],
        )

        recorded = row["RecordedBilling_S100"]

        expected.append({
            "ServiceBillingLineID":
                row["ServiceBillingLineID"],
            "ServiceEngagementID":
                row["ServiceEngagementID"],
            "SalesInvoiceLineID":
                row["SalesInvoiceLineID"],
            "BilledHours_S100":
                row["BilledHours_S100"],
            "BillingHourlyRate_S100":
                row["BillingHourlyRate_S100"],
            "RecordedBilling_S100":
                recorded,
            "ReconstructedBilling_S100":
                reconstructed,
            "BillingFormulaVariance_S100":
                recorded - reconstructed,
        })

    validate_view(
        "vw_service_billing_formula_diagnostic",
        expected,
        "ServiceBillingLineID",
        columns,
    )

    differences = sum(
        row["BillingFormulaVariance_S100"] != 0
        for row in expected
    )

    control(
        "Independent billing formula differences",
        0,
        differences,
    )

    EXCEPTION_RESULTS.append({
        "Exception": "Billing formula reconstruction",
        "Observed_Occurrences": differences,
        "Recorded_Billing_Preserved": True,
        "Recognized_Revenue_Certified": False,
    })

    return expected


# ============================================================
# 17. INDEPENDENT TIME-TO-BILLING ALLOCATION
# ============================================================

def reconstruct_allocation(labor, billing, columns):
    phase(14, "Independent time-to-billing allocation")

    billing_by_engagement = defaultdict(list)

    for row in billing:
        billing_by_engagement[
            row["ServiceEngagementID"]
        ].append((
            row["ServiceBillingLineID"],
            parse_date(row["BillingPeriodStartDate"]),
            parse_date(row["BillingPeriodEndDate"]),
        ))

    expected = []

    for row in labor:
        work_date = parse_date(row["WorkDate"])

        matches = [
            billing_id
            for billing_id, start, end
            in billing_by_engagement[
                row["ServiceEngagementID"]
            ]
            if start <= work_date <= end
        ]

        match_count = len(matches)

        if match_count == 0:
            allocation_status = "UNMATCHED"
            allocated_id = None

        elif match_count == 1:
            allocation_status = "UNIQUE"
            allocated_id = matches[0]

        else:
            allocation_status = "AMBIGUOUS"
            allocated_id = None

        expected.append({
            "ServiceTimeEntryID":
                row["ServiceTimeEntryID"],
            "ServiceEngagementID":
                row["ServiceEngagementID"],
            "WorkDate":
                row["WorkDate"],
            "BillingStatus":
                row["BillingStatus"],
            "BillableHours_S100":
                row["BillableHours_S100"],
            "NonBillableHours_S100":
                row["NonBillableHours_S100"],
            "RecordedHours_S100":
                row["RecordedHours_S100"],
            "BillingPeriodMatchCount":
                match_count,
            "AllocatedBillingLineID":
                allocated_id,
            "AllocationStatus":
                allocation_status,
        })

    validate_view(
        "vw_service_time_billing_allocation",
        expected,
        "ServiceTimeEntryID",
        columns,
    )

    statuses = Counter(
        row["AllocationStatus"]
        for row in expected
    )

    control(
        "Unique billing allocations",
        2871,
        statuses["UNIQUE"],
    )

    control(
        "Unmatched billing allocations",
        1,
        statuses["UNMATCHED"],
    )

    control(
        "Ambiguous billing allocations",
        0,
        statuses["AMBIGUOUS"],
    )

    unmatched = [
        row
        for row in expected
        if row["AllocationStatus"] == "UNMATCHED"
    ]

    control(
        "Unmatched billable hours S100",
        0,
        sum(
            row["BillableHours_S100"]
            for row in unmatched
        ),
    )

    control(
        "Unmatched nonbillable hours S100",
        0,
        sum(
            row["NonBillableHours_S100"]
            for row in unmatched
        ),
    )

    EXCEPTION_RESULTS.append({
        "Exception": "Time-to-billing allocation",
        "Unique_Allocations": statuses["UNIQUE"],
        "Unmatched_Allocations": statuses["UNMATCHED"],
        "Ambiguous_Allocations": statuses["AMBIGUOUS"],
        "Unmatched_Billable_Hours_S100": 0,
        "Unmatched_NonBillable_Hours_S100": 0,
        "Unmatched_Records_Preserved": True,
    })

    return expected


# ============================================================
# 18. COVERAGE AND EXCEPTION PRESERVATION
# ============================================================

def validate_coverage(inventory, columns):
    global ALL_COMPARISONS_COMPLETED

    phase(15, "Independent analytical coverage assessment")

    expected_views = set(EXPECTED_VIEW_COUNTS)

    actual_views = {
        row["View"]
        for row in VIEW_RESULTS
    }

    control(
        "Required independent source-level views",
        7,
        len(actual_views),
    )

    control(
        "Complete source-level view coverage",
        True,
        actual_views == expected_views,
    )

    expected_column_pairs = {
        (row["View"], row["Column"])
        for row in columns
        if row["View"] in expected_views
    }

    actual_column_pairs = {
        (row["View"], row["Column"])
        for row in COLUMN_RESULTS
    }

    control(
        "Complete source-level column coverage",
        True,
        actual_column_pairs == expected_column_pairs,
    )

    control(
        "Independent analytical columns",
        58,
        len(COLUMN_RESULTS),
    )

    control(
        "Independent analytical rows",
        10294,
        sum(row["Rows"] for row in VIEW_RESULTS),
    )

    expected_cells = sum(
        EXPECTED_VIEW_COUNTS[name]
        * EXPECTED_VIEW_COLUMNS[name]
        for name in EXPECTED_VIEW_COUNTS
    )

    control(
        "Independent analytical cell coverage",
        expected_cells,
        sum(
            row["Cells_Compared"]
            for row in COLUMN_RESULTS
        ),
    )

    control(
        "Independent source-level cell differences",
        0,
        sum(
            row["Differences"]
            for row in COLUMN_RESULTS
        ),
    )

    control(
        "Independent source-level type differences",
        0,
        sum(
            row["Type_Differences"]
            for row in COLUMN_RESULTS
        ),
    )

    control(
        "Independent source-level NULL differences",
        0,
        sum(
            abs(
                row["Expected_NULLs"]
                - row["Actual_NULLs"]
            )
            for row in COLUMN_RESULTS
        ),
    )

    control(
        "Validated analytical grains",
        7,
        sum(row["Passed"] for row in VIEW_RESULTS),
    )

    control(
        "Remaining aggregation views",
        9,
        len(inventory) - len(actual_views),
    )

    ALL_COMPARISONS_COMPLETED = True


def validate_assignment_exceptions(assignments, labor):
    phase(16, "Independent numerical exception preservation")

    labor_by_assignment = defaultdict(
        lambda: {
            "Billable": 0,
            "NonBillable": 0,
        }
    )

    for row in labor:
        key = row["ServiceEngagementAssignmentID"]

        labor_by_assignment[key]["Billable"] += (
            row["BillableHours_S100"]
        )

        labor_by_assignment[key]["NonBillable"] += (
            row["NonBillableHours_S100"]
        )

    billable_differences = []
    recorded_differences = []

    for row in assignments:
        key = row["ServiceEngagementAssignmentID"]

        billable = labor_by_assignment[key]["Billable"]
        nonbillable = labor_by_assignment[key]["NonBillable"]
        assigned = row["AssignedHours_S100"]

        billable_differences.append(
            billable - assigned
        )

        recorded_differences.append(
            billable + nonbillable - assigned
        )

    control(
        "Assignment-to-billable exception count",
        1,
        sum(value != 0 for value in billable_differences),
    )

    control(
        "Assignment-to-billable signed variance S100",
        -1705,
        sum(billable_differences),
    )

    control(
        "Assignment-to-recorded-hours difference count",
        560,
        sum(value != 0 for value in recorded_differences),
    )

    control(
        "Assignment-to-recorded-hours signed variance S100",
        94919,
        sum(recorded_differences),
    )

    EXCEPTION_RESULTS.append({
        "Exception": "Assigned versus recorded hours",
        "Billable_Difference_Count":
            sum(value != 0 for value in billable_differences),
        "Billable_Signed_Variance_S100":
            sum(billable_differences),
        "Recorded_Difference_Count":
            sum(value != 0 for value in recorded_differences),
        "Recorded_Signed_Variance_S100":
            sum(recorded_differences),
        "Planned_And_Actual_Measures_Kept_Separate": True,
        "Business_Exception_Approval": False,
    })


# ============================================================
# 19. GOVERNANCE
# ============================================================

def register_governance():
    phase(17, "Independent validation governance")

    rules = {
        "Production opened read-only": True,
        "Development opened read-only": True,
        "Independent Python reconstruction": True,
        "Exact Decimal arithmetic used": True,
        "Source-level column coverage completed":
            ALL_COMPARISONS_COMPLETED,
        "Enterprise baseline verified":
            BASELINE_VERIFIED,
        "Registered SQL definitions authenticated":
            SQL_DEFINITIONS_VERIFIED,
        "Recorded labor costs preserved": True,
        "Recorded billing amounts preserved": True,
        "Documented allocation exceptions preserved": True,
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
        "Aggregation views independently certified": False,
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
        29,
        len(GOVERNANCE),
    )


# ============================================================
# 20. FINAL PRESERVATION
# ============================================================

def final_preservation():
    global PRESERVATION_VERIFIED

    phase(18, "Final database and evidence preservation")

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

        for suffix in ("-wal", "-shm", "-journal"):
            control(
                f"Final database sidecar absent: "
                f"{path.name}{suffix}",
                False,
                Path(str(path) + suffix).exists(),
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
        and len(FILE_PRESERVATION) == 91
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
# 21. REPORT GENERATION
# ============================================================

def generate_reports():
    phase(19, "Independent source validation report generation")

    failed_controls = sum(
        row["Status"] != "PASS"
        for row in CONTROLS
    )

    passed = (
        EXECUTION_ERROR is None
        and failed_controls == 0
        and BASELINE_VERIFIED
        and SQL_DEFINITIONS_VERIFIED
        and ALL_COMPARISONS_COMPLETED
        and PRESERVATION_VERIFIED
        and len(VIEW_RESULTS) == 7
        and len(COLUMN_RESULTS) == 58
        and len(GOVERNANCE) == 29
    )

    reports = {
        "1103_service_independent_source_evidence.json":
            EVIDENCE,

        "1104_service_independent_source_schema.json":
            SCHEMA_RESULTS,

        "1105_service_independent_relationships.json":
            RELATIONSHIP_RESULTS,

        "1106_service_independent_view_validation.json":
            VIEW_RESULTS,

        "1107_service_independent_column_validation.json":
            COLUMN_RESULTS,

        "1108_service_independent_exception_validation.json":
            EXCEPTION_RESULTS,

        "1109_service_independent_source_governance.json":
            GOVERNANCE,

        "1110_service_independent_database_preservation.json":
            DATABASE_PRESERVATION,

        "1111_service_independent_file_preservation.json":
            FILE_PRESERVATION,
    }

    report_hashes = {}

    for filename, records in reports.items():
        path = ARCHIVE / filename
        write_json(path, records)
        report_hashes[filename] = sha256_file(path)

    log("Supporting independent validation reports written.")

    for filename, records in (
        (
            "1112_service_independent_source_controls.json",
            CONTROLS,
        ),
        (
            "1113_service_independent_source_events.json",
            EVENTS,
        ),
    ):
        path = ARCHIVE / filename
        write_json(path, records)
        report_hashes[filename] = sha256_file(path)

    for filename in ("controls.jsonl", "events.jsonl"):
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

        "Production_SHA256": PRODUCTION_SHA256,
        "Development_SHA256": DEVELOPMENT_SHA256,

        "Controls_Assessed": len(CONTROLS),
        "Controls_Passed":
            len(CONTROLS) - failed_controls,
        "Controls_Failed": failed_controls,

        "Historical_Evidence_Files": len(PROTECTED_FILES),
        "Protected_Databases": len(PROTECTED_DATABASES),

        "Enterprise_Baseline_Verified":
            BASELINE_VERIFIED,

        "Registered_SQL_Definitions_Verified":
            SQL_DEFINITIONS_VERIFIED,

        "Service_Source_Records":
            4111 if ALL_COMPARISONS_COMPLETED else None,

        "Independent_Views_Validated":
            len(VIEW_RESULTS),

        "Independent_Columns_Validated":
            len(COLUMN_RESULTS),

        "Independent_Rows_Validated":
            sum(row["Rows"] for row in VIEW_RESULTS),

        "Independent_Cells_Compared":
            sum(
                row["Cells_Compared"]
                for row in COLUMN_RESULTS
            ),

        "Independent_Cell_Differences":
            sum(
                row["Differences"]
                for row in COLUMN_RESULTS
            ),

        "Independent_Type_Differences":
            sum(
                row["Type_Differences"]
                for row in COLUMN_RESULTS
            ),

        "Independent_NULL_Differences":
            sum(
                abs(
                    row["Expected_NULLs"]
                    - row["Actual_NULLs"]
                )
                for row in COLUMN_RESULTS
            ),

        "Independent_Null_Keys":
            sum(
                row["Null_Keys"]
                for row in VIEW_RESULTS
            ),

        "Independent_Duplicate_Keys":
            sum(
                row["Duplicate_Keys"]
                for row in VIEW_RESULTS
            ),

        "Relationship_Controls":
            len(RELATIONSHIP_RESULTS),

        "Exception_Assessments":
            len(EXCEPTION_RESULTS),

        "Governance_Rules": len(GOVERNANCE),

        "All_Databases_Unchanged":
            len(DATABASE_PRESERVATION) == 11
            and all(
                row["Unchanged"]
                for row in DATABASE_PRESERVATION
            ),

        "All_Protected_Files_Unchanged":
            len(FILE_PRESERVATION) == 91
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
        "Historical_Rounding_Algorithm_Confirmed": False,
        "Business_Rounding_Policy_Approved": False,
        "Recognized_Revenue_Certified": False,
        "Service_Profitability_Certified": False,
        "Service_To_Finance_Reconciled": False,
        "Employee_Utilization_Certified": False,

        "Remaining_Aggregation_Views": 9,
        "Aggregation_Validation_Completed": False,

        "Business_KPIs_Certified": 0,
        "Business_Approval_Completed": False,
        "Public_Release_Approved": False,

        "Independent_Source_Validation_Passed": passed,
        "Ready_For_Independent_Evidence_Review": passed,
        "Ready_For_Script_49C2": passed,

        "Production_Database_Promoted": False,

        "Execution_Error": EXECUTION_ERROR,

        "Execution_Time_Seconds":
            round(time.perf_counter() - START_TIME, 2),

        "Archive": str(ARCHIVE),

        "Report_SHA256": report_hashes,
    }

    summary_path = (
        ARCHIVE
        / "1114_service_independent_source_summary.json"
    )

    write_json(summary_path, summary)

    print("\n" + "=" * 75)
    print("SERVICE MANAGEMENT INDEPENDENT SOURCE VALIDATION")
    print("=" * 75)

    for key, value in summary.items():
        if key != "Report_SHA256":
            print(f"{key}: {value}")

    print("\nVIEW VALIDATION RESULTS")

    for row in VIEW_RESULTS:
        print(
            f"{row['View']}: "
            f"{row['Rows']:,} rows; "
            f"{row['Columns']} columns; "
            f"{row['Cells_Compared']:,} cells; "
            f"{row['Differences']} differences"
        )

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
# 22. MAIN EXECUTION
# ============================================================

def main():
    global PRODUCTION_CONNECTION
    global DEVELOPMENT_CONNECTION
    global EXECUTION_ERROR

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

        sources = load_sources()

        reconstruct_engagements(
            sources, columns
        )

        assignments = reconstruct_assignments(
            sources, columns
        )

        labor = reconstruct_labor(
            sources, columns
        )

        billing = reconstruct_billing(
            sources, columns
        )

        reconstruct_labor_cost(
            labor, columns
        )

        reconstruct_billing_formula(
            billing, columns
        )

        reconstruct_allocation(
            labor, billing, columns
        )

        validate_coverage(
            inventory, columns
        )

        validate_assignment_exceptions(
            assignments, labor
        )

        register_governance()

    except Exception as error:
        EXECUTION_ERROR = (
            f"{type(error).__name__}: {error}"
        )

        log(EXECUTION_ERROR)

        # Avoid exporting row-level source data in tracebacks.
        safe_traceback = "".join(
            traceback.format_tb(error.__traceback__)
        )

        with (
            ARCHIVE / "execution_error.txt"
        ).open("w", encoding="utf-8") as handle:
            handle.write(safe_traceback)
            handle.write("\n" + EXECUTION_ERROR + "\n")

    finally:
        for connection in (
            PRODUCTION_CONNECTION,
            DEVELOPMENT_CONNECTION,
        ):
            if connection is not None:
                connection.close()

        try:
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
            passed = generate_reports()

        finally:
            if LOCK_ACQUIRED and LOCK_FILE.exists():
                LOCK_FILE.unlink()

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
