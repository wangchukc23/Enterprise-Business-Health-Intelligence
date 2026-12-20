"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
================================================================
Stage 4.7.3.3.2D
Controlled Sales Production Promotion Recovery

Script: 19D2_sales_promotion_recovery.py
Version: 1.0

Purpose:
    Recover the previously unsuccessful sales production
    promotion following a Windows file-lock exception.

    Reuse the independently validated promotion candidate
    and existing verified production backup.

Dependencies:
    Python standard library only.
================================================================
"""

import csv
import ctypes
import hashlib
import json
import os
import shutil
import sqlite3
import traceback

from pathlib import Path
from datetime import datetime
from decimal import Decimal
from ctypes import wintypes

# ==============================================================
# 1. PROJECT CONFIGURATION
# ==============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"
DATABASE = SQL_ROOT / "Database"
VALIDATION = SQL_ROOT / "Validation"
BACKUPS = DATABASE / "Backups"

VIEW_DIR = (
    SQL_ROOT / "Views"
    / "02_Sales_Customer_Management"
)

PRODUCTION = (
    DATABASE / "enterprise_business_health.db"
)

SALES_DEVELOPMENT = (
    DATABASE / "Development"
    / "enterprise_business_health_sales_dev.db"
)

FINANCIAL_DEVELOPMENT = (
    DATABASE / "Development"
    / "enterprise_business_health_dev.db"
)

PREVIOUS_RUN = "20261210_184401_281124"

ORIGINAL_BACKUP = (
    BACKUPS
    / f"before_sales_promotion_{PREVIOUS_RUN}.db"
)

ORIGINAL_CANDIDATE = (
    DATABASE
    / f"sales_promotion_candidate_{PREVIOUS_RUN}.db"
)

READINESS_CERTIFICATE = (
    VALIDATION / "223_sales_promotion_readiness.json"
)

PREVIOUS_CERTIFICATE = (
    VALIDATION / "230_sales_production_certificate.json"
)

PREVIOUS_SUMMARY = (
    VALIDATION / "229_sales_promotion_summary.txt"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

START_TIME = datetime.now()

RECOVERY_CANDIDATE = (
    DATABASE
    / f"sales_promotion_recovery_{RUN_ID}.db"
)

RESTORATION_CANDIDATE = (
    DATABASE
    / f"sales_restoration_{RUN_ID}.db"
)

FAILED_PROMOTION_COPY = (
    BACKUPS
    / f"failed_recovery_promotion_{RUN_ID}.db"
)

VALIDATION.mkdir(parents=True, exist_ok=True)
BACKUPS.mkdir(parents=True, exist_ok=True)

# ==============================================================
# 2. CERTIFIED DATABASE BASELINES
# ==============================================================

EXPECTED_PRODUCTION_HASH = (
    "794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0"
)

EXPECTED_SALES_HASH = (
    "A5E569601036852E665055562091165D84D2B1209F49572C193BE2F50CB64264"
)

EXPECTED_INDEPENDENT_RUN = (
    "20261210_183149_013260"
)

EXPECTED_FINANCIAL_VIEWS = {
    "vw_fin_account_mapping": 104,
    "vw_fin_journal_classification": 851,
    "vw_fin_general_ledger": 815921,
    "vw_fin_account_activity": 2247,
    "vw_fin_monthly_trial_balance": 38,
    "vw_fin_monthly_income_statement": 38,
    "vw_fin_annual_income_statement": 4,
    "vw_fin_cost_centre_expenses": 396
}

EXPECTED_SALES_VIEWS = {
    "vw_sales_customer": 220,
    "vw_sales_order_header": 5819,
    "vw_sales_order_line": 22269,
    "vw_sales_invoice_header": 20914,
    "vw_sales_invoice_line": 27933,
    "vw_sales_shipment_line": 27503,
    "vw_sales_order_fulfilment": 22269,
    "vw_sales_return_line": 637,
    "vw_sales_shipment_return_summary": 27503,
    "vw_sales_credit_memo": 612,
    "vw_sales_customer_refund": 222,
    "vw_sales_service_billing": 439,
    "vw_sales_service_time": 2872,
    "vw_sales_service_engagement_summary": 239,
    "vw_sales_commission_accrual": 27933,
    "vw_sales_commission_adjustment": 637,
    "vw_sales_commission_payment": 196,
    "vw_sales_customer_monthly_activity": 3868,
    "vw_sales_monthly_order_performance": 36,
    "vw_sales_monthly_invoice_performance": 36
}

EXPECTED_ALL_VIEWS = {
    **EXPECTED_FINANCIAL_VIEWS,
    **EXPECTED_SALES_VIEWS
}

EXPECTED_AUDIT_TABLES = {
    "audit_project_metadata",
    "audit_data_loading",
    "audit_database_validation"
}

# ==============================================================
# 3. OUTPUT CONFIGURATION
# ==============================================================

OUTPUTS = {
    "controls":
        VALIDATION / "232_sales_recovery_controls.csv",

    "tables":
        VALIDATION / "233_sales_recovery_table_reconciliation.csv",

    "views":
        VALIDATION / "234_sales_recovery_view_reconciliation.csv",

    "exceptions":
        VALIDATION / "235_sales_recovery_exceptions.csv",

    "summary":
        VALIDATION / "236_sales_recovery_summary.txt",

    "certificate":
        VALIDATION / "237_sales_recovery_certificate.json",

    "log":
        VALIDATION / "238_sales_recovery_execution.log"
}

reports = {
    "controls": [],
    "tables": [],
    "views": [],
    "exceptions": []
}

phase = "Initialisation"

authorised = False
cancelled = False

backup_verified = False
candidate_verified = False
exclusive_access_passed = False

replacement_performed = False
promotion_passed = False

restoration_attempted = False
restoration_passed = False

production_hash_before = None
production_hash_after = None

financial_hash_before = None
financial_hash_after = None

sales_hash_before = None
sales_hash_after = None

original_candidate_hash_after = None
original_backup_hash_after = None

production_snapshot = None
candidate_snapshot = None
final_snapshot = None

evidence_hashes = {}

# ==============================================================
# 4. GENERAL SUPPORT FUNCTIONS
# ==============================================================

def log(message):

    line = (
        f"[{datetime.now():%Y-%m-%d %H:%M:%S}] "
        f"{message}"
    )

    print(line, flush=True)

    with OUTPUTS["log"].open(
        "a",
        encoding="utf-8"
    ) as file:

        file.write(line + "\n")

def add_report(report, **values):

    reports[report].append({
        "Run_ID": RUN_ID,
        "Phase": phase,
        **values
    })

def issue(priority, area, message):

    add_report(
        "exceptions",
        Priority=priority,
        Area=area,
        Issue=str(message)
    )

    log(
        f"{priority.upper()}: "
        f"{area}: {message}"
    )

def check(name, expected, actual):

    passed = expected == actual

    add_report(
        "controls",
        Validation_Control=name,
        Expected_Result=str(expected),
        Actual_Result=str(actual),
        Passed=passed
    )

    if not passed:

        raise RuntimeError(
            f"{name}: expected {expected}; "
            f"received {actual}"
        )

    log(f"PASS: {name}")

def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(8 * 1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()

def read_json(path):

    return json.loads(
        path.read_text(
            encoding="utf-8-sig"
        )
    )

def write_text(path, content):

    temporary = path.with_suffix(
        path.suffix + ".tmp"
    )

    temporary.write_text(
        content,
        encoding="utf-8"
    )

    os.replace(temporary, path)

def write_csv(path, rows):

    fields = ["Run_ID", "Phase"]

    for row in rows:

        for field in row:

            if field not in fields:
                fields.append(field)

    temporary = path.with_suffix(
        path.suffix + ".tmp"
    )

    with temporary.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(rows)

    os.replace(temporary, path)

def qi(value):

    return (
        '"'
        + str(value).replace('"', '""')
        + '"'
    )

def sidecars(path):

    return [
        str(Path(str(path) + suffix))

        for suffix in (
            "-journal",
            "-wal",
            "-shm"
        )

        if Path(
            str(path) + suffix
        ).exists()
    ]

def verified_copy(source, destination, expected_hash):

    if destination.exists():

        raise FileExistsError(
            f"Destination already exists: {destination}"
        )

    with source.open("rb") as src:

        with destination.open("xb") as dst:

            shutil.copyfileobj(
                src,
                dst,
                length=8 * 1024 * 1024
            )

            dst.flush()
            os.fsync(dst.fileno())

    check(
        f"{destination.name}: verified copy checksum",
        expected_hash,
        sha256_file(destination)
    )

# ==============================================================
# 5. WINDOWS EXCLUSIVE ACCESS VERIFICATION
# ==============================================================

def verify_exclusive_access(path):

    if os.name != "nt":

        raise RuntimeError(
            "This recovery script requires Windows."
        )

    kernel32 = ctypes.WinDLL(
        "kernel32",
        use_last_error=True
    )

    create_file = kernel32.CreateFileW

    create_file.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.c_void_p,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE
    ]

    create_file.restype = wintypes.HANDLE

    close_handle = kernel32.CloseHandle

    close_handle.argtypes = [
        wintypes.HANDLE
    ]

    close_handle.restype = wintypes.BOOL

    GENERIC_READ = 0x80000000
    GENERIC_WRITE = 0x40000000
    DELETE = 0x00010000

    OPEN_EXISTING = 3
    FILE_ATTRIBUTE_NORMAL = 0x80

    INVALID_HANDLE_VALUE = (
        ctypes.c_void_p(-1).value
    )

    handle = create_file(
        str(path.resolve()),

        GENERIC_READ
        | GENERIC_WRITE
        | DELETE,

        0,      # No sharing permitted
        None,
        OPEN_EXISTING,
        FILE_ATTRIBUTE_NORMAL,
        None
    )

    if handle == INVALID_HANDLE_VALUE:

        error_code = ctypes.get_last_error()

        add_report(
            "controls",
            Validation_Control=(
                f"{path.name}: exclusive Windows access"
            ),
            Expected_Result="Available",
            Actual_Result=f"WinError {error_code}",
            Passed=False
        )

        raise ctypes.WinError(error_code)

    if not close_handle(handle):

        raise ctypes.WinError(
            ctypes.get_last_error()
        )

    check(
        f"{path.name}: exclusive Windows access",
        True,
        True
    )

# ==============================================================
# 6. DATABASE INSPECTION FUNCTIONS
# ==============================================================

def open_read_only(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=120
    )

    connection.execute(
        "PRAGMA query_only = ON"
    )

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    connection.execute(
        "PRAGMA busy_timeout = 120000"
    )

    return connection

def scalar(connection, sql):

    return connection.execute(
        sql
    ).fetchone()[0]

def inspect_database(path, expected_views, label):

    log(f"Inspecting {label}: {path.name}")

    check(
        f"{label}: file exists",
        True,
        path.is_file()
    )

    check(
        f"{label}: transaction sidecars absent",
        [],
        sidecars(path)
    )

    connection = open_read_only(path)

    try:

        connection.execute("BEGIN")

        check(
            f"{label}: read-only query mode",
            1,
            scalar(
                connection,
                "PRAGMA query_only"
            )
        )

        integrity = [
            row[0]

            for row in connection.execute(
                "PRAGMA integrity_check"
            )
        ]

        check(
            f"{label}: database integrity",
            ["ok"],
            integrity
        )

        foreign_key_violations = (
            connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()
        )

        check(
            f"{label}: foreign-key violations",
            0,
            len(foreign_key_violations)
        )

        tables = [
            row[0]

            for row in connection.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                  AND name NOT GLOB 'sqlite_*'
                ORDER BY name
            """)
        ]

        audit_tables = {
            table

            for table in tables

            if table.startswith("audit_")
        }

        business_tables = [
            table

            for table in tables

            if table not in audit_tables
        ]

        check(
            f"{label}: total tables",
            85,
            len(tables)
        )

        check(
            f"{label}: business tables",
            82,
            len(business_tables)
        )

        check(
            f"{label}: audit tables",
            EXPECTED_AUDIT_TABLES,
            audit_tables
        )

        table_counts = {}

        business_attributes = 0
        primary_keys = 0
        foreign_keys = 0

        for table in tables:

            table_counts[table] = scalar(
                connection,
                f"SELECT COUNT(*) FROM {qi(table)}"
            )

            if table in business_tables:

                attributes = (
                    connection.execute(
                        f"PRAGMA table_info({qi(table)})"
                    ).fetchall()
                )

                relationships = (
                    connection.execute(
                        f"PRAGMA foreign_key_list({qi(table)})"
                    ).fetchall()
                )

                business_attributes += len(
                    attributes
                )

                primary_keys += sum(
                    row[5] > 0

                    for row in attributes
                )

                foreign_keys += len({
                    row[0]

                    for row in relationships
                })

        business_records = sum(
            table_counts[table]

            for table in business_tables
        )

        check(
            f"{label}: business records",
            2270230,
            business_records
        )

        check(
            f"{label}: business attributes",
            922,
            business_attributes
        )

        check(
            f"{label}: primary keys",
            82,
            primary_keys
        )

        check(
            f"{label}: foreign keys",
            98,
            foreign_keys
        )

        physical_schema = [
            tuple(row)

            for row in connection.execute("""
                SELECT
                    type,
                    name,
                    tbl_name,
                    sql
                FROM sqlite_master
                WHERE type IN (
                    'table',
                    'index',
                    'trigger'
                )
                  AND name NOT GLOB 'sqlite_*'
                ORDER BY type, name
            """)
        ]

        view_definitions = dict(
            connection.execute("""
                SELECT name, sql
                FROM sqlite_master
                WHERE type = 'view'
            """).fetchall()
        )

        check(
            f"{label}: view inventory",
            set(expected_views),
            set(view_definitions)
        )

        view_counts = {}

        for view, expected_count in (
            expected_views.items()
        ):

            actual_count = scalar(
                connection,
                f"SELECT COUNT(*) FROM {qi(view)}"
            )

            view_counts[view] = actual_count

            check(
                f"{label}: {view} record count",
                expected_count,
                actual_count
            )

            add_report(
                "views",
                Database_Label=label,
                View_Name=view,
                Expected_Records=expected_count,
                Actual_Records=actual_count,
                Passed=True
            )

        ledger_totals = tuple(
            connection.execute("""
                SELECT
                    COUNT(*),
                    SUM(DebitMinor),
                    SUM(CreditMinor)
                FROM vw_fin_general_ledger
            """).fetchone()
        )

        check(
            f"{label}: financial ledger totals",
            (
                815921,
                73194990831,
                73194990831
            ),
            ledger_totals
        )

        sales_records = sum(
            count

            for view, count in view_counts.items()

            if view in EXPECTED_SALES_VIEWS
        )

        fulfilment_counts = {}

        if "vw_sales_order_fulfilment" in view_counts:

            fulfilment_counts = dict(
                connection.execute("""
                    SELECT
                        FulfilmentClassification,
                        COUNT(*)
                    FROM vw_sales_order_fulfilment
                    GROUP BY FulfilmentClassification
                """).fetchall()
            )

            check(
                f"{label}: fulfilment classifications",
                {
                    "Fully shipped": 21638,
                    "Partially shipped": 179,
                    "No observed shipment": 452
                },
                fulfilment_counts
            )

            check(
                f"{label}: sales analytical view records",
                192157,
                sales_records
            )

        check(
            f"{label}: database changes",
            0,
            connection.total_changes
        )

        return {
            "Table_Counts": table_counts,
            "Business_Records": business_records,
            "Business_Attributes": business_attributes,
            "Primary_Keys": primary_keys,
            "Foreign_Keys": foreign_keys,
            "Physical_Schema": physical_schema,
            "View_Definitions": view_definitions,
            "View_Counts": view_counts,
            "Ledger_Totals": ledger_totals,
            "Sales_View_Records": sales_records,
            "Fulfilment_Counts": fulfilment_counts
        }

    finally:

        connection.close()

# ==============================================================
# 7. DATABASE RECONCILIATION
# ==============================================================

def compare_snapshots(
    original,
    target,
    label,
    all_views=False
):

    check(
        f"{label}: physical schema preservation",
        original["Physical_Schema"],
        target["Physical_Schema"]
    )

    check(
        f"{label}: table inventory preservation",
        set(original["Table_Counts"]),
        set(target["Table_Counts"])
    )

    for table, expected_count in (
        original["Table_Counts"].items()
    ):

        actual_count = (
            target["Table_Counts"][table]
        )

        check(
            f"{label}: {table} record preservation",
            expected_count,
            actual_count
        )

        add_report(
            "tables",
            Comparison=label,
            Table_Name=table,
            Expected_Records=expected_count,
            Actual_Records=actual_count,
            Record_Difference=(
                actual_count - expected_count
            ),
            Passed=True
        )

    views = (
        original["View_Definitions"]

        if all_views

        else EXPECTED_FINANCIAL_VIEWS
    )

    for view in views:

        check(
            f"{label}: {view} definition",
            original["View_Definitions"][view],
            target["View_Definitions"][view]
        )

        check(
            f"{label}: {view} record count",
            original["View_Counts"][view],
            target["View_Counts"][view]
        )

    check(
        f"{label}: financial ledger preservation",
        original["Ledger_Totals"],
        target["Ledger_Totals"]
    )

def verify_evidence():

    for path, expected_hash in (
        evidence_hashes.items()
    ):

        check(
            f"Evidence preserved: {path.name}",
            expected_hash,
            sha256_file(path)
        )

def verify_original_files():

    expected_files = {
        PRODUCTION: EXPECTED_PRODUCTION_HASH,

        ORIGINAL_BACKUP:
            EXPECTED_PRODUCTION_HASH,

        ORIGINAL_CANDIDATE:
            EXPECTED_SALES_HASH,

        SALES_DEVELOPMENT:
            EXPECTED_SALES_HASH,

        FINANCIAL_DEVELOPMENT:
            financial_hash_before
    }

    for path, expected_hash in (
        expected_files.items()
    ):

        check(
            f"{path.name}: sidecars absent",
            [],
            sidecars(path)
        )

        check(
            f"{path.name}: certified checksum",
            expected_hash,
            sha256_file(path)
        )

# ==============================================================
# 8. MAIN RECOVERY PROCEDURE
# ==============================================================

try:

    OUTPUTS["log"].write_text(
        "",
        encoding="utf-8"
    )

    write_text(
        OUTPUTS["summary"],
        f"Run ID: {RUN_ID}\n"
        "Status: IN PROGRESS - NOT CERTIFIED\n"
    )

    write_text(
        OUTPUTS["certificate"],
        json.dumps({
            "Run_ID": RUN_ID,
            "Production_Promotion_Passed": False,
            "Status": "IN PROGRESS"
        }, indent=4)
    )

    log("=" * 76)
    log("CONTROLLED SALES PRODUCTION PROMOTION RECOVERY")
    log(f"Run ID: {RUN_ID}")
    log("=" * 76)

    # ==========================================================
    # 9. PREREQUISITE VERIFICATION
    # ==========================================================

    phase = "Prerequisite verification"

    required_files = [
        PRODUCTION,
        SALES_DEVELOPMENT,
        FINANCIAL_DEVELOPMENT,
        ORIGINAL_BACKUP,
        ORIGINAL_CANDIDATE,
        READINESS_CERTIFICATE,
        PREVIOUS_CERTIFICATE,
        PREVIOUS_SUMMARY
    ]

    for path in required_files:

        check(
            f"Required file: {path.name}",
            True,
            path.is_file()
        )

    check(
        "Distinct database paths",
        5,
        len({
            PRODUCTION.resolve(),
            SALES_DEVELOPMENT.resolve(),
            FINANCIAL_DEVELOPMENT.resolve(),
            ORIGINAL_BACKUP.resolve(),
            ORIGINAL_CANDIDATE.resolve()
        })
    )

    readiness = read_json(
        READINESS_CERTIFICATE
    )

    previous = read_json(
        PREVIOUS_CERTIFICATE
    )

    check(
        "Independent validation run",
        EXPECTED_INDEPENDENT_RUN,
        readiness.get("Run_ID")
    )

    check(
        "Independent sales validation passed",
        True,
        readiness.get(
            "Independent_Validation_Passed"
        )
    )

    check(
        "Independent validation controls passed",
        986,
        readiness.get(
            "Validation_Controls_Passed"
        )
    )

    check(
        "Independent validation critical exceptions",
        0,
        readiness.get(
            "Critical_Exceptions"
        )
    )

    check(
        "Ready for controlled production promotion",
        True,
        readiness.get(
            "Ready_For_Controlled_Production_Promotion"
        )
    )

    check(
        "Certified production checksum",
        EXPECTED_PRODUCTION_HASH,
        readiness.get(
            "Production_SHA256"
        )
    )

    check(
        "Certified sales development checksum",
        EXPECTED_SALES_HASH,
        readiness.get(
            "Sales_Development_SHA256"
        )
    )

    check(
        "Previous promotion run",
        PREVIOUS_RUN,
        previous.get("Run_ID")
    )

    check(
        "Previous promotion controls passed",
        685,
        previous.get(
            "Validation_Controls_Passed"
        )
    )

    check(
        "Previous promotion controls failed",
        0,
        previous.get(
            "Validation_Controls_Failed"
        )
    )

    check(
        "Previous promotion critical exceptions",
        1,
        previous.get(
            "Critical_Exceptions"
        )
    )

    check(
        "Previous production replacement not performed",
        False,
        previous.get(
            "Production_Replacement_Performed"
        )
    )

    check(
        "Previous production backup verified",
        True,
        previous.get(
            "Backup_Verified"
        )
    )

    check(
        "Previous promotion candidate verified",
        True,
        previous.get(
            "Promotion_Candidate_Verified"
        )
    )

    # ==========================================================
    # 10. EARLY WINDOWS FILE-ACCESS VERIFICATION
    # ==========================================================

    phase = "Windows file-access verification"

    verify_exclusive_access(
        PRODUCTION
    )

    verify_exclusive_access(
        ORIGINAL_CANDIDATE
    )

    exclusive_access_passed = True

    log(
        "Windows exclusive-access diagnostic passed."
    )

    # ==========================================================
    # 11. CERTIFIED DATABASE CHECKSUMS
    # ==========================================================

    phase = "Certified database verification"

    production_hash_before = sha256_file(
        PRODUCTION
    )

    sales_hash_before = sha256_file(
        SALES_DEVELOPMENT
    )

    financial_hash_before = sha256_file(
        FINANCIAL_DEVELOPMENT
    )

    check(
        "Original production checksum preserved",
        EXPECTED_PRODUCTION_HASH,
        production_hash_before
    )

    check(
        "Sales development checksum preserved",
        EXPECTED_SALES_HASH,
        sales_hash_before
    )

    check(
        "Financial development checksum preserved",
        readiness[
            "Previous_Financial_Development_SHA256"
        ],
        financial_hash_before
    )

    verify_original_files()

    backup_verified = True

    # ==========================================================
    # 12. HISTORICAL VALIDATION EVIDENCE
    # ==========================================================

    phase = "Historical evidence verification"

    for path in (
        READINESS_CERTIFICATE,
        PREVIOUS_CERTIFICATE,
        PREVIOUS_SUMMARY
    ):

        evidence_hashes[path] = sha256_file(
            path
        )

    expected_reports = {
        "209_sales_sql_definition_validation.csv",
        "210_sales_independent_grain_validation.csv",
        "211_sales_source_record_reconciliation.csv",
        "212_sales_exact_monetary_validation.csv",
        "213_sales_relationship_reconciliation.csv",
        "214_sales_fulfilment_reconciliation.csv",
        "215_sales_return_reconciliation.csv",
        "216_sales_service_reconciliation.csv",
        "217_sales_monthly_measure_reconciliation.csv",
        "218_sales_financial_preservation.csv",
        "219_sales_enterprise_data_preservation.csv",
        "220_sales_independent_validation_controls.csv",
        "221_sales_independent_validation_exceptions.csv"
    }

    validation_hashes = readiness[
        "Validation_Report_SHA256"
    ]

    check(
        "Independent validation report inventory",
        expected_reports,
        set(validation_hashes)
    )

    for filename, expected_hash in (
        validation_hashes.items()
    ):

        path = VALIDATION / filename

        check(
            f"Validation evidence: {filename}",
            expected_hash,
            sha256_file(path)
        )

        evidence_hashes[path] = expected_hash

    previous_evidence = readiness[
        "Previous_Evidence_SHA256"
    ]

    sql_count = 0

    for filename, expected_hash in (
        previous_evidence.items()
    ):

        if Path(filename).name != filename:

            raise RuntimeError(
                f"Invalid evidence filename: {filename}"
            )

        if filename.lower().endswith(".sql"):

            path = VIEW_DIR / filename
            sql_count += 1

        else:

            path = VALIDATION / filename

        check(
            f"Historical evidence: {filename}",
            expected_hash,
            sha256_file(path)
        )

        evidence_hashes[path] = expected_hash

    check(
        "Certified sales SQL files",
        20,
        sql_count
    )

    previous_promotion_reports = previous[
        "Promotion_Report_SHA256"
    ]

    check(
        "Previous promotion report inventory",
        {
            "225_sales_promotion_controls.csv",
            "226_sales_promotion_table_reconciliation.csv",
            "227_sales_promotion_view_reconciliation.csv",
            "228_sales_promotion_exceptions.csv"
        },
        set(previous_promotion_reports)
    )

    for filename, expected_hash in (
        previous_promotion_reports.items()
    ):

        path = VALIDATION / filename

        check(
            f"Previous promotion evidence: {filename}",
            expected_hash,
            sha256_file(path)
        )

        evidence_hashes[path] = expected_hash

    # ==========================================================
    # 13. DATABASE BASELINE INSPECTION
    # ==========================================================

    phase = "Production and candidate inspection"

    production_snapshot = inspect_database(
        PRODUCTION,
        EXPECTED_FINANCIAL_VIEWS,
        "Original production"
    )

    candidate_snapshot = inspect_database(
        ORIGINAL_CANDIDATE,
        EXPECTED_ALL_VIEWS,
        "Original certified candidate"
    )

    compare_snapshots(
        production_snapshot,
        candidate_snapshot,
        "Original production-to-candidate"
    )

    candidate_verified = True

    # ==========================================================
    # 14. PREPARE PROTECTED RECOVERY COPY
    # ==========================================================

    phase = "Recovery candidate preparation"

    required_space = (
        PRODUCTION.stat().st_size * 2
        + ORIGINAL_CANDIDATE.stat().st_size
        + 100 * 1024 * 1024
    )

    free_space = shutil.disk_usage(
        DATABASE
    ).free

    check(
        "Sufficient disk space",
        True,
        free_space >= required_space
    )

    verified_copy(
        ORIGINAL_CANDIDATE,
        RECOVERY_CANDIDATE,
        EXPECTED_SALES_HASH
    )

    verify_exclusive_access(
        RECOVERY_CANDIDATE
    )

    check(
        "Recovery candidate sidecars absent",
        [],
        sidecars(RECOVERY_CANDIDATE)
    )

    # ==========================================================
    # 15. EXPLICIT PROMOTION AUTHORISATION
    # ==========================================================

    phase = "User authorisation"

    print("\n" + "=" * 76)
    print("CONTROLLED PRODUCTION PROMOTION RECOVERY")
    print("=" * 76)

    print("\nOriginal production database: VERIFIED")
    print("Original production backup: VERIFIED")
    print("Original promotion candidate: VERIFIED")
    print("Sales development database: VERIFIED")
    print("Windows exclusive access: PASSED")

    print("\nExpected production inventory:")
    print("    Business tables: 82")
    print("    Audit tables: 3")
    print("    Business records: 2,270,230")
    print("    Financial views: 8")
    print("    Sales views: 20")
    print("    Total analytical views: 28")

    print("\nKeep all database applications closed.")
    print("Type PROMOTE to authorise replacement.")
    print("Any other response cancels the operation.")

    response = input(
        "\nAuthorisation: "
    ).strip()

    if response != "PROMOTE":

        cancelled = True

        log(
            "Recovery promotion cancelled by user."
        )

    else:

        authorised = True

        log(
            "Explicit recovery promotion authorisation received."
        )

    # ==========================================================
    # 16. FINAL SAFETY VERIFICATION AND REPLACEMENT
    # ==========================================================

    if authorised:

        phase = "Final pre-promotion verification"

        verify_original_files()
        verify_evidence()

        check(
            "Verified original backup",
            True,
            backup_verified
        )

        check(
            "Verified original candidate",
            True,
            candidate_verified
        )

        check(
            "Recovery candidate checksum",
            EXPECTED_SALES_HASH,
            sha256_file(RECOVERY_CANDIDATE)
        )

        check(
            "Recovery candidate sidecars absent",
            [],
            sidecars(RECOVERY_CANDIDATE)
        )

        # Perform exclusive-access checks immediately
        # before attempting the filesystem replacement.

        verify_exclusive_access(
            RECOVERY_CANDIDATE
        )

        verify_exclusive_access(
            PRODUCTION
        )

        phase = "Controlled production replacement"

        log(
            "Replacing production with the verified "
            "recovery candidate."
        )

        # Original candidate and backup remain preserved.
        # Never delete production before replacement.

        os.replace(
            RECOVERY_CANDIDATE,
            PRODUCTION
        )

        replacement_performed = True

        log(
            "Production replacement completed successfully."
        )

        # ======================================================
        # 17. POST-PROMOTION VALIDATION
        # ======================================================

        phase = "Post-promotion validation"

        check(
            "Promoted production checksum",
            EXPECTED_SALES_HASH,
            sha256_file(PRODUCTION)
        )

        final_snapshot = inspect_database(
            PRODUCTION,
            EXPECTED_ALL_VIEWS,
            "Promoted production"
        )

        compare_snapshots(
            candidate_snapshot,
            final_snapshot,
            "Candidate-to-production reconciliation",
            all_views=True
        )

        check(
            "Production financial views",
            8,
            sum(
                view in EXPECTED_FINANCIAL_VIEWS

                for view in final_snapshot[
                    "View_Counts"
                ]
            )
        )

        check(
            "Production sales views",
            20,
            sum(
                view in EXPECTED_SALES_VIEWS

                for view in final_snapshot[
                    "View_Counts"
                ]
            )
        )

        check(
            "Production total analytical views",
            28,
            len(
                final_snapshot["View_Counts"]
            )
        )

        check(
            "Original production backup preserved",
            EXPECTED_PRODUCTION_HASH,
            sha256_file(ORIGINAL_BACKUP)
        )

        check(
            "Original promotion candidate preserved",
            EXPECTED_SALES_HASH,
            sha256_file(ORIGINAL_CANDIDATE)
        )

        check(
            "Sales development preserved",
            sales_hash_before,
            sha256_file(SALES_DEVELOPMENT)
        )

        check(
            "Financial development preserved",
            financial_hash_before,
            sha256_file(FINANCIAL_DEVELOPMENT)
        )

        verify_evidence()

        for path in (
            PRODUCTION,
            ORIGINAL_BACKUP,
            ORIGINAL_CANDIDATE,
            SALES_DEVELOPMENT,
            FINANCIAL_DEVELOPMENT
        ):

            check(
                f"{path.name}: final sidecars absent",
                [],
                sidecars(path)
            )

        check(
            "Final production checksum",
            EXPECTED_SALES_HASH,
            sha256_file(PRODUCTION)
        )

        promotion_passed = True

        log(
            "All post-promotion validation controls passed."
        )

# ==============================================================
# 18. ERROR HANDLING AND RESTORATION
# ==============================================================

except BaseException as error:

    promotion_passed = False

    issue(
        "Critical",
        "Recovery promotion execution",
        f"{type(error).__name__}: {error}"
    )

    log(
        traceback.format_exc()
    )

    if replacement_performed:

        phase = "Controlled production restoration"

        restoration_attempted = True

        try:

            check(
                "Original backup verified",
                True,
                backup_verified
            )

            check(
                "Restoration backup checksum",
                EXPECTED_PRODUCTION_HASH,
                sha256_file(ORIGINAL_BACKUP)
            )

            check(
                "Production sidecars absent before restoration",
                [],
                sidecars(PRODUCTION)
            )

            verify_exclusive_access(
                PRODUCTION
            )

            failed_hash = sha256_file(
                PRODUCTION
            )

            verified_copy(
                PRODUCTION,
                FAILED_PROMOTION_COPY,
                failed_hash
            )

            verified_copy(
                ORIGINAL_BACKUP,
                RESTORATION_CANDIDATE,
                EXPECTED_PRODUCTION_HASH
            )

            restored_candidate_snapshot = (
                inspect_database(
                    RESTORATION_CANDIDATE,
                    EXPECTED_FINANCIAL_VIEWS,
                    "Restoration candidate"
                )
            )

            compare_snapshots(
                production_snapshot,
                restored_candidate_snapshot,
                "Restoration candidate reconciliation",
                all_views=True
            )

            verify_exclusive_access(
                RESTORATION_CANDIDATE
            )

            verify_exclusive_access(
                PRODUCTION
            )

            os.replace(
                RESTORATION_CANDIDATE,
                PRODUCTION
            )

            check(
                "Restored production checksum",
                EXPECTED_PRODUCTION_HASH,
                sha256_file(PRODUCTION)
            )

            restored_snapshot = inspect_database(
                PRODUCTION,
                EXPECTED_FINANCIAL_VIEWS,
                "Restored production"
            )

            compare_snapshots(
                production_snapshot,
                restored_snapshot,
                "Restored production reconciliation",
                all_views=True
            )

            restoration_passed = True

            log(
                "Original production successfully restored."
            )

        except BaseException as restoration_error:

            issue(
                "Critical",
                "Production restoration",
                str(restoration_error)
            )

            log(
                traceback.format_exc()
            )

            log(
                "RESTORATION FAILED. "
                "Do not modify the production database."
            )

            log(
                f"Verified backup: {ORIGINAL_BACKUP}"
            )

# ==============================================================
# 19. FINAL DATABASE PRESERVATION ASSESSMENT
# ==============================================================

phase = "Final database preservation"

try:

    production_hash_after = sha256_file(
        PRODUCTION
    )

    sales_hash_after = sha256_file(
        SALES_DEVELOPMENT
    )

    financial_hash_after = sha256_file(
        FINANCIAL_DEVELOPMENT
    )

    original_candidate_hash_after = sha256_file(
        ORIGINAL_CANDIDATE
    )

    original_backup_hash_after = sha256_file(
        ORIGINAL_BACKUP
    )

except Exception as error:

    promotion_passed = False

    issue(
        "Critical",
        "Final database assessment",
        str(error)
    )

sales_preserved = (
    sales_hash_before is not None

    and sales_hash_before
    == sales_hash_after
    == EXPECTED_SALES_HASH
)

financial_preserved = (
    financial_hash_before is not None

    and financial_hash_before
    == financial_hash_after
)

original_candidate_preserved = (
    original_candidate_hash_after
    == EXPECTED_SALES_HASH
)

original_backup_preserved = (
    original_backup_hash_after
    == EXPECTED_PRODUCTION_HASH
)

promoted_production_verified = (
    production_hash_after
    == EXPECTED_SALES_HASH
)

original_production_verified = (
    production_hash_after
    == EXPECTED_PRODUCTION_HASH
)

promotion_passed = (
    promotion_passed
    and authorised
    and replacement_performed
    and backup_verified
    and candidate_verified
    and exclusive_access_passed
    and sales_preserved
    and financial_preserved
    and original_candidate_preserved
    and original_backup_preserved
    and promoted_production_verified
    and not restoration_attempted
)

# ==============================================================
# 20. OUTSTANDING BUSINESS REVIEW REQUIREMENTS
# ==============================================================

phase = "Business review requirements"

if promotion_passed:

    try:

        review_file = (
            VALIDATION
            / "221_sales_independent_validation_exceptions.csv"
        )

        with review_file.open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            for row in csv.DictReader(file):

                if (
                    row.get("Priority", "")
                    .strip()
                    .lower()
                    == "review"
                ):

                    issue(
                        "Review",
                        row.get("Area", "Sales"),
                        row.get("Issue", "")
                    )

        issue(
            "Review",
            "Technical certification",
            "Successful production promotion does not "
            "constitute final business KPI approval."
        )

        issue(
            "Review",
            "Calculation standards",
            "Sales precision and aggregation standards "
            "remain subject to Script 20."
        )

    except Exception as error:

        promotion_passed = False

        issue(
            "Critical",
            "Review evidence publication",
            str(error)
        )

# ==============================================================
# 21. FINAL CERTIFICATION
# ==============================================================

passed_controls = sum(
    row["Passed"]

    for row in reports["controls"]
)

failed_controls = (
    len(reports["controls"])
    - passed_controls
)

critical_exceptions = sum(
    row["Priority"] == "Critical"

    for row in reports["exceptions"]
)

review_exceptions = sum(
    row["Priority"] == "Review"

    for row in reports["exceptions"]
)

success_rate = (
    passed_controls
    / len(reports["controls"])
    * 100

    if reports["controls"]

    else 0
)

promotion_passed = (
    promotion_passed
    and failed_controls == 0
    and critical_exceptions == 0
)

if promotion_passed:

    status = (
        "PASSED - SALES PRODUCTION PROMOTION RECOVERED"
    )

elif cancelled:

    status = (
        "CANCELLED - NO PRODUCTION REPLACEMENT"
    )

elif restoration_passed:

    status = (
        "FAILED - ORIGINAL PRODUCTION RESTORED"
    )

elif replacement_performed:

    status = (
        "FAILED - PRODUCTION REQUIRES REVIEW"
    )

else:

    status = (
        "FAILED - PROMOTION NOT COMPLETED"
    )

elapsed = (
    datetime.now() - START_TIME
).total_seconds()

# ==============================================================
# 22. EXECUTIVE SUMMARY
# ==============================================================

summary = [
    "=" * 76,

    "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",
    "CONTROLLED SALES PRODUCTION PROMOTION RECOVERY",
    "STAGE 4.7.3.3.2D",

    "=" * 76,

    f"Run ID: {RUN_ID}",
    f"Previous failed promotion run: {PREVIOUS_RUN}",
    f"Independent validation run: {EXPECTED_INDEPENDENT_RUN}",
    f"Status: {status}",

    "",
    "DATABASE ACCESS AND PROTECTION",
    "-" * 76,

    f"Exclusive Windows access passed: "
    f"{exclusive_access_passed}",

    f"Production checksum before: "
    f"{production_hash_before}",

    f"Production checksum after: "
    f"{production_hash_after}",

    f"Sales development unchanged: "
    f"{sales_preserved}",

    f"Financial development unchanged: "
    f"{financial_preserved}",

    f"Original promotion candidate preserved: "
    f"{original_candidate_preserved}",

    f"Original production backup preserved: "
    f"{original_backup_preserved}",

    "",
    "CONTROLLED PROMOTION",
    "-" * 76,

    f"Original backup verified: "
    f"{backup_verified}",

    f"Original candidate verified: "
    f"{candidate_verified}",

    f"Explicit user authorisation received: "
    f"{authorised}",

    f"Production replacement performed: "
    f"{replacement_performed}",

    f"Promotion cancelled: "
    f"{cancelled}",

    f"Promoted production checksum verified: "
    f"{promoted_production_verified}",

    "",
    "POST-PROMOTION DATABASE INVENTORY",
    "-" * 76
]

if final_snapshot is not None:

    summary.extend([
        "Business tables: 82",
        "Audit tables: 3",

        f"Business records: "
        f"{final_snapshot['Business_Records']:,}",

        f"Business attributes: "
        f"{final_snapshot['Business_Attributes']}",

        f"Primary keys: "
        f"{final_snapshot['Primary_Keys']}",

        f"Foreign keys: "
        f"{final_snapshot['Foreign_Keys']}",

        "Financial analytical views: 8",
        "Sales analytical views: 20",

        f"Total analytical views: "
        f"{len(final_snapshot['View_Counts'])}",

        f"Sales analytical view records: "
        f"{final_snapshot['Sales_View_Records']:,}",

        "",
        "FINANCIAL PRESERVATION",
        "-" * 76,

        f"General ledger records: "
        f"{final_snapshot['Ledger_Totals'][0]:,}",

        f"Total debit: "
        f"{Decimal(final_snapshot['Ledger_Totals'][1]) / 100:,.2f}",

        f"Total credit: "
        f"{Decimal(final_snapshot['Ledger_Totals'][2]) / 100:,.2f}"
    ])

else:

    summary.append(
        "Post-promotion inventory: NOT ASSESSED"
    )

summary.extend([
    "",
    "RESTORATION STATUS",
    "-" * 76,

    f"Automatic restoration attempted: "
    f"{restoration_attempted}",

    f"Automatic restoration passed: "
    f"{restoration_passed}",

    f"Original production checksum present: "
    f"{original_production_verified}",

    "",
    "=" * 76,
    "FINAL RECOVERY PROMOTION STATUS",
    "=" * 76,

    f"Validation controls assessed: "
    f"{len(reports['controls'])}",

    f"Validation controls passed: "
    f"{passed_controls}",

    f"Validation controls failed: "
    f"{failed_controls}",

    f"Validation success rate: "
    f"{success_rate:.2f}%",

    f"Critical exceptions: "
    f"{critical_exceptions}",

    f"Review exceptions: "
    f"{review_exceptions}",

    f"Sales production promotion passed: "
    f"{promotion_passed}",

    f"Stage 4.7.3.3 technically completed: "
    f"{promotion_passed}",

    f"Ready for sales precision and aggregation validation: "
    f"{promotion_passed}",

    "Business metric approval completed: False",
    "Sales KPIs certified: 0",
    "Enterprise reporting currency confirmed: False",

    f"Execution time in seconds: {elapsed:.2f}",

    f"Completion date: "
    f"{datetime.now():%Y-%m-%d %H:%M:%S}"
])

summary_text = "\n".join(summary)

# ==============================================================
# 23. PUBLISH RECOVERY REPORTS
# ==============================================================

try:

    for key, rows in reports.items():

        write_csv(
            OUTPUTS[key],
            rows
        )

    write_text(
        OUTPUTS["summary"],
        summary_text
    )

    certificate = {

        "Project":
            "Enterprise Business Health Intelligence",

        "Stage":
            "4.7.3.3.2D",

        "Script":
            "19D2_sales_promotion_recovery.py",

        "Version":
            "1.0",

        "Run_ID":
            RUN_ID,

        "Previous_Failed_Promotion_Run_ID":
            PREVIOUS_RUN,

        "Independent_Validation_Run_ID":
            EXPECTED_INDEPENDENT_RUN,

        "Status":
            status,

        "Production_Database":
            str(PRODUCTION),

        "Production_Backup":
            str(ORIGINAL_BACKUP),

        "Original_Promotion_Candidate":
            str(ORIGINAL_CANDIDATE),

        "Production_SHA256_Before":
            production_hash_before,

        "Production_SHA256_After":
            production_hash_after,

        "Sales_Development_SHA256":
            sales_hash_after,

        "Previous_Financial_Development_SHA256":
            financial_hash_after,

        "Exclusive_Access_Passed":
            exclusive_access_passed,

        "Backup_Verified":
            backup_verified,

        "Promotion_Candidate_Verified":
            candidate_verified,

        "Production_Promotion_Authorised":
            authorised,

        "Production_Replacement_Performed":
            replacement_performed,

        "Production_Promotion_Passed":
            promotion_passed,

        "Sales_Development_Unchanged":
            sales_preserved,

        "Previous_Financial_Development_Unchanged":
            financial_preserved,

        "Original_Candidate_Preserved":
            original_candidate_preserved,

        "Original_Backup_Preserved":
            original_backup_preserved,

        "Automatic_Restoration_Attempted":
            restoration_attempted,

        "Automatic_Restoration_Passed":
            restoration_passed,

        "Business_Tables":
            82 if promotion_passed else None,

        "Business_Records":
            2270230 if promotion_passed else None,

        "Business_Attributes":
            922 if promotion_passed else None,

        "Primary_Keys":
            82 if promotion_passed else None,

        "Foreign_Keys":
            98 if promotion_passed else None,

        "Financial_Views":
            8 if promotion_passed else None,

        "Sales_Views":
            20 if promotion_passed else None,

        "Total_Analytical_Views":
            28 if promotion_passed else None,

        "Sales_Analytical_View_Records":
            192157 if promotion_passed else None,

        "Expected_Production_Views":
            EXPECTED_ALL_VIEWS if promotion_passed else {},

        "Validation_Controls_Assessed":
            len(reports["controls"]),

        "Validation_Controls_Passed":
            passed_controls,

        "Validation_Controls_Failed":
            failed_controls,

        "Critical_Exceptions":
            critical_exceptions,

        "Review_Exceptions":
            review_exceptions,

        "Stage_4_7_3_3_Technically_Completed":
            promotion_passed,

        "Ready_For_Sales_Precision_Validation":
            promotion_passed,

        "Business_Metric_Approval_Completed":
            False,

        "Sales_KPIs_Certified":
            0,

        "Enterprise_Reporting_Currency_Confirmed":
            False,

        "Previous_Evidence_SHA256": {
            path.name: digest

            for path, digest in evidence_hashes.items()
        },

        "Recovery_Report_SHA256": {
            OUTPUTS[key].name:
                sha256_file(OUTPUTS[key])

            for key in reports
        },

        "Completion_Date":
            datetime.now().isoformat()
    }

    # Publish the final certificate last.

    write_text(
        OUTPUTS["certificate"],
        json.dumps(
            certificate,
            indent=4,
            default=str
        )
    )

    print(
        "\n" + summary_text,
        flush=True
    )

    log(
        f"Final recovery status: {status}"
    )

except Exception as error:

    promotion_passed = False

    print(
        f"Recovery report publication failed: {error}",
        flush=True
    )

    print(
        "Production replacement may already have occurred. "
        "Do not rerun the script until the database "
        "checksum has been reviewed.",
        flush=True
    )

# ==============================================================
# 24. EXECUTION EXIT STATUS
# ==============================================================

if promotion_passed:

    raise SystemExit(0)

if cancelled:

    raise SystemExit(2)

raise SystemExit(1)