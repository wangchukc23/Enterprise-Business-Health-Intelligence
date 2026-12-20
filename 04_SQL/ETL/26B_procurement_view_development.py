"""
Enterprise Business Health Intelligence

Stage 4.7.4.3.2B
Procurement SQL View Development - Preflight

Script: 26B_procurement_view_development.py
Version: 1.0

Production database: Read-only
Development database: Read-only during preflight
"""

from pathlib import Path
from datetime import datetime
import sqlite3
import hashlib
import json
import csv
import traceback


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"
VALIDATION = SQL_ROOT / "Validation"
DATABASE = SQL_ROOT / "Database"

PRODUCTION_DB = (
    DATABASE / "enterprise_business_health.db"
)

DEVELOPMENT_DB = (
    DATABASE / "Development" /
    "enterprise_business_health_procurement_dev.db"
)

FINANCE_DB = (
    DATABASE / "Development" /
    "enterprise_business_health_dev.db"
)

SALES_DB = (
    DATABASE / "Development" /
    "enterprise_business_health_sales_dev.db"
)

CERTIFICATE = (
    VALIDATION /
    "350_procurement_development_setup_certificate.json"
)

SPECIFICATIONS = (
    VALIDATION /
    "331_procurement_sql_view_specifications.csv"
)

DEPENDENCIES = (
    VALIDATION /
    "332_procurement_sql_view_dependencies.csv"
)

PLAN = (
    VALIDATION /
    "346_procurement_development_view_plan.csv"
)

EXPECTED_HASH = (
    "A5E569601036852E665055562091165D84"
    "D2B1209F49572C193BE2F50CB64264"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    DATABASE / "Backups" /
    "Procurement_View_Preflight_Runs" /
    RUN_ID
)

ARCHIVE.mkdir(
    parents=True,
    exist_ok=False
)

OUTPUT = (
    ARCHIVE /
    "procurement_view_implementation_contract.txt"
)

PROCUREMENT_TABLES = [
    "Supplier",
    "PurchaseRequisition",
    "PurchaseOrder",
    "PurchaseOrderLine",
    "GoodsReceipt",
    "GoodsReceiptLine",
    "PurchaseInvoice",
    "PurchaseInvoiceLine",
    "DisbursementPayment"
]

CONTROLS = []
LINES = []


# ============================================================
# 2. SUPPORTING FUNCTIONS
# ============================================================

def log(message):

    print(message, flush=True)
    LINES.append(str(message))


def section(title):

    log("")
    log("=" * 78)
    log(title)
    log("=" * 78)


def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(chunk)

    return digest.hexdigest().upper()


def require(name, condition):

    passed = bool(condition)

    CONTROLS.append({
        "Control": name,
        "Status": "PASS" if passed else "FAIL"
    })

    log(
        f"{'PASS' if passed else 'FAIL'}: {name}"
    )

    if not passed:

        raise RuntimeError(name)


def read_csv(path):

    with path.open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def open_read_only(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA query_only = ON"
    )

    return connection


def quote(identifier):

    return '"' + identifier.replace('"', '""') + '"'


def scalar(connection, sql):

    return connection.execute(sql).fetchone()[0]


def sidecars(path):

    return [
        Path(str(path) + suffix)

        for suffix in [
            "-wal",
            "-shm",
            "-journal"
        ]

        if Path(str(path) + suffix).exists()
    ]


# ============================================================
# 3. PREFLIGHT VALIDATION
# ============================================================

connection = None
initial_hashes = {}
success = False

try:

    section("PROCUREMENT SQL VIEW DEVELOPMENT PREFLIGHT")

    log(f"Run ID: {RUN_ID}")

    database_paths = {
        "Production": PRODUCTION_DB,
        "Procurement Development": DEVELOPMENT_DB,
        "Finance Development": FINANCE_DB,
        "Sales Development": SALES_DB
    }

    for label, path in database_paths.items():

        require(
            f"{label} database exists",
            path.is_file()
        )

        require(
            f"{label} has no SQLite sidecars",
            not sidecars(path)
        )

        initial_hashes[label] = sha256(path)

    require(
        "Production checksum matches certified baseline",
        initial_hashes["Production"] == EXPECTED_HASH
    )

    require(
        "Procurement development checksum matches baseline",
        initial_hashes["Procurement Development"]
        == EXPECTED_HASH
    )

    # --------------------------------------------------------
    # 3.1 Previous certification
    # --------------------------------------------------------

    section("SCRIPT 26A CERTIFICATION")

    require(
        "Development setup certificate exists",
        CERTIFICATE.is_file()
    )

    certificate = json.loads(
        CERTIFICATE.read_text(
            encoding="utf-8-sig"
        )
    )

    require(
        "Previous stage is 4.7.4.3.2A",
        certificate["Stage"] == "4.7.4.3.2A"
    )

    require(
        "Previous technical validation passed",
        certificate["Technical_Validation_Passed"] is True
    )

    require(
        "Ready for procurement SQL development",
        certificate[
            "Ready_For_Procurement_SQL_View_Development"
        ] is True
    )

    require(
        "Previous failed controls equal zero",
        certificate["Validation_Controls_Failed"] == 0
    )

    require(
        "Previous critical exceptions equal zero",
        certificate["Critical_Exceptions"] == 0
    )

    require(
        "Development checksum matches certificate",
        certificate["Procurement_Development_SHA256"]
        == initial_hashes["Procurement Development"]
    )

    require(
        "Production checksum matches certificate",
        certificate["Production_SHA256_After"]
        == initial_hashes["Production"]
    )

    log(
        "Previous run ID: "
        + certificate["Run_ID"]
    )

    # --------------------------------------------------------
    # 3.2 Verify previous evidence
    # --------------------------------------------------------

    section("PREVIOUS EVIDENCE VALIDATION")

    evidence = certificate[
        "Validation_Report_SHA256"
    ]

    require(
        "Development evidence register populated",
        bool(evidence)
    )

    for filename, expected in sorted(
        evidence.items()
    ):

        path = VALIDATION / Path(filename).name

        require(
            f"Evidence exists: {filename}",
            path.is_file()
        )

        require(
            f"Evidence checksum: {filename}",
            sha256(path) == expected.upper()
        )

    previous_evidence = certificate[
        "Previous_Evidence_SHA256"
    ]

    for path in [
        SPECIFICATIONS,
        DEPENDENCIES
    ]:

        require(
            f"Specification evidence exists: {path.name}",
            path.is_file()
        )

        matching_hashes = [
            value

            for name, value in previous_evidence.items()

            if Path(name).name == path.name
        ]

        require(
            f"Certified evidence registered: {path.name}",
            len(matching_hashes) == 1
        )

        require(
            f"Certified checksum matches: {path.name}",
            sha256(path) == matching_hashes[0].upper()
        )

    # --------------------------------------------------------
    # 3.3 Development database validation
    # --------------------------------------------------------

    section("DEVELOPMENT DATABASE VALIDATION")

    connection = open_read_only(
        DEVELOPMENT_DB
    )

    require(
        "Development connection is query-only",
        scalar(
            connection,
            "PRAGMA query_only"
        ) == 1
    )

    require(
        "SQLite integrity check passed",
        [
            row[0]

            for row in connection.execute(
                "PRAGMA integrity_check"
            )
        ] == ["ok"]
    )

    require(
        "No foreign key violations",
        not connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()
    )

    existing_views = {
        row["name"]: row["sql"]

        for row in connection.execute(
            """
            SELECT name, sql
            FROM sqlite_master
            WHERE type = 'view'
            """
        )
    }

    require(
        "Existing analytical views match certificate",
        set(existing_views)
        == set(certificate["Expected_Existing_Views"])
    )

    require(
        "Eight Finance views preserved",
        sum(
            name.startswith("vw_fin_")

            for name in existing_views
        ) == 8
    )

    require(
        "Twenty Sales views preserved",
        sum(
            name.startswith("vw_sales_")

            for name in existing_views
        ) == 20
    )

    require(
        "No procurement views created prematurely",
        not any(
            name.startswith("vw_prc_")

            for name in existing_views
        )
    )

    # --------------------------------------------------------
    # 3.4 Exact procurement schema
    # --------------------------------------------------------

    section("EXACT PROCUREMENT TABLE SCHEMA")

    total_records = 0
    total_attributes = 0

    for table in PROCUREMENT_TABLES:

        columns = connection.execute(
            f"PRAGMA table_info({quote(table)})"
        ).fetchall()

        require(
            f"{table}: schema available",
            bool(columns)
        )

        count = scalar(
            connection,
            f"SELECT COUNT(*) FROM {quote(table)}"
        )

        total_records += count
        total_attributes += len(columns)

        log("")
        log(f"TABLE: {table}")
        log(f"Records: {count:,}")

        for column in columns:

            log(
                f"  {column['name']} | "
                f"{column['type']} | "
                f"PK={column['pk']} | "
                f"NotNull={column['notnull']}"
            )

        foreign_keys = connection.execute(
            f"PRAGMA foreign_key_list({quote(table)})"
        ).fetchall()

        for fk in foreign_keys:

            log(
                f"  FK: {fk['from']} -> "
                f"{fk['table']}.{fk['to']}"
            )

    require(
        "Procurement records reconcile",
        total_records == 247407
    )

    require(
        "Procurement attributes reconcile",
        total_attributes == 95
    )

    # --------------------------------------------------------
    # 3.5 Exact SQL view specifications
    # --------------------------------------------------------

    section("CERTIFIED PROCUREMENT VIEW SPECIFICATIONS")

    specifications = read_csv(
        SPECIFICATIONS
    )

    dependencies = read_csv(
        DEPENDENCIES
    )

    plan = read_csv(PLAN)

    require(
        "Twenty procurement specifications available",
        len(specifications) == 20
    )

    require(
        "Forty view dependencies available",
        len(dependencies) == 40
    )

    require(
        "Twenty development plan records available",
        len(plan) == 20
    )

    require(
        "Procurement view names match certificate",
        {
            row["View_Name"]

            for row in specifications
        } == set(
            certificate["Expected_Procurement_Views"]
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

    for row in specifications:

        log("")
        log("-" * 78)

        for field, value in row.items():

            log(f"{field}: {value}")

    # --------------------------------------------------------
    # 3.6 Dependency definitions
    # --------------------------------------------------------

    section("PROCUREMENT VIEW DEPENDENCIES")

    for row in dependencies:

        log(
            json.dumps(
                row,
                ensure_ascii=False
            )
        )

    # --------------------------------------------------------
    # 3.7 Calculation and reconciliation report schemas
    # --------------------------------------------------------

    section("CALCULATION AND RECONCILIATION CONTRACTS")

    report_numbers = [
        320, 323, 324, 325,
        326, 327, 328, 333, 335
    ]

    for number in report_numbers:

        matches = list(
            VALIDATION.glob(
                f"{number}_*.csv"
            )
        )

        require(
            f"Report {number} uniquely identified",
            len(matches) == 1
        )

        path = matches[0]

        expected_hashes = [
            value

            for name, value in previous_evidence.items()

            if Path(name).name == path.name
        ]

        require(
            f"Report {number} checksum registered",
            len(expected_hashes) == 1
        )

        require(
            f"Report {number} checksum matches",
            sha256(path) == expected_hashes[0].upper()
        )

        records = read_csv(path)

        log("")
        log(f"REPORT: {path.name}")
        log(f"Records: {len(records):,}")

        if records:

            log(
                "Columns: "
                + " | ".join(records[0].keys())
            )

            # Include all metric definitions and aggregate
            # reconciliations, but not individual transactions.

            if number in [320, 333, 335]:

                for row in records:

                    log(
                        json.dumps(
                            row,
                            ensure_ascii=False
                        )
                    )

    # --------------------------------------------------------
    # 3.8 Final database preservation
    # --------------------------------------------------------

    connection.close()
    connection = None

    section("DATABASE PRESERVATION")

    for label, path in database_paths.items():

        require(
            f"{label} database unchanged",
            sha256(path) == initial_hashes[label]
        )

    success = True

except Exception as error:

    log("")
    log("PREFLIGHT FAILED")
    log(str(error))
    log(traceback.format_exc())

finally:

    if connection is not None:

        connection.close()

    section("FINAL PREFLIGHT STATUS")

    passed = sum(
        row["Status"] == "PASS"

        for row in CONTROLS
    )

    failed = sum(
        row["Status"] == "FAIL"

        for row in CONTROLS
    )

    log(f"Controls assessed: {len(CONTROLS)}")
    log(f"Controls passed: {passed}")
    log(f"Controls failed: {failed}")
    log(f"Preflight passed: {success}")
    log("Procurement views created: 0")
    log("Production views created: 0")
    log("Procurement KPIs certified: 0")
    log("SQL implementation completed: False")

    OUTPUT.write_text(
        "\n".join(LINES),
        encoding="utf-8"
    )

    print("")
    print(f"Implementation contract: {OUTPUT}")

    raise SystemExit(
        0 if success else 1
    )