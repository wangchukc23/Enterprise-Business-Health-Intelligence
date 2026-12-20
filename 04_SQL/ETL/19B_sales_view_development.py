"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
===============================================================
Stage 4.7.3.3.2B
Sales SQL Analytical View Development

Script:
    19B_sales_view_development.py

Version:
    1.0

Objectives:
    1. Verify the certified Script 19A development baseline.
    2. Protect the production and financial development databases.
    3. Create 20 provisional sales analytical SQL views.
    4. Preserve the eight existing financial analytical views.
    5. Validate analytical grains and monetary precision.
    6. Prevent parent-measure duplication.
    7. Generate SQL files and technical validation reports.

Dependencies:
    Python standard library only.

Production database:
    No write operations permitted.

Business metric approval:
    Not granted by this script.

Production promotion:
    Not authorised by this script.
===============================================================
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
from decimal import Decimal, getcontext


# =============================================================
# 1. PROJECT CONFIGURATION
# =============================================================

getcontext().prec = 100

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"
DATABASE = SQL_ROOT / "Database"
VALIDATION = SQL_ROOT / "Validation"

PRODUCTION = (
    DATABASE / "enterprise_business_health.db"
)

DEVELOPMENT = (
    DATABASE
    / "Development"
    / "enterprise_business_health_sales_dev.db"
)

FINANCIAL_DEVELOPMENT = (
    DATABASE
    / "Development"
    / "enterprise_business_health_dev.db"
)

BACKUPS = DATABASE / "Backups"

VIEW_DIR = (
    SQL_ROOT
    / "Views"
    / "02_Sales_Customer_Management"
)

BASELINE_FILE = (
    VALIDATION
    / "194_sales_development_baseline.json"
)

PRECISION_FILE = (
    VALIDATION
    / "179_sales_monetary_precision_assessment.csv"
)

RELATIONSHIP_FILE = (
    VALIDATION
    / "181_sales_analytical_join_validation.csv"
)

VIEW_REGISTER_FILE = (
    VALIDATION
    / "188_proposed_sales_sql_view_register.csv"
)

for folder in [VALIDATION, BACKUPS, VIEW_DIR]:
    folder.mkdir(parents=True, exist_ok=True)


# =============================================================
# 2. EXECUTION CONFIGURATION
# =============================================================

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

START_TIME = datetime.now()

EXPECTED_HASH = (
    "794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0"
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

BACKUP_FILE = (
    BACKUPS
    / f"before_sales_view_development_{RUN_ID}.db"
)

WORKING_FILE = (
    DEVELOPMENT.parent
    / f".sales_working_{RUN_ID}.db"
)

OUTPUTS = {
    "inventory":
        VALIDATION
        / "201_sales_sql_view_inventory.csv",

    "controls":
        VALIDATION
        / "202_sales_view_development_controls.csv",

    "grain":
        VALIDATION
        / "203_sales_view_grain_validation.csv",

    "monetary":
        VALIDATION
        / "204_sales_view_monetary_reconciliation.csv",

    "dependencies":
        VALIDATION
        / "205_sales_view_dependency_validation.csv",

    "exceptions":
        VALIDATION
        / "206_sales_view_development_exceptions.csv",

    "summary":
        VALIDATION
        / "207_sales_view_development_summary.txt",

    "log":
        VALIDATION
        / "208_sales_view_development_execution.log"
}

controls = []
exceptions = []
inventory = []
grain_results = []
monetary_results = []
dependency_results = []

definitions = {}

production_hash_before = None
production_hash_after = None

financial_hash_before = None
financial_hash_after = None

development_hash_before = None
development_hash_after = None

connection = None

published = False
execution_completed = False
reports_generated = False

phase = "Initialisation"


# =============================================================
# 3. SUPPORT FUNCTIONS
# =============================================================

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


def issue(priority, area, message):

    exceptions.append({
        "Run_ID": RUN_ID,
        "Phase": phase,
        "Priority": priority,
        "Area": area,
        "Issue": str(message)
    })

    log(f"{priority.upper()}: {area}: {message}")


def check(name, expected, actual):

    passed = expected == actual

    controls.append({
        "Run_ID": RUN_ID,
        "Phase": phase,
        "Validation_Control": name,
        "Expected_Result": str(expected),
        "Actual_Result": str(actual),
        "Passed": passed
    })

    if passed:
        log(f"PASS: {name}")

    else:
        message = (
            f"Expected {expected}; "
            f"received {actual}"
        )

        issue("Critical", name, message)

        raise RuntimeError(
            f"{name}: {message}"
        )


def qi(value):

    return '"' + str(value).replace('"', '""') + '"'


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

        for suffix in [
            "-journal",
            "-wal",
            "-shm"
        ]

        if Path(str(path) + suffix).exists()
    ]


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def write_csv(path, rows, default_fields):

    fields = list(default_fields)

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


def write_text(path, content):

    temporary = path.with_suffix(
        path.suffix + ".tmp"
    )

    temporary.write_text(
        content,
        encoding="utf-8"
    )

    os.replace(temporary, path)


def scalar(sql, parameters=()):

    return connection.execute(
        sql,
        parameters
    ).fetchone()[0]


def table_count(table):

    return scalar(
        f"SELECT COUNT(*) FROM {qi(table)}"
    )


def columns(table):

    return [
        row[1]

        for row in connection.execute(
            f"PRAGMA table_info({qi(table)})"
        )
    ]


def view_inventory():

    return dict(
        connection.execute("""
            SELECT name, sql
            FROM sqlite_master
            WHERE type = 'view'
        """).fetchall()
    )


def table_schema():

    return connection.execute("""
        SELECT type, name, tbl_name, sql
        FROM sqlite_master
        WHERE type IN ('table', 'index', 'trigger')
          AND name NOT GLOB 'sqlite_*'
        ORDER BY type, name
    """).fetchall()


def database_integrity():

    return [
        row[0]

        for row in connection.execute(
            "PRAGMA integrity_check"
        )
    ]


def foreign_key_violations():

    return sum(
        1

        for _ in connection.execute(
            "PRAGMA foreign_key_check"
        )
    )


def business_tables():

    return [
        row[0]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT GLOB 'sqlite_*'
              AND name NOT GLOB 'audit_*'
            ORDER BY name
        """)
    ]


def money(expression):

    return (
        "CAST(ROUND("
        f"CAST({expression} AS REAL) * 100"
        ", 0) AS INTEGER)"
    )


def quantity(expression):

    return f"CAST({expression} AS REAL)"


def date_year(expression):

    return (
        f"CAST(strftime('%Y', {expression}) "
        "AS INTEGER)"
    )


def date_month(expression):

    return (
        f"CAST(strftime('%m', {expression}) "
        "AS INTEGER)"
    )


def money_columns(table, alias):

    result = []

    for field in monetary_fields.get(table, []):

        result.append(
            f"{money(f'{alias}.{qi(field)}')} "
            f"AS {qi(field + 'Minor')}"
        )

    return result


def source_projection(table, alias):

    return ",\n        ".join(
        [f"{alias}.*"]
        + money_columns(table, alias)
    )


def register_view(
    name,
    source_table,
    keys,
    select_sql,
    dependencies=None,
    expected_rows=None
):

    if name in definitions:
        raise RuntimeError(
            f"Duplicate view definition: {name}"
        )

    definitions[name] = {
        "source_table": source_table,
        "keys": keys,
        "sql": (
            f"CREATE VIEW {qi(name)} AS\n"
            + select_sql.strip().rstrip(";")
            + ";"
        ),
        "dependencies": dependencies or [],
        "expected_rows": expected_rows
    }


def grouped_count(table, expressions):

    grouping = ", ".join(expressions)

    return scalar(f"""
        SELECT COUNT(*)
        FROM (
            SELECT {grouping}
            FROM {qi(table)}
            GROUP BY {grouping}
        )
    """)


def exact_minor_total(table, field):

    total = 0

    for (value,) in connection.execute(
        f"SELECT {qi(field)} FROM {qi(table)}"
    ):

        if value is None:
            continue

        amount = Decimal(str(value)) * 100

        if not amount.is_finite():
            raise RuntimeError(
                f"Nonfinite amount: {table}.{field}"
            )

        if amount != amount.to_integral_value():
            raise RuntimeError(
                f"Nonintegral minor amount: "
                f"{table}.{field}: {value}"
            )

        total += int(amount)

    return total


def validate_monetary_field(
    source_table,
    source_field,
    view,
    view_field
):

    expected = exact_minor_total(
        source_table,
        source_field
    )

    actual = scalar(f"""
        SELECT COALESCE(
            SUM({qi(view_field)}), 0
        )
        FROM {qi(view)}
    """)

    invalid_storage = scalar(f"""
        SELECT COUNT(*)
        FROM {qi(view)}
        WHERE {qi(view_field)} IS NOT NULL
          AND typeof({qi(view_field)}) <> 'integer'
    """)

    check(
        f"{view}.{view_field}: exact aggregation",
        expected,
        actual
    )

    check(
        f"{view}.{view_field}: integer storage",
        0,
        invalid_storage
    )

    monetary_results.append({
        "Run_ID": RUN_ID,
        "Source_Table": source_table,
        "Source_Field": source_field,
        "View_Name": view,
        "View_Field": view_field,
        "Source_Total_Minor": expected,
        "View_Total_Minor": actual,
        "Difference_Minor": actual - expected,
        "Invalid_Integer_Values": invalid_storage,
        "Scale_Multiplier": 100,
        "Validation_Passed": True,
        "Business_Aggregation_Approved": False
    })


# =============================================================
# 4. MAIN EXECUTION
# =============================================================

try:

    OUTPUTS["log"].write_text(
        "",
        encoding="utf-8"
    )

    log("=" * 70)
    log("SALES SQL ANALYTICAL VIEW DEVELOPMENT")
    log(f"Run ID: {RUN_ID}")
    log("=" * 70)

    write_text(
        OUTPUTS["summary"],
        f"Run ID: {RUN_ID}\n"
        "Status: IN PROGRESS - NOT CERTIFIED\n"
    )


    # =========================================================
    # 5. PREREQUISITE VALIDATION
    # =========================================================

    phase = "Prerequisite validation"

    required_files = [
        PRODUCTION,
        DEVELOPMENT,
        FINANCIAL_DEVELOPMENT,
        BASELINE_FILE,
        PRECISION_FILE,
        RELATIONSHIP_FILE,
        VIEW_REGISTER_FILE
    ]

    for path in required_files:

        check(
            f"Required file exists: {path.name}",
            True,
            path.is_file()
        )

    check(
        "Distinct database paths",
        3,
        len({
            PRODUCTION.resolve(),
            DEVELOPMENT.resolve(),
            FINANCIAL_DEVELOPMENT.resolve()
        })
    )

    for path in [
        PRODUCTION,
        DEVELOPMENT,
        FINANCIAL_DEVELOPMENT
    ]:

        check(
            f"{path.name}: sidecars absent",
            [],
            sidecars(path)
        )

    baseline = json.loads(
        BASELINE_FILE.read_text(
            encoding="utf-8-sig"
        )
    )

    check(
        "Script 19A baseline certified",
        True,
        baseline["Development_Baseline_Certified"]
    )

    check(
        "Script 19A development readiness",
        True,
        baseline["Ready_For_Sales_View_Development"]
    )

    check(
        "Script 19A critical exceptions",
        0,
        baseline["Critical_Exceptions"]
    )

    check(
        "Script 19A failed controls",
        0,
        baseline["Validation_Controls_Failed"]
    )

    check(
        "Baseline production checksum",
        EXPECTED_HASH,
        baseline["Production_SHA256"]
    )

    check(
        "Baseline development checksum",
        EXPECTED_HASH,
        baseline["Development_Baseline_SHA256"]
    )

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
        "Certified production database checksum",
        EXPECTED_HASH,
        production_hash_before
    )

    check(
        "Certified sales development checksum",
        EXPECTED_HASH,
        development_hash_before
    )

    check(
        "Financial development checksum preserved",
        baseline["Previous_Financial_Development_SHA256"],
        financial_hash_before
    )

    evidence_hashes = {
        path: sha256_file(path)

        for path in [
            BASELINE_FILE,
            PRECISION_FILE,
            RELATIONSHIP_FILE,
            VIEW_REGISTER_FILE
        ]
    }

    previous_evidence = baseline[
        "Previous_Evidence_SHA256"
    ]

    for path in [
        PRECISION_FILE,
        RELATIONSHIP_FILE,
        VIEW_REGISTER_FILE
    ]:

        check(
            f"{path.name}: certified evidence checksum",
            previous_evidence[path.name],
            evidence_hashes[path]
        )

    check(
        "Available disk space",
        True,
        shutil.disk_usage(
            DEVELOPMENT.parent
        ).free >= DEVELOPMENT.stat().st_size * 3
    )

    check(
        "Backup destination available",
        False,
        BACKUP_FILE.exists()
    )

    check(
        "Working database destination available",
        False,
        WORKING_FILE.exists()
    )


    # =========================================================
    # 6. VALIDATED PRECISION REGISTER
    # =========================================================

    phase = "Monetary precision evidence"

    precision_rows = read_csv(
        PRECISION_FILE
    )

    check(
        "Monetary mappings",
        42,
        len(precision_rows)
    )

    monetary_fields = {}

    for row in precision_rows:

        table = row["Table_Name"]
        field = row["Column_Name"]

        check(
            f"{table}.{field}: integer compatibility",
            "True",
            row["Exact_Integer_Compatible"]
        )

        check(
            f"{table}.{field}: SQLite compatibility",
            "True",
            row["SQLite_Conversion_Compatible"]
        )

        check(
            f"{table}.{field}: scale multiplier",
            100,
            int(row["Scale_Multiplier"])
        )

        check(
            f"{table}.{field}: conversion failures",
            0,
            int(row["SQLite_Conversion_Failures"])
        )

        monetary_fields.setdefault(
            table, []
        ).append(field)

    check(
        "Unique monetary mappings",
        42,
        len({
            (table, field)

            for table, fields in monetary_fields.items()
            for field in fields
        })
    )


    # =========================================================
    # 7. VALIDATED RELATIONSHIP REGISTER
    # =========================================================

    phase = "Relationship evidence"

    relationship_rows = read_csv(
        RELATIONSHIP_FILE
    )

    check(
        "Analytical relationships",
        22,
        len(relationship_rows)
    )

    check(
        "Technically incompatible relationships",
        0,
        sum(
            row["Technical_Join_Compatible"] != "True"
            for row in relationship_rows
        )
    )

    check(
        "Unmatched populated relationship keys",
        0,
        sum(
            int(row["Unmatched_Child_Keys"])
            for row in relationship_rows
        )
    )

    check(
        "Fan-out risk relationships",
        15,
        sum(
            int(row["Maximum_Children_Per_Parent"]) > 1
            for row in relationship_rows
        )
    )

    check(
        "Declared analytical foreign keys",
        17,
        sum(
            row["Declared_Database_Foreign_Key"] == "True"
            for row in relationship_rows
        )
    )


    # =========================================================
    # 8. PROPOSED SQL VIEW REGISTER
    # =========================================================

    phase = "View register evidence"

    proposed_views = sorted(
        read_csv(VIEW_REGISTER_FILE),
        key=lambda row: int(
            row["Proposed_Creation_Order"]
        )
    )

    check(
        "Proposed view count",
        20,
        len(proposed_views)
    )

    check(
        "Proposed view names unique",
        20,
        len({
            row["View_Name"]
            for row in proposed_views
        })
    )

    check(
        "Proposed creation sequence",
        list(range(1, 21)),
        [
            int(row["Proposed_Creation_Order"])
            for row in proposed_views
        ]
    )

    expected_view_names = [
        row["View_Name"]
        for row in proposed_views
    ]

    check(
        "Prerequisite run consistency",
        {baseline["Script_18_Run_ID"]},
        {
            row["Run_ID"]

            for row in (
                precision_rows
                + relationship_rows
                + proposed_views
            )
        }
    )

    check(
        "All proposed source tables available",
        20,
        sum(
            row["Source_Tables_Available"] == "True"
            for row in proposed_views
        )
    )


    # =========================================================
    # 9. BACKUP AND WORKING DATABASE
    # =========================================================

    phase = "Protected working database setup"

    shutil.copyfile(
        DEVELOPMENT,
        BACKUP_FILE
    )

    check(
        "Development backup checksum",
        EXPECTED_HASH,
        sha256_file(BACKUP_FILE)
    )

    shutil.copyfile(
        DEVELOPMENT,
        WORKING_FILE
    )

    check(
        "Working database checksum",
        EXPECTED_HASH,
        sha256_file(WORKING_FILE)
    )

    connection = sqlite3.connect(
        WORKING_FILE,
        timeout=120,
        isolation_level=None
    )

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    connection.execute(
        "PRAGMA busy_timeout = 120000"
    )

    connection.execute(
        "PRAGMA journal_mode = DELETE"
    )

    check(
        "Working database integrity",
        ["ok"],
        database_integrity()
    )

    check(
        "Working database foreign-key violations",
        0,
        foreign_key_violations()
    )

    original_schema = table_schema()

    original_views = view_inventory()

    check(
        "Original financial view inventory",
        set(EXPECTED_FINANCIAL_VIEWS),
        set(original_views)
    )

    tables = business_tables()

    check(
        "Enterprise business tables",
        82,
        len(tables)
    )

    original_counts = {
        table: table_count(table)
        for table in tables
    }

    check(
        "Enterprise business records",
        2270230,
        sum(original_counts.values())
    )

    check(
        "Enterprise business attributes",
        922,
        sum(
            len(columns(table))
            for table in tables
        )
    )

    for table, fields in monetary_fields.items():

        check(
            f"{table}: monetary source fields available",
            True,
            set(fields).issubset(
                set(columns(table))
            )
        )


    # =========================================================
    # 10. REVALIDATE ALL ANALYTICAL RELATIONSHIPS
    # =========================================================

    phase = "Analytical relationship revalidation"

    for row in relationship_rows:

        parent = row["Parent_Table"]
        parent_key = row["Parent_Key"]

        child = row["Child_Table"]
        child_key = row["Child_Key"]

        unmatched = scalar(f"""
            SELECT COUNT(*)
            FROM {qi(child)} AS c

            LEFT JOIN {qi(parent)} AS p
              ON c.{qi(child_key)}
               = p.{qi(parent_key)}

            WHERE c.{qi(child_key)} IS NOT NULL
              AND TRIM(c.{qi(child_key)}) <> ''
              AND p.{qi(parent_key)} IS NULL
        """)

        check(
            f"{parent} -> {child}: unmatched keys",
            0,
            unmatched
        )


    # =========================================================
    # 11. DEFINE SALES ANALYTICAL VIEWS
    # =========================================================

    phase = "SQL view definition"


    # ---------------------------------------------------------
    # VIEW 01: CUSTOMER MASTER
    # Grain: CustomerID
    # ---------------------------------------------------------

    register_view(
        "vw_sales_customer",
        "Customer",
        ["CustomerID"],
        f"""
        SELECT
            c.CustomerID,
            c.CustomerName,
            c.CustomerSegment,
            c.Industry,
            c.Region,
            c.City,
            c.State,
            c.Country,
            c.CustomerSince,
            c.SalesRepEmployeeID,
            c.PaymentTerms,
            c.IsActive,
            c.CreditLimit,
            {money("c.CreditLimit")} AS CreditLimitMinor
        FROM Customer AS c
        """,
        expected_rows=220
    )


    # ---------------------------------------------------------
    # VIEW 02: SALES ORDER HEADER
    # Grain: SalesOrderID
    # ---------------------------------------------------------

    register_view(
        "vw_sales_order_header",
        "SalesOrder",
        ["SalesOrderID"],
        f"""
        SELECT
            {source_projection("SalesOrder", "o")},
            c.CustomerName,
            c.CustomerSegment,
            c.Region,
            c.Industry,
            {date_year("o.OrderDate")} AS CalendarYear,
            {date_month("o.OrderDate")} AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM SalesOrder AS o

        LEFT JOIN vw_sales_customer AS c
          ON o.CustomerID = c.CustomerID
        """,
        dependencies=[
            "vw_sales_customer"
        ],
        expected_rows=5819
    )


    # ---------------------------------------------------------
    # VIEW 03: SALES ORDER LINE
    # Grain: SalesOrderLineID
    # ---------------------------------------------------------

    register_view(
        "vw_sales_order_line",
        "SalesOrderLine",
        ["SalesOrderLineID"],
        f"""
        SELECT
            {source_projection("SalesOrderLine", "l")},
            o.OrderDate,
            o.RequestedDeliveryDate,
            o.CustomerID,
            o.CustomerSegment,
            o.Region,
            o.Status AS OrderStatus,
            o.CalendarYear,
            o.CalendarMonth,
            o.SalesRepEmployeeID,
            o.CostCenterID,
            CASE
                WHEN i.ItemID IS NULL THEN 0
                ELSE 1
            END AS ItemMatched,
            'Provisional' AS ReportingStatus
        FROM SalesOrderLine AS l

        LEFT JOIN vw_sales_order_header AS o
          ON l.SalesOrderID = o.SalesOrderID

        LEFT JOIN Item AS i
          ON l.ItemID = i.ItemID
        """,
        dependencies=[
            "vw_sales_order_header"
        ],
        expected_rows=22269
    )


    # ---------------------------------------------------------
    # VIEW 04: SALES INVOICE HEADER
    # Grain: SalesInvoiceID
    # ---------------------------------------------------------

    register_view(
        "vw_sales_invoice_header",
        "SalesInvoice",
        ["SalesInvoiceID"],
        f"""
        SELECT
            {source_projection("SalesInvoice", "i")},
            c.CustomerName,
            c.CustomerSegment,
            c.Region,
            {date_year("i.InvoiceDate")} AS CalendarYear,
            {date_month("i.InvoiceDate")} AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM SalesInvoice AS i

        LEFT JOIN vw_sales_customer AS c
          ON i.CustomerID = c.CustomerID
        """,
        dependencies=[
            "vw_sales_customer"
        ],
        expected_rows=20914
    )


    # ---------------------------------------------------------
    # VIEW 05: SALES INVOICE LINE
    # Grain: SalesInvoiceLineID
    # ---------------------------------------------------------

    register_view(
        "vw_sales_invoice_line",
        "SalesInvoiceLine",
        ["SalesInvoiceLineID"],
        f"""
        SELECT
            {source_projection("SalesInvoiceLine", "l")},
            i.InvoiceDate,
            i.CustomerID,
            i.SalesOrderID,
            i.CustomerSegment,
            i.Region,
            i.Status AS InvoiceStatus,
            i.CalendarYear,
            i.CalendarMonth,
            CASE
                WHEN p.ItemID IS NULL THEN 0
                ELSE 1
            END AS ItemMatched,
            'Provisional' AS ReportingStatus
        FROM SalesInvoiceLine AS l

        LEFT JOIN vw_sales_invoice_header AS i
          ON l.SalesInvoiceID = i.SalesInvoiceID

        LEFT JOIN Item AS p
          ON l.ItemID = p.ItemID
        """,
        dependencies=[
            "vw_sales_invoice_header"
        ],
        expected_rows=27933
    )


    # ---------------------------------------------------------
    # VIEW 06: SHIPMENT LINE
    # Grain: ShipmentLineID
    # ---------------------------------------------------------

    register_view(
        "vw_sales_shipment_line",
        "ShipmentLine",
        ["ShipmentLineID"],
        f"""
        SELECT
            {source_projection("ShipmentLine", "l")},
            s.SalesOrderID,
            s.ShipmentDate,
            s.DeliveryDate,
            s.WarehouseID,
            s.Status AS ShipmentStatus,
            o.CustomerID,
            o.OrderDate,
            o.RequestedDeliveryDate,
            o.ItemID AS OrderedItemID,
            CASE
                WHEN l.ItemID = o.ItemID THEN 1
                ELSE 0
            END AS OrderItemMatched,
            'Provisional' AS ReportingStatus
        FROM ShipmentLine AS l

        LEFT JOIN Shipment AS s
          ON l.ShipmentID = s.ShipmentID

        LEFT JOIN vw_sales_order_line AS o
          ON l.SalesOrderLineID = o.SalesOrderLineID
        """,
        dependencies=[
            "vw_sales_order_line"
        ],
        expected_rows=27503
    )


    # ---------------------------------------------------------
    # VIEW 07: ORDER FULFILMENT
    # Grain: SalesOrderLineID
    # ---------------------------------------------------------

    register_view(
        "vw_sales_order_fulfilment",
        "SalesOrderLine",
        ["SalesOrderLineID"],
        """
        WITH shipment_aggregation AS (

            SELECT
                SalesOrderLineID,
                COUNT(*) AS ShipmentLineCount,
                COUNT(DISTINCT ShipmentID)
                    AS ShipmentCount,

                SUM(
                    CAST(QuantityShipped AS REAL)
                ) AS ShippedQuantity,

                SUM(ExtendedStandardCostMinor)
                    AS ShippedStandardCostMinor,

                MIN(ShipmentDate)
                    AS FirstShipmentDate,

                MAX(ShipmentDate)
                    AS LastShipmentDate,

                MAX(DeliveryDate)
                    AS LastObservedDeliveryDate

            FROM vw_sales_shipment_line

            GROUP BY SalesOrderLineID

        ),

        fulfilment AS (

            SELECT
                o.SalesOrderLineID,
                o.SalesOrderID,
                o.CustomerID,
                o.ItemID,
                o.OrderDate,
                o.RequestedDeliveryDate,
                o.OrderStatus,
                o.CalendarYear,
                o.CalendarMonth,

                CAST(o.Quantity AS REAL)
                    AS OrderedQuantity,

                COALESCE(s.ShippedQuantity, 0)
                    AS ShippedQuantity,

                COALESCE(s.ShipmentLineCount, 0)
                    AS ShipmentLineCount,

                COALESCE(s.ShipmentCount, 0)
                    AS ShipmentCount,

                COALESCE(
                    s.ShippedStandardCostMinor, 0
                ) AS ShippedStandardCostMinor,

                s.FirstShipmentDate,
                s.LastShipmentDate,
                s.LastObservedDeliveryDate

            FROM vw_sales_order_line AS o

            LEFT JOIN shipment_aggregation AS s
              ON o.SalesOrderLineID
               = s.SalesOrderLineID

        )

        SELECT
            *,

            MAX(
                OrderedQuantity - ShippedQuantity,
                0
            ) AS UnshippedQuantity,

            CASE

                WHEN OrderedQuantity <= 0
                    THEN 'Nonpositive order quantity'

                WHEN ShipmentLineCount = 0
                    THEN 'No observed shipment'

                WHEN ShippedQuantity >
                     OrderedQuantity + 0.000001
                    THEN 'Overshipped'

                WHEN ShippedQuantity >=
                     OrderedQuantity - 0.000001
                    THEN 'Fully shipped'

                ELSE 'Partially shipped'

            END AS FulfilmentClassification,

            CASE

                WHEN OrderedQuantity > 0

                THEN ROUND(
                    100.0 *
                    MIN(
                        ShippedQuantity,
                        OrderedQuantity
                    ) / OrderedQuantity,
                    6
                )

                ELSE NULL

            END AS DiagnosticFulfilmentPct,

            'Item-level diagnostic only'
                AS QuantityAggregationScope,

            'Provisional' AS ReportingStatus

        FROM fulfilment
        """,
        dependencies=[
            "vw_sales_order_line",
            "vw_sales_shipment_line"
        ],
        expected_rows=22269
    )


    # ---------------------------------------------------------
    # VIEW 08: SALES RETURN LINE
    # Grain: SalesReturnLineID
    # ---------------------------------------------------------

    register_view(
        "vw_sales_return_line",
        "SalesReturnLine",
        ["SalesReturnLineID"],
        f"""
        SELECT
            {source_projection("SalesReturnLine", "l")},
            r.ReturnDate,
            r.CustomerID,
            r.SalesOrderID,
            r.WarehouseID,
            r.ReasonCode,
            r.Status AS ReturnStatus,
            s.ShipmentDate,
            s.ItemID AS ShippedItemID,

            CASE
                WHEN l.ItemID = s.ItemID THEN 1
                ELSE 0
            END AS ShipmentItemMatched,

            'Provisional' AS ReportingStatus

        FROM SalesReturnLine AS l

        LEFT JOIN SalesReturn AS r
          ON l.SalesReturnID = r.SalesReturnID

        LEFT JOIN vw_sales_shipment_line AS s
          ON l.ShipmentLineID = s.ShipmentLineID
        """,
        dependencies=[
            "vw_sales_shipment_line"
        ],
        expected_rows=637
    )


    # ---------------------------------------------------------
    # VIEW 09: SHIPMENT RETURN SUMMARY
    # Grain: ShipmentLineID
    # ---------------------------------------------------------

    register_view(
        "vw_sales_shipment_return_summary",
        "ShipmentLine",
        ["ShipmentLineID"],
        """
        WITH return_aggregation AS (

            SELECT
                ShipmentLineID,

                COUNT(*) AS ReturnLineCount,

                SUM(
                    CAST(QuantityReturned AS REAL)
                ) AS ReturnedQuantity,

                SUM(ExtendedStandardCostMinor)
                    AS ReturnedStandardCostMinor,

                MIN(ReturnDate)
                    AS FirstReturnDate,

                MAX(ReturnDate)
                    AS LastReturnDate

            FROM vw_sales_return_line

            GROUP BY ShipmentLineID

        )

        SELECT
            s.ShipmentLineID,
            s.ShipmentID,
            s.SalesOrderLineID,
            s.SalesOrderID,
            s.CustomerID,
            s.ItemID,
            s.ShipmentDate,
            s.DeliveryDate,

            CAST(s.QuantityShipped AS REAL)
                AS ShippedQuantity,

            COALESCE(r.ReturnedQuantity, 0)
                AS ReturnedQuantity,

            COALESCE(r.ReturnLineCount, 0)
                AS ReturnLineCount,

            s.ExtendedStandardCostMinor
                AS ShippedStandardCostMinor,

            COALESCE(
                r.ReturnedStandardCostMinor, 0
            ) AS ReturnedStandardCostMinor,

            r.FirstReturnDate,
            r.LastReturnDate,

            CASE

                WHEN CAST(
                    s.QuantityShipped AS REAL
                ) > 0

                THEN ROUND(

                    100.0 *
                    COALESCE(
                        r.ReturnedQuantity, 0
                    ) /

                    CAST(
                        s.QuantityShipped AS REAL
                    ),

                    6
                )

                ELSE NULL

            END AS DiagnosticReturnPct,

            'Shipment-line diagnostic only'
                AS QuantityAggregationScope,

            'Provisional' AS ReportingStatus

        FROM vw_sales_shipment_line AS s

        LEFT JOIN return_aggregation AS r
          ON s.ShipmentLineID = r.ShipmentLineID
        """,
        dependencies=[
            "vw_sales_shipment_line",
            "vw_sales_return_line"
        ],
        expected_rows=27503
    )


    # ---------------------------------------------------------
    # VIEW 10: CREDIT MEMO HEADER
    # Grain: CreditMemoID
    # ---------------------------------------------------------

    register_view(
        "vw_sales_credit_memo",
        "CreditMemo",
        ["CreditMemoID"],
        f"""
        SELECT
            {source_projection("CreditMemo", "c")},
            {date_year("c.CreditMemoDate")}
                AS CalendarYear,
            {date_month("c.CreditMemoDate")}
                AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM CreditMemo AS c
        """,
        expected_rows=612
    )


    # ---------------------------------------------------------
    # VIEW 11: CUSTOMER REFUND
    # Grain: CustomerRefundID
    # ---------------------------------------------------------

    register_view(
        "vw_sales_customer_refund",
        "CustomerRefund",
        ["CustomerRefundID"],
        f"""
        SELECT
            {source_projection("CustomerRefund", "r")},
            {date_year("r.RefundDate")}
                AS CalendarYear,
            {date_month("r.RefundDate")}
                AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM CustomerRefund AS r
        """,
        expected_rows=222
    )


    # ---------------------------------------------------------
    # VIEW 12: SERVICE BILLING
    # Grain: ServiceBillingLineID
    # ---------------------------------------------------------

    register_view(
        "vw_sales_service_billing",
        "ServiceBillingLine",
        ["ServiceBillingLineID"],
        f"""
        SELECT
            {source_projection("ServiceBillingLine", "b")},
            e.CustomerID,
            e.SalesOrderID,
            e.ItemID,
            e.Status AS EngagementStatus,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM ServiceBillingLine AS b

        LEFT JOIN ServiceEngagement AS e
          ON b.ServiceEngagementID
           = e.ServiceEngagementID
        """,
        expected_rows=439
    )


    # ---------------------------------------------------------
    # VIEW 13: SERVICE TIME
    # Grain: ServiceTimeEntryID
    # ---------------------------------------------------------

    register_view(
        "vw_sales_service_time",
        "ServiceTimeEntry",
        ["ServiceTimeEntryID"],
        f"""
        SELECT
            {source_projection("ServiceTimeEntry", "t")},
            e.CustomerID,
            e.SalesOrderID,
            e.ItemID,

            CAST(t.BillableHours AS REAL)
            + CAST(t.NonBillableHours AS REAL)
                AS TotalRecordedHours,

            {date_year("t.WorkDate")}
                AS CalendarYear,

            {date_month("t.WorkDate")}
                AS CalendarMonth,

            'Provisional' AS ReportingStatus

        FROM ServiceTimeEntry AS t

        LEFT JOIN ServiceEngagement AS e
          ON t.ServiceEngagementID
           = e.ServiceEngagementID
        """,
        expected_rows=2872
    )


    # ---------------------------------------------------------
    # VIEW 14: SERVICE ENGAGEMENT SUMMARY
    # Grain: ServiceEngagementID
    # ---------------------------------------------------------

    register_view(
        "vw_sales_service_engagement_summary",
        "ServiceEngagement",
        ["ServiceEngagementID"],
        f"""
        WITH billing AS (

            SELECT
                ServiceEngagementID,

                COUNT(*) AS BillingLineCount,

                SUM(
                    CAST(BilledHours AS REAL)
                ) AS BilledHours,

                SUM(LineAmountMinor)
                    AS RecordedBillingMinor

            FROM vw_sales_service_billing

            GROUP BY ServiceEngagementID

        ),

        labour AS (

            SELECT
                ServiceEngagementID,

                COUNT(*) AS TimeEntryCount,

                SUM(
                    CAST(BillableHours AS REAL)
                ) AS RecordedBillableHours,

                SUM(
                    CAST(NonBillableHours AS REAL)
                ) AS RecordedNonBillableHours,

                SUM(ExtendedCostMinor)
                    AS RecordedLabourCostMinor

            FROM vw_sales_service_time

            GROUP BY ServiceEngagementID

        )

        SELECT
            {source_projection("ServiceEngagement", "e")},

            COALESCE(
                b.BillingLineCount, 0
            ) AS BillingLineCount,

            COALESCE(
                t.TimeEntryCount, 0
            ) AS TimeEntryCount,

            COALESCE(
                b.BilledHours, 0
            ) AS BilledHours,

            COALESCE(
                t.RecordedBillableHours, 0
            ) AS RecordedBillableHours,

            COALESCE(
                t.RecordedNonBillableHours, 0
            ) AS RecordedNonBillableHours,

            COALESCE(
                b.RecordedBillingMinor, 0
            ) AS RecordedBillingMinor,

            COALESCE(
                t.RecordedLabourCostMinor, 0
            ) AS RecordedLabourCostMinor,

            COALESCE(
                b.RecordedBillingMinor, 0
            )

            -

            COALESCE(
                t.RecordedLabourCostMinor, 0
            ) AS DiagnosticLabourContributionMinor,

            'Billing less recorded labour cost only'
                AS ContributionScope,

            'Unconfirmed' AS ReportingCurrency,

            'Provisional' AS ReportingStatus

        FROM ServiceEngagement AS e

        LEFT JOIN billing AS b
          ON e.ServiceEngagementID
           = b.ServiceEngagementID

        LEFT JOIN labour AS t
          ON e.ServiceEngagementID
           = t.ServiceEngagementID
        """,
        dependencies=[
            "vw_sales_service_billing",
            "vw_sales_service_time"
        ],
        expected_rows=239
    )


    # ---------------------------------------------------------
    # VIEW 15: COMMISSION ACCRUAL
    # Grain: SalesCommissionAccrualID
    # ---------------------------------------------------------

    register_view(
        "vw_sales_commission_accrual",
        "SalesCommissionAccrual",
        ["SalesCommissionAccrualID"],
        f"""
        SELECT
            {source_projection(
                "SalesCommissionAccrual", "a"
            )},
            {date_year("a.AccrualDate")}
                AS CalendarYear,
            {date_month("a.AccrualDate")}
                AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM SalesCommissionAccrual AS a
        """,
        expected_rows=27933
    )


    # ---------------------------------------------------------
    # VIEW 16: COMMISSION ADJUSTMENT
    # Grain: SalesCommissionAdjustmentID
    # ---------------------------------------------------------

    register_view(
        "vw_sales_commission_adjustment",
        "SalesCommissionAdjustment",
        ["SalesCommissionAdjustmentID"],
        f"""
        SELECT
            {source_projection(
                "SalesCommissionAdjustment", "a"
            )},
            {date_year("a.AdjustmentDate")}
                AS CalendarYear,
            {date_month("a.AdjustmentDate")}
                AS CalendarMonth,
            'Recorded source sign retained'
                AS AdjustmentSignPolicy,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM SalesCommissionAdjustment AS a
        """,
        expected_rows=637
    )


    # ---------------------------------------------------------
    # VIEW 17: COMMISSION PAYMENT
    # Grain: SalesCommissionPaymentID
    # ---------------------------------------------------------

    register_view(
        "vw_sales_commission_payment",
        "SalesCommissionPayment",
        ["SalesCommissionPaymentID"],
        f"""
        SELECT
            {source_projection(
                "SalesCommissionPayment", "p"
            )},
            {date_year("p.PaymentDate")}
                AS CalendarYear,
            {date_month("p.PaymentDate")}
                AS CalendarMonth,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM SalesCommissionPayment AS p
        """,
        expected_rows=196
    )


    # ---------------------------------------------------------
    # VIEW 18: CUSTOMER MONTHLY ACTIVITY
    # Grain: CustomerID + CalendarYear + CalendarMonth
    # ---------------------------------------------------------

    register_view(
        "vw_sales_customer_monthly_activity",
        "SalesOrder",
        [
            "CustomerID",
            "CalendarYear",
            "CalendarMonth"
        ],
        """
        SELECT
            CustomerID,
            CalendarYear,
            CalendarMonth,

            COUNT(*) AS OrderCount,

            SUM(OrderTotalMinor)
                AS RecordedOrderValueMinor,

            MIN(OrderDate)
                AS FirstObservedOrderDate,

            MAX(OrderDate)
                AS LastObservedOrderDate,

            CASE
                WHEN COUNT(*) >= 2 THEN 1
                ELSE 0
            END AS MultipleOrdersInMonth,

            'All recorded order statuses'
                AS TransactionScope,

            'Unconfirmed' AS ReportingCurrency,

            'Provisional' AS ReportingStatus

        FROM vw_sales_order_header

        GROUP BY
            CustomerID,
            CalendarYear,
            CalendarMonth
        """,
        dependencies=[
            "vw_sales_order_header"
        ],
        expected_rows=grouped_count(
            "SalesOrder",
            [
                "CustomerID",
                "strftime('%Y', OrderDate)",
                "strftime('%m', OrderDate)"
            ]
        )
    )


    # ---------------------------------------------------------
    # VIEW 19: MONTHLY ORDER PERFORMANCE
    # Grain: CalendarYear + CalendarMonth
    # ---------------------------------------------------------

    register_view(
        "vw_sales_monthly_order_performance",
        "SalesOrder",
        [
            "CalendarYear",
            "CalendarMonth"
        ],
        """
        SELECT
            CalendarYear,
            CalendarMonth,

            COUNT(*) AS OrderCount,

            COUNT(DISTINCT CustomerID)
                AS ObservedPurchasingCustomers,

            SUM(OrderTotalMinor)
                AS RecordedOrderValueMinor,

            MIN(OrderDate)
                AS FirstObservedOrderDate,

            MAX(OrderDate)
                AS LastObservedOrderDate,

            CASE

                WHEN COUNT(*) > 0

                THEN
                    SUM(OrderTotalMinor)
                    / (100.0 * COUNT(*))

                ELSE NULL

            END AS DiagnosticAverageOrderValue,

            'All recorded order statuses'
                AS TransactionScope,

            'Unconfirmed' AS ReportingCurrency,

            'Provisional' AS ReportingStatus

        FROM vw_sales_order_header

        GROUP BY
            CalendarYear,
            CalendarMonth
        """,
        dependencies=[
            "vw_sales_order_header"
        ],
        expected_rows=grouped_count(
            "SalesOrder",
            [
                "strftime('%Y', OrderDate)",
                "strftime('%m', OrderDate)"
            ]
        )
    )


    # ---------------------------------------------------------
    # VIEW 20: MONTHLY INVOICE PERFORMANCE
    # Grain: CalendarYear + CalendarMonth
    # ---------------------------------------------------------

    register_view(
        "vw_sales_monthly_invoice_performance",
        "SalesInvoice",
        [
            "CalendarYear",
            "CalendarMonth"
        ],
        """
        SELECT
            CalendarYear,
            CalendarMonth,

            COUNT(*) AS InvoiceCount,

            COUNT(DISTINCT CustomerID)
                AS ObservedInvoicedCustomers,

            SUM(SubTotalMinor)
                AS RecordedInvoiceSubtotalMinor,

            SUM(FreightAmountMinor)
                AS RecordedFreightMinor,

            SUM(TaxAmountMinor)
                AS RecordedTaxMinor,

            SUM(GrandTotalMinor)
                AS RecordedInvoiceGrandTotalMinor,

            MIN(InvoiceDate)
                AS FirstObservedInvoiceDate,

            MAX(InvoiceDate)
                AS LastObservedInvoiceDate,

            'Commercial invoicing, not recognised revenue'
                AS MeasureScope,

            'All recorded invoice statuses'
                AS TransactionScope,

            'Unconfirmed' AS ReportingCurrency,

            'Provisional' AS ReportingStatus

        FROM vw_sales_invoice_header

        GROUP BY
            CalendarYear,
            CalendarMonth
        """,
        dependencies=[
            "vw_sales_invoice_header"
        ],
        expected_rows=grouped_count(
            "SalesInvoice",
            [
                "strftime('%Y', InvoiceDate)",
                "strftime('%m', InvoiceDate)"
            ]
        )
    )


    # =========================================================
    # 12. VALIDATE SQL ARCHITECTURE
    # =========================================================

    phase = "SQL architecture validation"

    check(
        "Defined sales SQL views",
        20,
        len(definitions)
    )

    check(
        "View names and creation sequence",
        expected_view_names,
        list(definitions)
    )

    available_views = set(original_views)

    for row in proposed_views:

        name = row["View_Name"]
        definition = definitions[name]

        registered_keys = [
            value.strip()

            for value in row[
                "Proposed_Unique_Key"
            ].replace("+", ";").replace(",", ";").split(";")

            if value.strip()
        ]

        check(
            f"{name}: registered analytical key",
            registered_keys,
            definition["keys"]
        )

        required_tables = [
            value.strip()

            for value in row[
                "Required_Source_Tables"
            ].split(";")

            if value.strip()
        ]

        check(
            f"{name}: registered source tables available",
            True,
            set(required_tables).issubset(
                set(tables)
            )
        )

        registered_dependencies = [
            value.strip()

            for value in row[
                "Proposed_View_Dependencies"
            ].split(";")

            if value.strip()
            and value.strip().lower() != "none"
        ]

        check(
            f"{name}: registered dependencies",
            set(registered_dependencies),
            set(definition["dependencies"])
        )

        for dependency in definition["dependencies"]:

            check(
                f"{name}: dependency {dependency} available",
                True,
                dependency in available_views
            )

            dependency_results.append({
                "Run_ID": RUN_ID,
                "View_Name": name,
                "Dependency": dependency,
                "Dependency_Available": True,
                "Creation_Order_Valid": True
            })

        available_views.add(name)


    # =========================================================
    # 13. CREATE VIEWS IN A SINGLE TRANSACTION
    # =========================================================

    phase = "Transactional SQL view creation"

    connection.execute(
        "BEGIN IMMEDIATE"
    )

    for order, (name, definition) in enumerate(
        definitions.items(),
        start=1
    ):

        log(
            f"Creating view {order:02d}/20: {name}"
        )

        connection.execute(
            definition["sql"]
        )

        # Force SQLite to resolve the view immediately.
        connection.execute(
            f"SELECT * FROM {qi(name)} LIMIT 1"
        ).fetchall()

        check(
            f"{name}: SQL view created",
            True,
            name in view_inventory()
        )


    # =========================================================
    # 14. ANALYTICAL GRAIN VALIDATION
    # =========================================================

    phase = "Analytical grain validation"

    for order, (name, definition) in enumerate(
        definitions.items(),
        start=1
    ):

        keys = definition["keys"]

        actual_rows = table_count(name)

        expected_rows = definition[
            "expected_rows"
        ]

        check(
            f"{name}: expected record count",
            expected_rows,
            actual_rows
        )

        check(
            f"{name}: analytical key fields available",
            True,
            set(keys).issubset(
                set(columns(name))
            )
        )

        key_expression = ", ".join(
            qi(key)
            for key in keys
        )

        missing_condition = " OR ".join(
            f"{qi(key)} IS NULL "
            f"OR TRIM(CAST({qi(key)} AS TEXT)) = ''"

            for key in keys
        )

        missing_keys = scalar(f"""
            SELECT COUNT(*)
            FROM {qi(name)}
            WHERE {missing_condition}
        """)

        duplicate_groups = scalar(f"""
            SELECT COUNT(*)
            FROM (
                SELECT {key_expression}
                FROM {qi(name)}
                GROUP BY {key_expression}
                HAVING COUNT(*) > 1
            )
        """)

        check(
            f"{name}: missing analytical keys",
            0,
            missing_keys
        )

        check(
            f"{name}: duplicate analytical keys",
            0,
            duplicate_groups
        )

        view_columns = columns(name)

        check(
            f"{name}: unique column names",
            len(view_columns),
            len(set(view_columns))
        )

        grain_results.append({
            "Run_ID": RUN_ID,
            "View_Name": name,
            "Analytical_Key": "; ".join(keys),
            "Expected_Records": expected_rows,
            "Actual_Records": actual_rows,
            "Record_Difference":
                actual_rows - expected_rows,
            "Missing_Keys": missing_keys,
            "Duplicate_Key_Groups": duplicate_groups,
            "Grain_Validation_Passed": True
        })

        filename = (
            f"{order:02d}_"
            f"{name.removeprefix('vw_sales_')}.sql"
        )

        inventory.append({
            "Run_ID": RUN_ID,
            "Creation_Order": order,
            "View_Name": name,
            "Source_Table":
                definition["source_table"],
            "Analytical_Key": "; ".join(keys),
            "Record_Count": actual_rows,
            "Column_Count": len(view_columns),
            "Dependencies": "; ".join(
                definition["dependencies"]
            ),
            "SQL_File": filename,
            "SQL_View_Created": True,
            "Technical_Development_Passed": True,
            "Independent_Validation_Completed": False,
            "Business_Metric_Approved": False,
            "Production_Promoted": False
        })


    # =========================================================
    # 15. MONETARY RECONCILIATION
    # =========================================================

    phase = "Exact monetary reconciliation"

    direct_view_mapping = {

        "Customer":
            "vw_sales_customer",

        "SalesOrder":
            "vw_sales_order_header",

        "SalesOrderLine":
            "vw_sales_order_line",

        "SalesInvoice":
            "vw_sales_invoice_header",

        "SalesInvoiceLine":
            "vw_sales_invoice_line",

        "ShipmentLine":
            "vw_sales_shipment_line",

        "SalesReturnLine":
            "vw_sales_return_line",

        "CreditMemo":
            "vw_sales_credit_memo",

        "CustomerRefund":
            "vw_sales_customer_refund",

        "ServiceBillingLine":
            "vw_sales_service_billing",

        "ServiceTimeEntry":
            "vw_sales_service_time",

        "ServiceEngagement":
            "vw_sales_service_engagement_summary",

        "SalesCommissionAccrual":
            "vw_sales_commission_accrual",

        "SalesCommissionAdjustment":
            "vw_sales_commission_adjustment",

        "SalesCommissionPayment":
            "vw_sales_commission_payment"
    }

    for table, view in direct_view_mapping.items():

        for field in monetary_fields.get(
            table, []
        ):

            validate_monetary_field(
                table,
                field,
                view,
                field + "Minor"
            )

            key = definitions[view]["keys"][0]

            mismatches = scalar(f"""
                SELECT COUNT(*)
                FROM {qi(table)} AS s

                LEFT JOIN {qi(view)} AS v
                  ON s.{qi(key)} = v.{qi(key)}

                WHERE v.{qi(key)} IS NULL

                   OR v.{qi(field + "Minor")}
                      IS NOT
                      {money(f"s.{qi(field)}")}
            """)

            check(
                f"{view}.{field}: row-level conversion",
                0,
                mismatches
            )


    # Reconcile aggregated views independently
    # against the original source tables.

    aggregated_measures = [

        (
            "SalesOrder",
            "OrderTotal",
            "vw_sales_customer_monthly_activity",
            "RecordedOrderValueMinor"
        ),

        (
            "SalesOrder",
            "OrderTotal",
            "vw_sales_monthly_order_performance",
            "RecordedOrderValueMinor"
        ),

        (
            "SalesInvoice",
            "SubTotal",
            "vw_sales_monthly_invoice_performance",
            "RecordedInvoiceSubtotalMinor"
        ),

        (
            "SalesInvoice",
            "FreightAmount",
            "vw_sales_monthly_invoice_performance",
            "RecordedFreightMinor"
        ),

        (
            "SalesInvoice",
            "TaxAmount",
            "vw_sales_monthly_invoice_performance",
            "RecordedTaxMinor"
        ),

        (
            "SalesInvoice",
            "GrandTotal",
            "vw_sales_monthly_invoice_performance",
            "RecordedInvoiceGrandTotalMinor"
        ),

        (
            "ServiceBillingLine",
            "LineAmount",
            "vw_sales_service_engagement_summary",
            "RecordedBillingMinor"
        ),

        (
            "ServiceTimeEntry",
            "ExtendedCost",
            "vw_sales_service_engagement_summary",
            "RecordedLabourCostMinor"
        ),

        (
            "ShipmentLine",
            "ExtendedStandardCost",
            "vw_sales_order_fulfilment",
            "ShippedStandardCostMinor"
        ),

        (
            "ShipmentLine",
            "ExtendedStandardCost",
            "vw_sales_shipment_return_summary",
            "ShippedStandardCostMinor"
        ),

        (
            "SalesReturnLine",
            "ExtendedStandardCost",
            "vw_sales_shipment_return_summary",
            "ReturnedStandardCostMinor"
        )
    ]

    for arguments in aggregated_measures:

        validate_monetary_field(
            *arguments
        )


    # =========================================================
    # 16. ORDER AND INVOICE RECONCILIATION
    # =========================================================

    phase = "Commercial transaction reconciliation"

    order_mismatches = scalar("""
        WITH lines AS (

            SELECT
                SalesOrderID,
                SUM(LineTotalMinor)
                    AS LineTotalMinor

            FROM vw_sales_order_line

            GROUP BY SalesOrderID

        )

        SELECT COUNT(*)

        FROM vw_sales_order_header AS o

        LEFT JOIN lines AS l
          ON o.SalesOrderID = l.SalesOrderID

        WHERE o.OrderTotalMinor
              IS NOT l.LineTotalMinor
    """)

    check(
        "Order header-to-line reconciliation",
        0,
        order_mismatches
    )

    invoice_mismatches = scalar("""
        WITH lines AS (

            SELECT
                SalesInvoiceID,
                SUM(LineTotalMinor)
                    AS LineTotalMinor

            FROM vw_sales_invoice_line

            GROUP BY SalesInvoiceID

        )

        SELECT COUNT(*)

        FROM vw_sales_invoice_header AS i

        LEFT JOIN lines AS l
          ON i.SalesInvoiceID = l.SalesInvoiceID

        WHERE i.SubTotalMinor
              IS NOT l.LineTotalMinor
    """)

    check(
        "Invoice header-to-line reconciliation",
        0,
        invoice_mismatches
    )

    invoice_total_mismatches = scalar("""
        SELECT COUNT(*)

        FROM vw_sales_invoice_header

        WHERE GrandTotalMinor
              IS NOT (
                  SubTotalMinor
                  + FreightAmountMinor
                  + TaxAmountMinor
              )
    """)

    check(
        "Invoice grand total reconciliation",
        0,
        invoice_total_mismatches
    )

    credit_mismatches = scalar("""
        SELECT COUNT(*)

        FROM vw_sales_credit_memo

        WHERE GrandTotalMinor
              IS NOT (
                  SubTotalMinor
                  + FreightCreditAmountMinor
                  + TaxAmountMinor
              )
    """)

    check(
        "Credit memo grand total reconciliation",
        0,
        credit_mismatches
    )

    commission_payment_mismatches = scalar("""
        SELECT COUNT(*)

        FROM vw_sales_commission_payment

        WHERE NetPaymentAmountMinor
              IS NOT (
                  GrossAccrualAmountMinor
                  - AdjustmentAmountMinor
              )
    """)

    check(
        "Commission payment arithmetic",
        0,
        commission_payment_mismatches
    )


    # =========================================================
    # 17. FULFILMENT AND RETURN VALIDATION
    # =========================================================

    phase = "Fulfilment and return validation"

    fulfilment_counts = dict(
        connection.execute("""
            SELECT
                FulfilmentClassification,
                COUNT(*)

            FROM vw_sales_order_fulfilment

            GROUP BY FulfilmentClassification
        """).fetchall()
    )

    expected_fulfilment = {
        "Fully shipped": 21638,
        "Partially shipped": 179,
        "No observed shipment": 452
    }

    check(
        "Fulfilment classification reconciliation",
        expected_fulfilment,
        fulfilment_counts
    )

    check(
        "Shipment item mismatches",
        0,
        scalar("""
            SELECT COUNT(*)
            FROM vw_sales_shipment_line
            WHERE OrderItemMatched <> 1
        """)
    )

    check(
        "Return item mismatches",
        0,
        scalar("""
            SELECT COUNT(*)
            FROM vw_sales_return_line
            WHERE ShipmentItemMatched <> 1
        """)
    )

    check(
        "Over-returned shipment lines",
        0,
        scalar("""
            SELECT COUNT(*)
            FROM vw_sales_shipment_return_summary
            WHERE ReturnedQuantity
                  > ShippedQuantity + 0.000001
        """)
    )

    check(
        "Return line allocation count",
        637,
        scalar("""
            SELECT SUM(ReturnLineCount)
            FROM vw_sales_shipment_return_summary
        """)
    )

    check(
        "Shipment line allocation count",
        27503,
        scalar("""
            SELECT SUM(ShipmentLineCount)
            FROM vw_sales_order_fulfilment
        """)
    )


    # =========================================================
    # 18. SERVICE ENGAGEMENT FAN-OUT CONTROLS
    # =========================================================

    phase = "Service engagement validation"

    check(
        "Service engagement billing allocation",
        439,
        scalar("""
            SELECT SUM(BillingLineCount)
            FROM vw_sales_service_engagement_summary
        """)
    )

    check(
        "Service engagement time-entry allocation",
        2872,
        scalar("""
            SELECT SUM(TimeEntryCount)
            FROM vw_sales_service_engagement_summary
        """)
    )

    check(
        "Service contribution arithmetic",
        0,
        scalar("""
            SELECT COUNT(*)
            FROM vw_sales_service_engagement_summary

            WHERE DiagnosticLabourContributionMinor
                  IS NOT (
                      RecordedBillingMinor
                      - RecordedLabourCostMinor
                  )
        """)
    )


    # =========================================================
    # 19. MONTHLY AGGREGATION VALIDATION
    # =========================================================

    phase = "Monthly aggregation validation"

    check(
        "Customer monthly order allocation",
        5819,
        scalar("""
            SELECT SUM(OrderCount)
            FROM vw_sales_customer_monthly_activity
        """)
    )

    check(
        "Monthly order allocation",
        5819,
        scalar("""
            SELECT SUM(OrderCount)
            FROM vw_sales_monthly_order_performance
        """)
    )

    check(
        "Monthly invoice allocation",
        20914,
        scalar("""
            SELECT SUM(InvoiceCount)
            FROM vw_sales_monthly_invoice_performance
        """)
    )

    check(
        "Observed purchasing customers",
        211,
        scalar("""
            SELECT COUNT(DISTINCT CustomerID)
            FROM vw_sales_customer_monthly_activity
        """)
    )

    check(
        "Customer master records retained",
        220,
        table_count("vw_sales_customer")
    )

    monthly_order_mismatches = scalar(f"""
        WITH source_months AS (

            SELECT
                CAST(
                    strftime('%Y', OrderDate)
                    AS INTEGER
                ) AS CalendarYear,

                CAST(
                    strftime('%m', OrderDate)
                    AS INTEGER
                ) AS CalendarMonth,

                COUNT(*) AS OrderCount,

                SUM(
                    {money("OrderTotal")}
                ) AS TotalMinor

            FROM SalesOrder

            GROUP BY
                CalendarYear,
                CalendarMonth

        )

        SELECT COUNT(*)

        FROM source_months AS s

        LEFT JOIN
            vw_sales_monthly_order_performance AS v

          ON s.CalendarYear = v.CalendarYear
         AND s.CalendarMonth = v.CalendarMonth

        WHERE s.OrderCount IS NOT v.OrderCount

           OR s.TotalMinor
              IS NOT v.RecordedOrderValueMinor
    """)

    check(
        "Monthly order group reconciliation",
        0,
        monthly_order_mismatches
    )

    monthly_invoice_mismatches = scalar(f"""
        WITH source_months AS (

            SELECT
                CAST(
                    strftime('%Y', InvoiceDate)
                    AS INTEGER
                ) AS CalendarYear,

                CAST(
                    strftime('%m', InvoiceDate)
                    AS INTEGER
                ) AS CalendarMonth,

                COUNT(*) AS InvoiceCount,

                SUM(
                    {money("SubTotal")}
                ) AS SubtotalMinor,

                SUM(
                    {money("GrandTotal")}
                ) AS GrandTotalMinor

            FROM SalesInvoice

            GROUP BY
                CalendarYear,
                CalendarMonth

        )

        SELECT COUNT(*)

        FROM source_months AS s

        LEFT JOIN
            vw_sales_monthly_invoice_performance AS v

          ON s.CalendarYear = v.CalendarYear
         AND s.CalendarMonth = v.CalendarMonth

        WHERE s.InvoiceCount IS NOT v.InvoiceCount

           OR s.SubtotalMinor
              IS NOT v.RecordedInvoiceSubtotalMinor

           OR s.GrandTotalMinor
              IS NOT v.RecordedInvoiceGrandTotalMinor
    """)

    check(
        "Monthly invoice group reconciliation",
        0,
        monthly_invoice_mismatches
    )


    # =========================================================
    # 20. FINANCIAL VIEW PRESERVATION
    # =========================================================

    phase = "Financial view preservation"

    current_views = view_inventory()

    check(
        "Total analytical SQL views",
        28,
        len(current_views)
    )

    check(
        "Complete analytical view inventory",
        set(EXPECTED_FINANCIAL_VIEWS)
        | set(expected_view_names),
        set(current_views)
    )

    for name, expected_count in (
        EXPECTED_FINANCIAL_VIEWS.items()
    ):

        check(
            f"{name}: original SQL definition preserved",
            original_views[name],
            current_views[name]
        )

        check(
            f"{name}: financial record count preserved",
            expected_count,
            table_count(name)
        )

    financial_totals = connection.execute("""
        SELECT
            COUNT(*),
            SUM(DebitMinor),
            SUM(CreditMinor)

        FROM vw_fin_general_ledger
    """).fetchone()

    check(
        "Financial ledger baseline preserved",
        (
            815921,
            73194990831,
            73194990831
        ),
        financial_totals
    )


    # =========================================================
    # 21. ENTERPRISE DATABASE PRESERVATION
    # =========================================================

    phase = "Enterprise database preservation"

    check(
        "Original table, index and trigger definitions",
        original_schema,
        table_schema()
    )

    for table, expected_count in (
        original_counts.items()
    ):

        check(
            f"{table}: source records preserved",
            expected_count,
            table_count(table)
        )

    check(
        "Business table count preserved",
        82,
        len(business_tables())
    )

    check(
        "Enterprise record count preserved",
        2270230,
        sum(
            table_count(table)
            for table in business_tables()
        )
    )

    check(
        "Enterprise attribute count preserved",
        922,
        sum(
            len(columns(table))
            for table in business_tables()
        )
    )

    primary_key_count = sum(
        row[5] > 0

        for table in business_tables()

        for row in connection.execute(
            f"PRAGMA table_info({qi(table)})"
        )
    )

    foreign_key_count = sum(
        len(
            connection.execute(
                f"PRAGMA foreign_key_list({qi(table)})"
            ).fetchall()
        )

        for table in business_tables()
    )

    check(
        "Enterprise primary keys preserved",
        82,
        primary_key_count
    )

    check(
        "Enterprise foreign keys preserved",
        98,
        foreign_key_count
    )

    check(
        "Database integrity after view creation",
        ["ok"],
        database_integrity()
    )

    check(
        "Foreign-key violations after view creation",
        0,
        foreign_key_violations()
    )

    check(
        "Source data modification count",
        0,
        connection.total_changes
    )


    # =========================================================
    # 22. BUSINESS REVIEW REQUIREMENTS
    # =========================================================

    phase = "Business review requirements"

    reviews = [

        (
            "Reporting currency",
            "Enterprise reporting currency remains "
            "unconfirmed."
        ),

        (
            "Transaction eligibility",
            "All recorded transaction statuses retained. "
            "Business eligibility rules remain unapproved."
        ),

        (
            "Pricing formula",
            "Recorded LineTotal retained. "
            "166 previously observed pricing differences "
            "remain unresolved diagnostic exceptions."
        ),

        (
            "Customer classification",
            "Current customer master classifications "
            "must not be interpreted as historical "
            "point-in-time classifications."
        ),

        (
            "Customer activity",
            "Observed purchasing customers are distinct "
            "from master-data active customers."
        ),

        (
            "Customer retention",
            "Retention requires comparable periods and "
            "an approved cohort definition."
        ),

        (
            "Fulfilment",
            "Quantity aggregation across incompatible "
            "items or units of measure is prohibited."
        ),

        (
            "Quantity precision",
            "Quantity and hour calculations use SQLite "
            "REAL with diagnostic tolerance. "
            "Independent precision review remains pending."
        ),

        (
            "Return observation window",
            "Shipment return percentages require "
            "cohort and cutoff approval."
        ),

        (
            "Service billing overlap",
            "Service billing may already be included "
            "in sales invoices and must not be added "
            "again as independent revenue."
        ),

        (
            "Service contribution",
            "Billing less recorded labour cost is "
            "not full service profitability."
        ),

        (
            "Financial reconciliation",
            "Previously observed invoice-to-ledger "
            "difference of 621267.34 remains unresolved."
        ),

        (
            "Commission adjustment",
            "Recorded adjustment sign retained. "
            "Accounting sign interpretation remains pending."
        ),

        (
            "Commission allocation",
            "Payment headers and payment lines must "
            "not be aggregated together without "
            "controlled allocation."
        ),

        (
            "Nonadditive measures",
            "Unit prices, hourly rates, credit limits "
            "and percentages are not additive business KPIs."
        ),

        (
            "Monetary field coverage",
            "The 20-view architecture does not directly "
            "expose every field in the 42-field precision "
            "register. Unexposed fields remain in source tables."
        ),

        (
            "Reporting period coverage",
            "Observed months do not establish complete "
            "reporting periods. Partial periods require review."
        ),

        (
            "Independent validation",
            "Script 19C must independently validate "
            "the developed views."
        ),

        (
            "Production promotion",
            "Production promotion remains prohibited "
            "until Script 19D and explicit authorisation."
        )
    ]

    for area, message in reviews:

        issue(
            "Review",
            area,
            message
        )


    # =========================================================
    # 23. COMMIT WORKING DATABASE
    # =========================================================

    phase = "Working database commit"

    check(
        "Sales view grain validation coverage",
        20,
        len(grain_results)
    )

    check(
        "Failed validation controls before commit",
        0,
        sum(
            not row["Passed"]
            for row in controls
        )
    )

    connection.commit()

    check(
        "Committed working database integrity",
        ["ok"],
        database_integrity()
    )

    connection.close()
    connection = None

    check(
        "Working database sidecars absent",
        [],
        sidecars(WORKING_FILE)
    )

    working_hash = sha256_file(
        WORKING_FILE
    )

    check(
        "Working database contains SQL changes",
        True,
        working_hash != EXPECTED_HASH
    )


    # =========================================================
    # 24. EXPORT SQL SOURCE FILES
    # =========================================================

    phase = "SQL source publication"

    for row in inventory:

        name = row["View_Name"]

        sql_file = (
            VIEW_DIR / row["SQL_File"]
        )

        sql_content = (
            "-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE\n"
            "-- Sales and Customer Management\n"
            f"-- View: {name}\n"
            f"-- Run ID: {RUN_ID}\n"
            "-- Status: Provisional development\n"
            "-- Production promotion not authorised\n\n"
            + definitions[name]["sql"]
            + "\n"
        )

        # Refuse to overwrite unrelated SQL work.

        if sql_file.exists():

            existing_content = sql_file.read_text(
                encoding="utf-8"
            )

            if definitions[name]["sql"] not in (
                existing_content
            ):

                raise RuntimeError(
                    f"Existing SQL file differs: {sql_file}"
                )

        else:

            write_text(
                sql_file,
                sql_content
            )

        row["SQL_SHA256"] = sha256_file(
            sql_file
        )

        check(
            f"{name}: SQL source file available",
            True,
            sql_file.is_file()
        )

    check(
        "SQL source files generated",
        20,
        sum(
            (VIEW_DIR / row["SQL_File"]).is_file()
            for row in inventory
        )
    )


    # =========================================================
    # 25. PREPUBLICATION PROTECTION
    # =========================================================

    phase = "Prepublication database protection"

    check(
        "Production database remains unchanged",
        production_hash_before,
        sha256_file(PRODUCTION)
    )

    check(
        "Financial development remains unchanged",
        financial_hash_before,
        sha256_file(FINANCIAL_DEVELOPMENT)
    )

    check(
        "Original sales development remains unchanged",
        development_hash_before,
        sha256_file(DEVELOPMENT)
    )

    check(
        "Development backup remains unchanged",
        EXPECTED_HASH,
        sha256_file(BACKUP_FILE)
    )

    for path, expected in evidence_hashes.items():

        check(
            f"{path.name}: prerequisite evidence preserved",
            expected,
            sha256_file(path)
        )

    for path in [
        PRODUCTION,
        DEVELOPMENT,
        FINANCIAL_DEVELOPMENT
    ]:

        check(
            f"{path.name}: final sidecars absent",
            [],
            sidecars(path)
        )


    # =========================================================
    # 26. PUBLISH VALIDATED SALES DEVELOPMENT DATABASE
    # =========================================================

    phase = "Development database publication"

    # Only the sales development database is replaced.
    # Production and financial development are untouched.
    # The original sales development is preserved in Backups.

    os.replace(
        WORKING_FILE,
        DEVELOPMENT
    )

    published = True

    development_hash_after = sha256_file(
        DEVELOPMENT
    )

    check(
        "Published development database checksum",
        working_hash,
        development_hash_after
    )

    check(
        "Published development sidecars absent",
        [],
        sidecars(DEVELOPMENT)
    )

    execution_completed = True

    log(
        "Sales development database published successfully."
    )


# =============================================================
# 27. ERROR HANDLING
# =============================================================

except BaseException as error:

    execution_completed = False

    if connection is not None:

        try:
            connection.rollback()
        except Exception:
            pass

    issue(
        "Critical",
        "Execution",
        f"{type(error).__name__}: {error}"
    )

    log(traceback.format_exc())


# =============================================================
# 28. FINAL DATABASE PROTECTION
# =============================================================

finally:

    phase = "Final database protection"

    if connection is not None:

        try:
            connection.close()

        except Exception as error:

            issue(
                "Critical",
                "Database closure",
                str(error)
            )

    try:

        if PRODUCTION.is_file():

            production_hash_after = sha256_file(
                PRODUCTION
            )

        if FINANCIAL_DEVELOPMENT.is_file():

            financial_hash_after = sha256_file(
                FINANCIAL_DEVELOPMENT
            )

        if DEVELOPMENT.is_file():

            development_hash_after = sha256_file(
                DEVELOPMENT
            )

        if production_hash_before is not None:

            check(
                "Final production checksum preserved",
                production_hash_before,
                production_hash_after
            )

        if financial_hash_before is not None:

            check(
                "Final financial development checksum preserved",
                financial_hash_before,
                financial_hash_after
            )

        if not published and (
            development_hash_before is not None
        ):

            check(
                "Unpublished development database preserved",
                development_hash_before,
                development_hash_after
            )

    except Exception as error:

        execution_completed = False

        issue(
            "Critical",
            "Final database protection",
            str(error)
        )

    if WORKING_FILE.exists():

        log(
            "Working database retained for inspection: "
            f"{WORKING_FILE}"
        )


# =============================================================
# 29. GENERATE VALIDATION REPORTS
# =============================================================

phase = "Validation report generation"

try:

    write_csv(
        OUTPUTS["inventory"],
        inventory,
        [
            "Run_ID",
            "Creation_Order",
            "View_Name",
            "Record_Count"
        ]
    )

    write_csv(
        OUTPUTS["controls"],
        controls,
        [
            "Run_ID",
            "Phase",
            "Validation_Control",
            "Expected_Result",
            "Actual_Result",
            "Passed"
        ]
    )

    write_csv(
        OUTPUTS["grain"],
        grain_results,
        [
            "Run_ID",
            "View_Name",
            "Analytical_Key",
            "Expected_Records",
            "Actual_Records",
            "Grain_Validation_Passed"
        ]
    )

    write_csv(
        OUTPUTS["monetary"],
        monetary_results,
        [
            "Run_ID",
            "Source_Table",
            "Source_Field",
            "View_Name",
            "View_Field",
            "Source_Total_Minor",
            "View_Total_Minor",
            "Difference_Minor",
            "Validation_Passed"
        ]
    )

    write_csv(
        OUTPUTS["dependencies"],
        dependency_results,
        [
            "Run_ID",
            "View_Name",
            "Dependency",
            "Dependency_Available",
            "Creation_Order_Valid"
        ]
    )

    write_csv(
        OUTPUTS["exceptions"],
        exceptions,
        [
            "Run_ID",
            "Phase",
            "Priority",
            "Area",
            "Issue"
        ]
    )

    reports_generated = all(

        OUTPUTS[key].is_file()

        for key in [
            "inventory",
            "controls",
            "grain",
            "monetary",
            "dependencies",
            "exceptions"
        ]
    )

except Exception as error:

    reports_generated = False

    issue(
        "Critical",
        "Validation report generation",
        str(error)
    )

    log(traceback.format_exc())


# =============================================================
# 30. FINAL CERTIFICATION
# =============================================================

passed_controls = sum(
    row["Passed"]
    for row in controls
)

failed_controls = (
    len(controls) - passed_controls
)

critical_exceptions = sum(
    row["Priority"] == "Critical"
    for row in exceptions
)

review_exceptions = sum(
    row["Priority"] == "Review"
    for row in exceptions
)

success_rate = (
    passed_controls / len(controls) * 100
    if controls else 0
)

production_unchanged = (
    production_hash_before is not None

    and production_hash_before
        == production_hash_after
        == EXPECTED_HASH
)

financial_unchanged = (
    financial_hash_before is not None

    and financial_hash_before
        == financial_hash_after
)

development_passed = (

    execution_completed

    and published

    and reports_generated

    and production_unchanged

    and financial_unchanged

    and failed_controls == 0

    and critical_exceptions == 0

    and len(inventory) == 20

    and len(grain_results) == 20

    and development_hash_after is not None

    and development_hash_after != EXPECTED_HASH
)

elapsed = (
    datetime.now() - START_TIME
).total_seconds()


# =============================================================
# 31. EXECUTIVE VALIDATION SUMMARY
# =============================================================

summary = [

    "=" * 72,

    "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",

    "SALES SQL ANALYTICAL VIEW DEVELOPMENT",

    "STAGE 4.7.3.3.2B",

    "=" * 72,

    f"Run ID: {RUN_ID}",

    "",

    "DATABASE PROTECTION",

    "-" * 72,

    f"Production database: {PRODUCTION}",

    f"Sales development database: {DEVELOPMENT}",

    f"Development backup: {BACKUP_FILE}",

    f"Production checksum before: "
    f"{production_hash_before}",

    f"Production checksum after: "
    f"{production_hash_after}",

    f"Development checksum before: "
    f"{development_hash_before}",

    f"Development checksum after: "
    f"{development_hash_after}",

    f"Production database unchanged: "
    f"{production_unchanged}",

    f"Previous financial development unchanged: "
    f"{financial_unchanged}",

    f"Sales development database published: "
    f"{published}",

    "",

    "SALES ANALYTICAL VIEW INVENTORY",

    "-" * 72,

    f"Sales views developed and grain-checked: "
    f"{len(inventory)}"

]

for row in inventory:

    summary.append(

        f"{row['Creation_Order']:02d}. "

        f"{row['View_Name']}: "

        f"{row['Record_Count']:,} records"

    )

summary.extend([

    "",

    "TECHNICAL VALIDATION",

    "-" * 72,

    f"Sales analytical grains validated: "
    f"{len(grain_results)}",

    f"Monetary reconciliation controls completed: "
    f"{len(monetary_results)}",

    f"Monetary reconciliation failures: "
    f"{sum(not row['Validation_Passed'] for row in monetary_results)}",

    f"View dependencies validated: "
    f"{len(dependency_results)}",

    f"Direct monetary source fields exposed: "
    f"{sum(len(monetary_fields.get(t, [])) for t in direct_view_mapping) if 'direct_view_mapping' in globals() else 0}",

    "",

    "FULFILMENT DIAGNOSTICS",

    "-" * 72

])

for label, count in globals().get(
    "fulfilment_counts", {}
).items():

    summary.append(
        f"{label}: {count:,}"
    )

summary.extend([

    "",

    "=" * 72,

    "FINAL DEVELOPMENT STATUS",

    "=" * 72,

    f"Validation controls assessed: "
    f"{len(controls)}",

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

    f"Production database unchanged: "
    f"{production_unchanged}",

    f"Previous financial development unchanged: "
    f"{financial_unchanged}",

    f"Validation execution completed: "
    f"{execution_completed}",

    f"Validation reports generated: "
    f"{reports_generated}",

    f"Sales SQL view development passed: "
    f"{development_passed}",

    f"Ready for independent sales view validation: "
    f"{development_passed}",

    "Independent SQL validation completed: False",

    "Business metric approval completed: False",

    "Sales KPIs certified: 0",

    "Enterprise reporting currency confirmed: False",

    "Production promotion approved: False",

    f"Execution time in seconds: {elapsed:.2f}",

    f"Completion date: "
    f"{datetime.now():%Y-%m-%d %H:%M:%S}"

])

summary_text = "\n".join(summary)

try:

    write_text(
        OUTPUTS["summary"],
        summary_text
    )

    print(
        "\n" + summary_text,
        flush=True
    )

    log(
        "Sales SQL view development passed: "
        f"{development_passed}"
    )

except Exception as error:

    development_passed = False

    print(
        f"Final summary publication failed: {error}",
        flush=True
    )


# =============================================================
# 32. EXECUTION EXIT STATUS
# =============================================================

if not development_passed:

    raise SystemExit(1)

raise SystemExit(0)