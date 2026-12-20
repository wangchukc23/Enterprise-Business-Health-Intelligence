"""
Enterprise Business Health Intelligence

Stage 4.7.4.3.2A
Procurement Development Database Setup

Script: 26A_procurement_development_setup.py
Version: 1.0

Purpose:
    1. Verify procurement SQL preimplementation evidence.
    2. Preserve the certified production database.
    3. Create a verified production backup.
    4. Establish an isolated procurement development database.
    5. Validate enterprise schema, records, keys and views.
    6. Confirm readiness for procurement SQL view development.

Database policy:
    Production database accessed in read-only mode.
    Existing development databases must not be overwritten.
    No new analytical views are created during this stage.
    No business KPIs are certified.
"""

from pathlib import Path
from datetime import datetime
import sqlite3
import hashlib
import shutil
import csv
import json
import traceback
import time


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"

DATABASE_ROOT = SQL_ROOT / "Database"

VALIDATION = SQL_ROOT / "Validation"

DEVELOPMENT = DATABASE_ROOT / "Development"

BACKUPS = DATABASE_ROOT / "Backups"

PRODUCTION_DB = (
    DATABASE_ROOT /
    "enterprise_business_health.db"
)

PROCUREMENT_DEV_DB = (
    DEVELOPMENT /
    "enterprise_business_health_procurement_dev.db"
)

FINANCE_DEV_DB = (
    DEVELOPMENT /
    "enterprise_business_health_dev.db"
)

SALES_DEV_DB = (
    DEVELOPMENT /
    "enterprise_business_health_sales_dev.db"
)

PREVIOUS_CERTIFICATE = (
    VALIDATION /
    "339_procurement_sql_preimplementation_certificate.json"
)

PREVIOUS_CONTROLS = (
    VALIDATION /
    "336_procurement_sql_validation_controls.csv"
)

PREVIOUS_EXCEPTIONS = (
    VALIDATION /
    "337_procurement_sql_validation_exceptions.csv"
)

VIEW_SPECIFICATIONS = (
    VALIDATION /
    "331_procurement_sql_view_specifications.csv"
)

VIEW_DEPENDENCIES = (
    VALIDATION /
    "332_procurement_sql_view_dependencies.csv"
)

EXPECTED_HASH = (
    "A5E569601036852E665055562091165D84"
    "D2B1209F49572C193BE2F50CB64264"
)

EXPECTED_PREVIOUS_RUN = "20261211_044204_411738"

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    BACKUPS /
    "Procurement_Development_Setup_Runs" /
    RUN_ID
)

ARCHIVE.mkdir(
    parents=True,
    exist_ok=False
)

DEVELOPMENT.mkdir(
    parents=True,
    exist_ok=True
)

BACKUP_DB = (
    ARCHIVE /
    "enterprise_business_health_pre_procurement.db"
)

CANDIDATE_DB = (
    ARCHIVE /
    "enterprise_business_health_procurement_candidate.db"
)

EXPECTED_BUSINESS_TABLES = 82
EXPECTED_AUDIT_TABLES = 3
EXPECTED_BUSINESS_RECORDS = 2270230
EXPECTED_BUSINESS_ATTRIBUTES = 922
EXPECTED_PRIMARY_KEYS = 82
EXPECTED_FOREIGN_KEYS = 98

EXPECTED_PROCUREMENT_RECORDS = 247407
EXPECTED_PROCUREMENT_ATTRIBUTES = 95

PROCUREMENT_TABLES = {
    "Supplier",
    "PurchaseRequisition",
    "PurchaseOrder",
    "PurchaseOrderLine",
    "GoodsReceipt",
    "GoodsReceiptLine",
    "PurchaseInvoice",
    "PurchaseInvoiceLine",
    "DisbursementPayment"
}

EXPECTED_AUDIT_TABLE_NAMES = {
    "audit_project_metadata",
    "audit_data_loading",
    "audit_database_validation"
}

EXPECTED_FINANCE_VIEWS = {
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

EXPECTED_EXISTING_VIEWS = {
    **EXPECTED_FINANCE_VIEWS,
    **EXPECTED_SALES_VIEWS
}

EXPECTED_PROCUREMENT_VIEWS = {
    "vw_prc_supplier",
    "vw_prc_requisition",
    "vw_prc_requisition_conversion",
    "vw_prc_order_header",
    "vw_prc_order_line",
    "vw_prc_receipt_header",
    "vw_prc_receipt_line",
    "vw_prc_order_fulfilment",
    "vw_prc_delivery_performance",
    "vw_prc_invoice_header",
    "vw_prc_invoice_line",
    "vw_prc_three_way_matching",
    "vw_prc_purchase_price_variance",
    "vw_prc_disbursement_payment",
    "vw_prc_invoice_balance",
    "vw_prc_payables_ageing",
    "vw_prc_supplier_performance",
    "vw_prc_monthly_order_performance",
    "vw_prc_monthly_invoice_performance",
    "vw_prc_monthly_payment_performance"
}

OUTPUT_NAMES = [
    "341_procurement_development_prerequisites.csv",
    "342_procurement_database_copy_register.csv",
    "343_procurement_development_table_validation.csv",
    "344_procurement_development_schema_validation.csv",
    "345_procurement_development_view_validation.csv",
    "346_procurement_development_view_plan.csv",
    "347_procurement_development_validation_controls.csv",
    "348_procurement_development_validation_exceptions.csv",
    "349_procurement_development_setup_summary.txt",
    "350_procurement_development_setup_certificate.json",
    "351_procurement_development_setup_execution.log"
]

START = time.perf_counter()

CONTROLS = []
EXCEPTIONS = []
LOG = []
REPORTS = {}
METRICS = {}

previous_run = ""
production_before = ""
production_after = ""
finance_before = ""
finance_after = ""
sales_before = ""
sales_after = ""

backup_hash = ""
candidate_hash = ""
development_hash = ""

development_created = False
backup_verified = False
candidate_verified = False
overall_passed = False

production_connection = None
candidate_connection = None
development_connection = None

previous_evidence = {}
previous_certificate_hash = ""


# ============================================================
# 2. SUPPORTING FUNCTIONS
# ============================================================

def log(message):

    line = (
        f"[{datetime.now():%Y-%m-%d %H:%M:%S}] "
        f"{message}"
    )

    print(line, flush=True)
    LOG.append(line)


def section(title):

    log("=" * 78)
    log(title)
    log("=" * 78)


def sha256(path):

    digest = hashlib.sha256()

    with Path(path).open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(chunk)

    return digest.hexdigest().upper()


def require(name, condition, details=""):

    passed = bool(condition)

    CONTROLS.append({
        "Run_ID": RUN_ID,
        "Control": name,
        "Status": "PASS" if passed else "FAIL",
        "Details": str(details)
    })

    log(
        f"{'PASS' if passed else 'FAIL'}: {name}"
    )

    if not passed:

        EXCEPTIONS.append({
            "Run_ID": RUN_ID,
            "Severity": "Critical",
            "Category": "Validation",
            "Description": name,
            "Details": str(details)
        })

        raise RuntimeError(name)


def review(category, description, details=""):

    EXCEPTIONS.append({
        "Run_ID": RUN_ID,
        "Severity": "Review",
        "Category": category,
        "Description": description,
        "Details": str(details)
    })


def qi(identifier):

    return '"' + identifier.replace('"', '""') + '"'


def read_csv(path):

    with Path(path).open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def save_report(filename, records, columns=None):

    records = list(records)

    if columns is None:

        columns = (
            list(records[0])
            if records
            else ["Run_ID", "Status"]
        )

    path = ARCHIVE / filename

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns
        )

        writer.writeheader()
        writer.writerows(records)

    REPORTS[filename] = path

    log(
        f"REPORT: {filename} | "
        f"{len(records):,} records"
    )


def open_read_only(path):

    connection = sqlite3.connect(
        Path(path).resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA query_only = ON"
    )

    return connection


def query(connection, sql, parameters=()):

    return [
        dict(row)
        for row in connection.execute(
            sql,
            parameters
        )
    ]


def scalar(connection, sql, parameters=()):

    return connection.execute(
        sql,
        parameters
    ).fetchone()[0]


def copy_exclusive(source, destination):

    """
    Copy without overwriting an existing destination.

    Remove a partially created destination if the
    copying operation raises an exception.
    """

    source = Path(source)
    destination = Path(destination)

    created = False

    try:

        with source.open("rb") as input_file:

            with destination.open("xb") as output_file:

                created = True

                shutil.copyfileobj(
                    input_file,
                    output_file,
                    length=1024 * 1024
                )

                output_file.flush()

    except Exception:

        if created:

            destination.unlink(
                missing_ok=True
            )

        raise


def sidecar_files(path):

    return [
        Path(str(path) + suffix)

        for suffix in [
            "-wal",
            "-shm",
            "-journal"
        ]

        if Path(
            str(path) + suffix
        ).exists()
    ]


def schema_inventory(connection):

    return query(
        connection,
        """
        SELECT
            type,
            name,
            tbl_name,
            sql
        FROM sqlite_master
        WHERE name NOT LIKE 'sqlite_%'
        ORDER BY type, name
        """
    )


def table_inventory(connection):

    return {
        row["name"]

        for row in query(
            connection,
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            """
        )
    }


def view_inventory(connection):

    return {
        row["name"]: row["sql"]

        for row in query(
            connection,
            """
            SELECT name, sql
            FROM sqlite_master
            WHERE type = 'view'
            ORDER BY name
            """
        )
    }


def validate_integrity(connection, label):

    require(
        f"{label}: query-only connection",
        scalar(
            connection,
            "PRAGMA query_only"
        ) == 1
    )

    integrity = query(
        connection,
        "PRAGMA integrity_check"
    )

    require(
        f"{label}: SQLite integrity check",
        len(integrity) == 1
        and list(
            integrity[0].values()
        ) == ["ok"],
        integrity
    )

    violations = query(
        connection,
        "PRAGMA foreign_key_check"
    )

    require(
        f"{label}: no foreign key violations",
        len(violations) == 0,
        len(violations)
    )


# ============================================================
# 3. MAIN DEVELOPMENT SETUP
# ============================================================

try:

    section(
        "PROCUREMENT DEVELOPMENT DATABASE SETUP"
    )

    log(f"Run ID: {RUN_ID}")

    # --------------------------------------------------------
    # 3.1 Preflight safety checks
    # --------------------------------------------------------

    section("PREFLIGHT SAFETY CHECKS")

    require(
        "Production database exists",
        PRODUCTION_DB.is_file()
    )

    require(
        "Finance development database exists",
        FINANCE_DEV_DB.is_file()
    )

    require(
        "Sales development database exists",
        SALES_DEV_DB.is_file()
    )

    require(
        "Procurement development destination unused",
        not PROCUREMENT_DEV_DB.exists()
    )

    require(
        "No procurement development sidecar files",
        not sidecar_files(
            PROCUREMENT_DEV_DB
        )
    )

    require(
        "Production database has no SQLite sidecar files",
        not sidecar_files(
            PRODUCTION_DB
        ),
        sidecar_files(PRODUCTION_DB)
    )

    require(
        "Database paths are distinct",
        len({
            str(path.resolve()).lower()

            for path in [
                PRODUCTION_DB,
                FINANCE_DEV_DB,
                SALES_DEV_DB,
                PROCUREMENT_DEV_DB,
                BACKUP_DB,
                CANDIDATE_DB
            ]
        }) == 6
    )

    existing_outputs = [
        name

        for name in OUTPUT_NAMES

        if (VALIDATION / name).exists()
    ]

    require(
        "Canonical validation destinations unused",
        not existing_outputs,
        existing_outputs
    )

    production_before = sha256(
        PRODUCTION_DB
    )

    finance_before = sha256(
        FINANCE_DEV_DB
    )

    sales_before = sha256(
        SALES_DEV_DB
    )

    require(
        "Production checksum matches certified database",
        production_before == EXPECTED_HASH,
        production_before
    )

    database_size = (
        PRODUCTION_DB.stat().st_size
    )

    available_space = shutil.disk_usage(
        DATABASE_ROOT
    ).free

    required_space = (
        database_size * 3
        + 100 * 1024 * 1024
    )

    require(
        "Sufficient disk space for three database copies",
        available_space >= required_space,
        (
            f"Available={available_space}; "
            f"Required={required_space}"
        )
    )

    METRICS["Production_Database_Size_Bytes"] = (
        database_size
    )

    METRICS["Available_Disk_Space_Bytes"] = (
        available_space
    )

    # --------------------------------------------------------
    # 3.2 Previous certificate and evidence
    # --------------------------------------------------------

    section(
        "PROCUREMENT PREIMPLEMENTATION CERTIFICATION"
    )

    require(
        "Script 25 certificate exists",
        PREVIOUS_CERTIFICATE.is_file()
    )

    previous_certificate_hash = sha256(
        PREVIOUS_CERTIFICATE
    )

    previous = json.loads(
        PREVIOUS_CERTIFICATE.read_text(
            encoding="utf-8-sig"
        )
    )

    previous_run = previous["Run_ID"]

    require(
        "Previous certificate stage",
        previous["Stage"] == "4.7.4.3.1"
    )

    require(
        "Previous certificate run identifier",
        previous_run == EXPECTED_PREVIOUS_RUN,
        previous_run
    )

    for flag in [
        "Technical_Validation_Passed",
        "Stage_4_7_4_3_1_Technically_Completed",
        "Ready_For_Procurement_Development_Setup",
        "Production_Unchanged"
    ]:

        require(
            f"Script 25 certificate: {flag}",
            previous.get(flag) is True
        )

    require(
        "Previous production checksum before execution",
        previous["Production_SHA256_Before"]
        == production_before
    )

    require(
        "Previous production checksum after execution",
        previous["Production_SHA256_After"]
        == production_before
    )

    require(
        "Previous controls assessed",
        previous["Validation_Controls_Assessed"]
        == 331
    )

    require(
        "Previous controls passed",
        previous["Validation_Controls_Passed"]
        == 331
    )

    require(
        "Previous failed controls",
        previous["Validation_Controls_Failed"]
        == 0
    )

    require(
        "Previous critical exceptions",
        previous["Critical_Exceptions"]
        == 0
    )

    require(
        "Previous review exception count",
        previous["Review_Exceptions"]
        == 18
    )

    require(
        "No premature procurement views",
        previous["Production_Procurement_Views_Created"]
        == 0
    )

    require(
        "No new foreign keys authorised",
        previous["New_Foreign_Keys_Created"]
        == 0
    )

    require(
        "No prematurely certified procurement KPIs",
        previous["Procurement_KPIs_Certified"]
        == 0
    )

    previous_metrics = previous[
        "Preimplementation_Metrics"
    ]

    expected_metrics = {
        "Monetary_Fields_Validated": 11,
        "Monetary_Values_Validated": 365512,
        "Relationships_Assessed": 17,
        "Declared_Relationships_Assessed": 15,
        "Undeclared_Relationships_Assessed": 2,
        "Fanout_Simulations": 6,
        "Fanout_Risk_Cases": 6,
        "Procurement_Tables": 9,
        "Procurement_Records": 247407,
        "Procurement_Attributes": 95,
        "Receipt_Line_Reconciliations": 24842,
        "Delivery_Record_Reconciliations": 18832,
        "Invoice_Line_Reconciliations": 40648,
        "Invoice_Balance_Reconciliations": 40204,
        "Supplier_Reconciliations": 110,
        "Monthly_Reconciliations": 109,
        "Independent_Measure_Reconciliations": 33,
        "Failed_Measure_Reconciliations": 0,
        "Proposed_Procurement_Views": 20,
        "View_Dependencies": 40,
        "Provisional_KPI_Mappings": 9,
        "Ledger_Linkage_Candidates": 76,
        "Ledger_Account_Profile_Records": 137,
        "Reporting_Cutoff": "2027-02-23"
    }

    for name, expected in expected_metrics.items():

        require(
            f"Previous metric: {name}",
            previous_metrics.get(name) == expected,
            previous_metrics.get(name)
        )

    previous_evidence = previous[
        "Validation_Report_SHA256"
    ]

    require(
        "Previous evidence register populated",
        bool(previous_evidence)
    )

    evidence_numbers = {
        int(
            Path(filename).name.split("_", 1)[0]
        )

        for filename in previous_evidence
    }

    require(
        "Previous evidence covers reports 317 through 338",
        evidence_numbers == set(
            range(317, 339)
        )
    )

    require(
        "Previous evidence contains 22 unique reports",
        len(previous_evidence) == 22
    )

    evidence_report = []

    for filename, expected_hash in sorted(
        previous_evidence.items()
    ):

        path = (
            VALIDATION /
            Path(filename).name
        )

        require(
            f"Previous evidence exists: {filename}",
            path.is_file()
        )

        actual_hash = sha256(path)

        require(
            f"Previous evidence checksum: {filename}",
            actual_hash == expected_hash.upper()
        )

        evidence_report.append({
            "Run_ID": RUN_ID,
            "Previous_Run_ID": previous_run,
            "Evidence_File": filename,
            "Expected_SHA256": expected_hash,
            "Actual_SHA256": actual_hash,
            "Status": "PASS"
        })

    previous_controls = read_csv(
        PREVIOUS_CONTROLS
    )

    require(
        "Previous control register contains 331 rows",
        len(previous_controls) == 331
    )

    require(
        "Previous control register contains required columns",
        all(
            {"Run_ID", "Control", "Status"}
            <= set(row)

            for row in previous_controls
        )
    )

    require(
        "All previous controls passed",
        all(
            row["Status"] == "PASS"

            for row in previous_controls
        )
    )

    require(
        "Previous control run lineage consistent",
        all(
            row["Run_ID"] == previous_run

            for row in previous_controls
        )
    )

    previous_exceptions = read_csv(
        PREVIOUS_EXCEPTIONS
    )

    require(
        "Previous exception register contains 18 rows",
        len(previous_exceptions) == 18
    )

    require(
        "Previous exceptions are review-only",
        all(
            row["Severity"] == "Review"

            for row in previous_exceptions
        )
    )

    require(
        "Previous exception run lineage consistent",
        all(
            row["Run_ID"] == previous_run

            for row in previous_exceptions
        )
    )

    shutil.copy2(
        PREVIOUS_CERTIFICATE,
        ARCHIVE /
        ("previous_" + PREVIOUS_CERTIFICATE.name)
    )

    save_report(
        "341_procurement_development_prerequisites.csv",
        evidence_report
    )

    METRICS["Previous_Evidence_Files_Verified"] = (
        len(evidence_report)
    )

    # --------------------------------------------------------
    # 3.3 Production database baseline
    # --------------------------------------------------------

    section("PRODUCTION DATABASE BASELINE")

    production_connection = open_read_only(
        PRODUCTION_DB
    )

    validate_integrity(
        production_connection,
        "Production database"
    )

    production_tables = table_inventory(
        production_connection
    )

    production_audit_tables = {
        name

        for name in production_tables

        if name.startswith("audit_")
    }

    production_business_tables = (
        production_tables
        - production_audit_tables
    )

    require(
        "Production contains 82 business tables",
        len(production_business_tables)
        == EXPECTED_BUSINESS_TABLES
    )

    require(
        "Production contains three expected audit tables",
        production_audit_tables
        == EXPECTED_AUDIT_TABLE_NAMES
    )

    require(
        "Production contains 85 total tables",
        len(production_tables)
        == EXPECTED_BUSINESS_TABLES
        + EXPECTED_AUDIT_TABLES
    )

    require(
        "All nine procurement tables exist",
        PROCUREMENT_TABLES
        <= production_business_tables
    )

    production_schema = schema_inventory(
        production_connection
    )

    production_views = view_inventory(
        production_connection
    )

    require(
        "Production analytical view names match expected inventory",
        set(production_views)
        == set(EXPECTED_EXISTING_VIEWS)
    )

    require(
        "Production contains eight Finance views",
        sum(
            name.startswith("vw_fin_")

            for name in production_views
        ) == 8
    )

    require(
        "Production contains 20 Sales views",
        sum(
            name.startswith("vw_sales_")

            for name in production_views
        ) == 20
    )

    require(
        "Production contains no Procurement views",
        not any(
            name.startswith("vw_prc_")

            for name in production_views
        )
    )

    baseline = {}

    for table in sorted(production_tables):

        columns = query(
            production_connection,
            f"PRAGMA table_info({qi(table)})"
        )

        foreign_keys = query(
            production_connection,
            f"PRAGMA foreign_key_list({qi(table)})"
        )

        record_count = scalar(
            production_connection,
            f"SELECT COUNT(*) FROM {qi(table)}"
        )

        primary_key_columns = [
            row["name"]

            for row in sorted(
                columns,
                key=lambda row: row["pk"]
            )

            if row["pk"] > 0
        ]

        baseline[table] = {
            "Columns": columns,
            "Foreign_Keys": foreign_keys,
            "Records": record_count,
            "Primary_Key_Columns": primary_key_columns
        }

    production_records = sum(
        baseline[table]["Records"]

        for table in production_business_tables
    )

    production_attributes = sum(
        len(baseline[table]["Columns"])

        for table in production_business_tables
    )

    production_primary_keys = sum(
        bool(
            baseline[table]["Primary_Key_Columns"]
        )

        for table in production_business_tables
    )

    production_foreign_keys = sum(
        len({
            row["id"]

            for row in baseline[table]["Foreign_Keys"]
        })

        for table in production_business_tables
    )

    require(
        "Production business record count",
        production_records
        == EXPECTED_BUSINESS_RECORDS
    )

    require(
        "Production business attribute count",
        production_attributes
        == EXPECTED_BUSINESS_ATTRIBUTES
    )

    require(
        "Production primary key count",
        production_primary_keys
        == EXPECTED_PRIMARY_KEYS
    )

    require(
        "Production foreign key count",
        production_foreign_keys
        == EXPECTED_FOREIGN_KEYS
    )

    procurement_records = sum(
        baseline[table]["Records"]

        for table in PROCUREMENT_TABLES
    )

    procurement_attributes = sum(
        len(baseline[table]["Columns"])

        for table in PROCUREMENT_TABLES
    )

    require(
        "Procurement record count",
        procurement_records
        == EXPECTED_PROCUREMENT_RECORDS
    )

    require(
        "Procurement attribute count",
        procurement_attributes
        == EXPECTED_PROCUREMENT_ATTRIBUTES
    )

    production_view_counts = {}

    for name, expected_count in sorted(
        EXPECTED_EXISTING_VIEWS.items()
    ):

        count = scalar(
            production_connection,
            f"SELECT COUNT(*) FROM {qi(name)}"
        )

        require(
            f"{name}: production record count",
            count == expected_count,
            count
        )

        production_view_counts[name] = count

    production_connection.close()
    production_connection = None

    require(
        "Production checksum unchanged after baseline",
        sha256(PRODUCTION_DB)
        == production_before
    )

    require(
        "Production sidecar files remain absent",
        not sidecar_files(PRODUCTION_DB)
    )

    # --------------------------------------------------------
    # 3.4 Verified backup and candidate database
    # --------------------------------------------------------

    section("VERIFIED DATABASE BACKUP AND COPY")

    copy_exclusive(
        PRODUCTION_DB,
        BACKUP_DB
    )

    backup_hash = sha256(
        BACKUP_DB
    )

    require(
        "Production backup created",
        BACKUP_DB.is_file()
    )

    require(
        "Production backup size matches",
        BACKUP_DB.stat().st_size
        == database_size
    )

    require(
        "Production backup checksum matches",
        backup_hash == production_before
    )

    backup_connection = open_read_only(
        BACKUP_DB
    )

    try:

        validate_integrity(
            backup_connection,
            "Production backup"
        )

    finally:

        backup_connection.close()

    require(
        "Production backup unchanged after validation",
        sha256(BACKUP_DB) == backup_hash
    )

    backup_verified = True

    copy_exclusive(
        BACKUP_DB,
        CANDIDATE_DB
    )

    candidate_hash = sha256(
        CANDIDATE_DB
    )

    require(
        "Development candidate checksum matches",
        candidate_hash
        == backup_hash
        == production_before
    )

    require(
        "Development candidate file size matches",
        CANDIDATE_DB.stat().st_size
        == database_size
    )

    require(
        "Production unchanged after copying",
        sha256(PRODUCTION_DB)
        == production_before
    )

    require(
        "Production sidecars absent after copying",
        not sidecar_files(PRODUCTION_DB)
    )

    # --------------------------------------------------------
    # 3.5 Candidate database validation
    # --------------------------------------------------------

    section("DEVELOPMENT CANDIDATE VALIDATION")

    candidate_connection = open_read_only(
        CANDIDATE_DB
    )

    validate_integrity(
        candidate_connection,
        "Development candidate"
    )

    candidate_tables = table_inventory(
        candidate_connection
    )

    require(
        "Candidate table inventory matches production",
        candidate_tables
        == production_tables
    )

    candidate_schema = schema_inventory(
        candidate_connection
    )

    require(
        "Complete candidate schema matches production",
        candidate_schema
        == production_schema
    )

    table_report = []
    schema_report = []

    candidate_records = 0
    candidate_attributes = 0
    candidate_primary_keys = 0
    candidate_foreign_keys = 0

    for table in sorted(candidate_tables):

        expected = baseline[table]

        actual_columns = query(
            candidate_connection,
            f"PRAGMA table_info({qi(table)})"
        )

        actual_foreign_keys = query(
            candidate_connection,
            f"PRAGMA foreign_key_list({qi(table)})"
        )

        actual_count = scalar(
            candidate_connection,
            f"SELECT COUNT(*) FROM {qi(table)}"
        )

        require(
            f"{table}: record count preserved",
            actual_count
            == expected["Records"],
            actual_count
        )

        require(
            f"{table}: column definitions preserved",
            actual_columns
            == expected["Columns"]
        )

        require(
            f"{table}: foreign key definitions preserved",
            actual_foreign_keys
            == expected["Foreign_Keys"]
        )

        primary_key_columns = [
            row["name"]

            for row in sorted(
                actual_columns,
                key=lambda row: row["pk"]
            )

            if row["pk"] > 0
        ]

        require(
            f"{table}: primary key definition preserved",
            primary_key_columns
            == expected["Primary_Key_Columns"]
        )

        primary_key_valid = None

        if table in production_business_tables:

            require(
                f"{table}: single-column business primary key",
                len(primary_key_columns) == 1
            )

            key = primary_key_columns[0]

            distinct_keys = scalar(
                candidate_connection,
                f"""
                SELECT COUNT(DISTINCT {qi(key)})
                FROM {qi(table)}
                """
            )

            missing_keys = scalar(
                candidate_connection,
                f"""
                SELECT COUNT(*)
                FROM {qi(table)}
                WHERE {qi(key)} IS NULL
                   OR TRIM(
                       CAST({qi(key)} AS TEXT)
                   ) = ''
                """
            )

            require(
                f"{table}: primary key uniqueness",
                distinct_keys == actual_count
            )

            require(
                f"{table}: no missing primary keys",
                missing_keys == 0
            )

            primary_key_valid = True

            candidate_records += actual_count

            candidate_attributes += len(
                actual_columns
            )

            candidate_primary_keys += 1

            candidate_foreign_keys += len({
                row["id"]

                for row in actual_foreign_keys
            })

        table_report.append({
            "Run_ID": RUN_ID,
            "Table_Name": table,
            "Table_Type": (
                "Business"
                if table in production_business_tables
                else "Audit"
            ),
            "Procurement_Table": (
                table in PROCUREMENT_TABLES
            ),
            "Production_Records": expected["Records"],
            "Candidate_Records": actual_count,
            "Record_Difference": (
                actual_count
                - expected["Records"]
            ),
            "Column_Count": len(actual_columns),
            "Primary_Key": "|".join(
                primary_key_columns
            ),
            "Primary_Key_Valid": primary_key_valid,
            "Foreign_Key_Count": len({
                row["id"]

                for row in actual_foreign_keys
            }),
            "Status": "PASS"
        })

        for production_column, candidate_column in zip(
            expected["Columns"],
            actual_columns
        ):

            schema_report.append({
                "Run_ID": RUN_ID,
                "Table_Name": table,
                "Column_Position": (
                    candidate_column["cid"] + 1
                ),
                "Column_Name": candidate_column["name"],
                "Production_Type": (
                    production_column["type"]
                ),
                "Candidate_Type": (
                    candidate_column["type"]
                ),
                "Primary_Key_Position": (
                    candidate_column["pk"]
                ),
                "Not_Null": bool(
                    candidate_column["notnull"]
                ),
                "Schema_Match": (
                    production_column
                    == candidate_column
                ),
                "Status": "PASS"
            })

    require(
        "Candidate business records reconcile",
        candidate_records
        == EXPECTED_BUSINESS_RECORDS
    )

    require(
        "Candidate business attributes reconcile",
        candidate_attributes
        == EXPECTED_BUSINESS_ATTRIBUTES
    )

    require(
        "Candidate primary keys reconcile",
        candidate_primary_keys
        == EXPECTED_PRIMARY_KEYS
    )

    require(
        "Candidate foreign keys reconcile",
        candidate_foreign_keys
        == EXPECTED_FOREIGN_KEYS
    )

    candidate_procurement_records = sum(
        row["Candidate_Records"]

        for row in table_report

        if row["Procurement_Table"]
    )

    candidate_procurement_attributes = sum(
        row["Column_Count"]

        for row in table_report

        if row["Procurement_Table"]
    )

    require(
        "Candidate procurement records reconcile",
        candidate_procurement_records
        == EXPECTED_PROCUREMENT_RECORDS
    )

    require(
        "Candidate procurement attributes reconcile",
        candidate_procurement_attributes
        == EXPECTED_PROCUREMENT_ATTRIBUTES
    )

    save_report(
        "343_procurement_development_table_validation.csv",
        table_report
    )

    save_report(
        "344_procurement_development_schema_validation.csv",
        schema_report
    )

    # --------------------------------------------------------
    # 3.6 Finance and Sales view preservation
    # --------------------------------------------------------

    section("EXISTING ANALYTICAL VIEW PRESERVATION")

    candidate_views = view_inventory(
        candidate_connection
    )

    require(
        "All existing view definitions preserved",
        candidate_views
        == production_views
    )

    view_report = []

    for name, definition in sorted(
        production_views.items()
    ):

        candidate_count = scalar(
            candidate_connection,
            f"SELECT COUNT(*) FROM {qi(name)}"
        )

        require(
            f"{name}: candidate view definition",
            candidate_views[name]
            == definition
        )

        require(
            f"{name}: candidate view record count",
            candidate_count
            == production_view_counts[name]
        )

        view_report.append({
            "Run_ID": RUN_ID,
            "View_Name": name,
            "Department": (
                "Finance and Accounting"
                if name.startswith("vw_fin_")
                else "Sales and Customer Management"
            ),
            "Production_Records": (
                production_view_counts[name]
            ),
            "Candidate_Records": candidate_count,
            "Record_Difference": (
                candidate_count
                - production_view_counts[name]
            ),
            "Definition_Match": True,
            "Status": "PASS"
        })

    require(
        "All 28 existing analytical views preserved",
        len(view_report) == 28
    )

    require(
        "No procurement views created prematurely",
        not any(
            name.startswith("vw_prc_")

            for name in candidate_views
        )
    )

    save_report(
        "345_procurement_development_view_validation.csv",
        view_report
    )

    candidate_connection.close()
    candidate_connection = None

    require(
        "Candidate checksum unchanged after validation",
        sha256(CANDIDATE_DB)
        == candidate_hash
    )

    require(
        "Candidate has no SQLite sidecar files",
        not sidecar_files(CANDIDATE_DB)
    )

    candidate_verified = True

    # --------------------------------------------------------
    # 3.7 Procurement view development plan
    # --------------------------------------------------------

    section("PROCUREMENT VIEW DEVELOPMENT PLAN")

    specifications = read_csv(
        VIEW_SPECIFICATIONS
    )

    dependencies = read_csv(
        VIEW_DEPENDENCIES
    )

    require(
        "Twenty procurement view specifications",
        len(specifications) == 20
    )

    require(
        "Forty procurement view dependencies",
        len(dependencies) == 40
    )

    require(
        "View specification names match approved technical plan",
        {
            row["View_Name"]

            for row in specifications
        } == EXPECTED_PROCUREMENT_VIEWS
    )

    require(
        "View specifications have consistent run lineage",
        all(
            row["Run_ID"] == previous_run

            for row in specifications
        )
    )

    require(
        "View dependencies have consistent run lineage",
        all(
            row["Run_ID"] == previous_run

            for row in dependencies
        )
    )

    specifications.sort(
        key=lambda row: int(
            row["Creation_Order"]
        )
    )

    require(
        "View creation order is sequential",
        [
            int(row["Creation_Order"])

            for row in specifications
        ] == list(range(1, 21))
    )

    available_sources = set(
        production_business_tables
    )

    dependency_pairs = {
        (
            row["View_Name"],
            row["Dependency"]
        )

        for row in dependencies
    }

    require(
        "Dependency register has no duplicate pairs",
        len(dependency_pairs)
        == len(dependencies)
    )

    expected_dependency_pairs = set()

    plan_report = []

    for row in specifications:

        view = row["View_Name"]

        source_names = row[
            "Dependencies"
        ].split("|")

        require(
            f"{view}: proposed name is unused",
            view not in candidate_views
        )

        require(
            f"{view}: all dependencies available in sequence",
            all(
                source in available_sources

                for source in source_names
            )
        )

        require(
            f"{view}: analytical grain defined",
            bool(
                row["Analytical_Grain"].strip()
            )
        )

        require(
            f"{view}: proposed key defined",
            bool(
                row["Proposed_Primary_Key"].strip()
            )
        )

        require(
            f"{view}: implementation rule defined",
            bool(
                row["Implementation_Rule"].strip()
            )
        )

        require(
            f"{view}: production creation remains false",
            row["Production_View_Created"]
            .strip().lower() == "false"
        )

        require(
            f"{view}: business approval remains false",
            row["Business_Approved"]
            .strip().lower() == "false"
        )

        for source in source_names:

            expected_dependency_pairs.add(
                (view, source)
            )

        plan_report.append({
            "Run_ID": RUN_ID,
            "Previous_Run_ID": previous_run,
            "Creation_Order": (
                row["Creation_Order"]
            ),
            "View_Name": view,
            "Proposed_Primary_Key": (
                row["Proposed_Primary_Key"]
            ),
            "Dependencies": row["Dependencies"],
            "Expected_Records": (
                row["Expected_Records"]
            ),
            "Analytical_Grain": (
                row["Analytical_Grain"]
            ),
            "Implementation_Rule": (
                row["Implementation_Rule"]
            ),
            "Dependency_Order_Validated": True,
            "Development_View_Created": False,
            "Production_View_Created": False,
            "SQL_Definition_Validated": False,
            "Business_Approved": False,
            "Ready_For_SQL_Development": True
        })

        available_sources.add(view)

    require(
        "Dependency register matches view specifications",
        dependency_pairs
        == expected_dependency_pairs
    )

    save_report(
        "346_procurement_development_view_plan.csv",
        plan_report
    )

    # --------------------------------------------------------
    # 3.8 Business governance
    # --------------------------------------------------------

    section("BUSINESS GOVERNANCE")

    for row in previous_exceptions:

        review(
            "Inherited procurement review",
            row["Description"],
            row["Details"]
        )

    additional_reviews = [
        (
            "Development scope",
            "Development setup does not validate SQL definitions "
            "that have not yet been created."
        ),
        (
            "Financial integration",
            "Procurement-to-ledger candidate mappings "
            "remain unapproved."
        ),
        (
            "Monetary calculations",
            "Purchase price variance requires independent "
            "SQL rounding validation during view development."
        ),
        (
            "Quantity calculations",
            "Quantity tolerance and unit-of-measure policies "
            "remain provisional."
        ),
        (
            "Database promotion",
            "Production promotion requires independent "
            "validation and a separate controlled operation."
        )
    ]

    for category, description in additional_reviews:

        review(category, description)

    # --------------------------------------------------------
    # 3.9 Preserve existing project evidence
    # --------------------------------------------------------

    section("PREPUBLICATION PRESERVATION CHECKS")

    require(
        "Production database remains unchanged",
        sha256(PRODUCTION_DB)
        == production_before
    )

    require(
        "Finance development database remains unchanged",
        sha256(FINANCE_DEV_DB)
        == finance_before
    )

    require(
        "Sales development database remains unchanged",
        sha256(SALES_DEV_DB)
        == sales_before
    )

    require(
        "Previous certificate remains unchanged",
        sha256(PREVIOUS_CERTIFICATE)
        == previous_certificate_hash
    )

    for filename, expected_hash in sorted(
        previous_evidence.items()
    ):

        require(
            f"Previous report preserved: {filename}",
            sha256(
                VALIDATION /
                Path(filename).name
            ) == expected_hash.upper()
        )

    require(
        "Production backup remains verified",
        sha256(BACKUP_DB)
        == backup_hash
    )

    require(
        "Development candidate remains verified",
        sha256(CANDIDATE_DB)
        == candidate_hash
    )

    require(
        "Development destination remains unused",
        not PROCUREMENT_DEV_DB.exists()
    )

    require(
        "Validation destinations remain unused",
        not any(
            (VALIDATION / name).exists()

            for name in OUTPUT_NAMES
        )
    )

    # --------------------------------------------------------
    # 3.10 Publish isolated development database
    # --------------------------------------------------------

    section("DEVELOPMENT DATABASE PUBLICATION")

    copy_exclusive(
        CANDIDATE_DB,
        PROCUREMENT_DEV_DB
    )

    development_created = True

    development_hash = sha256(
        PROCUREMENT_DEV_DB
    )

    require(
        "Published development database checksum",
        development_hash
        == candidate_hash
        == production_before
    )

    require(
        "Published development database size",
        PROCUREMENT_DEV_DB.stat().st_size
        == database_size
    )

    development_connection = open_read_only(
        PROCUREMENT_DEV_DB
    )

    validate_integrity(
        development_connection,
        "Published procurement development database"
    )

    require(
        "Published development table inventory",
        table_inventory(
            development_connection
        ) == production_tables
    )

    require(
        "Published development schema inventory",
        schema_inventory(
            development_connection
        ) == production_schema
    )

    require(
        "Published development view inventory",
        view_inventory(
            development_connection
        ) == production_views
    )

    development_connection.close()
    development_connection = None

    require(
        "Published development checksum unchanged",
        sha256(PROCUREMENT_DEV_DB)
        == development_hash
    )

    require(
        "Published development has no SQLite sidecars",
        not sidecar_files(
            PROCUREMENT_DEV_DB
        )
    )

    # --------------------------------------------------------
    # 3.11 Final preservation checks
    # --------------------------------------------------------

    section("FINAL PRESERVATION CHECKS")

    production_after = sha256(
        PRODUCTION_DB
    )

    finance_after = sha256(
        FINANCE_DEV_DB
    )

    sales_after = sha256(
        SALES_DEV_DB
    )

    require(
        "Production database unchanged",
        production_after
        == production_before
        == EXPECTED_HASH
    )

    require(
        "Finance development database unchanged",
        finance_after == finance_before
    )

    require(
        "Sales development database unchanged",
        sales_after == sales_before
    )

    require(
        "Production backup preserved",
        sha256(BACKUP_DB)
        == backup_hash
    )

    require(
        "Development candidate preserved",
        sha256(CANDIDATE_DB)
        == candidate_hash
    )

    require(
        "Previous certificate preserved after publication",
        sha256(PREVIOUS_CERTIFICATE)
        == previous_certificate_hash
    )

    for filename, expected_hash in sorted(
        previous_evidence.items()
    ):

        require(
            f"Final evidence preservation: {filename}",
            sha256(
                VALIDATION /
                Path(filename).name
            ) == expected_hash.upper()
        )

    copy_report = []

    for label, path, expected_hash in [
        (
            "Production",
            PRODUCTION_DB,
            production_before
        ),
        (
            "Production backup",
            BACKUP_DB,
            backup_hash
        ),
        (
            "Development candidate",
            CANDIDATE_DB,
            candidate_hash
        ),
        (
            "Procurement development",
            PROCUREMENT_DEV_DB,
            development_hash
        ),
        (
            "Existing Finance development",
            FINANCE_DEV_DB,
            finance_before
        ),
        (
            "Existing Sales development",
            SALES_DEV_DB,
            sales_before
        )
    ]:

        actual_hash = sha256(path)

        require(
            f"{label}: final checksum verification",
            actual_hash == expected_hash
        )

        copy_report.append({
            "Run_ID": RUN_ID,
            "Database_Role": label,
            "Database_Path": str(path),
            "File_Size_Bytes": path.stat().st_size,
            "Expected_SHA256": expected_hash,
            "Actual_SHA256": actual_hash,
            "Checksum_Match": True,
            "Status": "PASS"
        })

    save_report(
        "342_procurement_database_copy_register.csv",
        copy_report
    )

    METRICS.update({
        "Business_Tables": len(
            production_business_tables
        ),
        "Audit_Tables": len(
            production_audit_tables
        ),
        "Total_Tables": len(
            production_tables
        ),
        "Business_Records": candidate_records,
        "Business_Attributes": candidate_attributes,
        "Primary_Keys": candidate_primary_keys,
        "Foreign_Keys": candidate_foreign_keys,
        "Procurement_Tables": len(
            PROCUREMENT_TABLES
        ),
        "Procurement_Records": (
            candidate_procurement_records
        ),
        "Procurement_Attributes": (
            candidate_procurement_attributes
        ),
        "Finance_Views": 8,
        "Sales_Views": 20,
        "Existing_Analytical_Views": len(
            candidate_views
        ),
        "Existing_Analytical_View_Records": sum(
            row["Candidate_Records"]

            for row in view_report
        ),
        "Proposed_Procurement_Views": len(
            plan_report
        ),
        "Validated_View_Dependencies": len(
            dependency_pairs
        ),
        "Procurement_Views_Created": 0,
        "Inherited_Review_Exceptions": len(
            previous_exceptions
        )
    })

    require(
        "All technical validation controls passed",
        all(
            row["Status"] == "PASS"

            for row in CONTROLS
        )
    )

    overall_passed = True


# ============================================================
# 4. EXCEPTION MANAGEMENT
# ============================================================

except Exception as error:

    overall_passed = False

    EXCEPTIONS.append({
        "Run_ID": RUN_ID,
        "Severity": "Critical",
        "Category": "Execution",
        "Description": str(error),
        "Details": traceback.format_exc()
    })

    log("EXECUTION FAILED")
    log(str(error))
    log(traceback.format_exc())


finally:

    for connection in [
        production_connection,
        candidate_connection,
        development_connection
    ]:

        if connection is not None:

            connection.close()

    try:

        production_after = sha256(
            PRODUCTION_DB
        )

        finance_after = sha256(
            FINANCE_DEV_DB
        )

        sales_after = sha256(
            SALES_DEV_DB
        )

    except Exception as error:

        overall_passed = False

        EXCEPTIONS.append({
            "Run_ID": RUN_ID,
            "Severity": "Critical",
            "Category": "Preservation",
            "Description": str(error),
            "Details": traceback.format_exc()
        })

    if not (
        production_before
        and production_before == production_after
        and finance_before
        and finance_before == finance_after
        and sales_before
        and sales_before == sales_after
    ):

        overall_passed = False

    # Preserve any failed development copy in the
    # run archive instead of deleting its evidence.

    if not overall_passed and development_created:

        failed_copy = (
            ARCHIVE /
            "failed_published_development.db"
        )

        try:

            if PROCUREMENT_DEV_DB.exists():

                PROCUREMENT_DEV_DB.rename(
                    failed_copy
                )

            development_created = False

            log(
                "Uncertified development copy "
                "moved to run archive."
            )

        except Exception as error:

            log(
                "WARNING: Could not archive the "
                f"uncertified development copy: {error}"
            )

            log(
                "Do not use or overwrite the "
                "development database until reviewed."
            )


# ============================================================
# 5. FINAL VALIDATION REPORTS
# ============================================================

save_report(
    "347_procurement_development_validation_controls.csv",
    CONTROLS,
    [
        "Run_ID",
        "Control",
        "Status",
        "Details"
    ]
)

save_report(
    "348_procurement_development_validation_exceptions.csv",
    EXCEPTIONS,
    [
        "Run_ID",
        "Severity",
        "Category",
        "Description",
        "Details"
    ]
)

passed_controls = sum(
    row["Status"] == "PASS"

    for row in CONTROLS
)

failed_controls = sum(
    row["Status"] == "FAIL"

    for row in CONTROLS
)

critical_exceptions = sum(
    row["Severity"] == "Critical"

    for row in EXCEPTIONS
)

review_exceptions = sum(
    row["Severity"] == "Review"

    for row in EXCEPTIONS
)

overall_passed = (
    overall_passed
    and failed_controls == 0
    and critical_exceptions == 0
    and development_created
    and backup_verified
    and candidate_verified
)

status = (
    "PASSED - PROCUREMENT DEVELOPMENT DATABASE READY"
    if overall_passed
    else "FAILED - REVIEW REQUIRED"
)

completion = datetime.now().isoformat(
    timespec="seconds"
)

production_unchanged = (
    bool(production_before)
    and production_before == production_after
)

finance_unchanged = (
    bool(finance_before)
    and finance_before == finance_after
)

sales_unchanged = (
    bool(sales_before)
    and sales_before == sales_after
)

summary = [
    "=" * 78,
    "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",
    "PROCUREMENT DEVELOPMENT DATABASE SETUP",
    "STAGE 4.7.4.3.2A",
    "=" * 78,
    f"Run ID: {RUN_ID}",
    f"Previous preimplementation run ID: {previous_run}",
    f"Status: {status}",
    "",
    "DATABASE PRESERVATION",
    "-" * 78,
    f"Production SHA256 Before: {production_before}",
    f"Production SHA256 After: {production_after}",
    f"Production Unchanged: {production_unchanged}",
    f"Finance Development Unchanged: {finance_unchanged}",
    f"Sales Development Unchanged: {sales_unchanged}",
    "",
    "DEVELOPMENT DATABASE",
    "-" * 78,
    f"Production Backup Verified: {backup_verified}",
    f"Development Candidate Verified: {candidate_verified}",
    f"Development Database Created: {development_created}",
    f"Production Backup SHA256: {backup_hash}",
    f"Development Candidate SHA256: {candidate_hash}",
    f"Development Database SHA256: {development_hash}",
    f"Production Backup: {BACKUP_DB}",
    f"Development Candidate: {CANDIDATE_DB}",
    f"Development Database: {PROCUREMENT_DEV_DB}",
    "",
    "TECHNICAL VALIDATION RESULTS",
    "-" * 78
]

for key, value in METRICS.items():

    summary.append(
        f"{key.replace('_', ' ')}: {value}"
    )

summary.extend([
    "",
    "BUSINESS GOVERNANCE",
    "-" * 78,
    "Production Procurement Views Created: 0",
    "Development Procurement Views Created: 0",
    "New Foreign Keys Created: 0",
    "Business Metric Approval Completed: False",
    "Procurement KPIs Certified: 0",
    "Enterprise Reporting Currency Confirmed: False",
    "Financial Integration Approved: False",
    "",
    "FINAL VALIDATION STATUS",
    "-" * 78,
    f"Validation Controls Assessed: {len(CONTROLS)}",
    f"Validation Controls Passed: {passed_controls}",
    f"Validation Controls Failed: {failed_controls}",
    f"Critical Exceptions: {critical_exceptions}",
    f"Review Exceptions: {review_exceptions}",
    f"Technical Validation Passed: {overall_passed}",
    f"Stage 4.7.4.3.2A Technically Completed: {overall_passed}",
    f"Ready For Procurement SQL View Development: {overall_passed}",
    f"Execution Time Seconds: {time.perf_counter() - START:.2f}",
    f"Run Archive: {ARCHIVE}",
    f"Completion Date: {completion}",
    "=" * 78
])

summary_path = (
    ARCHIVE /
    "349_procurement_development_setup_summary.txt"
)

summary_path.write_text(
    "\n".join(summary),
    encoding="utf-8"
)

REPORTS[summary_path.name] = summary_path


# ============================================================
# 6. TECHNICAL CERTIFICATE
# ============================================================

certificate = {
    "Project": "Enterprise Business Health Intelligence",
    "Stage": "4.7.4.3.2A",
    "Script": "26A_procurement_development_setup.py",
    "Version": "1.0",
    "Run_ID": RUN_ID,
    "Previous_Preimplementation_Run_ID": previous_run,
    "Status": status,

    "Production_Database": str(
        PRODUCTION_DB
    ),

    "Production_Backup": str(
        BACKUP_DB
    ),

    "Development_Candidate": str(
        CANDIDATE_DB
    ),

    "Procurement_Development_Database": str(
        PROCUREMENT_DEV_DB
    ),

    "Production_SHA256_Before": production_before,
    "Production_SHA256_After": production_after,
    "Production_Unchanged": production_unchanged,

    "Finance_Development_SHA256_Before": finance_before,
    "Finance_Development_SHA256_After": finance_after,
    "Finance_Development_Unchanged": finance_unchanged,

    "Sales_Development_SHA256_Before": sales_before,
    "Sales_Development_SHA256_After": sales_after,
    "Sales_Development_Unchanged": sales_unchanged,

    "Production_Backup_SHA256": backup_hash,
    "Development_Candidate_SHA256": candidate_hash,
    "Procurement_Development_SHA256": development_hash,

    "Production_Backup_Verified": backup_verified,
    "Development_Candidate_Verified": candidate_verified,
    "Development_Database_Created": development_created,

    "Development_Metrics": METRICS,

    "Expected_Existing_Views": (
        EXPECTED_EXISTING_VIEWS
    ),

    "Expected_Procurement_Views": sorted(
        EXPECTED_PROCUREMENT_VIEWS
    ),

    "Validation_Controls_Assessed": len(CONTROLS),
    "Validation_Controls_Passed": passed_controls,
    "Validation_Controls_Failed": failed_controls,
    "Critical_Exceptions": critical_exceptions,
    "Review_Exceptions": review_exceptions,

    "Technical_Validation_Passed": overall_passed,

    "Stage_4_7_4_3_2A_Technically_Completed": (
        overall_passed
    ),

    "Ready_For_Procurement_SQL_View_Development": (
        overall_passed
    ),

    "Production_Procurement_Views_Created": 0,
    "Development_Procurement_Views_Created": 0,
    "New_Foreign_Keys_Created": 0,
    "Business_Metric_Approval_Completed": False,
    "Procurement_KPIs_Certified": 0,
    "Enterprise_Reporting_Currency_Confirmed": False,
    "Financial_Integration_Approved": False,

    "Previous_Certificate_SHA256": (
        previous_certificate_hash
    ),

    "Previous_Evidence_SHA256": (
        previous_evidence
    ),

    "Validation_Report_SHA256": {
        filename: sha256(path)

        for filename, path in REPORTS.items()
    },

    "Completion_Date": completion
}

certificate_path = (
    ARCHIVE /
    "350_procurement_development_setup_certificate.json"
)

certificate_path.write_text(
    json.dumps(
        certificate,
        indent=4,
        default=str
    ),
    encoding="utf-8"
)

REPORTS[certificate_path.name] = certificate_path

log_path = (
    ARCHIVE /
    "351_procurement_development_setup_execution.log"
)

log_path.write_text(
    "\n".join(LOG),
    encoding="utf-8"
)

REPORTS[log_path.name] = log_path


# ============================================================
# 7. CONTROLLED EVIDENCE PUBLICATION
# ============================================================

publication_completed = False

if overall_passed:

    published = []

    try:

        require_names = set(
            OUTPUT_NAMES
        )

        if set(REPORTS) != require_names:

            raise RuntimeError(
                "Generated report inventory is incomplete."
            )

        existing = [
            name

            for name in REPORTS

            if (VALIDATION / name).exists()
        ]

        if existing:

            raise FileExistsError(
                "Existing canonical evidence detected: "
                + str(existing)
            )

        # Publish the technical certificate last.

        publication_order = [
            name

            for name in REPORTS

            if name != certificate_path.name
        ]

        publication_order.append(
            certificate_path.name
        )

        for filename in publication_order:

            source = REPORTS[filename]

            destination = (
                VALIDATION / filename
            )

            copy_exclusive(
                source,
                destination
            )

            published.append(
                destination
            )

            if sha256(destination) != sha256(source):

                raise RuntimeError(
                    "Evidence publication checksum "
                    f"mismatch: {filename}"
                )

        publication_completed = True

        log(
            "All development setup evidence "
            "published successfully."
        )

    except Exception as error:

        publication_completed = False

        log(
            f"Evidence publication failed: {error}"
        )

        for path in reversed(published):

            try:

                path.unlink(
                    missing_ok=True
                )

            except Exception as cleanup_error:

                log(
                    f"Evidence cleanup failed: "
                    f"{cleanup_error}"
                )

        try:

            if (
                development_created
                and PROCUREMENT_DEV_DB.exists()
            ):

                PROCUREMENT_DEV_DB.rename(
                    ARCHIVE /
                    "unpublished_development.db"
                )

                development_created = False

        except Exception as cleanup_error:

            log(
                "Development database cleanup failed: "
                f"{cleanup_error}"
            )

        certificate[
            "Status"
        ] = "FAILED - EVIDENCE PUBLICATION"

        certificate[
            "Technical_Validation_Passed"
        ] = False

        certificate[
            "Stage_4_7_4_3_2A_Technically_Completed"
        ] = False

        certificate[
            "Ready_For_Procurement_SQL_View_Development"
        ] = False

        certificate[
            "Evidence_Publication_Completed"
        ] = False

        certificate[
            "Development_Database_Created"
        ] = development_created

        certificate_path.write_text(
            json.dumps(
                certificate,
                indent=4,
                default=str
            ),
            encoding="utf-8"
        )

        log_path.write_text(
            "\n".join(LOG),
            encoding="utf-8"
        )

        print(
            "\nTECHNICAL CHECKS PASSED, "
            "BUT PUBLICATION FAILED."
        )

        print(
            "Do not proceed to Script 26B."
        )

        print(
            f"Run archive: {ARCHIVE}"
        )

        raise SystemExit(2)

else:

    log(
        "Failed execution retained in run archive."
    )

    log(
        "Previous canonical evidence was not overwritten."
    )

    log_path.write_text(
        "\n".join(LOG),
        encoding="utf-8"
    )


# ============================================================
# 8. FINAL EXECUTION SUMMARY
# ============================================================

print()
print("\n".join(summary))

print(
    f"Evidence Publication Completed: "
    f"{publication_completed}"
)

if overall_passed and publication_completed:

    print(
        "\nNEXT STAGE: "
        "4.7.4.3.2B - Procurement SQL View Development"
    )

else:

    print(
        "\nREVIEW REQUIRED BEFORE PROCEEDING"
    )

raise SystemExit(
    0
    if overall_passed and publication_completed
    else 1
)