"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
================================================================
Stage 4.7.3.3.2D
Controlled Sales SQL View Promotion

Script: 19D_sales_view_promotion.py
Version: 1.0

Purpose:
    Promote the independently validated sales development
    database into production using a controlled, checksum-
    verified replacement procedure.

Safety:
    - Explicit user authorisation required.
    - Verified production backup required.
    - Temporary candidate database validated before promotion.
    - Automatic recovery attempted if post-promotion checks fail.
    - Development databases remain unchanged.

Dependencies:
    Python standard library only.
================================================================
"""

import csv
import hashlib
import json
import os
import shutil
import sqlite3
import traceback

from pathlib import Path
from datetime import datetime
from decimal import Decimal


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

PRODUCTION = DATABASE / "enterprise_business_health.db"

DEVELOPMENT = (
    DATABASE / "Development"
    / "enterprise_business_health_sales_dev.db"
)

FINANCIAL_DEVELOPMENT = (
    DATABASE / "Development"
    / "enterprise_business_health_dev.db"
)

READINESS_CERTIFICATE = (
    VALIDATION / "223_sales_promotion_readiness.json"
)

VALIDATION_SUMMARY = (
    VALIDATION / "222_sales_independent_validation_summary.txt"
)

VIEW_DIR = (
    SQL_ROOT / "Views"
    / "02_Sales_Customer_Management"
)

BACKUPS.mkdir(parents=True, exist_ok=True)
VALIDATION.mkdir(parents=True, exist_ok=True)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
START_TIME = datetime.now()

BACKUP = (
    BACKUPS
    / f"before_sales_promotion_{RUN_ID}.db"
)

CANDIDATE = (
    DATABASE
    / f"sales_promotion_candidate_{RUN_ID}.db"
)

RECOVERY = (
    DATABASE
    / f"sales_recovery_candidate_{RUN_ID}.db"
)

FAILED_DATABASE = (
    BACKUPS
    / f"failed_sales_promotion_{RUN_ID}.db"
)


# ==============================================================
# 2. CERTIFIED DATABASE BASELINES
# ==============================================================

EXPECTED_PRODUCTION_HASH = (
    "794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0"
)

EXPECTED_DEVELOPMENT_HASH = (
    "A5E569601036852E665055562091165D84D2B1209F49572C193BE2F50CB64264"
)

EXPECTED_VALIDATION_RUN = "20261210_183149_013260"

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
        VALIDATION / "225_sales_promotion_controls.csv",

    "tables":
        VALIDATION / "226_sales_promotion_table_reconciliation.csv",

    "views":
        VALIDATION / "227_sales_promotion_view_reconciliation.csv",

    "exceptions":
        VALIDATION / "228_sales_promotion_exceptions.csv",

    "summary":
        VALIDATION / "229_sales_promotion_summary.txt",

    "certificate":
        VALIDATION / "230_sales_production_certificate.json",

    "log":
        VALIDATION / "231_sales_promotion_execution.log"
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
replacement_performed = False
promotion_passed = False
recovery_attempted = False
recovery_passed = False

production_hash_before = None
production_hash_after = None
development_hash_before = None
development_hash_after = None
financial_hash_before = None
financial_hash_after = None

evidence_hashes = {}
production_baseline = None
development_baseline = None
final_snapshot = None


# ==============================================================
# 4. SUPPORT FUNCTIONS
# ==============================================================

def log(message):
    line = (
        f"[{datetime.now():%Y-%m-%d %H:%M:%S}] "
        f"{message}"
    )

    print(line, flush=True)

    with OUTPUTS["log"].open(
        "a", encoding="utf-8"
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

    log(f"{priority.upper()}: {area}: {message}")


def check(name, expected, actual):
    passed = expected == actual

    add_report(
        "controls",
        Validation_Control=name,
        Expected_Result=str(expected),
        Actual_Result=str(actual),
        Passed=passed
    )

    if passed:
        log(f"PASS: {name}")
    else:
        raise RuntimeError(
            f"{name}: expected {expected}; "
            f"received {actual}"
        )

    return passed


def sha256_file(path):
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for block in iter(
            lambda: file.read(8 * 1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def sidecars(path):
    return [
        str(Path(str(path) + suffix))
        for suffix in ("-journal", "-wal", "-shm")
        if Path(str(path) + suffix).exists()
    ]


def qi(value):
    return '"' + str(value).replace('"', '""') + '"'


def write_text(path, content):
    temporary = path.with_suffix(path.suffix + ".tmp")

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

    temporary = path.with_suffix(path.suffix + ".tmp")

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


def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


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

    actual_hash = sha256_file(destination)

    check(
        f"{destination.name}: copied checksum",
        expected_hash,
        actual_hash
    )

    return actual_hash


def open_read_only(path):
    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=120
    )

    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 120000")

    return connection


def scalar(connection, sql):
    return connection.execute(sql).fetchone()[0]


def database_snapshot(path, expected_views, label):

    log(f"Inspecting {label}: {path.name}")

    check(
        f"{label}: database exists",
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
            scalar(connection, "PRAGMA query_only")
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

        violations = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        check(
            f"{label}: foreign-key violations",
            0,
            len(violations)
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
            f"{label}: audit table inventory",
            EXPECTED_AUDIT_TABLES,
            audit_tables
        )

        table_counts = {}
        attribute_count = 0
        primary_key_count = 0
        foreign_key_count = 0

        for table in tables:

            count = scalar(
                connection,
                f"SELECT COUNT(*) FROM {qi(table)}"
            )

            table_counts[table] = count

            if table in business_tables:

                attributes = connection.execute(
                    f"PRAGMA table_info({qi(table)})"
                ).fetchall()

                keys = [
                    row
                    for row in attributes
                    if row[5] > 0
                ]

                foreign_keys = connection.execute(
                    f"PRAGMA foreign_key_list({qi(table)})"
                ).fetchall()

                attribute_count += len(attributes)
                primary_key_count += len(keys)
                foreign_key_count += len({
                    row[0] for row in foreign_keys
                })

        business_records = sum(
            table_counts[table]
            for table in business_tables
        )

        check(
            f"{label}: enterprise business records",
            2270230,
            business_records
        )

        check(
            f"{label}: business attributes",
            922,
            attribute_count
        )

        check(
            f"{label}: primary keys",
            82,
            primary_key_count
        )

        check(
            f"{label}: foreign keys",
            98,
            foreign_key_count
        )

        schema = [
            tuple(row)
            for row in connection.execute("""
                SELECT type, name, tbl_name, sql
                FROM sqlite_master
                WHERE type IN ('table', 'index', 'trigger')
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
            f"{label}: analytical view inventory",
            set(expected_views),
            set(view_definitions)
        )

        view_counts = {}

        for view, expected_count in expected_views.items():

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
            f"{label}: certified ledger totals",
            (
                815921,
                73194990831,
                73194990831
            ),
            ledger_totals
        )

        check(
            f"{label}: balanced ledger",
            ledger_totals[1],
            ledger_totals[2]
        )

        fulfilment_counts = {}

        if "vw_sales_order_fulfilment" in view_definitions:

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
                f"{label}: fulfilment classification",
                {
                    "Fully shipped": 21638,
                    "Partially shipped": 179,
                    "No observed shipment": 452
                },
                fulfilment_counts
            )

        sales_view_records = sum(
            count
            for view, count in view_counts.items()
            if view in EXPECTED_SALES_VIEWS
        )

        if "vw_sales_customer" in view_definitions:

            check(
                f"{label}: total sales view records",
                192157,
                sales_view_records
            )

        check(
            f"{label}: database modification count",
            0,
            connection.total_changes
        )

        return {
            "Table_Counts": table_counts,
            "Business_Tables": business_tables,
            "Business_Records": business_records,
            "Business_Attributes": attribute_count,
            "Primary_Keys": primary_key_count,
            "Foreign_Keys": foreign_key_count,
            "Physical_Schema": schema,
            "View_Definitions": view_definitions,
            "View_Counts": view_counts,
            "Ledger_Totals": ledger_totals,
            "Fulfilment_Counts": fulfilment_counts,
            "Sales_View_Records": sales_view_records
        }

    finally:
        connection.close()


def compare_snapshots(
    original,
    target,
    label,
    compare_all_views=False
):

    check(
        f"{label}: physical schema preserved",
        original["Physical_Schema"],
        target["Physical_Schema"]
    )

    check(
        f"{label}: table inventory preserved",
        set(original["Table_Counts"]),
        set(target["Table_Counts"])
    )

    for table, expected_count in (
        original["Table_Counts"].items()
    ):

        actual_count = target["Table_Counts"][table]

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
            Record_Difference=actual_count - expected_count,
            Passed=True
        )

    check(
        f"{label}: ledger totals preserved",
        original["Ledger_Totals"],
        target["Ledger_Totals"]
    )

    views_to_compare = (
        original["View_Definitions"]
        if compare_all_views
        else EXPECTED_FINANCIAL_VIEWS
    )

    for view in views_to_compare:

        check(
            f"{label}: {view} definition preserved",
            original["View_Definitions"][view],
            target["View_Definitions"][view]
        )

        check(
            f"{label}: {view} records preserved",
            original["View_Counts"][view],
            target["View_Counts"][view]
        )


def verify_evidence():
    for path, expected_hash in evidence_hashes.items():

        check(
            f"Evidence unchanged: {path.name}",
            expected_hash,
            sha256_file(path)
        )


def verify_protected_databases():

    check(
        "Production baseline unchanged",
        EXPECTED_PRODUCTION_HASH,
        sha256_file(PRODUCTION)
    )

    check(
        "Sales development baseline unchanged",
        EXPECTED_DEVELOPMENT_HASH,
        sha256_file(DEVELOPMENT)
    )

    check(
        "Previous financial development unchanged",
        financial_hash_before,
        sha256_file(FINANCIAL_DEVELOPMENT)
    )

    for path in (
        PRODUCTION,
        DEVELOPMENT,
        FINANCIAL_DEVELOPMENT
    ):

        check(
            f"{path.name}: sidecars absent",
            [],
            sidecars(path)
        )


# ==============================================================
# 5. MAIN PROMOTION PROCEDURE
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
            "Ready_For_Sales_Precision_Validation": False,
            "Status": "IN PROGRESS"
        }, indent=4)
    )

    log("=" * 76)
    log("CONTROLLED SALES SQL VIEW PROMOTION")
    log(f"Run ID: {RUN_ID}")
    log("=" * 76)


    # ==========================================================
    # 6. PREREQUISITE VALIDATION
    # ==========================================================

    phase = "Prerequisite validation"

    required_files = [
        PRODUCTION,
        DEVELOPMENT,
        FINANCIAL_DEVELOPMENT,
        READINESS_CERTIFICATE,
        VALIDATION_SUMMARY
    ]

    for path in required_files:

        check(
            f"Required file: {path.name}",
            True,
            path.is_file()
        )

    check(
        "Distinct protected database paths",
        3,
        len({
            PRODUCTION.resolve(),
            DEVELOPMENT.resolve(),
            FINANCIAL_DEVELOPMENT.resolve()
        })
    )

    for path in (
        PRODUCTION,
        DEVELOPMENT,
        FINANCIAL_DEVELOPMENT
    ):

        check(
            f"{path.name}: transaction sidecars absent",
            [],
            sidecars(path)
        )

    certificate = read_json(
        READINESS_CERTIFICATE
    )

    required_certificate_values = {
        "Run_ID": EXPECTED_VALIDATION_RUN,

        "Previous_Development_Run_ID":
            "20261210_180456_178447",

        "Production_SHA256":
            EXPECTED_PRODUCTION_HASH,

        "Sales_Development_SHA256":
            EXPECTED_DEVELOPMENT_HASH,

        "Sales_Views_Validated": 20,
        "Financial_Views_Preserved": 8,

        "Enterprise_Business_Records_Compared":
            2270230,

        "Monetary_Reconciliations": 42,
        "Direct_Monetary_Fields_Validated": 31,
        "Independent_Measure_Comparisons": 486739,
        "Independent_Measure_Failures": 0,
        "Validation_Controls_Assessed": 986,
        "Validation_Controls_Passed": 986,
        "Validation_Controls_Failed": 0,
        "Critical_Exceptions": 0,
        "Review_Exceptions": 25,
        "Production_Unchanged": True,
        "Sales_Development_Unchanged": True,
        "Independent_Validation_Passed": True,
        "Ready_For_Controlled_Production_Promotion": True,
        "Production_Promotion_Authorised": False,
        "Production_Promotion_Performed": False,
        "Business_Metric_Approval_Completed": False,
        "Sales_KPIs_Certified": 0,
        "Enterprise_Reporting_Currency_Confirmed": False
    }

    for field, expected in (
        required_certificate_values.items()
    ):

        check(
            f"Script 19C certificate: {field}",
            expected,
            certificate.get(field)
        )

    summary_lines = set(
        VALIDATION_SUMMARY.read_text(
            encoding="utf-8-sig"
        ).splitlines()
    )

    required_summary_lines = [
        f"Run ID: {EXPECTED_VALIDATION_RUN}",
        "Validation controls assessed: 986",
        "Validation controls passed: 986",
        "Validation controls failed: 0",
        "Critical exceptions: 0",
        "Review exceptions: 25",
        "Independent sales SQL validation passed: True",
        "Ready for controlled production promotion: True",
        "Production promotion performed: False",
        "Production promotion authorised: False"
    ]

    for line in required_summary_lines:

        check(
            f"Script 19C summary: {line}",
            True,
            line in summary_lines
        )

    evidence_hashes[READINESS_CERTIFICATE] = (
        sha256_file(READINESS_CERTIFICATE)
    )

    evidence_hashes[VALIDATION_SUMMARY] = (
        sha256_file(VALIDATION_SUMMARY)
    )


    # ==========================================================
    # 7. VALIDATION EVIDENCE CHECKSUMS
    # ==========================================================

    phase = "Validation evidence verification"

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

    report_hashes = certificate[
        "Validation_Report_SHA256"
    ]

    check(
        "Independent validation report inventory",
        expected_reports,
        set(report_hashes)
    )

    for filename, expected_hash in report_hashes.items():

        path = VALIDATION / filename

        check(
            f"Validation report exists: {filename}",
            True,
            path.is_file()
        )

        actual_hash = sha256_file(path)

        check(
            f"Validation report checksum: {filename}",
            expected_hash,
            actual_hash
        )

        evidence_hashes[path] = actual_hash

    previous_evidence = certificate[
        "Previous_Evidence_SHA256"
    ]

    sql_evidence_count = 0

    for filename, expected_hash in (
        previous_evidence.items()
    ):

        if Path(filename).name != filename:
            raise RuntimeError(
                f"Unexpected evidence filename: {filename}"
            )

        if filename.lower().endswith(".sql"):

            path = VIEW_DIR / filename
            sql_evidence_count += 1

        else:

            path = VALIDATION / filename

        check(
            f"Previous evidence exists: {filename}",
            True,
            path.is_file()
        )

        actual_hash = sha256_file(path)

        check(
            f"Previous evidence checksum: {filename}",
            expected_hash,
            actual_hash
        )

        evidence_hashes[path] = actual_hash

    check(
        "Certified sales SQL source files",
        20,
        sql_evidence_count
    )


    # ==========================================================
    # 8. DATABASE BASELINE VERIFICATION
    # ==========================================================

    phase = "Database baseline verification"

    production_hash_before = sha256_file(
        PRODUCTION
    )

    development_hash_before = sha256_file(
        DEVELOPMENT
    )

    financial_hash_before = sha256_file(
        FINANCIAL_DEVELOPMENT
    )

    check(
        "Certified production checksum",
        EXPECTED_PRODUCTION_HASH,
        production_hash_before
    )

    check(
        "Certified sales development checksum",
        EXPECTED_DEVELOPMENT_HASH,
        development_hash_before
    )

    check(
        "Certified previous financial development checksum",
        certificate[
            "Previous_Financial_Development_SHA256"
        ],
        financial_hash_before
    )

    production_baseline = database_snapshot(
        PRODUCTION,
        EXPECTED_FINANCIAL_VIEWS,
        "Original production"
    )

    development_baseline = database_snapshot(
        DEVELOPMENT,
        EXPECTED_ALL_VIEWS,
        "Certified sales development"
    )

    compare_snapshots(
        production_baseline,
        development_baseline,
        "Production-to-development preservation"
    )


    # ==========================================================
    # 9. AVAILABLE STORAGE VALIDATION
    # ==========================================================

    phase = "Storage capacity assessment"

    production_size = PRODUCTION.stat().st_size
    development_size = DEVELOPMENT.stat().st_size

    required_space = (
        production_size * 2
        + development_size * 2
        + 100 * 1024 * 1024
    )

    free_space = shutil.disk_usage(
        DATABASE
    ).free

    check(
        "Sufficient storage for promotion and recovery",
        True,
        free_space >= required_space
    )

    log(
        f"Available disk space: "
        f"{free_space / 1024**3:.2f} GB"
    )


    # ==========================================================
    # 10. CREATE VERIFIED PRODUCTION BACKUP
    # ==========================================================

    phase = "Protected production backup"

    verify_protected_databases()

    verified_copy(
        PRODUCTION,
        BACKUP,
        EXPECTED_PRODUCTION_HASH
    )

    backup_snapshot = database_snapshot(
        BACKUP,
        EXPECTED_FINANCIAL_VIEWS,
        "Production backup"
    )

    compare_snapshots(
        production_baseline,
        backup_snapshot,
        "Production backup reconciliation",
        compare_all_views=True
    )

    check(
        "Production backup final checksum",
        EXPECTED_PRODUCTION_HASH,
        sha256_file(BACKUP)
    )

    backup_verified = True

    log(f"Verified production backup: {BACKUP}")


    # ==========================================================
    # 11. PREPARE PROMOTION CANDIDATE
    # ==========================================================

    phase = "Promotion candidate preparation"

    verified_copy(
        DEVELOPMENT,
        CANDIDATE,
        EXPECTED_DEVELOPMENT_HASH
    )

    candidate_snapshot = database_snapshot(
        CANDIDATE,
        EXPECTED_ALL_VIEWS,
        "Promotion candidate"
    )

    compare_snapshots(
        development_baseline,
        candidate_snapshot,
        "Development-to-candidate reconciliation",
        compare_all_views=True
    )

    check(
        "Promotion candidate checksum",
        EXPECTED_DEVELOPMENT_HASH,
        sha256_file(CANDIDATE)
    )

    candidate_verified = True


    # ==========================================================
    # 12. EXPLICIT USER AUTHORISATION
    # ==========================================================

    phase = "User promotion authorisation"

    print("\n" + "=" * 76)
    print("PRODUCTION PROMOTION AUTHORISATION")
    print("=" * 76)

    print(f"Production database: {PRODUCTION}")
    print(f"Verified backup: {BACKUP}")
    print(f"Verified candidate: {CANDIDATE}")

    print("\nCurrent production:")
    print("    Financial views: 8")
    print("    Sales views: 0")

    print("\nAfter promotion:")
    print("    Financial views: 8")
    print("    Sales views: 20")
    print("    Total analytical views: 28")
    print("    Business tables: 82")
    print("    Business records: 2,270,230")

    print("\nClose DB Browser for SQLite and ensure")
    print("all database applications are closed.")
    print("Do not reopen them until execution finishes.")

    print("\nType PROMOTE to authorise replacement.")
    print("Any other response cancels the operation.")

    response = input(
        "\nAuthorisation: "
    ).strip()

    if response != "PROMOTE":

        cancelled = True

        log(
            "Promotion cancelled by user. "
            "Production has not been replaced."
        )

    else:

        authorised = True

        log("Explicit promotion authorisation received.")


    # ==========================================================
    # 13. CONTROLLED PRODUCTION REPLACEMENT
    # ==========================================================

    if authorised:

        phase = "Final pre-promotion safety checks"

        check(
            "Verified production backup available",
            True,
            backup_verified
        )

        check(
            "Verified promotion candidate available",
            True,
            candidate_verified
        )

        verify_protected_databases()
        verify_evidence()

        check(
            "Backup checksum immediately before promotion",
            EXPECTED_PRODUCTION_HASH,
            sha256_file(BACKUP)
        )

        check(
            "Candidate checksum immediately before promotion",
            EXPECTED_DEVELOPMENT_HASH,
            sha256_file(CANDIDATE)
        )

        check(
            "Candidate transaction sidecars absent",
            [],
            sidecars(CANDIDATE)
        )

        phase = "Controlled production replacement"

        log(
            "Replacing production with the certified "
            "promotion candidate."
        )

        # Candidate and production are in the same directory.
        # Do not delete production before replacement.
        # os.replace performs a single filesystem replacement.

        os.replace(
            CANDIDATE,
            PRODUCTION
        )

        replacement_performed = True

        log("Production replacement completed.")


        # ======================================================
        # 14. POST-PROMOTION VALIDATION
        # ======================================================

        phase = "Post-promotion validation"

        production_hash_after = sha256_file(
            PRODUCTION
        )

        check(
            "Promoted production checksum",
            EXPECTED_DEVELOPMENT_HASH,
            production_hash_after
        )

        final_snapshot = database_snapshot(
            PRODUCTION,
            EXPECTED_ALL_VIEWS,
            "Promoted production"
        )

        compare_snapshots(
            development_baseline,
            final_snapshot,
            "Certified development-to-production reconciliation",
            compare_all_views=True
        )

        check(
            "Promoted financial views",
            8,
            sum(
                view in EXPECTED_FINANCIAL_VIEWS
                for view in final_snapshot["View_Counts"]
            )
        )

        check(
            "Promoted sales views",
            20,
            sum(
                view in EXPECTED_SALES_VIEWS
                for view in final_snapshot["View_Counts"]
            )
        )

        check(
            "Promoted total analytical views",
            28,
            len(final_snapshot["View_Counts"])
        )

        development_hash_after = sha256_file(
            DEVELOPMENT
        )

        financial_hash_after = sha256_file(
            FINANCIAL_DEVELOPMENT
        )

        check(
            "Sales development database preserved",
            development_hash_before,
            development_hash_after
        )

        check(
            "Previous financial development preserved",
            financial_hash_before,
            financial_hash_after
        )

        check(
            "Production backup preserved",
            EXPECTED_PRODUCTION_HASH,
            sha256_file(BACKUP)
        )

        verify_evidence()

        for path in (
            PRODUCTION,
            DEVELOPMENT,
            FINANCIAL_DEVELOPMENT,
            BACKUP
        ):

            check(
                f"{path.name}: final sidecars absent",
                [],
                sidecars(path)
            )

        check(
            "Final promoted production checksum",
            EXPECTED_DEVELOPMENT_HASH,
            sha256_file(PRODUCTION)
        )

        check(
            "Failed promotion controls",
            0,
            sum(
                not row["Passed"]
                for row in reports["controls"]
            )
        )

        promotion_passed = True

        log(
            "All post-promotion validation controls passed."
        )


# ==============================================================
# 15. ERROR HANDLING AND AUTOMATIC RECOVERY
# ==============================================================

except BaseException as error:

    promotion_passed = False

    issue(
        "Critical",
        "Promotion execution",
        f"{type(error).__name__}: {error}"
    )

    log(traceback.format_exc())

    if replacement_performed:

        phase = "Automatic production recovery"
        recovery_attempted = True

        try:

            log(
                "Post-promotion failure detected. "
                "Attempting production recovery."
            )

            check(
                "Recovery backup verified",
                True,
                backup_verified
            )

            check(
                "Recovery backup checksum",
                EXPECTED_PRODUCTION_HASH,
                sha256_file(BACKUP)
            )

            check(
                "Recovery production sidecars absent",
                [],
                sidecars(PRODUCTION)
            )

            # Preserve the failed promoted database.

            if PRODUCTION.is_file():

                failed_hash = sha256_file(
                    PRODUCTION
                )

                verified_copy(
                    PRODUCTION,
                    FAILED_DATABASE,
                    failed_hash
                )

            verified_copy(
                BACKUP,
                RECOVERY,
                EXPECTED_PRODUCTION_HASH
            )

            recovery_snapshot = database_snapshot(
                RECOVERY,
                EXPECTED_FINANCIAL_VIEWS,
                "Recovery candidate"
            )

            compare_snapshots(
                production_baseline,
                recovery_snapshot,
                "Recovery candidate reconciliation",
                compare_all_views=True
            )

            os.replace(
                RECOVERY,
                PRODUCTION
            )

            check(
                "Restored production checksum",
                EXPECTED_PRODUCTION_HASH,
                sha256_file(PRODUCTION)
            )

            restored_snapshot = database_snapshot(
                PRODUCTION,
                EXPECTED_FINANCIAL_VIEWS,
                "Restored production"
            )

            compare_snapshots(
                production_baseline,
                restored_snapshot,
                "Restored production reconciliation",
                compare_all_views=True
            )

            recovery_passed = True

            log(
                "Original production database "
                "successfully restored."
            )

        except BaseException as recovery_error:

            recovery_passed = False

            issue(
                "Critical",
                "Automatic recovery",
                str(recovery_error)
            )

            log(traceback.format_exc())

            log(
                "AUTOMATIC RECOVERY FAILED. "
                "Do not open or modify the production database."
            )

            log(f"Retain the verified backup: {BACKUP}")


# ==============================================================
# 16. FINAL PROTECTED DATABASE ASSESSMENT
# ==============================================================

phase = "Final protected database assessment"

try:

    if PRODUCTION.is_file():
        production_hash_after = sha256_file(
            PRODUCTION
        )

    if DEVELOPMENT.is_file():
        development_hash_after = sha256_file(
            DEVELOPMENT
        )

    if FINANCIAL_DEVELOPMENT.is_file():
        financial_hash_after = sha256_file(
            FINANCIAL_DEVELOPMENT
        )

except Exception as error:

    promotion_passed = False

    issue(
        "Critical",
        "Final database assessment",
        str(error)
    )

development_preserved = (
    development_hash_before is not None
    and development_hash_before
    == development_hash_after
    == EXPECTED_DEVELOPMENT_HASH
)

financial_preserved = (
    financial_hash_before is not None
    and financial_hash_before == financial_hash_after
)

original_production_preserved = (
    production_hash_after
    == EXPECTED_PRODUCTION_HASH
)

promoted_production_verified = (
    production_hash_after
    == EXPECTED_DEVELOPMENT_HASH
)

if promotion_passed:

    promotion_passed = (
        authorised
        and backup_verified
        and candidate_verified
        and replacement_performed
        and development_preserved
        and financial_preserved
        and promoted_production_verified
        and not recovery_attempted
    )


# ==============================================================
# 17. OUTSTANDING BUSINESS REVIEW REQUIREMENTS
# ==============================================================

phase = "Business review requirements"

if promotion_passed:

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

            if row["Priority"] == "Review":

                issue(
                    "Review",
                    row["Area"],
                    "Carried forward from Script 19C: "
                    + row["Issue"]
                )

    issue(
        "Review",
        "Production technical certification",
        "Production promotion establishes technical "
        "readiness, not final business KPI approval."
    )

    issue(
        "Review",
        "Precision and aggregation",
        "Formal sales calculation standards and "
        "downstream analytical compatibility must "
        "be assessed in Script 20."
    )


# ==============================================================
# 18. FINAL CERTIFICATION STATUS
# ==============================================================

passed_controls = sum(
    row["Passed"]
    for row in reports["controls"]
)

failed_controls = (
    len(reports["controls"]) - passed_controls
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
    passed_controls / len(reports["controls"]) * 100
    if reports["controls"]
    else 0
)

promotion_passed = (
    promotion_passed
    and failed_controls == 0
    and critical_exceptions == 0
)

elapsed = (
    datetime.now() - START_TIME
).total_seconds()

if promotion_passed:
    status = "PASSED - SALES PRODUCTION PROMOTION"

elif cancelled:
    status = "CANCELLED - NO PRODUCTION PROMOTION"

elif recovery_passed:
    status = "FAILED - ORIGINAL PRODUCTION RESTORED"

elif replacement_performed:
    status = "FAILED - PRODUCTION REQUIRES REVIEW"

else:
    status = "FAILED - PROMOTION NOT COMPLETED"


# ==============================================================
# 19. EXECUTIVE PROMOTION SUMMARY
# ==============================================================

summary = [
    "=" * 76,
    "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",
    "CONTROLLED SALES SQL VIEW PROMOTION",
    "STAGE 4.7.3.3.2D",
    "=" * 76,

    f"Run ID: {RUN_ID}",
    f"Independent validation run: {EXPECTED_VALIDATION_RUN}",
    f"Status: {status}",

    "",
    "DATABASE PROTECTION",
    "-" * 76,

    f"Production checksum before: {production_hash_before}",
    f"Production checksum after: {production_hash_after}",

    f"Sales development checksum before: "
    f"{development_hash_before}",

    f"Sales development checksum after: "
    f"{development_hash_after}",

    f"Sales development database unchanged: "
    f"{development_preserved}",

    f"Previous financial development unchanged: "
    f"{financial_preserved}",

    "",
    "BACKUP AND PROMOTION",
    "-" * 76,

    f"Production backup: {BACKUP}",
    f"Production backup verified: {backup_verified}",
    f"Promotion candidate verified: {candidate_verified}",
    f"Explicit user authorisation received: {authorised}",
    f"Production replacement performed: {replacement_performed}",
    f"Promotion cancelled: {cancelled}",

    "",
    "POST-PROMOTION DATABASE INVENTORY",
    "-" * 76,

    f"Business tables: "
    f"{len(final_snapshot['Business_Tables']) if final_snapshot else 0}",

    f"Business records: "
    f"{final_snapshot['Business_Records'] if final_snapshot else 0:,}",

    f"Business attributes: "
    f"{final_snapshot['Business_Attributes'] if final_snapshot else 0}",

    f"Primary keys: "
    f"{final_snapshot['Primary_Keys'] if final_snapshot else 0}",

    f"Foreign keys: "
    f"{final_snapshot['Foreign_Keys'] if final_snapshot else 0}",

    f"Financial analytical views: "
    f"{8 if final_snapshot else 0}",

    f"Sales analytical views: "
    f"{20 if final_snapshot else 0}",

    f"Total analytical views: "
    f"{len(final_snapshot['View_Counts']) if final_snapshot else 0}",

    f"Sales analytical view records: "
    f"{final_snapshot['Sales_View_Records'] if final_snapshot else 0:,}",

    "",
    "FINANCIAL PRESERVATION",
    "-" * 76
]

if final_snapshot:

    ledger = final_snapshot["Ledger_Totals"]

    summary.extend([
        f"General ledger records: {ledger[0]:,}",

        f"Total debit: "
        f"{Decimal(ledger[1]) / Decimal(100):,.2f}",

        f"Total credit: "
        f"{Decimal(ledger[2]) / Decimal(100):,.2f}",

        f"Ledger difference: "
        f"{Decimal(ledger[1] - ledger[2]) / Decimal(100):,.2f}"
    ])

summary.extend([
    "",
    "RECOVERY STATUS",
    "-" * 76,

    f"Automatic recovery attempted: {recovery_attempted}",
    f"Automatic recovery passed: {recovery_passed}",

    f"Original production checksum present: "
    f"{original_production_preserved}",

    f"Promoted production checksum verified: "
    f"{promoted_production_verified}",

    "",
    "=" * 76,
    "FINAL PRODUCTION PROMOTION STATUS",
    "=" * 76,

    f"Validation controls assessed: {len(reports['controls'])}",
    f"Validation controls passed: {passed_controls}",
    f"Validation controls failed: {failed_controls}",
    f"Validation success rate: {success_rate:.2f}%",

    f"Critical exceptions: {critical_exceptions}",
    f"Review exceptions: {review_exceptions}",

    f"Sales production promotion passed: {promotion_passed}",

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
# 20. PUBLISH REPORTS AND PRODUCTION CERTIFICATE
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

    production_certificate = {

        "Project":
            "Enterprise Business Health Intelligence",

        "Stage": "4.7.3.3.2D",

        "Script": "19D_sales_view_promotion.py",

        "Version": "1.0",

        "Run_ID": RUN_ID,

        "Independent_Validation_Run_ID":
            EXPECTED_VALIDATION_RUN,

        "Status": status,

        "Production_Database":
            str(PRODUCTION),

        "Sales_Development_Database":
            str(DEVELOPMENT),

        "Production_Backup":
            str(BACKUP),

        "Production_SHA256_Before":
            production_hash_before,

        "Production_SHA256_After":
            production_hash_after,

        "Sales_Development_SHA256":
            development_hash_after,

        "Previous_Financial_Development_SHA256":
            financial_hash_after,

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
            development_preserved,

        "Previous_Financial_Development_Unchanged":
            financial_preserved,

        "Automatic_Recovery_Attempted":
            recovery_attempted,

        "Automatic_Recovery_Passed":
            recovery_passed,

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

        "Promotion_Report_SHA256": {
            OUTPUTS[key].name:
                sha256_file(OUTPUTS[key])
            for key in reports
        },

        "Completion_Date":
            datetime.now().isoformat()
    }

    # Publish the production certificate last.

    write_text(
        OUTPUTS["certificate"],
        json.dumps(
            production_certificate,
            indent=4,
            default=str
        )
    )

    print("\n" + summary_text, flush=True)

    log(f"Final promotion status: {status}")

except Exception as error:

    promotion_passed = False

    print(
        f"Final report publication failed: {error}",
        flush=True
    )

    print(
        "Database replacement may already have occurred. "
        "Do not rerun or manually restore the database "
        "until its current checksum has been reviewed.",
        flush=True
    )


# ==============================================================
# 21. EXECUTION EXIT STATUS
# ==============================================================

if promotion_passed:
    raise SystemExit(0)

if cancelled:
    raise SystemExit(2)

raise SystemExit(1)