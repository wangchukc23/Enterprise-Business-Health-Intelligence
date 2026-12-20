"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
============================================================
Stage 4.7.4.4A
Procurement Precision and Aggregation Preflight

Version: 1.0

Database access: Read-only
Dependencies: Python standard library
============================================================
"""

from pathlib import Path
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from contextlib import closing

import sqlite3
import hashlib
import json
import csv
import time
import traceback


# ============================================================
# 1. CONFIGURATION
# ============================================================

START_TIME = time.perf_counter()

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"

VALIDATION = SQL_ROOT / "Validation"

DATABASE = SQL_ROOT / "Database"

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

EXPECTED_HASH = (
    "E2D785C29B4205FBAD7D4F8521F68DF"
    "DAF3723031C245AD96A0D5181FB350B11"
)

EXPECTED_PROMOTION_RUN = "20261211_053511_500422"

ARCHIVE = (
    DATABASE
    / "Backups"
    / "Procurement_Precision_Preflight_Runs"
    / RUN_ID
)

ARCHIVE.mkdir(parents=True, exist_ok=False)

REPORT = ARCHIVE / "procurement_precision_preflight.txt"

CERTIFICATE = ARCHIVE / "procurement_precision_preflight.json"

CONTROLS = []

REPORT_LINES = []

HASHES_BEFORE = {}

HASHES_AFTER = {}

EVIDENCE_HASHES = {}

VIEW_SCHEMAS = {}

MONETARY_RESULTS = []

CERTIFICATE_CONTENT = {}

METRICS = {}

EXPECTED_VIEWS = {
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
    "vw_prc_payables_ageing": 6,
    "vw_prc_supplier_performance": 110,
    "vw_prc_monthly_order_performance": 36,
    "vw_prc_monthly_invoice_performance": 36,
    "vw_prc_monthly_payment_performance": 37
}

MONETARY_FIELDS = {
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


# ============================================================
# 2. SUPPORT FUNCTIONS
# ============================================================

def log(message):

    message = str(message)

    REPORT_LINES.append(message)

    print(message, flush=True)


def section(title):

    log("\n" + "=" * 78)

    log(title)

    log("=" * 78)


def control(name, passed, details=""):

    passed = bool(passed)

    status = "PASS" if passed else "FAIL"

    CONTROLS.append({
        "Control": name,
        "Status": status,
        "Details": str(details)
    })

    log(f"{status}: {name}")

    if details:

        log(f"    {details}")

    return passed


def require(name, passed, details=""):

    if not control(name, passed, details):

        raise RuntimeError(
            f"Required control failed: {name}"
        )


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

        reader = csv.DictReader(file)

        return reader.fieldnames, list(reader)


def minor_units(value):

    amount = Decimal(str(value))

    if not amount.is_finite():

        raise ValueError(
            f"Nonfinite monetary amount: {value}"
        )

    scaled = amount * 100

    if scaled != scaled.to_integral_value():

        raise ValueError(
            f"Amount exceeds two-decimal precision: {value}"
        )

    return int(scaled)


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


# ============================================================
# 3. DATABASE BASELINE VERIFICATION
# ============================================================

def validate_database_baseline():

    section("DATABASE BASELINE VERIFICATION")

    for name, path in DATABASES.items():

        require(
            f"{name}: database exists",
            path.is_file()
        )

        require(
            f"{name}: database nonempty",
            path.stat().st_size > 0
        )

        require(
            f"{name}: no SQLite sidecars",
            not sidecars(path)
        )

        HASHES_BEFORE[name] = sha256(path)

        log(
            f"    SHA256: {HASHES_BEFORE[name]}"
        )

    require(
        "Production matches promoted database checksum",
        HASHES_BEFORE["Production"] == EXPECTED_HASH
    )

    require(
        "Production matches procurement development",
        HASHES_BEFORE["Production"]
        == HASHES_BEFORE["Procurement Development"]
    )


# ============================================================
# 4. PROMOTION CERTIFICATE INSPECTION
# ============================================================

def inspect_promotion_certificate():

    section("PRODUCTION PROMOTION CERTIFICATE")

    path = (
        VALIDATION
        / "406_procurement_production_promotion_certificate.json"
    )

    require(
        "Production promotion certificate exists",
        path.is_file()
    )

    certificate = read_json(path)

    CERTIFICATE_CONTENT.update(certificate)

    EVIDENCE_HASHES[path.name] = sha256(path)

    log("\nACTUAL CERTIFICATE STRUCTURE")

    log(
        json.dumps(
            certificate,
            indent=4,
            default=str
        )
    )

    expected = {
        "Run_ID": EXPECTED_PROMOTION_RUN,

        "Technical_Validation_Passed": True,

        "Production_Promotion_Performed": True,

        "Validation_Controls_Passed": 1147,

        "Validation_Controls_Failed": 0,

        "Critical_Exceptions": 0,

        "Evidence_Publication_Completed": True
    }

    for field, value in expected.items():

        require(
            f"Certificate field: {field}",
            certificate.get(field) == value,
            f"Actual={certificate.get(field)}"
        )

    verified = set()

    for register_name in (
        "Validation_Report_SHA256",
        "Input_Evidence_SHA256"
    ):

        register = certificate.get(
            register_name
        )

        if register is None:

            log(
                f"SCHEMA OBSERVATION: "
                f"{register_name} is not present."
            )

            continue

        require(
            f"{register_name}: valid register",
            isinstance(register, dict)
            and bool(register)
        )

        for filename, expected_hash in register.items():

            require(
                f"Safe evidence filename: {filename}",
                Path(filename).name == filename
            )

            evidence = VALIDATION / filename

            require(
                f"Evidence exists: {filename}",
                evidence.is_file()
            )

            actual_hash = sha256(evidence)

            require(
                f"Evidence checksum: {filename}",
                actual_hash == str(expected_hash).upper()
            )

            EVIDENCE_HASHES[filename] = actual_hash

            verified.add(filename)

    require(
        "Promotion certificate contains verified evidence",
        bool(verified)
    )

    METRICS[
        "Previous_Evidence_Files_Verified"
    ] = len(verified)


# ============================================================
# 5. DATABASE INTEGRITY
# ============================================================

def validate_integrity(connection):

    section("PRODUCTION DATABASE INTEGRITY")

    integrity = [
        row[0]
        for row in connection.execute(
            "PRAGMA integrity_check"
        )
    ]

    require(
        "Production integrity check",
        integrity == ["ok"]
    )

    foreign_key_violations = (
        connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()
    )

    require(
        "Zero foreign key violations",
        not foreign_key_violations
    )

    tables = [
        row[0]
        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            """
        )
    ]

    views = [
        row[0]
        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
            """
        )
    ]

    require(
        "85 production tables",
        len(tables) == 85
    )

    require(
        "48 production analytical views",
        len(views) == 48
    )

    require(
        "8 Finance analytical views",
        sum(
            name.startswith("vw_fin_")
            for name in views
        ) == 8
    )

    require(
        "20 Sales analytical views",
        sum(
            name.startswith("vw_sales_")
            for name in views
        ) == 20
    )

    require(
        "20 Procurement analytical views",
        {
            name
            for name in views
            if name.startswith("vw_prc_")
        } == set(EXPECTED_VIEWS)
    )

    METRICS["Production_Tables"] = len(tables)

    METRICS["Production_Views"] = len(views)


# ============================================================
# 6. PROCUREMENT VIEW SCHEMA INSPECTION
# ============================================================

def inspect_procurement_views(connection):

    section("ACTUAL PROCUREMENT VIEW SCHEMAS")

    total_records = 0

    total_columns = 0

    for view, expected_count in EXPECTED_VIEWS.items():

        log("\n" + "-" * 78)

        log(f"VIEW: {view}")

        schema = [
            dict(row)
            for row in connection.execute(
                f"PRAGMA table_info({quote(view)})"
            )
        ]

        require(
            f"{view}: schema available",
            bool(schema)
        )

        actual_count = connection.execute(
            f"SELECT COUNT(*) FROM {quote(view)}"
        ).fetchone()[0]

        require(
            f"{view}: record count",
            actual_count == expected_count,
            f"Records={actual_count}"
        )

        definition = connection.execute(
            """
            SELECT sql
            FROM sqlite_master
            WHERE type = 'view'
              AND name = ?
            """,
            (view,)
        ).fetchone()[0]

        require(
            f"{view}: SQL definition available",
            bool(definition)
        )

        columns = []

        for column in schema:

            column_name = column["name"]

            declared_type = (
                column["type"]
                or "UNDECLARED"
            )

            columns.append({
                "Column": column_name,
                "Declared_Type": declared_type
            })

            log(
                f"    {column_name}: "
                f"{declared_type}"
            )

        # Profile calculated fields without exposing
        # supplier names, contact information or banking data.

        profiles = []

        for column in columns:

            name = column["Column"]

            lowered = name.casefold()

            if not any(
                token in lowered
                for token in (
                    "minor",
                    "quantity",
                    "days",
                    "rate",
                    "percentage",
                    "pct",
                    "eligible",
                    "completed",
                    "ontime",
                    "on_time",
                    "match",
                    "variance",
                    "balance",
                    "classification",
                    "ageing",
                    "settlement"
                )
            ):

                continue

            expression = quote(name)

            profile = connection.execute(
                f"""
                SELECT
                    COUNT(*) - COUNT({expression}),
                    MIN({expression}),
                    MAX({expression})
                FROM {quote(view)}
                """
            ).fetchone()

            profiles.append({
                "Column": name,
                "Null_Count": profile[0],
                "Minimum": profile[1],
                "Maximum": profile[2]
            })

        VIEW_SCHEMAS[view] = {
            "Records": actual_count,
            "Columns": columns,
            "Calculated_Field_Profiles": profiles,
            "SQL_Definition": definition
        }

        total_records += actual_count

        total_columns += len(columns)

        log("\nCALCULATED FIELD PROFILES")

        log(
            json.dumps(
                profiles,
                indent=4,
                default=str
            )
        )

        log("\nSQL DEFINITION")

        log(definition)

    require(
        "All procurement view records reconcile",
        total_records == 438170
    )

    METRICS.update({
        "Procurement_Views_Inspected": len(VIEW_SCHEMAS),

        "Procurement_View_Records": total_records,

        "Procurement_View_Columns": total_columns
    })


# ============================================================
# 7. PREVIOUS PRECISION EVIDENCE INSPECTION
# ============================================================

def inspect_previous_precision_evidence():

    section("PREVIOUS MONETARY PRECISION EVIDENCE")

    filenames = [
        "320_procurement_sql_monetary_precision.csv",
        "331_procurement_sql_view_specifications.csv",
        "333_procurement_sql_kpi_mapping.csv",
        "335_procurement_sql_measure_reconciliation.csv",
        "366_procurement_independent_monetary_validation.csv",
        "376_procurement_benchmark_reconciliation.csv",
        "385_procurement_benchmark_traceability.csv"
    ]

    for filename in filenames:

        path = VALIDATION / filename

        require(
            f"Required evidence exists: {filename}",
            path.is_file()
        )

        actual_hash = sha256(path)

        if filename in EVIDENCE_HASHES:

            require(
                f"Evidence checksum remains consistent: {filename}",
                EVIDENCE_HASHES[filename] == actual_hash
            )

        EVIDENCE_HASHES[filename] = actual_hash

        fields, rows = read_csv(path)

        log("\n" + "-" * 78)

        log(f"FILE: {filename}")

        log(f"Records: {len(rows)}")

        log(f"Columns: {fields}")

        if filename.startswith(
            ("320_", "333_", "335_", "376_", "385_")
        ):

            log(
                json.dumps(
                    rows,
                    indent=4,
                    default=str
                )
            )

        else:

            log(
                json.dumps(
                    rows[:2],
                    indent=4,
                    default=str
                )
            )


# ============================================================
# 8. EXACT MONETARY PRECISION VALIDATION
# ============================================================

def validate_monetary_precision(connection):

    section("EXACT MONETARY PRECISION VALIDATION")

    total_values = 0

    total_mismatches = 0

    for table, columns in MONETARY_FIELDS.items():

        for column in columns:

            field = quote(column)

            expression = (
                f"CAST(ROUND(CAST({field} AS REAL)"
                f" * 100, 0) AS INTEGER)"
            )

            sql = f"""
                SELECT
                    {field},
                    {expression}
                FROM {quote(table)}
            """

            populated = 0

            nulls = 0

            mismatches = 0

            exact_total = 0

            sqlite_total = 0

            absolute_total = 0

            maximum_scale = 0

            for raw, converted in connection.execute(sql):

                if raw is None:

                    nulls += 1

                    if converted is not None:

                        mismatches += 1

                    continue

                amount = Decimal(str(raw))

                maximum_scale = max(
                    maximum_scale,
                    max(
                        0,
                        -amount.as_tuple().exponent
                    )
                )

                expected = minor_units(raw)

                populated += 1

                exact_total += expected

                absolute_total += abs(expected)

                if converted is None:

                    mismatches += 1

                else:

                    sqlite_total += converted

                    if converted != expected:

                        mismatches += 1

            require(
                f"{table}.{column}: exact conversion",
                mismatches == 0
            )

            require(
                f"{table}.{column}: exact aggregation",
                exact_total == sqlite_total
            )

            require(
                f"{table}.{column}: integer aggregation safety",
                absolute_total <= 9223372036854775807
            )

            result = {
                "Table": table,
                "Column": column,
                "Populated_Values": populated,
                "Null_Values": nulls,
                "Maximum_Scale": maximum_scale,
                "Exact_Minor_Total": exact_total,
                "SQLite_Minor_Total": sqlite_total,
                "Major_Unit_Total": str(
                    Decimal(exact_total) / 100
                ),
                "Conversion_Mismatches": mismatches
            }

            MONETARY_RESULTS.append(result)

            total_values += populated

            total_mismatches += mismatches

            log(
                json.dumps(
                    result,
                    indent=4
                )
            )

    require(
        "11 monetary fields validated",
        len(MONETARY_RESULTS) == 11
    )

    require(
        "365512 populated monetary values validated",
        total_values == 365512
    )

    require(
        "Zero monetary conversion mismatches",
        total_mismatches == 0
    )

    METRICS.update({
        "Monetary_Fields_Validated": len(MONETARY_RESULTS),

        "Monetary_Values_Validated": total_values,

        "Monetary_Conversion_Mismatches": total_mismatches
    })


# ============================================================
# 9. CORE BENCHMARK RECONCILIATION
# ============================================================

def validate_core_benchmarks():

    section("CORE MONETARY BENCHMARK RECONCILIATION")

    lookup = {
        (
            row["Table"],
            row["Column"]
        ): row["Exact_Minor_Total"]

        for row in MONETARY_RESULTS
    }

    benchmarks = [
        (
            "Purchase order commitments",
            ("PurchaseOrder", "OrderTotal"),
            5395414552
        ),

        (
            "Purchase order line totals",
            ("PurchaseOrderLine", "LineTotal"),
            5395414552
        ),

        (
            "Recorded goods receipt costs",
            ("GoodsReceiptLine", "ExtendedStandardCost"),
            5333688022
        ),

        (
            "Purchase invoice subtotal",
            ("PurchaseInvoice", "SubTotal"),
            5630472449
        ),

        (
            "Purchase invoice tax",
            ("PurchaseInvoice", "TaxAmount"),
            15658838
        ),

        (
            "Purchase invoice grand total",
            ("PurchaseInvoice", "GrandTotal"),
            5646131287
        ),

        (
            "Purchase invoice line totals",
            ("PurchaseInvoiceLine", "LineTotal"),
            5630472449
        ),

        (
            "Recorded disbursement payments",
            ("DisbursementPayment", "Amount"),
            5195154450
        )
    ]

    for name, key, expected in benchmarks:

        actual = lookup[key]

        require(
            name,
            actual == expected,
            f"Actual={actual}; Expected={expected}"
        )

    require(
        "Invoice subtotal plus tax equals grand total",
        lookup[("PurchaseInvoice", "SubTotal")]
        + lookup[("PurchaseInvoice", "TaxAmount")]
        == lookup[("PurchaseInvoice", "GrandTotal")]
    )

    METRICS[
        "Core_Monetary_Benchmarks_Verified"
    ] = len(benchmarks) + 1


# ============================================================
# 10. DATABASE AND EVIDENCE PRESERVATION
# ============================================================

def validate_preservation():

    section("DATABASE AND EVIDENCE PRESERVATION")

    for name, path in DATABASES.items():

        if name not in HASHES_BEFORE:

            continue

        actual = sha256(path)

        HASHES_AFTER[name] = actual

        control(
            f"{name}: database unchanged",
            actual == HASHES_BEFORE[name]
        )

        control(
            f"{name}: no SQLite sidecars",
            not sidecars(path)
        )

    for filename, expected in EVIDENCE_HASHES.items():

        path = VALIDATION / filename

        control(
            f"Previous evidence unchanged: {filename}",
            path.is_file()
            and sha256(path) == expected
        )


# ============================================================
# 11. FINAL REPORT
# ============================================================

def generate_report():

    passed = sum(
        row["Status"] == "PASS"
        for row in CONTROLS
    )

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    technical_passed = (
        bool(CONTROLS)
        and failed == 0
        and len(HASHES_AFTER) == len(DATABASES)
        and HASHES_AFTER == HASHES_BEFORE
        and len(VIEW_SCHEMAS) == 20
        and len(MONETARY_RESULTS) == 11
    )

    elapsed = round(
        time.perf_counter() - START_TIME,
        2
    )

    section("FINAL PREFLIGHT SUMMARY")

    log(f"Run ID: {RUN_ID}")

    log(
        "Status: "
        + (
            "PASSED"
            if technical_passed
            else "FAILED"
        )
    )

    for key, value in METRICS.items():

        log(
            f"{key.replace('_', ' ')}: {value}"
        )

    log(
        f"Validation Controls Assessed: {len(CONTROLS)}"
    )

    log(f"Validation Controls Passed: {passed}")

    log(f"Validation Controls Failed: {failed}")

    log(f"Technical Validation Passed: {technical_passed}")

    log(
        "All Databases Unchanged: "
        f"{len(HASHES_AFTER) == 4 and HASHES_AFTER == HASHES_BEFORE}"
    )

    log("Business Metric Approval Completed: False")

    log("Procurement KPIs Certified: 0")

    log("Enterprise Reporting Currency Confirmed: False")

    log("Financial Integration Approved: False")

    log(
        f"Ready For Script 27B: {technical_passed}"
    )

    log(f"Execution Time Seconds: {elapsed}")

    log(f"Run Archive: {ARCHIVE}")

    log(f"Preflight Report: {REPORT}")

    REPORT.write_text(
        "\n".join(REPORT_LINES),
        encoding="utf-8"
    )

    certificate = {
        "Project":
            "Enterprise Business Health Intelligence",

        "Stage": "4.7.4.4A",

        "Version": "1.0",

        "Run_ID": RUN_ID,

        "Previous_Promotion_Run_ID":
            EXPECTED_PROMOTION_RUN,

        "Technical_Validation_Passed":
            technical_passed,

        "Ready_For_Script_27B":
            technical_passed,

        "Validation_Controls_Assessed":
            len(CONTROLS),

        "Validation_Controls_Passed":
            passed,

        "Validation_Controls_Failed":
            failed,

        "Database_SHA256_Before":
            HASHES_BEFORE,

        "Database_SHA256_After":
            HASHES_AFTER,

        "Input_Evidence_SHA256":
            EVIDENCE_HASHES,

        "Metrics":
            METRICS,

        "View_Schemas":
            VIEW_SCHEMAS,

        "Monetary_Results":
            MONETARY_RESULTS,

        "Controls":
            CONTROLS,

        "Preflight_Report_SHA256":
            sha256(REPORT),

        "Business_Metric_Approval_Completed":
            False,

        "Procurement_KPIs_Certified":
            0,

        "Enterprise_Reporting_Currency_Confirmed":
            False,

        "Financial_Integration_Approved":
            False,

        "Completion_Date":
            datetime.now().isoformat(
                timespec="seconds"
            )
    }

    CERTIFICATE.write_text(
        json.dumps(
            certificate,
            indent=4,
            default=str
        ),
        encoding="utf-8"
    )

    return technical_passed


# ============================================================
# 12. MAIN EXECUTION
# ============================================================

def main():

    section(
        "PROCUREMENT PRECISION AND AGGREGATION PREFLIGHT"
    )

    log(f"Run ID: {RUN_ID}")

    log(f"Project Directory: {ROOT}")

    try:

        validate_database_baseline()

        inspect_promotion_certificate()

        inspect_previous_precision_evidence()

        with closing(
            readonly_connection()
        ) as connection:

            validate_integrity(connection)

            inspect_procurement_views(connection)

            validate_monetary_precision(connection)

        validate_core_benchmarks()

    except Exception as error:

        control(
            "Preflight execution completed",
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

    passed = generate_report()

    return 0 if passed else 1


if __name__ == "__main__":

    raise SystemExit(main())