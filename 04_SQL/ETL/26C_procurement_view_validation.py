"""
Enterprise Business Health Intelligence

Stage 4.7.4.3.2C
Independent Procurement View Validation

Script: 26C_procurement_view_validation.py
Version: 1.0

Objectives:
    1. Verify previous implementation certification.
    2. Independently reconcile enterprise source data.
    3. Validate all 20 procurement analytical views.
    4. Independently reproduce procurement calculations.
    5. Validate monetary precision using Decimal.
    6. Assess readiness for production promotion.

Database access:
    Production: Read-only
    Procurement Development: Read-only
    Finance Development: Protected
    Sales Development: Protected

No database modifications are permitted.
"""

from pathlib import Path
from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP, getcontext
from collections import defaultdict, Counter
from itertools import zip_longest
import sqlite3
import hashlib
import csv
import json
import shutil
import time
import traceback
import os


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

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

SQL_DIRECTORY = (
    SQL_ROOT / "Views" /
    "03_Procurement_Accounts_Payable"
)

PREVIOUS_CERTIFICATE = (
    VALIDATION /
    "360_procurement_view_implementation_certificate.json"
)

PREIMPLEMENTATION_CERTIFICATE = (
    VALIDATION /
    "339_procurement_sql_preimplementation_certificate.json"
)

SPECIFICATIONS = (
    VALIDATION /
    "331_procurement_sql_view_specifications.csv"
)

DEPENDENCIES = (
    VALIDATION /
    "332_procurement_sql_view_dependencies.csv"
)

EXPECTED_PRODUCTION_HASH = (
    "A5E569601036852E665055562091165D84"
    "D2B1209F49572C193BE2F50CB64264"
)

EXPECTED_DEVELOPMENT_HASH = (
    "E2D785C29B4205FBAD7D4F8521F68DFDA"
    "F3723031C245AD96A0D5181FB350B11"
)

EXPECTED_PREVIOUS_RUN = "20261211_050120_411526"

CUTOFF = "2027-02-23"

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

START = time.perf_counter()

ARCHIVE = (
    DATABASE / "Backups" /
    "Procurement_Independent_Validation_Runs" /
    RUN_ID
)

ARCHIVE.mkdir(
    parents=True,
    exist_ok=False
)

REPORTS = {
    "prerequisites":
        "362_procurement_independent_prerequisites.csv",

    "source":
        "363_procurement_source_cell_reconciliation.csv",

    "existing":
        "364_procurement_existing_view_preservation.csv",

    "views":
        "365_procurement_independent_view_validation.csv",

    "precision":
        "366_procurement_independent_monetary_validation.csv",

    "requisition":
        "367_procurement_requisition_validation.csv",

    "fulfilment":
        "368_procurement_fulfilment_validation.csv",

    "delivery":
        "369_procurement_delivery_validation.csv",

    "matching":
        "370_procurement_three_way_validation.csv",

    "variance":
        "371_procurement_price_variance_validation.csv",

    "payments":
        "372_procurement_payment_allocation_validation.csv",

    "balances":
        "373_procurement_invoice_balance_validation.csv",

    "supplier":
        "374_procurement_supplier_validation.csv",

    "monthly":
        "375_procurement_monthly_validation.csv",

    "benchmarks":
        "376_procurement_benchmark_reconciliation.csv",

    "dependencies":
        "377_procurement_dependency_validation.csv",

    "governance":
        "378_procurement_independent_review_register.csv",

    "controls":
        "379_procurement_independent_validation_controls.csv",

    "exceptions":
        "380_procurement_independent_validation_exceptions.csv",

    "summary":
        "381_procurement_independent_validation_summary.txt",

    "certificate":
        "382_procurement_independent_validation_certificate.json",

    "log":
        "383_procurement_independent_validation_execution.log"
}

DATABASE_PATHS = {
    "Production": PRODUCTION,
    "Procurement Development": DEVELOPMENT,
    "Finance Development": FINANCE_DEV,
    "Sales Development": SALES_DEV
}

PROCUREMENT_COUNTS = {
    "Supplier": 110,
    "PurchaseRequisition": 25364,
    "PurchaseOrder": 18832,
    "PurchaseOrderLine": 24842,
    "GoodsReceipt": 27683,
    "GoodsReceiptLine": 29597,
    "PurchaseInvoice": 40204,
    "PurchaseInvoiceLine": 40648,
    "DisbursementPayment": 40127
}

CONTROLS = []
EXCEPTIONS = []
LOG = []
METRICS = {}

INITIAL_HASHES = {}
FINAL_HASHES = {}
PUBLISHED_FILES = []

PROD = None
DEV = None

PREVIOUS = {}
PREIMPLEMENTATION = {}

TECHNICAL_PASSED = False
PUBLICATION_COMPLETED = False

SOURCE_CELLS = 0
SOURCE_RECORDS = 0
EXISTING_VIEW_CELLS = 0
MEASURE_COMPARISONS = 0
MEASURE_MISMATCHES = 0

D0 = Decimal("0")
D100 = Decimal("100")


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


def check(name, condition, details=""):

    passed = bool(condition)

    CONTROLS.append({
        "Run_ID": RUN_ID,
        "Control": name,
        "Status": "PASS" if passed else "FAIL",
        "Details": str(details)
    })

    log(
        f"{'PASS' if passed else 'FAIL'}: "
        f"{name}"
    )

    if not passed:

        EXCEPTIONS.append({
            "Run_ID": RUN_ID,
            "Severity": "Critical",
            "Category": "Validation",
            "Description": name,
            "Details": str(details)
        })

    return passed


def require(name, condition, details=""):

    if not check(name, condition, details):

        raise RuntimeError(
            f"{name}: {details}"
        )


def review(category, description, details=""):

    EXCEPTIONS.append({
        "Run_ID": RUN_ID,
        "Severity": "Review",
        "Category": category,
        "Description": description,
        "Details": str(details)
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


def qi(identifier):

    return (
        '"' +
        str(identifier).replace('"', '""') +
        '"'
    )


def read_csv(path):

    with Path(path).open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def read_json(path):

    return json.loads(
        Path(path).read_text(
            encoding="utf-8-sig"
        )
    )


def save_csv(report_key, records, columns=None):

    records = list(records)

    if columns is None:

        columns = list(
            dict.fromkeys(
                key
                for record in records
                for key in record
            )
        )

    if not columns:

        columns = ["Run_ID", "Status"]

    path = ARCHIVE / REPORTS[report_key]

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

    con.execute("PRAGMA query_only = ON")

    return con


def scalar(con, sql, parameters=()):

    return con.execute(
        sql,
        parameters
    ).fetchone()[0]


def rows(con, sql, parameters=()):

    return [
        dict(row)

        for row in con.execute(
            sql,
            parameters
        )
    ]


def table_rows(con, table):

    return rows(
        con,
        f"SELECT * FROM {qi(table)}"
    )


def indexed(con, table, key):

    result = {}

    for record in table_rows(con, table):

        identifier = record[key]

        if identifier in result:

            raise RuntimeError(
                f"Duplicate key: {table}.{key}: "
                f"{identifier}"
            )

        result[identifier] = record

    return result


def decimal_value(value):

    if value is None:

        return None

    result = Decimal(str(value))

    if not result.is_finite():

        raise ValueError(
            f"Non-finite numeric value: {value}"
        )

    return result


def minor(value):

    if value is None:

        return None

    return int(
        (
            decimal_value(value) * D100
        ).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def quantity(value):

    if value is None:

        return D0

    return decimal_value(value)


def days_between(start, end):

    if not start or not end:

        return None

    return (
        date.fromisoformat(end)
        - date.fromisoformat(start)
    ).days


def percentage(numerator, denominator):

    if not denominator:

        return None

    return (
        Decimal(numerator)
        * D100
        / Decimal(denominator)
    )


def equivalent(expected, actual, tolerance=None):

    if expected is None or actual is None:

        return expected is None and actual is None

    if tolerance is not None:

        return abs(
            decimal_value(expected)
            - decimal_value(actual)
        ) <= Decimal(str(tolerance))

    return expected == actual


def compare_fields(
    identifier,
    expected,
    actual,
    tolerances=None
):

    global MEASURE_COMPARISONS
    global MEASURE_MISMATCHES

    tolerances = tolerances or {}

    mismatches = []

    for field, expected_value in expected.items():

        MEASURE_COMPARISONS += 1

        if field not in actual:

            mismatches.append(
                f"{field}: missing column"
            )

            MEASURE_MISMATCHES += 1
            continue

        actual_value = actual[field]

        if not equivalent(
            expected_value,
            actual_value,
            tolerances.get(field)
        ):

            mismatches.append(
                f"{field}: expected={expected_value}; "
                f"actual={actual_value}"
            )

            MEASURE_MISMATCHES += 1

    return {
        "Run_ID": RUN_ID,
        "Record_Key": identifier,
        "Fields_Compared": len(expected),
        "Mismatch_Count": len(mismatches),
        "Mismatch_Details": " | ".join(mismatches),
        "Status": "PASS" if not mismatches else "FAIL"
    }


def finish_comparison(report_key, records):

    save_csv(report_key, records)

    failed = sum(
        record["Status"] == "FAIL"
        for record in records
    )

    check(
        f"{report_key}: independent record validation",
        failed == 0,
        f"Records={len(records)}; Failed={failed}"
    )


def schema_inventory(con, object_type):

    return {
        row["name"]: row["sql"]

        for row in rows(
            con,
            """
            SELECT name, sql
            FROM sqlite_master
            WHERE type = ?
              AND name NOT LIKE 'sqlite_%'
            """,
            (object_type,)
        )
    }


def table_info(con, table):

    return rows(
        con,
        f"PRAGMA table_info({qi(table)})"
    )


def primary_keys(con, table):

    columns = table_info(con, table)

    return [
        column["name"]

        for column in sorted(
            columns,
            key=lambda x: x["pk"]
        )

        if column["pk"] > 0
    ]


def parse_keys(value):

    return [
        part.strip()
        for part in value.split("|")
        if part.strip()
    ]


def period(value):

    return (
        int(value[:4]),
        int(value[5:7])
    )


def integrity(con, label):

    require(
        f"{label}: SQLite integrity",
        [
            row[0]
            for row in con.execute(
                "PRAGMA integrity_check"
            )
        ] == ["ok"]
    )

    require(
        f"{label}: foreign key integrity",
        not con.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()
    )


# ============================================================
# 3. PREREQUISITE AND CERTIFICATION VALIDATION
# ============================================================

def validate_prerequisites():

    global PREVIOUS
    global PREIMPLEMENTATION

    section("PREREQUISITE AND CERTIFICATION VALIDATION")

    evidence = []

    for label, path in DATABASE_PATHS.items():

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
        "Production checksum matches baseline",
        INITIAL_HASHES["Production"]
        == EXPECTED_PRODUCTION_HASH
    )

    require(
        "Development checksum matches implementation",
        INITIAL_HASHES["Procurement Development"]
        == EXPECTED_DEVELOPMENT_HASH
    )

    require(
        "All database paths distinct",
        len({
            str(path.resolve()).lower()
            for path in DATABASE_PATHS.values()
        }) == 4
    )

    require(
        "Canonical output destinations unused",
        not any(
            (VALIDATION / filename).exists()
            for filename in REPORTS.values()
        )
    )

    require(
        "Implementation certificate available",
        PREVIOUS_CERTIFICATE.is_file()
    )

    PREVIOUS = read_json(
        PREVIOUS_CERTIFICATE
    )

    require(
        "Implementation run ID correct",
        PREVIOUS["Run_ID"]
        == EXPECTED_PREVIOUS_RUN
    )

    require(
        "Implementation stage correct",
        PREVIOUS["Stage"] == "4.7.4.3.2B"
    )

    for field in [
        "Technical_Validation_Passed",
        "Stage_4_7_4_3_2B_Technically_Completed",
        "Ready_For_Independent_View_Validation",
        "Evidence_Publication_Completed",
        "Production_Unchanged",
        "Finance_Development_Unchanged",
        "Sales_Development_Unchanged"
    ]:

        require(
            f"Implementation certificate: {field}",
            PREVIOUS[field] is True
        )

    require(
        "517 implementation controls passed",
        PREVIOUS["Validation_Controls_Assessed"]
        == PREVIOUS["Validation_Controls_Passed"]
        == 517
    )

    require(
        "No implementation control failures",
        PREVIOUS["Validation_Controls_Failed"] == 0
    )

    require(
        "No implementation critical exceptions",
        PREVIOUS["Critical_Exceptions"] == 0
    )

    require(
        "Development certificate checksum verified",
        PREVIOUS["Procurement_Development_SHA256"]
        == INITIAL_HASHES["Procurement Development"]
    )

    require(
        "Preimplementation certificate available",
        PREIMPLEMENTATION_CERTIFICATE.is_file()
    )

    PREIMPLEMENTATION = read_json(
        PREIMPLEMENTATION_CERTIFICATE
    )

    require(
        "Preimplementation technical validation passed",
        PREIMPLEMENTATION["Technical_Validation_Passed"]
        is True
    )

    require(
        "331 preimplementation controls passed",
        PREIMPLEMENTATION["Validation_Controls_Passed"]
        == 331
    )

    require(
        "Preimplementation production checksum verified",
        PREIMPLEMENTATION["Production_SHA256_After"]
        == INITIAL_HASHES["Production"]
    )

    for label, certificate in [
        ("Implementation", PREVIOUS),
        ("Preimplementation", PREIMPLEMENTATION)
    ]:

        for filename, expected in sorted(
            certificate[
                "Validation_Report_SHA256"
            ].items()
        ):

            path = VALIDATION / Path(filename).name

            require(
                f"{label} evidence exists: {filename}",
                path.is_file()
            )

            actual = sha256(path)

            require(
                f"{label} evidence checksum: {filename}",
                actual == expected.upper()
            )

            evidence.append({
                "Run_ID": RUN_ID,
                "Evidence_Stage": label,
                "Evidence_File": filename,
                "Expected_SHA256": expected,
                "Actual_SHA256": actual,
                "Status": "PASS"
            })

    sql_hashes = PREVIOUS[
        "SQL_Definition_SHA256"
    ]

    require(
        "21 SQL definition files certified",
        len(sql_hashes) == 21
    )

    for filename, expected in sorted(
        sql_hashes.items()
    ):

        path = SQL_DIRECTORY / filename

        require(
            f"SQL definition exists: {filename}",
            path.is_file()
        )

        actual = sha256(path)

        require(
            f"SQL definition checksum: {filename}",
            actual == expected.upper()
        )

        evidence.append({
            "Run_ID": RUN_ID,
            "Evidence_Stage": "SQL Definition",
            "Evidence_File": filename,
            "Expected_SHA256": expected,
            "Actual_SHA256": actual,
            "Status": "PASS"
        })

    save_csv("prerequisites", evidence)

    METRICS["Evidence_Files_Verified"] = len(
        evidence
    )


# ============================================================
# 4. COMPLETE ENTERPRISE SOURCE RECONCILIATION
# ============================================================

def validate_source_data():

    global SOURCE_CELLS
    global SOURCE_RECORDS

    section("COMPLETE ENTERPRISE SOURCE RECONCILIATION")

    production_tables = schema_inventory(
        PROD,
        "table"
    )

    development_tables = schema_inventory(
        DEV,
        "table"
    )

    require(
        "All source table definitions identical",
        production_tables == development_tables
    )

    require(
        "85 enterprise tables available",
        len(production_tables) == 85
    )

    business_tables = [
        name

        for name in production_tables

        if not name.startswith("audit_")
    ]

    require(
        "82 business tables available",
        len(business_tables) == 82
    )

    source_report = []

    attribute_count = 0
    primary_key_count = 0
    foreign_key_count = 0

    for table in sorted(production_tables):

        columns = table_info(PROD, table)

        require(
            f"{table}: column definitions identical",
            columns == table_info(DEV, table)
        )

        keys = primary_keys(PROD, table)

        column_names = [
            column["name"]
            for column in columns
        ]

        ordering = keys or column_names

        order_sql = ", ".join(
            qi(name)
            for name in ordering
        )

        select_sql = (
            f"SELECT * FROM {qi(table)} "
            f"ORDER BY {order_sql}"
        )

        production_cursor = PROD.execute(
            select_sql
        )

        development_cursor = DEV.execute(
            select_sql
        )

        sentinel = object()

        record_count = 0
        cell_count = 0
        mismatches = 0
        missing_rows = 0

        for p, d in zip_longest(
            production_cursor,
            development_cursor,
            fillvalue=sentinel
        ):

            if p is sentinel or d is sentinel:

                missing_rows += 1
                continue

            record_count += 1

            for left, right in zip(p, d):

                cell_count += 1

                if (
                    left != right
                    or type(left) is not type(right)
                ):

                    mismatches += 1

        is_business = table in business_tables

        if is_business:

            SOURCE_RECORDS += record_count
            SOURCE_CELLS += cell_count

            attribute_count += len(columns)

            primary_key_count += int(
                bool(keys)
            )

            foreign_key_count += len({
                row["id"]

                for row in rows(
                    PROD,
                    f"PRAGMA foreign_key_list({qi(table)})"
                )
            })

        if table in PROCUREMENT_COUNTS:

            check(
                f"{table}: expected procurement records",
                record_count
                == PROCUREMENT_COUNTS[table]
            )

        passed = (
            mismatches == 0
            and missing_rows == 0
        )

        check(
            f"{table}: complete source-cell reconciliation",
            passed,
            f"Rows={record_count}; "
            f"Cells={cell_count}; "
            f"Mismatches={mismatches}; "
            f"MissingRows={missing_rows}"
        )

        source_report.append({
            "Run_ID": RUN_ID,
            "Table_Name": table,
            "Business_Table": is_business,
            "Records_Compared": record_count,
            "Attributes": len(columns),
            "Cells_Compared": cell_count,
            "Cell_Mismatches": mismatches,
            "Missing_Rows": missing_rows,
            "Status": "PASS" if passed else "FAIL"
        })

    check(
        "Enterprise business records reconcile",
        SOURCE_RECORDS == 2270230
    )

    check(
        "Enterprise business cells reconcile",
        SOURCE_CELLS == 28842985
    )

    check(
        "Enterprise attributes reconcile",
        attribute_count == 922
    )

    check(
        "Enterprise primary keys reconcile",
        primary_key_count == 82
    )

    check(
        "Enterprise foreign keys reconcile",
        foreign_key_count == 98
    )

    production_nonview = rows(
        PROD,
        """
        SELECT type, name, tbl_name, sql
        FROM sqlite_master
        WHERE type <> 'view'
        ORDER BY type, name
        """
    )

    development_nonview = rows(
        DEV,
        """
        SELECT type, name, tbl_name, sql
        FROM sqlite_master
        WHERE type <> 'view'
        ORDER BY type, name
        """
    )

    check(
        "All non-view schema objects preserved",
        production_nonview == development_nonview
    )

    save_csv("source", source_report)

    METRICS.update({
        "Business_Tables_Validated": 82,
        "Audit_Tables_Validated": 3,
        "Business_Records_Compared": SOURCE_RECORDS,
        "Business_Cells_Compared": SOURCE_CELLS,
        "Business_Attributes": attribute_count,
        "Primary_Keys": primary_key_count,
        "Foreign_Keys": foreign_key_count,
        "Source_Cell_Mismatches": sum(
            record["Cell_Mismatches"]
            for record in source_report
        ),
        "Source_Missing_Rows": sum(
            record["Missing_Rows"]
            for record in source_report
        )
    })


# ============================================================
# 5. EXISTING FINANCE AND SALES VIEW PRESERVATION
# ============================================================

def validate_existing_views():

    global EXISTING_VIEW_CELLS

    section("FINANCE AND SALES VIEW PRESERVATION")

    production_views = schema_inventory(
        PROD,
        "view"
    )

    development_views = schema_inventory(
        DEV,
        "view"
    )

    require(
        "Production contains 28 views",
        len(production_views) == 28
    )

    require(
        "Development contains 48 views",
        len(development_views) == 48
    )

    require(
        "Eight Finance views present",
        sum(
            name.startswith("vw_fin_")
            for name in production_views
        ) == 8
    )

    require(
        "Twenty Sales views present",
        sum(
            name.startswith("vw_sales_")
            for name in production_views
        ) == 20
    )

    report = []

    for name, definition in sorted(
        production_views.items()
    ):

        require(
            f"{name}: SQL definition preserved",
            development_views.get(name)
            == definition
        )

        p_columns = table_info(PROD, name)
        d_columns = table_info(DEV, name)

        require(
            f"{name}: analytical columns preserved",
            p_columns == d_columns
        )

        column_count = len(p_columns)

        order_sql = ", ".join(
            str(i)
            for i in range(
                1,
                column_count + 1
            )
        )

        sql = (
            f"SELECT * FROM {qi(name)} "
            f"ORDER BY {order_sql}"
        )

        p_cursor = PROD.execute(sql)
        d_cursor = DEV.execute(sql)

        sentinel = object()

        records = 0
        cells = 0
        mismatches = 0
        missing = 0

        for p, d in zip_longest(
            p_cursor,
            d_cursor,
            fillvalue=sentinel
        ):

            if p is sentinel or d is sentinel:

                missing += 1
                continue

            records += 1

            for left, right in zip(p, d):

                cells += 1

                if (
                    left != right
                    or type(left) is not type(right)
                ):

                    mismatches += 1

        EXISTING_VIEW_CELLS += cells

        passed = (
            mismatches == 0
            and missing == 0
        )

        check(
            f"{name}: complete existing view reconciliation",
            passed,
            f"Records={records}; Cells={cells}; "
            f"Mismatches={mismatches}"
        )

        report.append({
            "Run_ID": RUN_ID,
            "View_Name": name,
            "Records_Compared": records,
            "Cells_Compared": cells,
            "Cell_Mismatches": mismatches,
            "Missing_Rows": missing,
            "Status": "PASS" if passed else "FAIL"
        })

    save_csv("existing", report)

    check(
        "Existing analytical record count reconciles",
        sum(
            record["Records_Compared"]
            for record in report
        ) == 1011756
    )

    METRICS.update({
        "Finance_Views_Preserved": 8,
        "Sales_Views_Preserved": 20,
        "Existing_View_Records_Compared": sum(
            record["Records_Compared"]
            for record in report
        ),
        "Existing_View_Cells_Compared":
            EXISTING_VIEW_CELLS,
        "Existing_View_Cell_Mismatches": sum(
            record["Cell_Mismatches"]
            for record in report
        )
    })


# ============================================================
# 6. PROCUREMENT VIEW STRUCTURE AND GRAIN
# ============================================================

def validate_procurement_views():

    section("PROCUREMENT VIEW STRUCTURE AND GRAIN")

    specifications = sorted(
        read_csv(SPECIFICATIONS),
        key=lambda row: int(
            row["Creation_Order"]
        )
    )

    actual_views = schema_inventory(
        DEV,
        "view"
    )

    procurement_views = {
        name

        for name in actual_views

        if name.startswith("vw_prc_")
    }

    require(
        "Twenty procurement specifications",
        len(specifications) == 20
    )

    require(
        "Twenty procurement views available",
        len(procurement_views) == 20
    )

    require(
        "Procurement view names match specifications",
        procurement_views == {
            record["View_Name"]
            for record in specifications
        }
    )

    require(
        "Procurement views match implementation certificate",
        procurement_views == set(
            PREVIOUS["Procurement_View_Names"]
        )
    )

    report = []

    for specification in specifications:

        name = specification["View_Name"]

        keys = parse_keys(
            specification["Proposed_Primary_Key"]
        )

        columns = table_info(DEV, name)

        require(
            f"{name}: analytical key columns available",
            bool(keys)
            and set(keys) <= {
                column["name"]
                for column in columns
            }
        )

        count = scalar(
            DEV,
            f"SELECT COUNT(*) FROM {qi(name)}"
        )

        expected_text = specification[
            "Expected_Records"
        ].strip()

        expected_count = (
            int(expected_text)
            if expected_text
            else None
        )

        if expected_count is not None:

            check(
                f"{name}: expected grain count",
                count == expected_count
            )

        key_sql = ", ".join(
            qi(key)
            for key in keys
        )

        null_sql = " OR ".join(
            f"{qi(key)} IS NULL OR "
            f"TRIM(CAST({qi(key)} AS TEXT)) = ''"
            for key in keys
        )

        missing_keys = scalar(
            DEV,
            f"""
            SELECT COUNT(*)
            FROM {qi(name)}
            WHERE {null_sql}
            """
        )

        duplicate_keys = scalar(
            DEV,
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

        check(
            f"{name}: no missing analytical keys",
            missing_keys == 0
        )

        check(
            f"{name}: no duplicate analytical keys",
            duplicate_keys == 0
        )

        check(
            f"{name}: business approval remains false",
            scalar(
                DEV,
                f"""
                SELECT COUNT(*)
                FROM {qi(name)}
                WHERE BusinessApproved IS NULL
                   OR BusinessApproved <> 0
                """
            ) == 0
        )

        # Compare the published individual SQL file
        # against the actual database definition.

        filename = (
            f"{int(specification['Creation_Order']):02d}_"
            f"{name}.sql"
        )

        published_sql = (
            SQL_DIRECTORY / filename
        ).read_text(
            encoding="utf-8-sig"
        )

        actual_sql = actual_views[name]

        normalize = lambda value: (
            value.strip().rstrip(";").strip()
        )

        check(
            f"{name}: published SQL matches database",
            normalize(published_sql)
            == normalize(actual_sql)
        )

        report.append({
            "Run_ID": RUN_ID,
            "View_Name": name,
            "Analytical_Key": "|".join(keys),
            "Expected_Records": expected_count,
            "Actual_Records": count,
            "Attributes": len(columns),
            "Missing_Keys": missing_keys,
            "Duplicate_Key_Groups": duplicate_keys,
            "Business_Approved": False
        })

    save_csv("views", report)

    total_records = sum(
        record["Actual_Records"]
        for record in report
    )

    check(
        "Procurement analytical records reconcile",
        total_records == 438170
    )

    METRICS.update({
        "Procurement_Views_Validated": 20,
        "Procurement_View_Records": total_records,
        "Total_Development_Views": 48,
        "Missing_Analytical_Keys": sum(
            record["Missing_Keys"]
            for record in report
        ),
        "Duplicate_Analytical_Keys": sum(
            record["Duplicate_Key_Groups"]
            for record in report
        )
    })


# ============================================================
# 7. INDEPENDENT MONETARY PRECISION VALIDATION
# ============================================================

def validate_monetary_precision():

    section("INDEPENDENT MONETARY PRECISION VALIDATION")

    fields = [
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

    report = []

    for table, key, field, view, target in fields:

        source = {
            row[0]: row[1]

            for row in PROD.execute(
                f"""
                SELECT {qi(key)}, {qi(field)}
                FROM {qi(table)}
                """
            )
        }

        actual = {
            row[0]: row[1]

            for row in DEV.execute(
                f"""
                SELECT {qi(key)}, {qi(target)}
                FROM {qi(view)}
                """
            )
        }

        check(
            f"{table}.{field}: complete key coverage",
            set(source) == set(actual)
        )

        mismatches = 0
        populated = 0
        expected_sum = 0
        actual_sum = 0

        for identifier, value in source.items():

            expected = minor(value)

            observed = actual.get(identifier)

            if (
                expected != observed
                or (
                    observed is not None
                    and not isinstance(observed, int)
                )
            ):

                mismatches += 1

            if expected is not None:

                populated += 1
                expected_sum += expected

            if observed is not None:

                actual_sum += observed

        check(
            f"{table}.{field}: exact Decimal comparison",
            mismatches == 0
        )

        check(
            f"{table}.{field}: exact aggregate comparison",
            expected_sum == actual_sum
        )

        report.append({
            "Run_ID": RUN_ID,
            "Source_Table": table,
            "Source_Field": field,
            "Analytical_View": view,
            "Analytical_Field": target,
            "Values_Compared": populated,
            "Value_Mismatches": mismatches,
            "Expected_Total_Minor": expected_sum,
            "Actual_Total_Minor": actual_sum,
            "Status": (
                "PASS"
                if mismatches == 0
                and expected_sum == actual_sum
                else "FAIL"
            )
        })

    save_csv("precision", report)

    total_values = sum(
        record["Values_Compared"]
        for record in report
    )

    check(
        "Eleven monetary fields independently validated",
        len(report) == 11
    )

    check(
        "365512 monetary values independently validated",
        total_values == 365512
    )

    METRICS.update({
        "Monetary_Fields_Validated": len(report),
        "Monetary_Values_Validated": total_values,
        "Monetary_Value_Mismatches": sum(
            record["Value_Mismatches"]
            for record in report
        )
    })


# ============================================================
# 8. LOAD INDEPENDENT PROCUREMENT SOURCE RECORDS
# ============================================================

def load_procurement_sources():

    section("LOAD INDEPENDENT PROCUREMENT SOURCE RECORDS")

    sources = {
        "suppliers": indexed(
            PROD,
            "Supplier",
            "SupplierID"
        ),

        "requisitions": indexed(
            PROD,
            "PurchaseRequisition",
            "RequisitionID"
        ),

        "orders": indexed(
            PROD,
            "PurchaseOrder",
            "PurchaseOrderID"
        ),

        "order_lines": indexed(
            PROD,
            "PurchaseOrderLine",
            "POLineID"
        ),

        "receipts": indexed(
            PROD,
            "GoodsReceipt",
            "GoodsReceiptID"
        ),

        "receipt_lines": indexed(
            PROD,
            "GoodsReceiptLine",
            "GoodsReceiptLineID"
        ),

        "invoices": indexed(
            PROD,
            "PurchaseInvoice",
            "PurchaseInvoiceID"
        ),

        "invoice_lines": indexed(
            PROD,
            "PurchaseInvoiceLine",
            "PILineID"
        ),

        "payments": indexed(
            PROD,
            "DisbursementPayment",
            "DisbursementID"
        )
    }

    check(
        "All procurement source records loaded",
        sum(
            len(records)
            for records in sources.values()
        ) == 247407
    )

    return sources


# ============================================================
# 9. DIRECT SOURCE ATTRIBUTE VALIDATION
# ============================================================

def validate_direct_attributes(sources):

    section("DIRECT PROCUREMENT ATTRIBUTE VALIDATION")

    mappings = [
        (
            "suppliers",
            "vw_prc_supplier",
            "SupplierID"
        ),
        (
            "requisitions",
            "vw_prc_requisition",
            "RequisitionID"
        ),
        (
            "orders",
            "vw_prc_order_header",
            "PurchaseOrderID"
        ),
        (
            "order_lines",
            "vw_prc_order_line",
            "POLineID"
        ),
        (
            "receipts",
            "vw_prc_receipt_header",
            "GoodsReceiptID"
        ),
        (
            "receipt_lines",
            "vw_prc_receipt_line",
            "GoodsReceiptLineID"
        ),
        (
            "invoices",
            "vw_prc_invoice_header",
            "PurchaseInvoiceID"
        ),
        (
            "invoice_lines",
            "vw_prc_invoice_line",
            "PILineID"
        ),
        (
            "payments",
            "vw_prc_disbursement_payment",
            "DisbursementID"
        )
    ]

    comparisons = 0
    mismatches = 0

    for source_name, view, key in mappings:

        source = sources[source_name]

        actual = indexed(
            DEV,
            view,
            key
        )

        require(
            f"{view}: direct source keys identical",
            set(source) == set(actual)
        )

        local_comparisons = 0
        local_mismatches = 0

        for identifier, record in source.items():

            observed = actual[identifier]

            common_fields = (
                set(record) & set(observed)
            )

            for field in common_fields:

                local_comparisons += 1

                if record[field] != observed[field]:

                    local_mismatches += 1

            if (
                "Status" in record
                and "RecordedStatus" in observed
            ):

                local_comparisons += 1

                if (
                    record["Status"]
                    != observed["RecordedStatus"]
                ):

                    local_mismatches += 1

        check(
            f"{view}: direct source attributes reconcile",
            local_mismatches == 0,
            f"Comparisons={local_comparisons}; "
            f"Mismatches={local_mismatches}"
        )

        comparisons += local_comparisons
        mismatches += local_mismatches

    METRICS.update({
        "Direct_Procurement_Attribute_Comparisons":
            comparisons,

        "Direct_Procurement_Attribute_Mismatches":
            mismatches
    })


# ============================================================
# 10. INDEPENDENT REQUISITION CONVERSION
# ============================================================

def validate_requisitions(sources):

    section("INDEPENDENT REQUISITION CONVERSION")

    grouped = defaultdict(list)

    for line in sources["order_lines"].values():

        grouped[line["RequisitionID"]].append(
            line
        )

    actual = indexed(
        DEV,
        "vw_prc_requisition_conversion",
        "RequisitionID"
    )

    require(
        "Requisition conversion keys reconcile",
        set(actual) == set(
            sources["requisitions"]
        )
    )

    report = []
    conversion_days = []
    approval_days = []

    converted = 0

    for identifier, requisition in (
        sources["requisitions"].items()
    ):

        linked = grouped[identifier]

        order_ids = {
            line["PurchaseOrderID"]
            for line in linked
        }

        dates = [
            sources["orders"][order_id]["OrderDate"]
            for order_id in order_ids
        ]

        first_date = min(dates) if dates else None

        conversion = days_between(
            requisition["RequestDate"],
            first_date
        )

        approval = days_between(
            requisition["RequestDate"],
            requisition["ApprovedDate"]
        )

        valid_conversion = (
            conversion
            if conversion is not None
            and conversion >= 0
            else None
        )

        valid_approval = (
            approval
            if approval is not None
            and approval >= 0
            else None
        )

        if valid_conversion is not None:

            conversion_days.append(
                valid_conversion
            )

        if valid_approval is not None:

            approval_days.append(
                valid_approval
            )

        converted += int(bool(order_ids))

        expected = {
            "LinkedOrderLines": len(linked),
            "LinkedOrders": len(order_ids),
            "FirstOrderDate": first_date,
            "ApprovalDays": valid_approval,
            "ConversionDays": valid_conversion,
            "NegativeConversionCycle": int(
                conversion is not None
                and conversion < 0
            ),
            "ConvertedFlag": int(bool(order_ids))
        }

        report.append(
            compare_fields(
                identifier,
                expected,
                actual[identifier]
            )
        )

    finish_comparison(
        "requisition",
        report
    )

    METRICS.update({
        "Requisitions": len(
            sources["requisitions"]
        ),

        "Converted_Requisitions": converted,

        "Requisition_Conversion_Pct": str(
            percentage(
                converted,
                len(sources["requisitions"])
            )
        ),

        "Average_Requisition_Conversion_Days": str(
            Decimal(sum(conversion_days))
            / Decimal(len(conversion_days))
        ),

        "Average_Requisition_Approval_Days": str(
            Decimal(sum(approval_days))
            / Decimal(len(approval_days))
        )
    })


# ============================================================
# 11. INDEPENDENT ORDER FULFILMENT
# ============================================================

def validate_fulfilment(sources):

    section("INDEPENDENT ORDER FULFILMENT")

    receipt_groups = defaultdict(list)

    for line in sources["receipt_lines"].values():

        receipt_groups[line["POLineID"]].append(
            line
        )

    actual = indexed(
        DEV,
        "vw_prc_order_fulfilment",
        "POLineID"
    )

    require(
        "Order fulfilment keys reconcile",
        set(actual) == set(
            sources["order_lines"]
        )
    )

    independent = {}
    report = []
    classifications = Counter()

    for identifier, line in (
        sources["order_lines"].items()
    ):

        order = sources["orders"][
            line["PurchaseOrderID"]
        ]

        ordered = quantity(
            line["Quantity"]
        )

        receipts = receipt_groups[identifier]

        eligible = []

        item_conflicts = 0
        order_conflicts = 0
        date_conflicts = 0

        for receipt_line in receipts:

            header = sources["receipts"][
                receipt_line["GoodsReceiptID"]
            ]

            item_match = (
                receipt_line["ItemID"]
                == line["ItemID"]
            )

            order_match = (
                header["PurchaseOrderID"]
                == line["PurchaseOrderID"]
            )

            date_match = (
                header["ReceiptDate"]
                >= order["OrderDate"]
            )

            item_conflicts += int(
                not item_match
            )

            order_conflicts += int(
                not order_match
            )

            date_conflicts += int(
                not date_match
            )

            if (
                item_match
                and order_match
                and date_match
            ):

                eligible.append((
                    header["ReceiptDate"],
                    receipt_line["GoodsReceiptLineID"],
                    quantity(
                        receipt_line["QuantityReceived"]
                    )
                ))

        eligible.sort(
            key=lambda value: (
                value[0],
                value[1]
            )
        )

        cumulative = D0
        completion = None

        for receipt_date, _, received in eligible:

            cumulative += received

            if (
                completion is None
                and cumulative >= ordered
            ):

                completion = receipt_date

        if not eligible:

            classification = (
                "No observed eligible receipt"
            )

        elif cumulative < ordered:

            classification = "Partially received"

        elif cumulative == ordered:

            classification = "Fully received"

        else:

            classification = "Overreceived"

        ontime = (
            int(
                completion
                <= order["ExpectedDeliveryDate"]
            )
            if completion is not None
            else None
        )

        expected = {
            "PurchaseOrderID":
                line["PurchaseOrderID"],

            "SupplierID":
                order["SupplierID"],

            "ItemID":
                line["ItemID"],

            "OrderedQuantity":
                line["Quantity"],

            "OrderedQuantityScaled":
                int(ordered * D100),

            "ReceivedQuantityScaled":
                int(cumulative * D100),

            "EligibleReceivedQuantity":
                cumulative,

            "ReceiptLineCount":
                len(receipts),

            "EligibleReceiptLines":
                len(eligible),

            "ItemConflicts":
                item_conflicts,

            "OrderConflicts":
                order_conflicts,

            "DateConflicts":
                date_conflicts,

            "CompletionDate":
                completion,

            "FulfilmentClassification":
                classification,

            "OnTimeCompletion":
                ontime
        }

        independent[identifier] = expected

        classifications[classification] += 1

        report.append(
            compare_fields(
                identifier,
                expected,
                actual[identifier],
                {
                    "EligibleReceivedQuantity":
                        "0.00000001"
                }
            )
        )

    finish_comparison(
        "fulfilment",
        report
    )

    completed = (
        classifications["Fully received"]
        + classifications["Overreceived"]
    )

    METRICS.update({
        "Order_Lines": len(independent),

        "Fully_Received_Order_Lines":
            classifications["Fully received"],

        "Overreceived_Order_Lines":
            classifications["Overreceived"],

        "Partially_Received_Order_Lines":
            classifications["Partially received"],

        "Unreceived_Order_Lines":
            classifications[
                "No observed eligible receipt"
            ],

        "Fully_Or_Overreceived_Order_Lines":
            completed,

        "Order_Line_Fulfilment_Pct": str(
            percentage(
                completed,
                len(independent)
            )
        )
    })

    return independent


# ============================================================
# 12. INDEPENDENT SUPPLIER DELIVERY PERFORMANCE
# ============================================================

def validate_delivery(sources, fulfilment):

    section("INDEPENDENT SUPPLIER DELIVERY PERFORMANCE")

    grouped = defaultdict(list)

    for record in fulfilment.values():

        grouped[
            record["PurchaseOrderID"]
        ].append(record)

    actual = indexed(
        DEV,
        "vw_prc_delivery_performance",
        "PurchaseOrderID"
    )

    require(
        "Delivery performance keys reconcile",
        set(actual) == set(sources["orders"])
    )

    report = []
    independent = {}

    completed_orders = 0
    ontime_orders = 0

    for identifier, order in (
        sources["orders"].items()
    ):

        lines = grouped[identifier]

        dates = [
            line["CompletionDate"]

            for line in lines

            if line["CompletionDate"] is not None
        ]

        completed = bool(lines) and (
            len(lines) == len(dates)
        )

        completion = (
            max(dates)
            if completed
            else None
        )

        ontime = (
            int(
                completion
                <= order["ExpectedDeliveryDate"]
            )
            if completed
            else None
        )

        expected = {
            "SupplierID":
                order["SupplierID"],

            "OrderDate":
                order["OrderDate"],

            "ExpectedDeliveryDate":
                order["ExpectedDeliveryDate"],

            "OrderLineCount":
                len(lines),

            "CompletedLineCount":
                len(dates),

            "AllLinesCompleted":
                int(completed),

            "CompletionDate":
                completion,

            "OnTimeDelivery":
                ontime,

            "DeliveryLeadDays":
                days_between(
                    order["OrderDate"],
                    completion
                ),

            "DeliveryVarianceDays":
                days_between(
                    order["ExpectedDeliveryDate"],
                    completion
                )
        }

        independent[identifier] = expected

        completed_orders += int(completed)
        ontime_orders += int(ontime == 1)

        report.append(
            compare_fields(
                identifier,
                expected,
                actual[identifier]
            )
        )

    finish_comparison(
        "delivery",
        report
    )

    METRICS.update({
        "Completed_Orders": completed_orders,

        "On_Time_Completed_Orders":
            ontime_orders,

        "On_Time_Delivery_Pct": str(
            percentage(
                ontime_orders,
                completed_orders
            )
        )
    })

    return independent


# ============================================================
# 13. INDEPENDENT THREE-WAY MATCHING
# ============================================================

def validate_three_way_matching(sources):

    section("INDEPENDENT THREE-WAY MATCHING")

    invoiced_quantities = defaultdict(
        lambda: D0
    )

    for line in sources["invoice_lines"].values():

        receipt_id = line["GoodsReceiptLineID"]

        if receipt_id is not None:

            invoiced_quantities[receipt_id] += (
                quantity(line["Quantity"])
            )

    actual = indexed(
        DEV,
        "vw_prc_three_way_matching",
        "PILineID"
    )

    require(
        "Three-way matching keys reconcile",
        set(actual) == set(
            sources["invoice_lines"]
        )
    )

    report = []
    independent = {}

    structural_count = 0
    comparable_count = 0
    non_po_count = 0

    for identifier, line in (
        sources["invoice_lines"].items()
    ):

        invoice = sources["invoices"][
            line["PurchaseInvoiceID"]
        ]

        order_line = sources["order_lines"].get(
            line["POLineID"]
        )

        receipt_line = sources["receipt_lines"].get(
            line["GoodsReceiptLineID"]
        )

        order = (
            sources["orders"][
                order_line["PurchaseOrderID"]
            ]
            if order_line is not None
            else None
        )

        receipt = (
            sources["receipts"][
                receipt_line["GoodsReceiptID"]
            ]
            if receipt_line is not None
            else None
        )

        order_found = int(
            order_line is not None
        )

        receipt_found = int(
            receipt_line is not None
        )

        order_item_match = int(
            order_line is not None
            and line["ItemID"]
            == order_line["ItemID"]
        )

        receipt_item_match = int(
            receipt_line is not None
            and line["ItemID"]
            == receipt_line["ItemID"]
        )

        supplier_match = int(
            order is not None
            and invoice["SupplierID"]
            == order["SupplierID"]
        )

        invoice_order_match = int(
            order is not None
            and invoice["PurchaseOrderID"]
            == order["PurchaseOrderID"]
        )

        receipt_order_line_match = int(
            receipt_line is not None
            and line["POLineID"] is not None
            and receipt_line["POLineID"]
            == line["POLineID"]
        )

        receipt_order_header_match = int(
            receipt is not None
            and order is not None
            and receipt["PurchaseOrderID"]
            == order["PurchaseOrderID"]
        )

        chronology = int(
            order is not None
            and receipt is not None
            and order["OrderDate"]
            <= receipt["ReceiptDate"]
            <= invoice["InvoiceDate"]
        )

        structural = int(
            all([
                order_found,
                receipt_found,
                order_item_match,
                receipt_item_match,
                supplier_match,
                invoice_order_match,
                receipt_order_line_match,
                receipt_order_header_match
            ])
        )

        comparable = int(
            all([
                order_found,
                order_item_match,
                supplier_match,
                invoice_order_match
            ])
        )

        receipt_id = line["GoodsReceiptLineID"]

        total_invoiced = (
            invoiced_quantities[receipt_id]
            if receipt_id is not None
            else None
        )

        exceeded = (
            int(
                total_invoiced
                > quantity(
                    receipt_line["QuantityReceived"]
                )
            )
            if receipt_line is not None
            else None
        )

        if (
            line["POLineID"] is None
            and receipt_id is None
        ):

            classification = "Non-PO invoice line"
            non_po_count += 1

        elif structural:

            classification = "Structural match"

        else:

            classification = "Structural exception"

        expected = {
            "PurchaseOrderLineFound":
                order_found,

            "GoodsReceiptLineFound":
                receipt_found,

            "PurchaseOrderItemMatch":
                order_item_match,

            "ReceiptItemMatch":
                receipt_item_match,

            "SupplierMatch":
                supplier_match,

            "InvoiceOrderMatch":
                invoice_order_match,

            "ReceiptOrderLineMatch":
                receipt_order_line_match,

            "ReceiptOrderHeaderMatch":
                receipt_order_header_match,

            "ChronologyMatch":
                chronology,

            "StructuralMatch":
                structural,

            "ComparablePrice":
                comparable,

            "Classification":
                classification,

            "TotalQuantityInvoicedAgainstReceipt":
                total_invoiced,

            "ReceiptQuantityExceeded":
                exceeded,

            "UnitPriceVarianceMinor": (
                minor(line["UnitCost"])
                - minor(order_line["UnitCost"])
                if comparable
                else None
            )
        }

        independent[identifier] = expected

        structural_count += structural
        comparable_count += comparable

        report.append(
            compare_fields(
                identifier,
                expected,
                actual[identifier],
                {
                    "TotalQuantityInvoicedAgainstReceipt":
                        "0.00000001"
                }
            )
        )

    finish_comparison(
        "matching",
        report
    )

    METRICS.update({
        "Invoice_Lines_Assessed":
            len(independent),

        "Structurally_Matched_Invoice_Lines":
            structural_count,

        "Comparable_Price_Lines":
            comparable_count,

        "Non_PO_Invoice_Lines":
            non_po_count,

        "Structural_Matching_Pct": str(
            percentage(
                structural_count,
                len(independent)
            )
        )
    })

    return independent


# ============================================================
# 14. INDEPENDENT PURCHASE PRICE VARIANCE
# ============================================================

def validate_price_variance(sources, matching):

    section("INDEPENDENT PURCHASE PRICE VARIANCE")

    actual = indexed(
        DEV,
        "vw_prc_purchase_price_variance",
        "PILineID"
    )

    require(
        "Price variance keys reconcile",
        set(actual) == set(
            sources["invoice_lines"]
        )
    )

    report = []

    variance_total = 0

    for identifier, line in (
        sources["invoice_lines"].items()
    ):

        comparable = matching[
            identifier
        ]["ComparablePrice"]

        expected_variance = None

        if comparable:

            order_line = sources["order_lines"][
                line["POLineID"]
            ]

            expected_variance = minor(
                (
                    decimal_value(
                        line["UnitCost"]
                    )
                    -
                    decimal_value(
                        order_line["UnitCost"]
                    )
                )
                *
                decimal_value(
                    line["Quantity"]
                )
            )

            variance_total += expected_variance

        expected = {
            "ComparablePrice": comparable,

            "StructuralMatch":
                matching[identifier][
                    "StructuralMatch"
                ],

            "PurchasePriceVarianceMinor":
                expected_variance
        }

        report.append(
            compare_fields(
                identifier,
                expected,
                actual[identifier]
            )
        )

    finish_comparison(
        "variance",
        report
    )

    METRICS.update({
        "Price_Variance_Records_Compared":
            len(report),

        "Price_Variance_Mismatches": sum(
            record["Mismatch_Count"]
            for record in report
        ),

        "Purchase_Price_Variance_Minor":
            variance_total,

        "Purchase_Price_Variance": str(
            Decimal(variance_total) / D100
        )
    })


# ============================================================
# 15. INDEPENDENT PAYMENT ALLOCATION
# ============================================================

def validate_payments(sources):

    section("INDEPENDENT PAYMENT ALLOCATION")

    actual = indexed(
        DEV,
        "vw_prc_disbursement_payment",
        "DisbursementID"
    )

    require(
        "Payment allocation keys reconcile",
        set(actual) == set(
            sources["payments"]
        )
    )

    report = []
    eligible = defaultdict(list)

    recorded_total = 0
    allocated_total = 0
    eligible_count = 0

    for identifier, payment in (
        sources["payments"].items()
    ):

        invoice = sources["invoices"].get(
            payment["PurchaseInvoiceID"]
        )

        amount = minor(
            payment["Amount"]
        )

        recorded_total += amount

        found = int(
            invoice is not None
        )

        supplier_match = int(
            invoice is not None
            and payment["SupplierID"]
            == invoice["SupplierID"]
        )

        chronology = int(
            invoice is not None
            and payment["PaymentDate"]
            >= invoice["InvoiceDate"]
        )

        allocation = int(
            found
            and supplier_match
            and chronology
            and payment["PaymentDate"] <= CUTOFF
        )

        if allocation:

            eligible[
                payment["PurchaseInvoiceID"]
            ].append((
                payment["PaymentDate"],
                identifier,
                amount
            ))

            allocated_total += amount
            eligible_count += 1

        expected = {
            "AmountMinor":
                amount,

            "InvoiceFound":
                found,

            "SupplierMatch":
                supplier_match,

            "ChronologyMatch":
                chronology,

            "EligibleForDiagnosticAllocation":
                allocation,

            "ReportingCutoff":
                CUTOFF
        }

        report.append(
            compare_fields(
                identifier,
                expected,
                actual[identifier]
            )
        )

    finish_comparison(
        "payments",
        report
    )

    METRICS.update({
        "Payment_Records":
            len(report),

        "Eligible_Payment_Records":
            eligible_count,

        "Recorded_Payment_Value_Minor":
            recorded_total,

        "Allocated_Payment_Value_Minor":
            allocated_total
    })

    return eligible


# ============================================================
# 16. INDEPENDENT INVOICE BALANCE AND AGEING
# ============================================================

def validate_invoice_balances(sources, eligible):

    section("INDEPENDENT INVOICE BALANCE AND AGEING")

    actual = indexed(
        DEV,
        "vw_prc_invoice_balance",
        "PurchaseInvoiceID"
    )

    require(
        "Invoice balance keys reconcile",
        set(actual) == set(
            sources["invoices"]
        )
    )

    independent = {}
    report = []

    ageing = defaultdict(
        lambda: {
            "InvoiceCount": 0,
            "InvoiceAmountMinor": 0,
            "AllocatedPaymentMinor": 0,
            "OutstandingBalanceMinor": 0,
            "ExcessPaymentMinor": 0
        }
    )

    invoice_total = 0
    outstanding_total = 0
    overdue_total = 0
    excess_total = 0

    settled_count = 0
    ontime_count = 0
    status_mismatches = 0

    for identifier, invoice in (
        sources["invoices"].items()
    ):

        invoice_amount = minor(
            invoice["GrandTotal"]
        )

        payments = sorted(
            eligible[identifier],
            key=lambda value: (
                value[0],
                value[1]
            )
        )

        cumulative = 0
        settlement_date = None

        for payment_date, _, amount in payments:

            cumulative += amount

            if (
                settlement_date is None
                and cumulative >= invoice_amount
            ):

                settlement_date = payment_date

        signed_balance = (
            invoice_amount - cumulative
        )

        outstanding = max(
            signed_balance,
            0
        )

        excess = max(
            -signed_balance,
            0
        )

        overdue_days = (
            max(
                days_between(
                    invoice["DueDate"],
                    CUTOFF
                ),
                0
            )
            if outstanding > 0
            and invoice["DueDate"] is not None
            else (
                None
                if outstanding > 0
                else 0
            )
        )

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

        if signed_balance < 0:

            calculated_status = "Overpaid"

        elif signed_balance == 0:

            calculated_status = "Paid"

        elif cumulative > 0:

            calculated_status = "Partially Paid"

        else:

            calculated_status = "Unpaid"

        expected_recorded_status = (
            "Approved"
            if calculated_status == "Unpaid"
            else calculated_status
        )

        status_mismatches += int(
            expected_recorded_status
            != invoice["Status"]
        )

        ontime = (
            int(
                settlement_date
                <= invoice["DueDate"]
            )
            if settlement_date is not None
            and invoice["DueDate"] is not None
            else (
                0
                if settlement_date is not None
                else None
            )
        )

        expected = {
            "SupplierID":
                invoice["SupplierID"],

            "InvoiceAmountMinor":
                invoice_amount,

            "EligiblePaymentCount":
                len(payments),

            "AllocatedPaymentMinor":
                cumulative,

            "SignedBalanceMinor":
                signed_balance,

            "OutstandingBalanceMinor":
                outstanding,

            "ExcessPaymentMinor":
                excess,

            "SettlementDate":
                settlement_date,

            "OverdueDays":
                overdue_days,

            "AgeingBucket":
                bucket,

            "CalculatedStatus":
                calculated_status,

            "RecordedStatus":
                invoice["Status"],

            "OnTimeSettlement":
                ontime,

            "ReportingCutoff":
                CUTOFF
        }

        independent[identifier] = expected

        report.append(
            compare_fields(
                identifier,
                expected,
                actual[identifier]
            )
        )

        invoice_total += invoice_amount
        outstanding_total += outstanding
        excess_total += excess

        if overdue_days is not None and overdue_days > 0:

            overdue_total += outstanding

        settled_count += int(
            settlement_date is not None
        )

        ontime_count += int(
            ontime == 1
        )

        ageing[bucket]["InvoiceCount"] += 1

        ageing[bucket][
            "InvoiceAmountMinor"
        ] += invoice_amount

        ageing[bucket][
            "AllocatedPaymentMinor"
        ] += cumulative

        ageing[bucket][
            "OutstandingBalanceMinor"
        ] += outstanding

        ageing[bucket][
            "ExcessPaymentMinor"
        ] += excess

    actual_ageing = indexed(
        DEV,
        "vw_prc_payables_ageing",
        "AgeingBucket"
    )

    check(
        "Payables ageing buckets reconcile",
        set(ageing) == set(actual_ageing)
    )

    for bucket, expected in ageing.items():

        comparison = compare_fields(
            f"Ageing:{bucket}",
            {
                **expected,
                "ReportingCutoff": CUTOFF
            },
            actual_ageing.get(bucket, {})
        )

        report.append(comparison)

    finish_comparison(
        "balances",
        report
    )

    check(
        "Invoice recorded and calculated status consistency",
        status_mismatches == 0
    )

    METRICS.update({
        "Invoice_Records":
            len(independent),

        "Recorded_Invoice_Value_Minor":
            invoice_total,

        "Outstanding_Invoice_Balance_Minor":
            outstanding_total,

        "Overdue_Invoice_Balance_Minor":
            overdue_total,

        "Excess_Payment_Minor":
            excess_total,

        "Settled_Invoices":
            settled_count,

        "On_Time_Settled_Invoices":
            ontime_count,

        "On_Time_Settlement_Pct": str(
            percentage(
                ontime_count,
                settled_count
            )
        ),

        "Invoice_Status_Mismatches":
            status_mismatches,

        "Ageing_Buckets":
            len(ageing)
    })

    return independent


# ============================================================
# 17. INDEPENDENT SUPPLIER PERFORMANCE
# ============================================================

def validate_supplier_performance(
    sources,
    delivery,
    balances
):

    section("INDEPENDENT SUPPLIER PERFORMANCE")

    supplier_data = defaultdict(
        lambda: {
            "PurchaseOrderCount": 0,
            "RecordedCommitmentsMinor": 0,
            "CompletedOrders": 0,
            "OnTimeCompletedOrders": 0,
            "InvoiceCount": 0,
            "RecordedInvoiceValueMinor": 0,
            "PaymentCount": 0,
            "RecordedPaymentValueMinor": 0,
            "OutstandingBalanceMinor": 0,
            "ExcessPaymentMinor": 0,
            "SettledInvoices": 0,
            "OnTimeSettledInvoices": 0
        }
    )

    for identifier, order in (
        sources["orders"].items()
    ):

        supplier_id = order["SupplierID"]

        target = supplier_data[supplier_id]

        target["PurchaseOrderCount"] += 1

        target["RecordedCommitmentsMinor"] += (
            minor(order["OrderTotal"])
        )

        target["CompletedOrders"] += (
            delivery[identifier]["AllLinesCompleted"]
        )

        target["OnTimeCompletedOrders"] += int(
            delivery[identifier]["OnTimeDelivery"] == 1
        )

    for identifier, invoice in (
        sources["invoices"].items()
    ):

        target = supplier_data[
            invoice["SupplierID"]
        ]

        target["InvoiceCount"] += 1

        target["RecordedInvoiceValueMinor"] += (
            minor(invoice["GrandTotal"])
        )

        balance = balances[identifier]

        target["OutstandingBalanceMinor"] += (
            balance["OutstandingBalanceMinor"]
        )

        target["ExcessPaymentMinor"] += (
            balance["ExcessPaymentMinor"]
        )

        target["SettledInvoices"] += int(
            balance["SettlementDate"] is not None
        )

        target["OnTimeSettledInvoices"] += int(
            balance["OnTimeSettlement"] == 1
        )

    for payment in sources["payments"].values():

        target = supplier_data[
            payment["SupplierID"]
        ]

        target["PaymentCount"] += 1

        target["RecordedPaymentValueMinor"] += (
            minor(payment["Amount"])
        )

    total_commitments = sum(
        record["RecordedCommitmentsMinor"]
        for record in supplier_data.values()
    )

    actual = indexed(
        DEV,
        "vw_prc_supplier_performance",
        "SupplierID"
    )

    require(
        "Supplier performance keys reconcile",
        set(actual) == set(
            sources["suppliers"]
        )
    )

    report = []

    for identifier, supplier in (
        sources["suppliers"].items()
    ):

        expected = dict(
            supplier_data[identifier]
        )

        expected.update({
            "SupplierName":
                supplier["SupplierName"],

            "SupplierCategory":
                supplier["SupplierCategory"],

            "SupplierRiskRating":
                supplier["SupplierRiskRating"],

            "IsApproved":
                supplier["IsApproved"],

            "CommitmentSharePct": percentage(
                expected["RecordedCommitmentsMinor"],
                total_commitments
            ),

            "DiagnosticOnTimeDeliveryPct": percentage(
                expected["OnTimeCompletedOrders"],
                expected["CompletedOrders"]
            ),

            "DiagnosticOnTimeSettlementPct": percentage(
                expected["OnTimeSettledInvoices"],
                expected["SettledInvoices"]
            )
        })

        report.append(
            compare_fields(
                identifier,
                expected,
                actual[identifier],
                {
                    "CommitmentSharePct":
                        "0.00000001",

                    "DiagnosticOnTimeDeliveryPct":
                        "0.00000001",

                    "DiagnosticOnTimeSettlementPct":
                        "0.00000001"
                }
            )
        )

    finish_comparison(
        "supplier",
        report
    )

    ranked = sorted(
        [
            record["RecordedCommitmentsMinor"]

            for record in supplier_data.values()
        ],
        reverse=True
    )

    approved_suppliers = sum(
        int(record["IsApproved"] == 1)
        for record in sources["suppliers"].values()
    )

    observed_suppliers = len({
        order["SupplierID"]
        for order in sources["orders"].values()
    })

    unapproved_orders = sum(
        int(
            sources["suppliers"][
                order["SupplierID"]
            ]["IsApproved"] != 1
        )
        for order in sources["orders"].values()
    )

    METRICS.update({
        "Suppliers_Validated":
            len(report),

        "Approved_Suppliers":
            approved_suppliers,

        "Observed_Order_Suppliers":
            observed_suppliers,

        "Orders_From_Unapproved_Suppliers":
            unapproved_orders,

        "Recorded_Purchase_Commitments_Minor":
            total_commitments,

        "Top_Five_Supplier_Concentration_Pct": str(
            percentage(
                sum(ranked[:5]),
                total_commitments
            )
        )
    })


# ============================================================
# 18. INDEPENDENT MONTHLY PROCUREMENT PERFORMANCE
# ============================================================

def validate_monthly_performance(sources):

    section("INDEPENDENT MONTHLY PROCUREMENT PERFORMANCE")

    orders = defaultdict(
        lambda: {
            "PurchaseOrderCount": 0,
            "RecordedCommitmentsMinor": 0,
            "Suppliers": set()
        }
    )

    invoices = defaultdict(
        lambda: {
            "InvoiceCount": 0,
            "SubTotalMinor": 0,
            "TaxAmountMinor": 0,
            "GrandTotalMinor": 0
        }
    )

    payments = defaultdict(
        lambda: {
            "PaymentCount": 0,
            "RecordedPaymentValueMinor": 0,
            "EligiblePaymentValueMinor": 0
        }
    )

    for record in sources["orders"].values():

        key = period(record["OrderDate"])

        target = orders[key]

        target["PurchaseOrderCount"] += 1

        target["RecordedCommitmentsMinor"] += (
            minor(record["OrderTotal"])
        )

        target["Suppliers"].add(
            record["SupplierID"]
        )

    for record in sources["invoices"].values():

        key = period(record["InvoiceDate"])

        target = invoices[key]

        target["InvoiceCount"] += 1

        for field in [
            "SubTotal",
            "TaxAmount",
            "GrandTotal"
        ]:

            target[field + "Minor"] += minor(
                record[field]
            )

    for record in sources["payments"].values():

        key = period(record["PaymentDate"])

        target = payments[key]

        amount = minor(record["Amount"])

        target["PaymentCount"] += 1

        target["RecordedPaymentValueMinor"] += (
            amount
        )

        invoice = sources["invoices"].get(
            record["PurchaseInvoiceID"]
        )

        if (
            invoice is not None
            and record["SupplierID"]
            == invoice["SupplierID"]
            and record["PaymentDate"]
            >= invoice["InvoiceDate"]
            and record["PaymentDate"] <= CUTOFF
        ):

            target["EligiblePaymentValueMinor"] += (
                amount
            )

    for record in orders.values():

        record["ActiveSupplierCount"] = len(
            record.pop("Suppliers")
        )

        record["AverageOrderValueMinor"] = (
            Decimal(
                record["RecordedCommitmentsMinor"]
            )
            / Decimal(
                record["PurchaseOrderCount"]
            )
        )

    report = []

    mappings = [
        (
            "vw_prc_monthly_order_performance",
            orders
        ),
        (
            "vw_prc_monthly_invoice_performance",
            invoices
        ),
        (
            "vw_prc_monthly_payment_performance",
            payments
        )
    ]

    for view, expected_records in mappings:

        actual = {
            (
                record["CalendarYear"],
                record["CalendarMonth"]
            ): record

            for record in table_rows(DEV, view)
        }

        check(
            f"{view}: monthly period coverage",
            set(actual) == set(expected_records)
        )

        for key, expected in (
            expected_records.items()
        ):

            report.append(
                compare_fields(
                    f"{view}:{key[0]}-{key[1]:02d}",
                    expected,
                    actual.get(key, {}),
                    {
                        "AverageOrderValueMinor":
                            "0.00000001"
                    }
                )
            )

    finish_comparison(
        "monthly",
        report
    )

    check(
        "109 monthly analytical records reconcile",
        len(report) == 109
    )

    METRICS.update({
        "Monthly_Order_Periods":
            len(orders),

        "Monthly_Invoice_Periods":
            len(invoices),

        "Monthly_Payment_Periods":
            len(payments),

        "Monthly_Records_Validated":
            len(report)
    })


# ============================================================
# 19. INDEPENDENT BENCHMARK RECONCILIATION
# ============================================================

def validate_benchmarks(sources):

    section("INDEPENDENT PROCUREMENT BENCHMARKS")

    order_total = sum(
        minor(record["OrderTotal"])

        for record in sources["orders"].values()
    )

    order_line_total = sum(
        minor(record["LineTotal"])

        for record in sources["order_lines"].values()
    )

    receipt_cost = sum(
        minor(record["ExtendedStandardCost"])

        for record in sources["receipt_lines"].values()
    )

    invoice_subtotal = sum(
        minor(record["SubTotal"])

        for record in sources["invoices"].values()
    )

    invoice_tax = sum(
        minor(record["TaxAmount"])

        for record in sources["invoices"].values()
    )

    invoice_total = sum(
        minor(record["GrandTotal"])

        for record in sources["invoices"].values()
    )

    invoice_line_total = sum(
        minor(record["LineTotal"])

        for record in sources["invoice_lines"].values()
    )

    benchmarks = [
        (
            "Procurement source records",
            247407,
            sum(
                len(records)
                for records in sources.values()
            ),
            None
        ),
        (
            "Supplier records",
            110,
            len(sources["suppliers"]),
            None
        ),
        (
            "Approved suppliers",
            103,
            METRICS["Approved_Suppliers"],
            None
        ),
        (
            "Observed order suppliers",
            103,
            METRICS["Observed_Order_Suppliers"],
            None
        ),
        (
            "Orders from unapproved suppliers",
            0,
            METRICS["Orders_From_Unapproved_Suppliers"],
            None
        ),
        (
            "Requisition records",
            25364,
            METRICS["Requisitions"],
            None
        ),
        (
            "Converted requisitions",
            24842,
            METRICS["Converted_Requisitions"],
            None
        ),
        (
            "Requisition conversion percentage",
            "97.941965",
            METRICS["Requisition_Conversion_Pct"],
            "0.000001"
        ),
        (
            "Average requisition approval days",
            "0.150485",
            METRICS["Average_Requisition_Approval_Days"],
            "0.000001"
        ),
        (
            "Average requisition conversion days",
            "10.547504",
            METRICS["Average_Requisition_Conversion_Days"],
            "0.000001"
        ),
        (
            "Purchase order records",
            18832,
            len(sources["orders"]),
            None
        ),
        (
            "Purchase order line records",
            24842,
            len(sources["order_lines"]),
            None
        ),
        (
            "Recorded commitments minor units",
            5395414552,
            order_total,
            None
        ),
        (
            "Order line total minor units",
            order_total,
            order_line_total,
            None
        ),
        (
            "Recorded receipt cost minor units",
            5333688022,
            receipt_cost,
            None
        ),
        (
            "Fully or overreceived order lines",
            24356,
            METRICS["Fully_Or_Overreceived_Order_Lines"],
            None
        ),
        (
            "Partially received order lines",
            209,
            METRICS["Partially_Received_Order_Lines"],
            None
        ),
        (
            "Unreceived order lines",
            277,
            METRICS["Unreceived_Order_Lines"],
            None
        ),
        (
            "Completed orders",
            18470,
            METRICS["Completed_Orders"],
            None
        ),
        (
            "On-time completed orders",
            3083,
            METRICS["On_Time_Completed_Orders"],
            None
        ),
        (
            "On-time delivery percentage",
            "16.691933",
            METRICS["On_Time_Delivery_Pct"],
            "0.000001"
        ),
        (
            "Invoice records",
            40204,
            len(sources["invoices"]),
            None
        ),
        (
            "Invoice subtotal minor units",
            5630472449,
            invoice_subtotal,
            None
        ),
        (
            "Invoice tax minor units",
            15658838,
            invoice_tax,
            None
        ),
        (
            "Invoice grand total minor units",
            5646131287,
            invoice_total,
            None
        ),
        (
            "Invoice line total minor units",
            invoice_subtotal,
            invoice_line_total,
            None
        ),
        (
            "Structurally matched invoice lines",
            40293,
            METRICS[
                "Structurally_Matched_Invoice_Lines"
            ],
            None
        ),
        (
            "Non-PO invoice lines",
            355,
            METRICS["Non_PO_Invoice_Lines"],
            None
        ),
        (
            "Comparable price lines",
            40293,
            METRICS["Comparable_Price_Lines"],
            None
        ),
        (
            "Purchase price variance minor units",
            25657720,
            METRICS["Purchase_Price_Variance_Minor"],
            None
        ),
        (
            "Recorded payment minor units",
            5195154450,
            METRICS["Recorded_Payment_Value_Minor"],
            None
        ),
        (
            "Outstanding invoice balance minor units",
            450976837,
            METRICS[
                "Outstanding_Invoice_Balance_Minor"
            ],
            None
        ),
        (
            "Overdue invoice balance minor units",
            440536291,
            METRICS["Overdue_Invoice_Balance_Minor"],
            None
        ),
        (
            "Excess payment minor units",
            0,
            METRICS["Excess_Payment_Minor"],
            None
        ),
        (
            "Settled invoices",
            36980,
            METRICS["Settled_Invoices"],
            None
        ),
        (
            "On-time settled invoices",
            12890,
            METRICS["On_Time_Settled_Invoices"],
            None
        ),
        (
            "On-time settlement percentage",
            "34.856679",
            METRICS["On_Time_Settlement_Pct"],
            "0.000001"
        ),
        (
            "Top-five supplier concentration percentage",
            "19.692476",
            METRICS[
                "Top_Five_Supplier_Concentration_Pct"
            ],
            "0.000001"
        ),
        (
            "Invoice balance equation",
            invoice_total
            - METRICS["Allocated_Payment_Value_Minor"],
            METRICS[
                "Outstanding_Invoice_Balance_Minor"
            ]
            - METRICS["Excess_Payment_Minor"],
            None
        ),
        (
            "Invoice subtotal plus tax",
            invoice_total,
            invoice_subtotal + invoice_tax,
            None
        )
    ]

    report = []

    for name, expected, actual, tolerance in benchmarks:

        passed = equivalent(
            expected,
            actual,
            tolerance
        )

        check(
            f"Benchmark: {name}",
            passed,
            f"Expected={expected}; Actual={actual}"
        )

        report.append({
            "Run_ID": RUN_ID,
            "Benchmark": name,
            "Expected_Result": expected,
            "Independent_Result": actual,
            "Tolerance": tolerance,
            "Status": "PASS" if passed else "FAIL"
        })

    save_csv(
        "benchmarks",
        report
    )

    # Verify the original preimplementation benchmark
    # evidence separately from the independent controls.

    previous_benchmarks = read_csv(
        VALIDATION /
        "335_procurement_sql_measure_reconciliation.csv"
    )

    check(
        "Original 33 reconciliation records available",
        len(previous_benchmarks) == 33
    )

    METRICS.update({
        "Independent_Benchmarks_Assessed":
            len(report),

        "Independent_Benchmarks_Passed": sum(
            record["Status"] == "PASS"
            for record in report
        ),

        "Independent_Benchmarks_Failed": sum(
            record["Status"] == "FAIL"
            for record in report
        ),

        "Original_Preimplementation_Benchmark_Records":
            len(previous_benchmarks),

        "Original_Benchmark_One_To_One_Mapping_Completed":
            False
    })


# ============================================================
# 20. SQL DEPENDENCY VALIDATION
# ============================================================

def validate_dependencies():

    section("SQL DEPENDENCY VALIDATION")

    specifications = read_csv(
        SPECIFICATIONS
    )

    dependencies = read_csv(
        DEPENDENCIES
    )

    require(
        "Forty certified dependencies available",
        len(dependencies) == 40
    )

    view_order = {
        record["View_Name"]:
            int(record["Creation_Order"])

        for record in specifications
    }

    tables = schema_inventory(
        DEV,
        "table"
    )

    views = schema_inventory(
        DEV,
        "view"
    )

    report = []

    for record in dependencies:

        name = record["View_Name"]
        dependency = record["Dependency"]

        exists = (
            dependency in tables
            or dependency in views
        )

        order_valid = (
            dependency not in view_order
            or view_order[dependency]
            < view_order[name]
        )

        check(
            f"{name}: dependency {dependency} available",
            exists
        )

        check(
            f"{name}: dependency {dependency} order valid",
            order_valid
        )

        report.append({
            "Run_ID": RUN_ID,
            "View_Name": name,
            "Dependency": dependency,
            "Dependency_Exists": exists,
            "Creation_Order_Valid": order_valid,
            "Status": (
                "PASS"
                if exists and order_valid
                else "FAIL"
            )
        })

    # SQLite authorizer records actual read dependencies
    # during SQL statement preparation.

    observed = defaultdict(set)

    def authorizer(
        action,
        arg1,
        arg2,
        database_name,
        source_name
    ):

        if (
            action == sqlite3.SQLITE_READ
            and source_name
            and source_name.startswith("vw_prc_")
            and arg1
            and arg1 != source_name
        ):

            observed[source_name].add(arg1)

        return sqlite3.SQLITE_OK

    DEV.set_authorizer(authorizer)

    try:

        for name in view_order:

            DEV.execute(
                f"""
                EXPLAIN QUERY PLAN
                SELECT *
                FROM {qi(name)}
                """
            ).fetchall()

    finally:

        DEV.set_authorizer(None)

    observed_count = 0

    for name, dependencies_found in sorted(
        observed.items()
    ):

        for dependency in sorted(
            dependencies_found
        ):

            observed_count += 1

            exists = (
                dependency in tables
                or dependency in views
            )

            order_valid = (
                dependency not in view_order
                or view_order[dependency]
                < view_order[name]
            )

            check(
                f"Observed SQL dependency: "
                f"{name} -> {dependency}",
                exists and order_valid
            )

            report.append({
                "Run_ID": RUN_ID,
                "View_Name": name,
                "Dependency": dependency,
                "Dependency_Exists": exists,
                "Creation_Order_Valid": order_valid,
                "Status": (
                    "PASS"
                    if exists and order_valid
                    else "FAIL"
                )
            })

    save_csv(
        "dependencies",
        report
    )

    METRICS.update({
        "Certified_Dependencies_Validated":
            len(dependencies),

        "Observed_SQL_Dependency_Records":
            observed_count
    })

    review(
        "SQL dependency lineage",
        "Certified dependency availability and "
        "creation order were validated. Observed SQLite "
        "read dependencies are recorded separately. "
        "Exact equivalence of the two dependency "
        "registers requires review."
    )


# ============================================================
# 21. GOVERNANCE AND OUTSTANDING REQUIREMENTS
# ============================================================

def validate_governance():

    section("PROCUREMENT GOVERNANCE VALIDATION")

    for field in [
        "Business_Metric_Approval_Completed",
        "Enterprise_Reporting_Currency_Confirmed",
        "Financial_Integration_Approved"
    ]:

        check(
            f"Governance remains provisional: {field}",
            PREVIOUS[field] is False
        )

    check(
        "No procurement KPI certified prematurely",
        PREVIOUS["Procurement_KPIs_Certified"] == 0
    )

    check(
        "No production procurement views created",
        PREVIOUS[
            "Production_Procurement_Views_Created"
        ] == 0
    )

    check(
        "No additional foreign keys created",
        PREVIOUS["New_Foreign_Keys_Created"] == 0
    )

    inherited = read_csv(
        VALIDATION /
        "358_procurement_view_validation_exceptions.csv"
    )

    for record in inherited:

        if record["Severity"].lower() == "review":

            review(
                "Inherited: " + record["Category"],
                record["Description"]
            )

    review(
        "Benchmark traceability",
        "The independent benchmark suite validates "
        "40 explicitly defined controls. The original "
        "33 preimplementation benchmark records are "
        "preserved, but exact one-to-one mapping "
        "remains outstanding."
    )

    review(
        "KPI identifier continuity",
        "Original procurement KPI identifiers must "
        "be reconciled against the revised metric "
        "definition register before KPI certification."
    )

    review(
        "Procurement reporting currency",
        "Supplier default currency is not sufficient "
        "to establish enterprise reporting currency."
    )

    review(
        "Financial integration",
        "Purchase commitments, recorded invoices "
        "and payments are distinct analytical measures. "
        "They must not be represented as recognised "
        "general-ledger procurement expenditure."
    )

    review(
        "Business health interpretation",
        "Diagnostic delivery and payment performance "
        "must be assessed against approved targets "
        "before assigning business health scores."
    )

    review(
        "Dataset reporting cutoff",
        "The reporting cutoff of 2027-02-23 "
        "belongs to the educational dataset and "
        "is not a current real-company reporting date."
    )

    review(
        "Source attribute coverage",
        "Direct attribute validation covers shared "
        "source/view attributes and renamed status "
        "fields. Derived procurement measures are "
        "validated separately; a complete column-level "
        "lineage register remains a documentation task."
    )

    save_csv(
        "governance",
        [
            record

            for record in EXCEPTIONS

            if record["Severity"] == "Review"
        ]
    )


# ============================================================
# 22. MAIN VALIDATION EXECUTION
# ============================================================

try:

    section(
        "INDEPENDENT PROCUREMENT VIEW VALIDATION"
    )

    log(f"Run ID: {RUN_ID}")

    validate_prerequisites()

    PROD = open_read_only(
        PRODUCTION
    )

    DEV = open_read_only(
        DEVELOPMENT
    )

    require(
        "Production connection is query-only",
        scalar(
            PROD,
            "PRAGMA query_only"
        ) == 1
    )

    require(
        "Development connection is query-only",
        scalar(
            DEV,
            "PRAGMA query_only"
        ) == 1
    )

    integrity(
        PROD,
        "Production"
    )

    integrity(
        DEV,
        "Procurement development"
    )

    validate_source_data()

    validate_existing_views()

    validate_procurement_views()

    validate_monetary_precision()

    sources = load_procurement_sources()

    validate_direct_attributes(
        sources
    )

    validate_requisitions(
        sources
    )

    fulfilment = validate_fulfilment(
        sources
    )

    delivery = validate_delivery(
        sources,
        fulfilment
    )

    matching = validate_three_way_matching(
        sources
    )

    validate_price_variance(
        sources,
        matching
    )

    eligible_payments = validate_payments(
        sources
    )

    balances = validate_invoice_balances(
        sources,
        eligible_payments
    )

    validate_supplier_performance(
        sources,
        delivery,
        balances
    )

    validate_monthly_performance(
        sources
    )

    validate_benchmarks(
        sources
    )

    validate_dependencies()

    validate_governance()

    check(
        "All independent measure comparisons passed",
        MEASURE_MISMATCHES == 0,
        f"Comparisons={MEASURE_COMPARISONS}; "
        f"Mismatches={MEASURE_MISMATCHES}"
    )

    METRICS.update({
        "Independent_Measure_Comparisons":
            MEASURE_COMPARISONS,

        "Independent_Measure_Mismatches":
            MEASURE_MISMATCHES,

        "Reporting_Cutoff":
            CUTOFF
    })

except Exception as error:

    EXCEPTIONS.append({
        "Run_ID": RUN_ID,
        "Severity": "Critical",
        "Category": "Execution",
        "Description": str(error),
        "Details": traceback.format_exc()
    })

    log("VALIDATION EXECUTION FAILED")
    log(traceback.format_exc())

finally:

    if PROD is not None:

        PROD.close()

    if DEV is not None:

        DEV.close()


# ============================================================
# 23. FINAL DATABASE PRESERVATION
# ============================================================

section("FINAL DATABASE PRESERVATION")

for label, path in DATABASE_PATHS.items():

    try:

        actual_hash = sha256(path)

        FINAL_HASHES[label] = actual_hash

        check(
            f"{label}: database checksum unchanged",
            actual_hash == INITIAL_HASHES.get(label)
        )

        check(
            f"{label}: no SQLite sidecar files",
            not sidecars(path)
        )

    except Exception as error:

        check(
            f"{label}: final preservation verification",
            False,
            str(error)
        )

if PREVIOUS:

    for filename, expected in (
        PREVIOUS.get(
            "Validation_Report_SHA256",
            {}
        ).items()
    ):

        path = VALIDATION / Path(filename).name

        check(
            f"Implementation evidence preserved: "
            f"{filename}",
            path.is_file()
            and sha256(path) == expected.upper()
        )

    for filename, expected in (
        PREVIOUS.get(
            "SQL_Definition_SHA256",
            {}
        ).items()
    ):

        path = SQL_DIRECTORY / filename

        check(
            f"SQL definition preserved: {filename}",
            path.is_file()
            and sha256(path) == expected.upper()
        )

if PREIMPLEMENTATION:

    for filename, expected in (
        PREIMPLEMENTATION.get(
            "Validation_Report_SHA256",
            {}
        ).items()
    ):

        path = VALIDATION / Path(filename).name

        check(
            f"Preimplementation evidence preserved: "
            f"{filename}",
            path.is_file()
            and sha256(path) == expected.upper()
        )

critical_count = sum(
    record["Severity"] == "Critical"
    for record in EXCEPTIONS
)

failed_controls = sum(
    record["Status"] == "FAIL"
    for record in CONTROLS
)

required_reports = [
    key

    for key in REPORTS

    if key not in {
        "controls",
        "exceptions",
        "summary",
        "certificate",
        "log"
    }
]

all_reports_available = all(
    (ARCHIVE / REPORTS[key]).is_file()
    for key in required_reports
)

check(
    "All required validation reports generated",
    all_reports_available
)

TECHNICAL_PASSED = (
    critical_count == 0
    and failed_controls == 0
    and all_reports_available
    and len(INITIAL_HASHES) == 4
    and INITIAL_HASHES == FINAL_HASHES
    and MEASURE_MISMATCHES == 0
)


# ============================================================
# 24. FINAL REPORTS AND CERTIFICATION
# ============================================================

def write_final_reports(
    technical_passed,
    publication_completed
):

    save_csv(
        "controls",
        CONTROLS,
        [
            "Run_ID",
            "Control",
            "Status",
            "Details"
        ]
    )

    save_csv(
        "exceptions",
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
        record["Status"] == "PASS"
        for record in CONTROLS
    )

    failed_controls = sum(
        record["Status"] == "FAIL"
        for record in CONTROLS
    )

    critical_exceptions = sum(
        record["Severity"] == "Critical"
        for record in EXCEPTIONS
    )

    review_exceptions = sum(
        record["Severity"] == "Review"
        for record in EXCEPTIONS
    )

    ready_for_review = (
        technical_passed
        and publication_completed
        and failed_controls == 0
        and critical_exceptions == 0
    )

    # Do not certify unrestricted production promotion.
    # Original benchmark mapping and dependency
    # equivalence still require review.

    ready_for_promotion = False

    status = (
        "PASSED - INDEPENDENT VALIDATION "
        "WITH DOCUMENTED REVIEW REQUIREMENTS"

        if ready_for_review

        else "FAILED OR INCOMPLETE - REVIEW REQUIRED"
    )

    summary = [
        "=" * 78,
        "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",
        "INDEPENDENT PROCUREMENT VIEW VALIDATION",
        "STAGE 4.7.4.3.2C",
        "=" * 78,

        f"Run ID: {RUN_ID}",

        "Previous Implementation Run ID: "
        + str(PREVIOUS.get("Run_ID", "")),

        f"Status: {status}",

        "",
        "DATABASE PRESERVATION",
        "-" * 78
    ]

    for label in DATABASE_PATHS:

        unchanged = (
            label in INITIAL_HASHES
            and label in FINAL_HASHES
            and INITIAL_HASHES[label]
            == FINAL_HASHES[label]
        )

        summary.append(
            f"{label} Unchanged: {unchanged}"
        )

    summary.extend([
        "",
        "INDEPENDENT VALIDATION METRICS",
        "-" * 78
    ])

    for key, value in METRICS.items():

        summary.append(
            f"{key.replace('_', ' ')}: {value}"
        )

    summary.extend([
        "",
        "BUSINESS GOVERNANCE",
        "-" * 78,

        "Production Procurement Views Created: 0",
        "New Foreign Keys Created: 0",
        "Procurement KPIs Certified: 0",
        "Business Metric Approval Completed: False",
        "Enterprise Reporting Currency Confirmed: False",
        "Financial Integration Approved: False",
        "Database Modifications Performed: False",

        "",
        "FINAL VALIDATION STATUS",
        "-" * 78,

        f"Validation Controls Assessed: {len(CONTROLS)}",
        f"Validation Controls Passed: {passed_controls}",
        f"Validation Controls Failed: {failed_controls}",
        f"Critical Exceptions: {critical_exceptions}",
        f"Review Exceptions: {review_exceptions}",

        f"Technical Validation Passed: "
        f"{technical_passed}",

        f"Independent Validation Evidence Complete: "
        f"{ready_for_review}",

        "Original Benchmark One-To-One Mapping "
        "Completed: False",

        "Exact Dependency Register Equivalence "
        "Confirmed: False",

        f"Ready For Production Promotion Review: "
        f"{ready_for_review}",

        f"Ready For Unrestricted Production Promotion: "
        f"{ready_for_promotion}",

        f"Evidence Publication Completed: "
        f"{publication_completed}",

        f"Execution Time Seconds: "
        f"{time.perf_counter() - START:.2f}",

        f"Run Archive: {ARCHIVE}",

        f"Completion Date: "
        f"{datetime.now().isoformat(timespec='seconds')}",

        "=" * 78
    ])

    summary_path = (
        ARCHIVE / REPORTS["summary"]
    )

    summary_path.write_text(
        "\n".join(summary),
        encoding="utf-8"
    )

    report_hashes = {}

    for key, filename in REPORTS.items():

        if key in {
            "certificate",
            "log"
        }:

            continue

        path = ARCHIVE / filename

        if path.is_file():

            report_hashes[filename] = sha256(
                path
            )

    certificate = {
        "Project":
            "Enterprise Business Health Intelligence",

        "Stage":
            "4.7.4.3.2C",

        "Script":
            "26C_procurement_view_validation.py",

        "Version":
            "1.0",

        "Run_ID":
            RUN_ID,

        "Previous_Implementation_Run_ID":
            PREVIOUS.get("Run_ID"),

        "Previous_Preimplementation_Run_ID":
            PREIMPLEMENTATION.get("Run_ID"),

        "Status":
            status,

        "Initial_Database_SHA256":
            INITIAL_HASHES,

        "Final_Database_SHA256":
            FINAL_HASHES,

        "Production_Unchanged": (
            INITIAL_HASHES.get("Production")
            == FINAL_HASHES.get("Production")
            and "Production" in FINAL_HASHES
        ),

        "Procurement_Development_Unchanged": (
            INITIAL_HASHES.get(
                "Procurement Development"
            )
            == FINAL_HASHES.get(
                "Procurement Development"
            )
            and "Procurement Development"
            in FINAL_HASHES
        ),

        "Finance_Development_Unchanged": (
            INITIAL_HASHES.get(
                "Finance Development"
            )
            == FINAL_HASHES.get(
                "Finance Development"
            )
            and "Finance Development"
            in FINAL_HASHES
        ),

        "Sales_Development_Unchanged": (
            INITIAL_HASHES.get(
                "Sales Development"
            )
            == FINAL_HASHES.get(
                "Sales Development"
            )
            and "Sales Development"
            in FINAL_HASHES
        ),

        "Procurement_Development_SHA256":
            FINAL_HASHES.get(
                "Procurement Development"
            ),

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
            technical_passed,

        "Independent_Validation_Evidence_Complete":
            ready_for_review,

        "Original_Benchmark_One_To_One_Mapping_Completed":
            False,

        "Exact_Dependency_Register_Equivalence_Confirmed":
            False,

        "Ready_For_Production_Promotion_Review":
            ready_for_review,

        "Ready_For_Production_Promotion":
            ready_for_promotion,

        "Evidence_Publication_Completed":
            publication_completed,

        "Production_Procurement_Views_Created":
            0,

        "New_Foreign_Keys_Created":
            0,

        "Procurement_KPIs_Certified":
            0,

        "Business_Metric_Approval_Completed":
            False,

        "Enterprise_Reporting_Currency_Confirmed":
            False,

        "Financial_Integration_Approved":
            False,

        "Database_Modifications_Performed":
            False,

        "Independent_Validation_Metrics":
            METRICS,

        "Validation_Report_SHA256":
            report_hashes,

        "Completion_Date":
            datetime.now().isoformat(
                timespec="seconds"
            )
    }

    (
        ARCHIVE / REPORTS["certificate"]
    ).write_text(
        json.dumps(
            certificate,
            indent=4,
            default=str
        ),
        encoding="utf-8"
    )

    (
        ARCHIVE / REPORTS["log"]
    ).write_text(
        "\n".join(LOG),
        encoding="utf-8"
    )

    return summary


# ============================================================
# 25. CONTROLLED EVIDENCE PUBLICATION
# ============================================================

if TECHNICAL_PASSED:

    try:

        section(
            "CONTROLLED VALIDATION EVIDENCE PUBLICATION"
        )

        # Prepare the success evidence.
        # Publish the certificate last.

        summary = write_final_reports(
            True,
            True
        )

        publication_order = [
            key

            for key in REPORTS

            if key != "certificate"
        ]

        publication_order.append(
            "certificate"
        )

        for key in publication_order:

            filename = REPORTS[key]

            source = ARCHIVE / filename
            destination = VALIDATION / filename

            copy_exclusive(
                source,
                destination
            )

            PUBLISHED_FILES.append(
                destination
            )

            if sha256(source) != sha256(destination):

                raise RuntimeError(
                    f"Publication checksum mismatch: "
                    f"{filename}"
                )

            log(
                f"PUBLISHED: {filename}"
            )

        PUBLICATION_COMPLETED = True

        log(
            "All independent validation evidence "
            "published successfully."
        )

    except Exception as error:

        PUBLICATION_COMPLETED = False

        EXCEPTIONS.append({
            "Run_ID": RUN_ID,
            "Severity": "Critical",
            "Category": "Publication",
            "Description": str(error),
            "Details": traceback.format_exc()
        })

        log(traceback.format_exc())

        for path in reversed(
            PUBLISHED_FILES
        ):

            try:

                path.unlink(
                    missing_ok=True
                )

            except Exception as cleanup_error:

                log(
                    f"Publication cleanup failed: "
                    f"{cleanup_error}"
                )

        summary = write_final_reports(
            TECHNICAL_PASSED,
            False
        )

else:

    summary = write_final_reports(
        False,
        False
    )


# ============================================================
# 26. FINAL EXECUTION SUMMARY
# ============================================================

print()
print("\n".join(summary))

if (
    TECHNICAL_PASSED
    and PUBLICATION_COMPLETED
):

    print(
        "\nINDEPENDENT VALIDATION PASSED."
    )

    print(
        "NEXT STEP: Review the original benchmark "
        "mapping and dependency evidence before "
        "Script 26D production promotion."
    )

    raise SystemExit(0)

else:

    print(
        "\nVALIDATION FAILED OR INCOMPLETE."
    )

    print(
        "Do not promote the procurement views "
        "into production."
    )

    print(
        f"Run archive: {ARCHIVE}"
    )

    raise SystemExit(1)
