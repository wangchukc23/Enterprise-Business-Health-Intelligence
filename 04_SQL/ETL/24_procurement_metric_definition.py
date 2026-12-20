"""
Enterprise Business Health Intelligence
Stage 4.7.4.2 - Procurement Metric Definition

Script: 24_procurement_metric_definition.py
Version: 1.0

Purpose:
    Independently assess procurement business calculations,
    transaction relationships and provisional KPI definitions.

Database policy:
    Read-only production database access.
    No schema changes.
    No data modification.
    No premature business KPI certification.
"""

from pathlib import Path
from decimal import Decimal, getcontext, ROUND_HALF_UP
from datetime import datetime, date
from collections import defaultdict, Counter
import sqlite3
import csv
import json
import hashlib
import shutil
import traceback
import time


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

getcontext().prec = 100

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"

DATABASE = (
    SQL_ROOT / "Database" /
    "enterprise_business_health.db"
)

VALIDATION = SQL_ROOT / "Validation"

DOCUMENTATION = ROOT / "09_Documentation"

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    SQL_ROOT / "Database" / "Backups" /
    "Procurement_Metric_Runs" / RUN_ID
)

ARCHIVE.mkdir(parents=True, exist_ok=False)

VALIDATION.mkdir(parents=True, exist_ok=True)
DOCUMENTATION.mkdir(parents=True, exist_ok=True)

EXPECTED_HASH = (
    "A5E569601036852E665055562091165D84"
    "D2B1209F49572C193BE2F50CB64264"
)

ZERO = Decimal("0")
CENT = Decimal("0.01")
HUNDRED = Decimal("100")

START = time.perf_counter()

CONTROLS = []
EXCEPTIONS = []
LOG = []
REPORTS = {}

connection = None
overall_passed = False
before_hash = ""
after_hash = ""
previous_run = ""

metrics = {}

EXPECTED_TABLES = {
    "Supplier": (110, 17, "SupplierID"),
    "PurchaseRequisition": (25364, 13, "RequisitionID"),
    "PurchaseOrder": (18832, 10, "PurchaseOrderID"),
    "PurchaseOrderLine": (24842, 8, "POLineID"),
    "GoodsReceipt": (27683, 7, "GoodsReceiptID"),
    "GoodsReceiptLine": (29597, 7, "GoodsReceiptLineID"),
    "PurchaseInvoice": (40204, 13, "PurchaseInvoiceID"),
    "PurchaseInvoiceLine": (40648, 10, "PILineID"),
    "DisbursementPayment": (40127, 10, "DisbursementID"),
}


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


def check(name, condition, details="", fatal=True):

    passed = bool(condition)

    CONTROLS.append({
        "Run_ID": RUN_ID,
        "Control": name,
        "Status": "PASS" if passed else "FAIL",
        "Details": str(details)
    })

    log(f"{'PASS' if passed else 'FAIL'}: {name}")

    if not passed:

        EXCEPTIONS.append({
            "Run_ID": RUN_ID,
            "Severity": "Critical",
            "Category": "Validation",
            "Description": name,
            "Details": str(details)
        })

        if fatal:
            raise RuntimeError(name)


def review(category, description, details=""):

    EXCEPTIONS.append({
        "Run_ID": RUN_ID,
        "Severity": "Review",
        "Category": category,
        "Description": description,
        "Details": str(details)
    })


def missing(value):

    return value is None or str(value).strip() == ""


def dec(value):

    if missing(value):
        raise ValueError("Missing required numerical value")

    result = Decimal(str(value))

    if not result.is_finite():
        raise ValueError(f"Non-finite number: {value}")

    return result


def money(value):

    result = dec(value)

    if result != result.quantize(CENT):
        raise ValueError(f"Unexpected monetary scale: {value}")

    return result


def minor(value):

    return int(money(value) * HUNDRED)


def rounded_money(value):

    return value.quantize(
        CENT,
        rounding=ROUND_HALF_UP
    )


def pct(numerator, denominator):

    if denominator == 0:
        return None

    return (
        Decimal(numerator) /
        Decimal(denominator) *
        HUNDRED
    ).quantize(Decimal("0.000001"))


def as_date(value):

    if missing(value):
        return None

    return date.fromisoformat(str(value))


def average(values):

    if not values:
        return None

    return (
        sum(values, ZERO) /
        Decimal(len(values))
    ).quantize(Decimal("0.000001"))


def group_by(rows, column):

    result = defaultdict(list)

    for row in rows:

        if not missing(row[column]):
            result[row[column]].append(row)

    return result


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

        columns = list(records[0]) if records else [
            "Run_ID",
            "Status"
        ]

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

    log(f"REPORT: {filename} | {len(records):,} records")


def sql_identifier(name):

    return '"' + name.replace('"', '""') + '"'


def fetch_table(table):

    query = f"SELECT * FROM {sql_identifier(table)}"

    return [
        dict(row)
        for row in connection.execute(query)
    ]


# ============================================================
# 3. VALIDATION AND METRIC ASSESSMENT
# ============================================================

try:

    section("PROCUREMENT METRIC DEFINITION")

    log(f"Run ID: {RUN_ID}")
    log(f"Production database: {DATABASE}")

    # --------------------------------------------------------
    # 3.1 Previous assessment verification
    # --------------------------------------------------------

    section("PREVIOUS ASSESSMENT VERIFICATION")

    check(
        "Production database exists",
        DATABASE.is_file()
    )

    before_hash = sha256(DATABASE)

    check(
        "Production checksum matches certified database",
        before_hash == EXPECTED_HASH,
        before_hash
    )

    candidates = sorted(
        VALIDATION.glob(
            "*procurement*assessment*certificate*.json"
        )
    )

    check(
        "Procurement assessment certificate identified",
        len(candidates) == 1,
        [p.name for p in candidates]
    )

    previous_certificate_path = candidates[0]

    previous_certificate = json.loads(
        previous_certificate_path.read_text(
            encoding="utf-8-sig"
        )
    )

    previous_run = previous_certificate.get(
        "Run_ID", ""
    )

    for flag in [
        "Technical_Validation_Passed",
        "Ready_For_Procurement_Metric_Definition"
    ]:

        check(
            f"Previous certificate: {flag}",
            previous_certificate.get(flag) is True
        )

    check(
        "Previous assessment has zero critical exceptions",
        previous_certificate.get(
            "Critical_Exceptions"
        ) == 0
    )

    check(
        "Previous assessment has zero failed controls",
        previous_certificate.get(
            "Validation_Controls_Failed"
        ) == 0
    )

    shutil.copy2(
        previous_certificate_path,
        ARCHIVE / (
            "previous_" +
            previous_certificate_path.name
        )
    )

    previous_evidence = []

    for filename in [
        "278_procurement_table_assessment.csv",
        "279_procurement_attribute_assessment.csv",
        "281_procurement_relationship_assessment.csv",
        "282_procurement_numeric_assessment.csv",
        "284_procurement_categorical_profile.csv",
        "288_procurement_review_register.csv"
    ]:

        path = VALIDATION / filename

        check(
            f"Previous evidence exists: {filename}",
            path.is_file()
        )

        previous_evidence.append({
            "Run_ID": RUN_ID,
            "Evidence_File": filename,
            "SHA256": sha256(path)
        })

    save_report(
        "294_procurement_metric_prerequisites.csv",
        previous_evidence
    )

    # --------------------------------------------------------
    # 3.2 Read-only database connection
    # --------------------------------------------------------

    section("DATABASE AND SCHEMA VERIFICATION")

    connection = sqlite3.connect(
        DATABASE.resolve().as_uri() + "?mode=ro",
        uri=True
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA query_only = ON")

    check(
        "Read-only database connection enabled",
        connection.execute(
            "PRAGMA query_only"
        ).fetchone()[0] == 1
    )

    check(
        "SQLite database integrity",
        connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0] == "ok"
    )

    check(
        "Database foreign key integrity",
        len(
            connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()
        ) == 0
    )

    tables = {}

    for table, specification in EXPECTED_TABLES.items():

        expected_rows, expected_columns, key = specification

        rows = fetch_table(table)

        tables[table] = rows

        schema = connection.execute(
            f"PRAGMA table_info({sql_identifier(table)})"
        ).fetchall()

        check(
            f"{table}: record count",
            len(rows) == expected_rows,
            len(rows)
        )

        check(
            f"{table}: column count",
            len(schema) == expected_columns,
            len(schema)
        )

        keys = [row[key] for row in rows]

        check(
            f"{table}: primary key completeness",
            not any(missing(k) for k in keys)
        )

        check(
            f"{table}: primary key uniqueness",
            len(set(keys)) == len(keys)
        )

    check(
        "Procurement records reconcile",
        sum(map(len, tables.values())) == 247407
    )

    supplier = {
        r["SupplierID"]: r
        for r in tables["Supplier"]
    }

    requisition = {
        r["RequisitionID"]: r
        for r in tables["PurchaseRequisition"]
    }

    orders = {
        r["PurchaseOrderID"]: r
        for r in tables["PurchaseOrder"]
    }

    order_lines = {
        r["POLineID"]: r
        for r in tables["PurchaseOrderLine"]
    }

    receipts = {
        r["GoodsReceiptID"]: r
        for r in tables["GoodsReceipt"]
    }

    receipt_lines = {
        r["GoodsReceiptLineID"]: r
        for r in tables["GoodsReceiptLine"]
    }

    invoices = {
        r["PurchaseInvoiceID"]: r
        for r in tables["PurchaseInvoice"]
    }

    invoice_lines = tables["PurchaseInvoiceLine"]
    payments = tables["DisbursementPayment"]

    order_lines_by_order = group_by(
        order_lines.values(),
        "PurchaseOrderID"
    )

    receipts_by_line = group_by(
        receipt_lines.values(),
        "POLineID"
    )

    invoice_lines_by_invoice = group_by(
        invoice_lines,
        "PurchaseInvoiceID"
    )

    payments_by_invoice = group_by(
        payments,
        "PurchaseInvoiceID"
    )

    # --------------------------------------------------------
    # 3.3 Exact monetary validation
    # --------------------------------------------------------

    section("MONETARY PRECISION ASSESSMENT")

    monetary_fields = {
        "PurchaseRequisition": [
            "EstimatedUnitCost"
        ],
        "PurchaseOrder": [
            "OrderTotal"
        ],
        "PurchaseOrderLine": [
            "UnitCost",
            "LineTotal"
        ],
        "GoodsReceiptLine": [
            "ExtendedStandardCost"
        ],
        "PurchaseInvoice": [
            "SubTotal",
            "TaxAmount",
            "GrandTotal"
        ],
        "PurchaseInvoiceLine": [
            "UnitCost",
            "LineTotal"
        ],
        "DisbursementPayment": [
            "Amount"
        ]
    }

    precision_report = []

    for table, fields in monetary_fields.items():

        for field in fields:

            values = [
                money(r[field])
                for r in tables[table]
            ]

            total = sum(values, ZERO)

            integer_total = sum(
                minor(v) for v in values
            )

            check(
                f"{table}.{field}: exact minor-unit conversion",
                Decimal(integer_total) / HUNDRED == total
            )

            check(
                f"{table}.{field}: SQLite integer capacity",
                sum(abs(minor(v)) for v in values)
                <= 9223372036854775807
            )

            precision_report.append({
                "Run_ID": RUN_ID,
                "Table_Name": table,
                "Column_Name": field,
                "Populated_Values": len(values),
                "Minimum": min(values),
                "Maximum": max(values),
                "Exact_Diagnostic_Sum": total,
                "Exact_Minor_Unit_Sum": integer_total,
                "Scale": 2,
                "Status": "PASS",
                "Business_Approved": False
            })

    check(
        "Eleven monetary attributes assessed",
        len(precision_report) == 11
    )

    save_report(
        "295_procurement_monetary_precision.csv",
        precision_report
    )

    # --------------------------------------------------------
    # 3.4 Requisition conversion and cycle time
    # --------------------------------------------------------

    section("REQUISITION CONVERSION AND CYCLE TIME")

    requisition_links = group_by(
        order_lines.values(),
        "RequisitionID"
    )

    requisition_report = []
    converted = 0
    approval_days = []
    conversion_days = []

    for key, row in requisition.items():

        linked_lines = requisition_links.get(key, [])

        linked_orders = {
            line["PurchaseOrderID"]
            for line in linked_lines
        }

        request_date = as_date(row["RequestDate"])
        approved_date = as_date(row["ApprovedDate"])

        approval_duration = (
            (approved_date - request_date).days
            if approved_date else None
        )

        if (
            approval_duration is not None
            and approval_duration >= 0
        ):

            approval_days.append(
                Decimal(approval_duration)
            )

        first_order_date = min(
            (
                as_date(orders[oid]["OrderDate"])
                for oid in linked_orders
            ),
            default=None
        )

        cycle_days = (
            (first_order_date - request_date).days
            if first_order_date else None
        )

        if linked_orders:
            converted += 1

        if cycle_days is not None and cycle_days >= 0:
            conversion_days.append(Decimal(cycle_days))

        item_mismatches = sum(
            line["ItemID"] != row["ItemID"]
            for line in linked_lines
        )

        requisition_report.append({
            "Run_ID": RUN_ID,
            "RequisitionID": key,
            "RequestDate": request_date,
            "ApprovedDate": approved_date,
            "RecordedStatus": row["Status"],
            "LinkedOrderLines": len(linked_lines),
            "LinkedOrders": len(linked_orders),
            "FirstOrderDate": first_order_date,
            "ApprovalDays": approval_duration,
            "ConversionDays": cycle_days,
            "ItemMismatches": item_mismatches,
            "StatusLinkConsistent": (
                (row["Status"] == "Converted to PO")
                == bool(linked_orders)
            ),
            "NegativeCycle": (
                cycle_days is not None and cycle_days < 0
            ),
            "BusinessApproved": False
        })

    header_link_missing = 0
    header_link_orphans = 0
    header_line_conflicts = 0

    for key, row in orders.items():

        req_id = row["RequisitionID"]

        if missing(req_id):
            header_link_missing += 1
            continue

        if req_id not in requisition:
            header_link_orphans += 1
            continue

        line_req_ids = {
            line["RequisitionID"]
            for line in order_lines_by_order.get(key, [])
        }

        if req_id not in line_req_ids:
            header_line_conflicts += 1

    check(
        "All requisitions independently assessed",
        len(requisition_report) == 25364
    )

    review(
        "Requisition linkage",
        "Undeclared purchase order header linkage assessed",
        (
            f"Missing={header_link_missing}; "
            f"Orphans={header_link_orphans}; "
            f"Header-line conflicts={header_line_conflicts}"
        )
    )

    save_report(
        "296_procurement_requisition_reconciliation.csv",
        requisition_report
    )

    metrics["Converted_Requisitions"] = converted

    metrics["Requisition_Conversion_Percentage"] = pct(
        converted,
        len(requisition)
    )

    metrics["Average_Approval_Days"] = average(
        approval_days
    )

    metrics["Average_Procurement_Cycle_Days"] = average(
        conversion_days
    )

    # --------------------------------------------------------
    # 3.5 Purchase order reconciliation
    # --------------------------------------------------------

    section("PURCHASE ORDER VALUE RECONCILIATION")

    order_report = []
    order_formula_mismatches = 0

    for key, row in orders.items():

        lines = order_lines_by_order.get(key, [])

        header_total = money(row["OrderTotal"])

        line_total = sum(
            (money(line["LineTotal"]) for line in lines),
            ZERO
        )

        formula_mismatches = sum(
            rounded_money(
                dec(line["Quantity"]) *
                money(line["UnitCost"])
            ) != money(line["LineTotal"])
            for line in lines
        )

        order_formula_mismatches += formula_mismatches

        order_report.append({
            "Run_ID": RUN_ID,
            "PurchaseOrderID": key,
            "SupplierID": row["SupplierID"],
            "OrderDate": row["OrderDate"],
            "RecordedStatus": row["Status"],
            "LineCount": len(lines),
            "HeaderTotal": header_total,
            "RecordedLineTotal": line_total,
            "Difference": header_total - line_total,
            "FormulaMismatches": formula_mismatches,
            "HeaderLineMatch": header_total == line_total
        })

    order_total = sum(
        (money(r["OrderTotal"]) for r in orders.values()),
        ZERO
    )

    order_line_total = sum(
        (
            money(r["LineTotal"])
            for r in order_lines.values()
        ),
        ZERO
    )

    check(
        "All purchase order headers reconciled",
        len(order_report) == 18832
    )

    check(
        "Purchase order line coverage",
        sum(r["LineCount"] for r in order_report)
        == len(order_lines)
    )

    check(
        "Purchase order header totals match assessment",
        order_total == Decimal("53954145.52")
    )

    check(
        "Purchase order line totals match assessment",
        order_line_total == Decimal("53954145.52")
    )

    order_header_mismatches = sum(
        not r["HeaderLineMatch"]
        for r in order_report
    )

    if order_header_mismatches:

        review(
            "Purchase order reconciliation",
            "Header and line totals differ",
            order_header_mismatches
        )

    if order_formula_mismatches:

        review(
            "Purchase order rounding",
            "Reconstructed quantity-cost values differ",
            order_formula_mismatches
        )

    save_report(
        "297_procurement_order_reconciliation.csv",
        order_report
    )

    metrics["Recorded_Purchase_Commitments"] = order_total
    metrics["Purchase_Orders"] = len(orders)

    metrics["Average_Purchase_Order_Value"] = rounded_money(
        order_total / Decimal(len(orders))
    )

    metrics["Order_Header_Mismatches"] = (
        order_header_mismatches
    )

    metrics["Order_Formula_Mismatches"] = (
        order_formula_mismatches
    )

    # --------------------------------------------------------
    # 3.6 Goods receipt fulfilment
    # --------------------------------------------------------

    section("GOODS RECEIPT FULFILMENT")

    fulfilment_report = []
    item_fulfilment = defaultdict(
        lambda: {
            "Ordered": ZERO,
            "Received": ZERO,
            "CappedReceived": ZERO
        }
    )

    for key, line in order_lines.items():

        order = orders[line["PurchaseOrderID"]]

        linked_receipts = receipts_by_line.get(key, [])

        ordered_quantity = dec(line["Quantity"])

        eligible_receipts = []

        item_conflicts = 0
        order_conflicts = 0
        date_conflicts = 0

        order_date = as_date(order["OrderDate"])

        for receipt_line in linked_receipts:

            receipt = receipts[
                receipt_line["GoodsReceiptID"]
            ]

            item_match = (
                receipt_line["ItemID"] == line["ItemID"]
            )

            order_match = (
                receipt["PurchaseOrderID"]
                == line["PurchaseOrderID"]
            )

            date_match = (
                as_date(receipt["ReceiptDate"])
                >= order_date
            )

            item_conflicts += int(not item_match)
            order_conflicts += int(not order_match)
            date_conflicts += int(not date_match)

            if item_match and order_match and date_match:

                eligible_receipts.append(receipt_line)

        received_quantity = sum(
            (
                dec(r["QuantityReceived"])
                for r in eligible_receipts
            ),
            ZERO
        )

        if received_quantity == 0:
            classification = "No observed eligible receipt"

        elif received_quantity < ordered_quantity:
            classification = "Partially received"

        elif received_quantity == ordered_quantity:
            classification = "Fully received"

        else:
            classification = "Overreceived"

        ordered_receipts = sorted(
            eligible_receipts,
            key=lambda r: (
                receipts[
                    r["GoodsReceiptID"]
                ]["ReceiptDate"],
                r["GoodsReceiptLineID"]
            )
        )

        cumulative_quantity = ZERO
        completion_date = None

        for receipt_line in ordered_receipts:

            cumulative_quantity += dec(
                receipt_line["QuantityReceived"]
            )

            if cumulative_quantity >= ordered_quantity:

                completion_date = as_date(
                    receipts[
                        receipt_line["GoodsReceiptID"]
                    ]["ReceiptDate"]
                )

                break

        expected_date = as_date(
            order["ExpectedDeliveryDate"]
        )

        on_time = (
            completion_date <= expected_date
            if completion_date else None
        )

        item_group = item_fulfilment[line["ItemID"]]

        item_group["Ordered"] += ordered_quantity
        item_group["Received"] += received_quantity

        item_group["CappedReceived"] += min(
            received_quantity,
            ordered_quantity
        )

        fulfilment_report.append({
            "Run_ID": RUN_ID,
            "POLineID": key,
            "PurchaseOrderID": line["PurchaseOrderID"],
            "SupplierID": order["SupplierID"],
            "ItemID": line["ItemID"],
            "OrderedQuantity": ordered_quantity,
            "EligibleReceivedQuantity": received_quantity,
            "ReceiptLineCount": len(linked_receipts),
            "EligibleReceiptLines": len(eligible_receipts),
            "ItemConflicts": item_conflicts,
            "OrderConflicts": order_conflicts,
            "DateConflicts": date_conflicts,
            "FulfilmentClassification": classification,
            "ExpectedDeliveryDate": expected_date,
            "CompletionDate": completion_date,
            "OnTimeCompletion": on_time,
            "BusinessApproved": False
        })

    check(
        "All purchase order lines assessed for fulfilment",
        len(fulfilment_report) == 24842
    )

    save_report(
        "298_procurement_receipt_fulfilment.csv",
        fulfilment_report
    )

    item_report = []

    for item_id, values in sorted(item_fulfilment.items()):

        item_report.append({
            "Run_ID": RUN_ID,
            "ItemID": item_id,
            "OrderedQuantity": values["Ordered"],
            "ReceivedQuantity": values["Received"],
            "CappedReceivedQuantity": values["CappedReceived"],
            "DiagnosticFulfilmentPct": pct(
                values["CappedReceived"],
                values["Ordered"]
            ),
            "AggregationScope": "Within item only",
            "BusinessApproved": False
        })

    save_report(
        "299_procurement_item_fulfilment.csv",
        item_report
    )

    fulfilment_counts = Counter(
        r["FulfilmentClassification"]
        for r in fulfilment_report
    )

    metrics["Receipt_Fulfilment_Classification"] = dict(
        fulfilment_counts
    )

    # Determine completion at purchase order grain.

    fulfilment_by_order = group_by(
        fulfilment_report,
        "PurchaseOrderID"
    )

    delivery_report = []

    for key, order in orders.items():

        lines = fulfilment_by_order.get(key, [])

        complete = bool(lines) and all(
            r["CompletionDate"] is not None
            for r in lines
        )

        completed_date = (
            max(r["CompletionDate"] for r in lines)
            if complete else None
        )

        expected_date = as_date(
            order["ExpectedDeliveryDate"]
        )

        on_time = (
            completed_date <= expected_date
            if complete else None
        )

        delivery_report.append({
            "Run_ID": RUN_ID,
            "PurchaseOrderID": key,
            "SupplierID": order["SupplierID"],
            "OrderDate": order["OrderDate"],
            "ExpectedDeliveryDate": expected_date,
            "CompletionDate": completed_date,
            "AllLinesCompleted": complete,
            "OnTimeDelivery": on_time,
            "RecordedStatus": order["Status"],
            "StatusConsistent": (
                (order["Status"] == "Received") == complete
            )
        })

    completed_orders = [
        r for r in delivery_report
        if r["AllLinesCompleted"]
    ]

    on_time_orders = sum(
        r["OnTimeDelivery"] is True
        for r in completed_orders
    )

    metrics["Completed_Purchase_Orders"] = len(
        completed_orders
    )

    metrics["On_Time_Completed_Orders"] = on_time_orders

    metrics["Diagnostic_On_Time_Delivery_Pct"] = pct(
        on_time_orders,
        len(completed_orders)
    )

    save_report(
        "300_procurement_delivery_performance.csv",
        delivery_report
    )

    # --------------------------------------------------------
    # 3.7 Purchase invoice reconciliation
    # --------------------------------------------------------

    section("PURCHASE INVOICE RECONCILIATION")

    invoice_report = []
    invoice_formula_mismatches = 0

    for key, row in invoices.items():

        lines = invoice_lines_by_invoice.get(key, [])

        subtotal = money(row["SubTotal"])
        tax = money(row["TaxAmount"])
        grand_total = money(row["GrandTotal"])

        recorded_lines = sum(
            (money(r["LineTotal"]) for r in lines),
            ZERO
        )

        formula_mismatches = sum(
            rounded_money(
                dec(r["Quantity"]) *
                money(r["UnitCost"])
            ) != money(r["LineTotal"])
            for r in lines
        )

        invoice_formula_mismatches += formula_mismatches

        invoice_report.append({
            "Run_ID": RUN_ID,
            "PurchaseInvoiceID": key,
            "SupplierID": row["SupplierID"],
            "InvoiceDate": row["InvoiceDate"],
            "RecordedStatus": row["Status"],
            "InvoiceLineCount": len(lines),
            "RecordedSubtotal": subtotal,
            "RecordedLineTotal": recorded_lines,
            "SubtotalDifference": subtotal - recorded_lines,
            "TaxAmount": tax,
            "GrandTotal": grand_total,
            "GrandTotalDifference": (
                grand_total - subtotal - tax
            ),
            "FormulaMismatches": formula_mismatches
        })

    invoice_subtotal = sum(
        (money(r["SubTotal"]) for r in invoices.values()),
        ZERO
    )

    invoice_tax = sum(
        (money(r["TaxAmount"]) for r in invoices.values()),
        ZERO
    )

    invoice_total = sum(
        (money(r["GrandTotal"]) for r in invoices.values()),
        ZERO
    )

    check(
        "Purchase invoice header coverage",
        len(invoice_report) == 40204
    )

    check(
        "Purchase invoice line coverage",
        sum(r["InvoiceLineCount"] for r in invoice_report)
        == 40648
    )

    check(
        "Purchase invoice subtotal matches assessment",
        invoice_subtotal == Decimal("56304724.49")
    )

    check(
        "Purchase invoice tax matches assessment",
        invoice_tax == Decimal("156588.38")
    )

    check(
        "Purchase invoice grand total matches assessment",
        invoice_total == Decimal("56461312.87")
    )

    check(
        "Aggregate invoice arithmetic reconciles",
        invoice_subtotal + invoice_tax == invoice_total
    )

    subtotal_mismatches = sum(
        r["SubtotalDifference"] != ZERO
        for r in invoice_report
    )

    grand_total_mismatches = sum(
        r["GrandTotalDifference"] != ZERO
        for r in invoice_report
    )

    if subtotal_mismatches or grand_total_mismatches:

        review(
            "Invoice reconciliation",
            "Individual invoice arithmetic exceptions",
            (
                f"Subtotal={subtotal_mismatches}; "
                f"GrandTotal={grand_total_mismatches}"
            )
        )

    if invoice_formula_mismatches:

        review(
            "Invoice rounding",
            "Reconstructed line amounts differ",
            invoice_formula_mismatches
        )

    save_report(
        "301_procurement_invoice_reconciliation.csv",
        invoice_report
    )

    metrics["Recorded_Invoice_Subtotal"] = invoice_subtotal
    metrics["Recorded_Invoice_Tax"] = invoice_tax
    metrics["Recorded_Invoice_Grand_Total"] = invoice_total

    metrics["Invoice_Subtotal_Mismatches"] = (
        subtotal_mismatches
    )

    metrics["Invoice_Grand_Total_Mismatches"] = (
        grand_total_mismatches
    )

    metrics["Invoice_Formula_Mismatches"] = (
        invoice_formula_mismatches
    )

    # --------------------------------------------------------
    # 3.8 Three-way matching and price variance
    # --------------------------------------------------------

    section("THREE-WAY MATCHING AND PRICE VARIANCE")

    matching_report = []

    receipt_invoice_groups = group_by(
        invoice_lines,
        "GoodsReceiptLineID"
    )

    eligible_price_variances = []

    for row in invoice_lines:

        invoice = invoices[row["PurchaseInvoiceID"]]

        po_line = order_lines.get(row["POLineID"])

        receipt_line = receipt_lines.get(
            row["GoodsReceiptLineID"]
        )

        po_header = (
            orders[po_line["PurchaseOrderID"]]
            if po_line else None
        )

        receipt_header = (
            receipts[receipt_line["GoodsReceiptID"]]
            if receipt_line else None
        )

        po_item_match = bool(
            po_line and
            po_line["ItemID"] == row["ItemID"]
        )

        receipt_item_match = bool(
            receipt_line and
            receipt_line["ItemID"] == row["ItemID"]
        )

        supplier_match = bool(
            po_header and
            po_header["SupplierID"] == invoice["SupplierID"]
        )

        order_match = bool(
            po_header and
            invoice["PurchaseOrderID"]
            == po_header["PurchaseOrderID"]
        )

        receipt_po_line_match = bool(
            receipt_line and po_line and
            receipt_line["POLineID"] == po_line["POLineID"]
        )

        receipt_po_header_match = bool(
            receipt_header and po_header and
            receipt_header["PurchaseOrderID"]
            == po_header["PurchaseOrderID"]
        )

        chronology_match = bool(
            receipt_header and po_header and
            as_date(po_header["OrderDate"])
            <= as_date(receipt_header["ReceiptDate"])
            <= as_date(invoice["InvoiceDate"])
        )

        structural_match = all([
            po_item_match,
            receipt_item_match,
            supplier_match,
            order_match,
            receipt_po_line_match,
            receipt_po_header_match
        ])

        if (
            missing(row["POLineID"])
            and missing(row["GoodsReceiptLineID"])
        ):

            classification = "Non-PO invoice line"

        elif structural_match:

            classification = "Structurally matched"

        else:

            classification = "Linkage review required"

        comparable_price = all([
            po_item_match,
            supplier_match,
            order_match
        ])

        price_variance = None

        if comparable_price:

            price_variance = rounded_money(
                (
                    money(row["UnitCost"]) -
                    money(po_line["UnitCost"])
                ) * dec(row["Quantity"])
            )

            eligible_price_variances.append(
                price_variance
            )

        receipt_invoiced_quantity = None
        receipt_quantity_exceeded = None

        if receipt_line:

            linked_invoice_lines = (
                receipt_invoice_groups[
                    row["GoodsReceiptLineID"]
                ]
            )

            receipt_invoiced_quantity = sum(
                (
                    dec(r["Quantity"])
                    for r in linked_invoice_lines
                ),
                ZERO
            )

            receipt_quantity_exceeded = (
                receipt_invoiced_quantity >
                dec(receipt_line["QuantityReceived"])
            )

        matching_report.append({
            "Run_ID": RUN_ID,
            "PILineID": row["PILineID"],
            "PurchaseInvoiceID": row["PurchaseInvoiceID"],
            "POLineID": row["POLineID"],
            "GoodsReceiptLineID": row["GoodsReceiptLineID"],
            "ItemID": row["ItemID"],
            "PurchaseOrderLineFound": po_line is not None,
            "GoodsReceiptLineFound": receipt_line is not None,
            "PurchaseOrderItemMatch": po_item_match,
            "ReceiptItemMatch": receipt_item_match,
            "SupplierMatch": supplier_match,
            "InvoiceOrderMatch": order_match,
            "ReceiptOrderLineMatch": receipt_po_line_match,
            "ReceiptOrderHeaderMatch": receipt_po_header_match,
            "ChronologyMatch": chronology_match,
            "StructuralMatch": structural_match,
            "Classification": classification,
            "InvoiceQuantity": dec(row["Quantity"]),
            "TotalQuantityInvoicedAgainstReceipt": (
                receipt_invoiced_quantity
            ),
            "ReceiptQuantityExceeded": (
                receipt_quantity_exceeded
            ),
            "ComparablePrice": comparable_price,
            "DiagnosticPriceVariance": price_variance,
            "BusinessApproved": False
        })

    check(
        "All invoice lines assessed for three-way matching",
        len(matching_report) == 40648
    )

    matching_counts = Counter(
        r["Classification"]
        for r in matching_report
    )

    metrics["Three_Way_Matching_Classification"] = dict(
        matching_counts
    )

    metrics["Price_Comparable_Invoice_Lines"] = len(
        eligible_price_variances
    )

    metrics["Diagnostic_Purchase_Price_Variance"] = sum(
        eligible_price_variances,
        ZERO
    )

    metrics["Undeclared_Receipt_Link_Orphans"] = sum(
        not missing(r["GoodsReceiptLineID"])
        and not r["GoodsReceiptLineFound"]
        for r in matching_report
    )

    review(
        "Three-way matching",
        "Structural matching does not establish commercial approval",
        dict(matching_counts)
    )

    save_report(
        "302_procurement_three_way_matching.csv",
        matching_report
    )

    # --------------------------------------------------------
    # 3.9 Invoice payments and outstanding balances
    # --------------------------------------------------------

    section("PAYMENT ALLOCATION AND OUTSTANDING BALANCES")

    # Explicit analytical cutoff:
    # Latest observed invoice or payment transaction date.

    cutoff = max(
        [
            as_date(r["InvoiceDate"])
            for r in invoices.values()
        ] + [
            as_date(r["PaymentDate"])
            for r in payments
        ]
    )

    payment_report = []
    eligible_payments = defaultdict(list)

    for row in payments:

        invoice = invoices.get(row["PurchaseInvoiceID"])

        payment_date = as_date(row["PaymentDate"])

        supplier_match = bool(
            invoice and
            row["SupplierID"] == invoice["SupplierID"]
        )

        chronology_match = bool(
            invoice and
            payment_date >= as_date(invoice["InvoiceDate"])
        )

        eligible = (
            supplier_match and
            chronology_match and
            payment_date <= cutoff
        )

        if eligible:

            eligible_payments[
                row["PurchaseInvoiceID"]
            ].append(row)

        payment_report.append({
            "Run_ID": RUN_ID,
            "DisbursementID": row["DisbursementID"],
            "PurchaseInvoiceID": row["PurchaseInvoiceID"],
            "SupplierID": row["SupplierID"],
            "PaymentDate": payment_date,
            "PaymentMethod": row["PaymentMethod"],
            "RecordedAmount": money(row["Amount"]),
            "InvoiceFound": invoice is not None,
            "SupplierMatch": supplier_match,
            "ChronologyMatch": chronology_match,
            "EligibleForDiagnosticAllocation": eligible,
            "ReportingCutoff": cutoff
        })

    recorded_payments = sum(
        (money(r["Amount"]) for r in payments),
        ZERO
    )

    check(
        "All disbursement payments assessed",
        len(payment_report) == 40127
    )

    check(
        "Recorded payment amount matches assessment",
        recorded_payments == Decimal("51951544.50")
    )

    save_report(
        "303_procurement_payment_allocation.csv",
        payment_report
    )

    balance_report = []

    for key, invoice in invoices.items():

        invoice_date = as_date(invoice["InvoiceDate"])

        if invoice_date > cutoff:
            continue

        due_date = as_date(invoice["DueDate"])

        invoice_amount = money(invoice["GrandTotal"])

        linked_payments = sorted(
            eligible_payments.get(key, []),
            key=lambda r: (
                r["PaymentDate"],
                r["DisbursementID"]
            )
        )

        allocated = sum(
            (money(r["Amount"]) for r in linked_payments),
            ZERO
        )

        signed_balance = invoice_amount - allocated

        outstanding = max(signed_balance, ZERO)

        excess_payment = max(-signed_balance, ZERO)

        cumulative_payment = ZERO
        settlement_date = None

        for payment in linked_payments:

            cumulative_payment += money(
                payment["Amount"]
            )

            if cumulative_payment >= invoice_amount:

                settlement_date = as_date(
                    payment["PaymentDate"]
                )

                break

        overdue_days = (
            max((cutoff - due_date).days, 0)
            if outstanding > ZERO else 0
        )

        if outstanding == ZERO:

            ageing_bucket = "Settled"

        elif due_date >= cutoff:

            ageing_bucket = "Not overdue"

        elif overdue_days <= 30:

            ageing_bucket = "1-30 days"

        elif overdue_days <= 60:

            ageing_bucket = "31-60 days"

        elif overdue_days <= 90:

            ageing_bucket = "61-90 days"

        else:

            ageing_bucket = "Over 90 days"

        if excess_payment > ZERO:

            calculated_status = "Overpaid"

        elif outstanding == ZERO:

            calculated_status = "Paid"

        elif allocated > ZERO:

            calculated_status = "Partially Paid"

        else:

            calculated_status = "Unpaid"

        expected_recorded_status = (
            "Approved"
            if calculated_status == "Unpaid"
            else calculated_status
        )

        balance_report.append({
            "Run_ID": RUN_ID,
            "PurchaseInvoiceID": key,
            "SupplierID": invoice["SupplierID"],
            "InvoiceDate": invoice_date,
            "DueDate": due_date,
            "ReportingCutoff": cutoff,
            "InvoiceAmount": invoice_amount,
            "EligiblePaymentCount": len(linked_payments),
            "AllocatedPaymentAmount": allocated,
            "SignedBalance": signed_balance,
            "OutstandingBalance": outstanding,
            "ExcessPayment": excess_payment,
            "SettlementDate": settlement_date,
            "OverdueDays": overdue_days,
            "AgeingBucket": ageing_bucket,
            "CalculatedStatus": calculated_status,
            "RecordedStatus": invoice["Status"],
            "StatusConsistent": (
                invoice["Status"]
                == expected_recorded_status
            ),
            "OnTimeSettlement": (
                settlement_date <= due_date
                if settlement_date else None
            ),
            "BusinessApproved": False
        })

    allocated_total = sum(
        (r["AllocatedPaymentAmount"] for r in balance_report),
        ZERO
    )

    outstanding_total = sum(
        (r["OutstandingBalance"] for r in balance_report),
        ZERO
    )

    overpayment_total = sum(
        (r["ExcessPayment"] for r in balance_report),
        ZERO
    )

    eligible_payment_total = sum(
        (
            r["RecordedAmount"]
            for r in payment_report
            if r["EligibleForDiagnosticAllocation"]
        ),
        ZERO
    )

    check(
        "Eligible payment allocation reconciles",
        allocated_total == eligible_payment_total
    )

    check(
        "Invoice balance accounting identity",
        invoice_total - allocated_total
        == outstanding_total - overpayment_total
    )

    settled_invoices = [
        r for r in balance_report
        if r["SettlementDate"] is not None
    ]

    on_time_settlements = sum(
        r["OnTimeSettlement"] is True
        for r in settled_invoices
    )

    metrics["Reporting_Cutoff"] = cutoff

    metrics["Recorded_Disbursement_Payments"] = (
        recorded_payments
    )

    metrics["Eligible_Allocated_Payments"] = allocated_total

    metrics["Excluded_Payment_Amount"] = (
        recorded_payments - allocated_total
    )

    metrics["Diagnostic_Outstanding_Balance"] = (
        outstanding_total
    )

    metrics["Diagnostic_Overpayment_Balance"] = (
        overpayment_total
    )

    metrics["Overdue_Invoice_Balance"] = sum(
        (
            r["OutstandingBalance"]
            for r in balance_report
            if r["OverdueDays"] > 0
        ),
        ZERO
    )

    metrics["Fully_Settled_Invoices"] = len(
        settled_invoices
    )

    metrics["On_Time_Settled_Invoices"] = (
        on_time_settlements
    )

    metrics["Diagnostic_On_Time_Settlement_Pct"] = pct(
        on_time_settlements,
        len(settled_invoices)
    )

    metrics["Invoice_Status_Mismatches"] = sum(
        not r["StatusConsistent"]
        for r in balance_report
    )

    save_report(
        "304_procurement_invoice_balance.csv",
        balance_report
    )

    ageing_groups = group_by(
        balance_report,
        "AgeingBucket"
    )

    ageing_report = []

    for bucket, rows in ageing_groups.items():

        ageing_report.append({
            "Run_ID": RUN_ID,
            "ReportingCutoff": cutoff,
            "AgeingBucket": bucket,
            "InvoiceCount": len(rows),
            "OutstandingBalance": sum(
                (r["OutstandingBalance"] for r in rows),
                ZERO
            ),
            "BusinessApproved": False
        })

    check(
        "Ageing balances reconcile",
        sum(
            (r["OutstandingBalance"] for r in ageing_report),
            ZERO
        ) == outstanding_total
    )

    save_report(
        "305_procurement_payables_ageing.csv",
        ageing_report
    )

    # --------------------------------------------------------
    # 3.10 Supplier performance
    # --------------------------------------------------------

    section("SUPPLIER PERFORMANCE ASSESSMENT")

    supplier_orders = group_by(
        orders.values(),
        "SupplierID"
    )

    supplier_deliveries = group_by(
        delivery_report,
        "SupplierID"
    )

    supplier_invoices = group_by(
        invoices.values(),
        "SupplierID"
    )

    supplier_payments = group_by(
        payments,
        "SupplierID"
    )

    supplier_balances = group_by(
        balance_report,
        "SupplierID"
    )

    supplier_report = []

    for key, row in supplier.items():

        supplier_order_rows = supplier_orders.get(key, [])

        supplier_commitments = sum(
            (
                money(r["OrderTotal"])
                for r in supplier_order_rows
            ),
            ZERO
        )

        delivery_rows = supplier_deliveries.get(key, [])

        completed = [
            r for r in delivery_rows
            if r["AllLinesCompleted"]
        ]

        on_time = sum(
            r["OnTimeDelivery"] is True
            for r in completed
        )

        supplier_report.append({
            "Run_ID": RUN_ID,
            "SupplierID": key,
            "SupplierName": row["SupplierName"],
            "SupplierCategory": row["SupplierCategory"],
            "SupplierRiskRating": row["SupplierRiskRating"],
            "IsApproved": row["IsApproved"],
            "DefaultCurrency": row["DefaultCurrency"],
            "PaymentTerms": row["PaymentTerms"],
            "PurchaseOrderCount": len(supplier_order_rows),
            "RecordedCommitments": supplier_commitments,
            "CommitmentSharePct": pct(
                supplier_commitments,
                order_total
            ),
            "CompletedOrders": len(completed),
            "OnTimeCompletedOrders": on_time,
            "DiagnosticOnTimeDeliveryPct": pct(
                on_time,
                len(completed)
            ),
            "RecordedInvoiceValue": sum(
                (
                    money(r["GrandTotal"])
                    for r in supplier_invoices.get(key, [])
                ),
                ZERO
            ),
            "RecordedPaymentValue": sum(
                (
                    money(r["Amount"])
                    for r in supplier_payments.get(key, [])
                ),
                ZERO
            ),
            "DiagnosticOutstandingBalance": sum(
                (
                    r["OutstandingBalance"]
                    for r in supplier_balances.get(key, [])
                ),
                ZERO
            ),
            "BusinessApproved": False
        })

    supplier_report.sort(
        key=lambda r: r["RecordedCommitments"],
        reverse=True
    )

    check(
        "All suppliers assessed",
        len(supplier_report) == 110
    )

    check(
        "Supplier commitments reconcile",
        sum(
            (r["RecordedCommitments"] for r in supplier_report),
            ZERO
        ) == order_total
    )

    check(
        "Supplier invoice values reconcile",
        sum(
            (r["RecordedInvoiceValue"] for r in supplier_report),
            ZERO
        ) == invoice_total
    )

    check(
        "Supplier payment values reconcile",
        sum(
            (r["RecordedPaymentValue"] for r in supplier_report),
            ZERO
        ) == recorded_payments
    )

    check(
        "Supplier outstanding balances reconcile",
        sum(
            (
                r["DiagnosticOutstandingBalance"]
                for r in supplier_report
            ),
            ZERO
        ) == outstanding_total
    )

    metrics["Approved_Suppliers"] = sum(
        int(r["IsApproved"]) == 1
        for r in supplier_report
    )

    metrics["Suppliers_With_Observed_Orders"] = sum(
        r["PurchaseOrderCount"] > 0
        for r in supplier_report
    )

    metrics["Unapproved_Supplier_Order_Count"] = sum(
        r["PurchaseOrderCount"]
        for r in supplier_report
        if int(r["IsApproved"]) != 1
    )

    metrics["Unapproved_Supplier_Commitments"] = sum(
        (
            r["RecordedCommitments"]
            for r in supplier_report
            if int(r["IsApproved"]) != 1
        ),
        ZERO
    )

    metrics["Top_5_Supplier_Concentration_Pct"] = pct(
        sum(
            (
                r["RecordedCommitments"]
                for r in supplier_report[:5]
            ),
            ZERO
        ),
        order_total
    )

    save_report(
        "306_procurement_supplier_performance.csv",
        supplier_report
    )

    # --------------------------------------------------------
    # 3.11 Monthly procurement activity
    # --------------------------------------------------------

    section("MONTHLY PROCUREMENT ACTIVITY")

    monthly = defaultdict(
        lambda: {
            "PurchaseOrderCount": 0,
            "RecordedCommitments": ZERO,
            "InvoiceCount": 0,
            "RecordedInvoiceValue": ZERO,
            "PaymentCount": 0,
            "RecordedPaymentValue": ZERO
        }
    )

    for row in orders.values():

        period = row["OrderDate"][:7]

        monthly[period]["PurchaseOrderCount"] += 1

        monthly[period]["RecordedCommitments"] += money(
            row["OrderTotal"]
        )

    for row in invoices.values():

        period = row["InvoiceDate"][:7]

        monthly[period]["InvoiceCount"] += 1

        monthly[period]["RecordedInvoiceValue"] += money(
            row["GrandTotal"]
        )

    for row in payments:

        period = row["PaymentDate"][:7]

        monthly[period]["PaymentCount"] += 1

        monthly[period]["RecordedPaymentValue"] += money(
            row["Amount"]
        )

    monthly_report = [
        {
            "Run_ID": RUN_ID,
            "ReportingPeriod": period,
            **values,
            "ReportingCurrency": "Unconfirmed",
            "BusinessApproved": False
        }
        for period, values in sorted(monthly.items())
    ]

    check(
        "Monthly purchase commitments reconcile",
        sum(
            (r["RecordedCommitments"] for r in monthly_report),
            ZERO
        ) == order_total
    )

    check(
        "Monthly invoice values reconcile",
        sum(
            (r["RecordedInvoiceValue"] for r in monthly_report),
            ZERO
        ) == invoice_total
    )

    check(
        "Monthly payment values reconcile",
        sum(
            (r["RecordedPaymentValue"] for r in monthly_report),
            ZERO
        ) == recorded_payments
    )

    save_report(
        "307_procurement_monthly_activity.csv",
        monthly_report
    )

    # --------------------------------------------------------
    # 3.12 Preliminary financial integration
    # --------------------------------------------------------

    section("PRELIMINARY GENERAL LEDGER INTEGRATION")

    ledger_schema = {
        r["name"]
        for r in connection.execute(
            'PRAGMA table_info("GLEntry")'
        )
    }

    required_ledger_columns = {
        "SourceDocumentType",
        "SourceDocumentID",
        "AccountID",
        "Debit",
        "Credit"
    }

    check(
        "General ledger integration columns available",
        required_ledger_columns.issubset(ledger_schema)
    )

    ledger_profile = []

    ledger_groups = defaultdict(
        lambda: {
            "Records": 0,
            "Debit": ZERO,
            "Credit": ZERO,
            "Documents": set()
        }
    )

    document_matches = defaultdict(set)

    for row in connection.execute(
        """
        SELECT
            SourceDocumentType,
            SourceDocumentID,
            AccountID,
            Debit,
            Credit
        FROM GLEntry
        """
    ):

        source_type = row["SourceDocumentType"]
        source_id = row["SourceDocumentID"]

        group = ledger_groups[
            (source_type, row["AccountID"])
        ]

        group["Records"] += 1

        group["Debit"] += (
            money(row["Debit"])
            if not missing(row["Debit"]) else ZERO
        )

        group["Credit"] += (
            money(row["Credit"])
            if not missing(row["Credit"]) else ZERO
        )

        if not missing(source_id):

            group["Documents"].add(source_id)

            document_matches[source_type].add(source_id)

    for (source_type, account_id), values in sorted(
        ledger_groups.items(),
        key=lambda pair: str(pair[0])
    ):

        ledger_profile.append({
            "Run_ID": RUN_ID,
            "SourceDocumentType": source_type,
            "AccountID": account_id,
            "LedgerRecords": values["Records"],
            "DistinctDocuments": len(values["Documents"]),
            "RecordedDebit": values["Debit"],
            "RecordedCredit": values["Credit"],
            "NetDebit": (
                values["Debit"] - values["Credit"]
            ),
            "BusinessMappingApproved": False
        })

    save_report(
        "308_procurement_ledger_source_profile.csv",
        ledger_profile
    )

    linkage_report = []

    for table in [
        "PurchaseOrder",
        "GoodsReceipt",
        "PurchaseInvoice",
        "DisbursementPayment"
    ]:

        key = EXPECTED_TABLES[table][2]

        source_keys = {
            r[key] for r in tables[table]
        }

        for source_type, ledger_keys in sorted(
            document_matches.items(),
            key=lambda pair: str(pair[0])
        ):

            matches = source_keys & ledger_keys

            linkage_report.append({
                "Run_ID": RUN_ID,
                "ProcurementTable": table,
                "LedgerSourceDocumentType": source_type,
                "ProcurementDocuments": len(source_keys),
                "LedgerDocuments": len(ledger_keys),
                "IdentifierMatches": len(matches),
                "DiagnosticMatchPct": pct(
                    len(matches),
                    len(source_keys)
                ),
                "SemanticMappingApproved": False,
                "FinancialReconciliationApproved": False
            })

    save_report(
        "309_procurement_ledger_linkage.csv",
        linkage_report
    )

    # --------------------------------------------------------
    # 3.13 Provisional KPI definitions
    # --------------------------------------------------------

    section("PROCUREMENT KPI DEFINITION REGISTER")

    definitions = [
        (
            "PRC01",
            "Purchase commitments",
            "PurchaseOrder",
            "Purchase order",
            "SUM(OrderTotal)",
            order_total,
            "Recorded commitments, not recognised expenditure"
        ),
        (
            "PRC02",
            "Purchase order volume",
            "PurchaseOrder",
            "Purchase order",
            "COUNT(DISTINCT PurchaseOrderID)",
            len(orders),
            "All observed order statuses included"
        ),
        (
            "PRC03",
            "Average purchase order value",
            "PurchaseOrder",
            "Purchase order",
            "SUM(OrderTotal) / COUNT(DISTINCT PurchaseOrderID)",
            metrics["Average_Purchase_Order_Value"],
            "Use unrounded numerator and denominator"
        ),
        (
            "PRC04",
            "Top five supplier concentration",
            "PurchaseOrder; Supplier",
            "Supplier",
            "Top 5 supplier commitments / total commitments * 100",
            metrics["Top_5_Supplier_Concentration_Pct"],
            "Recalculate ranking within reporting context"
        ),
        (
            "PRC05",
            "Supplier on-time delivery",
            "PurchaseOrder; PurchaseOrderLine; GoodsReceipt; GoodsReceiptLine",
            "Completed purchase order",
            "On-time completed orders / completed orders * 100",
            metrics["Diagnostic_On_Time_Delivery_Pct"],
            "Incomplete orders excluded; report separately"
        ),
        (
            "PRC06",
            "Procurement cycle time",
            "PurchaseRequisition; PurchaseOrderLine; PurchaseOrder",
            "Converted requisition",
            "AVG(first linked order date - request date)",
            metrics["Average_Procurement_Cycle_Days"],
            "Negative durations excluded and reported"
        ),
        (
            "PRC07",
            "Purchase price variance",
            "PurchaseInvoiceLine; PurchaseOrderLine",
            "Comparable invoice line",
            "SUM((invoice unit cost - PO unit cost) * invoice quantity)",
            metrics["Diagnostic_Purchase_Price_Variance"],
            "Line-rounded diagnostic; currency and UOM review required"
        ),
        (
            "PRC08",
            "Outstanding invoice balance",
            "PurchaseInvoice; DisbursementPayment",
            "Purchase invoice",
            "SUM(MAX(invoice total - eligible payments, 0))",
            outstanding_total,
            "Explicit cutoff; overpayments reported separately"
        ),
        (
            "PRC09",
            "On-time invoice settlement",
            "PurchaseInvoice; DisbursementPayment",
            "Fully settled invoice",
            "On-time settled invoices / settled invoices * 100",
            metrics["Diagnostic_On_Time_Settlement_Pct"],
            "PaymentDate basis; cleared-date policy not approved"
        )
    ]

    kpi_report = []

    for (
        kpi_id,
        name,
        source,
        grain,
        formula,
        result,
        limitation
    ) in definitions:

        kpi_report.append({
            "Run_ID": RUN_ID,
            "KPI_ID": kpi_id,
            "KPI_Name": name,
            "Source_Tables": source,
            "Analytical_Grain": grain,
            "Calculation_Formula": formula,
            "Diagnostic_Result": result,
            "Interpretation_Limit": limitation,
            "Technical_Status": (
                "Provisional"
                if result is not None else "Deferred"
            ),
            "Business_Approved": False,
            "KPI_Certified": False,
            "Currency_Confirmed": False
        })

    check(
        "Nine provisional procurement metrics defined",
        len(kpi_report) == 9
    )

    check(
        "No premature procurement KPI certification",
        not any(r["KPI_Certified"] for r in kpi_report)
    )

    save_report(
        "310_procurement_kpi_definition_register.csv",
        kpi_report
    )

    # --------------------------------------------------------
    # 3.14 Business governance
    # --------------------------------------------------------

    section("BUSINESS GOVERNANCE AND REVIEW REGISTER")

    previous_reviews = read_csv(
        VALIDATION /
        "288_procurement_review_register.csv"
    )

    governance = []

    for row in previous_reviews:

        governance.append({
            "Run_ID": RUN_ID,
            "Review_ID": row.get("Review_ID"),
            "Category": row.get("Category"),
            "Table_Name": row.get("Table_Name"),
            "Description": row.get("Description"),
            "Review_Status": "Open - Business review required",
            "Business_Approved": False
        })

    check(
        "Previous procurement review coverage",
        len(governance) == 13
    )

    additional_reviews = [
        (
            "PRC-R014",
            "Delivery measurement",
            "GoodsReceiptLine",
            "Completion date uses cumulative eligible receipts."
        ),
        (
            "PRC-R015",
            "Reporting cutoff",
            "PurchaseInvoice",
            f"Provisional dataset cutoff selected: {cutoff}."
        ),
        (
            "PRC-R016",
            "Payment timing",
            "DisbursementPayment",
            "PaymentDate used instead of ClearedDate."
        ),
        (
            "PRC-R017",
            "Supplier approval",
            "Supplier",
            "Current approval status may not represent historical status."
        ),
        (
            "PRC-R018",
            "Purchase price variance",
            "PurchaseInvoiceLine",
            "Comparable currency and unit-of-measure policy required."
        ),
        (
            "PRC-R019",
            "Financial integration",
            "GLEntry",
            "Identifier matches require account and document-type review."
        ),
        (
            "PRC-R020",
            "Metric scope",
            "All procurement tables",
            "Observed statuses included pending business inclusion rules."
        ),
        (
            "PRC-R021",
            "Evidence verification",
            "Assessment reports",
            "Prior report hashes captured; certificate hash register not independently reconciled."
        )
    ]

    for review_id, category, table, description in additional_reviews:

        governance.append({
            "Run_ID": RUN_ID,
            "Review_ID": review_id,
            "Category": category,
            "Table_Name": table,
            "Description": description,
            "Review_Status": "Open - Business review required",
            "Business_Approved": False
        })

        review(category, description, table)

    save_report(
        "311_procurement_metric_review_register.csv",
        governance
    )

    # --------------------------------------------------------
    # 3.15 Final technical reconciliation
    # --------------------------------------------------------

    section("FINAL TECHNICAL RECONCILIATION")

    connection.close()
    connection = None

    after_hash = sha256(DATABASE)

    check(
        "Production database remains byte-for-byte unchanged",
        before_hash == after_hash == EXPECTED_HASH
    )

    for row in previous_evidence:

        check(
            f"Previous evidence preserved: {row['Evidence_File']}",
            sha256(
                VALIDATION / row["Evidence_File"]
            ) == row["SHA256"]
        )

    check(
        "Previous assessment certificate preserved",
        sha256(previous_certificate_path)
        == sha256(
            ARCHIVE /
            ("previous_" + previous_certificate_path.name)
        )
    )

    check(
        "All technical validation controls passed",
        all(r["Status"] == "PASS" for r in CONTROLS)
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

    if connection is not None:
        connection.close()

    try:

        after_hash = sha256(DATABASE)

    except Exception:

        after_hash = ""

    if not before_hash or before_hash != after_hash:

        overall_passed = False


# ============================================================
# 5. VALIDATION REPORTS
# ============================================================

save_report(
    "312_procurement_metric_validation_controls.csv",
    CONTROLS,
    ["Run_ID", "Control", "Status", "Details"]
)

save_report(
    "313_procurement_metric_validation_exceptions.csv",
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
    r["Status"] == "PASS"
    for r in CONTROLS
)

failed_controls = sum(
    r["Status"] == "FAIL"
    for r in CONTROLS
)

critical_exceptions = sum(
    r["Severity"] == "Critical"
    for r in EXCEPTIONS
)

review_exceptions = sum(
    r["Severity"] == "Review"
    for r in EXCEPTIONS
)

overall_passed = (
    overall_passed
    and failed_controls == 0
    and critical_exceptions == 0
)

status = (
    "PASSED - PROCUREMENT METRIC DEFINITIONS ASSESSED"
    if overall_passed
    else "FAILED - REVIEW REQUIRED"
)

completion = datetime.now().isoformat(
    timespec="seconds"
)

summary = [
    "=" * 78,
    "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",
    "PROCUREMENT METRIC DEFINITION AND VALIDATION",
    "STAGE 4.7.4.2",
    "=" * 78,
    f"Run ID: {RUN_ID}",
    f"Previous assessment run ID: {previous_run}",
    f"Status: {status}",
    "",
    "DATABASE PRESERVATION",
    "-" * 78,
    f"Production SHA256 Before: {before_hash}",
    f"Production SHA256 After: {after_hash}",
    f"Production Unchanged: {bool(before_hash) and before_hash == after_hash}",
    "",
    "PROCUREMENT METRIC RESULTS",
    "-" * 78
]

for key, value in metrics.items():

    summary.append(
        f"{key.replace('_', ' ')}: {value}"
    )

summary.extend([
    "",
    "BUSINESS GOVERNANCE",
    "-" * 78,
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
    f"Stage 4.7.4.2 Technically Completed: {overall_passed}",
    f"Ready For Procurement SQL Preimplementation: {overall_passed}",
    f"Execution Time Seconds: {time.perf_counter() - START:.2f}",
    f"Run Archive: {ARCHIVE}",
    f"Completion Date: {completion}",
    "=" * 78
])

summary_path = (
    ARCHIVE /
    "314_procurement_metric_definition_summary.txt"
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
    "Stage": "4.7.4.2",
    "Script": "24_procurement_metric_definition.py",
    "Version": "1.0",
    "Run_ID": RUN_ID,
    "Previous_Assessment_Run_ID": previous_run,
    "Status": status,
    "Production_Database": str(DATABASE),
    "Production_SHA256_Before": before_hash,
    "Production_SHA256_After": after_hash,
    "Production_Unchanged": (
        bool(before_hash) and before_hash == after_hash
    ),
    "Validation_Controls_Assessed": len(CONTROLS),
    "Validation_Controls_Passed": passed_controls,
    "Validation_Controls_Failed": failed_controls,
    "Critical_Exceptions": critical_exceptions,
    "Review_Exceptions": review_exceptions,
    "Technical_Validation_Passed": overall_passed,
    "Stage_4_7_4_2_Technically_Completed": overall_passed,
    "Ready_For_Procurement_SQL_Preimplementation": overall_passed,
    "Business_Metric_Approval_Completed": False,
    "Procurement_KPIs_Certified": 0,
    "Enterprise_Reporting_Currency_Confirmed": False,
    "Financial_Integration_Approved": False,
    "Validation_Report_SHA256": {
        filename: sha256(path)
        for filename, path in REPORTS.items()
    },
    "Diagnostic_Metrics": metrics,
    "Completion_Date": completion
}

certificate_path = (
    ARCHIVE /
    "315_procurement_metric_definition_certificate.json"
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
    "316_procurement_metric_definition_execution.log"
)

log_path.write_text(
    "\n".join(LOG),
    encoding="utf-8"
)

REPORTS[log_path.name] = log_path


# ============================================================
# 7. CONTROLLED EVIDENCE PUBLICATION
# ============================================================

if overall_passed:

    # Refuse to overwrite any existing canonical evidence.
    # The complete run remains available in the archive.

    existing = [
        filename
        for filename in REPORTS
        if (VALIDATION / filename).exists()
    ]

    if existing:

        log("PUBLICATION BLOCKED: Existing evidence detected.")
        log(str(existing))
        log(f"New run retained in: {ARCHIVE}")

        print("\n".join(summary))

        print(
            "\nTechnical calculation passed, but canonical "
            "evidence publication was not performed."
        )

        raise SystemExit(2)

    published = []

    try:

        for filename, source in REPORTS.items():

            destination = VALIDATION / filename

            # Exclusive creation prevents silent overwrite.

            with source.open("rb") as input_file:

                with destination.open("xb") as output_file:

                    published.append(destination)

                    shutil.copyfileobj(
                        input_file,
                        output_file
                    )

            if sha256(destination) != sha256(source):

                raise RuntimeError(
                    f"Publication checksum mismatch: {filename}"
                )

        log("Procurement metric evidence published successfully")

    except Exception as error:

        for destination in published:

            destination.unlink(missing_ok=True)

        log(f"Evidence publication failed: {error}")

        log(
            "Newly published files rolled back. "
            "Archived evidence preserved."
        )

        raise SystemExit(2)

else:

    log(
        "Failed execution retained in run archive. "
        "Canonical validation evidence was not overwritten."
    )


# ============================================================
# 8. FINAL EXECUTION SUMMARY
# ============================================================

print()
print("\n".join(summary))

print(
    f"Evidence Publication Completed: {overall_passed}"
)

print(f"Archived evidence: {ARCHIVE}")

if overall_passed:

    print(
        "\nNEXT STAGE: "
        "4.7.4.3.1 - Procurement SQL Preimplementation"
    )

else:

    print(
        "\nREVIEW REQUIRED BEFORE PROCEEDING"
    )

raise SystemExit(0 if overall_passed else 1)
