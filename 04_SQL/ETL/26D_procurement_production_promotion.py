"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE

Stage 4.7.4.3.2D
Controlled Procurement Production Promotion

Script:
26D_procurement_production_promotion.py

Version: 1.0

Purpose:
    Promote independently validated procurement analytical
    views into the production SQLite database.

Promotion policy:
    - Verify previous technical certification.
    - Preserve all enterprise source records.
    - Preserve existing Finance and Sales analytical views.
    - Create a verified production backup.
    - Promote an exact copy of the certified development database.
    - Validate production after promotion.
    - Restore the original production database if promotion fails.
    - Preserve all previous validation evidence.

Business governance:
    Technical promotion does not constitute business KPI approval,
    financial integration approval, or currency confirmation.
"""

from pathlib import Path
from datetime import datetime
from collections import Counter
import sqlite3
import hashlib
import shutil
import csv
import json
import os
import time
import traceback


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

START_TIME = time.perf_counter()

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"

DATABASE_DIR = SQL_ROOT / "Database"

DEVELOPMENT_DIR = DATABASE_DIR / "Development"

VALIDATION_DIR = SQL_ROOT / "Validation"

BACKUP_ROOT = (
    DATABASE_DIR
    / "Backups"
    / "Procurement_Production_Promotion_Runs"
)

RUN_ARCHIVE = BACKUP_ROOT / RUN_ID

RUN_ARCHIVE.mkdir(parents=True, exist_ok=False)

PRODUCTION_DB = (
    DATABASE_DIR
    / "enterprise_business_health.db"
)

PROCUREMENT_DEV_DB = (
    DEVELOPMENT_DIR
    / "enterprise_business_health_procurement_dev.db"
)

FINANCE_DEV_DB = (
    DEVELOPMENT_DIR
    / "enterprise_business_health_dev.db"
)

SALES_DEV_DB = (
    DEVELOPMENT_DIR
    / "enterprise_business_health_sales_dev.db"
)

PRODUCTION_BACKUP = (
    RUN_ARCHIVE
    / "enterprise_business_health_pre_procurement.db"
)

PROMOTION_CANDIDATE = (
    RUN_ARCHIVE
    / "enterprise_business_health_procurement_candidate.db"
)

STAGING_DB = (
    DATABASE_DIR
    / f".procurement_promotion_{RUN_ID}.db"
)

ROLLBACK_DB = (
    DATABASE_DIR
    / f".procurement_rollback_{RUN_ID}.db"
)

LOCK_FILE = (
    DATABASE_DIR
    / ".procurement_production_promotion.lock"
)

EXPECTED_PRODUCTION_SHA256 = (
    "A5E569601036852E665055562091165D"
    "84D2B1209F49572C193BE2F50CB64264"
)

EXPECTED_PROCUREMENT_SHA256 = (
    "E2D785C29B4205FBAD7D4F8521F68DF"
    "DAF3723031C245AD96A0D5181FB350B11"
)

EXPECTED_TRACEABILITY_RUN = (
    "20261211_053046_954749"
)

EXPECTED_INDEPENDENT_RUN = (
    "20261211_051421_471419"
)

EXPECTED_PREIMPLEMENTATION_RUN = (
    "20261211_044204_411738"
)

EXPECTED_BUSINESS_TABLES = 82

EXPECTED_AUDIT_TABLES = 3

EXPECTED_TOTAL_TABLES = 85

EXPECTED_SOURCE_RECORDS = 2270230

EXPECTED_BUSINESS_ATTRIBUTES = 922

EXPECTED_PRIMARY_KEYS = 82

EXPECTED_FOREIGN_KEYS = 98

EXPECTED_FINANCE_VIEWS = 8

EXPECTED_SALES_VIEWS = 20

EXPECTED_PROCUREMENT_VIEWS = 20

EXPECTED_PRODUCTION_VIEWS_BEFORE = 28

EXPECTED_PRODUCTION_VIEWS_AFTER = 48

EXPECTED_PROCUREMENT_RECORDS = 438170

EXPECTED_EXISTING_VIEW_RECORDS = 1011756

DATABASES = {
    "Production": PRODUCTION_DB,
    "Procurement Development": PROCUREMENT_DEV_DB,
    "Finance Development": FINANCE_DEV_DB,
    "Sales Development": SALES_DEV_DB,
}

AUDIT_TABLES = {
    "audit_project_metadata",
    "audit_data_loading",
    "audit_database_validation",
}

EXPECTED_PROCUREMENT_VIEW_COUNTS = {
    "vw_prc_supplier": 110,
    "vw_prc_requisition": 25364,
    "vw_prc_requisition_conversion": 25364,
    "vw_prc_order_header": 18832,
    "vw_prc_order_line": 24842,
    "vw_prc_receipt_header": 27683,
    "vw_prc_receipt_line": 29597,
    "vw_prc_order_fulfilment": 24842,
    "vw_prc_delivery_performance": 18832,
    "vw_prc_invoice_header": 40204,
    "vw_prc_invoice_line": 40648,
    "vw_prc_three_way_matching": 40648,
    "vw_prc_purchase_price_variance": 40648,
    "vw_prc_disbursement_payment": 40127,
    "vw_prc_invoice_balance": 40204,
    "vw_prc_payables_ageing": None,
    "vw_prc_supplier_performance": 110,
    "vw_prc_monthly_order_performance": None,
    "vw_prc_monthly_invoice_performance": None,
    "vw_prc_monthly_payment_performance": None,
}

PROCUREMENT_VIEW_KEYS = {
    "vw_prc_supplier": ["SupplierID"],
    "vw_prc_requisition": ["RequisitionID"],
    "vw_prc_requisition_conversion": ["RequisitionID"],
    "vw_prc_order_header": ["PurchaseOrderID"],
    "vw_prc_order_line": ["POLineID"],
    "vw_prc_receipt_header": ["GoodsReceiptID"],
    "vw_prc_receipt_line": ["GoodsReceiptLineID"],
    "vw_prc_order_fulfilment": ["POLineID"],
    "vw_prc_delivery_performance": ["PurchaseOrderID"],
    "vw_prc_invoice_header": ["PurchaseInvoiceID"],
    "vw_prc_invoice_line": ["PILineID"],
    "vw_prc_three_way_matching": ["PILineID"],
    "vw_prc_purchase_price_variance": ["PILineID"],
    "vw_prc_disbursement_payment": ["DisbursementID"],
    "vw_prc_invoice_balance": ["PurchaseInvoiceID"],
    "vw_prc_payables_ageing": [
        "ReportingCutoff",
        "AgeingBucket"
    ],
    "vw_prc_supplier_performance": ["SupplierID"],
    "vw_prc_monthly_order_performance": [
        "CalendarYear",
        "CalendarMonth"
    ],
    "vw_prc_monthly_invoice_performance": [
        "CalendarYear",
        "CalendarMonth"
    ],
    "vw_prc_monthly_payment_performance": [
        "CalendarYear",
        "CalendarMonth"
    ],
}

OUTPUTS = {
    "prerequisites":
        "394_procurement_promotion_prerequisites.csv",

    "evidence":
        "395_procurement_promotion_evidence_verification.csv",

    "backup":
        "396_procurement_promotion_backup_register.csv",

    "tables":
        "397_procurement_promotion_table_reconciliation.csv",

    "schema":
        "398_procurement_promotion_schema_reconciliation.csv",

    "existing_views":
        "399_procurement_existing_view_preservation.csv",

    "procurement_views":
        "400_procurement_production_view_validation.csv",

    "post_promotion":
        "401_procurement_post_promotion_validation.csv",

    "preservation":
        "402_procurement_promotion_database_preservation.csv",

    "controls":
        "403_procurement_promotion_validation_controls.csv",

    "exceptions":
        "404_procurement_promotion_validation_exceptions.csv",

    "summary":
        "405_procurement_production_promotion_summary.txt",

    "certificate":
        "406_procurement_production_promotion_certificate.json",

    "log":
        "407_procurement_production_promotion_execution.log",
}


# ============================================================
# 2. EXECUTION REGISTERS
# ============================================================

PREREQUISITES = []

EVIDENCE = []

BACKUP_REGISTER = []

TABLE_RESULTS = []

SCHEMA_RESULTS = []

EXISTING_VIEW_RESULTS = []

PROCUREMENT_VIEW_RESULTS = []

POST_PROMOTION_RESULTS = []

PRESERVATION_RESULTS = []

CONTROLS = []

EXCEPTIONS = []

METRICS = {}

HASHES_BEFORE = {}

HASHES_AFTER = {}

INPUT_HASHES = {}

CONNECTIONS = []

PUBLISHED_FILES = []

LOCK_ACQUIRED = False

PROMOTION_PERFORMED = False

ROLLBACK_PERFORMED = False

ROLLBACK_SUCCESSFUL = False

TECHNICAL_PASSED = False

PUBLICATION_COMPLETED = False


# ============================================================
# 3. GENERAL SUPPORT FUNCTIONS
# ============================================================

def log(message):

    timestamp = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    line = f"[{timestamp}] {message}"

    print(line, flush=True)

    with (
        RUN_ARCHIVE / OUTPUTS["log"]
    ).open("a", encoding="utf-8") as file:

        file.write(line + "\n")


def section(title):

    log("=" * 78)
    log(title)
    log("=" * 78)


def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()


def control(name, passed, details=""):

    passed = bool(passed)

    status = "PASS" if passed else "FAIL"

    CONTROLS.append({
        "Run_ID": RUN_ID,
        "Control": name,
        "Status": status,
        "Details": str(details),
    })

    log(f"{status}: {name}")

    if not passed:

        EXCEPTIONS.append({
            "Run_ID": RUN_ID,
            "Severity": "CRITICAL",
            "Category": "Validation control",
            "Description": name,
            "Details": str(details),
        })

    return passed


def require(name, passed, details=""):

    if not control(name, passed, details):

        raise RuntimeError(
            f"Required control failed: {name}"
        )


def review(category, description, details=""):

    EXCEPTIONS.append({
        "Run_ID": RUN_ID,
        "Severity": "REVIEW",
        "Category": category,
        "Description": description,
        "Details": str(details),
    })

    log(f"REVIEW: {description}")


def quote(identifier):

    return '"' + identifier.replace('"', '""') + '"'


def scalar(connection, sql, parameters=()):

    result = connection.execute(
        sql,
        parameters
    ).fetchone()

    return result[0]


def read_json(path):

    with path.open(
        "r",
        encoding="utf-8-sig"
    ) as file:

        return json.load(file)


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def write_csv(path, rows, fields):

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields,
            extrasaction="ignore"
        )

        writer.writeheader()

        writer.writerows(rows)


def sidecars(path):

    return [
        Path(str(path) + suffix)
        for suffix in (
            "-wal",
            "-shm",
            "-journal"
        )
        if Path(str(path) + suffix).exists()
    ]


def readonly_connection(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=30
    )

    connection.execute("PRAGMA query_only = ON")

    CONNECTIONS.append(connection)

    return connection


def close_connections():

    while CONNECTIONS:

        connection = CONNECTIONS.pop()

        connection.close()


def schema_objects(connection, object_type):

    return {
        row[0]: row[1]
        for row in connection.execute(
            """
            SELECT name, sql
            FROM sqlite_master
            WHERE type = ?
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """,
            (object_type,)
        )
    }


def table_info(connection, table):

    return list(
        connection.execute(
            f"PRAGMA table_info({quote(table)})"
        )
    )


def foreign_keys(connection, table):

    return list(
        connection.execute(
            f"PRAGMA foreign_key_list({quote(table)})"
        )
    )


def row_count(connection, object_name):

    return scalar(
        connection,
        f"SELECT COUNT(*) FROM {quote(object_name)}"
    )


def database_integrity(connection):

    return connection.execute(
        "PRAGMA integrity_check"
    ).fetchall() == [("ok",)]


def foreign_key_violations(connection):

    return connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()


# ============================================================
# 4. PROMOTION LOCK
# ============================================================

def acquire_lock():

    global LOCK_ACQUIRED

    try:

        with LOCK_FILE.open("x", encoding="utf-8") as file:

            LOCK_ACQUIRED = True

            file.write(
                json.dumps({
                    "Run_ID": RUN_ID,
                    "Process_ID": os.getpid(),
                    "Created": datetime.now().isoformat(),
                }, indent=4)
            )

    except FileExistsError:

        raise RuntimeError(
            "A promotion lock already exists. "
            "Confirm that no promotion process is running "
            "before investigating the lock file."
        )

    control(
        "Exclusive project promotion lock acquired",
        LOCK_ACQUIRED
    )


def release_lock():

    global LOCK_ACQUIRED

    if LOCK_ACQUIRED:

        LOCK_FILE.unlink(missing_ok=True)

        LOCK_ACQUIRED = False


# ============================================================
# 5. PREREQUISITE VALIDATION
# ============================================================

def validate_prerequisites():

    section("PREREQUISITE VALIDATION")

    require(
        "Project directory exists",
        ROOT.is_dir()
    )

    require(
        "Validation directory exists",
        VALIDATION_DIR.is_dir()
    )

    acquire_lock()

    existing_outputs = [
        name
        for name in OUTPUTS.values()
        if (VALIDATION_DIR / name).exists()
    ]

    require(
        "Canonical promotion output destinations unused",
        not existing_outputs,
        existing_outputs
    )

    require(
        "Four distinct database paths",
        len({
            path.resolve()
            for path in DATABASES.values()
        }) == 4
    )

    for name, path in DATABASES.items():

        require(
            f"{name}: database exists",
            path.is_file()
        )

        require(
            f"{name}: database is nonempty",
            path.stat().st_size > 0
        )

        require(
            f"{name}: no SQLite sidecar files",
            not sidecars(path),
            sidecars(path)
        )

        HASHES_BEFORE[name] = sha256(path)

        PREREQUISITES.append({
            "Run_ID": RUN_ID,
            "Requirement": name,
            "Path": str(path),
            "SHA256": HASHES_BEFORE[name],
            "Status": "PASS",
        })

    require(
        "Production database matches certified baseline",
        HASHES_BEFORE["Production"]
        == EXPECTED_PRODUCTION_SHA256
    )

    require(
        "Procurement development matches certified implementation",
        HASHES_BEFORE["Procurement Development"]
        == EXPECTED_PROCUREMENT_SHA256
    )

    require(
        "Production and procurement development differ",
        HASHES_BEFORE["Production"]
        != HASHES_BEFORE["Procurement Development"]
    )

    require(
        "Staging destination unused",
        not STAGING_DB.exists()
    )

    require(
        "Rollback destination unused",
        not ROLLBACK_DB.exists()
    )

    required_space = (
        PRODUCTION_DB.stat().st_size * 2
        + PROCUREMENT_DEV_DB.stat().st_size * 2
        + 100 * 1024 * 1024
    )

    free_space = shutil.disk_usage(
        DATABASE_DIR
    ).free

    require(
        "Sufficient disk space for promotion and rollback",
        free_space >= required_space,
        f"Required={required_space}; Available={free_space}"
    )

    METRICS["Available_Disk_Space_Bytes"] = free_space

    METRICS["Required_Disk_Space_Bytes"] = required_space


# ============================================================
# 6. PREVIOUS CERTIFICATION VERIFICATION
# ============================================================

def verify_evidence_file(filename, expected_hash=None):

    require(
        f"Evidence filename is safe: {filename}",
        Path(filename).name == filename
    )

    path = VALIDATION_DIR / filename

    require(
        f"Evidence exists: {filename}",
        path.is_file()
    )

    actual_hash = sha256(path)

    if filename in INPUT_HASHES:

        require(
            f"Evidence unchanged during verification: {filename}",
            INPUT_HASHES[filename] == actual_hash
        )

    INPUT_HASHES[filename] = actual_hash

    if expected_hash is not None:

        require(
            f"Evidence checksum matches: {filename}",
            actual_hash == str(expected_hash).upper()
        )

    EVIDENCE.append({
        "Run_ID": RUN_ID,
        "Evidence_File": filename,
        "Expected_SHA256": expected_hash or "",
        "Actual_SHA256": actual_hash,
        "Status": "PASS",
    })

    return path


def verify_hash_register(certificate, field, label):

    register = certificate.get(field)

    require(
        f"{label}: {field} available",
        isinstance(register, dict) and bool(register)
    )

    for filename, expected_hash in register.items():

        require(
            f"{label}: valid SHA256 for {filename}",
            isinstance(expected_hash, str)
            and len(expected_hash) == 64
            and all(
                character in "0123456789abcdefABCDEF"
                for character in expected_hash
            )
        )

        verify_evidence_file(
            filename,
            expected_hash
        )


def verify_certifications():

    section("PREVIOUS TECHNICAL CERTIFICATION")

    traceability_name = (
        "392_procurement_traceability_certificate.json"
    )

    independent_name = (
        "382_procurement_independent_validation_certificate.json"
    )

    preimplementation_name = (
        "339_procurement_sql_preimplementation_certificate.json"
    )

    traceability = read_json(
        verify_evidence_file(traceability_name)
    )

    independent = read_json(
        verify_evidence_file(independent_name)
    )

    preimplementation = read_json(
        verify_evidence_file(preimplementation_name)
    )

    certificates = [
        (
            "Traceability",
            traceability,
            EXPECTED_TRACEABILITY_RUN,
            191
        ),
        (
            "Independent validation",
            independent,
            EXPECTED_INDEPENDENT_RUN,
            825
        ),
        (
            "Preimplementation",
            preimplementation,
            EXPECTED_PREIMPLEMENTATION_RUN,
            331
        ),
    ]

    for label, certificate, expected_run, expected_controls in certificates:

        require(
            f"{label}: correct run ID",
            certificate.get("Run_ID") == expected_run
        )

        require(
            f"{label}: technical validation passed",
            certificate.get(
                "Technical_Validation_Passed"
            ) is True
        )

        require(
            f"{label}: expected passed controls",
            certificate.get(
                "Validation_Controls_Passed"
            ) == expected_controls
        )

        require(
            f"{label}: zero failed controls",
            certificate.get(
                "Validation_Controls_Failed"
            ) == 0
        )

        require(
            f"{label}: zero critical exceptions",
            certificate.get(
                "Critical_Exceptions"
            ) == 0
        )

        verify_hash_register(
            certificate,
            "Validation_Report_SHA256",
            label
        )

    require(
        "Traceability certificate successfully published",
        traceability.get(
            "Evidence_Publication_Completed"
        ) is True
    )

    require(
        "Traceability certificate version 1.1",
        traceability.get("Version") == "1.1"
    )

    require(
        "Original benchmark traceability completed",
        traceability.get(
            "Original_Benchmark_Traceability_Completed"
        ) is True
    )

    require(
        "Exact dependency equivalence confirmed",
        traceability.get(
            "Exact_Dependency_Register_Equivalence_Confirmed"
        ) is True
    )

    require(
        "Controlled production promotion readiness confirmed",
        traceability.get(
            "Ready_For_Controlled_Production_Promotion"
        ) is True
    )

    require(
        "Production promotion not previously performed",
        traceability.get(
            "Production_Promotion_Performed"
        ) is False
    )

    require(
        "Previous validation preserved all databases",
        traceability.get(
            "All_Databases_Unchanged"
        ) is True
    )

    require(
        "Traceability lineage matches independent validation",
        traceability.get(
            "Previous_Independent_Validation_Run_ID"
        ) == EXPECTED_INDEPENDENT_RUN
    )

    certified_hashes = traceability.get(
        "Database_SHA256_After",
        {}
    )

    for name in DATABASES:

        require(
            f"{name}: matches traceability certificate",
            certified_hashes.get(name)
            == HASHES_BEFORE[name]
        )

    verify_hash_register(
        traceability,
        "Input_Evidence_SHA256",
        "Traceability input evidence"
    )

    metrics = traceability.get(
        "Traceability_Metrics",
        {}
    )

    expected_metrics = {
        "Original_Benchmarks_Reconciled": 33,
        "Original_Benchmarks_Failed": 0,
        "Independent_Benchmarks": 40,
        "Direct_Benchmark_Mappings": 26,
        "Supplementary_Benchmark_Reconstructions": 7,
        "Planned_Dependency_Records": 40,
        "Actual_Direct_Dependencies": 40,
        "Direct_Dependency_Matches": 40,
        "Planned_Dependencies_Not_Directly_Observed": 0,
        "Additional_Implemented_Dependencies": 0,
        "Circular_Dependencies_Detected": False,
    }

    for key, expected in expected_metrics.items():

        require(
            f"Certified traceability metric: {key}",
            metrics.get(key) == expected,
            f"Expected={expected}; Actual={metrics.get(key)}"
        )

    benchmark_rows = read_csv(
        VALIDATION_DIR
        / "385_procurement_benchmark_traceability.csv"
    )

    require(
        "All 33 benchmark traceability records passed",
        len(benchmark_rows) == 33
        and all(
            row["Status"] == "PASS"
            and row["Run_ID"] == EXPECTED_TRACEABILITY_RUN
            for row in benchmark_rows
        )
    )

    dependency_rows = read_csv(
        VALIDATION_DIR
        / "387_procurement_dependency_reconciliation.csv"
    )

    require(
        "All 40 dependency reconciliation records passed",
        len(dependency_rows) == 40
        and all(
            row["Status"] == "PASS"
            and row["Run_ID"] == EXPECTED_TRACEABILITY_RUN
            and row["Classification"] == "DIRECT MATCH"
            for row in dependency_rows
        )
    )

    control_rows = read_csv(
        VALIDATION_DIR
        / "389_procurement_traceability_validation_controls.csv"
    )

    require(
        "All 191 traceability controls independently confirmed",
        len(control_rows) == 191
        and all(
            row["Status"] == "PASS"
            and row["Run_ID"] == EXPECTED_TRACEABILITY_RUN
            for row in control_rows
        )
    )

    # Preserve previous certificates in the promotion archive.

    for filename in (
        traceability_name,
        independent_name,
        preimplementation_name
    ):

        source = VALIDATION_DIR / filename

        destination = RUN_ARCHIVE / filename

        shutil.copy2(source, destination)

        require(
            f"Archived certificate verified: {filename}",
            sha256(destination) == INPUT_HASHES[filename]
        )

    METRICS["Previous_Evidence_Files_Verified"] = len(
        INPUT_HASHES
    )

    METRICS["Original_Benchmarks_Verified"] = 33

    METRICS["SQL_Dependencies_Verified"] = 40


# ============================================================
# 7. VERIFIED BACKUP AND PROMOTION CANDIDATE
# ============================================================

def verified_copy(source, destination, expected_hash, purpose):

    require(
        f"{purpose}: destination unused",
        not destination.exists()
    )

    shutil.copy2(source, destination)

    actual_hash = sha256(destination)

    require(
        f"{purpose}: copied database checksum verified",
        actual_hash == expected_hash
    )

    require(
        f"{purpose}: copied database size verified",
        source.stat().st_size
        == destination.stat().st_size
    )

    BACKUP_REGISTER.append({
        "Run_ID": RUN_ID,
        "Purpose": purpose,
        "Source": str(source),
        "Destination": str(destination),
        "File_Size_Bytes": destination.stat().st_size,
        "Expected_SHA256": expected_hash,
        "Actual_SHA256": actual_hash,
        "Status": "PASS",
    })


def prepare_backup_and_candidate():

    section("BACKUP AND PROMOTION CANDIDATE")

    verified_copy(
        PRODUCTION_DB,
        PRODUCTION_BACKUP,
        HASHES_BEFORE["Production"],
        "Original production backup"
    )

    verified_copy(
        PROCUREMENT_DEV_DB,
        PROMOTION_CANDIDATE,
        HASHES_BEFORE["Procurement Development"],
        "Certified procurement promotion candidate"
    )

    backup_connection = readonly_connection(
        PRODUCTION_BACKUP
    )

    candidate_connection = readonly_connection(
        PROMOTION_CANDIDATE
    )

    require(
        "Production backup integrity passed",
        database_integrity(backup_connection)
    )

    require(
        "Promotion candidate integrity passed",
        database_integrity(candidate_connection)
    )

    require(
        "Production backup has zero foreign key violations",
        not foreign_key_violations(backup_connection)
    )

    require(
        "Promotion candidate has zero foreign key violations",
        not foreign_key_violations(candidate_connection)
    )

    return backup_connection, candidate_connection


# ============================================================
# 8. EXACT SOURCE-TABLE RECONCILIATION
# ============================================================

def table_content_digest(connection, table):

    info = table_info(connection, table)

    columns = [
        row[1]
        for row in info
    ]

    primary_keys = [
        row[1]
        for row in sorted(
            info,
            key=lambda row: row[5]
        )
        if row[5] > 0
    ]

    # Business tables use their declared primary keys.
    # Tables without a primary key are sorted by all attributes.

    order_columns = (
        primary_keys
        if primary_keys
        else columns
    )

    select_columns = ", ".join(
        quote(column)
        for column in columns
    )

    order_expression = ", ".join(
        f"{quote(column)} COLLATE BINARY"
        for column in order_columns
    )

    sql = (
        f"SELECT {select_columns} "
        f"FROM {quote(table)} "
        f"ORDER BY {order_expression}"
    )

    digest = hashlib.sha256()

    records = 0

    cursor = connection.execute(sql)

    while True:

        batch = cursor.fetchmany(10000)

        if not batch:
            break

        for row in batch:

            # JSON preserves NULL, text, integer and real
            # distinctions for this dataset.

            encoded = json.dumps(
                row,
                ensure_ascii=False,
                separators=(",", ":"),
                allow_nan=False
            ).encode("utf-8")

            digest.update(
                len(encoded).to_bytes(8, "big")
            )

            digest.update(encoded)

            records += 1

    return {
        "Records": records,
        "Columns": len(columns),
        "Primary_Key_Columns": len(primary_keys),
        "SHA256": digest.hexdigest().upper(),
    }


def reconcile_source_tables(original, candidate):

    section("EXACT ENTERPRISE SOURCE-TABLE RECONCILIATION")

    original_tables = schema_objects(
        original,
        "table"
    )

    candidate_tables = schema_objects(
        candidate,
        "table"
    )

    require(
        "Original production contains 85 tables",
        len(original_tables) == EXPECTED_TOTAL_TABLES
    )

    require(
        "Candidate contains 85 tables",
        len(candidate_tables) == EXPECTED_TOTAL_TABLES
    )

    require(
        "Production and candidate table names identical",
        set(original_tables) == set(candidate_tables)
    )

    require(
        "All three audit tables preserved",
        AUDIT_TABLES.issubset(candidate_tables)
    )

    business_tables = (
        set(candidate_tables) - AUDIT_TABLES
    )

    require(
        "82 business tables preserved",
        len(business_tables) == EXPECTED_BUSINESS_TABLES
    )

    source_records = 0

    business_attributes = 0

    primary_keys = 0

    foreign_key_count = 0

    compared_cells = 0

    audit_records = 0

    for table in sorted(candidate_tables):

        original_info = table_info(
            original,
            table
        )

        candidate_info = table_info(
            candidate,
            table
        )

        original_fk = foreign_keys(
            original,
            table
        )

        candidate_fk = foreign_keys(
            candidate,
            table
        )

        definition_match = (
            original_tables[table]
            == candidate_tables[table]
        )

        attributes_match = (
            original_info == candidate_info
        )

        fk_match = (
            original_fk == candidate_fk
        )

        require(
            f"{table}: CREATE TABLE definition unchanged",
            definition_match
        )

        require(
            f"{table}: column definitions unchanged",
            attributes_match
        )

        require(
            f"{table}: foreign keys unchanged",
            fk_match
        )

        SCHEMA_RESULTS.append({
            "Run_ID": RUN_ID,
            "Object_Type": "TABLE",
            "Object_Name": table,
            "Definition_Match": definition_match,
            "Attribute_Match": attributes_match,
            "Foreign_Key_Match": fk_match,
            "Status": "PASS",
        })

        original_digest = table_content_digest(
            original,
            table
        )

        candidate_digest = table_content_digest(
            candidate,
            table
        )

        records_match = (
            original_digest["Records"]
            == candidate_digest["Records"]
        )

        content_match = (
            original_digest["SHA256"]
            == candidate_digest["SHA256"]
        )

        require(
            f"{table}: source record count unchanged",
            records_match
        )

        require(
            f"{table}: complete source content unchanged",
            content_match
        )

        is_business = table in business_tables

        if is_business:

            source_records += candidate_digest["Records"]

            business_attributes += candidate_digest["Columns"]

            primary_keys += int(
                candidate_digest["Primary_Key_Columns"] > 0
            )

            foreign_key_count += len({
                row[0]
                for row in candidate_fk
            })

            compared_cells += (
                candidate_digest["Records"]
                * candidate_digest["Columns"]
            )

        else:

            audit_records += candidate_digest["Records"]

        TABLE_RESULTS.append({
            "Run_ID": RUN_ID,
            "Table_Name": table,
            "Table_Category": (
                "BUSINESS" if is_business else "AUDIT"
            ),
            "Original_Records": original_digest["Records"],
            "Candidate_Records": candidate_digest["Records"],
            "Columns": candidate_digest["Columns"],
            "Original_Content_SHA256": original_digest["SHA256"],
            "Candidate_Content_SHA256": candidate_digest["SHA256"],
            "Record_Count_Match": records_match,
            "Content_Match": content_match,
            "Status": "PASS",
        })

    require(
        "Enterprise source record total preserved",
        source_records == EXPECTED_SOURCE_RECORDS
    )

    require(
        "Business attribute total preserved",
        business_attributes == EXPECTED_BUSINESS_ATTRIBUTES
    )

    require(
        "82 business primary keys preserved",
        primary_keys == EXPECTED_PRIMARY_KEYS
    )

    require(
        "98 foreign key constraints preserved",
        foreign_key_count == EXPECTED_FOREIGN_KEYS
    )

    require(
        "All enterprise source cells covered by content hashes",
        compared_cells == 28842985
    )

    # Existing indexes and triggers must remain unchanged.

    for object_type in ("index", "trigger"):

        original_objects = schema_objects(
            original,
            object_type
        )

        candidate_objects = schema_objects(
            candidate,
            object_type
        )

        require(
            f"Existing {object_type} definitions unchanged",
            original_objects == candidate_objects
        )

        for name in sorted(candidate_objects):

            SCHEMA_RESULTS.append({
                "Run_ID": RUN_ID,
                "Object_Type": object_type.upper(),
                "Object_Name": name,
                "Definition_Match": True,
                "Attribute_Match": "",
                "Foreign_Key_Match": "",
                "Status": "PASS",
            })

    METRICS.update({
        "Business_Tables": len(business_tables),
        "Audit_Tables": len(AUDIT_TABLES),
        "Total_Tables": len(candidate_tables),
        "Enterprise_Source_Records": source_records,
        "Business_Attributes": business_attributes,
        "Business_Primary_Keys": primary_keys,
        "Foreign_Keys": foreign_key_count,
        "Source_Cells_Covered_By_Content_Hashes": compared_cells,
        "Audit_Table_Records": audit_records,
        "Source_Table_Content_Mismatches": 0,
    })


# ============================================================
# 9. EXISTING FINANCE AND SALES VIEW PRESERVATION
# ============================================================

def validate_existing_views(original, candidate):

    section("FINANCE AND SALES VIEW PRESERVATION")

    original_views = schema_objects(
        original,
        "view"
    )

    candidate_views = schema_objects(
        candidate,
        "view"
    )

    require(
        "Original production contains 28 analytical views",
        len(original_views)
        == EXPECTED_PRODUCTION_VIEWS_BEFORE
    )

    require(
        "Candidate contains 48 analytical views",
        len(candidate_views)
        == EXPECTED_PRODUCTION_VIEWS_AFTER
    )

    require(
        "All existing analytical views preserved",
        set(original_views).issubset(candidate_views)
    )

    new_views = (
        set(candidate_views) - set(original_views)
    )

    require(
        "Exactly 20 new procurement views",
        new_views == set(
            EXPECTED_PROCUREMENT_VIEW_COUNTS
        )
    )

    finance_count = sum(
        name.startswith("vw_fin_")
        for name in original_views
    )

    sales_count = sum(
        name.startswith("vw_sales_")
        for name in original_views
    )

    require(
        "Eight existing Finance views preserved",
        finance_count == EXPECTED_FINANCE_VIEWS
    )

    require(
        "Twenty existing Sales views preserved",
        sales_count == EXPECTED_SALES_VIEWS
    )

    total_records = 0

    for view_name in sorted(original_views):

        definition_match = (
            original_views[view_name]
            == candidate_views[view_name]
        )

        require(
            f"{view_name}: SQL definition unchanged",
            definition_match
        )

        original_columns = table_info(
            original,
            view_name
        )

        candidate_columns = table_info(
            candidate,
            view_name
        )

        columns_match = (
            original_columns == candidate_columns
        )

        require(
            f"{view_name}: analytical columns unchanged",
            columns_match
        )

        original_records = row_count(
            original,
            view_name
        )

        candidate_records = row_count(
            candidate,
            view_name
        )

        records_match = (
            original_records == candidate_records
        )

        require(
            f"{view_name}: analytical records unchanged",
            records_match
        )

        total_records += candidate_records

        EXISTING_VIEW_RESULTS.append({
            "Run_ID": RUN_ID,
            "View_Name": view_name,
            "Department": (
                "Finance and Accounting"
                if view_name.startswith("vw_fin_")
                else "Sales and Customer Management"
            ),
            "Original_Records": original_records,
            "Candidate_Records": candidate_records,
            "SQL_Definition_Match": definition_match,
            "Columns_Match": columns_match,
            "Record_Count_Match": records_match,
            "Status": "PASS",
        })

    require(
        "Existing Finance and Sales view record total preserved",
        total_records == EXPECTED_EXISTING_VIEW_RECORDS
    )

    METRICS.update({
        "Finance_Views_Preserved": finance_count,
        "Sales_Views_Preserved": sales_count,
        "Existing_Analytical_Views_Preserved":
            len(original_views),
        "Existing_View_Records_Preserved": total_records,
    })


# ============================================================
# 10. PROCUREMENT VIEW VALIDATION
# ============================================================

def validate_view_grain(connection, view_name, keys):

    columns = {
        row[1]
        for row in table_info(
            connection,
            view_name
        )
    }

    require(
        f"{view_name}: required analytical keys available",
        set(keys).issubset(columns),
        keys
    )

    null_condition = " OR ".join(
        f"{quote(key)} IS NULL"
        for key in keys
    )

    null_keys = scalar(
        connection,
        f"""
        SELECT COUNT(*)
        FROM {quote(view_name)}
        WHERE {null_condition}
        """
    )

    group_columns = ", ".join(
        quote(key)
        for key in keys
    )

    duplicate_groups = scalar(
        connection,
        f"""
        SELECT COUNT(*)
        FROM (
            SELECT {group_columns}
            FROM {quote(view_name)}
            GROUP BY {group_columns}
            HAVING COUNT(*) > 1
        )
        """
    )

    require(
        f"{view_name}: no NULL analytical keys",
        null_keys == 0
    )

    require(
        f"{view_name}: unique analytical grain",
        duplicate_groups == 0
    )

    return null_keys, duplicate_groups


def validate_procurement_views(connection):

    section("PROCUREMENT ANALYTICAL VIEW VALIDATION")

    views = schema_objects(
        connection,
        "view"
    )

    procurement_views = {
        name
        for name in views
        if name.startswith("vw_prc_")
    }

    require(
        "All 20 expected procurement views available",
        procurement_views == set(
            EXPECTED_PROCUREMENT_VIEW_COUNTS
        )
    )

    total_records = 0

    for view_name, expected_records in (
        EXPECTED_PROCUREMENT_VIEW_COUNTS.items()
    ):

        actual_records = row_count(
            connection,
            view_name
        )

        if expected_records is not None:

            require(
                f"{view_name}: expected record count",
                actual_records == expected_records,
                f"Expected={expected_records}; "
                f"Actual={actual_records}"
            )

        else:

            require(
                f"{view_name}: dynamic view contains records",
                actual_records > 0
            )

        keys = PROCUREMENT_VIEW_KEYS[view_name]

        null_keys, duplicate_groups = validate_view_grain(
            connection,
            view_name,
            keys
        )

        definition = views[view_name]

        require(
            f"{view_name}: SQL definition available",
            isinstance(definition, str)
            and bool(definition.strip())
        )

        total_records += actual_records

        PROCUREMENT_VIEW_RESULTS.append({
            "Run_ID": RUN_ID,
            "View_Name": view_name,
            "Analytical_Key": "|".join(keys),
            "Expected_Records": (
                expected_records
                if expected_records is not None
                else "Dynamic"
            ),
            "Actual_Records": actual_records,
            "Columns": len(
                table_info(connection, view_name)
            ),
            "Null_Keys": null_keys,
            "Duplicate_Key_Groups": duplicate_groups,
            "SQL_Definition_SHA256": hashlib.sha256(
                definition.encode("utf-8")
            ).hexdigest().upper(),
            "Status": "PASS",
        })

    require(
        "438170 procurement analytical records verified",
        total_records == EXPECTED_PROCUREMENT_RECORDS,
        total_records
    )

    supplier_columns = {
        row[1].casefold()
        for row in table_info(
            connection,
            "vw_prc_supplier"
        )
    }

    restricted_columns = {
        "bankaccount",
        "taxid",
        "contactname",
        "phone",
        "email",
        "address",
    }

    require(
        "Restricted supplier attributes excluded",
        not (
            supplier_columns & restricted_columns
        ),
        sorted(
            supplier_columns & restricted_columns
        )
    )

    METRICS.update({
        "Procurement_Views_Validated":
            len(procurement_views),

        "Procurement_Analytical_Records":
            total_records,

        "Procurement_Duplicate_Analytical_Keys": 0,

        "Procurement_Null_Analytical_Keys": 0,

        "Total_Analytical_Views":
            len(views),

        "Total_Analytical_View_Records":
            total_records
            + METRICS["Existing_View_Records_Preserved"],
    })


# ============================================================
# 11. PRE-PROMOTION SAFETY GATE
# ============================================================

def validate_promotion_gate():

    section("FINAL PRE-PROMOTION SAFETY GATE")

    close_connections()

    require(
        "All previous validation controls passed",
        all(
            row["Status"] == "PASS"
            for row in CONTROLS
        )
    )

    for name, path in DATABASES.items():

        require(
            f"{name}: unchanged before promotion",
            sha256(path) == HASHES_BEFORE[name]
        )

        require(
            f"{name}: no sidecars before promotion",
            not sidecars(path)
        )

    require(
        "Verified production backup remains intact",
        sha256(PRODUCTION_BACKUP)
        == HASHES_BEFORE["Production"]
    )

    require(
        "Certified promotion candidate remains intact",
        sha256(PROMOTION_CANDIDATE)
        == HASHES_BEFORE["Procurement Development"]
    )

    for filename, expected_hash in INPUT_HASHES.items():

        require(
            f"Previous evidence preserved: {filename}",
            sha256(
                VALIDATION_DIR / filename
            ) == expected_hash
        )

    verified_copy(
        PROMOTION_CANDIDATE,
        STAGING_DB,
        HASHES_BEFORE["Procurement Development"],
        "Production replacement staging database"
    )

    require(
        "Staging and production located on same filesystem",
        STAGING_DB.stat().st_dev
        == PRODUCTION_DB.stat().st_dev
    )

    require(
        "No staging database sidecars",
        not sidecars(STAGING_DB)
    )

    require(
        "Production remains at certified baseline",
        sha256(PRODUCTION_DB)
        == HASHES_BEFORE["Production"]
    )

    log("All pre-promotion safety requirements satisfied.")


# ============================================================
# 12. CONTROLLED PRODUCTION REPLACEMENT
# ============================================================

def promote_production():

    global PROMOTION_PERFORMED

    section("CONTROLLED PRODUCTION PROMOTION")

    require(
        "Production unchanged immediately before replacement",
        sha256(PRODUCTION_DB)
        == HASHES_BEFORE["Production"]
    )

    require(
        "Production sidecars absent immediately before replacement",
        not sidecars(PRODUCTION_DB)
    )

    require(
        "Staging database matches certified development",
        sha256(STAGING_DB)
        == HASHES_BEFORE["Procurement Development"]
    )

    try:

        # Atomic replacement on the same filesystem.
        # No SQL statements modify the production source tables.

        os.replace(
            STAGING_DB,
            PRODUCTION_DB
        )

        PROMOTION_PERFORMED = True

    except PermissionError as error:

        raise RuntimeError(
            "Windows denied production database replacement. "
            "Close DB Browser for SQLite and other applications "
            "accessing the database. "
            "The original production backup and candidate "
            "remain available."
        ) from error

    require(
        "Production database replacement completed",
        PROMOTION_PERFORMED
        and PRODUCTION_DB.is_file()
    )

    require(
        "Promoted production matches certified development",
        sha256(PRODUCTION_DB)
        == HASHES_BEFORE["Procurement Development"]
    )

    log("Controlled production database replacement completed.")


# ============================================================
# 13. POST-PROMOTION VALIDATION
# ============================================================

def post_promotion_validation():

    section("POST-PROMOTION DATABASE VALIDATION")

    production = readonly_connection(
        PRODUCTION_DB
    )

    require(
        "Promoted production integrity check passed",
        database_integrity(production)
    )

    require(
        "Promoted production has zero foreign key violations",
        not foreign_key_violations(production)
    )

    tables = schema_objects(
        production,
        "table"
    )

    views = schema_objects(
        production,
        "view"
    )

    require(
        "Promoted production contains 85 tables",
        len(tables) == EXPECTED_TOTAL_TABLES
    )

    require(
        "Promoted production contains 48 views",
        len(views) == EXPECTED_PRODUCTION_VIEWS_AFTER
    )

    business_tables = set(tables) - AUDIT_TABLES

    require(
        "Promoted production contains 82 business tables",
        len(business_tables) == EXPECTED_BUSINESS_TABLES
    )

    total_source_records = 0

    total_attributes = 0

    total_primary_keys = 0

    total_foreign_keys = 0

    for table in sorted(business_tables):

        actual_records = row_count(
            production,
            table
        )

        info = table_info(
            production,
            table
        )

        total_source_records += actual_records

        total_attributes += len(info)

        total_primary_keys += int(
            any(row[5] > 0 for row in info)
        )

        total_foreign_keys += len({
            row[0]
            for row in foreign_keys(
                production,
                table
            )
        })

    require(
        "Post-promotion enterprise source records preserved",
        total_source_records == EXPECTED_SOURCE_RECORDS
    )

    require(
        "Post-promotion business attributes preserved",
        total_attributes == EXPECTED_BUSINESS_ATTRIBUTES
    )

    require(
        "Post-promotion primary keys preserved",
        total_primary_keys == EXPECTED_PRIMARY_KEYS
    )

    require(
        "Post-promotion foreign keys preserved",
        total_foreign_keys == EXPECTED_FOREIGN_KEYS
    )

    expected_view_counts = {
        row["View_Name"]: row["Candidate_Records"]
        for row in EXISTING_VIEW_RESULTS
    }

    expected_view_counts.update({
        row["View_Name"]: row["Actual_Records"]
        for row in PROCUREMENT_VIEW_RESULTS
    })

    require(
        "Post-promotion analytical view inventory exact",
        set(views) == set(expected_view_counts)
    )

    total_view_records = 0

    procurement_records = 0

    for view_name in sorted(views):

        actual_records = row_count(
            production,
            view_name
        )

        expected_records = expected_view_counts[
            view_name
        ]

        passed = (
            actual_records == expected_records
        )

        require(
            f"{view_name}: post-promotion record reconciliation",
            passed
        )

        total_view_records += actual_records

        if view_name.startswith("vw_prc_"):

            procurement_records += actual_records

        POST_PROMOTION_RESULTS.append({
            "Run_ID": RUN_ID,
            "Object_Type": "VIEW",
            "Object_Name": view_name,
            "Expected_Records": expected_records,
            "Actual_Records": actual_records,
            "Status": "PASS",
        })

    require(
        "Post-promotion procurement analytical records exact",
        procurement_records == EXPECTED_PROCUREMENT_RECORDS
    )

    require(
        "Post-promotion total analytical records exact",
        total_view_records
        == (
            EXPECTED_EXISTING_VIEW_RECORDS
            + EXPECTED_PROCUREMENT_RECORDS
        )
    )

    close_connections()

    require(
        "Final production checksum matches certified development",
        sha256(PRODUCTION_DB)
        == HASHES_BEFORE["Procurement Development"]
    )

    METRICS.update({
        "Post_Promotion_Business_Tables":
            len(business_tables),

        "Post_Promotion_Source_Records":
            total_source_records,

        "Post_Promotion_Business_Attributes":
            total_attributes,

        "Post_Promotion_Primary_Keys":
            total_primary_keys,

        "Post_Promotion_Foreign_Keys":
            total_foreign_keys,

        "Post_Promotion_Analytical_Views":
            len(views),

        "Post_Promotion_Procurement_Records":
            procurement_records,

        "Post_Promotion_Total_View_Records":
            total_view_records,

        "Post_Promotion_Integrity_Passed": True,

        "Post_Promotion_Foreign_Key_Violations": 0,
    })


# ============================================================
# 14. DATABASE AND EVIDENCE PRESERVATION
# ============================================================

def validate_preservation():

    section("DATABASE AND EVIDENCE PRESERVATION")

    close_connections()

    for name, path in DATABASES.items():

        actual_hash = sha256(path)

        HASHES_AFTER[name] = actual_hash

        if name == "Production":

            expected_hash = HASHES_BEFORE[
                "Procurement Development"
            ]

            expected_action = "CERTIFIED PROMOTION"

        else:

            expected_hash = HASHES_BEFORE[name]

            expected_action = "UNCHANGED"

        passed = actual_hash == expected_hash

        require(
            f"{name}: expected final database state",
            passed
        )

        require(
            f"{name}: no SQLite sidecars after promotion",
            not sidecars(path)
        )

        PRESERVATION_RESULTS.append({
            "Run_ID": RUN_ID,
            "Database": name,
            "Expected_Action": expected_action,
            "SHA256_Before": HASHES_BEFORE[name],
            "Expected_SHA256_After": expected_hash,
            "Actual_SHA256_After": actual_hash,
            "Unchanged": (
                actual_hash == HASHES_BEFORE[name]
            ),
            "Status": "PASS",
        })

    require(
        "Original production backup preserved",
        sha256(PRODUCTION_BACKUP)
        == HASHES_BEFORE["Production"]
    )

    require(
        "Certified promotion candidate preserved",
        sha256(PROMOTION_CANDIDATE)
        == HASHES_BEFORE["Procurement Development"]
    )

    for filename, expected_hash in INPUT_HASHES.items():

        require(
            f"Previous evidence unchanged: {filename}",
            sha256(
                VALIDATION_DIR / filename
            ) == expected_hash
        )

    METRICS.update({
        "Procurement_Development_Unchanged": True,
        "Finance_Development_Unchanged": True,
        "Sales_Development_Unchanged": True,
        "Original_Production_Backup_Verified": True,
        "Promotion_Candidate_Verified": True,
        "Previous_Evidence_Preserved": True,
        "New_Foreign_Keys_Created": 0,
        "Source_Data_Modifications": 0,
    })


# ============================================================
# 15. CONTROLLED ROLLBACK
# ============================================================

def rollback_production():

    global ROLLBACK_PERFORMED
    global ROLLBACK_SUCCESSFUL

    section("PRODUCTION ROLLBACK")

    close_connections()

    ROLLBACK_PERFORMED = True

    try:

        if not PRODUCTION_BACKUP.is_file():

            raise RuntimeError(
                "Verified production backup unavailable."
            )

        if (
            sha256(PRODUCTION_BACKUP)
            != HASHES_BEFORE["Production"]
        ):

            raise RuntimeError(
                "Original production backup checksum mismatch."
            )

        if sidecars(PRODUCTION_DB):

            raise RuntimeError(
                "Production SQLite sidecars detected. "
                "Automatic replacement stopped to avoid "
                "overwriting an active database."
            )

        if ROLLBACK_DB.exists():

            raise FileExistsError(
                ROLLBACK_DB
            )

        shutil.copy2(
            PRODUCTION_BACKUP,
            ROLLBACK_DB
        )

        if (
            sha256(ROLLBACK_DB)
            != HASHES_BEFORE["Production"]
        ):

            raise RuntimeError(
                "Rollback staging checksum mismatch."
            )

        os.replace(
            ROLLBACK_DB,
            PRODUCTION_DB
        )

        restored_hash = sha256(
            PRODUCTION_DB
        )

        if restored_hash != HASHES_BEFORE["Production"]:

            raise RuntimeError(
                "Restored production checksum mismatch."
            )

        connection = readonly_connection(
            PRODUCTION_DB
        )

        integrity_passed = database_integrity(
            connection
        )

        fk_passed = not foreign_key_violations(
            connection
        )

        restored_views = len(
            schema_objects(connection, "view")
        )

        close_connections()

        ROLLBACK_SUCCESSFUL = (
            integrity_passed
            and fk_passed
            and restored_views
            == EXPECTED_PRODUCTION_VIEWS_BEFORE
            and sha256(PRODUCTION_DB)
            == HASHES_BEFORE["Production"]
        )

        control(
            "Original production database successfully restored",
            ROLLBACK_SUCCESSFUL
        )

        if not ROLLBACK_SUCCESSFUL:

            raise RuntimeError(
                "Restored database failed rollback validation."
            )

        log(
            "Rollback completed. "
            "Original production database restored."
        )

    except Exception as error:

        ROLLBACK_SUCCESSFUL = False

        control(
            "Automatic production rollback",
            False,
            str(error)
        )

        log(traceback.format_exc())

        log(
            "MANUAL RECOVERY REQUIRED. "
            "Do not continue database development."
        )

        log(
            f"Verified production backup: {PRODUCTION_BACKUP}"
        )


# ============================================================
# 16. BUSINESS GOVERNANCE
# ============================================================

def document_governance():

    section("BUSINESS GOVERNANCE")

    review(
        "Business metric approval",
        "Procurement KPI definitions remain provisional",
        "Technical production promotion does not constitute "
        "formal business KPI approval."
    )

    review(
        "Reporting currency",
        "Enterprise reporting currency remains unconfirmed"
    )

    review(
        "Financial integration",
        "Procurement-to-ledger integration remains unapproved"
    )

    review(
        "Previous independent validation",
        "18 previous independent review exceptions remain applicable"
    )

    review(
        "Previous traceability validation",
        "Four traceability review entries remain documented",
        "These include continuing governance matters and "
        "must not be interpreted as newly discovered failures."
    )


# ============================================================
# 17. REPORT GENERATION
# ============================================================

def generate_reports():

    section("PROMOTION EVIDENCE GENERATION")

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    critical = sum(
        row["Severity"] == "CRITICAL"
        for row in EXCEPTIONS
    )

    reviews = sum(
        row["Severity"] == "REVIEW"
        for row in EXCEPTIONS
    )

    reports = [
        (
            "prerequisites",
            PREREQUISITES,
            [
                "Run_ID",
                "Requirement",
                "Path",
                "SHA256",
                "Status",
            ]
        ),
        (
            "evidence",
            EVIDENCE,
            [
                "Run_ID",
                "Evidence_File",
                "Expected_SHA256",
                "Actual_SHA256",
                "Status",
            ]
        ),
        (
            "backup",
            BACKUP_REGISTER,
            [
                "Run_ID",
                "Purpose",
                "Source",
                "Destination",
                "File_Size_Bytes",
                "Expected_SHA256",
                "Actual_SHA256",
                "Status",
            ]
        ),
        (
            "tables",
            TABLE_RESULTS,
            [
                "Run_ID",
                "Table_Name",
                "Table_Category",
                "Original_Records",
                "Candidate_Records",
                "Columns",
                "Original_Content_SHA256",
                "Candidate_Content_SHA256",
                "Record_Count_Match",
                "Content_Match",
                "Status",
            ]
        ),
        (
            "schema",
            SCHEMA_RESULTS,
            [
                "Run_ID",
                "Object_Type",
                "Object_Name",
                "Definition_Match",
                "Attribute_Match",
                "Foreign_Key_Match",
                "Status",
            ]
        ),
        (
            "existing_views",
            EXISTING_VIEW_RESULTS,
            [
                "Run_ID",
                "View_Name",
                "Department",
                "Original_Records",
                "Candidate_Records",
                "SQL_Definition_Match",
                "Columns_Match",
                "Record_Count_Match",
                "Status",
            ]
        ),
        (
            "procurement_views",
            PROCUREMENT_VIEW_RESULTS,
            [
                "Run_ID",
                "View_Name",
                "Analytical_Key",
                "Expected_Records",
                "Actual_Records",
                "Columns",
                "Null_Keys",
                "Duplicate_Key_Groups",
                "SQL_Definition_SHA256",
                "Status",
            ]
        ),
        (
            "post_promotion",
            POST_PROMOTION_RESULTS,
            [
                "Run_ID",
                "Object_Type",
                "Object_Name",
                "Expected_Records",
                "Actual_Records",
                "Status",
            ]
        ),
        (
            "preservation",
            PRESERVATION_RESULTS,
            [
                "Run_ID",
                "Database",
                "Expected_Action",
                "SHA256_Before",
                "Expected_SHA256_After",
                "Actual_SHA256_After",
                "Unchanged",
                "Status",
            ]
        ),
        (
            "controls",
            CONTROLS,
            [
                "Run_ID",
                "Control",
                "Status",
                "Details",
            ]
        ),
        (
            "exceptions",
            EXCEPTIONS,
            [
                "Run_ID",
                "Severity",
                "Category",
                "Description",
                "Details",
            ]
        ),
    ]

    for key, rows, fields in reports:

        write_csv(
            RUN_ARCHIVE / OUTPUTS[key],
            rows,
            fields
        )

    if TECHNICAL_PASSED:

        status = (
            "PASSED - PROCUREMENT PRODUCTION PROMOTION COMPLETED"
        )

    elif ROLLBACK_SUCCESSFUL:

        status = (
            "FAILED - ORIGINAL PRODUCTION SUCCESSFULLY RESTORED"
        )

    elif PROMOTION_PERFORMED:

        status = (
            "FAILED - PRODUCTION RECOVERY REVIEW REQUIRED"
        )

    else:

        status = (
            "FAILED - PRODUCTION PROMOTION NOT PERFORMED"
        )

    elapsed = round(
        time.perf_counter() - START_TIME,
        2
    )

    production_hash = (
        sha256(PRODUCTION_DB)
        if PRODUCTION_DB.is_file()
        else None
    )

    summary = [
        "=" * 78,
        "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",
        "CONTROLLED PROCUREMENT PRODUCTION PROMOTION",
        "STAGE 4.7.4.3.2D",
        "=" * 78,
        f"Run ID: {RUN_ID}",
        f"Status: {status}",
        "",
        "PROMOTION METRICS",
        "-" * 78,
    ]

    for key, value in METRICS.items():

        summary.append(
            f"{key.replace('_', ' ')}: {value}"
        )

    summary.extend([
        "",
        "FINAL VALIDATION STATUS",
        "-" * 78,
        f"Validation Controls Assessed: {len(CONTROLS)}",
        f"Validation Controls Passed: {len(CONTROLS) - failed}",
        f"Validation Controls Failed: {failed}",
        f"Critical Exceptions: {critical}",
        f"Review Exceptions: {reviews}",
        f"Production Promotion Performed: {PROMOTION_PERFORMED}",
        f"Rollback Performed: {ROLLBACK_PERFORMED}",
        f"Rollback Successful: {ROLLBACK_SUCCESSFUL}",
        f"Technical Validation Passed: {TECHNICAL_PASSED}",
        f"Stage 4.7.4.3.2D Technically Completed: {TECHNICAL_PASSED}",
        f"Ready For Procurement Precision And Aggregation: "
        f"{TECHNICAL_PASSED}",
        "Business Metric Approval Completed: False",
        "Procurement KPIs Certified: 0",
        "Enterprise Reporting Currency Confirmed: False",
        "Financial Integration Approved: False",
        "",
        "DATABASE CHECKSUMS",
        "-" * 78,
        f"Original Production SHA256: "
        f"{HASHES_BEFORE.get('Production')}",
        f"Final Production SHA256: {production_hash}",
        f"Certified Procurement Development SHA256: "
        f"{HASHES_BEFORE.get('Procurement Development')}",
        "",
        f"Execution Time Seconds: {elapsed}",
        f"Production Backup: {PRODUCTION_BACKUP}",
        f"Promotion Candidate: {PROMOTION_CANDIDATE}",
        f"Run Archive: {RUN_ARCHIVE}",
        "=" * 78,
    ])

    summary_text = "\n".join(summary)

    (
        RUN_ARCHIVE / OUTPUTS["summary"]
    ).write_text(
        summary_text,
        encoding="utf-8"
    )

    report_hashes = {
        filename: sha256(
            RUN_ARCHIVE / filename
        )
        for key, filename in OUTPUTS.items()
        if key not in ("certificate", "log")
    }

    certificate = {
        "Project":
            "Enterprise Business Health Intelligence",

        "Stage":
            "4.7.4.3.2D",

        "Script":
            "26D_procurement_production_promotion.py",

        "Version":
            "1.0",

        "Run_ID":
            RUN_ID,

        "Previous_Traceability_Run_ID":
            EXPECTED_TRACEABILITY_RUN,

        "Previous_Independent_Validation_Run_ID":
            EXPECTED_INDEPENDENT_RUN,

        "Status":
            status,

        "Production_Database":
            str(PRODUCTION_DB),

        "Production_Backup":
            str(PRODUCTION_BACKUP),

        "Promotion_Candidate":
            str(PROMOTION_CANDIDATE),

        "Production_SHA256_Before":
            HASHES_BEFORE.get("Production"),

        "Production_SHA256_After":
            production_hash,

        "Certified_Procurement_Development_SHA256":
            HASHES_BEFORE.get(
                "Procurement Development"
            ),

        "Production_Promotion_Performed":
            PROMOTION_PERFORMED,

        "Production_Promotion_Successful":
            TECHNICAL_PASSED,

        "Rollback_Performed":
            ROLLBACK_PERFORMED,

        "Rollback_Successful":
            ROLLBACK_SUCCESSFUL,

        "Validation_Controls_Assessed":
            len(CONTROLS),

        "Validation_Controls_Passed":
            len(CONTROLS) - failed,

        "Validation_Controls_Failed":
            failed,

        "Critical_Exceptions":
            critical,

        "Review_Exceptions":
            reviews,

        "Technical_Validation_Passed":
            TECHNICAL_PASSED,

        "Stage_4_7_4_3_2D_Technically_Completed":
            TECHNICAL_PASSED,

        "Ready_For_Procurement_Precision_And_Aggregation":
            TECHNICAL_PASSED,

        "Production_Procurement_Views_Created":
            (
                EXPECTED_PROCUREMENT_VIEWS
                if TECHNICAL_PASSED
                else None
            ),

        "New_Foreign_Keys_Created":
            (
                0 if TECHNICAL_PASSED else None
            ),

        "Source_Data_Modifications":
            (
                0 if TECHNICAL_PASSED else None
            ),

        "Business_Metric_Approval_Completed":
            False,

        "Procurement_KPIs_Certified":
            0,

        "Enterprise_Reporting_Currency_Confirmed":
            False,

        "Financial_Integration_Approved":
            False,

        "Database_SHA256_Before":
            HASHES_BEFORE,

        "Database_SHA256_After":
            {
                name: sha256(path)
                for name, path in DATABASES.items()
                if path.is_file()
            },

        "Promotion_Metrics":
            METRICS,

        "Input_Evidence_SHA256":
            INPUT_HASHES,

        "Validation_Report_SHA256":
            report_hashes,

        "Evidence_Publication_Completed":
            False,

        "Completion_Date":
            datetime.now().isoformat(timespec="seconds"),
    }

    (
        RUN_ARCHIVE / OUTPUTS["certificate"]
    ).write_text(
        json.dumps(certificate, indent=4),
        encoding="utf-8"
    )

    print("\n" + summary_text)

    return certificate


# ============================================================
# 18. CONTROLLED EVIDENCE PUBLICATION
# ============================================================

def remove_partial_publication():

    while PUBLISHED_FILES:

        path = PUBLISHED_FILES.pop()

        path.unlink(missing_ok=True)


def publish_reports(certificate):

    global PUBLICATION_COMPLETED

    section("CONTROLLED EVIDENCE PUBLICATION")

    if not TECHNICAL_PASSED:

        log(
            "Failed execution evidence retained in run archive."
        )

        return

    for filename in OUTPUTS.values():

        if (VALIDATION_DIR / filename).exists():

            raise FileExistsError(
                f"Publication destination already exists: {filename}"
            )

    try:

        for key, filename in OUTPUTS.items():

            if key in ("certificate", "log"):
                continue

            source = RUN_ARCHIVE / filename

            destination = VALIDATION_DIR / filename

            with destination.open("xb") as file:

                PUBLISHED_FILES.append(destination)

                file.write(source.read_bytes())

            if sha256(source) != sha256(destination):

                raise RuntimeError(
                    f"Evidence publication checksum mismatch: "
                    f"{filename}"
                )

        certificate[
            "Evidence_Publication_Completed"
        ] = True

        certificate_text = json.dumps(
            certificate,
            indent=4
        )

        certificate_source = (
            RUN_ARCHIVE / OUTPUTS["certificate"]
        )

        certificate_source.write_text(
            certificate_text,
            encoding="utf-8"
        )

        log(
            "Promotion evidence verified. "
            "Publishing execution log and certificate."
        )

        log_source = RUN_ARCHIVE / OUTPUTS["log"]

        log_destination = (
            VALIDATION_DIR / OUTPUTS["log"]
        )

        with log_destination.open("xb") as file:

            PUBLISHED_FILES.append(log_destination)

            file.write(log_source.read_bytes())

        if sha256(log_source) != sha256(log_destination):

            raise RuntimeError(
                "Execution log publication checksum mismatch."
            )

        # Publish the successful certificate last.

        certificate_destination = (
            VALIDATION_DIR / OUTPUTS["certificate"]
        )

        with certificate_destination.open(
            "xb"
        ) as file:

            PUBLISHED_FILES.append(
                certificate_destination
            )

            file.write(
                certificate_source.read_bytes()
            )

        if (
            sha256(certificate_source)
            != sha256(certificate_destination)
        ):

            raise RuntimeError(
                "Certificate publication checksum mismatch."
            )

        PUBLICATION_COMPLETED = True

    except Exception:

        remove_partial_publication()

        certificate[
            "Evidence_Publication_Completed"
        ] = False

        (
            RUN_ARCHIVE / OUTPUTS["certificate"]
        ).write_text(
            json.dumps(certificate, indent=4),
            encoding="utf-8"
        )

        raise


# ============================================================
# 19. MAIN EXECUTION
# ============================================================

def main():

    global TECHNICAL_PASSED

    section(
        "CONTROLLED PROCUREMENT PRODUCTION PROMOTION"
    )

    log(f"Run ID: {RUN_ID}")

    log(f"Project directory: {ROOT}")

    try:

        validate_prerequisites()

        verify_certifications()

        original, candidate = (
            prepare_backup_and_candidate()
        )

        reconcile_source_tables(
            original,
            candidate
        )

        validate_existing_views(
            original,
            candidate
        )

        validate_procurement_views(
            candidate
        )

        validate_promotion_gate()

        promote_production()

        post_promotion_validation()

        validate_preservation()

        document_governance()

        TECHNICAL_PASSED = (
            PROMOTION_PERFORMED
            and not ROLLBACK_PERFORMED
            and all(
                row["Status"] == "PASS"
                for row in CONTROLS
            )
        )

        if not TECHNICAL_PASSED:

            raise RuntimeError(
                "Final technical promotion requirements not met."
            )

        certificate = generate_reports()

        publish_reports(certificate)

        if not PUBLICATION_COMPLETED:

            raise RuntimeError(
                "Successful promotion evidence was not published."
            )

        print("\n" + "=" * 78)

        print(
            "PROCUREMENT PRODUCTION PROMOTION "
            "SUCCESSFULLY COMPLETED"
        )

        print("=" * 78)

        print(
            "Evidence Publication Completed:",
            PUBLICATION_COMPLETED
        )

        print(
            "Production Analytical Views:",
            EXPECTED_PRODUCTION_VIEWS_AFTER
        )

        print(
            "Ready For Script 27:",
            TECHNICAL_PASSED
        )

        print("=" * 78)

        return 0

    except Exception as error:

        TECHNICAL_PASSED = False

        control(
            "Production promotion execution completed",
            False,
            str(error)
        )

        log(traceback.format_exc())

        close_connections()

        try:

            remove_partial_publication()

        except Exception as cleanup_error:

            control(
                "Partial publication cleanup",
                False,
                str(cleanup_error)
            )

        if PROMOTION_PERFORMED:

            rollback_production()

        elif "Production" in HASHES_BEFORE:

            control(
                "Original production unchanged after failed execution",
                PRODUCTION_DB.is_file()
                and sha256(PRODUCTION_DB)
                == HASHES_BEFORE["Production"]
            )

        try:

            generate_reports()

        except Exception as report_error:

            log(
                f"Failure report generation error: {report_error}"
            )

            log(traceback.format_exc())

        print("\n" + "=" * 78)

        print("PRODUCTION PROMOTION FAILED")

        print("=" * 78)

        print(
            "Production Promotion Performed:",
            PROMOTION_PERFORMED
        )

        print(
            "Rollback Performed:",
            ROLLBACK_PERFORMED
        )

        print(
            "Rollback Successful:",
            ROLLBACK_SUCCESSFUL
        )

        print(
            "Evidence Archive:",
            RUN_ARCHIVE
        )

        print("=" * 78)

        return 1

    finally:

        close_connections()

        # The original production backup and certified candidate
        # are deliberately retained in the run archive.

        # Preserve staging or rollback files after failures
        # for recovery and investigation.

        if TECHNICAL_PASSED:

            STAGING_DB.unlink(missing_ok=True)

            ROLLBACK_DB.unlink(missing_ok=True)

        # Retain the lock if automatic recovery failed.

        if not (
            PROMOTION_PERFORMED
            and not TECHNICAL_PASSED
            and not ROLLBACK_SUCCESSFUL
        ):

            release_lock()

        else:

            print(
                "Promotion lock retained pending recovery review."
            )


if __name__ == "__main__":

    raise SystemExit(main())