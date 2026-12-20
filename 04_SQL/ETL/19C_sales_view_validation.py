"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
================================================================
Stage 4.7.3.3.2C
Independent Sales SQL View Validation and Reconciliation

Script:
    19C_sales_view_validation.py

Version:
    1.0

Objectives:
    1. Verify the certified Script 19B development baseline.
    2. Independently validate all 20 sales analytical views.
    3. Reconcile individual source records and analytical records.
    4. Validate monetary values using exact Decimal arithmetic.
    5. Independently reconstruct grouped commercial measures.
    6. Validate fulfilment, returns and service aggregation.
    7. Detect missing records, duplicate keys and fan-out.
    8. Verify preservation of the eight financial views.
    9. Assess readiness for controlled production promotion.

Database access:
    Read-only.

Dependencies:
    Python standard library only.

Production promotion:
    Not performed by this script.

Business metric approval:
    Not granted by this script.
================================================================
"""

import csv
import hashlib
import json
import math
import os
import re
import sqlite3
import traceback

from pathlib import Path
from datetime import datetime
from decimal import Decimal, getcontext
from collections import defaultdict, Counter


# ==============================================================
# 1. PROJECT CONFIGURATION
# ==============================================================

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

BASELINE_BACKUP = (
    DATABASE
    / "Backups"
    / "before_sales_view_development_20261210_180456_178447.db"
)

VIEW_DIR = (
    SQL_ROOT
    / "Views"
    / "02_Sales_Customer_Management"
)

PREVIOUS_SUMMARY = (
    VALIDATION
    / "207_sales_view_development_summary.txt"
)

PREVIOUS_INVENTORY = (
    VALIDATION
    / "201_sales_sql_view_inventory.csv"
)

PREVIOUS_CONTROLS = (
    VALIDATION
    / "202_sales_view_development_controls.csv"
)

PREVIOUS_MONETARY = (
    VALIDATION
    / "204_sales_view_monetary_reconciliation.csv"
)

PREVIOUS_EXCEPTIONS = (
    VALIDATION
    / "206_sales_view_development_exceptions.csv"
)

PRECISION_REGISTER = (
    VALIDATION
    / "179_sales_monetary_precision_assessment.csv"
)

RELATIONSHIP_REGISTER = (
    VALIDATION
    / "181_sales_analytical_join_validation.csv"
)

VALIDATION.mkdir(
    parents=True,
    exist_ok=True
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

EXPECTED_PREVIOUS_RUN = (
    "20261210_180456_178447"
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

DIRECT_VIEWS = {

    "Customer":
        ("vw_sales_customer", "CustomerID"),

    "SalesOrder":
        ("vw_sales_order_header", "SalesOrderID"),

    "SalesOrderLine":
        ("vw_sales_order_line", "SalesOrderLineID"),

    "SalesInvoice":
        ("vw_sales_invoice_header", "SalesInvoiceID"),

    "SalesInvoiceLine":
        ("vw_sales_invoice_line", "SalesInvoiceLineID"),

    "ShipmentLine":
        ("vw_sales_shipment_line", "ShipmentLineID"),

    "SalesReturnLine":
        ("vw_sales_return_line", "SalesReturnLineID"),

    "CreditMemo":
        ("vw_sales_credit_memo", "CreditMemoID"),

    "CustomerRefund":
        ("vw_sales_customer_refund", "CustomerRefundID"),

    "ServiceBillingLine":
        ("vw_sales_service_billing", "ServiceBillingLineID"),

    "ServiceTimeEntry":
        ("vw_sales_service_time", "ServiceTimeEntryID"),

    "ServiceEngagement":
        (
            "vw_sales_service_engagement_summary",
            "ServiceEngagementID"
        ),

    "SalesCommissionAccrual":
        (
            "vw_sales_commission_accrual",
            "SalesCommissionAccrualID"
        ),

    "SalesCommissionAdjustment":
        (
            "vw_sales_commission_adjustment",
            "SalesCommissionAdjustmentID"
        ),

    "SalesCommissionPayment":
        (
            "vw_sales_commission_payment",
            "SalesCommissionPaymentID"
        )
}


# ==============================================================
# 3. OUTPUT CONFIGURATION
# ==============================================================

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

START_TIME = datetime.now()

OUTPUTS = {

    "definitions":
        VALIDATION
        / "209_sales_sql_definition_validation.csv",

    "grain":
        VALIDATION
        / "210_sales_independent_grain_validation.csv",

    "records":
        VALIDATION
        / "211_sales_source_record_reconciliation.csv",

    "monetary":
        VALIDATION
        / "212_sales_exact_monetary_validation.csv",

    "relationships":
        VALIDATION
        / "213_sales_relationship_reconciliation.csv",

    "fulfilment":
        VALIDATION
        / "214_sales_fulfilment_reconciliation.csv",

    "returns":
        VALIDATION
        / "215_sales_return_reconciliation.csv",

    "service":
        VALIDATION
        / "216_sales_service_reconciliation.csv",

    "monthly":
        VALIDATION
        / "217_sales_monthly_measure_reconciliation.csv",

    "financial":
        VALIDATION
        / "218_sales_financial_preservation.csv",

    "enterprise":
        VALIDATION
        / "219_sales_enterprise_data_preservation.csv",

    "controls":
        VALIDATION
        / "220_sales_independent_validation_controls.csv",

    "exceptions":
        VALIDATION
        / "221_sales_independent_validation_exceptions.csv",

    "summary":
        VALIDATION
        / "222_sales_independent_validation_summary.txt",

    "certificate":
        VALIDATION
        / "223_sales_promotion_readiness.json",

    "log":
        VALIDATION
        / "224_sales_independent_validation_execution.log"
}

reports = {
    key: []

    for key in [
        "definitions",
        "grain",
        "records",
        "monetary",
        "relationships",
        "fulfilment",
        "returns",
        "service",
        "monthly",
        "financial",
        "enterprise",
        "controls",
        "exceptions"
    ]
}

connections = []

hashes_before = {}

hashes_after = {}

evidence_hashes = {}

execution_completed = False

reports_generated = False

phase = "Initialisation"

measure_comparisons = 0

measure_failures = 0

source_cell_comparisons = 0

source_cell_failures = 0

enterprise_rows_compared = 0

monetary_fields_validated = 0

monetary_values_compared = 0

fulfilment_counts = Counter()

sales_view_rows = 0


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
        "a",
        encoding="utf-8"
    ) as file:

        file.write(line + "\n")


def add_report(report, **values):

    reports[report].append({
        "Run_ID": RUN_ID,
        **values
    })


def issue(priority, area, message):

    add_report(
        "exceptions",
        Phase=phase,
        Priority=priority,
        Area=area,
        Issue=str(message)
    )

    log(
        f"{priority.upper()}: "
        f"{area}: {message}"
    )


def check(name, expected, actual, fatal=True):

    passed = expected == actual

    add_report(
        "controls",
        Phase=phase,
        Validation_Control=name,
        Expected_Result=str(expected),
        Actual_Result=str(actual),
        Passed=passed
    )

    if passed:

        log(f"PASS: {name}")

    else:

        message = (
            f"Expected {expected}; "
            f"received {actual}"
        )

        issue(
            "Critical",
            name,
            message
        )

        if fatal:

            raise RuntimeError(
                f"{name}: {message}"
            )

    return passed


def qi(value):

    return (
        '"'
        + str(value).replace('"', '""')
        + '"'
    )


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

        if Path(
            str(path) + suffix
        ).exists()
    ]


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(
            csv.DictReader(file)
        )


def write_text(path, content):

    temporary = path.with_suffix(
        path.suffix + ".tmp"
    )

    temporary.write_text(
        content,
        encoding="utf-8"
    )

    os.replace(
        temporary,
        path
    )


def write_csv(path, rows):

    fields = ["Run_ID"]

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

    os.replace(
        temporary,
        path
    )


def read_only_connection(path):

    connection = sqlite3.connect(

        path.resolve().as_uri()
        + "?mode=ro",

        uri=True,

        timeout=120
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA query_only = ON"
    )

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    connection.execute(
        "PRAGMA busy_timeout = 120000"
    )

    connection.execute("BEGIN")

    connections.append(connection)

    return connection


def scalar(connection, sql, parameters=()):

    return connection.execute(
        sql,
        parameters
    ).fetchone()[0]


def count_rows(connection, table):

    return scalar(
        connection,
        f"SELECT COUNT(*) FROM {qi(table)}"
    )


def columns(connection, table):

    return [

        row[1]

        for row in connection.execute(
            f"PRAGMA table_info({qi(table)})"
        )
    ]


def primary_keys(connection, table):

    rows = [

        row

        for row in connection.execute(
            f"PRAGMA table_info({qi(table)})"
        )

        if row[5] > 0
    ]

    return [

        row[1]

        for row in sorted(
            rows,
            key=lambda item: item[5]
        )
    ]


def get_views(connection):

    return dict(

        connection.execute("""
            SELECT name, sql
            FROM sqlite_master
            WHERE type = 'view'
        """).fetchall()
    )


def get_tables(connection):

    return [

        row[0]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT GLOB 'sqlite_*'
            ORDER BY name
        """)
    ]


def get_schema(connection):

    return [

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


def get_records(connection, table):

    return [

        dict(row)

        for row in connection.execute(
            f"SELECT * FROM {qi(table)}"
        )
    ]


def index_records(records, keys):

    result = {}

    for row in records:

        key = tuple(
            row[field]
            for field in keys
        )

        if key in result:

            raise RuntimeError(
                f"Duplicate analytical key: {key}"
            )

        result[key] = row

    return result


def decimal_value(value):

    if value is None:

        return None

    result = Decimal(str(value))

    if not result.is_finite():

        raise ValueError(
            f"Invalid decimal: {value}"
        )

    return result


def minor(value):

    if value is None:

        return None

    result = decimal_value(value) * 100

    if result != result.to_integral_value():

        raise ValueError(
            f"Nonintegral monetary minor unit: {value}"
        )

    return int(result)


def sum_minor(records, field):

    return sum(

        minor(row[field])

        for row in records

        if row[field] is not None
    )


def sum_decimal(records, field):

    return sum(

        (
            decimal_value(row[field])

            for row in records

            if row[field] is not None
        ),

        Decimal("0")
    )


def group_records(records, key):

    groups = defaultdict(list)

    for row in records:

        groups[row[key]].append(row)

    return groups


def year_month(value):

    parsed = datetime.strptime(
        str(value),
        "%Y-%m-%d"
    )

    return (
        parsed.year,
        parsed.month
    )


def normalise_sql(sql):

    # Generated SQL files contain introductory comments.
    # Preserve the SQL body and quoted literal content.

    lines = [

        line

        for line in sql.splitlines()

        if not line.lstrip().startswith("--")
    ]

    return "\n".join(
        lines
    ).strip().rstrip(";").strip()


def compare_measure(
    report,
    view,
    key,
    field,
    expected,
    actual,
    tolerance=None
):

    global measure_comparisons
    global measure_failures

    measure_comparisons += 1

    if tolerance is None:

        passed = expected == actual

    elif expected is None or actual is None:

        passed = expected is actual

    else:

        try:

            passed = (

                abs(
                    Decimal(str(expected))
                    - Decimal(str(actual))
                )

                <= Decimal(str(tolerance))
            )

        except Exception:

            passed = False

    if not passed:

        measure_failures += 1

    add_report(
        report,
        View_Name=view,
        Analytical_Key=str(key),
        Measure=field,
        Expected_Value=expected,
        Actual_Value=actual,
        Tolerance=tolerance,
        Passed=passed
    )

    return passed


def validate_group_keys(
    name,
    expected,
    actual
):

    check(
        f"{name}: grouped key coverage",
        set(expected),
        set(actual)
    )


def minimum_date(records, field):

    values = [

        row[field]

        for row in records

        if row[field] is not None
    ]

    return min(values) if values else None


def maximum_date(records, field):

    values = [

        row[field]

        for row in records

        if row[field] is not None
    ]

    return max(values) if values else None


# ==============================================================
# 5. MAIN VALIDATION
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

    # Invalidate any stale readiness certificate.

    write_text(
        OUTPUTS["certificate"],
        json.dumps(
            {
                "Run_ID": RUN_ID,
                "Independent_Validation_Passed": False,
                "Ready_For_Controlled_Production_Promotion": False,
                "Status": "IN PROGRESS"
            },
            indent=4
        )
    )

    log("=" * 72)

    log(
        "INDEPENDENT SALES SQL VIEW VALIDATION"
    )

    log(f"Run ID: {RUN_ID}")

    log("=" * 72)


    # ==========================================================
    # 6. PREREQUISITE EVIDENCE VALIDATION
    # ==========================================================

    phase = "Prerequisite evidence validation"

    required_files = [

        PRODUCTION,

        DEVELOPMENT,

        FINANCIAL_DEVELOPMENT,

        BASELINE_BACKUP,

        PREVIOUS_SUMMARY,

        PREVIOUS_INVENTORY,

        PREVIOUS_CONTROLS,

        PREVIOUS_MONETARY,

        PREVIOUS_EXCEPTIONS,

        PRECISION_REGISTER,

        RELATIONSHIP_REGISTER
    ]

    for path in required_files:

        check(
            f"Required file: {path.name}",
            True,
            path.is_file()
        )

    check(
        "Distinct database paths",
        4,
        len({

            path.resolve()

            for path in [
                PRODUCTION,
                DEVELOPMENT,
                FINANCIAL_DEVELOPMENT,
                BASELINE_BACKUP
            ]
        })
    )

    previous_summary = (
        PREVIOUS_SUMMARY.read_text(
            encoding="utf-8-sig"
        )
    )

    required_summary_lines = [

        f"Run ID: {EXPECTED_PREVIOUS_RUN}",

        "Validation controls assessed: 740",

        "Validation controls passed: 740",

        "Validation controls failed: 0",

        "Critical exceptions: 0",

        "Review exceptions: 19",

        "Production database unchanged: True",

        "Previous financial development unchanged: True",

        "Sales development database published: True",

        "Sales SQL view development passed: True",

        "Ready for independent sales view validation: True",

        f"Development checksum after: "
        f"{EXPECTED_DEVELOPMENT_HASH}"
    ]

    summary_lines = set(
        previous_summary.splitlines()
    )

    for line in required_summary_lines:

        check(
            f"Script 19B evidence: {line}",
            True,
            line in summary_lines
        )

    previous_inventory = read_csv(
        PREVIOUS_INVENTORY
    )

    previous_controls = read_csv(
        PREVIOUS_CONTROLS
    )

    previous_monetary = read_csv(
        PREVIOUS_MONETARY
    )

    previous_exceptions = read_csv(
        PREVIOUS_EXCEPTIONS
    )

    precision_rows = read_csv(
        PRECISION_REGISTER
    )

    relationship_rows = read_csv(
        RELATIONSHIP_REGISTER
    )

    check(
        "Previous view inventory",
        20,
        len(previous_inventory)
    )

    check(
        "Previous validation controls",
        740,
        len(previous_controls)
    )

    check(
        "Previous failed controls",
        0,
        sum(
            row["Passed"] != "True"
            for row in previous_controls
        )
    )

    check(
        "Previous monetary reconciliations",
        42,
        len(previous_monetary)
    )

    check(
        "Previous failed monetary reconciliations",
        0,
        sum(
            row["Validation_Passed"] != "True"
            for row in previous_monetary
        )
    )

    check(
        "Previous critical exceptions",
        0,
        sum(
            row["Priority"] == "Critical"
            for row in previous_exceptions
        )
    )

    check(
        "Previous review exceptions",
        19,
        sum(
            row["Priority"] == "Review"
            for row in previous_exceptions
        )
    )

    check(
        "Previous evidence run consistency",
        {EXPECTED_PREVIOUS_RUN},
        {

            row["Run_ID"]

            for row in (
                previous_inventory
                + previous_controls
                + previous_monetary
                + previous_exceptions
            )
        }
    )

    check(
        "Precision register mappings",
        42,
        len(precision_rows)
    )

    check(
        "Relationship register mappings",
        22,
        len(relationship_rows)
    )

    evidence_hashes = {

        path: sha256_file(path)

        for path in required_files[4:]
    }


    # ==========================================================
    # 7. DATABASE PROTECTION
    # ==========================================================

    phase = "Database protection"

    protected_databases = [

        PRODUCTION,

        DEVELOPMENT,

        FINANCIAL_DEVELOPMENT,

        BASELINE_BACKUP
    ]

    for path in protected_databases:

        check(
            f"{path.name}: sidecars absent",
            [],
            sidecars(path)
        )

        hashes_before[path] = sha256_file(
            path
        )

    check(
        "Certified production checksum",
        EXPECTED_PRODUCTION_HASH,
        hashes_before[PRODUCTION]
    )

    check(
        "Certified sales development checksum",
        EXPECTED_DEVELOPMENT_HASH,
        hashes_before[DEVELOPMENT]
    )

    check(
        "Protected development backup checksum",
        EXPECTED_PRODUCTION_HASH,
        hashes_before[BASELINE_BACKUP]
    )

    prod = read_only_connection(
        PRODUCTION
    )

    dev = read_only_connection(
        DEVELOPMENT
    )

    for label, connection in [

        ("Production", prod),

        ("Sales development", dev)
    ]:

        check(
            f"{label}: read-only query mode",
            1,
            scalar(
                connection,
                "PRAGMA query_only"
            )
        )

        check(
            f"{label}: database integrity",
            ["ok"],
            [

                row[0]

                for row in connection.execute(
                    "PRAGMA integrity_check"
                )
            ]
        )

        check(
            f"{label}: foreign-key violations",
            0,
            sum(
                1

                for _ in connection.execute(
                    "PRAGMA foreign_key_check"
                )
            )
        )


    # ==========================================================
    # 8. SQL VIEW DEFINITION VALIDATION
    # ==========================================================

    phase = "SQL view definition validation"

    production_views = get_views(prod)

    development_views = get_views(dev)

    check(
        "Production financial view inventory",
        set(EXPECTED_FINANCIAL_VIEWS),
        set(production_views)
    )

    check(
        "Development analytical view inventory",
        set(EXPECTED_FINANCIAL_VIEWS)
        | set(EXPECTED_SALES_VIEWS),
        set(development_views)
    )

    check(
        "Development view count",
        28,
        len(development_views)
    )

    check(
        "Previous sales view names",
        set(EXPECTED_SALES_VIEWS),
        {

            row["View_Name"]

            for row in previous_inventory
        }
    )

    for row in previous_inventory:

        name = row["View_Name"]

        sql_path = (
            VIEW_DIR / row["SQL_File"]
        )

        check(
            f"{name}: SQL source exists",
            True,
            sql_path.is_file()
        )

        sql_hash = sha256_file(
            sql_path
        )

        check(
            f"{name}: SQL source checksum",
            row["SQL_SHA256"],
            sql_hash
        )

        evidence_hashes[sql_path] = sql_hash

        source_sql = normalise_sql(
            sql_path.read_text(
                encoding="utf-8"
            )
        )

        database_sql = normalise_sql(
            development_views[name]
        )

        matched = check(
            f"{name}: SQL definition agreement",
            source_sql,
            database_sql
        )

        add_report(
            "definitions",
            View_Name=name,
            SQL_File=row["SQL_File"],
            SQL_SHA256=sql_hash,
            SQL_Definition_Matched=matched
        )


    # ==========================================================
    # 9. ENTERPRISE DATA PRESERVATION
    # ==========================================================

    phase = "Enterprise data preservation"

    production_tables = get_tables(prod)

    development_tables = get_tables(dev)

    check(
        "Enterprise table inventory preserved",
        production_tables,
        development_tables
    )

    check(
        "Total database tables",
        85,
        len(production_tables)
    )

    check(
        "Physical schema preserved",
        get_schema(prod),
        get_schema(dev)
    )

    business_tables = [

        table

        for table in production_tables

        if not table.startswith("audit_")
    ]

    check(
        "Business table count",
        82,
        len(business_tables)
    )

    check(
        "Business attribute count",
        922,
        sum(

            len(columns(prod, table))

            for table in business_tables
        )
    )

    check(
        "Business primary-key count",
        82,
        sum(

            len(primary_keys(prod, table))

            for table in business_tables
        )
    )

    check(
        "Business foreign-key count",
        98,
        sum(

            len(

                prod.execute(
                    f"PRAGMA foreign_key_list({qi(table)})"
                ).fetchall()
            )

            for table in business_tables
        )
    )

    for table in production_tables:

        expected_count = count_rows(
            prod,
            table
        )

        actual_count = count_rows(
            dev,
            table
        )

        check(
            f"{table}: source record count",
            expected_count,
            actual_count
        )

        keys = primary_keys(
            prod,
            table
        )

        # Tables without declared primary keys are
        # compared using SQLite rowid.

        ordering = (

            ", ".join(
                qi(key)
                for key in keys
            )

            if keys else "rowid"
        )

        sql = (

            f"SELECT * FROM {qi(table)} "

            f"ORDER BY {ordering}"
        )

        source_cursor = prod.execute(sql)

        target_cursor = dev.execute(sql)

        compared = 0

        mismatched_rows = 0

        mismatched_cells = 0

        while True:

            source_batch = (
                source_cursor.fetchmany(5000)
            )

            target_batch = (
                target_cursor.fetchmany(5000)
            )

            if not source_batch and not target_batch:

                break

            if len(source_batch) != len(target_batch):

                raise RuntimeError(
                    f"Batch size mismatch: {table}"
                )

            for source_row, target_row in zip(
                source_batch,
                target_batch
            ):

                source_values = tuple(source_row)

                target_values = tuple(target_row)

                compared += 1

                differences = sum(

                    left != right
                    or type(left) is not type(right)

                    for left, right in zip(
                        source_values,
                        target_values
                    )
                )

                if differences:

                    mismatched_rows += 1

                    mismatched_cells += differences

        if table in business_tables:

            enterprise_rows_compared += compared

        check(
            f"{table}: complete record comparison",
            expected_count,
            compared
        )

        check(
            f"{table}: changed source rows",
            0,
            mismatched_rows
        )

        check(
            f"{table}: changed source cells",
            0,
            mismatched_cells
        )

        add_report(
            "enterprise",
            Table_Name=table,
            Business_Table=table in business_tables,
            Production_Records=expected_count,
            Development_Records=actual_count,
            Records_Compared=compared,
            Mismatched_Rows=mismatched_rows,
            Mismatched_Cells=mismatched_cells,
            Passed=True
        )

    check(
        "Enterprise business records independently compared",
        2270230,
        enterprise_rows_compared
    )


    # ==========================================================
    # 10. ANALYTICAL GRAIN VALIDATION
    # ==========================================================

    phase = "Independent analytical grain validation"

    sales_data = {}

    for row in previous_inventory:

        name = row["View_Name"]

        keys = [

            key.strip()

            for key in row[
                "Analytical_Key"
            ].split(";")

            if key.strip()
        ]

        records = get_records(
            dev,
            name
        )

        actual_count = len(records)

        expected_count = (
            EXPECTED_SALES_VIEWS[name]
        )

        check(
            f"{name}: expected records",
            expected_count,
            actual_count
        )

        check(
            f"{name}: previous inventory records",
            int(row["Record_Count"]),
            actual_count
        )

        check(
            f"{name}: analytical key availability",
            True,
            set(keys).issubset(
                set(columns(dev, name))
            )
        )

        missing_keys = sum(

            any(

                record[key] is None

                or str(record[key]).strip() == ""

                for key in keys
            )

            for record in records
        )

        unique_keys = {

            tuple(
                record[key]
                for key in keys
            )

            for record in records
        }

        check(
            f"{name}: missing analytical keys",
            0,
            missing_keys
        )

        check(
            f"{name}: unique analytical keys",
            actual_count,
            len(unique_keys)
        )

        sales_data[name] = records

        sales_view_rows += actual_count

        add_report(
            "grain",
            View_Name=name,
            Analytical_Key="; ".join(keys),
            Expected_Records=expected_count,
            Actual_Records=actual_count,
            Unique_Keys=len(unique_keys),
            Missing_Keys=missing_keys,
            Duplicate_Records=(
                actual_count - len(unique_keys)
            ),
            Passed=True
        )


    # ==========================================================
    # 11. LOAD INDEPENDENT SOURCE RECORDS
    # ==========================================================

    phase = "Independent source record loading"

    required_source_tables = (

        set(DIRECT_VIEWS)

        | {
            "SalesReturn",
            "Shipment",
            "CreditMemoLine",
            "SalesCommissionPaymentLine",
            "SalesCommissionRate",
            "Item"
        }
    )

    source_data = {

        table: get_records(prod, table)

        for table in sorted(
            required_source_tables
        )
    }

    source_indexes = {}

    for table, records in source_data.items():

        keys = primary_keys(
            prod,
            table
        )

        if keys:

            source_indexes[table] = (
                index_records(records, keys)
            )

    sales_indexes = {}

    for row in previous_inventory:

        name = row["View_Name"]

        keys = [

            key.strip()

            for key in row[
                "Analytical_Key"
            ].split(";")

            if key.strip()
        ]

        sales_indexes[name] = (
            index_records(
                sales_data[name],
                keys
            )
        )


    # ==========================================================
    # 12. DIRECT SOURCE RECORD RECONCILIATION
    # ==========================================================

    phase = "Direct source record reconciliation"

    for table, (view, key) in DIRECT_VIEWS.items():

        source_index = source_indexes[table]

        target_index = sales_indexes[view]

        check(
            f"{view}: source key coverage",
            set(source_index),
            set(target_index)
        )

        common_columns = sorted(

            set(columns(prod, table))

            & set(columns(dev, view))
        )

        check(
            f"{view}: common source columns available",
            True,
            len(common_columns) > 0
        )

        compared = 0

        mismatches = 0

        mismatch_examples = []

        for record_key, source_row in (
            source_index.items()
        ):

            target_row = target_index[
                record_key
            ]

            for field in common_columns:

                compared += 1

                if (

                    source_row[field]
                    != target_row[field]

                    or type(source_row[field])
                    is not type(target_row[field])
                ):

                    mismatches += 1

                    if len(mismatch_examples) < 10:

                        mismatch_examples.append({

                            "Key": str(record_key),

                            "Field": field,

                            "Expected":
                                source_row[field],

                            "Actual":
                                target_row[field]
                        })

        source_cell_comparisons += compared

        source_cell_failures += mismatches

        add_report(
            "records",
            Source_Table=table,
            View_Name=view,
            Source_Records=len(source_index),
            View_Records=len(target_index),
            Common_Source_Columns=len(common_columns),
            Source_Cells_Compared=compared,
            Mismatched_Cells=mismatches,
            Mismatch_Examples=json.dumps(
                mismatch_examples,
                default=str
            ),
            Passed=mismatches == 0
        )

        check(
            f"{view}: original source cell reconciliation",
            0,
            mismatches
        )


    # ==========================================================
    # 13. EXACT MONETARY VALUE VALIDATION
    # ==========================================================

    phase = "Exact monetary value validation"

    precision_fields = defaultdict(list)

    for row in precision_rows:

        table = row["Table_Name"]

        field = row["Column_Name"]

        check(
            f"{table}.{field}: approved technical scale",
            100,
            int(row["Scale_Multiplier"])
        )

        precision_fields[table].append(field)

    for table, (view, key) in DIRECT_VIEWS.items():

        for field in precision_fields.get(
            table, []
        ):

            target_field = field + "Minor"

            check(
                f"{view}.{target_field}: available",
                True,
                target_field in columns(dev, view)
            )

            compared = 0

            mismatches = 0

            invalid_types = 0

            expected_total = 0

            actual_total = 0

            for record_key, source_row in (
                source_indexes[table].items()
            ):

                target_row = (
                    sales_indexes[view][record_key]
                )

                expected = minor(
                    source_row[field]
                )

                actual = target_row[
                    target_field
                ]

                compared += 1

                if expected != actual:

                    mismatches += 1

                if actual is not None:

                    if type(actual) is not int:

                        invalid_types += 1

                    actual_total += actual

                if expected is not None:

                    expected_total += expected

            monetary_fields_validated += 1

            monetary_values_compared += compared

            add_report(
                "monetary",
                Source_Table=table,
                Source_Field=field,
                View_Name=view,
                View_Field=target_field,
                Records_Compared=compared,
                Source_Total_Minor=expected_total,
                View_Total_Minor=actual_total,
                Difference_Minor=(
                    actual_total - expected_total
                ),
                Row_Level_Mismatches=mismatches,
                Invalid_Integer_Types=invalid_types,
                Passed=(
                    mismatches == 0
                    and invalid_types == 0
                    and expected_total == actual_total
                )
            )

            check(
                f"{view}.{target_field}: Decimal agreement",
                0,
                mismatches
            )

            check(
                f"{view}.{target_field}: integer storage",
                0,
                invalid_types
            )

            check(
                f"{view}.{target_field}: exact total",
                expected_total,
                actual_total
            )

    check(
        "Direct monetary fields independently validated",
        31,
        monetary_fields_validated
    )


    # ==========================================================
    # 14. REVALIDATE ALL 22 RELATIONSHIPS
    # ==========================================================

    phase = "Independent relationship reconciliation"

    for row in relationship_rows:

        parent = row["Parent_Table"]

        parent_key = row["Parent_Key"]

        child = row["Child_Table"]

        child_key = row["Child_Key"]

        parent_values = [

            record[0]

            for record in prod.execute(
                f"SELECT {qi(parent_key)} "
                f"FROM {qi(parent)}"
            )
        ]

        child_values = [

            record[0]

            for record in prod.execute(
                f"SELECT {qi(child_key)} "
                f"FROM {qi(child)}"
            )
        ]

        populated = [

            value

            for value in child_values

            if value is not None

            and str(value).strip() != ""
        ]

        parent_set = set(parent_values)

        unmatched = sum(

            value not in parent_set

            for value in populated
        )

        maximum_children = max(

            Counter(populated).values(),

            default=0
        )

        check(
            f"{parent}.{parent_key}: unique parent key",
            len(parent_values),
            len(parent_set)
        )

        check(
            f"{parent} -> {child}: unmatched child keys",
            0,
            unmatched
        )

        check(
            f"{parent} -> {child}: observed cardinality",
            int(
                row["Maximum_Children_Per_Parent"]
            ),
            maximum_children
        )

        add_report(
            "relationships",
            Parent_Table=parent,
            Parent_Key=parent_key,
            Child_Table=child,
            Child_Key=child_key,
            Populated_Child_Keys=len(populated),
            Unmatched_Child_Keys=unmatched,
            Maximum_Children_Per_Parent=maximum_children,
            Fanout_Risk=maximum_children > 1,
            Passed=True,
            Business_Join_Approved=False
        )


    # ==========================================================
    # 15. DIMENSION AND HEADER ENRICHMENT
    # ==========================================================

    phase = "Dimension enrichment validation"

    enrichment_specs = [

        (
            "vw_sales_order_header",
            "Customer",
            "CustomerID",
            {
                "CustomerName": "CustomerName",
                "CustomerSegment": "CustomerSegment",
                "Region": "Region",
                "Industry": "Industry"
            }
        ),

        (
            "vw_sales_invoice_header",
            "Customer",
            "CustomerID",
            {
                "CustomerName": "CustomerName",
                "CustomerSegment": "CustomerSegment",
                "Region": "Region"
            }
        ),

        (
            "vw_sales_order_line",
            "SalesOrder",
            "SalesOrderID",
            {
                "OrderDate": "OrderDate",
                "RequestedDeliveryDate":
                    "RequestedDeliveryDate",
                "CustomerID": "CustomerID",
                "OrderStatus": "Status",
                "SalesRepEmployeeID":
                    "SalesRepEmployeeID",
                "CostCenterID": "CostCenterID"
            }
        ),

        (
            "vw_sales_invoice_line",
            "SalesInvoice",
            "SalesInvoiceID",
            {
                "InvoiceDate": "InvoiceDate",
                "CustomerID": "CustomerID",
                "SalesOrderID": "SalesOrderID",
                "InvoiceStatus": "Status"
            }
        ),

        (
            "vw_sales_shipment_line",
            "Shipment",
            "ShipmentID",
            {
                "SalesOrderID": "SalesOrderID",
                "ShipmentDate": "ShipmentDate",
                "DeliveryDate": "DeliveryDate",
                "WarehouseID": "WarehouseID",
                "ShipmentStatus": "Status"
            }
        ),

        (
            "vw_sales_return_line",
            "SalesReturn",
            "SalesReturnID",
            {
                "ReturnDate": "ReturnDate",
                "CustomerID": "CustomerID",
                "SalesOrderID": "SalesOrderID",
                "WarehouseID": "WarehouseID",
                "ReasonCode": "ReasonCode",
                "ReturnStatus": "Status"
            }
        ),

        (
            "vw_sales_service_billing",
            "ServiceEngagement",
            "ServiceEngagementID",
            {
                "CustomerID": "CustomerID",
                "SalesOrderID": "SalesOrderID",
                "ItemID": "ItemID",
                "EngagementStatus": "Status"
            }
        ),

        (
            "vw_sales_service_time",
            "ServiceEngagement",
            "ServiceEngagementID",
            {
                "CustomerID": "CustomerID",
                "SalesOrderID": "SalesOrderID",
                "ItemID": "ItemID"
            }
        )
    ]

    for view, parent, join_key, fields in (
        enrichment_specs
    ):

        compared = 0

        mismatches = 0

        parent_index = source_indexes[parent]

        for row in sales_data[view]:

            parent_row = parent_index.get(
                (row[join_key],)
            )

            for target_field, source_field in (
                fields.items()
            ):

                expected = (

                    parent_row[source_field]

                    if parent_row is not None

                    else None
                )

                actual = row[target_field]

                compared += 1

                if expected != actual:

                    mismatches += 1

        add_report(
            "records",
            Source_Table=parent,
            View_Name=view,
            Reconciliation_Type="Dimension enrichment",
            Source_Cells_Compared=compared,
            Mismatched_Cells=mismatches,
            Passed=mismatches == 0
        )

        source_cell_comparisons += compared

        source_cell_failures += mismatches

        check(
            f"{view}: {parent} enrichment",
            0,
            mismatches
        )


    # ==========================================================
    # 16. COMMERCIAL HEADER-TO-LINE RECONCILIATION
    # ==========================================================

    phase = "Commercial arithmetic reconciliation"

    order_lines = group_records(
        source_data["SalesOrderLine"],
        "SalesOrderID"
    )

    invoice_lines = group_records(
        source_data["SalesInvoiceLine"],
        "SalesInvoiceID"
    )

    credit_lines = group_records(
        source_data["CreditMemoLine"],
        "CreditMemoID"
    )

    commercial_specs = [

        (
            "SalesOrder",
            "SalesOrderID",
            "OrderTotal",
            order_lines
        ),

        (
            "SalesInvoice",
            "SalesInvoiceID",
            "SubTotal",
            invoice_lines
        ),

        (
            "CreditMemo",
            "CreditMemoID",
            "SubTotal",
            credit_lines
        )
    ]

    for table, key, amount, grouped_lines in (
        commercial_specs
    ):

        mismatches = 0

        for row in source_data[table]:

            expected = sum_minor(

                grouped_lines.get(
                    row[key],
                    []
                ),

                "LineTotal"
            )

            actual = minor(
                row[amount]
            )

            if expected != actual:

                mismatches += 1

        check(
            f"{table}: independent header-line totals",
            0,
            mismatches
        )

    for table, freight_field in [

        ("SalesInvoice", "FreightAmount"),

        ("CreditMemo", "FreightCreditAmount")
    ]:

        mismatches = 0

        for row in source_data[table]:

            expected = (

                minor(row["SubTotal"])

                + minor(row[freight_field])

                + minor(row["TaxAmount"])
            )

            actual = minor(
                row["GrandTotal"]
            )

            if expected != actual:

                mismatches += 1

        check(
            f"{table}: independent grand total",
            0,
            mismatches
        )

    payment_mismatches = 0

    for row in source_data[
        "SalesCommissionPayment"
    ]:

        expected = (

            minor(row["GrossAccrualAmount"])

            - minor(row["AdjustmentAmount"])
        )

        actual = minor(
            row["NetPaymentAmount"]
        )

        if expected != actual:

            payment_mismatches += 1

    check(
        "Independent commission payment arithmetic",
        0,
        payment_mismatches
    )


    # ==========================================================
    # 17. INDEPENDENT FULFILMENT RECONSTRUCTION
    # ==========================================================

    phase = "Independent fulfilment reconstruction"

    shipments_by_line = group_records(

        source_data["ShipmentLine"],

        "SalesOrderLineID"
    )

    shipment_headers = source_indexes[
        "Shipment"
    ]

    fulfilment_index = sales_indexes[
        "vw_sales_order_fulfilment"
    ]

    initial_failures = measure_failures

    tolerance = Decimal("0.000001")

    item_mismatches = 0

    order_mismatches = 0

    for order_line in source_data[
        "SalesOrderLine"
    ]:

        line_id = order_line[
            "SalesOrderLineID"
        ]

        children = shipments_by_line.get(
            line_id,
            []
        )

        ordered = decimal_value(
            order_line["Quantity"]
        )

        shipped = sum_decimal(
            children,
            "QuantityShipped"
        )

        target = fulfilment_index[
            (line_id,)
        ]

        for child in children:

            if child["ItemID"] != order_line["ItemID"]:

                item_mismatches += 1

            header = shipment_headers[
                (child["ShipmentID"],)
            ]

            if (

                header["SalesOrderID"]

                != order_line["SalesOrderID"]
            ):

                order_mismatches += 1

        if ordered <= 0:

            classification = (
                "Nonpositive order quantity"
            )

        elif not children:

            classification = (
                "No observed shipment"
            )

        elif shipped > ordered + tolerance:

            classification = "Overshipped"

        elif shipped >= ordered - tolerance:

            classification = "Fully shipped"

        else:

            classification = "Partially shipped"

        fulfilment_counts[
            classification
        ] += 1

        fulfilment_pct = (

            Decimal("100")

            * min(shipped, ordered)

            / ordered

            if ordered > 0

            else None
        )

        headers = [

            shipment_headers[
                (child["ShipmentID"],)
            ]

            for child in children
        ]

        expected_measures = {

            "OrderedQuantity": ordered,

            "ShippedQuantity": shipped,

            "UnshippedQuantity": max(
                ordered - shipped,
                Decimal("0")
            ),

            "ShipmentLineCount": len(children),

            "ShipmentCount": len({

                child["ShipmentID"]

                for child in children
            }),

            "ShippedStandardCostMinor":
                sum_minor(
                    children,
                    "ExtendedStandardCost"
                ),

            "FirstShipmentDate":
                minimum_date(
                    headers,
                    "ShipmentDate"
                ),

            "LastShipmentDate":
                maximum_date(
                    headers,
                    "ShipmentDate"
                ),

            "LastObservedDeliveryDate":
                maximum_date(
                    headers,
                    "DeliveryDate"
                ),

            "FulfilmentClassification":
                classification,

            "DiagnosticFulfilmentPct":
                fulfilment_pct
        }

        approximate_fields = {

            "OrderedQuantity",

            "ShippedQuantity",

            "UnshippedQuantity",

            "DiagnosticFulfilmentPct"
        }

        for field, expected in (
            expected_measures.items()
        ):

            compare_measure(

                "fulfilment",

                "vw_sales_order_fulfilment",

                line_id,

                field,

                expected,

                target[field],

                tolerance=(
                    tolerance

                    if field in approximate_fields

                    else None
                )
            )

    check(
        "Fulfilment measure mismatches",
        0,
        measure_failures - initial_failures
    )

    check(
        "Independent fulfilment classification",
        {
            "Fully shipped": 21638,
            "Partially shipped": 179,
            "No observed shipment": 452
        },
        dict(fulfilment_counts)
    )

    check(
        "Shipment-to-order item mismatches",
        0,
        item_mismatches
    )

    check(
        "Shipment-to-order header mismatches",
        0,
        order_mismatches
    )


    # ==========================================================
    # 18. INDEPENDENT RETURN RECONSTRUCTION
    # ==========================================================

    phase = "Independent return reconstruction"

    returns_by_shipment = group_records(

        source_data["SalesReturnLine"],

        "ShipmentLineID"
    )

    return_headers = source_indexes[
        "SalesReturn"
    ]

    return_index = sales_indexes[
        "vw_sales_shipment_return_summary"
    ]

    initial_failures = measure_failures

    over_returned = 0

    return_item_mismatches = 0

    for shipment in source_data[
        "ShipmentLine"
    ]:

        shipment_line_id = shipment[
            "ShipmentLineID"
        ]

        children = returns_by_shipment.get(
            shipment_line_id,
            []
        )

        shipped = decimal_value(
            shipment["QuantityShipped"]
        )

        returned = sum_decimal(
            children,
            "QuantityReturned"
        )

        target = return_index[
            (shipment_line_id,)
        ]

        if returned > shipped + tolerance:

            over_returned += 1

        for child in children:

            if child["ItemID"] != shipment["ItemID"]:

                return_item_mismatches += 1

        headers = [

            return_headers[
                (child["SalesReturnID"],)
            ]

            for child in children
        ]

        return_pct = (

            Decimal("100")
            * returned
            / shipped

            if shipped > 0

            else None
        )

        expected_measures = {

            "ShippedQuantity": shipped,

            "ReturnedQuantity": returned,

            "ReturnLineCount": len(children),

            "ShippedStandardCostMinor":
                minor(
                    shipment["ExtendedStandardCost"]
                ),

            "ReturnedStandardCostMinor":
                sum_minor(
                    children,
                    "ExtendedStandardCost"
                ),

            "FirstReturnDate":
                minimum_date(
                    headers,
                    "ReturnDate"
                ),

            "LastReturnDate":
                maximum_date(
                    headers,
                    "ReturnDate"
                ),

            "DiagnosticReturnPct":
                return_pct
        }

        approximate_fields = {

            "ShippedQuantity",

            "ReturnedQuantity",

            "DiagnosticReturnPct"
        }

        for field, expected in (
            expected_measures.items()
        ):

            compare_measure(

                "returns",

                "vw_sales_shipment_return_summary",

                shipment_line_id,

                field,

                expected,

                target[field],

                tolerance=(
                    tolerance

                    if field in approximate_fields

                    else None
                )
            )

    check(
        "Return measure mismatches",
        0,
        measure_failures - initial_failures
    )

    check(
        "Over-returned shipment lines",
        0,
        over_returned
    )

    check(
        "Return-to-shipment item mismatches",
        0,
        return_item_mismatches
    )


    # ==========================================================
    # 19. SERVICE ENGAGEMENT RECONSTRUCTION
    # ==========================================================

    phase = "Independent service reconstruction"

    billing_groups = group_records(

        source_data["ServiceBillingLine"],

        "ServiceEngagementID"
    )

    labour_groups = group_records(

        source_data["ServiceTimeEntry"],

        "ServiceEngagementID"
    )

    service_index = sales_indexes[
        "vw_sales_service_engagement_summary"
    ]

    initial_failures = measure_failures

    for engagement in source_data[
        "ServiceEngagement"
    ]:

        engagement_id = engagement[
            "ServiceEngagementID"
        ]

        billing = billing_groups.get(
            engagement_id,
            []
        )

        labour = labour_groups.get(
            engagement_id,
            []
        )

        target = service_index[
            (engagement_id,)
        ]

        billing_minor = sum_minor(
            billing,
            "LineAmount"
        )

        labour_minor = sum_minor(
            labour,
            "ExtendedCost"
        )

        expected_measures = {

            "BillingLineCount":
                len(billing),

            "TimeEntryCount":
                len(labour),

            "BilledHours":
                sum_decimal(
                    billing,
                    "BilledHours"
                ),

            "RecordedBillableHours":
                sum_decimal(
                    labour,
                    "BillableHours"
                ),

            "RecordedNonBillableHours":
                sum_decimal(
                    labour,
                    "NonBillableHours"
                ),

            "RecordedBillingMinor":
                billing_minor,

            "RecordedLabourCostMinor":
                labour_minor,

            "DiagnosticLabourContributionMinor":
                billing_minor - labour_minor
        }

        approximate_fields = {

            "BilledHours",

            "RecordedBillableHours",

            "RecordedNonBillableHours"
        }

        for field, expected in (
            expected_measures.items()
        ):

            compare_measure(

                "service",

                "vw_sales_service_engagement_summary",

                engagement_id,

                field,

                expected,

                target[field],

                tolerance=(
                    tolerance

                    if field in approximate_fields

                    else None
                )
            )

    check(
        "Service engagement measure mismatches",
        0,
        measure_failures - initial_failures
    )

    check(
        "Service billing allocation",
        439,
        sum(

            row["BillingLineCount"]

            for row in sales_data[
                "vw_sales_service_engagement_summary"
            ]
        )
    )

    check(
        "Service time allocation",
        2872,
        sum(

            row["TimeEntryCount"]

            for row in sales_data[
                "vw_sales_service_engagement_summary"
            ]
        )
    )

    check(
        "Service billing monetary aggregation",
        sum_minor(
            source_data["ServiceBillingLine"],
            "LineAmount"
        ),
        sum(

            row["RecordedBillingMinor"]

            for row in sales_data[
                "vw_sales_service_engagement_summary"
            ]
        )
    )

    check(
        "Service labour monetary aggregation",
        sum_minor(
            source_data["ServiceTimeEntry"],
            "ExtendedCost"
        ),
        sum(

            row["RecordedLabourCostMinor"]

            for row in sales_data[
                "vw_sales_service_engagement_summary"
            ]
        )
    )


    # ==========================================================
    # 20. SERVICE BILLING AND INVOICE OVERLAP
    # ==========================================================

    phase = "Service invoice overlap validation"

    invoice_line_index = source_indexes[
        "SalesInvoiceLine"
    ]

    service_invoice_ids = []

    unmatched_service_invoices = 0

    billing_amount_mismatches = 0

    for row in source_data[
        "ServiceBillingLine"
    ]:

        invoice_line_id = row[
            "SalesInvoiceLineID"
        ]

        service_invoice_ids.append(
            invoice_line_id
        )

        invoice_line = invoice_line_index.get(
            (invoice_line_id,)
        )

        if invoice_line is None:

            unmatched_service_invoices += 1

            continue

        if (

            minor(row["LineAmount"])

            != minor(invoice_line["LineTotal"])
        ):

            billing_amount_mismatches += 1

    check(
        "Service billing invoice-line matches",
        0,
        unmatched_service_invoices
    )

    check(
        "Service billing invoice amount mismatches",
        0,
        billing_amount_mismatches
    )

    check(
        "Unique service billing invoice-line references",
        439,
        len(set(service_invoice_ids))
    )

    missing_shipment_invoice_ids = {

        row["SalesInvoiceLineID"]

        for row in source_data[
            "SalesInvoiceLine"
        ]

        if row["ShipmentLineID"] is None

        or str(
            row["ShipmentLineID"]
        ).strip() == ""
    }

    check(
        "Invoice lines without shipment references",
        439,
        len(missing_shipment_invoice_ids)
    )

    service_shipment_overlap = len(

        missing_shipment_invoice_ids

        & set(service_invoice_ids)
    )

    add_report(
        "service",
        View_Name="vw_sales_service_billing",
        Measure="Service invoice lines without shipment",
        Expected_Value=439,
        Actual_Value=service_shipment_overlap,
        Passed=service_shipment_overlap == 439
    )

    if service_shipment_overlap != 439:

        issue(
            "Review",
            "Service shipment classification",
            "The service billing invoice-line set does "
            "not exactly equal the invoice lines without "
            "shipment references."
        )

    else:

        log(
            "Service billing records exactly correspond "
            "to invoice lines without shipment references."
        )


    # ==========================================================
    # 21. CUSTOMER MONTHLY ACTIVITY
    # ==========================================================

    phase = "Independent customer monthly activity"

    customer_months = defaultdict(list)

    order_months = defaultdict(list)

    invoice_months = defaultdict(list)

    for row in source_data["SalesOrder"]:

        year, month = year_month(
            row["OrderDate"]
        )

        customer_months[
            (
                row["CustomerID"],
                year,
                month
            )
        ].append(row)

        order_months[
            (year, month)
        ].append(row)

    for row in source_data["SalesInvoice"]:

        year, month = year_month(
            row["InvoiceDate"]
        )

        invoice_months[
            (year, month)
        ].append(row)

    customer_month_index = sales_indexes[
        "vw_sales_customer_monthly_activity"
    ]

    validate_group_keys(

        "Customer monthly activity",

        customer_months,

        customer_month_index
    )

    initial_failures = measure_failures

    for key, records in customer_months.items():

        target = customer_month_index[key]

        expected_measures = {

            "OrderCount":
                len(records),

            "RecordedOrderValueMinor":
                sum_minor(
                    records,
                    "OrderTotal"
                ),

            "FirstObservedOrderDate":
                minimum_date(
                    records,
                    "OrderDate"
                ),

            "LastObservedOrderDate":
                maximum_date(
                    records,
                    "OrderDate"
                ),

            "MultipleOrdersInMonth":
                int(len(records) >= 2)
        }

        for field, expected in (
            expected_measures.items()
        ):

            compare_measure(

                "monthly",

                "vw_sales_customer_monthly_activity",

                key,

                field,

                expected,

                target[field]
            )

    check(
        "Customer monthly measure mismatches",
        0,
        measure_failures - initial_failures
    )

    check(
        "Customer monthly groups",
        3868,
        len(customer_months)
    )

    check(
        "Observed purchasing customers",
        211,
        len({

            row["CustomerID"]

            for row in source_data["SalesOrder"]
        })
    )


    # ==========================================================
    # 22. MONTHLY ORDER PERFORMANCE
    # ==========================================================

    phase = "Independent monthly order performance"

    order_month_index = sales_indexes[
        "vw_sales_monthly_order_performance"
    ]

    validate_group_keys(

        "Monthly order performance",

        order_months,

        order_month_index
    )

    initial_failures = measure_failures

    for key, records in order_months.items():

        target = order_month_index[key]

        total_minor = sum_minor(
            records,
            "OrderTotal"
        )

        average_order_value = (

            Decimal(total_minor)

            / Decimal("100")

            / Decimal(len(records))
        )

        expected_measures = {

            "OrderCount":
                len(records),

            "ObservedPurchasingCustomers":
                len({

                    row["CustomerID"]

                    for row in records

                    if row["CustomerID"] is not None
                }),

            "RecordedOrderValueMinor":
                total_minor,

            "FirstObservedOrderDate":
                minimum_date(
                    records,
                    "OrderDate"
                ),

            "LastObservedOrderDate":
                maximum_date(
                    records,
                    "OrderDate"
                ),

            "DiagnosticAverageOrderValue":
                average_order_value
        }

        for field, expected in (
            expected_measures.items()
        ):

            compare_measure(

                "monthly",

                "vw_sales_monthly_order_performance",

                key,

                field,

                expected,

                target[field],

                tolerance=(
                    tolerance

                    if field == "DiagnosticAverageOrderValue"

                    else None
                )
            )

    check(
        "Monthly order measure mismatches",
        0,
        measure_failures - initial_failures
    )

    check(
        "Monthly order reporting groups",
        36,
        len(order_months)
    )


    # ==========================================================
    # 23. MONTHLY INVOICE PERFORMANCE
    # ==========================================================

    phase = "Independent monthly invoice performance"

    invoice_month_index = sales_indexes[
        "vw_sales_monthly_invoice_performance"
    ]

    validate_group_keys(

        "Monthly invoice performance",

        invoice_months,

        invoice_month_index
    )

    initial_failures = measure_failures

    for key, records in invoice_months.items():

        target = invoice_month_index[key]

        expected_measures = {

            "InvoiceCount":
                len(records),

            "ObservedInvoicedCustomers":
                len({

                    row["CustomerID"]

                    for row in records

                    if row["CustomerID"] is not None
                }),

            "RecordedInvoiceSubtotalMinor":
                sum_minor(
                    records,
                    "SubTotal"
                ),

            "RecordedFreightMinor":
                sum_minor(
                    records,
                    "FreightAmount"
                ),

            "RecordedTaxMinor":
                sum_minor(
                    records,
                    "TaxAmount"
                ),

            "RecordedInvoiceGrandTotalMinor":
                sum_minor(
                    records,
                    "GrandTotal"
                ),

            "FirstObservedInvoiceDate":
                minimum_date(
                    records,
                    "InvoiceDate"
                ),

            "LastObservedInvoiceDate":
                maximum_date(
                    records,
                    "InvoiceDate"
                )
        }

        for field, expected in (
            expected_measures.items()
        ):

            compare_measure(

                "monthly",

                "vw_sales_monthly_invoice_performance",

                key,

                field,

                expected,

                target[field]
            )

    check(
        "Monthly invoice measure mismatches",
        0,
        measure_failures - initial_failures
    )

    check(
        "Monthly invoice reporting groups",
        36,
        len(invoice_months)
    )


    # ==========================================================
    # 24. INDEPENDENT AGGREGATE MONETARY TOTALS
    # ==========================================================

    phase = "Aggregate monetary reconciliation"

    aggregate_specs = [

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

    for table, field, view, target_field in (
        aggregate_specs
    ):

        expected = sum_minor(
            source_data[table],
            field
        )

        actual_values = [

            row[target_field]

            for row in sales_data[view]

            if row[target_field] is not None
        ]

        actual = sum(actual_values)

        invalid_types = sum(

            type(value) is not int

            for value in actual_values
        )

        check(
            f"{view}.{target_field}: exact aggregate total",
            expected,
            actual
        )

        check(
            f"{view}.{target_field}: integer aggregate",
            0,
            invalid_types
        )

        add_report(
            "monetary",
            Source_Table=table,
            Source_Field=field,
            View_Name=view,
            View_Field=target_field,
            Reconciliation_Type="Independent aggregate",
            Source_Total_Minor=expected,
            View_Total_Minor=actual,
            Difference_Minor=actual - expected,
            Invalid_Integer_Types=invalid_types,
            Passed=True
        )

    check(
        "Complete monetary reconciliation coverage",
        42,
        len(reports["monetary"])
    )


    # ==========================================================
    # 25. FINANCIAL VIEW PRESERVATION
    # ==========================================================

    phase = "Independent financial view preservation"

    for view, expected_count in (
        EXPECTED_FINANCIAL_VIEWS.items()
    ):

        check(
            f"{view}: SQL definition preserved",
            production_views[view],
            development_views[view]
        )

        check(
            f"{view}: source count",
            expected_count,
            count_rows(prod, view)
        )

        check(
            f"{view}: development count",
            expected_count,
            count_rows(dev, view)
        )

        # Compare complete financial view results as
        # multisets using bounded-memory row hashing.

        def row_digest_counts(connection):

            counts = Counter()

            cursor = connection.execute(
                f"SELECT * FROM {qi(view)}"
            )

            for row in cursor:

                payload = json.dumps(

                    list(row),

                    ensure_ascii=False,

                    separators=(",", ":"),

                    allow_nan=False
                ).encode("utf-8")

                digest = hashlib.sha256(
                    payload
                ).digest()

                counts[digest] += 1

            return counts

        source_hash_counts = (
            row_digest_counts(prod)
        )

        target_hash_counts = (
            row_digest_counts(dev)
        )

        missing_records = sum(

            (
                source_hash_counts
                - target_hash_counts
            ).values()
        )

        unexpected_records = sum(

            (
                target_hash_counts
                - source_hash_counts
            ).values()
        )

        check(
            f"{view}: missing financial records",
            0,
            missing_records
        )

        check(
            f"{view}: unexpected financial records",
            0,
            unexpected_records
        )

        add_report(
            "financial",
            View_Name=view,
            Expected_Records=expected_count,
            Records_Compared=sum(
                source_hash_counts.values()
            ),
            Missing_Records=missing_records,
            Unexpected_Records=unexpected_records,
            SQL_Definition_Preserved=True,
            Passed=True
        )

        del source_hash_counts

        del target_hash_counts

    ledger_totals = tuple(

        dev.execute("""
            SELECT
                COUNT(*),
                SUM(DebitMinor),
                SUM(CreditMinor)
            FROM vw_fin_general_ledger
        """).fetchone()
    )

    check(
        "Certified financial ledger totals",
        (
            815921,
            73194990831,
            73194990831
        ),
        ledger_totals
    )


    # ==========================================================
    # 26. BUSINESS REVIEW REQUIREMENTS
    # ==========================================================

    phase = "Outstanding business review requirements"

    # Carry forward every unresolved Script 19B review.
    # Technical validation does not approve business semantics.

    for row in previous_exceptions:

        if row["Priority"] == "Review":

            issue(

                "Review",

                row["Area"],

                "Carried forward from Script 19B: "
                + row["Issue"]
            )

    additional_reviews = [

        (
            "Independent monetary coverage",
            "31 direct monetary fields and 11 aggregate "
            "reconciliations validated. The remaining "
            "precision-register fields are not directly "
            "exposed by the current view architecture."
        ),

        (
            "Quantity and working-hour precision",
            "Independent Decimal reconstruction uses "
            "a tolerance of 0.000001 when comparing "
            "diagnostic SQLite REAL quantities, hours "
            "and ratios."
        ),

        (
            "Commission allocation",
            "Payment header arithmetic is validated. "
            "Full polymorphic payment-line allocation "
            "and accounting interpretation remain outside "
            "this technical certification."
        ),

        (
            "Customer retention",
            "Customer monthly activity is technically "
            "validated. Annual retention and comparable "
            "cohort definitions require subsequent "
            "analytical approval."
        ),

        (
            "Business KPI certification",
            "No sales KPI has received final business "
            "approval through this script."
        ),

        (
            "Production promotion",
            "Independent validation does not modify "
            "production. Explicit controlled promotion "
            "is required in Script 19D."
        )
    ]

    for area, message in additional_reviews:

        issue(
            "Review",
            area,
            message
        )


    # ==========================================================
    # 27. FINAL TECHNICAL CONTROLS
    # ==========================================================

    phase = "Final technical validation"

    check(
        "Independent sales view definitions",
        20,
        len(reports["definitions"])
    )

    check(
        "Independent analytical grain validations",
        20,
        len(reports["grain"])
    )

    check(
        "Independent relationship validations",
        22,
        len(reports["relationships"])
    )

    check(
        "Financial views independently reconciled",
        8,
        len(reports["financial"])
    )

    check(
        "Enterprise tables independently reconciled",
        85,
        len(reports["enterprise"])
    )

    check(
        "Independent source cell mismatches",
        0,
        source_cell_failures
    )

    check(
        "Independent measure comparison failures",
        0,
        measure_failures
    )

    check(
        "Database modification count: production",
        0,
        prod.total_changes
    )

    check(
        "Database modification count: development",
        0,
        dev.total_changes
    )

    check(
        "Final failed technical controls",
        0,
        sum(

            not row["Passed"]

            for row in reports["controls"]
        )
    )

    execution_completed = True

    log(
        "Independent database validation completed."
    )


# ==============================================================
# 28. ERROR HANDLING
# ==============================================================

except BaseException as error:

    execution_completed = False

    issue(
        "Critical",
        "Execution",
        f"{type(error).__name__}: {error}"
    )

    log(
        traceback.format_exc()
    )


# ==============================================================
# 29. FINAL DATABASE AND EVIDENCE PROTECTION
# ==============================================================

finally:

    phase = "Final database protection"

    for connection in connections:

        try:

            connection.close()

        except Exception as error:

            execution_completed = False

            issue(
                "Critical",
                "Database closure",
                str(error)
            )

    for path, expected_hash in (
        hashes_before.items()
    ):

        try:

            hashes_after[path] = sha256_file(
                path
            )

            check(
                f"{path.name}: final checksum preserved",
                expected_hash,
                hashes_after[path]
            )

            check(
                f"{path.name}: final sidecars absent",
                [],
                sidecars(path)
            )

        except Exception as error:

            execution_completed = False

            issue(
                "Critical",
                "Database protection",
                str(error)
            )

    for path, expected_hash in (
        evidence_hashes.items()
    ):

        try:

            check(
                f"{path.name}: evidence preserved",
                expected_hash,
                sha256_file(path)
            )

        except Exception as error:

            execution_completed = False

            issue(
                "Critical",
                "Evidence protection",
                str(error)
            )


# ==============================================================
# 30. GENERATE VALIDATION REPORTS
# ==============================================================

phase = "Validation report generation"

try:

    for key, rows in reports.items():

        write_csv(
            OUTPUTS[key],
            rows
        )

    reports_generated = all(

        OUTPUTS[key].is_file()

        for key in reports
    )

except Exception as error:

    reports_generated = False

    issue(
        "Critical",
        "Report generation",
        str(error)
    )

    log(
        traceback.format_exc()
    )


# ==============================================================
# 31. FINAL CERTIFICATION CALCULATIONS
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

production_unchanged = (

    hashes_before.get(PRODUCTION)

    == hashes_after.get(PRODUCTION)

    == EXPECTED_PRODUCTION_HASH
)

development_unchanged = (

    hashes_before.get(DEVELOPMENT)

    == hashes_after.get(DEVELOPMENT)

    == EXPECTED_DEVELOPMENT_HASH
)

financial_development_unchanged = (

    FINANCIAL_DEVELOPMENT in hashes_before

    and hashes_before.get(
        FINANCIAL_DEVELOPMENT
    )

    == hashes_after.get(
        FINANCIAL_DEVELOPMENT
    )
)

backup_unchanged = (

    hashes_before.get(BASELINE_BACKUP)

    == hashes_after.get(BASELINE_BACKUP)

    == EXPECTED_PRODUCTION_HASH
)

validation_passed = (

    execution_completed

    and reports_generated

    and production_unchanged

    and development_unchanged

    and financial_development_unchanged

    and backup_unchanged

    and failed_controls == 0

    and critical_exceptions == 0

    and measure_failures == 0

    and source_cell_failures == 0

    and monetary_fields_validated == 31

    and len(reports["monetary"]) == 42

    and len(reports["definitions"]) == 20

    and len(reports["grain"]) == 20

    and len(reports["financial"]) == 8

    and len(reports["relationships"]) == 22

    and enterprise_rows_compared == 2270230
)

elapsed = (

    datetime.now() - START_TIME

).total_seconds()


# ==============================================================
# 32. EXECUTIVE VALIDATION SUMMARY
# ==============================================================

summary = [

    "=" * 76,

    "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",

    "INDEPENDENT SALES SQL VIEW VALIDATION",

    "STAGE 4.7.3.3.2C",

    "=" * 76,

    f"Run ID: {RUN_ID}",

    f"Previous development run: {EXPECTED_PREVIOUS_RUN}",

    "",

    "DATABASE PROTECTION",

    "-" * 76,

    f"Production checksum before: "
    f"{hashes_before.get(PRODUCTION)}",

    f"Production checksum after: "
    f"{hashes_after.get(PRODUCTION)}",

    f"Development checksum before: "
    f"{hashes_before.get(DEVELOPMENT)}",

    f"Development checksum after: "
    f"{hashes_after.get(DEVELOPMENT)}",

    f"Production database unchanged: "
    f"{production_unchanged}",

    f"Sales development database unchanged: "
    f"{development_unchanged}",

    f"Previous financial development unchanged: "
    f"{financial_development_unchanged}",

    f"Development backup unchanged: "
    f"{backup_unchanged}",

    "",

    "ENTERPRISE DATA PRESERVATION",

    "-" * 76,

    f"Enterprise tables reconciled: "
    f"{len(reports['enterprise'])}",

    f"Enterprise business records compared: "
    f"{enterprise_rows_compared:,}",

    f"Enterprise source cell mismatches: "
    f"{sum(row.get('Mismatched_Cells', 0) for row in reports['enterprise']):,}",

    "",

    "SALES VIEW VALIDATION",

    "-" * 76,

    f"Sales SQL definitions validated: "
    f"{len(reports['definitions'])}",

    f"Sales analytical grains validated: "
    f"{len(reports['grain'])}",

    f"Sales analytical view records: "
    f"{sales_view_rows:,}",

    f"Analytical relationships validated: "
    f"{len(reports['relationships'])}",

    f"Direct source cell comparisons: "
    f"{source_cell_comparisons:,}",

    f"Direct source cell mismatches: "
    f"{source_cell_failures:,}",

    "",

    "MONETARY AND MEASURE RECONCILIATION",

    "-" * 76,

    f"Direct monetary fields validated: "
    f"{monetary_fields_validated}",

    f"Individual monetary values compared: "
    f"{monetary_values_compared:,}",

    f"Total monetary reconciliations: "
    f"{len(reports['monetary'])}",

    f"Monetary reconciliation failures: "
    f"{sum(not row['Passed'] for row in reports['monetary'])}",

    f"Independent measure comparisons: "
    f"{measure_comparisons:,}",

    f"Independent measure comparison failures: "
    f"{measure_failures:,}",

    "",

    "FULFILMENT RECONSTRUCTION",

    "-" * 76
]

for classification, count in sorted(
    fulfilment_counts.items()
):

    summary.append(
        f"{classification}: {count:,}"
    )

summary.extend([

    "",

    "FINANCIAL VIEW PRESERVATION",

    "-" * 76,

    f"Financial views independently reconciled: "
    f"{len(reports['financial'])}",

    f"Financial view records compared: "
    f"{sum(row.get('Records_Compared', 0) for row in reports['financial']):,}",

    "",

    "=" * 76,

    "FINAL INDEPENDENT VALIDATION STATUS",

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

    f"Production database unchanged: "
    f"{production_unchanged}",

    f"Sales development database unchanged: "
    f"{development_unchanged}",

    f"Previous financial development unchanged: "
    f"{financial_development_unchanged}",

    f"Validation execution completed: "
    f"{execution_completed}",

    f"Validation reports generated: "
    f"{reports_generated}",

    f"Independent sales SQL validation passed: "
    f"{validation_passed}",

    f"Ready for controlled production promotion: "
    f"{validation_passed}",

    "Production promotion performed: False",

    "Production promotion authorised: False",

    "Business metric approval completed: False",

    "Sales KPIs certified: 0",

    "Enterprise reporting currency confirmed: False",

    f"Execution time in seconds: {elapsed:.2f}",

    f"Completion date: "
    f"{datetime.now():%Y-%m-%d %H:%M:%S}"
])

summary_text = "\n".join(summary)


# ==============================================================
# 33. PROMOTION READINESS CERTIFICATE
# ==============================================================

certificate = {

    "Project":
        "Enterprise Business Health Intelligence",

    "Stage":
        "4.7.3.3.2C",

    "Script":
        "19C_sales_view_validation.py",

    "Run_ID":
        RUN_ID,

    "Previous_Development_Run_ID":
        EXPECTED_PREVIOUS_RUN,

    "Production_SHA256":
        hashes_after.get(PRODUCTION),

    "Sales_Development_SHA256":
        hashes_after.get(DEVELOPMENT),

    "Previous_Financial_Development_SHA256":
        hashes_after.get(FINANCIAL_DEVELOPMENT),

    "Development_Backup_SHA256":
        hashes_after.get(BASELINE_BACKUP),

    "Sales_Views_Validated":
        len(reports["grain"]),

    "Financial_Views_Preserved":
        len(reports["financial"]),

    "Enterprise_Business_Records_Compared":
        enterprise_rows_compared,

    "Monetary_Reconciliations":
        len(reports["monetary"]),

    "Direct_Monetary_Fields_Validated":
        monetary_fields_validated,

    "Independent_Measure_Comparisons":
        measure_comparisons,

    "Independent_Measure_Failures":
        measure_failures,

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

    "Production_Unchanged":
        production_unchanged,

    "Sales_Development_Unchanged":
        development_unchanged,

    "Independent_Validation_Passed":
        validation_passed,

    "Ready_For_Controlled_Production_Promotion":
        validation_passed,

    "Production_Promotion_Authorised":
        False,

    "Production_Promotion_Performed":
        False,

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

    "Validation_Report_SHA256": {

        OUTPUTS[key].name:
            sha256_file(OUTPUTS[key])

        for key in reports

        if OUTPUTS[key].is_file()
    },

    "Completion_Date":
        datetime.now().isoformat()
}


# ==============================================================
# 34. PUBLISH FINAL REPORTS
# ==============================================================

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
        "Independent sales SQL validation passed: "
        f"{validation_passed}"
    )

    # Publish readiness certificate last.

    write_text(
        OUTPUTS["certificate"],
        json.dumps(
            certificate,
            indent=4,
            default=str
        )
    )

except Exception as error:

    validation_passed = False

    print(
        f"Final report publication failed: {error}",
        flush=True
    )


# ==============================================================
# 35. EXECUTION EXIT STATUS
# ==============================================================

if not validation_passed:

    raise SystemExit(1)

raise SystemExit(0)