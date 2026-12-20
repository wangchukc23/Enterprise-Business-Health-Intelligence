"""
Enterprise Business Health Intelligence

Stage 4.7.4.3.2B
Procurement SQL View Implementation

Script: 26B2_procurement_view_implementation.py
Version: 1.0

Scope:
    - Create 20 procurement analytical views.
    - Preserve 8 Finance and 20 Sales views.
    - Preserve all enterprise source tables.
    - Validate analytical grains and monetary calculations.
    - Generate reusable SQL definitions.
    - Prepare for independent validation in Script 26C.

Production database must remain unchanged.
Business KPI approval remains outstanding.
"""

from pathlib import Path
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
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
    DATABASE / "Development" /
    "enterprise_business_health_procurement_dev.db"
)

FINANCE_DEV = (
    DATABASE / "Development" /
    "enterprise_business_health_dev.db"
)

SALES_DEV = (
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

VIEW_DIRECTORY = (
    SQL_ROOT / "Views" /
    "03_Procurement_Accounts_Payable"
)

EXPECTED_HASH = (
    "A5E569601036852E665055562091165D84"
    "D2B1209F49572C193BE2F50CB64264"
)

REPORTING_CUTOFF = "2027-02-23"

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    DATABASE / "Backups" /
    "Procurement_View_Implementation_Runs" /
    RUN_ID
)

ARCHIVE.mkdir(
    parents=True,
    exist_ok=False
)

SQL_ARCHIVE = ARCHIVE / "SQL"
SQL_ARCHIVE.mkdir()

BACKUP = ARCHIVE / "procurement_dev_before.db"
CANDIDATE = ARCHIVE / "procurement_dev_candidate.db"

START = time.perf_counter()

CONTROLS = []
EXCEPTIONS = []
LOG = []
VIEW_REPORT = []
PRECISION_REPORT = []
RECONCILIATION_REPORT = []
PRESERVATION_REPORT = []
METRICS = {}

REPORT_NAMES = [
    "352_procurement_view_prerequisites.csv",
    "353_procurement_view_inventory.csv",
    "354_procurement_view_precision_validation.csv",
    "355_procurement_view_measure_reconciliation.csv",
    "356_procurement_database_preservation.csv",
    "357_procurement_view_validation_controls.csv",
    "358_procurement_view_validation_exceptions.csv",
    "359_procurement_view_implementation_summary.txt",
    "360_procurement_view_implementation_certificate.json",
    "361_procurement_view_implementation_execution.log"
]

INITIAL_HASHES = {}
FINAL_HASHES = {}
EVIDENCE = []

connection = None
implementation_passed = False
publication_completed = False
development_replaced = False

previous_run = ""
candidate_hash = ""

published_files = []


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

        raise RuntimeError(
            f"{name}: {details}"
        )


def review(category, description):

    EXCEPTIONS.append({
        "Run_ID": RUN_ID,
        "Severity": "Review",
        "Category": category,
        "Description": description
    })


def sha256(path):

    digest = hashlib.sha256()

    with Path(path).open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(chunk)

    return digest.hexdigest().upper()


def qi(name):

    return '"' + name.replace('"', '""') + '"'


def read_csv(path):

    with Path(path).open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def save_csv(filename, records, columns=None):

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

    return path


def copy_exclusive(source, destination):

    created = False

    try:

        with Path(source).open("rb") as src:

            with Path(destination).open("xb") as dst:

                created = True

                shutil.copyfileobj(
                    src,
                    dst,
                    length=1024 * 1024
                )

                dst.flush()
                os.fsync(dst.fileno())

    except Exception:

        if created:

            Path(destination).unlink(
                missing_ok=True
            )

        raise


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


def open_read_only(path):

    con = sqlite3.connect(
        Path(path).resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=30
    )

    con.row_factory = sqlite3.Row

    con.execute(
        "PRAGMA query_only = ON"
    )

    return con


def scalar(con, sql, parameters=()):

    return con.execute(
        sql,
        parameters
    ).fetchone()[0]


def query(con, sql, parameters=()):

    return [
        dict(row)

        for row in con.execute(
            sql,
            parameters
        )
    ]


def minor(value):

    if value is None:

        return None

    return int(
        (
            Decimal(str(value)) * 100
        ).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def money_sql(expression):

    return (
        f"CAST(ROUND(CAST({expression} AS REAL)"
        f" * 100, 0) AS INTEGER)"
    )


def table_inventory(con):

    return {
        row["name"]: row["sql"]

        for row in query(
            con,
            """
            SELECT name, sql
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            """
        )
    }


def view_inventory(con):

    return {
        row["name"]: row["sql"]

        for row in query(
            con,
            """
            SELECT name, sql
            FROM sqlite_master
            WHERE type = 'view'
            """
        )
    }


def integrity(con, label):

    require(
        f"{label}: integrity check",
        [
            row[0]

            for row in con.execute(
                "PRAGMA integrity_check"
            )
        ] == ["ok"]
    )

    require(
        f"{label}: foreign key check",
        not con.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()
    )


def reconcile(name, expected, actual):

    passed = expected == actual

    RECONCILIATION_REPORT.append({
        "Run_ID": RUN_ID,
        "Measure": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL"
    })

    require(
        name,
        passed,
        f"Expected={expected}; Actual={actual}"
    )


# ============================================================
# 3. SQL VIEW DEFINITIONS
# ============================================================

VIEWS = {}


# ------------------------------------------------------------
# VIEW 01: Supplier master
# ------------------------------------------------------------

VIEWS["vw_prc_supplier"] = """
SELECT
    SupplierID,
    SupplierName,
    City,
    State,
    Country,
    PaymentTerms,
    IsApproved,
    SupplierCategory,
    SupplierRiskRating,
    DefaultCurrency,
    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved
FROM Supplier
"""


# ------------------------------------------------------------
# VIEW 02: Purchase requisitions
# ------------------------------------------------------------

VIEWS["vw_prc_requisition"] = f"""
SELECT
    RequisitionID,
    RequisitionNumber,
    RequestDate,
    RequestedByEmployeeID,
    CostCenterID,
    ItemID,
    Quantity,
    EstimatedUnitCost,

    {money_sql("EstimatedUnitCost")}
        AS EstimatedUnitCostMinor,

    ApprovedByEmployeeID,
    ApprovedDate,
    Status AS RecordedStatus,
    SupplyPlanRecommendationID,

    CASE
        WHEN ApprovedDate >= RequestDate
        THEN CAST(
            julianday(ApprovedDate)
            - julianday(RequestDate)
            AS INTEGER
        )
    END AS ApprovalDays,

    0 AS BusinessApproved
FROM PurchaseRequisition
"""


# ------------------------------------------------------------
# VIEW 03: Requisition conversion
# ------------------------------------------------------------

VIEWS["vw_prc_requisition_conversion"] = """
WITH linked_orders AS (
    SELECT
        l.RequisitionID,
        COUNT(*) AS LinkedOrderLines,
        COUNT(DISTINCT l.PurchaseOrderID)
            AS LinkedOrders,
        MIN(o.OrderDate) AS FirstOrderDate
    FROM PurchaseOrderLine l
    JOIN PurchaseOrder o
        ON o.PurchaseOrderID = l.PurchaseOrderID
    GROUP BY l.RequisitionID
)
SELECT
    r.*,

    COALESCE(l.LinkedOrderLines, 0)
        AS LinkedOrderLines,

    COALESCE(l.LinkedOrders, 0)
        AS LinkedOrders,

    l.FirstOrderDate,

    CASE
        WHEN l.FirstOrderDate >= r.RequestDate
        THEN CAST(
            julianday(l.FirstOrderDate)
            - julianday(r.RequestDate)
            AS INTEGER
        )
    END AS ConversionDays,

    CASE
        WHEN l.FirstOrderDate < r.RequestDate
        THEN 1 ELSE 0
    END AS NegativeConversionCycle,

    CASE
        WHEN COALESCE(l.LinkedOrders, 0) > 0
        THEN 1 ELSE 0
    END AS ConvertedFlag

FROM vw_prc_requisition r

LEFT JOIN linked_orders l
    ON l.RequisitionID = r.RequisitionID
"""


# ------------------------------------------------------------
# VIEW 04: Purchase order headers
# ------------------------------------------------------------

VIEWS["vw_prc_order_header"] = f"""
SELECT
    o.PurchaseOrderID,
    o.PONumber,
    o.OrderDate,
    o.SupplierID,
    o.RequisitionID,
    o.ExpectedDeliveryDate,
    o.Status AS RecordedStatus,
    o.CreatedByEmployeeID,
    o.ApprovedByEmployeeID,
    o.OrderTotal,

    {money_sql("o.OrderTotal")}
        AS OrderTotalMinor,

    s.SupplierCategory,
    s.SupplierRiskRating,
    s.DefaultCurrency,

    CAST(strftime('%Y', o.OrderDate) AS INTEGER)
        AS CalendarYear,

    CAST(strftime('%m', o.OrderDate) AS INTEGER)
        AS CalendarMonth,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM PurchaseOrder o

LEFT JOIN vw_prc_supplier s
    ON s.SupplierID = o.SupplierID
"""


# ------------------------------------------------------------
# VIEW 05: Purchase order lines
# ------------------------------------------------------------

VIEWS["vw_prc_order_line"] = f"""
SELECT
    l.POLineID,
    l.PurchaseOrderID,
    l.RequisitionID,
    l.LineNumber,
    l.ItemID,
    l.Quantity,
    l.UnitCost,
    l.LineTotal,

    {money_sql("l.UnitCost")} AS UnitCostMinor,
    {money_sql("l.LineTotal")} AS LineTotalMinor,

    o.SupplierID,
    o.OrderDate,
    o.ExpectedDeliveryDate,
    o.RecordedStatus,
    o.CalendarYear,
    o.CalendarMonth,
    o.DefaultCurrency,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM PurchaseOrderLine l

LEFT JOIN vw_prc_order_header o
    ON o.PurchaseOrderID = l.PurchaseOrderID
"""


# ------------------------------------------------------------
# VIEW 06: Goods receipt headers
# ------------------------------------------------------------

VIEWS["vw_prc_receipt_header"] = """
SELECT
    r.GoodsReceiptID,
    r.ReceiptNumber,
    r.ReceiptDate,
    r.PurchaseOrderID,
    r.WarehouseID,
    r.ReceivedByEmployeeID,
    r.Status AS RecordedStatus,

    o.SupplierID,
    o.OrderDate,
    o.ExpectedDeliveryDate,

    CASE
        WHEN r.ReceiptDate >= o.OrderDate
        THEN 1 ELSE 0
    END AS ChronologyMatch,

    CAST(strftime('%Y', r.ReceiptDate) AS INTEGER)
        AS CalendarYear,

    CAST(strftime('%m', r.ReceiptDate) AS INTEGER)
        AS CalendarMonth,

    0 AS BusinessApproved

FROM GoodsReceipt r

LEFT JOIN vw_prc_order_header o
    ON o.PurchaseOrderID = r.PurchaseOrderID
"""


# ------------------------------------------------------------
# VIEW 07: Goods receipt lines
# ------------------------------------------------------------

VIEWS["vw_prc_receipt_line"] = f"""
SELECT
    l.GoodsReceiptLineID,
    l.GoodsReceiptID,
    l.POLineID,
    l.LineNumber,
    l.ItemID,
    l.QuantityReceived,
    l.ExtendedStandardCost,

    {money_sql("l.ExtendedStandardCost")}
        AS ExtendedStandardCostMinor,

    h.ReceiptDate,
    h.PurchaseOrderID,
    h.WarehouseID,
    h.SupplierID,
    h.OrderDate,
    h.ExpectedDeliveryDate,
    h.RecordedStatus,
    h.ChronologyMatch,
    h.CalendarYear,
    h.CalendarMonth,

    0 AS BusinessApproved

FROM GoodsReceiptLine l

LEFT JOIN vw_prc_receipt_header h
    ON h.GoodsReceiptID = l.GoodsReceiptID
"""


# ------------------------------------------------------------
# VIEW 08: Order line fulfilment
# ------------------------------------------------------------

VIEWS["vw_prc_order_fulfilment"] = """
WITH receipt_checks AS (
    SELECT
        r.POLineID,
        r.GoodsReceiptLineID,
        r.ReceiptDate,
        r.QuantityReceived,

        CASE
            WHEN r.ItemID = o.ItemID
            THEN 1 ELSE 0
        END AS ItemMatch,

        CASE
            WHEN r.PurchaseOrderID = o.PurchaseOrderID
            THEN 1 ELSE 0
        END AS OrderMatch,

        CASE
            WHEN r.ReceiptDate >= o.OrderDate
            THEN 1 ELSE 0
        END AS DateMatch

    FROM vw_prc_receipt_line r

    JOIN vw_prc_order_line o
        ON o.POLineID = r.POLineID
),
receipt_profile AS (
    SELECT
        POLineID,
        COUNT(*) AS ReceiptLineCount,

        SUM(
            CASE WHEN ItemMatch = 0
            THEN 1 ELSE 0 END
        ) AS ItemConflicts,

        SUM(
            CASE WHEN OrderMatch = 0
            THEN 1 ELSE 0 END
        ) AS OrderConflicts,

        SUM(
            CASE WHEN DateMatch = 0
            THEN 1 ELSE 0 END
        ) AS DateConflicts

    FROM receipt_checks
    GROUP BY POLineID
),
eligible AS (
    SELECT
        POLineID,
        GoodsReceiptLineID,
        ReceiptDate,

        CAST(
            ROUND(
                CAST(QuantityReceived AS REAL) * 100,
                0
            ) AS INTEGER
        ) AS QuantityScaled

    FROM receipt_checks

    WHERE ItemMatch = 1
      AND OrderMatch = 1
      AND DateMatch = 1
),
running_receipts AS (
    SELECT
        *,

        SUM(QuantityScaled) OVER (
            PARTITION BY POLineID
            ORDER BY ReceiptDate, GoodsReceiptLineID
            ROWS BETWEEN UNBOUNDED PRECEDING
                     AND CURRENT ROW
        ) AS CumulativeQuantityScaled

    FROM eligible
),
aggregated AS (
    SELECT
        r.POLineID,

        COUNT(*) AS EligibleReceiptLines,

        SUM(r.QuantityScaled)
            AS ReceivedQuantityScaled,

        MIN(
            CASE
                WHEN r.CumulativeQuantityScaled >=
                    CAST(
                        ROUND(
                            CAST(o.Quantity AS REAL) * 100,
                            0
                        ) AS INTEGER
                    )
                THEN r.ReceiptDate
            END
        ) AS CompletionDate

    FROM running_receipts r

    JOIN vw_prc_order_line o
        ON o.POLineID = r.POLineID

    GROUP BY r.POLineID
),
base AS (
    SELECT
        o.POLineID,
        o.PurchaseOrderID,
        o.SupplierID,
        o.ItemID,
        o.OrderDate,
        o.ExpectedDeliveryDate,
        o.Quantity AS OrderedQuantity,

        CAST(
            ROUND(
                CAST(o.Quantity AS REAL) * 100,
                0
            ) AS INTEGER
        ) AS OrderedQuantityScaled,

        COALESCE(a.ReceivedQuantityScaled, 0)
            AS ReceivedQuantityScaled,

        COALESCE(a.EligibleReceiptLines, 0)
            AS EligibleReceiptLines,

        COALESCE(p.ReceiptLineCount, 0)
            AS ReceiptLineCount,

        COALESCE(p.ItemConflicts, 0)
            AS ItemConflicts,

        COALESCE(p.OrderConflicts, 0)
            AS OrderConflicts,

        COALESCE(p.DateConflicts, 0)
            AS DateConflicts,

        a.CompletionDate

    FROM vw_prc_order_line o

    LEFT JOIN aggregated a
        ON a.POLineID = o.POLineID

    LEFT JOIN receipt_profile p
        ON p.POLineID = o.POLineID
)
SELECT
    *,

    ReceivedQuantityScaled / 100.0
        AS EligibleReceivedQuantity,

    CASE
        WHEN EligibleReceiptLines = 0
            THEN 'No observed eligible receipt'

        WHEN ReceivedQuantityScaled <
             OrderedQuantityScaled
            THEN 'Partially received'

        WHEN ReceivedQuantityScaled =
             OrderedQuantityScaled
            THEN 'Fully received'

        ELSE 'Overreceived'

    END AS FulfilmentClassification,

    CASE
        WHEN CompletionDate IS NULL THEN NULL
        WHEN CompletionDate <= ExpectedDeliveryDate
            THEN 1
        ELSE 0
    END AS OnTimeCompletion,

    0 AS BusinessApproved

FROM base
"""


# ------------------------------------------------------------
# VIEW 09: Delivery performance
# ------------------------------------------------------------

VIEWS["vw_prc_delivery_performance"] = """
WITH order_completion AS (
    SELECT
        PurchaseOrderID,
        COUNT(*) AS OrderLineCount,

        SUM(
            CASE
                WHEN CompletionDate IS NOT NULL
                THEN 1 ELSE 0
            END
        ) AS CompletedLineCount,

        MAX(CompletionDate) AS LastCompletionDate

    FROM vw_prc_order_fulfilment

    GROUP BY PurchaseOrderID
),
base AS (
    SELECT
        o.PurchaseOrderID,
        o.SupplierID,
        o.OrderDate,
        o.ExpectedDeliveryDate,
        o.RecordedStatus,

        COALESCE(c.OrderLineCount, 0)
            AS OrderLineCount,

        COALESCE(c.CompletedLineCount, 0)
            AS CompletedLineCount,

        CASE
            WHEN c.OrderLineCount > 0
             AND c.OrderLineCount =
                 c.CompletedLineCount
            THEN 1 ELSE 0
        END AS AllLinesCompleted,

        CASE
            WHEN c.OrderLineCount > 0
             AND c.OrderLineCount =
                 c.CompletedLineCount
            THEN c.LastCompletionDate
        END AS CompletionDate

    FROM vw_prc_order_header o

    LEFT JOIN order_completion c
        ON c.PurchaseOrderID = o.PurchaseOrderID
)
SELECT
    *,

    CASE
        WHEN AllLinesCompleted = 0 THEN NULL
        WHEN CompletionDate <= ExpectedDeliveryDate
            THEN 1
        ELSE 0
    END AS OnTimeDelivery,

    CASE
        WHEN CompletionDate IS NOT NULL
        THEN CAST(
            julianday(CompletionDate)
            - julianday(OrderDate)
            AS INTEGER
        )
    END AS DeliveryLeadDays,

    CASE
        WHEN CompletionDate IS NOT NULL
        THEN CAST(
            julianday(CompletionDate)
            - julianday(ExpectedDeliveryDate)
            AS INTEGER
        )
    END AS DeliveryVarianceDays,

    0 AS BusinessApproved

FROM base
"""


# ------------------------------------------------------------
# VIEW 10: Purchase invoice headers
# ------------------------------------------------------------

VIEWS["vw_prc_invoice_header"] = f"""
SELECT
    i.PurchaseInvoiceID,
    i.InvoiceNumber,
    i.InvoiceDate,
    i.ReceivedDate,
    i.DueDate,
    i.PurchaseOrderID,
    i.SupplierID,
    i.SubTotal,
    i.TaxAmount,
    i.GrandTotal,

    {money_sql("i.SubTotal")} AS SubTotalMinor,
    {money_sql("i.TaxAmount")} AS TaxAmountMinor,
    {money_sql("i.GrandTotal")} AS GrandTotalMinor,

    i.Status AS RecordedStatus,
    i.ApprovedByEmployeeID,
    i.ApprovedDate,

    s.DefaultCurrency,

    CAST(strftime('%Y', i.InvoiceDate) AS INTEGER)
        AS CalendarYear,

    CAST(strftime('%m', i.InvoiceDate) AS INTEGER)
        AS CalendarMonth,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM PurchaseInvoice i

LEFT JOIN vw_prc_supplier s
    ON s.SupplierID = i.SupplierID
"""


# ------------------------------------------------------------
# VIEW 11: Purchase invoice lines
# ------------------------------------------------------------

VIEWS["vw_prc_invoice_line"] = f"""
SELECT
    l.PILineID,
    l.PurchaseInvoiceID,
    l.POLineID,
    l.GoodsReceiptLineID,
    l.AccrualJournalEntryID,
    l.LineNumber,
    l.ItemID,
    l.Quantity,
    l.UnitCost,
    l.LineTotal,

    {money_sql("l.UnitCost")} AS UnitCostMinor,
    {money_sql("l.LineTotal")} AS LineTotalMinor,

    i.SupplierID,
    i.PurchaseOrderID,
    i.InvoiceDate,
    i.DueDate,
    i.RecordedStatus,
    i.CalendarYear,
    i.CalendarMonth,
    i.DefaultCurrency,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM PurchaseInvoiceLine l

LEFT JOIN vw_prc_invoice_header i
    ON i.PurchaseInvoiceID = l.PurchaseInvoiceID
"""


# ------------------------------------------------------------
# VIEW 12: Three-way matching
# ------------------------------------------------------------

VIEWS["vw_prc_three_way_matching"] = """
WITH invoice_quantity AS (
    SELECT
        GoodsReceiptLineID,

        SUM(
            CAST(
                ROUND(
                    CAST(Quantity AS REAL) * 100,
                    0
                ) AS INTEGER
            )
        ) AS InvoicedQuantityScaled

    FROM vw_prc_invoice_line

    WHERE GoodsReceiptLineID IS NOT NULL

    GROUP BY GoodsReceiptLineID
),
checks AS (
    SELECT
        i.PILineID,
        i.PurchaseInvoiceID,
        i.POLineID,
        i.GoodsReceiptLineID,
        i.ItemID,
        i.SupplierID,
        i.InvoiceDate,
        i.Quantity AS InvoiceQuantity,
        i.UnitCostMinor AS InvoiceUnitCostMinor,

        o.UnitCostMinor AS OrderUnitCostMinor,
        o.OrderDate,
        r.ReceiptDate,
        r.QuantityReceived,

        CASE
            WHEN o.POLineID IS NOT NULL
            THEN 1 ELSE 0
        END AS PurchaseOrderLineFound,

        CASE
            WHEN r.GoodsReceiptLineID IS NOT NULL
            THEN 1 ELSE 0
        END AS GoodsReceiptLineFound,

        CASE
            WHEN i.ItemID = o.ItemID
            THEN 1 ELSE 0
        END AS PurchaseOrderItemMatch,

        CASE
            WHEN i.ItemID = r.ItemID
            THEN 1 ELSE 0
        END AS ReceiptItemMatch,

        CASE
            WHEN i.SupplierID = o.SupplierID
            THEN 1 ELSE 0
        END AS SupplierMatch,

        CASE
            WHEN i.PurchaseOrderID = o.PurchaseOrderID
            THEN 1 ELSE 0
        END AS InvoiceOrderMatch,

        CASE
            WHEN r.POLineID = i.POLineID
            THEN 1 ELSE 0
        END AS ReceiptOrderLineMatch,

        CASE
            WHEN r.PurchaseOrderID = o.PurchaseOrderID
            THEN 1 ELSE 0
        END AS ReceiptOrderHeaderMatch,

        CASE
            WHEN o.OrderDate <= r.ReceiptDate
             AND r.ReceiptDate <= i.InvoiceDate
            THEN 1 ELSE 0
        END AS ChronologyMatch,

        q.InvoicedQuantityScaled / 100.0
            AS TotalQuantityInvoicedAgainstReceipt,

        CASE
            WHEN r.GoodsReceiptLineID IS NULL
            THEN NULL

            WHEN q.InvoicedQuantityScaled >
                CAST(
                    ROUND(
                        CAST(r.QuantityReceived AS REAL)
                        * 100,
                        0
                    ) AS INTEGER
                )
            THEN 1 ELSE 0

        END AS ReceiptQuantityExceeded

    FROM vw_prc_invoice_line i

    LEFT JOIN vw_prc_order_line o
        ON o.POLineID = i.POLineID

    LEFT JOIN vw_prc_receipt_line r
        ON r.GoodsReceiptLineID = i.GoodsReceiptLineID

    LEFT JOIN invoice_quantity q
        ON q.GoodsReceiptLineID = i.GoodsReceiptLineID
),
classified AS (
    SELECT
        *,

        CASE
            WHEN PurchaseOrderLineFound = 1
             AND GoodsReceiptLineFound = 1
             AND PurchaseOrderItemMatch = 1
             AND ReceiptItemMatch = 1
             AND SupplierMatch = 1
             AND InvoiceOrderMatch = 1
             AND ReceiptOrderLineMatch = 1
             AND ReceiptOrderHeaderMatch = 1
            THEN 1 ELSE 0
        END AS StructuralMatch,

        CASE
            WHEN PurchaseOrderLineFound = 1
             AND PurchaseOrderItemMatch = 1
             AND SupplierMatch = 1
             AND InvoiceOrderMatch = 1
            THEN 1 ELSE 0
        END AS ComparablePrice

    FROM checks
)
SELECT
    *,

    CASE
        WHEN POLineID IS NULL
         AND GoodsReceiptLineID IS NULL
        THEN 'Non-PO invoice line'

        WHEN StructuralMatch = 1
        THEN 'Structural match'

        ELSE 'Structural exception'

    END AS Classification,

    CASE
        WHEN ComparablePrice = 1
        THEN InvoiceUnitCostMinor - OrderUnitCostMinor
    END AS UnitPriceVarianceMinor,

    0 AS BusinessApproved

FROM classified
"""


# ------------------------------------------------------------
# VIEW 13: Purchase price variance
# ------------------------------------------------------------

VIEWS["vw_prc_purchase_price_variance"] = """
WITH base AS (
    SELECT
        m.PILineID,
        m.PurchaseInvoiceID,
        m.POLineID,
        m.SupplierID,
        m.ItemID,
        m.InvoiceDate,
        m.InvoiceQuantity,
        m.InvoiceUnitCostMinor,
        o.UnitCostMinor AS OrderUnitCostMinor,
        m.ComparablePrice,
        m.StructuralMatch,

        CAST(
            ROUND(
                CAST(m.InvoiceQuantity AS REAL) * 100,
                0
            ) AS INTEGER
        ) AS QuantityScaled

    FROM vw_prc_three_way_matching m

    LEFT JOIN vw_prc_order_line o
        ON o.POLineID = m.POLineID
),
calculated AS (
    SELECT
        *,

        CASE
            WHEN ComparablePrice = 1
            THEN
                (
                    InvoiceUnitCostMinor
                    - OrderUnitCostMinor
                ) * QuantityScaled
        END AS VarianceNumerator

    FROM base
)
SELECT
    *,

    CASE
        WHEN ComparablePrice = 0 THEN NULL

        WHEN VarianceNumerator >= 0
        THEN CAST(
            (VarianceNumerator + 50) / 100
            AS INTEGER
        )

        ELSE -CAST(
            (-VarianceNumerator + 50) / 100
            AS INTEGER
        )

    END AS PurchasePriceVarianceMinor,

    0 AS BusinessApproved

FROM calculated
"""


# ------------------------------------------------------------
# VIEW 14: Disbursement payments
# ------------------------------------------------------------

VIEWS["vw_prc_disbursement_payment"] = f"""
SELECT
    p.DisbursementID,
    p.PaymentNumber,
    p.PaymentDate,
    p.SupplierID,
    p.PurchaseInvoiceID,
    p.Amount,

    {money_sql("p.Amount")} AS AmountMinor,

    p.PaymentMethod,
    p.ApprovedByEmployeeID,
    p.ClearedDate,

    i.InvoiceDate,
    i.DueDate,
    i.GrandTotalMinor AS InvoiceAmountMinor,

    CASE
        WHEN i.PurchaseInvoiceID IS NOT NULL
        THEN 1 ELSE 0
    END AS InvoiceFound,

    CASE
        WHEN p.SupplierID = i.SupplierID
        THEN 1 ELSE 0
    END AS SupplierMatch,

    CASE
        WHEN p.PaymentDate >= i.InvoiceDate
        THEN 1 ELSE 0
    END AS ChronologyMatch,

    CASE
        WHEN i.PurchaseInvoiceID IS NOT NULL
         AND p.SupplierID = i.SupplierID
         AND p.PaymentDate >= i.InvoiceDate
         AND p.PaymentDate <= '{REPORTING_CUTOFF}'
        THEN 1 ELSE 0
    END AS EligibleForDiagnosticAllocation,

    '{REPORTING_CUTOFF}' AS ReportingCutoff,

    CAST(strftime('%Y', p.PaymentDate) AS INTEGER)
        AS CalendarYear,

    CAST(strftime('%m', p.PaymentDate) AS INTEGER)
        AS CalendarMonth,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM DisbursementPayment p

LEFT JOIN vw_prc_invoice_header i
    ON i.PurchaseInvoiceID = p.PurchaseInvoiceID
"""


# ------------------------------------------------------------
# VIEW 15: Invoice balances
# ------------------------------------------------------------

VIEWS["vw_prc_invoice_balance"] = f"""
WITH eligible_payments AS (
    SELECT
        PurchaseInvoiceID,
        DisbursementID,
        PaymentDate,
        AmountMinor,
        InvoiceAmountMinor,

        SUM(AmountMinor) OVER (
            PARTITION BY PurchaseInvoiceID
            ORDER BY PaymentDate, DisbursementID
            ROWS BETWEEN UNBOUNDED PRECEDING
                     AND CURRENT ROW
        ) AS CumulativePaymentMinor

    FROM vw_prc_disbursement_payment

    WHERE EligibleForDiagnosticAllocation = 1
),
allocated AS (
    SELECT
        PurchaseInvoiceID,

        COUNT(*) AS EligiblePaymentCount,

        SUM(AmountMinor)
            AS AllocatedPaymentMinor,

        MIN(
            CASE
                WHEN CumulativePaymentMinor >=
                     InvoiceAmountMinor
                THEN PaymentDate
            END
        ) AS SettlementDate

    FROM eligible_payments

    GROUP BY PurchaseInvoiceID
),
base AS (
    SELECT
        i.PurchaseInvoiceID,
        i.SupplierID,
        i.InvoiceDate,
        i.DueDate,
        i.RecordedStatus,

        i.GrandTotalMinor AS InvoiceAmountMinor,

        COALESCE(a.EligiblePaymentCount, 0)
            AS EligiblePaymentCount,

        COALESCE(a.AllocatedPaymentMinor, 0)
            AS AllocatedPaymentMinor,

        i.GrandTotalMinor -
            COALESCE(a.AllocatedPaymentMinor, 0)
            AS SignedBalanceMinor,

        a.SettlementDate,

        '{REPORTING_CUTOFF}' AS ReportingCutoff

    FROM vw_prc_invoice_header i

    LEFT JOIN allocated a
        ON a.PurchaseInvoiceID = i.PurchaseInvoiceID
),
balances AS (
    SELECT
        *,

        MAX(SignedBalanceMinor, 0)
            AS OutstandingBalanceMinor,

        MAX(-SignedBalanceMinor, 0)
            AS ExcessPaymentMinor,

        CASE
            WHEN SignedBalanceMinor > 0
            THEN MAX(
                CAST(
                    julianday(ReportingCutoff)
                    - julianday(DueDate)
                    AS INTEGER
                ),
                0
            )
            ELSE 0
        END AS OverdueDays

    FROM base
)
SELECT
    *,

    CASE
        WHEN OutstandingBalanceMinor = 0
            THEN 'Settled'

        WHEN DueDate IS NULL
            THEN 'Unknown due date'

        WHEN OverdueDays = 0
            THEN 'Not overdue'

        WHEN OverdueDays <= 30
            THEN '1-30'

        WHEN OverdueDays <= 60
            THEN '31-60'

        WHEN OverdueDays <= 90
            THEN '61-90'

        ELSE 'Over 90'

    END AS AgeingBucket,

    CASE
        WHEN SignedBalanceMinor < 0
            THEN 'Overpaid'

        WHEN SignedBalanceMinor = 0
            THEN 'Paid'

        WHEN AllocatedPaymentMinor > 0
            THEN 'Partially Paid'

        ELSE 'Unpaid'

    END AS CalculatedStatus,

    CASE
        WHEN SettlementDate IS NULL THEN NULL
        WHEN SettlementDate <= DueDate THEN 1
        ELSE 0
    END AS OnTimeSettlement,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM balances
"""


# ------------------------------------------------------------
# VIEW 16: Payables ageing
# ------------------------------------------------------------

VIEWS["vw_prc_payables_ageing"] = """
SELECT
    ReportingCutoff,
    AgeingBucket,
    COUNT(*) AS InvoiceCount,

    SUM(InvoiceAmountMinor)
        AS InvoiceAmountMinor,

    SUM(AllocatedPaymentMinor)
        AS AllocatedPaymentMinor,

    SUM(OutstandingBalanceMinor)
        AS OutstandingBalanceMinor,

    SUM(ExcessPaymentMinor)
        AS ExcessPaymentMinor,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM vw_prc_invoice_balance

GROUP BY
    ReportingCutoff,
    AgeingBucket
"""


# ------------------------------------------------------------
# VIEW 17: Supplier performance
# ------------------------------------------------------------

VIEWS["vw_prc_supplier_performance"] = """
WITH orders AS (
    SELECT
        SupplierID,
        COUNT(*) AS PurchaseOrderCount,
        SUM(OrderTotalMinor)
            AS RecordedCommitmentsMinor

    FROM vw_prc_order_header

    GROUP BY SupplierID
),
delivery AS (
    SELECT
        SupplierID,

        SUM(AllLinesCompleted)
            AS CompletedOrders,

        SUM(
            CASE WHEN OnTimeDelivery = 1
            THEN 1 ELSE 0 END
        ) AS OnTimeCompletedOrders

    FROM vw_prc_delivery_performance

    GROUP BY SupplierID
),
invoices AS (
    SELECT
        SupplierID,
        COUNT(*) AS InvoiceCount,

        SUM(GrandTotalMinor)
            AS RecordedInvoiceValueMinor

    FROM vw_prc_invoice_header

    GROUP BY SupplierID
),
balances AS (
    SELECT
        SupplierID,

        SUM(OutstandingBalanceMinor)
            AS OutstandingBalanceMinor,

        SUM(ExcessPaymentMinor)
            AS ExcessPaymentMinor,

        SUM(
            CASE WHEN SettlementDate IS NOT NULL
            THEN 1 ELSE 0 END
        ) AS SettledInvoices,

        SUM(
            CASE WHEN OnTimeSettlement = 1
            THEN 1 ELSE 0 END
        ) AS OnTimeSettledInvoices

    FROM vw_prc_invoice_balance

    GROUP BY SupplierID
),
payments AS (
    SELECT
        SupplierID,
        COUNT(*) AS PaymentCount,

        SUM(AmountMinor)
            AS RecordedPaymentValueMinor

    FROM vw_prc_disbursement_payment

    GROUP BY SupplierID
)
SELECT
    s.SupplierID,
    s.SupplierName,
    s.SupplierCategory,
    s.SupplierRiskRating,
    s.IsApproved,
    s.DefaultCurrency,
    s.PaymentTerms,

    COALESCE(o.PurchaseOrderCount, 0)
        AS PurchaseOrderCount,

    COALESCE(o.RecordedCommitmentsMinor, 0)
        AS RecordedCommitmentsMinor,

    100.0 *
        COALESCE(o.RecordedCommitmentsMinor, 0)
        / NULLIF(
            (
                SELECT SUM(RecordedCommitmentsMinor)
                FROM orders
            ),
            0
        ) AS CommitmentSharePct,

    COALESCE(d.CompletedOrders, 0)
        AS CompletedOrders,

    COALESCE(d.OnTimeCompletedOrders, 0)
        AS OnTimeCompletedOrders,

    100.0 *
        d.OnTimeCompletedOrders
        / NULLIF(d.CompletedOrders, 0)
        AS DiagnosticOnTimeDeliveryPct,

    COALESCE(i.InvoiceCount, 0)
        AS InvoiceCount,

    COALESCE(i.RecordedInvoiceValueMinor, 0)
        AS RecordedInvoiceValueMinor,

    COALESCE(p.PaymentCount, 0)
        AS PaymentCount,

    COALESCE(p.RecordedPaymentValueMinor, 0)
        AS RecordedPaymentValueMinor,

    COALESCE(b.OutstandingBalanceMinor, 0)
        AS OutstandingBalanceMinor,

    COALESCE(b.ExcessPaymentMinor, 0)
        AS ExcessPaymentMinor,

    COALESCE(b.SettledInvoices, 0)
        AS SettledInvoices,

    COALESCE(b.OnTimeSettledInvoices, 0)
        AS OnTimeSettledInvoices,

    100.0 *
        b.OnTimeSettledInvoices
        / NULLIF(b.SettledInvoices, 0)
        AS DiagnosticOnTimeSettlementPct,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM vw_prc_supplier s

LEFT JOIN orders o
    ON o.SupplierID = s.SupplierID

LEFT JOIN delivery d
    ON d.SupplierID = s.SupplierID

LEFT JOIN invoices i
    ON i.SupplierID = s.SupplierID

LEFT JOIN balances b
    ON b.SupplierID = s.SupplierID

LEFT JOIN payments p
    ON p.SupplierID = s.SupplierID
"""


# ------------------------------------------------------------
# VIEW 18: Monthly purchase order performance
# ------------------------------------------------------------

VIEWS["vw_prc_monthly_order_performance"] = """
SELECT
    CalendarYear,
    CalendarMonth,

    COUNT(*) AS PurchaseOrderCount,

    COUNT(DISTINCT SupplierID)
        AS ActiveSupplierCount,

    SUM(OrderTotalMinor)
        AS RecordedCommitmentsMinor,

    AVG(OrderTotalMinor)
        AS AverageOrderValueMinor,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM vw_prc_order_header

GROUP BY
    CalendarYear,
    CalendarMonth
"""


# ------------------------------------------------------------
# VIEW 19: Monthly invoice performance
# ------------------------------------------------------------

VIEWS["vw_prc_monthly_invoice_performance"] = """
SELECT
    CalendarYear,
    CalendarMonth,

    COUNT(*) AS InvoiceCount,

    SUM(SubTotalMinor) AS SubTotalMinor,
    SUM(TaxAmountMinor) AS TaxAmountMinor,
    SUM(GrandTotalMinor) AS GrandTotalMinor,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM vw_prc_invoice_header

GROUP BY
    CalendarYear,
    CalendarMonth
"""


# ------------------------------------------------------------
# VIEW 20: Monthly payment performance
# ------------------------------------------------------------

VIEWS["vw_prc_monthly_payment_performance"] = """
SELECT
    CalendarYear,
    CalendarMonth,

    COUNT(*) AS PaymentCount,

    SUM(AmountMinor)
        AS RecordedPaymentValueMinor,

    SUM(
        CASE
            WHEN EligibleForDiagnosticAllocation = 1
            THEN AmountMinor
            ELSE 0
        END
    ) AS EligiblePaymentValueMinor,

    'Unconfirmed' AS ReportingCurrency,
    0 AS BusinessApproved

FROM vw_prc_disbursement_payment

GROUP BY
    CalendarYear,
    CalendarMonth
"""


# ============================================================
# 4. MONETARY AND QUANTITY VALIDATION CONTRACTS
# ============================================================

MONETARY_FIELDS = [
    (
        "PurchaseRequisition",
        "RequisitionID",
        "EstimatedUnitCost",
        "vw_prc_requisition",
        "EstimatedUnitCostMinor"
    ),
    (
        "PurchaseOrder",
        "PurchaseOrderID",
        "OrderTotal",
        "vw_prc_order_header",
        "OrderTotalMinor"
    ),
    (
        "PurchaseOrderLine",
        "POLineID",
        "UnitCost",
        "vw_prc_order_line",
        "UnitCostMinor"
    ),
    (
        "PurchaseOrderLine",
        "POLineID",
        "LineTotal",
        "vw_prc_order_line",
        "LineTotalMinor"
    ),
    (
        "GoodsReceiptLine",
        "GoodsReceiptLineID",
        "ExtendedStandardCost",
        "vw_prc_receipt_line",
        "ExtendedStandardCostMinor"
    ),
    (
        "PurchaseInvoice",
        "PurchaseInvoiceID",
        "SubTotal",
        "vw_prc_invoice_header",
        "SubTotalMinor"
    ),
    (
        "PurchaseInvoice",
        "PurchaseInvoiceID",
        "TaxAmount",
        "vw_prc_invoice_header",
        "TaxAmountMinor"
    ),
    (
        "PurchaseInvoice",
        "PurchaseInvoiceID",
        "GrandTotal",
        "vw_prc_invoice_header",
        "GrandTotalMinor"
    ),
    (
        "PurchaseInvoiceLine",
        "PILineID",
        "UnitCost",
        "vw_prc_invoice_line",
        "UnitCostMinor"
    ),
    (
        "PurchaseInvoiceLine",
        "PILineID",
        "LineTotal",
        "vw_prc_invoice_line",
        "LineTotalMinor"
    ),
    (
        "DisbursementPayment",
        "DisbursementID",
        "Amount",
        "vw_prc_disbursement_payment",
        "AmountMinor"
    )
]

QUANTITY_FIELDS = [
    ("PurchaseRequisition", "Quantity"),
    ("PurchaseOrderLine", "Quantity"),
    ("GoodsReceiptLine", "QuantityReceived"),
    ("PurchaseInvoiceLine", "Quantity")
]


# ============================================================
# 5. MAIN IMPLEMENTATION
# ============================================================

try:

    section("PROCUREMENT SQL VIEW IMPLEMENTATION")

    log(f"Run ID: {RUN_ID}")

    database_paths = {
        "Production": PRODUCTION,
        "Procurement Development": DEVELOPMENT,
        "Finance Development": FINANCE_DEV,
        "Sales Development": SALES_DEV
    }

    # --------------------------------------------------------
    # 5.1 Safety checks
    # --------------------------------------------------------

    section("PREFLIGHT SAFETY CHECKS")

    for label, path in database_paths.items():

        require(
            f"{label}: database exists",
            path.is_file()
        )

        require(
            f"{label}: no SQLite sidecar files",
            not sidecars(path)
        )

        INITIAL_HASHES[label] = sha256(path)

    require(
        "Production matches certified checksum",
        INITIAL_HASHES["Production"]
        == EXPECTED_HASH
    )

    require(
        "Development matches certified baseline",
        INITIAL_HASHES["Procurement Development"]
        == EXPECTED_HASH
    )

    require(
        "Database paths are distinct",
        len({
            str(p.resolve()).lower()

            for p in database_paths.values()
        }) == 4
    )

    require(
        "Canonical report destinations unused",
        not any(
            (VALIDATION / name).exists()

            for name in REPORT_NAMES
        )
    )

    require(
        "SQL output directory is empty or absent",
        not VIEW_DIRECTORY.exists()
        or not any(VIEW_DIRECTORY.iterdir())
    )

    require(
        "Sufficient disk space",
        shutil.disk_usage(DATABASE).free
        >= DEVELOPMENT.stat().st_size * 3
        + 100 * 1024 * 1024
    )

    # --------------------------------------------------------
    # 5.2 Previous certification
    # --------------------------------------------------------

    section("SCRIPT 26A CERTIFICATION")

    previous = json.loads(
        CERTIFICATE.read_text(
            encoding="utf-8-sig"
        )
    )

    previous_run = previous["Run_ID"]

    require(
        "Previous stage correct",
        previous["Stage"] == "4.7.4.3.2A"
    )

    require(
        "Previous technical validation passed",
        previous["Technical_Validation_Passed"]
        is True
    )

    require(
        "Previous stage completed",
        previous[
            "Stage_4_7_4_3_2A_Technically_Completed"
        ] is True
    )

    require(
        "Ready for SQL development",
        previous[
            "Ready_For_Procurement_SQL_View_Development"
        ] is True
    )

    require(
        "Previous failed controls equal zero",
        previous["Validation_Controls_Failed"] == 0
    )

    require(
        "Previous critical exceptions equal zero",
        previous["Critical_Exceptions"] == 0
    )

    require(
        "Previous development checksum matches",
        previous["Procurement_Development_SHA256"]
        == INITIAL_HASHES["Procurement Development"]
    )

    require(
        "Previous production checksum matches",
        previous["Production_SHA256_After"]
        == INITIAL_HASHES["Production"]
    )

    previous_certificate_hash = sha256(
        CERTIFICATE
    )

    evidence_register = {
        **previous["Previous_Evidence_SHA256"],
        **previous["Validation_Report_SHA256"]
    }

    for filename, expected in sorted(
        evidence_register.items()
    ):

        path = VALIDATION / Path(filename).name

        actual = sha256(path)

        require(
            f"Previous evidence: {filename}",
            actual == expected.upper()
        )

        EVIDENCE.append({
            "Run_ID": RUN_ID,
            "Previous_Run_ID": previous_run,
            "Evidence_File": filename,
            "Expected_SHA256": expected,
            "Actual_SHA256": actual,
            "Status": "PASS"
        })

    save_csv(
        REPORT_NAMES[0],
        EVIDENCE
    )

    # --------------------------------------------------------
    # 5.3 Certified view specifications
    # --------------------------------------------------------

    section("VIEW SPECIFICATION VALIDATION")

    specifications = sorted(
        read_csv(SPECIFICATIONS),
        key=lambda row: int(
            row["Creation_Order"]
        )
    )

    dependencies = read_csv(
        DEPENDENCIES
    )

    require(
        "Twenty view specifications available",
        len(specifications) == 20
    )

    require(
        "Forty dependencies available",
        len(dependencies) == 40
    )

    require(
        "SQL definitions match certified view names",
        set(VIEWS) == {
            row["View_Name"]

            for row in specifications
        }
    )

    require(
        "View creation order matches specification",
        list(VIEWS) == [
            row["View_Name"]

            for row in specifications
        ]
    )

    require(
        "No procurement business approval implied",
        all(
            row["Business_Approved"]
            .strip().lower() == "false"

            for row in specifications
        )
    )

    # --------------------------------------------------------
    # 5.4 Preserve development database
    # --------------------------------------------------------

    section("DEVELOPMENT BACKUP")

    copy_exclusive(
        DEVELOPMENT,
        BACKUP
    )

    require(
        "Development backup checksum matches",
        sha256(BACKUP)
        == INITIAL_HASHES["Procurement Development"]
    )

    copy_exclusive(
        BACKUP,
        CANDIDATE
    )

    require(
        "Candidate checksum matches baseline",
        sha256(CANDIDATE)
        == INITIAL_HASHES["Procurement Development"]
    )

    # --------------------------------------------------------
    # 5.5 Baseline inventory
    # --------------------------------------------------------

    section("BASELINE DATABASE VALIDATION")

    connection = sqlite3.connect(
        CANDIDATE.resolve().as_uri() + "?mode=rw",
        uri=True,
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    connection.execute(
        "PRAGMA journal_mode = DELETE"
    )

    integrity(
        connection,
        "Candidate baseline"
    )

    original_tables = table_inventory(
        connection
    )

    original_views = view_inventory(
        connection
    )

    original_nonview_schema = query(
        connection,
        """
        SELECT type, name, tbl_name, sql
        FROM sqlite_master
        WHERE type <> 'view'
        ORDER BY type, name
        """
    )

    business_tables = [
        table

        for table in original_tables

        if not table.startswith("audit_")
    ]

    require(
        "85 enterprise tables present",
        len(original_tables) == 85
    )

    require(
        "82 business tables present",
        len(business_tables) == 82
    )

    require(
        "28 existing views present",
        len(original_views) == 28
    )

    require(
        "Existing view names match certificate",
        set(original_views)
        == set(previous["Expected_Existing_Views"])
    )

    original_counts = {}

    for table in original_tables:

        original_counts[table] = scalar(
            connection,
            f"SELECT COUNT(*) FROM {qi(table)}"
        )

    require(
        "Enterprise record count reconciles",
        sum(
            original_counts[table]

            for table in business_tables
        ) == 2270230
    )

    # --------------------------------------------------------
    # 5.6 Validate quantity scaling
    # --------------------------------------------------------

    section("QUANTITY PRECISION VALIDATION")

    quantity_values = 0

    for table, column in QUANTITY_FIELDS:

        values = connection.execute(
            f"""
            SELECT {qi(column)}
            FROM {qi(table)}
            WHERE {qi(column)} IS NOT NULL
            """
        )

        count = 0
        invalid = 0

        for row in values:

            value = Decimal(str(row[0]))

            if (
                not value.is_finite()
                or value * 100
                != (value * 100).to_integral_value()
            ):

                invalid += 1

            count += 1

        require(
            f"{table}.{column}: two-decimal scaling",
            invalid == 0,
            f"Values={count}; Invalid={invalid}"
        )

        quantity_values += count

    METRICS["Quantity_Values_Validated"] = (
        quantity_values
    )

    # --------------------------------------------------------
    # 5.7 Create all SQL views
    # --------------------------------------------------------

    section("CREATE PROCUREMENT SQL VIEWS")

    connection.execute(
        "BEGIN IMMEDIATE"
    )

    available_sources = set(
        original_tables
    ) | set(original_views)

    all_sql = []

    for row in specifications:

        name = row["View_Name"]

        required_sources = {
            item.strip()

            for item in row["Dependencies"].split("|")
        }

        require(
            f"{name}: dependencies available",
            required_sources <= available_sources
        )

        require(
            f"{name}: name unused",
            name not in available_sources
        )

        sql = (
            f"CREATE VIEW {qi(name)} AS\n"
            + VIEWS[name].strip()
            + ";\n"
        )

        connection.execute(sql)

        # Force SQLite to resolve the view columns.

        columns = query(
            connection,
            f"PRAGMA table_info({qi(name)})"
        )

        require(
            f"{name}: columns resolved",
            bool(columns)
        )

        available_sources.add(name)

        filename = (
            f"{int(row['Creation_Order']):02d}_"
            f"{name}.sql"
        )

        (SQL_ARCHIVE / filename).write_text(
            sql,
            encoding="utf-8"
        )

        all_sql.append(sql)

        log(f"CREATED: {name}")

    connection.commit()

    (SQL_ARCHIVE / "00_create_procurement_views.sql").write_text(
        "BEGIN TRANSACTION;\n\n"
        + "\n\n".join(all_sql)
        + "\nCOMMIT;\n",
        encoding="utf-8"
    )

    # --------------------------------------------------------
    # 5.8 View grain validation
    # --------------------------------------------------------

    section("VIEW GRAIN AND PRIMARY KEY VALIDATION")

    for row in specifications:

        name = row["View_Name"]

        keys = [
            key.strip()

            for key in row[
                "Proposed_Primary_Key"
            ].split("|")
        ]

        count = scalar(
            connection,
            f"SELECT COUNT(*) FROM {qi(name)}"
        )

        expected_text = row[
            "Expected_Records"
        ].strip()

        expected_count = (
            int(expected_text)
            if expected_text
            else None
        )

        if expected_count is not None:

            require(
                f"{name}: expected record count",
                count == expected_count,
                count
            )

        else:

            require(
                f"{name}: nonempty aggregate",
                count > 0
            )

        columns = query(
            connection,
            f"PRAGMA table_info({qi(name)})"
        )

        column_names = {
            column["name"]

            for column in columns
        }

        require(
            f"{name}: analytical keys available",
            set(keys) <= column_names
        )

        key_sql = ", ".join(
            qi(key) for key in keys
        )

        null_condition = " OR ".join(
            f"{qi(key)} IS NULL OR "
            f"TRIM(CAST({qi(key)} AS TEXT)) = ''"

            for key in keys
        )

        missing_keys = scalar(
            connection,
            f"""
            SELECT COUNT(*)
            FROM {qi(name)}
            WHERE {null_condition}
            """
        )

        duplicate_groups = scalar(
            connection,
            f"""
            SELECT COUNT(*)
            FROM (
                SELECT {key_sql}
                FROM {qi(name)}
                GROUP BY {key_sql}
                HAVING COUNT(*) > 1
            )
            """
        )

        require(
            f"{name}: no missing analytical keys",
            missing_keys == 0
        )

        require(
            f"{name}: no duplicate analytical keys",
            duplicate_groups == 0
        )

        require(
            f"{name}: business approval remains false",
            scalar(
                connection,
                f"""
                SELECT COUNT(*)
                FROM {qi(name)}
                WHERE BusinessApproved IS NULL
                   OR BusinessApproved <> 0
                """
            ) == 0
        )

        VIEW_REPORT.append({
            "Run_ID": RUN_ID,
            "Creation_Order": row["Creation_Order"],
            "View_Name": name,
            "Analytical_Grain": row["Analytical_Grain"],
            "Analytical_Key": "|".join(keys),
            "Expected_Records": expected_count,
            "Actual_Records": count,
            "Column_Count": len(columns),
            "Missing_Keys": missing_keys,
            "Duplicate_Key_Groups": duplicate_groups,
            "Development_View_Created": True,
            "Production_View_Created": False,
            "Business_Approved": False,
            "Status": "PASS"
        })

    save_csv(
        REPORT_NAMES[1],
        VIEW_REPORT
    )

    # --------------------------------------------------------
    # 5.9 Monetary precision validation
    # --------------------------------------------------------

    section("MONETARY PRECISION VALIDATION")

    monetary_values = 0

    for table, key, field, view, minor_field in (
        MONETARY_FIELDS
    ):

        records = connection.execute(
            f"""
            SELECT
                t.{qi(field)} AS SourceValue,
                v.{qi(minor_field)} AS ViewValue

            FROM {qi(table)} t

            LEFT JOIN {qi(view)} v
                ON t.{qi(key)} = v.{qi(key)}
            """
        )

        count = 0
        populated = 0
        mismatches = 0

        expected_sum = 0
        actual_sum = 0

        for record in records:

            expected = minor(
                record["SourceValue"]
            )

            actual = record["ViewValue"]

            if expected != actual:

                mismatches += 1

            if expected is not None:

                populated += 1
                expected_sum += expected

            if actual is not None:

                actual_sum += actual

                if not isinstance(actual, int):

                    mismatches += 1

            count += 1

        require(
            f"{table}.{field}: source row coverage",
            count == original_counts[table]
        )

        require(
            f"{table}.{field}: exact minor-unit values",
            mismatches == 0
        )

        reconcile(
            f"{table}.{field}: aggregate precision",
            expected_sum,
            actual_sum
        )

        monetary_values += populated

        PRECISION_REPORT.append({
            "Run_ID": RUN_ID,
            "Source_Table": table,
            "Source_Column": field,
            "Analytical_View": view,
            "Minor_Unit_Column": minor_field,
            "Records_Compared": count,
            "Populated_Values": populated,
            "Mismatches": mismatches,
            "Expected_Minor_Unit_Sum": expected_sum,
            "Actual_Minor_Unit_Sum": actual_sum,
            "Status": "PASS"
        })

    require(
        "Eleven monetary fields validated",
        len(PRECISION_REPORT) == 11
    )

    require(
        "Monetary value count matches preimplementation",
        monetary_values == 365512,
        monetary_values
    )

    save_csv(
        REPORT_NAMES[2],
        PRECISION_REPORT
    )

    # --------------------------------------------------------
    # 5.10 Transaction and aggregate reconciliation
    # --------------------------------------------------------

    section("PROCUREMENT MEASURE RECONCILIATION")

    # Recorded commitments.

    commitments = scalar(
        connection,
        """
        SELECT SUM(OrderTotalMinor)
        FROM vw_prc_order_header
        """
    )

    reconcile(
        "Recorded purchase commitments",
        5395414552,
        commitments
    )

    reconcile(
        "Purchase order line totals",
        commitments,
        scalar(
            connection,
            """
            SELECT SUM(LineTotalMinor)
            FROM vw_prc_order_line
            """
        )
    )

    reconcile(
        "Recorded receipt standard cost",
        5333688022,
        scalar(
            connection,
            """
            SELECT SUM(ExtendedStandardCostMinor)
            FROM vw_prc_receipt_line
            """
        )
    )

    # Invoice totals.

    invoice_subtotal = scalar(
        connection,
        """
        SELECT SUM(SubTotalMinor)
        FROM vw_prc_invoice_header
        """
    )

    invoice_tax = scalar(
        connection,
        """
        SELECT SUM(TaxAmountMinor)
        FROM vw_prc_invoice_header
        """
    )

    invoice_total = scalar(
        connection,
        """
        SELECT SUM(GrandTotalMinor)
        FROM vw_prc_invoice_header
        """
    )

    reconcile(
        "Invoice subtotal",
        5630472449,
        invoice_subtotal
    )

    reconcile(
        "Invoice tax",
        15658838,
        invoice_tax
    )

    reconcile(
        "Invoice grand total",
        5646131287,
        invoice_total
    )

    reconcile(
        "Invoice subtotal plus tax",
        invoice_total,
        invoice_subtotal + invoice_tax
    )

    reconcile(
        "Invoice line total",
        invoice_subtotal,
        scalar(
            connection,
            """
            SELECT SUM(LineTotalMinor)
            FROM vw_prc_invoice_line
            """
        )
    )

    # Payments.

    recorded_payments = scalar(
        connection,
        """
        SELECT SUM(AmountMinor)
        FROM vw_prc_disbursement_payment
        """
    )

    reconcile(
        "Recorded payment total",
        5195154450,
        recorded_payments
    )

    allocated_payments = scalar(
        connection,
        """
        SELECT SUM(AllocatedPaymentMinor)
        FROM vw_prc_invoice_balance
        """
    )

    eligible_payments = scalar(
        connection,
        """
        SELECT COALESCE(SUM(AmountMinor), 0)
        FROM vw_prc_disbursement_payment
        WHERE EligibleForDiagnosticAllocation = 1
        """
    )

    reconcile(
        "Eligible payment allocation",
        eligible_payments,
        allocated_payments
    )

    outstanding_balance = scalar(
        connection,
        """
        SELECT SUM(OutstandingBalanceMinor)
        FROM vw_prc_invoice_balance
        """
    )

    excess_payment = scalar(
        connection,
        """
        SELECT SUM(ExcessPaymentMinor)
        FROM vw_prc_invoice_balance
        """
    )

    reconcile(
        "Signed invoice balance",
        invoice_total - allocated_payments,
        outstanding_balance - excess_payment
    )

    reconcile(
        "Invoice-level balance equation",
        0,
        scalar(
            connection,
            """
            SELECT COUNT(*)
            FROM vw_prc_invoice_balance
            WHERE InvoiceAmountMinor
                - AllocatedPaymentMinor
                <> OutstandingBalanceMinor
                   - ExcessPaymentMinor
            """
        )
    )

    reconcile(
        "Ageing outstanding balance",
        outstanding_balance,
        scalar(
            connection,
            """
            SELECT SUM(OutstandingBalanceMinor)
            FROM vw_prc_payables_ageing
            """
        )
    )

    reconcile(
        "Ageing invoice coverage",
        original_counts["PurchaseInvoice"],
        scalar(
            connection,
            """
            SELECT SUM(InvoiceCount)
            FROM vw_prc_payables_ageing
            """
        )
    )

    # Supplier aggregates.

    reconcile(
        "Supplier purchase order count",
        original_counts["PurchaseOrder"],
        scalar(
            connection,
            """
            SELECT SUM(PurchaseOrderCount)
            FROM vw_prc_supplier_performance
            """
        )
    )

    reconcile(
        "Supplier commitments",
        commitments,
        scalar(
            connection,
            """
            SELECT SUM(RecordedCommitmentsMinor)
            FROM vw_prc_supplier_performance
            """
        )
    )

    reconcile(
        "Supplier invoice value",
        invoice_total,
        scalar(
            connection,
            """
            SELECT SUM(RecordedInvoiceValueMinor)
            FROM vw_prc_supplier_performance
            """
        )
    )

    reconcile(
        "Supplier recorded payments",
        recorded_payments,
        scalar(
            connection,
            """
            SELECT SUM(RecordedPaymentValueMinor)
            FROM vw_prc_supplier_performance
            """
        )
    )

    reconcile(
        "Supplier outstanding balance",
        outstanding_balance,
        scalar(
            connection,
            """
            SELECT SUM(OutstandingBalanceMinor)
            FROM vw_prc_supplier_performance
            """
        )
    )

    # Monthly reporting aggregates.

    reconcile(
        "Monthly purchase order coverage",
        original_counts["PurchaseOrder"],
        scalar(
            connection,
            """
            SELECT SUM(PurchaseOrderCount)
            FROM vw_prc_monthly_order_performance
            """
        )
    )

    reconcile(
        "Monthly purchase commitments",
        commitments,
        scalar(
            connection,
            """
            SELECT SUM(RecordedCommitmentsMinor)
            FROM vw_prc_monthly_order_performance
            """
        )
    )

    reconcile(
        "Monthly invoice coverage",
        original_counts["PurchaseInvoice"],
        scalar(
            connection,
            """
            SELECT SUM(InvoiceCount)
            FROM vw_prc_monthly_invoice_performance
            """
        )
    )

    reconcile(
        "Monthly invoice value",
        invoice_total,
        scalar(
            connection,
            """
            SELECT SUM(GrandTotalMinor)
            FROM vw_prc_monthly_invoice_performance
            """
        )
    )

    reconcile(
        "Monthly payment coverage",
        original_counts["DisbursementPayment"],
        scalar(
            connection,
            """
            SELECT SUM(PaymentCount)
            FROM vw_prc_monthly_payment_performance
            """
        )
    )

    reconcile(
        "Monthly payment value",
        recorded_payments,
        scalar(
            connection,
            """
            SELECT SUM(RecordedPaymentValueMinor)
            FROM vw_prc_monthly_payment_performance
            """
        )
    )

    # --------------------------------------------------------
    # 5.11 Independent price variance calculation
    # --------------------------------------------------------

    section("PURCHASE PRICE VARIANCE PRECISION")

    variance_records = connection.execute(
        """
        SELECT
            v.PILineID,
            v.ComparablePrice,
            v.PurchasePriceVarianceMinor,

            i.Quantity,
            i.UnitCost AS InvoiceUnitCost,
            o.UnitCost AS OrderUnitCost

        FROM vw_prc_purchase_price_variance v

        JOIN PurchaseInvoiceLine i
            ON i.PILineID = v.PILineID

        LEFT JOIN PurchaseOrderLine o
            ON o.POLineID = i.POLineID
        """
    )

    variance_count = 0
    variance_mismatches = 0
    variance_expected_total = 0

    for record in variance_records:

        expected = None

        if record["ComparablePrice"] == 1:

            expected = minor(
                (
                    Decimal(
                        str(record["InvoiceUnitCost"])
                    )
                    -
                    Decimal(
                        str(record["OrderUnitCost"])
                    )
                )
                *
                Decimal(
                    str(record["Quantity"])
                )
            )

            variance_expected_total += expected

        if (
            expected
            != record["PurchasePriceVarianceMinor"]
        ):

            variance_mismatches += 1

        variance_count += 1

    reconcile(
        "Price variance line coverage",
        original_counts["PurchaseInvoiceLine"],
        variance_count
    )

    reconcile(
        "Price variance Decimal mismatches",
        0,
        variance_mismatches
    )

    variance_total = scalar(
        connection,
        """
        SELECT SUM(PurchasePriceVarianceMinor)
        FROM vw_prc_purchase_price_variance
        """
    )

    reconcile(
        "Exact purchase price variance",
        variance_expected_total,
        variance_total
    )

    # Previously reported preimplementation benchmark.

    reconcile(
        "Price variance preimplementation benchmark",
        25657720,
        variance_total
    )

    # --------------------------------------------------------
    # 5.12 Operational diagnostic metrics
    # --------------------------------------------------------

    section("OPERATIONAL DIAGNOSTIC METRICS")

    completed_orders = scalar(
        connection,
        """
        SELECT SUM(AllLinesCompleted)
        FROM vw_prc_delivery_performance
        """
    )

    ontime_orders = scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM vw_prc_delivery_performance
        WHERE OnTimeDelivery = 1
        """
    )

    fully_received_lines = scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM vw_prc_order_fulfilment
        WHERE FulfilmentClassification IN (
            'Fully received',
            'Overreceived'
        )
        """
    )

    structural_matches = scalar(
        connection,
        """
        SELECT SUM(StructuralMatch)
        FROM vw_prc_three_way_matching
        """
    )

    settled_invoices = scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM vw_prc_invoice_balance
        WHERE SettlementDate IS NOT NULL
        """
    )

    ontime_settlements = scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM vw_prc_invoice_balance
        WHERE OnTimeSettlement = 1
        """
    )

    overdue_balance = scalar(
        connection,
        """
        SELECT COALESCE(
            SUM(OutstandingBalanceMinor),
            0
        )
        FROM vw_prc_invoice_balance
        WHERE OverdueDays > 0
        """
    )

    average_conversion_days = scalar(
        connection,
        """
        SELECT AVG(ConversionDays)
        FROM vw_prc_requisition_conversion
        """
    )

    def percentage(numerator, denominator):

        if not denominator:

            return None

        return round(
            100 * numerator / denominator,
            6
        )

    METRICS.update({
        "Monetary_Fields_Validated": 11,

        "Monetary_Values_Validated":
            monetary_values,

        "Recorded_Purchase_Commitments":
            str(Decimal(commitments) / 100),

        "Recorded_Invoice_Value":
            str(Decimal(invoice_total) / 100),

        "Recorded_Payment_Value":
            str(Decimal(recorded_payments) / 100),

        "Allocated_Payments":
            str(Decimal(allocated_payments) / 100),

        "Outstanding_Invoice_Balance":
            str(Decimal(outstanding_balance) / 100),

        "Overdue_Invoice_Balance":
            str(Decimal(overdue_balance) / 100),

        "Excess_Payments":
            str(Decimal(excess_payment) / 100),

        "Purchase_Price_Variance":
            str(Decimal(variance_total) / 100),

        "Completed_Orders":
            completed_orders,

        "On_Time_Completed_Orders":
            ontime_orders,

        "On_Time_Delivery_Pct":
            percentage(
                ontime_orders,
                completed_orders
            ),

        "Fully_Or_Overreceived_Order_Lines":
            fully_received_lines,

        "Order_Line_Fulfilment_Pct":
            percentage(
                fully_received_lines,
                original_counts["PurchaseOrderLine"]
            ),

        "Structural_Matching_Pct":
            percentage(
                structural_matches,
                original_counts["PurchaseInvoiceLine"]
            ),

        "On_Time_Settlement_Pct":
            percentage(
                ontime_settlements,
                settled_invoices
            ),

        "Average_Requisition_Conversion_Days":
            average_conversion_days,

        "Reporting_Cutoff":
            REPORTING_CUTOFF
    })

    save_csv(
        REPORT_NAMES[3],
        RECONCILIATION_REPORT
    )

    # --------------------------------------------------------
    # 5.13 Enterprise database preservation
    # --------------------------------------------------------

    section("ENTERPRISE DATABASE PRESERVATION")

    final_tables = table_inventory(
        connection
    )

    final_views = view_inventory(
        connection
    )

    require(
        "Source table definitions preserved",
        final_tables == original_tables
    )

    require(
        "Non-view schema preserved",
        query(
            connection,
            """
            SELECT type, name, tbl_name, sql
            FROM sqlite_master
            WHERE type <> 'view'
            ORDER BY type, name
            """
        ) == original_nonview_schema
    )

    for table, expected_count in (
        original_counts.items()
    ):

        require(
            f"{table}: source records preserved",
            scalar(
                connection,
                f"SELECT COUNT(*) FROM {qi(table)}"
            ) == expected_count
        )

    for name, definition in original_views.items():

        require(
            f"{name}: existing definition preserved",
            final_views.get(name) == definition
        )

        expected_count = previous[
            "Expected_Existing_Views"
        ][name]

        require(
            f"{name}: existing view count preserved",
            scalar(
                connection,
                f"SELECT COUNT(*) FROM {qi(name)}"
            ) == expected_count
        )

    require(
        "48 total analytical views",
        len(final_views) == 48
    )

    require(
        "Exactly 20 procurement views",
        set(final_views) - set(original_views)
        == set(VIEWS)
    )

    require(
        "Enterprise attribute count preserved",
        sum(
            len(
                query(
                    connection,
                    f"PRAGMA table_info({qi(table)})"
                )
            )

            for table in business_tables
        ) == 922
    )

    require(
        "Enterprise primary key count preserved",
        sum(
            any(
                row["pk"] > 0

                for row in query(
                    connection,
                    f"PRAGMA table_info({qi(table)})"
                )
            )

            for table in business_tables
        ) == 82
    )

    require(
        "Enterprise foreign key count preserved",
        sum(
            len({
                row["id"]

                for row in query(
                    connection,
                    f"PRAGMA foreign_key_list({qi(table)})"
                )
            })

            for table in business_tables
        ) == 98
    )

    integrity(
        connection,
        "Completed candidate"
    )

    connection.close()
    connection = None

    require(
        "Candidate has no SQLite sidecar files",
        not sidecars(CANDIDATE)
    )

    candidate_hash = sha256(
        CANDIDATE
    )

    require(
        "Candidate checksum changed after view creation",
        candidate_hash
        != INITIAL_HASHES["Procurement Development"]
    )

    # --------------------------------------------------------
    # 5.14 Governance and review requirements
    # --------------------------------------------------------

    section("BUSINESS GOVERNANCE")

    review(
        "Business approval",
        "All procurement measures remain provisional."
    )

    review(
        "Currency",
        "Enterprise reporting currency is unconfirmed."
    )

    review(
        "Financial integration",
        "Recorded commitments and invoice values are "
        "not approved recognised procurement expenditure."
    )

    review(
        "Quantity aggregation",
        "Cross-item quantity aggregation is not approved."
    )

    review(
        "Three-way matching",
        "Structural matching is not equivalent to "
        "commercial or accounting approval."
    )

    review(
        "Payment allocation",
        "Allocation uses recorded payment dates and "
        "the explicit diagnostic reporting cutoff."
    )

    review(
        "Independent validation",
        "All prior preimplementation benchmarks must "
        "be independently reconciled in Script 26C."
    )

    review(
        "Dependency verification",
        "Declared dependency availability is checked. "
        "Exact SQL dependency lineage requires "
        "independent review."
    )

    review(
        "Receipt-line consistency",
        "Order and item consistency are evaluated in "
        "the fulfilment and three-way matching views."
    )

    review(
        "Data preservation",
        "Source schema and counts are checked here. "
        "Full source-cell reconciliation is reserved "
        "for Script 26C."
    )

    # --------------------------------------------------------
    # 5.15 Publish development database
    # --------------------------------------------------------

    section("CONTROLLED DEVELOPMENT PUBLICATION")

    for label, path in database_paths.items():

        require(
            f"{label}: unchanged before publication",
            sha256(path) == INITIAL_HASHES[label]
        )

        require(
            f"{label}: no sidecars before publication",
            not sidecars(path)
        )

    require(
        "Previous certificate unchanged",
        sha256(CERTIFICATE)
        == previous_certificate_hash
    )

    for filename, expected in (
        evidence_register.items()
    ):

        require(
            f"Previous evidence preserved: {filename}",
            sha256(
                VALIDATION / Path(filename).name
            ) == expected.upper()
        )

    staging_database = (
        DEVELOPMENT.parent /
        f"procurement_publish_{RUN_ID}.db"
    )

    copy_exclusive(
        CANDIDATE,
        staging_database
    )

    require(
        "Staging database checksum verified",
        sha256(staging_database)
        == candidate_hash
    )

    # Only the procurement development database
    # is replaced. Production is never replaced.

    os.replace(
        staging_database,
        DEVELOPMENT
    )

    development_replaced = True

    require(
        "Published development checksum verified",
        sha256(DEVELOPMENT) == candidate_hash
    )

    published_connection = open_read_only(
        DEVELOPMENT
    )

    try:

        integrity(
            published_connection,
            "Published development"
        )

        require(
            "Published development has 48 views",
            len(
                view_inventory(
                    published_connection
                )
            ) == 48
        )

    finally:

        published_connection.close()

    for label, path in database_paths.items():

        actual_hash = sha256(path)

        FINAL_HASHES[label] = actual_hash

        expected_hash = (
            candidate_hash

            if label == "Procurement Development"

            else INITIAL_HASHES[label]
        )

        require(
            f"{label}: final checksum verification",
            actual_hash == expected_hash
        )

        PRESERVATION_REPORT.append({
            "Run_ID": RUN_ID,
            "Database_Role": label,
            "Initial_SHA256": INITIAL_HASHES[label],
            "Final_SHA256": actual_hash,
            "Expected_Final_SHA256": expected_hash,
            "Status": "PASS"
        })

    save_csv(
        REPORT_NAMES[4],
        PRESERVATION_REPORT
    )

    METRICS.update({
        "Business_Tables": 82,
        "Audit_Tables": 3,
        "Business_Records": 2270230,
        "Business_Attributes": 922,
        "Primary_Keys": 82,
        "Foreign_Keys": 98,
        "Finance_Views_Preserved": 8,
        "Sales_Views_Preserved": 20,
        "Procurement_Views_Created": 20,
        "Total_Development_Views": 48,

        "Procurement_View_Records": sum(
            row["Actual_Records"]

            for row in VIEW_REPORT
        ),

        "Reconciliation_Checks": len(
            RECONCILIATION_REPORT
        ),

        "Price_Variance_Records_Compared":
            variance_count,

        "Price_Variance_Mismatches":
            variance_mismatches
    })

    implementation_passed = True


# ============================================================
# 6. EXCEPTION MANAGEMENT
# ============================================================

except Exception as error:

    implementation_passed = False

    EXCEPTIONS.append({
        "Run_ID": RUN_ID,
        "Severity": "Critical",
        "Category": "Implementation",
        "Description": str(error)
    })

    log("IMPLEMENTATION FAILED")
    log(traceback.format_exc())

finally:

    if connection is not None:

        try:

            connection.rollback()

        finally:

            connection.close()


# ============================================================
# 7. REPORT AND CERTIFICATE FUNCTIONS
# ============================================================

def write_final_reports(success):

    save_csv(
        REPORT_NAMES[5],
        CONTROLS,
        [
            "Run_ID",
            "Control",
            "Status",
            "Details"
        ]
    )

    save_csv(
        REPORT_NAMES[6],
        EXCEPTIONS,
        [
            "Run_ID",
            "Severity",
            "Category",
            "Description"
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

    production_unchanged = (
        PRODUCTION.is_file()
        and sha256(PRODUCTION)
        == INITIAL_HASHES.get("Production")
    )

    finance_unchanged = (
        FINANCE_DEV.is_file()
        and sha256(FINANCE_DEV)
        == INITIAL_HASHES.get("Finance Development")
    )

    sales_unchanged = (
        SALES_DEV.is_file()
        and sha256(SALES_DEV)
        == INITIAL_HASHES.get("Sales Development")
    )

    status = (
        "PASSED - PROCUREMENT VIEWS IMPLEMENTED"
        if success
        else "FAILED - REVIEW REQUIRED"
    )

    summary = [
        "=" * 78,
        "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",
        "PROCUREMENT SQL VIEW IMPLEMENTATION",
        "STAGE 4.7.4.3.2B",
        "=" * 78,
        f"Run ID: {RUN_ID}",
        f"Previous Setup Run ID: {previous_run}",
        f"Status: {status}",
        "",
        "DATABASE PRESERVATION",
        "-" * 78,
        f"Production Unchanged: {production_unchanged}",
        f"Finance Development Unchanged: {finance_unchanged}",
        f"Sales Development Unchanged: {sales_unchanged}",
        f"Development Replaced: {development_replaced}",
        f"Candidate SHA256: {candidate_hash}",
        "",
        "IMPLEMENTATION METRICS",
        "-" * 78
    ]

    for name, value in METRICS.items():

        summary.append(
            f"{name.replace('_', ' ')}: {value}"
        )

    summary.extend([
        "",
        "BUSINESS GOVERNANCE",
        "-" * 78,
        "Production Procurement Views Created: 0",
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
        f"Technical Validation Passed: {success}",
        f"Stage 4.7.4.3.2B Technically Completed: {success}",
        f"Ready For Independent View Validation: {success}",
        f"Evidence Publication Completed: {success}",
        f"Execution Time Seconds: {time.perf_counter() - START:.2f}",
        f"Run Archive: {ARCHIVE}",
        f"Completion Date: {datetime.now().isoformat(timespec='seconds')}",
        "=" * 78
    ])

    summary_path = ARCHIVE / REPORT_NAMES[7]

    summary_path.write_text(
        "\n".join(summary),
        encoding="utf-8"
    )

    report_hashes = {
        name: sha256(ARCHIVE / name)

        for name in REPORT_NAMES[:8]

        if (ARCHIVE / name).is_file()
    }

    certificate = {
        "Project": "Enterprise Business Health Intelligence",
        "Stage": "4.7.4.3.2B",
        "Script": "26B2_procurement_view_implementation.py",
        "Version": "1.0",
        "Run_ID": RUN_ID,
        "Previous_Setup_Run_ID": previous_run,
        "Status": status,

        "Initial_Database_SHA256": INITIAL_HASHES,
        "Final_Database_SHA256": FINAL_HASHES,

        "Production_Unchanged":
            production_unchanged,

        "Finance_Development_Unchanged":
            finance_unchanged,

        "Sales_Development_Unchanged":
            sales_unchanged,

        "Procurement_Development_SHA256":
            candidate_hash,

        "Procurement_Development_Database":
            str(DEVELOPMENT),

        "Development_Backup":
            str(BACKUP),

        "Development_Candidate":
            str(CANDIDATE),

        "Procurement_View_Names":
            list(VIEWS),

        "Implementation_Metrics":
            METRICS,

        "Validation_Controls_Assessed":
            len(CONTROLS),

        "Validation_Controls_Passed":
            passed_controls,

        "Validation_Controls_Failed":
            failed_controls,

        "Critical_Exceptions":
            critical_exceptions,

        "Review_Exceptions":
            review_exceptions,

        "Technical_Validation_Passed":
            success,

        "Stage_4_7_4_3_2B_Technically_Completed":
            success,

        "Ready_For_Independent_View_Validation":
            success,

        "Evidence_Publication_Completed":
            success,

        "Production_Procurement_Views_Created": 0,
        "New_Foreign_Keys_Created": 0,
        "Procurement_KPIs_Certified": 0,
        "Business_Metric_Approval_Completed": False,
        "Enterprise_Reporting_Currency_Confirmed": False,
        "Financial_Integration_Approved": False,

        "Validation_Report_SHA256":
            report_hashes,

        "SQL_Definition_SHA256": {
            path.name: sha256(path)

            for path in SQL_ARCHIVE.glob("*.sql")
        },

        "Completion_Date":
            datetime.now().isoformat(
                timespec="seconds"
            )
    }

    (ARCHIVE / REPORT_NAMES[8]).write_text(
        json.dumps(
            certificate,
            indent=4,
            default=str
        ),
        encoding="utf-8"
    )

    (ARCHIVE / REPORT_NAMES[9]).write_text(
        "\n".join(LOG),
        encoding="utf-8"
    )

    return summary


# ============================================================
# 8. CONTROLLED EVIDENCE PUBLICATION
# ============================================================

if implementation_passed:

    try:

        section("SQL AND VALIDATION EVIDENCE PUBLICATION")

        VIEW_DIRECTORY.mkdir(
            parents=True,
            exist_ok=True
        )

        for source in sorted(
            SQL_ARCHIVE.glob("*.sql")
        ):

            destination = (
                VIEW_DIRECTORY / source.name
            )

            copy_exclusive(
                source,
                destination
            )

            published_files.append(
                destination
            )

            require(
                f"SQL publication: {source.name}",
                sha256(source)
                == sha256(destination)
            )

        # Generate the reports before publishing.
        # The certificate is published last.

        summary = write_final_reports(True)

        publication_order = [
            name

            for name in REPORT_NAMES

            if name != REPORT_NAMES[8]
        ]

        publication_order.append(
            REPORT_NAMES[8]
        )

        for name in publication_order:

            source = ARCHIVE / name
            destination = VALIDATION / name

            copy_exclusive(
                source,
                destination
            )

            published_files.append(
                destination
            )

            if sha256(source) != sha256(destination):

                raise RuntimeError(
                    f"Publication checksum mismatch: {name}"
                )

        publication_completed = True

        log("All SQL and validation evidence published.")

    except Exception as error:

        implementation_passed = False
        publication_completed = False

        EXCEPTIONS.append({
            "Run_ID": RUN_ID,
            "Severity": "Critical",
            "Category": "Publication",
            "Description": str(error)
        })

        log(traceback.format_exc())

        for path in reversed(published_files):

            try:

                path.unlink(
                    missing_ok=True
                )

            except Exception as cleanup_error:

                log(
                    f"Cleanup failed: {cleanup_error}"
                )


# ============================================================
# 9. DEVELOPMENT RECOVERY IF REQUIRED
# ============================================================

if not (
    implementation_passed
    and publication_completed
):

    if development_replaced:

        try:

            section("DEVELOPMENT DATABASE RECOVERY")

            if sha256(DEVELOPMENT) != candidate_hash:

                raise RuntimeError(
                    "Development database changed "
                    "unexpectedly. Automatic recovery "
                    "is unsafe."
                )

            if sidecars(DEVELOPMENT):

                raise RuntimeError(
                    "Development database has sidecar "
                    "files. Manual recovery required."
                )

            recovery_file = (
                DEVELOPMENT.parent /
                f"procurement_recovery_{RUN_ID}.db"
            )

            copy_exclusive(
                BACKUP,
                recovery_file
            )

            if (
                sha256(recovery_file)
                != INITIAL_HASHES[
                    "Procurement Development"
                ]
            ):

                raise RuntimeError(
                    "Recovery checksum mismatch."
                )

            os.replace(
                recovery_file,
                DEVELOPMENT
            )

            development_replaced = False

            log(
                "Original development database restored."
            )

        except Exception as recovery_error:

            EXCEPTIONS.append({
                "Run_ID": RUN_ID,
                "Severity": "Critical",
                "Category": "Recovery",
                "Description": str(recovery_error)
            })

            log(
                f"RECOVERY FAILED: {recovery_error}"
            )

            log(
                "Do not rerun the script or modify "
                "the database until reviewed."
            )

    summary = write_final_reports(False)


# ============================================================
# 10. FINAL EXECUTION SUMMARY
# ============================================================

print()
print("\n".join(summary))

if implementation_passed and publication_completed:

    print(
        "\nNEXT STAGE: "
        "4.7.4.3.2C - Independent Procurement View Validation"
    )

    raise SystemExit(0)

else:

    print(
        "\nREVIEW REQUIRED BEFORE PROCEEDING"
    )

    print(
        f"Run archive: {ARCHIVE}"
    )

    raise SystemExit(1)
