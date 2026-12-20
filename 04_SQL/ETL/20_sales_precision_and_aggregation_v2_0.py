"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
================================================================
Stage 4.7.3.4
Sales Precision and Aggregation Validation

Script: 20_sales_precision_and_aggregation.py
Version: 1.0

Purpose:
    Establish reproducible sales calculation standards.
    Validate commercial aggregation and monetary precision.
    Preserve the certified production database.

Dependencies:
    Python standard library only.
================================================================
"""

import csv
import hashlib
import json
import sqlite3
import traceback

from pathlib import Path
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP, getcontext
from collections import defaultdict


# ==============================================================
# 1. PROJECT CONFIGURATION
# ==============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"

DATABASE = (
    SQL_ROOT / "Database"
    / "enterprise_business_health.db"
)

VALIDATION = SQL_ROOT / "Validation"

DOCUMENTATION = ROOT / "09_Documentation"

CERTIFICATE = (
    VALIDATION / "237_sales_recovery_certificate.json"
)

PRECISION_REGISTER = (
    VALIDATION / "179_sales_monetary_precision_assessment.csv"
)

EXPECTED_HASH = (
    "A5E569601036852E665055562091165D84D2B1209F49572C193BE2F50CB64264"
)

EXPECTED_RECOVERY_RUN = (
    "20261210_210851_785939"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

START_TIME = datetime.now()

getcontext().prec = 100

ZERO = Decimal("0")
CENT = Decimal("0.01")
TOLERANCE = Decimal("0.000001")

VALIDATION.mkdir(
    parents=True,
    exist_ok=True
)

DOCUMENTATION.mkdir(
    parents=True,
    exist_ok=True
)


# ==============================================================
# 2. OUTPUT FILES
# ==============================================================

OUTPUTS = {
    "precision":
        "239_sales_monetary_precision_validation.csv",

    "orders":
        "240_sales_order_aggregation.csv",

    "invoices":
        "241_sales_invoice_aggregation.csv",

    "customers":
        "242_sales_customer_metrics.csv",

    "growth":
        "243_sales_period_growth.csv",

    "fulfilment":
        "244_sales_fulfilment_aggregation.csv",

    "returns":
        "245_sales_return_aggregation.csv",

    "refunds":
        "246_sales_credit_refund_reconciliation.csv",

    "services":
        "247_sales_service_contribution.csv",

    "commissions":
        "248_sales_commission_reconciliation.csv",

    "financial":
        "249_sales_financial_integration.csv",

    "standards":
        "250_sales_calculation_standards.csv",

    "controls":
        "251_sales_precision_validation_controls.csv",

    "exceptions":
        "252_sales_precision_validation_exceptions.csv"
}

SUMMARY = (
    VALIDATION
    / "253_sales_precision_validation_summary.txt"
)

FINAL_CERTIFICATE = (
    VALIDATION
    / "254_sales_precision_certificate.json"
)

LOG_FILE = (
    VALIDATION
    / "255_sales_precision_execution.log"
)

STANDARDS_DOCUMENT = (
    DOCUMENTATION
    / "Sales_Calculation_Standards.md"
)

reports = {
    key: []
    for key in OUTPUTS
}

phase = "Initialisation"

connection = None

hash_before = None
hash_after = None

technical_passed = False

monetary_fields = 0
monetary_values = 0
monetary_failures = 0

order_count = 0
invoice_count = 0

order_total_minor = 0
invoice_total_minor = 0

fulfilment_distribution = {}

evidence_hashes = {}


# ==============================================================
# 3. SUPPORT FUNCTIONS
# ==============================================================

def log(message):

    line = (
        f"[{datetime.now():%Y-%m-%d %H:%M:%S}] "
        f"{message}"
    )

    print(line, flush=True)

    with LOG_FILE.open(
        "a",
        encoding="utf-8"
    ) as file:

        file.write(line + "\n")


def add(report, **values):

    reports[report].append({
        "Run_ID": RUN_ID,
        "Phase": phase,
        **values
    })


def issue(priority, area, message):

    add(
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

    add(
        "controls",
        Validation_Control=name,
        Expected_Result=str(expected),
        Actual_Result=str(actual),
        Passed=passed
    )

    if passed:

        log(f"PASS: {name}")

    else:

        issue(
            "Critical",
            name,
            f"Expected {expected}; received {actual}"
        )

    return passed


def require(name, expected, actual):

    if not check(
        name,
        expected,
        actual
    ):

        raise RuntimeError(
            f"Required control failed: {name}"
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


def qi(value):

    return (
        '"'
        + str(value).replace('"', '""')
        + '"'
    )


def dec(value):

    if value is None:

        raise ValueError(
            "Unexpected NULL numeric value"
        )

    result = Decimal(str(value))

    if not result.is_finite():

        raise ValueError(
            f"Non-finite numeric value: {value}"
        )

    return result


def minor(value):

    amount = dec(value)

    scaled = amount * 100

    if scaled != scaled.to_integral_value():

        raise ValueError(
            f"Amount exceeds two-decimal precision: {value}"
        )

    return int(scaled)


def major(value):

    return format(
        Decimal(value) / 100,
        ".2f"
    )


def percentage(numerator, denominator):

    if denominator == 0:

        return None

    return str(
        (
            Decimal(numerator)
            / Decimal(denominator)
            * 100
        ).quantize(
            Decimal("0.000001"),
            rounding=ROUND_HALF_UP
        )
    )


def average_minor(total, count):

    if count == 0:

        return None

    return str(
        (
            Decimal(total)
            / Decimal(count)
            / 100
        ).quantize(
            CENT,
            rounding=ROUND_HALF_UP
        )
    )


def scalar(sql, parameters=()):

    return connection.execute(
        sql,
        parameters
    ).fetchone()[0]


def rows(sql, parameters=()):

    return connection.execute(
        sql,
        parameters
    )


def columns(table):

    return {
        row[1]

        for row in rows(
            f"PRAGMA table_info({qi(table)})"
        )
    }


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


def write_csv(path, data):

    fields = [
        "Run_ID",
        "Phase"
    ]

    for row in data:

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
        writer.writerows(data)

    temporary.replace(path)


def write_text(path, content):

    temporary = path.with_suffix(
        path.suffix + ".tmp"
    )

    temporary.write_text(
        content,
        encoding="utf-8"
    )

    temporary.replace(path)


# ==============================================================
# 4. CERTIFIED MONETARY FIELD REGISTER
# ==============================================================

MONETARY_FIELDS = {

    "Customer": [
        "CreditLimit"
    ],

    "SalesOrder": [
        "OrderTotal"
    ],

    "SalesOrderLine": [
        "BaseListPrice",
        "UnitPrice",
        "LineTotal"
    ],

    "SalesInvoice": [
        "SubTotal",
        "FreightAmount",
        "TaxAmount",
        "GrandTotal"
    ],

    "SalesInvoiceLine": [
        "BaseListPrice",
        "UnitPrice",
        "LineTotal"
    ],

    "Shipment": [
        "FreightCost",
        "BillableFreightAmount"
    ],

    "ShipmentLine": [
        "ExtendedStandardCost"
    ],

    "SalesReturnLine": [
        "ExtendedStandardCost"
    ],

    "CreditMemo": [
        "SubTotal",
        "FreightCreditAmount",
        "TaxAmount",
        "GrandTotal"
    ],

    "CreditMemoLine": [
        "BaseListPrice",
        "UnitPrice",
        "LineTotal"
    ],

    "CustomerRefund": [
        "Amount"
    ],

    "ServiceEngagement": [
        "HourlyRate"
    ],

    "ServiceTimeEntry": [
        "CostRateUsed",
        "ExtendedCost"
    ],

    "ServiceBillingLine": [
        "HourlyRate",
        "LineAmount"
    ],

    "PriceListLine": [
        "UnitPrice",
        "MinimumUnitPrice"
    ],

    "PriceOverrideApproval": [
        "ReferenceUnitPrice",
        "RequestedUnitPrice",
        "ApprovedUnitPrice"
    ],

    "SalesCommissionAccrual": [
        "CommissionBaseAmount",
        "CommissionAmount"
    ],

    "SalesCommissionAdjustment": [
        "CommissionBaseReductionAmount",
        "CommissionAdjustmentAmount"
    ],

    "SalesCommissionPayment": [
        "GrossAccrualAmount",
        "AdjustmentAmount",
        "NetPaymentAmount"
    ],

    "SalesCommissionPaymentLine": [
        "Amount"
    ]
}


# ==============================================================
# 5. MAIN VALIDATION PROCEDURE
# ==============================================================

try:

    LOG_FILE.write_text(
        "",
        encoding="utf-8"
    )

    write_text(
        FINAL_CERTIFICATE,
        json.dumps({
            "Run_ID": RUN_ID,
            "Status": "IN PROGRESS",
            "Technical_Validation_Passed": False
        }, indent=4)
    )

    log("=" * 76)
    log("SALES PRECISION AND AGGREGATION VALIDATION")
    log(f"Run ID: {RUN_ID}")
    log("=" * 76)


    # ==========================================================
    # 6. PREREQUISITE AND DATABASE VERIFICATION
    # ==========================================================

    phase = "Prerequisite verification"

    for path in (
        DATABASE,
        CERTIFICATE,
        PRECISION_REGISTER
    ):

        require(
            f"Required file: {path.name}",
            True,
            path.is_file()
        )

    certificate = json.loads(
        CERTIFICATE.read_text(
            encoding="utf-8-sig"
        )
    )

    require(
        "Certified recovery run",
        EXPECTED_RECOVERY_RUN,
        certificate.get("Run_ID")
    )

    require(
        "Production promotion passed",
        True,
        certificate.get(
            "Production_Promotion_Passed"
        )
    )

    require(
        "Ready for sales precision validation",
        True,
        certificate.get(
            "Ready_For_Sales_Precision_Validation"
        )
    )

    require(
        "Recovery validation controls",
        574,
        certificate.get(
            "Validation_Controls_Passed"
        )
    )

    require(
        "Recovery critical exceptions",
        0,
        certificate.get(
            "Critical_Exceptions"
        )
    )

    require(
        "Certified production checksum",
        EXPECTED_HASH,
        certificate.get(
            "Production_SHA256_After"
        )
    )

    require(
        "Production transaction sidecars absent",
        [],
        sidecars(DATABASE)
    )

    hash_before = sha256_file(DATABASE)

    require(
        "Production database checksum",
        EXPECTED_HASH,
        hash_before
    )

    evidence_hashes[CERTIFICATE] = sha256_file(
        CERTIFICATE
    )

    evidence_hashes[PRECISION_REGISTER] = sha256_file(
        PRECISION_REGISTER
    )

    for filename, expected in certificate[
        "Recovery_Report_SHA256"
    ].items():

        require(
            f"Valid recovery evidence filename: {filename}",
            filename,
            Path(filename).name
        )

        path = VALIDATION / filename

        require(
            f"Recovery evidence: {filename}",
            expected,
            sha256_file(path)
        )

        evidence_hashes[path] = expected

    connection = sqlite3.connect(
        DATABASE.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=120
    )

    connection.execute(
        "PRAGMA query_only = ON"
    )

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    connection.execute("BEGIN")

    require(
        "Read-only query mode",
        1,
        scalar("PRAGMA query_only")
    )

    require(
        "Database integrity",
        ["ok"],
        [
            row[0]

            for row in rows(
                "PRAGMA integrity_check"
            )
        ]
    )

    require(
        "Foreign-key violations",
        0,
        len(
            list(
                rows("PRAGMA foreign_key_check")
            )
        )
    )

    expected_views = certificate[
        "Expected_Production_Views"
    ]

    actual_views = {
        row[0]

        for row in rows("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
        """)
    }

    require(
        "Production view inventory",
        set(expected_views),
        actual_views
    )

    require(
        "Total analytical views",
        28,
        len(actual_views)
    )

    for view, expected_count in expected_views.items():

        require(
            f"Certified view records: {view}",
            expected_count,
            scalar(
                f"SELECT COUNT(*) FROM {qi(view)}"
            )
        )

    require(
        "Financial ledger preservation",
        (
            815921,
            73194990831,
            73194990831
        ),
        tuple(
            rows("""
                SELECT
                    COUNT(*),
                    SUM(DebitMinor),
                    SUM(CreditMinor)
                FROM vw_fin_general_ledger
            """).fetchone()
        )
    )


    # ==========================================================
    # 7. EXACT MONETARY PRECISION VALIDATION
    # ==========================================================

    phase = "Monetary precision"

    for table, fields in MONETARY_FIELDS.items():

        table_columns = columns(table)

        for field in fields:

            require(
                f"Monetary source field: {table}.{field}",
                True,
                field in table_columns
            )

            monetary_fields += 1

            exact_total = 0
            sql_total = 0

            populated = 0
            missing = 0
            mismatches = 0

            maximum_absolute_minor = 0

            absolute_minor_sum = 0

            query = f"""
                SELECT
                    {qi(field)},
                    CAST(
                        ROUND(
                            CAST({qi(field)} AS REAL) * 100,
                            0
                        )
                        AS INTEGER
                    )
                FROM {qi(table)}
            """

            for raw, sql_minor in rows(query):

                if raw is None:

                    missing += 1
                    continue

                populated += 1

                exact_minor = minor(raw)

                exact_total += exact_minor

                absolute_minor_sum += abs(
                    exact_minor
                )

                maximum_absolute_minor = max(
                    maximum_absolute_minor,
                    abs(exact_minor)
                )

                if sql_minor is None:

                    mismatches += 1

                else:

                    sql_total += sql_minor

                    if exact_minor != sql_minor:

                        mismatches += 1

            monetary_values += populated

            monetary_failures += mismatches

            safe_integer_sum = (
                absolute_minor_sum
                <= 9223372036854775807
            )

            check(
                f"{table}.{field}: row precision",
                0,
                mismatches
            )

            check(
                f"{table}.{field}: exact aggregation",
                exact_total,
                sql_total
            )

            check(
                f"{table}.{field}: integer overflow safety",
                True,
                safe_integer_sum
            )

            add(
                "precision",
                Source_Table=table,
                Source_Field=field,
                Populated_Records=populated,
                Missing_Records=missing,
                Exact_Total_Minor=exact_total,
                SQLite_Total_Minor=sql_total,
                Difference_Minor=(
                    sql_total - exact_total
                ),
                Row_Mismatches=mismatches,
                Maximum_Absolute_Minor=(
                    maximum_absolute_minor
                ),
                Absolute_Minor_Sum=absolute_minor_sum,
                Integer_Sum_Safe=safe_integer_sum,
                Technical_Precision_Passed=(
                    mismatches == 0
                    and exact_total == sql_total
                    and safe_integer_sum
                ),
                Business_Aggregation_Approved=False
            )

    check(
        "Monetary fields validated",
        42,
        monetary_fields
    )

    check(
        "Monetary values validated",
        390748,
        monetary_values
    )

    check(
        "Total monetary precision mismatches",
        0,
        monetary_failures
    )


    # ==========================================================
    # 8. SALES ORDER AGGREGATION
    # ==========================================================

    phase = "Sales order aggregation"

    order_lines = defaultdict(int)

    for order_id, amount in rows("""
        SELECT SalesOrderID, LineTotal
        FROM SalesOrderLine
    """):

        order_lines[order_id] += minor(amount)

    orders = {}

    monthly_orders = defaultdict(
        lambda: {
            "count": 0,
            "amount": 0,
            "customers": set()
        }
    )

    annual_customer_orders = defaultdict(
        lambda: defaultdict(int)
    )

    monthly_customer_orders = defaultdict(
        lambda: defaultdict(int)
    )

    order_mismatches = 0

    for order_id, customer, date, amount in rows("""
        SELECT
            SalesOrderID,
            CustomerID,
            OrderDate,
            OrderTotal
        FROM SalesOrder
    """):

        amount_minor = minor(amount)

        order_count += 1
        order_total_minor += amount_minor

        year = int(date[:4])
        month = int(date[5:7])

        orders[order_id] = (
            customer,
            year,
            month,
            amount_minor
        )

        line_total = order_lines.get(
            order_id,
            0
        )

        difference = amount_minor - line_total

        if difference != 0:

            order_mismatches += 1

        add(
            "orders",
            Record_Type="Order reconciliation",
            SalesOrderID=order_id,
            CalendarYear=year,
            CalendarMonth=month,
            Recorded_Order_Total_Minor=amount_minor,
            Line_Total_Minor=line_total,
            Difference_Minor=difference,
            Reconciled=difference == 0
        )

        group = monthly_orders[(year, month)]

        group["count"] += 1
        group["amount"] += amount_minor
        group["customers"].add(customer)

        annual_customer_orders[year][customer] += 1

        monthly_customer_orders[
            (year, month)
        ][customer] += 1

    check(
        "Sales order count",
        5819,
        order_count
    )

    check(
        "Order header-line mismatches",
        0,
        order_mismatches
    )

    check(
        "Unmatched order-line parent keys",
        0,
        len(
            set(order_lines)
            - set(orders)
        )
    )

    check(
        "Order header view monetary total",
        order_total_minor,
        scalar("""
            SELECT SUM(OrderTotalMinor)
            FROM vw_sales_order_header
        """)
    )

    monthly_view = {
        (int(year), int(month)): (
            count,
            customers,
            amount
        )

        for year, month, count, customers, amount
        in rows("""
            SELECT
                CalendarYear,
                CalendarMonth,
                OrderCount,
                ObservedPurchasingCustomers,
                RecordedOrderValueMinor
            FROM vw_sales_monthly_order_performance
        """)
    }

    check(
        "Monthly order period inventory",
        set(monthly_orders),
        set(monthly_view)
    )

    for period, group in sorted(
        monthly_orders.items()
    ):

        expected = (
            group["count"],
            len(group["customers"]),
            group["amount"]
        )

        check(
            f"Monthly order reconciliation: {period}",
            expected,
            monthly_view.get(period)
        )

        add(
            "orders",
            Record_Type="Monthly aggregation",
            CalendarYear=period[0],
            CalendarMonth=period[1],
            Order_Count=group["count"],
            Observed_Customers=len(
                group["customers"]
            ),
            Recorded_Order_Total_Minor=(
                group["amount"]
            ),
            Recorded_Order_Value=major(
                group["amount"]
            ),
            Average_Order_Value=average_minor(
                group["amount"],
                group["count"]
            ),
            Reconciled=(
                expected == monthly_view.get(period)
            )
        )


    # ==========================================================
    # 9. SALES INVOICE AGGREGATION
    # ==========================================================

    phase = "Invoice aggregation"

    invoice_lines = defaultdict(int)

    for invoice_id, amount in rows("""
        SELECT
            SalesInvoiceID,
            LineTotal
        FROM SalesInvoiceLine
    """):

        invoice_lines[invoice_id] += minor(
            amount
        )

    invoice_headers = {}

    monthly_invoices = defaultdict(
        lambda: {
            "count": 0,
            "customers": set(),
            "subtotal": 0,
            "freight": 0,
            "tax": 0,
            "grand": 0
        }
    )

    subtotal_mismatches = 0
    grand_total_mismatches = 0

    for record in rows("""
        SELECT
            SalesInvoiceID,
            CustomerID,
            InvoiceDate,
            SubTotal,
            FreightAmount,
            TaxAmount,
            GrandTotal
        FROM SalesInvoice
    """):

        (
            invoice_id,
            customer,
            date,
            subtotal,
            freight,
            tax,
            grand
        ) = record

        subtotal = minor(subtotal)
        freight = minor(freight)
        tax = minor(tax)
        grand = minor(grand)

        invoice_count += 1
        invoice_total_minor += grand

        invoice_headers[invoice_id] = grand

        line_total = invoice_lines.get(
            invoice_id,
            0
        )

        subtotal_difference = (
            subtotal - line_total
        )

        grand_difference = (
            grand - subtotal - freight - tax
        )

        subtotal_mismatches += (
            subtotal_difference != 0
        )

        grand_total_mismatches += (
            grand_difference != 0
        )

        year = int(date[:4])
        month = int(date[5:7])

        add(
            "invoices",
            Record_Type="Invoice reconciliation",
            SalesInvoiceID=invoice_id,
            CalendarYear=year,
            CalendarMonth=month,
            Subtotal_Minor=subtotal,
            Line_Total_Minor=line_total,
            Freight_Minor=freight,
            Tax_Minor=tax,
            Grand_Total_Minor=grand,
            Subtotal_Difference_Minor=(
                subtotal_difference
            ),
            Grand_Total_Difference_Minor=(
                grand_difference
            )
        )

        group = monthly_invoices[
            (year, month)
        ]

        group["count"] += 1
        group["customers"].add(customer)
        group["subtotal"] += subtotal
        group["freight"] += freight
        group["tax"] += tax
        group["grand"] += grand

    check(
        "Sales invoice count",
        20914,
        invoice_count
    )

    check(
        "Invoice subtotal mismatches",
        0,
        subtotal_mismatches
    )

    check(
        "Invoice grand total mismatches",
        0,
        grand_total_mismatches
    )

    check(
        "Unmatched invoice-line parent keys",
        0,
        len(
            set(invoice_lines)
            - set(invoice_headers)
        )
    )

    check(
        "Invoice header view monetary total",
        invoice_total_minor,
        scalar("""
            SELECT SUM(GrandTotalMinor)
            FROM vw_sales_invoice_header
        """)
    )

    invoice_monthly_view = {
        (int(row[0]), int(row[1])): tuple(row[2:])

        for row in rows("""
            SELECT
                CalendarYear,
                CalendarMonth,
                InvoiceCount,
                ObservedInvoicedCustomers,
                RecordedInvoiceSubtotalMinor,
                RecordedFreightMinor,
                RecordedTaxMinor,
                RecordedInvoiceGrandTotalMinor
            FROM vw_sales_monthly_invoice_performance
        """)
    }

    check(
        "Monthly invoice period inventory",
        set(monthly_invoices),
        set(invoice_monthly_view)
    )

    for period, group in sorted(
        monthly_invoices.items()
    ):

        expected = (
            group["count"],
            len(group["customers"]),
            group["subtotal"],
            group["freight"],
            group["tax"],
            group["grand"]
        )

        check(
            f"Monthly invoice reconciliation: {period}",
            expected,
            invoice_monthly_view.get(period)
        )

        add(
            "invoices",
            Record_Type="Monthly aggregation",
            CalendarYear=period[0],
            CalendarMonth=period[1],
            Invoice_Count=group["count"],
            Observed_Customers=len(
                group["customers"]
            ),
            Subtotal_Minor=group["subtotal"],
            Freight_Minor=group["freight"],
            Tax_Minor=group["tax"],
            Grand_Total_Minor=group["grand"],
            Recorded_Invoice_Value=major(
                group["grand"]
            ),
            Measure_Scope=(
                "Commercial invoicing, "
                "not recognised revenue"
            )
        )


    # ==========================================================
    # 10. CUSTOMER METRICS
    # ==========================================================

    phase = "Customer aggregation"

    master_customers = {
        row[0]

        for row in rows("""
            SELECT CustomerID
            FROM Customer
        """)
    }

    observed_customers = {
        value[0]

        for value in orders.values()
    }

    check(
        "Customer master records",
        220,
        len(master_customers)
    )

    check(
        "Observed purchasing customers",
        211,
        len(observed_customers)
    )

    check(
        "Customers without observed orders",
        9,
        len(
            master_customers
            - observed_customers
        )
    )

    check(
        "Orders with unmatched customers",
        0,
        len(
            observed_customers
            - master_customers
        )
    )

    previous_customers = None

    for year, customer_orders in sorted(
        annual_customer_orders.items()
    ):

        current_customers = set(
            customer_orders
        )

        repeat_customers = {
            customer

            for customer, count
            in customer_orders.items()

            if count >= 2
        }

        retained = (
            len(
                previous_customers
                & current_customers
            )

            if previous_customers is not None

            else None
        )

        retention = (
            percentage(
                retained,
                len(previous_customers)
            )

            if previous_customers is not None

            else None
        )

        observed_months = sum(
            period[0] == year

            for period in monthly_orders
        )

        add(
            "customers",
            Record_Type="Annual customer metrics",
            CalendarYear=year,
            Observed_Months=observed_months,
            Observed_Customers=len(
                current_customers
            ),
            Repeat_Customers=len(
                repeat_customers
            ),
            Repeat_Purchase_Rate_Pct=percentage(
                len(repeat_customers),
                len(current_customers)
            ),
            Previous_Year_Customers=(
                len(previous_customers)

                if previous_customers is not None

                else None
            ),
            Retained_Customers=retained,
            Retention_Rate_Pct=retention,
            Business_Approved=False
        )

        previous_customers = current_customers

    customer_monthly_view = {
        (
            customer,
            int(year),
            int(month)
        ): count

        for customer, year, month, count
        in rows("""
            SELECT
                CustomerID,
                CalendarYear,
                CalendarMonth,
                OrderCount
            FROM vw_sales_customer_monthly_activity
        """)
    }

    expected_customer_monthly = {
        (
            customer,
            year,
            month
        ): count

        for (year, month), customers
        in monthly_customer_orders.items()

        for customer, count
        in customers.items()
    }

    check(
        "Customer monthly activity reconciliation",
        expected_customer_monthly,
        customer_monthly_view
    )


    # ==========================================================
    # 11. PERIOD GROWTH AND WEIGHTED AVERAGES
    # ==========================================================

    phase = "Period comparability"

    annual_orders = defaultdict(
        lambda: {
            "count": 0,
            "amount": 0,
            "months": set()
        }
    )

    for (year, month), group in (
        monthly_orders.items()
    ):

        annual_orders[year]["count"] += (
            group["count"]
        )

        annual_orders[year]["amount"] += (
            group["amount"]
        )

        annual_orders[year]["months"].add(
            month
        )

    for year, group in sorted(
        annual_orders.items()
    ):

        previous = annual_orders.get(
            year - 1
        )

        comparable = (
            previous is not None

            and group["months"] == set(
                range(1, 13)
            )

            and previous["months"] == set(
                range(1, 13)
            )
        )

        growth = (
            percentage(
                group["amount"]
                - previous["amount"],
                previous["amount"]
            )

            if comparable

            else None
        )

        add(
            "growth",
            CalendarYear=year,
            Observed_Months=len(
                group["months"]
            ),
            Order_Count=group["count"],
            Recorded_Order_Value_Minor=(
                group["amount"]
            ),
            Recorded_Order_Value=major(
                group["amount"]
            ),
            Average_Order_Value=average_minor(
                group["amount"],
                group["count"]
            ),
            Previous_Year_Order_Value_Minor=(
                previous["amount"]

                if previous is not None

                else None
            ),
            Comparable_Observed_Months=comparable,
            Diagnostic_Annual_Growth_Pct=growth,
            Reporting_Period_Approved=False
        )

    check(
        "Annual order count reconciliation",
        order_count,
        sum(
            group["count"]

            for group in annual_orders.values()
        )
    )

    check(
        "Annual order monetary reconciliation",
        order_total_minor,
        sum(
            group["amount"]

            for group in annual_orders.values()
        )
    )


    # ==========================================================
    # 12. ORDER FULFILMENT
    # ==========================================================

    phase = "Order fulfilment"

    shipment_quantities = defaultdict(
        lambda: ZERO
    )

    for order_line_id, quantity in rows("""
        SELECT
            SalesOrderLineID,
            QuantityShipped
        FROM ShipmentLine
    """):

        shipment_quantities[
            order_line_id
        ] += dec(quantity)

    fulfilment_view = {
        row[0]: tuple(row[1:])

        for row in rows("""
            SELECT
                SalesOrderLineID,
                OrderedQuantity,
                ShippedQuantity,
                FulfilmentClassification
            FROM vw_sales_order_fulfilment
        """)
    }

    item_fulfilment = defaultdict(
        lambda: {
            "ordered": ZERO,
            "shipped": ZERO,
            "capped": ZERO,
            "lines": 0
        }
    )

    distribution = defaultdict(int)

    fulfilment_mismatches = 0

    for line_id, item, quantity in rows("""
        SELECT
            SalesOrderLineID,
            ItemID,
            Quantity
        FROM SalesOrderLine
    """):

        ordered = dec(quantity)

        shipped = shipment_quantities.get(
            line_id,
            ZERO
        )

        if ordered <= ZERO:

            classification = (
                "Nonpositive order quantity"
            )

        elif shipped == ZERO:

            classification = (
                "No observed shipment"
            )

        elif shipped > ordered + TOLERANCE:

            classification = "Overshipped"

        elif shipped >= ordered - TOLERANCE:

            classification = "Fully shipped"

        else:

            classification = "Partially shipped"

        distribution[classification] += 1

        actual = fulfilment_view.get(
            line_id
        )

        matched = (
            actual is not None

            and abs(
                dec(actual[0]) - ordered
            ) <= TOLERANCE

            and abs(
                dec(actual[1]) - shipped
            ) <= TOLERANCE

            and actual[2] == classification
        )

        if not matched:

            fulfilment_mismatches += 1

        group = item_fulfilment[item]

        group["ordered"] += ordered
        group["shipped"] += shipped

        group["capped"] += max(
            ZERO,
            min(
                ordered,
                shipped
            )
        )

        group["lines"] += 1

    fulfilment_distribution = dict(
        distribution
    )

    check(
        "Order fulfilment classification distribution",
        {
            "Fully shipped": 21638,
            "Partially shipped": 179,
            "No observed shipment": 452
        },
        fulfilment_distribution
    )

    check(
        "Order fulfilment view mismatches",
        0,
        fulfilment_mismatches
    )

    item_metadata = {
        item: (item_type, uom)

        for item, item_type, uom in rows("""
            SELECT
                ItemID,
                ItemType,
                UnitOfMeasure
            FROM Item
        """)
    }

    for item, group in sorted(
        item_fulfilment.items()
    ):

        item_type, uom = item_metadata.get(
            item,
            (None, None)
        )

        add(
            "fulfilment",
            ItemID=item,
            ItemType=item_type,
            UnitOfMeasure=uom,
            Order_Line_Count=group["lines"],
            Ordered_Quantity=str(
                group["ordered"]
            ),
            Shipped_Quantity=str(
                group["shipped"]
            ),
            Capped_Shipped_Quantity=str(
                group["capped"]
            ),
            Diagnostic_Fulfilment_Pct=percentage(
                group["capped"],
                group["ordered"]
            ),
            Aggregation_Scope=(
                "Individual item only"
            ),
            Enterprise_Aggregation_Approved=False
        )


    # ==========================================================
    # 13. RETURNS
    # ==========================================================

    phase = "Returns aggregation"

    returned_quantities = defaultdict(
        lambda: ZERO
    )

    for shipment_line, quantity in rows("""
        SELECT
            ShipmentLineID,
            QuantityReturned
        FROM SalesReturnLine
    """):

        returned_quantities[
            shipment_line
        ] += dec(quantity)

    return_view = {
        row[0]: tuple(row[1:])

        for row in rows("""
            SELECT
                ShipmentLineID,
                ShippedQuantity,
                ReturnedQuantity
            FROM vw_sales_shipment_return_summary
        """)
    }

    item_returns = defaultdict(
        lambda: {
            "shipped": ZERO,
            "returned": ZERO,
            "lines": 0
        }
    )

    shipment_keys = set()

    return_mismatches = 0
    over_returns = 0

    for shipment_line, item, quantity in rows("""
        SELECT
            ShipmentLineID,
            ItemID,
            QuantityShipped
        FROM ShipmentLine
    """):

        shipment_keys.add(
            shipment_line
        )

        shipped = dec(quantity)

        returned = returned_quantities.get(
            shipment_line,
            ZERO
        )

        if returned > shipped + TOLERANCE:

            over_returns += 1

        actual = return_view.get(
            shipment_line
        )

        if (
            actual is None

            or abs(
                dec(actual[0]) - shipped
            ) > TOLERANCE

            or abs(
                dec(actual[1]) - returned
            ) > TOLERANCE
        ):

            return_mismatches += 1

        group = item_returns[item]

        group["shipped"] += shipped
        group["returned"] += returned
        group["lines"] += 1

    check(
        "Unmatched return shipment lines",
        0,
        len(
            set(returned_quantities)
            - shipment_keys
        )
    )

    check(
        "Shipment return view mismatches",
        0,
        return_mismatches
    )

    check(
        "Returned quantities exceeding shipments",
        0,
        over_returns
    )

    for item, group in sorted(
        item_returns.items()
    ):

        item_type, uom = item_metadata.get(
            item,
            (None, None)
        )

        add(
            "returns",
            ItemID=item,
            ItemType=item_type,
            UnitOfMeasure=uom,
            Shipment_Line_Count=group["lines"],
            Shipped_Quantity=str(
                group["shipped"]
            ),
            Returned_Quantity=str(
                group["returned"]
            ),
            Diagnostic_Return_Rate_Pct=percentage(
                group["returned"],
                group["shipped"]
            ),
            Aggregation_Scope="Individual item only",
            Return_Cutoff_Approved=False
        )


    # ==========================================================
    # 14. CREDIT MEMOS AND REFUNDS
    # ==========================================================

    phase = "Credit and refund reconciliation"

    credit_lines = defaultdict(int)

    for credit_id, amount in rows("""
        SELECT
            CreditMemoID,
            LineTotal
        FROM CreditMemoLine
    """):

        credit_lines[credit_id] += minor(
            amount
        )

    refunds = defaultdict(int)

    for credit_id, amount in rows("""
        SELECT
            CreditMemoID,
            Amount
        FROM CustomerRefund
    """):

        refunds[credit_id] += minor(
            amount
        )

    credit_keys = set()

    credit_mismatches = 0
    excess_refunds = 0

    for record in rows("""
        SELECT
            CreditMemoID,
            OriginalSalesInvoiceID,
            SubTotal,
            FreightCreditAmount,
            TaxAmount,
            GrandTotal
        FROM CreditMemo
    """):

        (
            credit_id,
            invoice_id,
            subtotal,
            freight,
            tax,
            grand
        ) = record

        credit_keys.add(credit_id)

        subtotal = minor(subtotal)
        freight = minor(freight)
        tax = minor(tax)
        grand = minor(grand)

        refund = refunds.get(
            credit_id,
            0
        )

        subtotal_difference = (
            subtotal
            - credit_lines.get(credit_id, 0)
        )

        grand_difference = (
            grand - subtotal - freight - tax
        )

        if (
            subtotal_difference != 0

            or grand_difference != 0
        ):

            credit_mismatches += 1

        if refund > grand:

            excess_refunds += 1

        add(
            "refunds",
            CreditMemoID=credit_id,
            OriginalSalesInvoiceID=invoice_id,
            Credit_Subtotal_Minor=subtotal,
            Freight_Credit_Minor=freight,
            Tax_Credit_Minor=tax,
            Credit_Grand_Total_Minor=grand,
            Refund_Amount_Minor=refund,
            Credit_Less_Refund_Minor=(
                grand - refund
            ),
            Subtotal_Difference_Minor=(
                subtotal_difference
            ),
            Grand_Total_Difference_Minor=(
                grand_difference
            ),
            Refund_Exceeds_Credit=(
                refund > grand
            ),
            Outstanding_Liability_Approved=False
        )

    check(
        "Credit memo formula mismatches",
        0,
        credit_mismatches
    )

    check(
        "Refunds exceeding credit memos",
        0,
        excess_refunds
    )

    check(
        "Unmatched refund credit memos",
        0,
        len(
            set(refunds)
            - credit_keys
        )
    )


    # ==========================================================
    # 15. SERVICE CONTRIBUTION
    # ==========================================================

    phase = "Service contribution"

    service_billing = defaultdict(int)

    service_labour = defaultdict(int)

    for engagement, amount in rows("""
        SELECT
            ServiceEngagementID,
            LineAmount
        FROM ServiceBillingLine
    """):

        service_billing[
            engagement
        ] += minor(amount)

    for engagement, amount in rows("""
        SELECT
            ServiceEngagementID,
            ExtendedCost
        FROM ServiceTimeEntry
    """):

        service_labour[
            engagement
        ] += minor(amount)

    service_mismatches = 0

    for record in rows("""
        SELECT
            ServiceEngagementID,
            RecordedBillingMinor,
            RecordedLabourCostMinor,
            DiagnosticLabourContributionMinor
        FROM vw_sales_service_engagement_summary
    """):

        (
            engagement,
            billing,
            labour,
            contribution
        ) = record

        expected_billing = service_billing.get(
            engagement,
            0
        )

        expected_labour = service_labour.get(
            engagement,
            0
        )

        expected_contribution = (
            expected_billing
            - expected_labour
        )

        matched = (
            (
                billing,
                labour,
                contribution
            )
            ==
            (
                expected_billing,
                expected_labour,
                expected_contribution
            )
        )

        if not matched:

            service_mismatches += 1

        add(
            "services",
            ServiceEngagementID=engagement,
            Recorded_Billing_Minor=expected_billing,
            Recorded_Labour_Cost_Minor=expected_labour,
            Diagnostic_Labour_Contribution_Minor=(
                expected_contribution
            ),
            Diagnostic_Contribution_Pct=percentage(
                expected_contribution,
                expected_billing
            ),
            Reconciled=matched,
            Full_Profitability_Approved=False
        )

    check(
        "Service contribution mismatches",
        0,
        service_mismatches
    )


    # ==========================================================
    # 16. COMMISSION RECONCILIATION
    # ==========================================================

    phase = "Commission reconciliation"

    payment_mismatches = 0

    for record in rows("""
        SELECT
            SalesCommissionPaymentID,
            GrossAccrualAmount,
            AdjustmentAmount,
            NetPaymentAmount
        FROM SalesCommissionPayment
    """):

        payment_id, gross, adjustment, net = record

        gross = minor(gross)
        adjustment = minor(adjustment)
        net = minor(net)

        difference = (
            net - (gross - adjustment)
        )

        if difference != 0:

            payment_mismatches += 1

        add(
            "commissions",
            Record_Type="Payment reconciliation",
            SalesCommissionPaymentID=payment_id,
            Gross_Accrual_Minor=gross,
            Adjustment_Minor=adjustment,
            Net_Payment_Minor=net,
            Difference_Minor=difference,
            Reconciled=difference == 0
        )

    check(
        "Commission payment formula mismatches",
        0,
        payment_mismatches
    )

    commission_measures = [
        (
            "SalesCommissionAccrual",
            "CommissionAmount",
            "vw_sales_commission_accrual"
        ),
        (
            "SalesCommissionAdjustment",
            "CommissionAdjustmentAmount",
            "vw_sales_commission_adjustment"
        ),
        (
            "SalesCommissionPayment",
            "NetPaymentAmount",
            "vw_sales_commission_payment"
        )
    ]

    for table, field, view in commission_measures:

        exact_total = sum(
            minor(row[0])

            for row in rows(
                f"SELECT {qi(field)} "
                f"FROM {qi(table)}"
            )
        )

        view_total = scalar(
            f"SELECT SUM({qi(field + 'Minor')}) "
            f"FROM {qi(view)}"
        )

        check(
            f"Commission measure: {table}.{field}",
            exact_total,
            view_total
        )

        add(
            "commissions",
            Record_Type="Source measure reconciliation",
            Source_Table=table,
            Source_Field=field,
            Source_Total_Minor=exact_total,
            View_Total_Minor=view_total,
            Difference_Minor=(
                view_total - exact_total
            ),
            Sign_Policy=(
                "Recorded source sign retained"
            )
        )


    # ==========================================================
    # 17. COMMERCIAL-TO-LEDGER INTEGRATION
    # ==========================================================

    phase = "Financial integration"

    financial_sources = [
        (
            "SalesInvoice",
            "SalesInvoiceID",
            "GrandTotal"
        ),
        (
            "CreditMemo",
            "CreditMemoID",
            "GrandTotal"
        ),
        (
            "SalesCommissionAccrual",
            "SalesCommissionAccrualID",
            "CommissionAmount"
        ),
        (
            "SalesCommissionAdjustment",
            "SalesCommissionAdjustmentID",
            "CommissionAdjustmentAmount"
        )
    ]

    for table, key, amount in financial_sources:

        source_documents = {
            str(document_id): minor(value)

            for document_id, value in rows(
                f"SELECT {qi(key)}, {qi(amount)} "
                f"FROM {qi(table)}"
            )
        }

        ledger_documents = defaultdict(
            lambda: {
                "debit": 0,
                "credit": 0,
                "entries": 0
            }
        )

        for document_id, debit, credit in rows("""
            SELECT
                SourceDocumentID,
                Debit,
                Credit
            FROM GLEntry
            WHERE SourceDocumentType = ?
        """, (table,)):

            group = ledger_documents[
                str(document_id)
            ]

            group["debit"] += minor(debit)
            group["credit"] += minor(credit)
            group["entries"] += 1

        unmatched = (
            set(source_documents)
            - set(ledger_documents)
        )

        check(
            f"{table}: unmatched ledger documents",
            0,
            len(unmatched)
        )

        for document_id, source_amount in (
            source_documents.items()
        ):

            group = ledger_documents.get(
                document_id,
                {
                    "debit": 0,
                    "credit": 0,
                    "entries": 0
                }
            )

            add(
                "financial",
                Source_Table=table,
                Source_Document_ID=document_id,
                Recorded_Source_Amount_Minor=source_amount,
                Ledger_Debit_Minor=group["debit"],
                Ledger_Credit_Minor=group["credit"],
                Ledger_Net_Debit_Minor=(
                    group["debit"]
                    - group["credit"]
                ),
                Ledger_Entry_Count=group["entries"],
                Ledger_Document_Matched=(
                    document_id in ledger_documents
                ),
                Business_Posting_Approved=False
            )

    issue(
        "Review",
        "Financial integration",
        "Document linkage does not establish "
        "recognised revenue or account-level "
        "posting equivalence. The previously "
        "identified invoice-ledger difference "
        "of 621267.34 remains unresolved."
    )

    issue(
        "Review",
        "Commission adjustments",
        "Previously identified ledger sign reversal "
        "requires account-level business approval."
    )


    # ==========================================================
    # 18. SALES CALCULATION STANDARDS
    # ==========================================================

    phase = "Calculation standards"

    standards = [

        (
            "SAL01",
            "Recorded sales order value",
            "SalesOrder",
            "Order",
            "SUM(OrderTotalMinor) / 100",
            "Additive across distinct orders",
            "Provisional"
        ),

        (
            "SAL02",
            "Total recorded orders",
            "SalesOrder",
            "Order",
            "DISTINCTCOUNT(SalesOrderID)",
            "Distinct count",
            "Provisional"
        ),

        (
            "SAL03",
            "Average order value",
            "SalesOrder",
            "Order",
            "SUM(OrderTotalMinor) / "
            "(100 * DISTINCTCOUNT(SalesOrderID))",
            "Recalculate ratio; do not average averages",
            "Provisional"
        ),

        (
            "SAL04",
            "Sales order value growth",
            "SalesOrder",
            "Comparable period",
            "(Current - Prior) / Prior * 100",
            "Comparable observed periods only",
            "Provisional"
        ),

        (
            "SAL05",
            "Observed purchasing customers",
            "SalesOrder",
            "Customer-period",
            "DISTINCTCOUNT(CustomerID)",
            "Nonadditive across periods",
            "Provisional"
        ),

        (
            "SAL06",
            "Repeat purchase rate",
            "SalesOrder",
            "Customer-period",
            "Customers with >= 2 orders / "
            "observed purchasing customers * 100",
            "Recalculate customer cohorts",
            "Provisional"
        ),

        (
            "SAL07",
            "Customer retention rate",
            "SalesOrder",
            "Customer-year",
            "Intersection of prior and current "
            "customers / prior customers * 100",
            "Comparable annual cohorts",
            "Provisional"
        ),

        (
            "SAL08",
            "Customer sales concentration",
            "SalesOrder",
            "Customer-period",
            "Customer order value / "
            "total order value * 100",
            "Order value is not recognised revenue",
            "Provisional order-value proxy"
        ),

        (
            "SAL09",
            "Quantity return rate",
            "ShipmentLine; SalesReturnLine",
            "Item",
            "Returned quantity / shipped quantity * 100",
            "Item-level only; cutoff review required",
            "Provisional"
        ),

        (
            "SAL10",
            "Discount rate",
            "SalesOrderLine",
            "Order line",
            "Not approved",
            "Pricing formula and weighting unresolved",
            "Deferred"
        ),

        (
            "SAL11",
            "Quantity fulfilment rate",
            "SalesOrderLine; ShipmentLine",
            "Item",
            "SUM(capped shipped quantity) / "
            "SUM(ordered quantity) * 100",
            "Item-level only",
            "Provisional"
        ),

        (
            "SAL12",
            "Service billing revenue",
            "ServiceBillingLine",
            "Billing line",
            "SUM(LineAmountMinor) / 100",
            "Recorded billing proxy; "
            "do not add to invoice totals",
            "Deferred recognised-revenue interpretation"
        )
    ]

    for standard in standards:

        (
            kpi_id,
            name,
            source,
            grain,
            formula,
            aggregation,
            status
        ) = standard

        add(
            "standards",
            KPI_ID=kpi_id,
            KPI_Name=name,
            Source_Table=source,
            Analytical_Grain=grain,
            Calculation_Formula=formula,
            Aggregation_Rule=aggregation,
            Technical_Status=status,
            Business_Approved=False,
            KPI_Certified=False,
            Currency_Confirmed=False
        )

    check(
        "Sales calculation standards",
        12,
        len(standards)
    )


    # ==========================================================
    # 19. OUTSTANDING BUSINESS REVIEW REQUIREMENTS
    # ==========================================================

    phase = "Business review requirements"

    review_requirements = [

        (
            "Reporting currency",
            "Enterprise-wide reporting currency "
            "has not been confirmed."
        ),

        (
            "Transaction eligibility",
            "Order, invoice and return status "
            "eligibility remains unapproved."
        ),

        (
            "Pricing",
            "166 previously identified pricing "
            "formula differences remain under review."
        ),

        (
            "Customer classifications",
            "Current customer master classifications "
            "may not represent historical classifications."
        ),

        (
            "Active customers",
            "Observed purchasing customers must not "
            "be confused with active master records."
        ),

        (
            "Customer retention",
            "Annual retention is an observed-order "
            "cohort measure, not contractual retention."
        ),

        (
            "Period completeness",
            "Twelve observed months do not prove "
            "that a reporting year is complete."
        ),

        (
            "Average order value",
            "Averages must be recalculated from "
            "total order value and total order count."
        ),

        (
            "Unit of measure",
            "Quantities must not be aggregated across "
            "incompatible items or units."
        ),

        (
            "Fulfilment",
            "Quantity fulfilment is not equivalent "
            "to on-time delivery."
        ),

        (
            "Returns",
            "Shipment cohort and return cutoff "
            "require business approval."
        ),

        (
            "Refunds",
            "Credit less cash refund is not necessarily "
            "an outstanding customer liability."
        ),

        (
            "Service billing",
            "Service billing overlaps with commercial "
            "invoice reporting."
        ),

        (
            "Service contribution",
            "Billing less recorded labour cost does "
            "not represent complete service profitability."
        ),

        (
            "Commission allocation",
            "Payment allocation and posting signs "
            "require final business review."
        ),

        (
            "Nonadditive monetary fields",
            "Credit limits, unit prices and hourly rates "
            "must not be interpreted as additive revenue."
        ),

        (
            "Application validation",
            "Excel and Power BI calculations require "
            "separate application-level testing."
        ),

        (
            "KPI certification",
            "Technical calculation validation does "
            "not constitute business KPI approval."
        )
    ]

    for area, message in review_requirements:

        issue(
            "Review",
            area,
            message
        )


    # ==========================================================
    # 20. FINAL READ-ONLY VERIFICATION
    # ==========================================================

    phase = "Final database preservation"

    check(
        "Database changes during validation",
        0,
        connection.total_changes
    )

    connection.close()
    connection = None

    hash_after = sha256_file(
        DATABASE
    )

    check(
        "Production database unchanged",
        hash_before,
        hash_after
    )

    check(
        "Final certified production checksum",
        EXPECTED_HASH,
        hash_after
    )

    check(
        "Production sidecars absent",
        [],
        sidecars(DATABASE)
    )

    for path, expected in evidence_hashes.items():

        check(
            f"Evidence unchanged: {path.name}",
            expected,
            sha256_file(path)
        )

    technical_passed = True


# ==============================================================
# 21. ERROR HANDLING
# ==============================================================

except BaseException as error:

    technical_passed = False

    issue(
        "Critical",
        "Validation execution",
        f"{type(error).__name__}: {error}"
    )

    log(
        traceback.format_exc()
    )

finally:

    if connection is not None:

        connection.close()

    try:

        if DATABASE.is_file():

            hash_after = sha256_file(
                DATABASE
            )

    except Exception as error:

        technical_passed = False

        issue(
            "Critical",
            "Final checksum verification",
            str(error)
        )


# ==============================================================
# 22. FINAL CERTIFICATION ASSESSMENT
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

database_unchanged = (
    hash_before is not None

    and hash_before
    == hash_after
    == EXPECTED_HASH
)

technical_passed = (
    technical_passed

    and failed_controls == 0

    and critical_exceptions == 0

    and database_unchanged

    and len(reports["standards"]) == 12
)

success_rate = (
    passed_controls
    / len(reports["controls"])
    * 100

    if reports["controls"]

    else 0
)

status = (

    "PASSED - SALES PRECISION AND "
    "AGGREGATION VALIDATED"

    if technical_passed

    else "FAILED - REVIEW REQUIRED"
)

elapsed = (
    datetime.now() - START_TIME
).total_seconds()


# ==============================================================
# 23. CALCULATION STANDARDS DOCUMENTATION
# ==============================================================

if technical_passed:

    document = [
        "# Sales Calculation Standards",
        "",
        "Enterprise Business Health Intelligence",
        "",
        "## 1. Certification status",
        "",
        f"- Validation run: {RUN_ID}",
        f"- Technical status: {status}",
        "- Business metric approval: Not completed",
        "- Reporting currency: Unconfirmed",
        "",
        "## 2. Monetary precision",
        "",
        "Monetary calculations use exact Decimal "
        "validation and integer minor-unit aggregation.",
        "",
        "Aggregate integer amounts before dividing "
        "by 100 for presentation.",
        "",
        "The two-decimal storage scale does not "
        "establish enterprise reporting currency.",
        "",
        "## 3. Analytical calculation standards",
        "",
        "| KPI | Measure | Formula | Status |",
        "|---|---|---|---|"
    ]

    for row in reports["standards"]:

        document.append(
            f"| {row['KPI_ID']} "
            f"| {row['KPI_Name']} "
            f"| {row['Calculation_Formula']} "
            f"| {row['Technical_Status']} |"
        )

    document.extend([
        "",
        "## 4. Aggregation policies",
        "",
        "- Aggregate transaction headers once.",
        "- Preaggregate child records before joining.",
        "- Recalculate ratios from their components.",
        "- Do not sum distinct customer counts "
        "across periods.",
        "- Do not average monthly average order values.",
        "- Keep incompatible item quantities separate.",
        "- Separate commercial invoicing from "
        "recognised revenue.",
        "- Do not double count service billing.",
        "- Preserve recorded commission adjustment signs.",
        "",
        "## 5. Excel implementation",
        "",
        "Use integer minor-unit columns for monetary "
        "aggregation where supported.",
        "",
        "Excel numeric precision is limited to "
        "15 significant digits. Validate exported "
        "integer magnitudes before aggregation.",
        "",
        "## 6. Power BI implementation",
        "",
        "Use Whole Number columns for certified "
        "minor-unit values within supported limits.",
        "",
        "Divide aggregated amounts by 100 in measures.",
        "",
        "Validate data types, relationships, filters "
        "and totals before dashboard certification.",
        "",
        "## 7. Outstanding review requirements",
        ""
    ])

    for row in reports["exceptions"]:

        if row["Priority"] == "Review":

            document.append(
                f"- **{row['Area']}:** "
                f"{row['Issue']}"
            )

    write_text(
        STANDARDS_DOCUMENT,
        "\n".join(document)
    )


# ==============================================================
# 24. EXECUTIVE VALIDATION SUMMARY
# ==============================================================

summary = [
    "=" * 76,

    "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",
    "SALES PRECISION AND AGGREGATION VALIDATION",
    "STAGE 4.7.3.4",

    "=" * 76,

    f"Run ID: {RUN_ID}",
    f"Recovery certification: {EXPECTED_RECOVERY_RUN}",
    f"Status: {status}",

    "",
    "DATABASE PRESERVATION",
    "-" * 76,

    f"Production checksum before: {hash_before}",
    f"Production checksum after: {hash_after}",
    f"Production database unchanged: {database_unchanged}",

    "",
    "MONETARY PRECISION",
    "-" * 76,

    f"Monetary fields validated: {monetary_fields}",
    f"Monetary values validated: {monetary_values:,}",
    f"Monetary precision mismatches: {monetary_failures}",

    "",
    "COMMERCIAL AGGREGATION",
    "-" * 76,

    f"Sales orders assessed: {order_count:,}",
    f"Recorded order value: {major(order_total_minor)}",

    f"Sales invoices assessed: {invoice_count:,}",
    f"Recorded invoice grand total: "
    f"{major(invoice_total_minor)}",

    f"Overall average order value: "
    f"{average_minor(order_total_minor, order_count)}",

    "",
    "ORDER FULFILMENT",
    "-" * 76
]

for classification, count in sorted(
    fulfilment_distribution.items()
):

    summary.append(
        f"{classification}: {count:,}"
    )

summary.extend([
    "",
    "CALCULATION STANDARDS",
    "-" * 76,

    f"Sales calculation standards: "
    f"{len(reports['standards'])}",

    "Business metric approval completed: False",
    "Sales KPIs certified: 0",
    "Enterprise reporting currency confirmed: False",

    "",
    "=" * 76,
    "FINAL VALIDATION STATUS",
    "=" * 76,

    f"Validation controls assessed: "
    f"{len(reports['controls'])}",

    f"Validation controls passed: {passed_controls}",
    f"Validation controls failed: {failed_controls}",

    f"Validation success rate: {success_rate:.2f}%",

    f"Critical exceptions: {critical_exceptions}",
    f"Review exceptions: {review_exceptions}",

    f"Sales precision validation passed: "
    f"{technical_passed}",

    f"Stage 4.7.3.4 technically completed: "
    f"{technical_passed}",

    f"Ready for sales analytical dataset preparation: "
    f"{technical_passed}",

    f"Execution time in seconds: {elapsed:.2f}",

    f"Completion date: "
    f"{datetime.now():%Y-%m-%d %H:%M:%S}"
])

summary_text = "\n".join(summary)


# ==============================================================
# 25. REPORT PUBLICATION
# ==============================================================

try:

    for key, filename in OUTPUTS.items():

        write_csv(
            VALIDATION / filename,
            reports[key]
        )

    write_text(
        SUMMARY,
        summary_text
    )

    final_certificate = {

        "Project":
            "Enterprise Business Health Intelligence",

        "Stage":
            "4.7.3.4",

        "Script":
            "20_sales_precision_and_aggregation.py",

        "Version":
            "1.0",

        "Run_ID":
            RUN_ID,

        "Recovery_Run_ID":
            EXPECTED_RECOVERY_RUN,

        "Status":
            status,

        "Production_SHA256_Before":
            hash_before,

        "Production_SHA256_After":
            hash_after,

        "Production_Unchanged":
            database_unchanged,

        "Monetary_Fields_Validated":
            monetary_fields,

        "Monetary_Values_Validated":
            monetary_values,

        "Monetary_Precision_Mismatches":
            monetary_failures,

        "Sales_Orders_Assessed":
            order_count,

        "Sales_Invoices_Assessed":
            invoice_count,

        "Recorded_Order_Value_Minor":
            order_total_minor,

        "Recorded_Invoice_Grand_Total_Minor":
            invoice_total_minor,

        "Sales_Calculation_Standards":
            len(reports["standards"]),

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

        "Technical_Validation_Passed":
            technical_passed,

        "Stage_4_7_3_4_Technically_Completed":
            technical_passed,

        "Ready_For_Sales_Analytical_Dataset_Preparation":
            technical_passed,

        "Business_Metric_Approval_Completed":
            False,

        "Sales_KPIs_Certified":
            0,

        "Enterprise_Reporting_Currency_Confirmed":
            False,

        "Previous_Evidence_SHA256": {
            path.name: digest

            for path, digest
            in evidence_hashes.items()
        },

        "Validation_Report_SHA256": {
            filename: sha256_file(
                VALIDATION / filename
            )

            for filename in OUTPUTS.values()
        },

        "Calculation_Standards_SHA256": (

            sha256_file(
                STANDARDS_DOCUMENT
            )

            if technical_passed

            else None
        ),

        "Completion_Date":
            datetime.now().isoformat()
    }

    write_text(
        FINAL_CERTIFICATE,
        json.dumps(
            final_certificate,
            indent=4,
            default=str
        )
    )

    print(
        "\n" + summary_text,
        flush=True
    )

    log(
        f"Final validation status: {status}"
    )

except Exception as error:

    technical_passed = False

    print(
        f"Report publication failed: {error}",
        flush=True
    )


# ==============================================================
# 26. EXIT STATUS
# ==============================================================

raise SystemExit(
    0 if technical_passed else 1
)
