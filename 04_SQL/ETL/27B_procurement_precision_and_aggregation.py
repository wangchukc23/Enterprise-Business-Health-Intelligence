"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
============================================================
Stage 4.7.4.4
Script 27B: Procurement Precision and Aggregation Standards

Version: 1.0
Database access: Read-only
Dependencies: Python standard library
============================================================
"""

from pathlib import Path
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP, getcontext
from collections import defaultdict
from contextlib import closing

import sqlite3
import hashlib
import csv
import json
import time
import traceback
import shutil


# ============================================================
# 1. CONFIGURATION
# ============================================================

getcontext().prec = 40

START_TIME = time.perf_counter()

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"

DATABASE = SQL_ROOT / "Database"

VALIDATION = SQL_ROOT / "Validation"

DOCUMENTATION = ROOT / "09_Documentation"

DEVELOPMENT = DATABASE / "Development"

PRODUCTION = DATABASE / "enterprise_business_health.db"

DATABASES = {
    "Production": PRODUCTION,
    "Finance Development":
        DEVELOPMENT / "enterprise_business_health_dev.db",
    "Sales Development":
        DEVELOPMENT / "enterprise_business_health_sales_dev.db",
    "Procurement Development":
        DEVELOPMENT / "enterprise_business_health_procurement_dev.db"
}

PREFLIGHT_RUN_ID = "20261211_055548_126535"

PREFLIGHT_DIRECTORY = (
    DATABASE
    / "Backups"
    / "Procurement_Precision_Preflight_Runs"
    / PREFLIGHT_RUN_ID
)

PREFLIGHT_CERTIFICATE = (
    PREFLIGHT_DIRECTORY
    / "procurement_precision_preflight.json"
)

PREFLIGHT_REPORT = (
    PREFLIGHT_DIRECTORY
    / "procurement_precision_preflight.txt"
)

PROMOTION_CERTIFICATE = (
    VALIDATION
    / "406_procurement_production_promotion_certificate.json"
)

ARCHIVE = (
    DATABASE
    / "Backups"
    / "Procurement_Precision_Validation_Runs"
    / RUN_ID
)

ARCHIVE.mkdir(parents=True, exist_ok=False)

CUTOFF = "2027-02-23"

INTEGER_LIMIT = 9223372036854775807

RATIO_TOLERANCE = Decimal("0.00000001")

BENCHMARK_TOLERANCE = Decimal("0.0000005")

CONTROLS = []
EXCEPTIONS = []
PREREQUISITES = []
MONETARY_RESULTS = []
QUANTITY_RESULTS = []
INTEGER_RESULTS = []
ORDER_RESULTS = []
INVOICE_RESULTS = []
PPV_RESULTS = []
BALANCE_RESULTS = []
SUPPLIER_RESULTS = []
MONTHLY_RESULTS = []
AGEING_RESULTS = []
FANOUT_RESULTS = []
KPI_RESULTS = []
AGGREGATION_REGISTER = []
KPI_CONTINUITY = []
PRESERVATION = []
LOG_LINES = []

HASHES_BEFORE = {}
HASHES_AFTER = {}
EVIDENCE_HASHES = {}
METRICS = {}
BENCHMARKS = {}

PREFLIGHT = {}

FILES = {
    "prerequisites":
        "408_procurement_precision_prerequisites.csv",
    "monetary":
        "409_procurement_monetary_precision.csv",
    "quantity":
        "410_procurement_quantity_precision.csv",
    "integer":
        "411_procurement_integer_aggregation_safety.csv",
    "orders":
        "412_procurement_order_reconciliation.csv",
    "invoices":
        "413_procurement_invoice_reconciliation.csv",
    "ppv":
        "414_procurement_price_variance_precision.csv",
    "balances":
        "415_procurement_balance_precision.csv",
    "suppliers":
        "416_procurement_supplier_aggregation.csv",
    "monthly":
        "417_procurement_monthly_aggregation.csv",
    "ageing":
        "418_procurement_ageing_aggregation.csv",
    "fanout":
        "419_procurement_aggregation_fanout.csv",
    "kpis":
        "420_procurement_kpi_calculation_validation.csv",
    "aggregation":
        "421_procurement_aggregation_standards.csv",
    "continuity":
        "422_procurement_kpi_continuity_register.csv",
    "review":
        "423_procurement_precision_review_register.csv",
    "preservation":
        "424_procurement_precision_database_preservation.csv",
    "controls":
        "425_procurement_precision_validation_controls.csv",
    "exceptions":
        "426_procurement_precision_validation_exceptions.csv",
    "summary":
        "427_procurement_precision_summary.txt",
    "certificate":
        "428_procurement_precision_certificate.json",
    "log":
        "429_procurement_precision_execution.log"
}

MONETARY_FIELDS = [
    ("PurchaseRequisition", "RequisitionID",
     "EstimatedUnitCost", "vw_prc_requisition",
     "EstimatedUnitCostMinor"),

    ("PurchaseOrder", "PurchaseOrderID",
     "OrderTotal", "vw_prc_order_header",
     "OrderTotalMinor"),

    ("PurchaseOrderLine", "POLineID",
     "UnitCost", "vw_prc_order_line",
     "UnitCostMinor"),

    ("PurchaseOrderLine", "POLineID",
     "LineTotal", "vw_prc_order_line",
     "LineTotalMinor"),

    ("GoodsReceiptLine", "GoodsReceiptLineID",
     "ExtendedStandardCost", "vw_prc_receipt_line",
     "ExtendedStandardCostMinor"),

    ("PurchaseInvoice", "PurchaseInvoiceID",
     "SubTotal", "vw_prc_invoice_header",
     "SubTotalMinor"),

    ("PurchaseInvoice", "PurchaseInvoiceID",
     "TaxAmount", "vw_prc_invoice_header",
     "TaxAmountMinor"),

    ("PurchaseInvoice", "PurchaseInvoiceID",
     "GrandTotal", "vw_prc_invoice_header",
     "GrandTotalMinor"),

    ("PurchaseInvoiceLine", "PILineID",
     "UnitCost", "vw_prc_invoice_line",
     "UnitCostMinor"),

    ("PurchaseInvoiceLine", "PILineID",
     "LineTotal", "vw_prc_invoice_line",
     "LineTotalMinor"),

    ("DisbursementPayment", "DisbursementID",
     "Amount", "vw_prc_disbursement_payment",
     "AmountMinor")
]

QUANTITY_FIELDS = [
    ("PurchaseRequisition", "Quantity"),
    ("PurchaseOrderLine", "Quantity"),
    ("GoodsReceiptLine", "QuantityReceived"),
    ("PurchaseInvoiceLine", "Quantity")
]


# ============================================================
# 2. SUPPORT FUNCTIONS
# ============================================================

def log(message):

    message = str(message)

    LOG_LINES.append(message)

    print(message, flush=True)


def section(title):

    log("\n" + "=" * 78)
    log(title)
    log("=" * 78)


def control(name, passed, details=""):

    passed = bool(passed)

    status = "PASS" if passed else "FAIL"

    CONTROLS.append({
        "Run_ID": RUN_ID,
        "Control": name,
        "Status": status,
        "Details": str(details)
    })

    log(f"{status}: {name}")

    if details:
        log(f"    {details}")

    if not passed:

        EXCEPTIONS.append({
            "Run_ID": RUN_ID,
            "Severity": "CRITICAL",
            "Category": "Validation",
            "Description": name,
            "Details": str(details)
        })

    return passed


def require(name, passed, details=""):

    if not control(name, passed, details):

        raise RuntimeError(
            f"Required validation failed: {name}"
        )


def review(category, description, details=""):

    EXCEPTIONS.append({
        "Run_ID": RUN_ID,
        "Severity": "REVIEW",
        "Category": category,
        "Description": description,
        "Details": str(details)
    })

    log(f"REVIEW: {description}")


def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()


def quote(identifier):

    return '"' + identifier.replace('"', '""') + '"'


def dec(value):

    result = Decimal(str(value))

    if not result.is_finite():

        raise ValueError(
            f"Nonfinite numeric value: {value}"
        )

    return result


def scaled(value):

    if value is None:
        return None

    result = dec(value) * 100

    if result != result.to_integral_value():

        raise ValueError(
            f"Value exceeds supported precision: {value}"
        )

    return int(result)


def round_half_up(value):

    return int(
        dec(value).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def ratio(numerator, denominator):

    if denominator == 0:
        return None

    return (
        Decimal(numerator)
        / Decimal(denominator)
        * 100
    )


def close_enough(actual, expected,
                 tolerance=RATIO_TOLERANCE):

    if actual is None or expected is None:

        return actual is None and expected is None

    return abs(
        dec(actual) - dec(expected)
    ) <= tolerance


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def write_csv(path, records, fallback_fields=None):

    fields = []

    for row in records:

        for field in row:

            if field not in fields:
                fields.append(field)

    if not fields:

        fields = fallback_fields or [
            "Run_ID",
            "Status"
        ]

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields
        )

        writer.writeheader()

        writer.writerows(records)


def scalar(connection, sql, parameters=()):

    return connection.execute(
        sql,
        parameters
    ).fetchone()[0]


def rows(connection, sql, parameters=()):

    return [
        dict(row)
        for row in connection.execute(
            sql,
            parameters
        )
    ]


def sidecars(path):

    return [
        str(path) + suffix
        for suffix in (
            "-wal",
            "-shm",
            "-journal"
        )
        if Path(str(path) + suffix).exists()
    ]


def readonly_connection():

    connection = sqlite3.connect(
        PRODUCTION.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA query_only = ON"
    )

    return connection


def verify_evidence(path, expected_hash=None):

    require(
        f"Evidence exists: {path.name}",
        path.is_file()
    )

    actual = sha256(path)

    if expected_hash is not None:

        require(
            f"Evidence checksum: {path.name}",
            actual == str(expected_hash).upper()
        )

    EVIDENCE_HASHES[str(path)] = actual

    PREREQUISITES.append({
        "Run_ID": RUN_ID,
        "Evidence": path.name,
        "Path": str(path),
        "SHA256": actual,
        "Status": "PASS"
    })


def benchmark(name, actual, expected, tolerance=0):

    passed = close_enough(
        actual,
        expected,
        Decimal(str(tolerance))
    )

    control(
        name,
        passed,
        f"Actual={actual}; Expected={expected}"
    )

    BENCHMARKS[name] = {
        "Actual": str(actual),
        "Expected": str(expected),
        "Tolerance": str(tolerance),
        "Status": "PASS" if passed else "FAIL"
    }


# ============================================================
# 3. PREREQUISITES
# ============================================================

def validate_prerequisites():

    section("PREREQUISITE AND EVIDENCE VALIDATION")

    verify_evidence(PREFLIGHT_CERTIFICATE)

    PREFLIGHT.update(
        read_json(PREFLIGHT_CERTIFICATE)
    )

    expected_fields = {
        "Run_ID": PREFLIGHT_RUN_ID,
        "Technical_Validation_Passed": True,
        "Ready_For_Script_27B": True,
        "Validation_Controls_Failed": 0,
        "Business_Metric_Approval_Completed": False,
        "Procurement_KPIs_Certified": 0,
        "Enterprise_Reporting_Currency_Confirmed": False,
        "Financial_Integration_Approved": False
    }

    for field, expected in expected_fields.items():

        require(
            f"Preflight certificate: {field}",
            PREFLIGHT.get(field) == expected
        )

    verify_evidence(
        PREFLIGHT_REPORT,
        PREFLIGHT["Preflight_Report_SHA256"]
    )

    for filename, expected_hash in (
        PREFLIGHT["Input_Evidence_SHA256"].items()
    ):

        require(
            f"Safe evidence filename: {filename}",
            Path(filename).name == filename
        )

        verify_evidence(
            VALIDATION / filename,
            expected_hash
        )

    verify_evidence(PROMOTION_CERTIFICATE)

    promotion = read_json(
        PROMOTION_CERTIFICATE
    )

    require(
        "Production promotion successfully completed",
        promotion.get(
            "Production_Promotion_Successful"
        ) is True
    )

    require(
        "Promotion evidence publication completed",
        promotion.get(
            "Evidence_Publication_Completed"
        ) is True
    )

    require(
        "Promotion ready for procurement precision",
        promotion.get(
            "Ready_For_Procurement_Precision_And_Aggregation"
        ) is True
    )

    require(
        "Preflight database hashes are consistent",
        PREFLIGHT["Database_SHA256_Before"]
        == PREFLIGHT["Database_SHA256_After"]
    )

    for name, path in DATABASES.items():

        require(
            f"{name}: database exists",
            path.is_file()
        )

        require(
            f"{name}: no SQLite sidecars",
            not sidecars(path)
        )

        HASHES_BEFORE[name] = sha256(path)

        require(
            f"{name}: certified checksum",
            HASHES_BEFORE[name]
            == PREFLIGHT["Database_SHA256_After"][name]
        )

        require(
            f"{name}: promotion checksum",
            HASHES_BEFORE[name]
            == promotion["Database_SHA256_After"][name]
        )

    METRICS["Previous_Evidence_Files_Verified"] = (
        len(EVIDENCE_HASHES)
    )


# ============================================================
# 4. PRODUCTION STRUCTURE
# ============================================================

def validate_production(connection):

    section("PRODUCTION DATABASE STRUCTURE")

    require(
        "Production integrity check",
        scalar(
            connection,
            "PRAGMA integrity_check"
        ) == "ok"
    )

    require(
        "Zero foreign key violations",
        not connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()
    )

    table_count = scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        """
    )

    view_count = scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM sqlite_master
        WHERE type = 'view'
        """
    )

    require(
        "85 production tables",
        table_count == 85
    )

    require(
        "48 production analytical views",
        view_count == 48
    )

    schemas = PREFLIGHT["View_Schemas"]

    require(
        "20 certified procurement schemas",
        len(schemas) == 20
    )

    actual_views = {
        row[0]
        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
              AND name GLOB 'vw_prc_*'
            """
        )
    }

    require(
        "Exact procurement view inventory",
        actual_views == set(schemas)
    )

    total_records = 0
    total_columns = 0

    for view, specification in schemas.items():

        actual_columns = [
            row["name"]
            for row in connection.execute(
                f"PRAGMA table_info({quote(view)})"
            )
        ]

        expected_columns = [
            row["Column"]
            for row in specification["Columns"]
        ]

        require(
            f"{view}: exact schema preservation",
            actual_columns == expected_columns
        )

        actual_sql = scalar(
            connection,
            """
            SELECT sql
            FROM sqlite_master
            WHERE type = 'view'
              AND name = ?
            """,
            (view,)
        )

        require(
            f"{view}: SQL definition preserved",
            actual_sql == specification["SQL_Definition"]
        )

        count = scalar(
            connection,
            f"SELECT COUNT(*) FROM {quote(view)}"
        )

        require(
            f"{view}: record count",
            count == specification["Records"]
        )

        if "BusinessApproved" in actual_columns:

            require(
                f"{view}: business approval remains provisional",
                scalar(
                    connection,
                    f"""
                    SELECT COUNT(*)
                    FROM {quote(view)}
                    WHERE BusinessApproved IS NOT 0
                    """
                ) == 0
            )

        if "ReportingCurrency" in actual_columns:

            require(
                f"{view}: reporting currency remains unconfirmed",
                scalar(
                    connection,
                    f"""
                    SELECT COUNT(*)
                    FROM {quote(view)}
                    WHERE ReportingCurrency IS NOT 'Unconfirmed'
                    """
                ) == 0
            )

        total_records += count

        total_columns += len(actual_columns)

    require(
        "438170 procurement analytical records",
        total_records == 438170
    )

    METRICS.update({
        "Production_Tables": table_count,
        "Production_Views": view_count,
        "Procurement_Views": len(schemas),
        "Procurement_View_Records": total_records,
        "Procurement_View_Columns": total_columns
    })


# ============================================================
# 5. MONETARY PRECISION
# ============================================================

def validate_monetary_precision(connection):

    section("EXACT MONETARY PRECISION")

    previous = {
        (row["Table"], row["Column"]): row
        for row in PREFLIGHT["Monetary_Results"]
    }

    total_values = 0
    total_mismatches = 0

    for table, key, field, view, minor_field in MONETARY_FIELDS:

        source_values = {
            row[0]: scaled(row[1])
            for row in connection.execute(
                f"""
                SELECT {quote(key)}, {quote(field)}
                FROM {quote(table)}
                """
            )
        }

        actual_values = {}

        duplicate_keys = 0

        invalid_types = 0

        for identifier, value in connection.execute(
            f"""
            SELECT {quote(key)}, {quote(minor_field)}
            FROM {quote(view)}
            """
        ):

            if identifier in actual_values:
                duplicate_keys += 1

            if value is not None and type(value) is not int:
                invalid_types += 1

            actual_values[identifier] = value

        mismatches = sum(
            source_values[key] != actual_values.get(key)
            for key in source_values
        )

        populated = [
            value
            for value in source_values.values()
            if value is not None
        ]

        expected_total = sum(populated)

        actual_total = sum(
            value
            for value in actual_values.values()
            if value is not None
        )

        absolute_total = sum(
            abs(value)
            for value in populated
        )

        sql_total = scalar(
            connection,
            f"""
            SELECT SUM({quote(minor_field)})
            FROM {quote(view)}
            """
        )

        control(
            f"{table}.{field}: identical analytical keys",
            source_values.keys() == actual_values.keys()
        )

        control(
            f"{table}.{field}: no duplicate keys",
            duplicate_keys == 0
        )

        control(
            f"{table}.{field}: integer storage",
            invalid_types == 0
        )

        control(
            f"{table}.{field}: row-level exactness",
            mismatches == 0
        )

        control(
            f"{table}.{field}: aggregate exactness",
            expected_total == actual_total == sql_total
        )

        control(
            f"{table}.{field}: previous preflight reconciliation",
            expected_total
            == previous[(table, field)]["Exact_Minor_Total"]
        )

        control(
            f"{table}.{field}: integer overflow safety",
            absolute_total <= INTEGER_LIMIT
        )

        MONETARY_RESULTS.append({
            "Run_ID": RUN_ID,
            "Source_Table": table,
            "Source_Column": field,
            "Analytical_View": view,
            "Minor_Unit_Column": minor_field,
            "Populated_Values": len(populated),
            "Null_Values": len(source_values) - len(populated),
            "Exact_Minor_Total": expected_total,
            "Analytical_Minor_Total": actual_total,
            "SQLite_Minor_Total": sql_total,
            "Absolute_Minor_Total": absolute_total,
            "Row_Mismatches": mismatches,
            "Invalid_Storage_Types": invalid_types,
            "Reporting_Currency": "Unconfirmed",
            "Business_Approved": False
        })

        total_values += len(populated)

        total_mismatches += mismatches

    require(
        "11 monetary fields validated",
        len(MONETARY_RESULTS) == 11
    )

    require(
        "365512 monetary values independently validated",
        total_values == 365512
    )

    require(
        "Zero monetary row mismatches",
        total_mismatches == 0
    )

    METRICS.update({
        "Monetary_Fields_Validated": 11,
        "Monetary_Values_Validated": total_values,
        "Monetary_Row_Mismatches": total_mismatches
    })


# ============================================================
# 6. QUANTITY PRECISION
# ============================================================

def validate_quantity_precision(connection):

    section("QUANTITY PRECISION AND UNIT RESTRICTIONS")

    total_values = 0
    total_mismatches = 0

    for table, field in QUANTITY_FIELDS:

        populated = 0
        nulls = 0
        mismatches = 0
        maximum_scale = 0
        exact_total = 0
        sql_total = 0
        absolute_total = 0

        for raw, sql_value in connection.execute(
            f"""
            SELECT
                {quote(field)},
                CAST(
                    ROUND(
                        CAST({quote(field)} AS REAL) * 100,
                        0
                    ) AS INTEGER
                )
            FROM {quote(table)}
            """
        ):

            if raw is None:

                nulls += 1

                if sql_value is not None:
                    mismatches += 1

                continue

            expected = scaled(raw)

            maximum_scale = max(
                maximum_scale,
                max(0, -dec(raw).as_tuple().exponent)
            )

            populated += 1

            exact_total += expected

            absolute_total += abs(expected)

            if sql_value is not None:
                sql_total += sql_value

            if expected != sql_value:
                mismatches += 1

        control(
            f"{table}.{field}: exact quantity conversion",
            mismatches == 0
        )

        control(
            f"{table}.{field}: diagnostic scaled sum",
            exact_total == sql_total
        )

        control(
            f"{table}.{field}: integer overflow safety",
            absolute_total <= INTEGER_LIMIT
        )

        QUANTITY_RESULTS.append({
            "Run_ID": RUN_ID,
            "Table": table,
            "Column": field,
            "Populated_Values": populated,
            "Null_Values": nulls,
            "Maximum_Observed_Scale": maximum_scale,
            "Quantity_Multiplier": 100,
            "Diagnostic_Scaled_Total": exact_total,
            "SQLite_Scaled_Total": sql_total,
            "Conversion_Mismatches": mismatches,
            "Cross_Item_Aggregation_Approved": False,
            "Interpretation":
                "Technical reconciliation only; mixed units"
        })

        total_values += populated

        total_mismatches += mismatches

    require(
        "120451 populated quantity values validated",
        total_values == 120451
    )

    require(
        "Zero quantity conversion mismatches",
        total_mismatches == 0
    )

    # Independently reconstruct receipt quantities at PO-line grain.

    order_lines = {
        row["POLineID"]: row
        for row in rows(
            connection,
            """
            SELECT
                l.POLineID,
                l.PurchaseOrderID,
                l.ItemID,
                l.Quantity,
                o.OrderDate
            FROM PurchaseOrderLine l
            JOIN PurchaseOrder o
              ON o.PurchaseOrderID = l.PurchaseOrderID
            """
        )
    }

    receipt_totals = defaultdict(int)

    for row in rows(
        connection,
        """
        SELECT
            l.POLineID,
            l.ItemID,
            l.QuantityReceived,
            h.PurchaseOrderID,
            h.ReceiptDate
        FROM GoodsReceiptLine l
        JOIN GoodsReceipt h
          ON h.GoodsReceiptID = l.GoodsReceiptID
        """
    ):

        order = order_lines.get(
            row["POLineID"]
        )

        if order is None:
            continue

        eligible = (
            row["ItemID"] == order["ItemID"]
            and row["PurchaseOrderID"]
            == order["PurchaseOrderID"]
            and row["ReceiptDate"] >= order["OrderDate"]
        )

        if eligible:

            receipt_totals[row["POLineID"]] += scaled(
                row["QuantityReceived"]
            )

    fulfilment_mismatches = 0
    fulfilment_records = 0

    for row in rows(
        connection,
        """
        SELECT
            POLineID,
            OrderedQuantityScaled,
            ReceivedQuantityScaled
        FROM vw_prc_order_fulfilment
        """
    ):

        identifier = row["POLineID"]

        expected_order = scaled(
            order_lines[identifier]["Quantity"]
        )

        expected_receipt = receipt_totals[identifier]

        if (
            row["OrderedQuantityScaled"] != expected_order
            or row["ReceivedQuantityScaled"] != expected_receipt
        ):

            fulfilment_mismatches += 1

        fulfilment_records += 1

    require(
        "24842 fulfilment quantity records validated",
        fulfilment_records == 24842
    )

    require(
        "Zero fulfilment quantity mismatches",
        fulfilment_mismatches == 0
    )

    review(
        "Quantity aggregation",
        "Enterprise-wide mixed-item quantity totals are not approved",
        "Use compatible item and unit-of-measure groups only."
    )

    METRICS.update({
        "Quantity_Fields_Validated": len(QUANTITY_FIELDS),
        "Quantity_Values_Validated": total_values,
        "Quantity_Conversion_Mismatches": total_mismatches,
        "Fulfilment_Quantity_Records_Validated":
            fulfilment_records,
        "Fulfilment_Quantity_Mismatches":
            fulfilment_mismatches
    })


# ============================================================
# 7. INTEGER AGGREGATION SAFETY
# ============================================================

def validate_integer_safety(connection):

    section("INTEGER AGGREGATION SAFETY")

    for view, schema in PREFLIGHT["View_Schemas"].items():

        for column in schema["Columns"]:

            field = column["Column"]

            if not (
                field.endswith("Minor")
                or field.endswith("Scaled")
                or field == "VarianceNumerator"
            ):

                continue

            # This is a ratio, not an integer-valued amount.

            if field == "AverageOrderValueMinor":
                continue

            populated = 0
            nulls = 0
            invalid_types = 0
            absolute_total = 0
            exact_total = 0
            maximum_absolute_value = 0

            for row in connection.execute(
                f"""
                SELECT {quote(field)}
                FROM {quote(view)}
                """
            ):

                value = row[0]

                if value is None:

                    nulls += 1

                    continue

                populated += 1

                if type(value) is not int:

                    invalid_types += 1

                    continue

                exact_total += value

                absolute_total += abs(value)

                maximum_absolute_value = max(
                    maximum_absolute_value,
                    abs(value)
                )

            safe = (
                invalid_types == 0
                and absolute_total <= INTEGER_LIMIT
            )

            control(
                f"{view}.{field}: integer safety",
                safe
            )

            INTEGER_RESULTS.append({
                "Run_ID": RUN_ID,
                "View": view,
                "Column": field,
                "Populated_Values": populated,
                "Null_Values": nulls,
                "Invalid_Integer_Types": invalid_types,
                "Exact_Total": exact_total,
                "Absolute_Total": absolute_total,
                "Maximum_Absolute_Value":
                    maximum_absolute_value,
                "SQLite_Integer_Limit": INTEGER_LIMIT,
                "Safe_For_Technical_Summation": safe,
                "Business_Aggregation_Approved": False
            })

    require(
        "Calculated integer field register populated",
        bool(INTEGER_RESULTS)
    )

    METRICS["Integer_Fields_Assessed"] = len(
        INTEGER_RESULTS
    )


# ============================================================
# 8. PURCHASE ORDER RECONCILIATION
# ============================================================

def validate_purchase_orders(connection):

    section("PURCHASE ORDER RECONCILIATION")

    line_totals = defaultdict(int)
    line_counts = defaultdict(int)

    formula_mismatches = 0

    for row in rows(
        connection,
        """
        SELECT
            PurchaseOrderID,
            Quantity,
            UnitCost,
            LineTotal
        FROM PurchaseOrderLine
        """
    ):

        identifier = row["PurchaseOrderID"]

        recorded = scaled(row["LineTotal"])

        calculated = round_half_up(
            dec(row["Quantity"])
            * dec(row["UnitCost"])
            * 100
        )

        if calculated != recorded:

            formula_mismatches += 1

        line_totals[identifier] += recorded

        line_counts[identifier] += 1

    header_mismatches = 0
    total_commitments = 0

    for row in rows(
        connection,
        """
        SELECT PurchaseOrderID, OrderTotal
        FROM PurchaseOrder
        """
    ):

        identifier = row["PurchaseOrderID"]

        header_total = scaled(row["OrderTotal"])

        line_total = line_totals[identifier]

        difference = header_total - line_total

        if difference != 0:

            header_mismatches += 1

        total_commitments += header_total

        ORDER_RESULTS.append({
            "Run_ID": RUN_ID,
            "PurchaseOrderID": identifier,
            "Order_Line_Count": line_counts[identifier],
            "Header_Total_Minor": header_total,
            "Line_Total_Minor": line_total,
            "Difference_Minor": difference,
            "Status":
                "PASS" if difference == 0 else "FAIL"
        })

    benchmark(
        "Purchase order records",
        len(ORDER_RESULTS),
        18832
    )

    benchmark(
        "Purchase order header mismatches",
        header_mismatches,
        0
    )

    benchmark(
        "Recorded commitments minor units",
        total_commitments,
        5395414552
    )

    benchmark(
        "Previously identified order line formula differences",
        formula_mismatches,
        86
    )

    review(
        "Source monetary formula",
        "86 purchase order lines differ from quantity multiplied by unit cost",
        "Preserve recorded LineTotal; do not overwrite source values."
    )

    METRICS.update({
        "Purchase_Order_Records_Reconciled":
            len(ORDER_RESULTS),
        "Purchase_Order_Header_Mismatches":
            header_mismatches,
        "Purchase_Order_Line_Formula_Differences":
            formula_mismatches,
        "Recorded_Commitments_Minor":
            total_commitments
    })


# ============================================================
# 9. PURCHASE INVOICE RECONCILIATION
# ============================================================

def validate_purchase_invoices(connection):

    section("PURCHASE INVOICE RECONCILIATION")

    line_totals = defaultdict(int)
    line_counts = defaultdict(int)

    formula_mismatches = 0

    for row in rows(
        connection,
        """
        SELECT
            PurchaseInvoiceID,
            Quantity,
            UnitCost,
            LineTotal
        FROM PurchaseInvoiceLine
        """
    ):

        identifier = row["PurchaseInvoiceID"]

        recorded = scaled(row["LineTotal"])

        calculated = round_half_up(
            dec(row["Quantity"])
            * dec(row["UnitCost"])
            * 100
        )

        if calculated != recorded:

            formula_mismatches += 1

        line_totals[identifier] += recorded

        line_counts[identifier] += 1

    subtotal_mismatches = 0
    grand_total_mismatches = 0

    subtotal_sum = 0
    tax_sum = 0
    grand_total_sum = 0

    for row in rows(
        connection,
        """
        SELECT
            PurchaseInvoiceID,
            SubTotal,
            TaxAmount,
            GrandTotal
        FROM PurchaseInvoice
        """
    ):

        identifier = row["PurchaseInvoiceID"]

        subtotal = scaled(row["SubTotal"])

        tax = scaled(row["TaxAmount"])

        grand_total = scaled(row["GrandTotal"])

        line_total = line_totals[identifier]

        subtotal_difference = subtotal - line_total

        grand_total_difference = (
            grand_total - subtotal - tax
        )

        if subtotal_difference != 0:
            subtotal_mismatches += 1

        if grand_total_difference != 0:
            grand_total_mismatches += 1

        subtotal_sum += subtotal
        tax_sum += tax
        grand_total_sum += grand_total

        INVOICE_RESULTS.append({
            "Run_ID": RUN_ID,
            "PurchaseInvoiceID": identifier,
            "Invoice_Line_Count": line_counts[identifier],
            "Recorded_Subtotal_Minor": subtotal,
            "Invoice_Line_Total_Minor": line_total,
            "Tax_Minor": tax,
            "Grand_Total_Minor": grand_total,
            "Subtotal_Difference_Minor":
                subtotal_difference,
            "Grand_Total_Difference_Minor":
                grand_total_difference,
            "Status":
                "PASS"
                if subtotal_difference == 0
                and grand_total_difference == 0
                else "FAIL"
        })

    benchmark(
        "Purchase invoice records",
        len(INVOICE_RESULTS),
        40204
    )

    benchmark(
        "Invoice subtotal mismatches",
        subtotal_mismatches,
        0
    )

    benchmark(
        "Invoice grand total mismatches",
        grand_total_mismatches,
        0
    )

    benchmark(
        "Invoice subtotal minor units",
        subtotal_sum,
        5630472449
    )

    benchmark(
        "Invoice tax minor units",
        tax_sum,
        15658838
    )

    benchmark(
        "Invoice grand total minor units",
        grand_total_sum,
        5646131287
    )

    benchmark(
        "Previously identified invoice line formula differences",
        formula_mismatches,
        144
    )

    review(
        "Source monetary formula",
        "144 invoice lines differ from quantity multiplied by unit cost",
        "Recorded line totals remain authoritative for technical reconciliation."
    )

    METRICS.update({
        "Purchase_Invoice_Records_Reconciled":
            len(INVOICE_RESULTS),
        "Invoice_Subtotal_Mismatches":
            subtotal_mismatches,
        "Invoice_Grand_Total_Mismatches":
            grand_total_mismatches,
        "Invoice_Line_Formula_Differences":
            formula_mismatches,
        "Recorded_Invoice_Grand_Total_Minor":
            grand_total_sum
    })


# ============================================================
# 10. PURCHASE PRICE VARIANCE
# ============================================================

def validate_price_variance(connection):

    section("PURCHASE PRICE VARIANCE PRECISION")

    source = {
        row["PILineID"]: row
        for row in rows(
            connection,
            """
            SELECT
                i.PILineID,
                i.Quantity,
                i.UnitCost AS InvoiceUnitCost,
                o.UnitCost AS OrderUnitCost,

                CASE
                    WHEN o.POLineID IS NOT NULL
                     AND i.ItemID = o.ItemID
                     AND h.SupplierID = p.SupplierID
                     AND h.PurchaseOrderID = o.PurchaseOrderID
                    THEN 1 ELSE 0
                END AS Comparable

            FROM PurchaseInvoiceLine i

            JOIN PurchaseInvoice h
              ON h.PurchaseInvoiceID = i.PurchaseInvoiceID

            LEFT JOIN PurchaseOrderLine o
              ON o.POLineID = i.POLineID

            LEFT JOIN PurchaseOrder p
              ON p.PurchaseOrderID = o.PurchaseOrderID
            """
        )
    }

    comparable_count = 0
    mismatches = 0
    total_variance = 0

    unrounded_total = Decimal("0")

    for row in rows(
        connection,
        """
        SELECT
            PILineID,
            ComparablePrice,
            QuantityScaled,
            VarianceNumerator,
            PurchasePriceVarianceMinor
        FROM vw_prc_purchase_price_variance
        """
    ):

        original = source[row["PILineID"]]

        comparable = original["Comparable"]

        expected_quantity = scaled(
            original["Quantity"]
        )

        expected_numerator = None
        expected_variance = None

        if comparable == 1:

            comparable_count += 1

            unit_difference = (
                scaled(original["InvoiceUnitCost"])
                - scaled(original["OrderUnitCost"])
            )

            expected_numerator = (
                unit_difference * expected_quantity
            )

            unrounded = (
                Decimal(expected_numerator) / 100
            )

            expected_variance = round_half_up(
                unrounded
            )

            unrounded_total += unrounded

            total_variance += expected_variance

        passed = (
            row["ComparablePrice"] == comparable
            and row["QuantityScaled"] == expected_quantity
            and row["VarianceNumerator"] == expected_numerator
            and row["PurchasePriceVarianceMinor"]
            == expected_variance
        )

        if not passed:
            mismatches += 1

        PPV_RESULTS.append({
            "Run_ID": RUN_ID,
            "PILineID": row["PILineID"],
            "Comparable_Price": comparable,
            "Expected_Quantity_Scaled": expected_quantity,
            "Expected_Variance_Numerator":
                expected_numerator,
            "Actual_Variance_Numerator":
                row["VarianceNumerator"],
            "Expected_PPV_Minor": expected_variance,
            "Actual_PPV_Minor":
                row["PurchasePriceVarianceMinor"],
            "Status": "PASS" if passed else "FAIL"
        })

    benchmark(
        "Price variance records",
        len(PPV_RESULTS),
        40648
    )

    benchmark(
        "Comparable price lines",
        comparable_count,
        40293
    )

    benchmark(
        "Price variance calculation mismatches",
        mismatches,
        0
    )

    benchmark(
        "Purchase price variance minor units",
        total_variance,
        25657720
    )

    rounded_aggregate = round_half_up(
        unrounded_total
    )

    rounding_difference = (
        total_variance - rounded_aggregate
    )

    review(
        "Price variance rounding",
        "Purchase price variance uses line-level rounding",
        f"Line-rounded total={total_variance}; "
        f"Aggregate-rounded total={rounded_aggregate}; "
        f"Difference={rounding_difference} minor units."
    )

    METRICS.update({
        "PPV_Records_Validated": len(PPV_RESULTS),
        "Comparable_Price_Lines": comparable_count,
        "PPV_Calculation_Mismatches": mismatches,
        "Purchase_Price_Variance_Minor": total_variance,
        "PPV_Aggregate_Rounding_Difference_Minor":
            rounding_difference
    })


# ============================================================
# 11. PAYMENT ALLOCATION AND INVOICE BALANCES
# ============================================================

def validate_invoice_balances(connection):

    section("PAYMENT ALLOCATION AND INVOICE BALANCES")

    invoices = {
        row["PurchaseInvoiceID"]: row
        for row in rows(
            connection,
            """
            SELECT
                PurchaseInvoiceID,
                SupplierID,
                InvoiceDate,
                DueDate,
                GrandTotal
            FROM PurchaseInvoice
            """
        )
    }

    payments = defaultdict(list)

    payment_total = 0
    eligible_total = 0

    for row in rows(
        connection,
        """
        SELECT
            DisbursementID,
            PurchaseInvoiceID,
            SupplierID,
            PaymentDate,
            Amount
        FROM DisbursementPayment
        """
    ):

        amount = scaled(row["Amount"])

        payment_total += amount

        invoice = invoices.get(
            row["PurchaseInvoiceID"]
        )

        eligible = (
            invoice is not None
            and row["SupplierID"] == invoice["SupplierID"]
            and row["PaymentDate"] >= invoice["InvoiceDate"]
            and row["PaymentDate"] <= CUTOFF
        )

        if eligible:

            eligible_total += amount

            payments[row["PurchaseInvoiceID"]].append(
                (
                    row["PaymentDate"],
                    row["DisbursementID"],
                    amount
                )
            )

    outstanding_total = 0
    overdue_total = 0
    excess_total = 0

    settled_count = 0
    ontime_count = 0

    mismatches = 0

    for row in rows(
        connection,
        "SELECT * FROM vw_prc_invoice_balance"
    ):

        identifier = row["PurchaseInvoiceID"]

        invoice = invoices[identifier]

        amount = scaled(invoice["GrandTotal"])

        allocations = sorted(
            payments[identifier]
        )

        allocated = sum(
            payment[2]
            for payment in allocations
        )

        signed = amount - allocated

        outstanding = max(signed, 0)

        excess = max(-signed, 0)

        settlement_date = None
        running = 0

        for payment_date, payment_id, value in allocations:

            running += value

            if (
                settlement_date is None
                and running >= amount
            ):

                settlement_date = payment_date

        overdue_days = 0

        if outstanding > 0:

            if invoice["DueDate"] is not None:

                overdue_days = max(
                    (
                        datetime.fromisoformat(CUTOFF)
                        - datetime.fromisoformat(
                            invoice["DueDate"]
                        )
                    ).days,
                    0
                )

            else:

                overdue_days = None

        if outstanding == 0:

            bucket = "Settled"

        elif invoice["DueDate"] is None:

            bucket = "Unknown due date"

        elif overdue_days == 0:

            bucket = "Not overdue"

        elif overdue_days <= 30:

            bucket = "1-30"

        elif overdue_days <= 60:

            bucket = "31-60"

        elif overdue_days <= 90:

            bucket = "61-90"

        else:

            bucket = "Over 90"

        ontime = None

        if settlement_date is not None:

            settled_count += 1

            ontime = int(
                invoice["DueDate"] is not None
                and settlement_date <= invoice["DueDate"]
            )

            ontime_count += ontime

        expected = {
            "InvoiceAmountMinor": amount,
            "EligiblePaymentCount": len(allocations),
            "AllocatedPaymentMinor": allocated,
            "SignedBalanceMinor": signed,
            "OutstandingBalanceMinor": outstanding,
            "ExcessPaymentMinor": excess,
            "SettlementDate": settlement_date,
            "OnTimeSettlement": ontime,
            "OverdueDays": overdue_days,
            "AgeingBucket": bucket,
            "ReportingCutoff": CUTOFF
        }

        differing_fields = [
            field
            for field, value in expected.items()
            if row[field] != value
        ]

        passed = not differing_fields

        if not passed:
            mismatches += 1

        outstanding_total += outstanding

        excess_total += excess

        if overdue_days is not None and overdue_days > 0:

            overdue_total += outstanding

        BALANCE_RESULTS.append({
            "Run_ID": RUN_ID,
            "PurchaseInvoiceID": identifier,
            "Invoice_Amount_Minor": amount,
            "Allocated_Payment_Minor": allocated,
            "Signed_Balance_Minor": signed,
            "Outstanding_Balance_Minor": outstanding,
            "Excess_Payment_Minor": excess,
            "Settlement_Date": settlement_date,
            "On_Time_Settlement": ontime,
            "Ageing_Bucket": bucket,
            "Reporting_Cutoff": CUTOFF,
            "Mismatch_Fields": "|".join(differing_fields),
            "Status": "PASS" if passed else "FAIL"
        })

    benchmark(
        "Invoice balance records",
        len(BALANCE_RESULTS),
        40204
    )

    benchmark(
        "Invoice balance mismatches",
        mismatches,
        0
    )

    benchmark(
        "Recorded payment minor units",
        payment_total,
        5195154450
    )

    benchmark(
        "Eligible allocated payments minor units",
        eligible_total,
        5195154450
    )

    benchmark(
        "Outstanding invoice balance minor units",
        outstanding_total,
        450976837
    )

    benchmark(
        "Overdue invoice balance minor units",
        overdue_total,
        440536291
    )

    benchmark(
        "Excess payment minor units",
        excess_total,
        0
    )

    benchmark(
        "Settled invoices",
        settled_count,
        36980
    )

    benchmark(
        "On-time settled invoices",
        ontime_count,
        12890
    )

    invoice_total = sum(
        scaled(row["GrandTotal"])
        for row in invoices.values()
    )

    require(
        "Invoice balance accounting equation",
        invoice_total - eligible_total
        == outstanding_total - excess_total
    )

    METRICS.update({
        "Invoice_Balance_Records_Validated":
            len(BALANCE_RESULTS),
        "Invoice_Balance_Mismatches": mismatches,
        "Recorded_Payments_Minor": payment_total,
        "Eligible_Payments_Minor": eligible_total,
        "Outstanding_Balance_Minor": outstanding_total,
        "Overdue_Balance_Minor": overdue_total,
        "Excess_Payment_Minor": excess_total,
        "Settled_Invoices": settled_count,
        "On_Time_Settled_Invoices": ontime_count,
        "Reporting_Cutoff": CUTOFF
    })


# ============================================================
# 12. SUPPLIER AGGREGATION
# ============================================================

def validate_supplier_aggregation(connection):

    section("SUPPLIER AGGREGATION VALIDATION")

    expected = defaultdict(
        lambda: defaultdict(int)
    )

    for row in rows(
        connection,
        """
        SELECT SupplierID, OrderTotal
        FROM PurchaseOrder
        """
    ):

        group = expected[row["SupplierID"]]

        group["PurchaseOrderCount"] += 1

        group["RecordedCommitmentsMinor"] += scaled(
            row["OrderTotal"]
        )

    for row in rows(
        connection,
        """
        SELECT
            SupplierID,
            AllLinesCompleted,
            OnTimeDelivery
        FROM vw_prc_delivery_performance
        """
    ):

        group = expected[row["SupplierID"]]

        group["CompletedOrders"] += row[
            "AllLinesCompleted"
        ]

        group["OnTimeCompletedOrders"] += int(
            row["OnTimeDelivery"] == 1
        )

    for row in rows(
        connection,
        """
        SELECT SupplierID, GrandTotal
        FROM PurchaseInvoice
        """
    ):

        group = expected[row["SupplierID"]]

        group["InvoiceCount"] += 1

        group["RecordedInvoiceValueMinor"] += scaled(
            row["GrandTotal"]
        )

    for row in rows(
        connection,
        """
        SELECT SupplierID, Amount
        FROM DisbursementPayment
        """
    ):

        group = expected[row["SupplierID"]]

        group["PaymentCount"] += 1

        group["RecordedPaymentValueMinor"] += scaled(
            row["Amount"]
        )

    for row in rows(
        connection,
        """
        SELECT
            SupplierID,
            OutstandingBalanceMinor,
            ExcessPaymentMinor,
            SettlementDate,
            OnTimeSettlement
        FROM vw_prc_invoice_balance
        """
    ):

        group = expected[row["SupplierID"]]

        group["OutstandingBalanceMinor"] += row[
            "OutstandingBalanceMinor"
        ]

        group["ExcessPaymentMinor"] += row[
            "ExcessPaymentMinor"
        ]

        group["SettledInvoices"] += int(
            row["SettlementDate"] is not None
        )

        group["OnTimeSettledInvoices"] += int(
            row["OnTimeSettlement"] == 1
        )

    additive_fields = [
        "PurchaseOrderCount",
        "RecordedCommitmentsMinor",
        "CompletedOrders",
        "OnTimeCompletedOrders",
        "InvoiceCount",
        "RecordedInvoiceValueMinor",
        "PaymentCount",
        "RecordedPaymentValueMinor",
        "OutstandingBalanceMinor",
        "ExcessPaymentMinor",
        "SettledInvoices",
        "OnTimeSettledInvoices"
    ]

    total_commitments = sum(
        group["RecordedCommitmentsMinor"]
        for group in expected.values()
    )

    mismatches = 0
    supplier_count = 0

    for row in rows(
        connection,
        "SELECT * FROM vw_prc_supplier_performance"
    ):

        identifier = row["SupplierID"]

        group = expected[identifier]

        for field in additive_fields:

            passed = row[field] == group[field]

            if not passed:
                mismatches += 1

            SUPPLIER_RESULTS.append({
                "Run_ID": RUN_ID,
                "SupplierID": identifier,
                "Measure": field,
                "Expected_Value": group[field],
                "Actual_Value": row[field],
                "Status": "PASS" if passed else "FAIL"
            })

        ratios = {
            "CommitmentSharePct": ratio(
                group["RecordedCommitmentsMinor"],
                total_commitments
            ),

            "DiagnosticOnTimeDeliveryPct": ratio(
                group["OnTimeCompletedOrders"],
                group["CompletedOrders"]
            ),

            "DiagnosticOnTimeSettlementPct": ratio(
                group["OnTimeSettledInvoices"],
                group["SettledInvoices"]
            )
        }

        for field, expected_value in ratios.items():

            passed = close_enough(
                row[field],
                expected_value
            )

            if not passed:
                mismatches += 1

            SUPPLIER_RESULTS.append({
                "Run_ID": RUN_ID,
                "SupplierID": identifier,
                "Measure": field,
                "Expected_Value": expected_value,
                "Actual_Value": row[field],
                "Status": "PASS" if passed else "FAIL"
            })

        supplier_count += 1

    benchmark(
        "Supplier aggregation records",
        supplier_count,
        110
    )

    benchmark(
        "Supplier aggregation mismatches",
        mismatches,
        0
    )

    benchmark(
        "Supplier measure comparisons",
        len(SUPPLIER_RESULTS),
        1650
    )

    for field in additive_fields:

        expected_total = sum(
            group[field]
            for group in expected.values()
        )

        actual_total = scalar(
            connection,
            f"""
            SELECT SUM({quote(field)})
            FROM vw_prc_supplier_performance
            """
        )

        control(
            f"Supplier total reconciliation: {field}",
            expected_total == actual_total
        )

    METRICS.update({
        "Supplier_Records_Validated": supplier_count,
        "Supplier_Measure_Comparisons":
            len(SUPPLIER_RESULTS),
        "Supplier_Aggregation_Mismatches": mismatches
    })


# ============================================================
# 13. MONTHLY AGGREGATION
# ============================================================

def validate_monthly_aggregation(connection):

    section("MONTHLY AGGREGATION VALIDATION")

    orders = defaultdict(
        lambda: {
            "PurchaseOrderCount": 0,
            "RecordedCommitmentsMinor": 0,
            "Suppliers": set()
        }
    )

    invoices = defaultdict(
        lambda: defaultdict(int)
    )

    payments = defaultdict(
        lambda: defaultdict(int)
    )

    def month_key(date):

        return (
            int(date[:4]),
            int(date[5:7])
        )

    for row in rows(
        connection,
        """
        SELECT OrderDate, SupplierID, OrderTotal
        FROM PurchaseOrder
        """
    ):

        key = month_key(row["OrderDate"])

        group = orders[key]

        group["PurchaseOrderCount"] += 1

        group["RecordedCommitmentsMinor"] += scaled(
            row["OrderTotal"]
        )

        group["Suppliers"].add(
            row["SupplierID"]
        )

    for group in orders.values():

        group["ActiveSupplierCount"] = len(
            group.pop("Suppliers")
        )

        group["AverageOrderValueMinor"] = (
            Decimal(group["RecordedCommitmentsMinor"])
            / group["PurchaseOrderCount"]
        )

    for row in rows(
        connection,
        """
        SELECT
            InvoiceDate,
            SubTotal,
            TaxAmount,
            GrandTotal
        FROM PurchaseInvoice
        """
    ):

        group = invoices[
            month_key(row["InvoiceDate"])
        ]

        group["InvoiceCount"] += 1

        group["SubTotalMinor"] += scaled(
            row["SubTotal"]
        )

        group["TaxAmountMinor"] += scaled(
            row["TaxAmount"]
        )

        group["GrandTotalMinor"] += scaled(
            row["GrandTotal"]
        )

    for row in rows(
        connection,
        """
        SELECT
            PaymentDate,
            AmountMinor,
            EligibleForDiagnosticAllocation
        FROM vw_prc_disbursement_payment
        """
    ):

        group = payments[
            month_key(row["PaymentDate"])
        ]

        group["PaymentCount"] += 1

        group["RecordedPaymentValueMinor"] += row[
            "AmountMinor"
        ]

        group["EligiblePaymentValueMinor"] += (
            row["AmountMinor"]
            if row["EligibleForDiagnosticAllocation"] == 1
            else 0
        )

    specifications = [
        (
            "vw_prc_monthly_order_performance",
            orders,
            36
        ),
        (
            "vw_prc_monthly_invoice_performance",
            invoices,
            36
        ),
        (
            "vw_prc_monthly_payment_performance",
            payments,
            37
        )
    ]

    mismatches = 0
    period_records = 0

    for view, expected_groups, expected_count in specifications:

        actual = rows(
            connection,
            f"SELECT * FROM {quote(view)}"
        )

        actual_keys = {
            (
                row["CalendarYear"],
                row["CalendarMonth"]
            )
            for row in actual
        }

        require(
            f"{view}: exact period keys",
            actual_keys == set(expected_groups)
        )

        require(
            f"{view}: expected period count",
            len(actual) == expected_count
        )

        for row in actual:

            key = (
                row["CalendarYear"],
                row["CalendarMonth"]
            )

            group = expected_groups[key]

            for field, expected in group.items():

                tolerance = (
                    RATIO_TOLERANCE
                    if field == "AverageOrderValueMinor"
                    else Decimal("0")
                )

                passed = close_enough(
                    row[field],
                    expected,
                    tolerance
                )

                if not passed:
                    mismatches += 1

                MONTHLY_RESULTS.append({
                    "Run_ID": RUN_ID,
                    "View": view,
                    "Calendar_Year": key[0],
                    "Calendar_Month": key[1],
                    "Measure": field,
                    "Expected_Value": expected,
                    "Actual_Value": row[field],
                    "Tolerance": tolerance,
                    "Status":
                        "PASS" if passed else "FAIL"
                })

            period_records += 1

    benchmark(
        "Monthly aggregation records",
        period_records,
        109
    )

    benchmark(
        "Monthly aggregation mismatches",
        mismatches,
        0
    )

    weighted_order_average = (
        Decimal(
            sum(
                group["RecordedCommitmentsMinor"]
                for group in orders.values()
            )
        )
        / sum(
            group["PurchaseOrderCount"]
            for group in orders.values()
        )
        / 100
    )

    benchmark(
        "Weighted average purchase order value",
        weighted_order_average.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        ),
        Decimal("2865.02")
    )

    review(
        "Period comparability",
        "Observed monthly periods are not automatically complete reporting periods",
        "Check date coverage and partial months before growth comparisons."
    )

    METRICS.update({
        "Monthly_Records_Validated": period_records,
        "Monthly_Measure_Comparisons":
            len(MONTHLY_RESULTS),
        "Monthly_Aggregation_Mismatches": mismatches
    })


# ============================================================
# 14. PAYABLES AGEING AGGREGATION
# ============================================================

def validate_ageing_aggregation(connection):

    section("PAYABLES AGEING AGGREGATION")

    expected = defaultdict(
        lambda: defaultdict(int)
    )

    for row in BALANCE_RESULTS:

        key = (
            row["Reporting_Cutoff"],
            row["Ageing_Bucket"]
        )

        group = expected[key]

        group["InvoiceCount"] += 1

        group["InvoiceAmountMinor"] += row[
            "Invoice_Amount_Minor"
        ]

        group["AllocatedPaymentMinor"] += row[
            "Allocated_Payment_Minor"
        ]

        group["OutstandingBalanceMinor"] += row[
            "Outstanding_Balance_Minor"
        ]

        group["ExcessPaymentMinor"] += row[
            "Excess_Payment_Minor"
        ]

    actual = rows(
        connection,
        "SELECT * FROM vw_prc_payables_ageing"
    )

    require(
        "Exact payables ageing keys",
        {
            (
                row["ReportingCutoff"],
                row["AgeingBucket"]
            )
            for row in actual
        } == set(expected)
    )

    mismatches = 0

    for row in actual:

        key = (
            row["ReportingCutoff"],
            row["AgeingBucket"]
        )

        for field, expected_value in expected[key].items():

            passed = row[field] == expected_value

            if not passed:
                mismatches += 1

            AGEING_RESULTS.append({
                "Run_ID": RUN_ID,
                "Reporting_Cutoff": key[0],
                "Ageing_Bucket": key[1],
                "Measure": field,
                "Expected_Value": expected_value,
                "Actual_Value": row[field],
                "Status": "PASS" if passed else "FAIL"
            })

    benchmark(
        "Payables ageing groups",
        len(actual),
        6
    )

    benchmark(
        "Payables ageing mismatches",
        mismatches,
        0
    )

    METRICS.update({
        "Ageing_Groups_Validated": len(actual),
        "Ageing_Measure_Comparisons":
            len(AGEING_RESULTS),
        "Ageing_Aggregation_Mismatches": mismatches
    })


# ============================================================
# 15. JOIN FAN-OUT VALIDATION
# ============================================================

def validate_fanout(connection):

    section("JOIN FAN-OUT AND DOUBLE-COUNTING RISK")

    specifications = [
        (
            "Purchase orders to order lines",
            "vw_prc_order_header",
            "vw_prc_order_line",
            "PurchaseOrderID",
            "PurchaseOrderID",
            "OrderTotalMinor"
        ),
        (
            "Purchase orders to receipt headers",
            "vw_prc_order_header",
            "vw_prc_receipt_header",
            "PurchaseOrderID",
            "PurchaseOrderID",
            "OrderTotalMinor"
        ),
        (
            "Purchase orders to invoice headers",
            "vw_prc_order_header",
            "vw_prc_invoice_header",
            "PurchaseOrderID",
            "PurchaseOrderID",
            "OrderTotalMinor"
        ),
        (
            "Purchase order lines to receipt lines",
            "vw_prc_order_line",
            "vw_prc_receipt_line",
            "POLineID",
            "POLineID",
            "LineTotalMinor"
        ),
        (
            "Purchase invoices to invoice lines",
            "vw_prc_invoice_header",
            "vw_prc_invoice_line",
            "PurchaseInvoiceID",
            "PurchaseInvoiceID",
            "GrandTotalMinor"
        ),
        (
            "Purchase invoices to payments",
            "vw_prc_invoice_header",
            "vw_prc_disbursement_payment",
            "PurchaseInvoiceID",
            "PurchaseInvoiceID",
            "GrandTotalMinor"
        )
    ]

    for (
        name,
        parent,
        child,
        parent_key,
        child_key,
        measure
    ) in specifications:

        original_count, original_total = (
            connection.execute(
                f"""
                SELECT
                    COUNT(*),
                    SUM({quote(measure)})
                FROM {quote(parent)}
                """
            ).fetchone()
        )

        joined_count, joined_total = (
            connection.execute(
                f"""
                SELECT
                    COUNT(*),
                    SUM(p.{quote(measure)})
                FROM {quote(parent)} p
                LEFT JOIN {quote(child)} c
                  ON p.{quote(parent_key)}
                   = c.{quote(child_key)}
                """
            ).fetchone()
        )

        safe_count, safe_total = (
            connection.execute(
                f"""
                WITH child_aggregated AS (
                    SELECT
                        {quote(child_key)} AS JoinKey,
                        COUNT(*) AS ChildCount
                    FROM {quote(child)}
                    GROUP BY {quote(child_key)}
                )
                SELECT
                    COUNT(*),
                    SUM(p.{quote(measure)})
                FROM {quote(parent)} p
                LEFT JOIN child_aggregated c
                  ON p.{quote(parent_key)} = c.JoinKey
                """
            ).fetchone()
        )

        risk = (
            joined_count != original_count
            or joined_total != original_total
        )

        safe = (
            safe_count == original_count
            and safe_total == original_total
        )

        control(
            f"{name}: preaggregated join preserves grain",
            safe
        )

        FANOUT_RESULTS.append({
            "Run_ID": RUN_ID,
            "Relationship": name,
            "Parent_View": parent,
            "Child_View": child,
            "Parent_Measure": measure,
            "Original_Records": original_count,
            "Naive_Join_Records": joined_count,
            "Safe_Join_Records": safe_count,
            "Original_Total_Minor": original_total,
            "Naive_Join_Total_Minor": joined_total,
            "Safe_Join_Total_Minor": safe_total,
            "Naive_Join_Inflation_Minor":
                joined_total - original_total,
            "Fanout_Risk_Observed": risk,
            "Safe_Aggregation_Validated": safe
        })

    require(
        "Six procurement fan-out scenarios assessed",
        len(FANOUT_RESULTS) == 6
    )

    review(
        "Aggregation grain",
        "Parent-level monetary amounts must not be summed after one-to-many joins",
        "Preaggregate child records or use separate fact tables."
    )

    METRICS.update({
        "Fanout_Scenarios_Assessed":
            len(FANOUT_RESULTS),
        "Fanout_Risks_Observed":
            sum(
                row["Fanout_Risk_Observed"]
                for row in FANOUT_RESULTS
            ),
        "Safe_Aggregation_Scenarios":
            sum(
                row["Safe_Aggregation_Validated"]
                for row in FANOUT_RESULTS
            )
    })


# ============================================================
# 16. KPI CALCULATION VALIDATION
# ============================================================

def validate_kpis(connection):

    section("PROCUREMENT KPI CALCULATION VALIDATION")

    def add_kpi(
        identifier,
        name,
        numerator,
        denominator,
        actual,
        expected,
        tolerance=0,
        unit="Count"
    ):

        passed = close_enough(
            actual,
            expected,
            Decimal(str(tolerance))
        )

        control(
            f"{identifier}: {name}",
            passed,
            f"Actual={actual}; Expected={expected}"
        )

        KPI_RESULTS.append({
            "Run_ID": RUN_ID,
            "Provisional_KPI_ID": identifier,
            "KPI_Name": name,
            "Numerator": numerator,
            "Denominator": denominator,
            "Calculated_Value": actual,
            "Expected_Value": expected,
            "Unit": unit,
            "Tolerance": tolerance,
            "Technical_Status":
                "PASS" if passed else "FAIL",
            "Business_Approved": False,
            "KPI_Certified": False
        })

    order_count = scalar(
        connection,
        "SELECT COUNT(*) FROM PurchaseOrder"
    )

    commitments = METRICS[
        "Recorded_Commitments_Minor"
    ]

    add_kpi(
        "PRC01",
        "Recorded purchase commitments",
        commitments,
        100,
        Decimal(commitments) / 100,
        Decimal("53954145.52"),
        unit="Unconfirmed monetary units"
    )

    add_kpi(
        "PRC02",
        "Purchase order volume",
        order_count,
        None,
        order_count,
        18832
    )

    average_order_value = (
        Decimal(commitments)
        / order_count
        / 100
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    add_kpi(
        "PRC03",
        "Average purchase order value",
        commitments,
        order_count,
        average_order_value,
        Decimal("2865.02"),
        unit="Unconfirmed monetary units"
    )

    supplier_totals = defaultdict(int)

    for row in rows(
        connection,
        """
        SELECT SupplierID, OrderTotal
        FROM PurchaseOrder
        """
    ):

        supplier_totals[row["SupplierID"]] += scaled(
            row["OrderTotal"]
        )

    top_five = sum(
        sorted(
            supplier_totals.values(),
            reverse=True
        )[:5]
    )

    add_kpi(
        "PRC04",
        "Top five supplier concentration",
        top_five,
        commitments,
        ratio(top_five, commitments),
        Decimal("19.692476"),
        BENCHMARK_TOLERANCE,
        "Percent"
    )

    completed, ontime = connection.execute(
        """
        SELECT
            SUM(AllLinesCompleted),
            SUM(
                CASE WHEN OnTimeDelivery = 1
                THEN 1 ELSE 0 END
            )
        FROM vw_prc_delivery_performance
        """
    ).fetchone()

    benchmark(
        "Completed purchase orders",
        completed,
        18470
    )

    benchmark(
        "On-time completed purchase orders",
        ontime,
        3083
    )

    add_kpi(
        "PRC05",
        "Supplier on-time delivery",
        ontime,
        completed,
        ratio(ontime, completed),
        Decimal("16.691933"),
        BENCHMARK_TOLERANCE,
        "Percent"
    )

    # Independently calculate requisition conversion duration.

    durations = []

    for request_date, first_order_date in connection.execute(
        """
        SELECT
            r.RequestDate,
            MIN(o.OrderDate)
        FROM PurchaseRequisition r

        JOIN PurchaseOrderLine l
          ON l.RequisitionID = r.RequisitionID

        JOIN PurchaseOrder o
          ON o.PurchaseOrderID = l.PurchaseOrderID

        GROUP BY r.RequisitionID, r.RequestDate
        """
    ):

        duration = (
            datetime.fromisoformat(first_order_date)
            - datetime.fromisoformat(request_date)
        ).days

        if duration >= 0:

            durations.append(duration)

    require(
        "Eligible requisition conversion durations",
        bool(durations)
    )

    average_cycle = (
        Decimal(sum(durations))
        / len(durations)
    )

    add_kpi(
        "PRC06",
        "Requisition-to-order cycle time",
        sum(durations),
        len(durations),
        average_cycle,
        Decimal("10.547504"),
        BENCHMARK_TOLERANCE,
        "Days"
    )

    ppv = METRICS[
        "Purchase_Price_Variance_Minor"
    ]

    add_kpi(
        "PRC07",
        "Diagnostic purchase price variance",
        ppv,
        100,
        Decimal(ppv) / 100,
        Decimal("256577.20"),
        unit="Unconfirmed monetary units"
    )

    outstanding = METRICS[
        "Outstanding_Balance_Minor"
    ]

    add_kpi(
        "PRC08",
        "Outstanding invoice balance",
        outstanding,
        100,
        Decimal(outstanding) / 100,
        Decimal("4509768.37"),
        unit="Unconfirmed monetary units"
    )

    settled = METRICS["Settled_Invoices"]

    ontime_settled = METRICS[
        "On_Time_Settled_Invoices"
    ]

    add_kpi(
        "PRC09",
        "On-time invoice settlement",
        ontime_settled,
        settled,
        ratio(ontime_settled, settled),
        Decimal("34.856679"),
        BENCHMARK_TOLERANCE,
        "Percent"
    )

    require(
        "Nine provisional procurement KPI calculations",
        len(KPI_RESULTS) == 9
    )

    METRICS.update({
        "Provisional_KPI_Calculations_Validated":
            len(KPI_RESULTS),
        "Procurement_KPIs_Business_Approved": 0,
        "Procurement_KPIs_Certified": 0
    })


# ============================================================
# 17. AGGREGATION STANDARDS REGISTER
# ============================================================

def establish_aggregation_standards():

    section("PROCUREMENT AGGREGATION STANDARDS")

    specifications = [
        (
            "Recorded purchase commitments",
            "vw_prc_order_header",
            "OrderTotalMinor",
            "Additive",
            "Purchase order",
            "SUM",
            "Do not repeat header amounts at line grain."
        ),
        (
            "Purchase order line value",
            "vw_prc_order_line",
            "LineTotalMinor",
            "Additive",
            "Purchase order line",
            "SUM",
            "Do not add to order header totals."
        ),
        (
            "Recorded receipt cost",
            "vw_prc_receipt_line",
            "ExtendedStandardCostMinor",
            "Additive",
            "Goods receipt line",
            "SUM",
            "Not recognised expenditure."
        ),
        (
            "Invoice subtotal",
            "vw_prc_invoice_header",
            "SubTotalMinor",
            "Additive",
            "Purchase invoice",
            "SUM",
            "Exclude tax from subtotal."
        ),
        (
            "Invoice tax",
            "vw_prc_invoice_header",
            "TaxAmountMinor",
            "Additive",
            "Purchase invoice",
            "SUM",
            "Tax treatment requires approval."
        ),
        (
            "Invoice grand total",
            "vw_prc_invoice_header",
            "GrandTotalMinor",
            "Additive",
            "Purchase invoice",
            "SUM",
            "Do not add subtotal and grand total."
        ),
        (
            "Invoice line value",
            "vw_prc_invoice_line",
            "LineTotalMinor",
            "Additive",
            "Purchase invoice line",
            "SUM",
            "Do not add to invoice header subtotal."
        ),
        (
            "Recorded disbursements",
            "vw_prc_disbursement_payment",
            "AmountMinor",
            "Additive",
            "Payment",
            "SUM",
            "Payment date basis."
        ),
        (
            "Allocated payments",
            "vw_prc_invoice_balance",
            "AllocatedPaymentMinor",
            "Semi-additive",
            "Invoice and reporting cutoff",
            "SUM within one cutoff",
            "Do not sum repeated reporting snapshots."
        ),
        (
            "Outstanding invoice balance",
            "vw_prc_invoice_balance",
            "OutstandingBalanceMinor",
            "Semi-additive",
            "Invoice and reporting cutoff",
            "SUM within one cutoff",
            "Not certified ledger accounts payable."
        ),
        (
            "Excess payment",
            "vw_prc_invoice_balance",
            "ExcessPaymentMinor",
            "Semi-additive",
            "Invoice and reporting cutoff",
            "SUM within one cutoff",
            "Report separately from outstanding balances."
        ),
        (
            "Purchase price variance",
            "vw_prc_purchase_price_variance",
            "PurchasePriceVarianceMinor",
            "Additive",
            "Comparable invoice line",
            "SUM line-rounded amounts",
            "Currency and UOM comparability required."
        ),
        (
            "Purchase order count",
            "vw_prc_order_header",
            "PurchaseOrderID",
            "Additive across disjoint groups",
            "Purchase order",
            "COUNT DISTINCT",
            "Do not count duplicated order headers."
        ),
        (
            "Active supplier count",
            "vw_prc_order_header",
            "SupplierID",
            "Non-additive",
            "Selected reporting context",
            "COUNT DISTINCT",
            "Do not sum monthly distinct supplier counts."
        ),
        (
            "Average purchase order value",
            "vw_prc_monthly_order_performance",
            "AverageOrderValueMinor",
            "Non-additive",
            "Selected reporting context",
            "SUM commitments / SUM order count",
            "Do not average monthly averages without weights."
        ),
        (
            "Supplier concentration",
            "vw_prc_supplier_performance",
            "CommitmentSharePct",
            "Non-additive",
            "Selected reporting context",
            "Recalculate top-five ranking and total",
            "Ranking must be recalculated after filtering."
        ),
        (
            "On-time delivery percentage",
            "vw_prc_supplier_performance",
            "DiagnosticOnTimeDeliveryPct",
            "Non-additive",
            "Completed orders",
            "SUM on-time orders / SUM completed orders",
            "Exclude incomplete orders from denominator."
        ),
        (
            "On-time settlement percentage",
            "vw_prc_supplier_performance",
            "DiagnosticOnTimeSettlementPct",
            "Non-additive",
            "Settled invoices",
            "SUM on-time settled / SUM settled",
            "Exclude unsettled invoices from denominator."
        ),
        (
            "Order fulfilment",
            "vw_prc_order_fulfilment",
            "FulfilmentClassification",
            "Non-additive rate",
            "Purchase order line",
            "Count eligible classification / count lines",
            "Distinguish full, partial and unreceived lines."
        ),
        (
            "Delivery lead time",
            "vw_prc_delivery_performance",
            "DeliveryLeadDays",
            "Non-additive",
            "Completed purchase order",
            "SUM valid durations / COUNT valid durations",
            "Different from requisition conversion duration."
        ),
        (
            "Ordered quantity",
            "vw_prc_order_fulfilment",
            "OrderedQuantityScaled",
            "Conditionally additive",
            "Item and compatible UOM",
            "SUM scaled quantity / 100",
            "Mixed-item quantities not approved."
        ),
        (
            "Received quantity",
            "vw_prc_order_fulfilment",
            "ReceivedQuantityScaled",
            "Conditionally additive",
            "Item and compatible UOM",
            "SUM scaled quantity / 100",
            "Use eligible receipts only."
        ),
        (
            "Unit cost",
            "vw_prc_order_line",
            "UnitCostMinor",
            "Non-additive",
            "Item and compatible UOM",
            "Quantity-weighted average when appropriate",
            "Never sum unit prices as expenditure."
        ),
        (
            "Ageing bucket",
            "vw_prc_payables_ageing",
            "AgeingBucket",
            "Categorical",
            "Reporting cutoff",
            "Group or filter",
            "Do not aggregate category labels numerically."
        )
    ]

    for (
        measure,
        view,
        field,
        classification,
        grain,
        formula,
        restriction
    ) in specifications:

        AGGREGATION_REGISTER.append({
            "Run_ID": RUN_ID,
            "Measure": measure,
            "Analytical_View": view,
            "Column": field,
            "Aggregation_Classification": classification,
            "Analytical_Grain": grain,
            "Approved_Technical_Method": formula,
            "Restriction": restriction,
            "Reporting_Currency": "Unconfirmed",
            "Business_Approved": False
        })

        actual_fields = {
            column["Column"]
            for column in PREFLIGHT["View_Schemas"][view]["Columns"]
        }

        control(
            f"Aggregation standard references valid field: {measure}",
            field in actual_fields
        )

    METRICS["Aggregation_Standards_Documented"] = len(
        AGGREGATION_REGISTER
    )


# ============================================================
# 18. ENTERPRISE KPI CONTINUITY
# ============================================================

def establish_kpi_continuity():

    section("ORIGINAL ENTERPRISE KPI CONTINUITY")

    specifications = [
        (
            "PRC01",
            "Total procurement expenditure",
            "PRC01",
            "Recorded purchase commitments",
            "Partial proxy only",
            "Commitments are not recognised expenditure."
        ),
        (
            "PRC02",
            "Purchase order volume",
            "PRC02",
            "Purchase order volume",
            "Conceptually aligned",
            "Business approval still required."
        ),
        (
            "PRC03",
            "Supplier on-time delivery",
            "PRC05",
            "Supplier on-time delivery",
            "Identifier changed",
            "Preserve original enterprise identifier."
        ),
        (
            "PRC04",
            "Purchase order fulfilment",
            "Supplementary",
            "Order-line fulfilment classification",
            "Original KPI requires reinstatement",
            "Order-level and line-level definitions must be distinguished."
        ),
        (
            "PRC05",
            "Average procurement lead time",
            "PRC06",
            "Requisition-to-order cycle time",
            "Definition differs",
            "Delivery lead time and requisition cycle time are distinct."
        ),
        (
            "PRC06",
            "Supplier concentration",
            "PRC04",
            "Top-five supplier concentration",
            "Identifier changed",
            "Top-five definition requires approval."
        ),
        (
            "PRC07",
            "Purchase price variance",
            "PRC07",
            "Diagnostic purchase price variance",
            "Conceptually aligned",
            "Currency and UOM comparability unresolved."
        ),
        (
            "PRC08",
            "Outstanding accounts payable",
            "PRC08",
            "Outstanding invoice balance",
            "Partial proxy only",
            "Ledger reconciliation and AP recognition unresolved."
        ),
        (
            "PRC09",
            "On-time payment",
            "PRC09",
            "On-time invoice settlement",
            "Definition requires confirmation",
            "Payment date and settlement policy differ."
        ),
        (
            "Supplementary",
            "Not in original nine enterprise KPIs",
            "PRC03",
            "Average purchase order value",
            "Supplementary measure",
            "Must not replace original supplier delivery KPI."
        )
    ]

    for (
        original_id,
        original_name,
        current_id,
        current_name,
        status,
        recommendation
    ) in specifications:

        KPI_CONTINUITY.append({
            "Run_ID": RUN_ID,
            "Original_Enterprise_KPI_ID": original_id,
            "Original_Enterprise_KPI_Name": original_name,
            "Current_Provisional_KPI_ID": current_id,
            "Current_Provisional_KPI_Name": current_name,
            "Continuity_Status": status,
            "Recommendation": recommendation,
            "Mapping_Approved": False,
            "Original_Register_Modified": False
        })

    require(
        "All nine original enterprise KPI identifiers documented",
        {
            row["Original_Enterprise_KPI_ID"]
            for row in KPI_CONTINUITY
            if row["Original_Enterprise_KPI_ID"] != "Supplementary"
        } == {
            f"PRC{number:02d}"
            for number in range(1, 10)
        }
    )

    require(
        "Average purchase order value documented as supplementary",
        any(
            row["Original_Enterprise_KPI_ID"] == "Supplementary"
            and row["Current_Provisional_KPI_Name"]
            == "Average purchase order value"
            for row in KPI_CONTINUITY
        )
    )

    review(
        "KPI continuity",
        "Original and provisional procurement KPI identifiers differ",
        "No existing register has been overwritten. "
        "Reconcile identifiers before enterprise health scoring."
    )

    METRICS["KPI_Continuity_Records"] = len(
        KPI_CONTINUITY
    )


# ============================================================
# 19. GOVERNANCE REVIEW
# ============================================================

def establish_governance_review():

    section("OUTSTANDING BUSINESS GOVERNANCE")

    items = [
        (
            "Reporting currency",
            "Enterprise reporting currency is unconfirmed",
            "Supplier default currency is not sufficient "
            "to establish transaction or reporting currency."
        ),
        (
            "Financial integration",
            "Procurement-to-ledger integration is not approved",
            "Commitments, receipt costs, invoices and payments "
            "must remain separate analytical measures."
        ),
        (
            "Accounts payable",
            "Invoice balances are diagnostic",
            "Do not present as certified general-ledger AP."
        ),
        (
            "Business approval",
            "Procurement business KPI approval remains outstanding",
            "All nine current KPI calculations are provisional."
        ),
        (
            "Reporting cutoff",
            "Invoice balance uses a fixed historical dataset cutoff",
            f"Reporting cutoff={CUTOFF}; not a live balance."
        ),
        (
            "Null handling",
            "Noncomparable price variance remains null",
            "Do not replace unavailable or ineligible ratios "
            "with zero indiscriminately."
        ),
        (
            "Rounding policy",
            "Technical rounding policy is not accounting-policy approval",
            "Use integer minor units and line-level half-up rounding."
        )
    ]

    for category, description, details in items:

        review(
            category,
            description,
            details
        )


# ============================================================
# 20. PRESERVATION VALIDATION
# ============================================================

def validate_preservation():

    section("DATABASE AND EVIDENCE PRESERVATION")

    for name, path in DATABASES.items():

        if name not in HASHES_BEFORE:
            continue

        actual = sha256(path)

        HASHES_AFTER[name] = actual

        unchanged = (
            actual == HASHES_BEFORE[name]
        )

        control(
            f"{name}: unchanged",
            unchanged
        )

        control(
            f"{name}: no SQLite sidecars",
            not sidecars(path)
        )

        PRESERVATION.append({
            "Run_ID": RUN_ID,
            "Database": name,
            "SHA256_Before": HASHES_BEFORE[name],
            "SHA256_After": actual,
            "Unchanged": unchanged,
            "Sidecars_Present": bool(sidecars(path))
        })

    for filename, expected_hash in EVIDENCE_HASHES.items():

        path = Path(filename)

        control(
            f"Previous evidence preserved: {path.name}",
            path.is_file()
            and sha256(path) == expected_hash
        )

    METRICS["Databases_Preserved"] = sum(
        row["Unchanged"]
        for row in PRESERVATION
    )


# ============================================================
# 21. CALCULATION STANDARDS DOCUMENT
# ============================================================

def generate_documentation():

    document = ARCHIVE / "Procurement_Calculation_Standards.md"

    content = f"""# Procurement Calculation Standards

## Document control

| Attribute | Value |
|---|---|
| Project | Enterprise Business Health Intelligence |
| Department | Procurement and Accounts Payable |
| Stage | 4.7.4.4 |
| Version | 1.0 |
| Validation run | {RUN_ID} |
| Reporting cutoff | {CUTOFF} |
| Business approval | Outstanding |
| Enterprise reporting currency | Unconfirmed |

## 1. Purpose

This document establishes technical calculation and aggregation
standards for procurement analytical datasets, SQL queries,
Python analysis, Excel models and Power BI reports.

The standards do not constitute accounting-policy approval
or business KPI certification.

## 2. Monetary precision

- Preserve recorded source monetary values.
- Use integer minor units for additive monetary calculations.
- Use a multiplier of 100 for the validated source fields.
- Convert to major monetary units only for presentation.
- Use Decimal for independent financial calculations.
- Do not use floating-point values as authoritative
  monetary aggregation fields.
- Do not sum unit prices as monetary expenditure.
- Reporting currency remains unconfirmed.

## 3. Quantity precision

Quantity values are represented using scaled integers where
applicable. The validated scale multiplier is 100.

Quantity aggregation is permitted only within compatible
item and unit-of-measure groups.

Mixed-item totals used during technical reconciliation
are not approved business volume measures.

## 4. Purchase commitments

Purchase commitments represent recorded purchase order
header amounts.

Purchase order line totals reconcile to the header totals.
Do not add header totals and line totals together.

Recorded commitments must not be described as recognised
procurement expenditure.

## 5. Invoice calculations

Invoice subtotal equals the sum of recorded invoice lines.

Invoice grand total equals recorded subtotal plus tax.

Recorded source line totals remain unchanged when differences
are identified against quantity multiplied by unit cost.

## 6. Purchase price variance

Calculate comparable invoice-line variance using:

    (Invoice unit cost - Purchase order unit cost)
    multiplied by Invoice quantity

Round each eligible line to the nearest minor unit using
ROUND_HALF_UP, then aggregate the rounded line amounts.

Do not substitute aggregate rounding for line-level rounding.

Noncomparable lines retain null variance.

Currency and unit-of-measure comparability require
business approval.

## 7. Invoice balances and payment allocation

Eligible payments must reference the invoice, match its
supplier, occur on or after the invoice date and occur
on or before the reporting cutoff.

Signed balance equals invoice amount less eligible payments.

Outstanding balance equals the positive portion of the
signed balance.

Excess payment equals the positive portion of the
negative signed balance.

Outstanding and excess balances are reported separately.

The reporting cutoff is {CUTOFF}.

These balances are diagnostic and are not certified
general-ledger accounts payable.

## 8. Supplier and period aggregation

Aggregate transactions to their correct grain before joining.

Do not average supplier percentages or monthly averages
without appropriate weighting.

Recalculate ratios from their underlying numerators and
denominators within the selected reporting context.

Distinct supplier counts must be recalculated after
applying filters.

## 9. Aggregation classification

| Measure | Classification | Technical method |
|---|---|---|
"""

    for row in AGGREGATION_REGISTER:

        content += (
            f"| {row['Measure']} "
            f"| {row['Aggregation_Classification']} "
            f"| {row['Approved_Technical_Method']} |\n"
        )

    content += """

## 10. Join fan-out prevention

- Maintain separate analytical facts at their original grain.
- Aggregate child records before joining to parent records.
- Do not sum repeated header amounts after one-to-many joins.
- Do not use SUM(DISTINCT amount) as a general solution
  because different transactions may have equal amounts.
- Validate record counts and monetary totals after joins.

## 11. Excel and Power BI implementation

Use integer minor-unit columns for additive monetary measures.

Divide by 100 only when constructing presentation measures.

Calculate ratios from the original additive numerators
and denominators.

Use blank values for undefined ratios rather than
automatically replacing them with zero.

Do not sum balances across reporting cutoffs.

## 12. KPI continuity

The provisional procurement metric identifiers differ
from the original enterprise KPI register.

The original identifiers must be preserved until a formal
mapping review has been completed.

Average purchase order value is a supplementary measure.

Purchase commitments are not an approved substitute for
recognised procurement expenditure.

Requisition-to-order cycle time is not equivalent to
supplier delivery lead time.

## 13. Governance restrictions

- Business metric approval remains outstanding.
- Enterprise reporting currency remains unconfirmed.
- Financial integration remains unapproved.
- Original enterprise KPI mapping remains unapproved.
- No procurement KPI has received business certification.
- Source records and production SQL definitions are unchanged.

## 14. Validation evidence

Refer to the numbered procurement precision validation
reports and the technical validation certificate associated
with this execution run.
"""

    document.write_text(
        content,
        encoding="utf-8"
    )

    return document


# ============================================================
# 22. REPORT GENERATION
# ============================================================

def write_reports():

    datasets = {
        "prerequisites": PREREQUISITES,
        "monetary": MONETARY_RESULTS,
        "quantity": QUANTITY_RESULTS,
        "integer": INTEGER_RESULTS,
        "orders": ORDER_RESULTS,
        "invoices": INVOICE_RESULTS,
        "ppv": PPV_RESULTS,
        "balances": BALANCE_RESULTS,
        "suppliers": SUPPLIER_RESULTS,
        "monthly": MONTHLY_RESULTS,
        "ageing": AGEING_RESULTS,
        "fanout": FANOUT_RESULTS,
        "kpis": KPI_RESULTS,
        "aggregation": AGGREGATION_REGISTER,
        "continuity": KPI_CONTINUITY,
        "review": [
            row
            for row in EXCEPTIONS
            if row["Severity"] == "REVIEW"
        ],
        "preservation": PRESERVATION,
        "controls": CONTROLS,
        "exceptions": EXCEPTIONS
    }

    for key, records in datasets.items():

        write_csv(
            ARCHIVE / FILES[key],
            records
        )


def generate_summary(technical_passed,
                     publication_completed=False):

    passed = sum(
        row["Status"] == "PASS"
        for row in CONTROLS
    )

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

    ready = (
        technical_passed
        and publication_completed
    )

    lines = [
        "=" * 78,
        "PROCUREMENT PRECISION AND AGGREGATION SUMMARY",
        "=" * 78,
        f"Run ID: {RUN_ID}",
        "Stage: 4.7.4.4",
        f"Previous Preflight Run: {PREFLIGHT_RUN_ID}",
        "",
        (
            "Status: PASSED - TECHNICAL PRECISION VALIDATED"
            if technical_passed
            else "Status: FAILED"
        ),
        "",
        f"Validation Controls Assessed: {len(CONTROLS)}",
        f"Validation Controls Passed: {passed}",
        f"Validation Controls Failed: {failed}",
        f"Critical Exceptions: {critical}",
        f"Review Exceptions: {reviews}",
        ""
    ]

    for key, value in METRICS.items():

        lines.append(
            f"{key.replace('_', ' ')}: {value}"
        )

    lines.extend([
        "",
        f"Technical Validation Passed: {technical_passed}",
        f"All Databases Unchanged: "
        f"{len(HASHES_AFTER) == 4 and HASHES_AFTER == HASHES_BEFORE}",
        "Source Data Modifications: 0",
        "Production SQL Definitions Modified: False",
        "Business Metric Approval Completed: False",
        "Original Enterprise KPI Mapping Approved: False",
        "Procurement KPIs Certified: 0",
        "Enterprise Reporting Currency Confirmed: False",
        "Financial Integration Approved: False",
        f"Evidence Publication Completed: {publication_completed}",
        f"Ready For Script 28: {ready}",
        f"Execution Time Seconds: "
        f"{time.perf_counter() - START_TIME:.2f}",
        f"Run Archive: {ARCHIVE}"
    ])

    return "\n".join(lines)


def generate_certificate(
    technical_passed,
    publication_completed,
    document
):

    evidence = {}

    for key, filename in FILES.items():

        if key in ("certificate", "log"):
            continue

        path = ARCHIVE / filename

        if path.is_file():

            evidence[filename] = sha256(path)

    certificate = {
        "Project":
            "Enterprise Business Health Intelligence",
        "Stage": "4.7.4.4",
        "Script":
            "27B_procurement_precision_and_aggregation.py",
        "Version": "1.0",
        "Run_ID": RUN_ID,
        "Previous_Preflight_Run_ID":
            PREFLIGHT_RUN_ID,
        "Previous_Promotion_Run_ID":
            PREFLIGHT.get("Previous_Promotion_Run_ID"),
        "Status":
            "PASSED - PROCUREMENT PRECISION VALIDATED"
            if technical_passed
            else "FAILED",
        "Validation_Controls_Assessed":
            len(CONTROLS),
        "Validation_Controls_Passed":
            sum(
                row["Status"] == "PASS"
                for row in CONTROLS
            ),
        "Validation_Controls_Failed":
            sum(
                row["Status"] == "FAIL"
                for row in CONTROLS
            ),
        "Critical_Exceptions":
            sum(
                row["Severity"] == "CRITICAL"
                for row in EXCEPTIONS
            ),
        "Review_Exceptions":
            sum(
                row["Severity"] == "REVIEW"
                for row in EXCEPTIONS
            ),
        "Technical_Validation_Passed":
            technical_passed,
        "Stage_4_7_4_4_Technically_Completed":
            technical_passed and publication_completed,
        "Ready_For_Procurement_Analytical_Dataset_Preparation":
            technical_passed and publication_completed,
        "Ready_For_Script_28":
            technical_passed and publication_completed,
        "Database_SHA256_Before":
            HASHES_BEFORE,
        "Database_SHA256_After":
            HASHES_AFTER,
        "All_Databases_Unchanged":
            len(HASHES_AFTER) == 4
            and HASHES_AFTER == HASHES_BEFORE,
        "Database_Modifications_Performed": False,
        "Source_Data_Modifications": 0,
        "Business_Metric_Approval_Completed": False,
        "Original_Enterprise_KPI_Mapping_Approved": False,
        "Procurement_KPIs_Certified": 0,
        "Enterprise_Reporting_Currency_Confirmed": False,
        "Financial_Integration_Approved": False,
        "Precision_Validation_Metrics": METRICS,
        "Benchmark_Reconciliation": BENCHMARKS,
        "Input_Evidence_SHA256": EVIDENCE_HASHES,
        "Validation_Report_SHA256": evidence,
        "Calculation_Standards_Document":
            "Procurement_Calculation_Standards.md"
            if document is not None
            else None,
        "Calculation_Standards_SHA256":
            sha256(document)
            if document is not None
            and document.is_file()
            else None,
        "Evidence_Publication_Completed":
            publication_completed,
        "Completion_Date":
            datetime.now().isoformat(timespec="seconds")
    }

    path = ARCHIVE / FILES["certificate"]

    path.write_text(
        json.dumps(
            certificate,
            indent=4,
            default=str
        ),
        encoding="utf-8"
    )


# ============================================================
# 23. CONTROLLED EVIDENCE PUBLICATION
# ============================================================

def publish_evidence(document):

    section("CONTROLLED EVIDENCE PUBLICATION")

    VALIDATION.mkdir(
        parents=True,
        exist_ok=True
    )

    DOCUMENTATION.mkdir(
        parents=True,
        exist_ok=True
    )

    document_destination = (
        DOCUMENTATION / document.name
    )

    destinations = [
        VALIDATION / filename
        for filename in FILES.values()
    ]

    destinations.append(
        document_destination
    )

    collisions = [
        str(path)
        for path in destinations
        if path.exists()
    ]

    require(
        "No existing evidence will be overwritten",
        not collisions,
        "; ".join(collisions)
    )

    published = []

    try:

        # Publish detailed reports first.

        for key, filename in FILES.items():

            if key in (
                "summary",
                "certificate",
                "log"
            ):

                continue

            source = ARCHIVE / filename

            destination = VALIDATION / filename

            with source.open("rb") as input_file:

                with destination.open("xb") as output_file:

                    published.append(destination)

                    shutil.copyfileobj(
                        input_file,
                        output_file
                    )

            if sha256(source) != sha256(destination):

                raise RuntimeError(
                    f"Publication checksum mismatch: {filename}"
                )

        with document.open("rb") as input_file:

            with document_destination.open("xb") as output_file:

                published.append(document_destination)

                shutil.copyfileobj(
                    input_file,
                    output_file
                )

        if sha256(document) != sha256(document_destination):

            raise RuntimeError(
                "Calculation standards publication mismatch"
            )

        # Finalize the control register before certification.

        control(
            "Detailed evidence and documentation published",
            True
        )

        controls_path = ARCHIVE / FILES["controls"]

        write_csv(
            controls_path,
            CONTROLS
        )

        # Only update the file created by this execution.

        controls_destination = (
            VALIDATION / FILES["controls"]
        )

        if controls_destination not in published:

            raise RuntimeError(
                "Unexpected control publication destination"
            )

        shutil.copyfile(
            controls_path,
            controls_destination
        )

        if sha256(controls_path) != sha256(controls_destination):

            raise RuntimeError(
                "Final control register checksum mismatch"
            )

        summary = generate_summary(
            True,
            True
        )

        (ARCHIVE / FILES["summary"]).write_text(
            summary,
            encoding="utf-8"
        )

        generate_certificate(
            True,
            True,
            document
        )

        (ARCHIVE / FILES["log"]).write_text(
            "\n".join(LOG_LINES) + "\n\n" + summary,
            encoding="utf-8"
        )

        # Publish certificate last.

        for key in (
            "summary",
            "log",
            "certificate"
        ):

            source = ARCHIVE / FILES[key]

            destination = VALIDATION / FILES[key]

            with source.open("rb") as input_file:

                with destination.open("xb") as output_file:

                    published.append(destination)

                    shutil.copyfileobj(
                        input_file,
                        output_file
                    )

            if sha256(source) != sha256(destination):

                raise RuntimeError(
                    f"Final evidence checksum mismatch: {key}"
                )

        return True

    except Exception:

        # Remove only files created by this publication attempt.
        # Never remove previous evidence or any database.

        for path in reversed(published):

            try:

                path.unlink(missing_ok=True)

            except OSError as error:

                log(
                    f"PUBLICATION CLEANUP WARNING: "
                    f"{path}: {error}"
                )

        raise


# ============================================================
# 24. MAIN EXECUTION
# ============================================================

def main():

    section(
        "PROCUREMENT PRECISION AND AGGREGATION VALIDATION"
    )

    log(f"Run ID: {RUN_ID}")

    log(f"Project Directory: {ROOT}")

    document = None

    execution_completed = False

    publication_completed = False

    try:

        validate_prerequisites()

        with closing(
            readonly_connection()
        ) as connection:

            validate_production(connection)

            validate_monetary_precision(connection)

            validate_quantity_precision(connection)

            validate_integer_safety(connection)

            validate_purchase_orders(connection)

            validate_purchase_invoices(connection)

            validate_price_variance(connection)

            validate_invoice_balances(connection)

            validate_supplier_aggregation(connection)

            validate_monthly_aggregation(connection)

            validate_ageing_aggregation(connection)

            validate_fanout(connection)

            validate_kpis(connection)

        establish_aggregation_standards()

        establish_kpi_continuity()

        establish_governance_review()

        execution_completed = True

    except Exception as error:

        control(
            "Validation execution completed",
            False,
            str(error)
        )

        log(traceback.format_exc())

    finally:

        try:

            validate_preservation()

        except Exception as error:

            control(
                "Preservation verification completed",
                False,
                str(error)
            )

            log(traceback.format_exc())

    technical_passed = (
        execution_completed
        and bool(CONTROLS)
        and all(
            row["Status"] == "PASS"
            for row in CONTROLS
        )
        and len(HASHES_AFTER) == 4
        and HASHES_AFTER == HASHES_BEFORE
    )

    if technical_passed:

        try:

            document = generate_documentation()

            control(
                "Calculation standards document generated",
                document.is_file()
                and document.stat().st_size > 0
            )

            write_reports()

            publication_completed = publish_evidence(
                document
            )

        except Exception as error:

            control(
                "Controlled evidence publication",
                False,
                str(error)
            )

            log(traceback.format_exc())

            publication_completed = False

    technical_passed = (
        technical_passed
        and all(
            row["Status"] == "PASS"
            for row in CONTROLS
        )
    )

    if not publication_completed:

        write_reports()

        summary = generate_summary(
            technical_passed,
            False
        )

        (ARCHIVE / FILES["summary"]).write_text(
            summary,
            encoding="utf-8"
        )

        generate_certificate(
            technical_passed,
            False,
            document
        )

        (ARCHIVE / FILES["log"]).write_text(
            "\n".join(LOG_LINES) + "\n\n" + summary,
            encoding="utf-8"
        )

    final_summary = (
        ARCHIVE / FILES["summary"]
    ).read_text(
        encoding="utf-8"
    )

    print("\n" + final_summary, flush=True)

    if technical_passed and publication_completed:

        print(
            "\nSUCCESS: Ready for Script 28.",
            flush=True
        )

        return 0

    print(
        "\nSTOP: Review the archived validation evidence.",
        flush=True
    )

    return 1


if __name__ == "__main__":

    raise SystemExit(main())