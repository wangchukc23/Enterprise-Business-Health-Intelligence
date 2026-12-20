"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
============================================================
Stage 4.7.4.5
Script 28: Procurement Analytical Dataset Preparation

Version: 1.0
Database access: Read-only
Dependencies: Python standard library

Objectives:
    1. Verify certified procurement precision evidence.
    2. Export procurement analytical datasets.
    3. Preserve exact monetary and quantity representations.
    4. Validate every exported analytical cell.
    5. Validate primary keys and analytical relationships.
    6. Generate dataset dictionaries and model documentation.
    7. Publish controlled analytical datasets.
    8. Establish readiness for final technical certification.
============================================================
"""

from pathlib import Path
from datetime import datetime
from decimal import Decimal
from collections import Counter
from contextlib import closing

import sqlite3
import hashlib
import csv
import json
import time
import traceback
import shutil
import math


# ============================================================
# 1. CONFIGURATION
# ============================================================

START_TIME = time.perf_counter()

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"

DATABASE = SQL_ROOT / "Database"

DEVELOPMENT = DATABASE / "Development"

VALIDATION = SQL_ROOT / "Validation"

DOCUMENTATION = ROOT / "09_Documentation"

PRODUCTION = DATABASE / "enterprise_business_health.db"

DATASET_ROOT = (
    ROOT
    / "02_Data"
    / "Processed"
    / "03_Analytical_Datasets"
)

DATASET_DESTINATION = (
    DATASET_ROOT
    / "03_Procurement_Accounts_Payable"
)

DATABASES = {
    "Production": PRODUCTION,

    "Finance Development":
        DEVELOPMENT / "enterprise_business_health_dev.db",

    "Sales Development":
        DEVELOPMENT / "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DEVELOPMENT / "enterprise_business_health_procurement_dev.db"
}

PREVIOUS_RUN_ID = "20261211_061022_680822"

PRECISION_CERTIFICATE = (
    VALIDATION
    / "428_procurement_precision_certificate.json"
)

CALCULATION_STANDARDS = (
    DOCUMENTATION
    / "Procurement_Calculation_Standards.md"
)

AGGREGATION_REGISTER = (
    VALIDATION
    / "421_procurement_aggregation_standards.csv"
)

KPI_CONTINUITY_REGISTER = (
    VALIDATION
    / "422_procurement_kpi_continuity_register.csv"
)

KPI_VALIDATION_REGISTER = (
    VALIDATION
    / "420_procurement_kpi_calculation_validation.csv"
)

ARCHIVE = (
    DATABASE
    / "Backups"
    / "Procurement_Analytical_Dataset_Runs"
    / RUN_ID
)

STAGING_DATASETS = ARCHIVE / "Analytical_Datasets"

ARCHIVE.mkdir(parents=True, exist_ok=False)

STAGING_DATASETS.mkdir()

CUTOFF = "2027-02-23"

NULL_TOKEN = r"\N"

EXPECTED_RECORDS = 438170

EXPECTED_COLUMNS = 334

EXPECTED_VIEWS = 20

CONTROLS = []
EXCEPTIONS = []
PREREQUISITES = []
INVENTORY = []
DICTIONARY = []
CELL_VALIDATION = []
KEY_VALIDATION = []
RELATIONSHIP_VALIDATION = []
RELATIONSHIP_REGISTER = []
MONETARY_VALIDATION = []
QUANTITY_VALIDATION = []
DATASET_AGGREGATION = []
KPI_CONTINUITY = []
PUBLICATION_REGISTER = []
PRESERVATION = []
LOG_LINES = []

HASHES_BEFORE = {}
HASHES_AFTER = {}
EVIDENCE_HASHES = {}
DATASET_HASHES = {}
METRICS = {}
SCHEMAS = {}
DATASET_INDEX = {}

PRECISION = {}

FILES = {
    "prerequisites":
        "430_procurement_dataset_prerequisites.csv",

    "inventory":
        "431_procurement_analytical_dataset_inventory.csv",

    "dictionary":
        "432_procurement_analytical_data_dictionary.csv",

    "cells":
        "433_procurement_dataset_cell_reconciliation.csv",

    "keys":
        "434_procurement_dataset_key_validation.csv",

    "relationships":
        "435_procurement_dataset_relationship_validation.csv",

    "relationship_register":
        "436_procurement_analytical_relationship_register.csv",

    "monetary":
        "437_procurement_dataset_monetary_reconciliation.csv",

    "quantity":
        "438_procurement_dataset_quantity_reconciliation.csv",

    "aggregation":
        "439_procurement_dataset_aggregation_register.csv",

    "kpi_continuity":
        "440_procurement_dataset_kpi_continuity.csv",

    "publication":
        "441_procurement_dataset_publication_register.csv",

    "preservation":
        "442_procurement_dataset_database_preservation.csv",

    "review":
        "443_procurement_dataset_review_register.csv",

    "controls":
        "444_procurement_dataset_validation_controls.csv",

    "exceptions":
        "445_procurement_dataset_validation_exceptions.csv",

    "summary":
        "446_procurement_analytical_dataset_summary.txt",

    "certificate":
        "447_procurement_analytical_dataset_certificate.json",

    "log":
        "448_procurement_analytical_dataset_execution.log"
}


# ============================================================
# 2. DATASET SPECIFICATIONS
# ============================================================

DATASETS = [
    (
        "Dim_Supplier.csv",
        "vw_prc_supplier",
        ("SupplierID",),
        110,
        "Dimension",
        "One record per supplier"
    ),
    (
        "Fact_Purchase_Requisition.csv",
        "vw_prc_requisition",
        ("RequisitionID",),
        25364,
        "Transaction fact",
        "One record per purchase requisition"
    ),
    (
        "Fact_Requisition_Conversion.csv",
        "vw_prc_requisition_conversion",
        ("RequisitionID",),
        25364,
        "Derived fact",
        "One record per purchase requisition"
    ),
    (
        "Fact_Purchase_Order.csv",
        "vw_prc_order_header",
        ("PurchaseOrderID",),
        18832,
        "Transaction fact",
        "One record per purchase order"
    ),
    (
        "Fact_Purchase_Order_Line.csv",
        "vw_prc_order_line",
        ("POLineID",),
        24842,
        "Transaction fact",
        "One record per purchase order line"
    ),
    (
        "Fact_Goods_Receipt.csv",
        "vw_prc_receipt_header",
        ("GoodsReceiptID",),
        27683,
        "Transaction fact",
        "One record per goods receipt"
    ),
    (
        "Fact_Goods_Receipt_Line.csv",
        "vw_prc_receipt_line",
        ("GoodsReceiptLineID",),
        29597,
        "Transaction fact",
        "One record per goods receipt line"
    ),
    (
        "Fact_Order_Fulfilment.csv",
        "vw_prc_order_fulfilment",
        ("POLineID",),
        24842,
        "Derived fact",
        "One record per purchase order line"
    ),
    (
        "Fact_Delivery_Performance.csv",
        "vw_prc_delivery_performance",
        ("PurchaseOrderID",),
        18832,
        "Derived fact",
        "One record per purchase order"
    ),
    (
        "Fact_Purchase_Invoice.csv",
        "vw_prc_invoice_header",
        ("PurchaseInvoiceID",),
        40204,
        "Transaction fact",
        "One record per purchase invoice"
    ),
    (
        "Fact_Purchase_Invoice_Line.csv",
        "vw_prc_invoice_line",
        ("PILineID",),
        40648,
        "Transaction fact",
        "One record per purchase invoice line"
    ),
    (
        "Fact_Three_Way_Matching.csv",
        "vw_prc_three_way_matching",
        ("PILineID",),
        40648,
        "Derived fact",
        "One record per purchase invoice line"
    ),
    (
        "Fact_Purchase_Price_Variance.csv",
        "vw_prc_purchase_price_variance",
        ("PILineID",),
        40648,
        "Derived fact",
        "One record per purchase invoice line"
    ),
    (
        "Fact_Disbursement_Payment.csv",
        "vw_prc_disbursement_payment",
        ("DisbursementID",),
        40127,
        "Transaction fact",
        "One record per disbursement payment"
    ),
    (
        "Fact_Invoice_Balance.csv",
        "vw_prc_invoice_balance",
        ("PurchaseInvoiceID",),
        40204,
        "Snapshot fact",
        "One record per invoice at fixed reporting cutoff"
    ),
    (
        "Summary_Payables_Ageing.csv",
        "vw_prc_payables_ageing",
        ("ReportingCutoff", "AgeingBucket"),
        6,
        "Aggregate snapshot",
        "One record per cutoff and ageing bucket"
    ),
    (
        "Summary_Supplier_Performance.csv",
        "vw_prc_supplier_performance",
        ("SupplierID",),
        110,
        "Aggregate fact",
        "One record per supplier across observed history"
    ),
    (
        "Summary_Monthly_Order_Performance.csv",
        "vw_prc_monthly_order_performance",
        ("CalendarYear", "CalendarMonth"),
        36,
        "Periodic aggregate",
        "One record per observed order month"
    ),
    (
        "Summary_Monthly_Invoice_Performance.csv",
        "vw_prc_monthly_invoice_performance",
        ("CalendarYear", "CalendarMonth"),
        36,
        "Periodic aggregate",
        "One record per observed invoice month"
    ),
    (
        "Summary_Monthly_Payment_Performance.csv",
        "vw_prc_monthly_payment_performance",
        ("CalendarYear", "CalendarMonth"),
        37,
        "Periodic aggregate",
        "One record per observed payment month"
    )
]

for specification in DATASETS:

    filename, view, keys, count, category, grain = specification

    DATASET_INDEX[view] = {
        "Filename": filename,
        "Keys": keys,
        "Expected_Records": count,
        "Category": category,
        "Grain": grain
    }


# ============================================================
# 3. SUPPORT FUNCTIONS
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

    CONTROLS.append({
        "Run_ID": RUN_ID,
        "Control": name,
        "Status": "PASS" if passed else "FAIL",
        "Details": str(details)
    })

    log(f"{'PASS' if passed else 'FAIL'}: {name}")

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


def write_csv(path, records, fallback=None):

    fields = []

    for row in records:

        for field in row:

            if field not in fields:

                fields.append(field)

    if not fields:

        fields = fallback or [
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

    connection.execute(
        "PRAGMA query_only = ON"
    )

    return connection


def encode_value(value):

    if value is None:

        return NULL_TOKEN

    if isinstance(value, bytes):

        raise TypeError(
            "Unexpected binary analytical value"
        )

    if isinstance(value, float):

        if not math.isfinite(value):

            raise ValueError(
                f"Nonfinite analytical value: {value}"
            )

        return repr(value)

    result = str(value)

    if result == NULL_TOKEN:

        raise ValueError(
            "Source value conflicts with reserved null token"
        )

    return result


def decode_value(value):

    if value == NULL_TOKEN:

        return None

    return value


def is_integer_text(value):

    if value is None:

        return False

    try:

        return str(int(value)) == value

    except (ValueError, TypeError):

        return False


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


def dataset_path(view):

    return (
        STAGING_DATASETS
        / DATASET_INDEX[view]["Filename"]
    )


def ordered_query(view):

    keys = DATASET_INDEX[view]["Keys"]

    ordering = ", ".join(
        quote(key)
        for key in keys
    )

    return (
        f"SELECT * FROM {quote(view)} "
        f"ORDER BY {ordering}"
    )


def get_csv_column(view, column):

    values = []

    with dataset_path(view).open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        if column not in reader.fieldnames:

            raise KeyError(
                f"{view}.{column} not found"
            )

        for row in reader:

            values.append(
                decode_value(row[column])
            )

    return values


# ============================================================
# 4. PREREQUISITE VALIDATION
# ============================================================

def validate_prerequisites():

    section("PREREQUISITE AND CERTIFICATE VALIDATION")

    verify_evidence(PRECISION_CERTIFICATE)

    PRECISION.update(
        read_json(PRECISION_CERTIFICATE)
    )

    expected = {
        "Run_ID": PREVIOUS_RUN_ID,

        "Technical_Validation_Passed": True,

        "Stage_4_7_4_4_Technically_Completed": True,

        "Ready_For_Script_28": True,

        "Ready_For_Procurement_Analytical_Dataset_Preparation":
            True,

        "Validation_Controls_Assessed": 646,

        "Validation_Controls_Passed": 646,

        "Validation_Controls_Failed": 0,

        "Critical_Exceptions": 0,

        "All_Databases_Unchanged": True,

        "Evidence_Publication_Completed": True,

        "Business_Metric_Approval_Completed": False,

        "Original_Enterprise_KPI_Mapping_Approved": False,

        "Procurement_KPIs_Certified": 0,

        "Enterprise_Reporting_Currency_Confirmed": False,

        "Financial_Integration_Approved": False
    }

    for field, expected_value in expected.items():

        require(
            f"Precision certificate: {field}",
            PRECISION.get(field) == expected_value
        )

    for filename, expected_hash in (
        PRECISION["Validation_Report_SHA256"].items()
    ):

        require(
            f"Safe validation filename: {filename}",
            Path(filename).name == filename
        )

        verify_evidence(
            VALIDATION / filename,
            expected_hash
        )

    for filename, expected_hash in (
        PRECISION["Input_Evidence_SHA256"].items()
    ):

        path = Path(filename)

        if not path.is_absolute():

            path = VALIDATION / path

        require(
            f"Previous evidence within project: {path.name}",
            path.resolve().is_relative_to(
                ROOT.resolve()
            )
        )

        verify_evidence(
            path,
            expected_hash
        )

    verify_evidence(
        CALCULATION_STANDARDS,
        PRECISION["Calculation_Standards_SHA256"]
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

        actual = sha256(path)

        HASHES_BEFORE[name] = actual

        require(
            f"{name}: certified database checksum",
            actual
            == PRECISION["Database_SHA256_After"][name]
        )

    require(
        "Precision database hashes unchanged",
        PRECISION["Database_SHA256_Before"]
        == PRECISION["Database_SHA256_After"]
    )

    require(
        "Procurement dataset destination does not exist",
        not DATASET_DESTINATION.exists(),
        str(DATASET_DESTINATION)
    )

    require(
        "No existing Script 28 evidence will be overwritten",
        not any(
            (VALIDATION / filename).exists()
            for filename in FILES.values()
        )
    )

    require(
        "No existing procurement model document",
        not (
            DOCUMENTATION
            / "Procurement_Analytical_Data_Model.md"
        ).exists()
    )

    METRICS["Previous_Evidence_Files_Verified"] = (
        len(EVIDENCE_HASHES)
    )


# ============================================================
# 5. PRODUCTION DATABASE VALIDATION
# ============================================================

def validate_production(connection):

    section("PRODUCTION DATABASE AND VIEW INVENTORY")

    require(
        "Production integrity check",
        connection.execute(
            "PRAGMA integrity_check"
        ).fetchall() == [("ok",)]
    )

    require(
        "Zero production foreign key violations",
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
        "48 production views",
        view_count == 48
    )

    procurement_views = {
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
        procurement_views == set(DATASET_INDEX)
    )

    total_records = 0
    total_columns = 0

    for view, specification in DATASET_INDEX.items():

        schema = connection.execute(
            f"PRAGMA table_info({quote(view)})"
        ).fetchall()

        columns = [
            row[1]
            for row in schema
        ]

        SCHEMAS[view] = {
            "Columns": columns,

            "Declared_Types": {
                row[1]: row[2]
                for row in schema
            }
        }

        require(
            f"{view}: unique column names",
            len(columns) == len(set(columns))
        )

        require(
            f"{view}: analytical keys exist",
            set(specification["Keys"]).issubset(
                columns
            )
        )

        count = scalar(
            connection,
            f"SELECT COUNT(*) FROM {quote(view)}"
        )

        require(
            f"{view}: certified record count",
            count == specification["Expected_Records"]
        )

        total_records += count

        total_columns += len(columns)

    require(
        "20 procurement analytical views",
        len(SCHEMAS) == EXPECTED_VIEWS
    )

    require(
        "438170 procurement analytical records",
        total_records == EXPECTED_RECORDS
    )

    require(
        "334 procurement analytical columns",
        total_columns == EXPECTED_COLUMNS
    )

    METRICS.update({
        "Production_Tables": table_count,
        "Production_Views": view_count,
        "Procurement_Views": len(SCHEMAS),
        "Source_Analytical_Records": total_records,
        "Source_Analytical_Columns": total_columns
    })


# ============================================================
# 6. SUPPLIER PRIVACY VALIDATION
# ============================================================

def validate_supplier_privacy():

    section("SUPPLIER DATA MINIMISATION")

    restricted = {
        "contactname",
        "address",
        "phone",
        "email",
        "taxid",
        "bankaccount",
        "bankaccountnumber",
        "routingnumber",
        "contactemail",
        "contactphone"
    }

    actual = {
        column.lower().replace("_", "")
        for column in SCHEMAS[
            "vw_prc_supplier"
        ]["Columns"]
    }

    require(
        "Supplier dimension excludes restricted fields",
        not actual.intersection(restricted),
        str(actual.intersection(restricted))
    )

    review(
        "Data minimisation",
        "Supplier identifiers and business attributes retained",
        "The source is an educational dataset. "
        "Review disclosure suitability before public GitHub publication."
    )


# ============================================================
# 7. COLUMN CLASSIFICATION
# ============================================================

def classify_column(column, types, primary_key=False):

    if primary_key:

        return (
            "Primary key",
            "Text"
            if "text" in types
            else "Whole number"
        )

    if column.endswith("ID"):

        return (
            "Identifier",
            "Text"
            if "text" in types
            else "Whole number"
        )

    if column == "AverageOrderValueMinor":

        return (
            "Non-additive monetary average",
            "Decimal number"
        )

    if column.endswith("Minor"):

        return (
            "Monetary minor units",
            "Whole number"
        )

    if column.endswith("Scaled"):

        return (
            "Scaled quantity",
            "Whole number"
        )

    if column == "VarianceNumerator":

        return (
            "Intermediate calculation",
            "Whole number"
        )

    if (
        column.endswith("Pct")
        or column.endswith("Percentage")
        or column.endswith("Rate")
    ):

        return (
            "Non-additive ratio",
            "Decimal number"
        )

    if (
        column.endswith("Date")
        or column == "ReportingCutoff"
    ):

        return (
            "Date",
            "Date"
        )

    if (
        column.endswith("Days")
        or column.endswith("Count")
        or column in (
            "CalendarYear",
            "CalendarMonth"
        )
    ):

        return (
            "Numeric analytical attribute",
            "Decimal number"
            if "real" in types
            else "Whole number"
        )

    if not types:

        return (
            "Unresolved all-null field",
            "Review required"
        )

    if types == {"integer"}:

        return (
            "Integer attribute",
            "Whole number"
        )

    if types.issubset({"integer", "real"}):

        return (
            "Numeric attribute",
            "Decimal number"
        )

    return (
        "Descriptive attribute",
        "Text"
    )


def storage_type(value):

    if value is None:

        return "null"

    if type(value) is int:

        return "integer"

    if type(value) is float:

        return "real"

    if isinstance(value, str):

        return "text"

    return type(value).__name__


# ============================================================
# 8. DATASET EXTRACTION
# ============================================================

def export_datasets(connection):

    section("PROCUREMENT ANALYTICAL DATASET EXTRACTION")

    total_records = 0
    total_cells = 0
    total_nulls = 0

    for view, specification in DATASET_INDEX.items():

        filename = specification["Filename"]

        destination = STAGING_DATASETS / filename

        columns = SCHEMAS[view]["Columns"]

        statistics = {
            column: {
                "Types": Counter(),
                "Nulls": 0,
                "Empty_Strings": 0
            }
            for column in columns
        }

        count = 0

        with destination.open(
            "x",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            writer = csv.writer(file)

            writer.writerow(columns)

            cursor = connection.execute(
                ordered_query(view)
            )

            for record in cursor:

                writer.writerow([
                    encode_value(value)
                    for value in record
                ])

                for column, value in zip(
                    columns,
                    record
                ):

                    profile = statistics[column]

                    profile["Types"][
                        storage_type(value)
                    ] += 1

                    if value is None:

                        profile["Nulls"] += 1

                    elif value == "":

                        profile["Empty_Strings"] += 1

                count += 1

        require(
            f"{filename}: expected export record count",
            count == specification["Expected_Records"]
        )

        require(
            f"{filename}: nonempty file",
            destination.stat().st_size > 0
        )

        dataset_hash = sha256(destination)

        DATASET_HASHES[filename] = dataset_hash

        dataset_nulls = sum(
            profile["Nulls"]
            for profile in statistics.values()
        )

        INVENTORY.append({
            "Run_ID": RUN_ID,
            "Dataset": filename,
            "Source_View": view,
            "Dataset_Category":
                specification["Category"],
            "Analytical_Grain":
                specification["Grain"],
            "Primary_Key":
                "|".join(specification["Keys"]),
            "Records": count,
            "Columns": len(columns),
            "Cells": count * len(columns),
            "Null_Cells": dataset_nulls,
            "File_Size_Bytes":
                destination.stat().st_size,
            "SHA256": dataset_hash,
            "Encoding": "UTF-8 with BOM",
            "Null_Representation": NULL_TOKEN,
            "Business_Approved": False,
            "Reporting_Currency": "Unconfirmed"
        })

        for position, column in enumerate(
            columns,
            start=1
        ):

            profile = statistics[column]

            observed_types = (
                set(profile["Types"]) - {"null"}
            )

            classification, recommended_type = (
                classify_column(
                    column,
                    observed_types,
                    column in specification["Keys"]
                )
            )

            DICTIONARY.append({
                "Run_ID": RUN_ID,
                "Dataset": filename,
                "Source_View": view,
                "Column_Position": position,
                "Column": column,
                "SQLite_Declared_Type":
                    SCHEMAS[view]["Declared_Types"][column],
                "Observed_Storage_Types":
                    "|".join(sorted(observed_types)),
                "Analytical_Classification":
                    classification,
                "Recommended_Import_Type":
                    recommended_type,
                "Primary_Key":
                    column in specification["Keys"],
                "Records": count,
                "Null_Values": profile["Nulls"],
                "Empty_Strings":
                    profile["Empty_Strings"],
                "Non_Null_Values":
                    count - profile["Nulls"],
                "Null_Representation": NULL_TOKEN,
                "Business_Approved": False
            })

        total_records += count

        total_cells += count * len(columns)

        total_nulls += dataset_nulls

    require(
        "All 20 datasets exported",
        len(INVENTORY) == EXPECTED_VIEWS
    )

    require(
        "All 438170 analytical records exported",
        total_records == EXPECTED_RECORDS
    )

    require(
        "All 334 analytical columns documented",
        len(DICTIONARY) == EXPECTED_COLUMNS
    )

    METRICS.update({
        "Datasets_Exported": len(INVENTORY),
        "Exported_Records": total_records,
        "Exported_Columns": len(DICTIONARY),
        "Exported_Cells": total_cells,
        "Exported_Null_Cells": total_nulls,
        "Total_Dataset_Size_Bytes": sum(
            row["File_Size_Bytes"]
            for row in INVENTORY
        )
    })


# ============================================================
# 9. FULL CELL-LEVEL RECONCILIATION
# ============================================================

def validate_exported_cells(connection):

    section("FULL SQL-TO-CSV CELL RECONCILIATION")

    total_compared = 0
    total_mismatches = 0

    for view, specification in DATASET_INDEX.items():

        filename = specification["Filename"]

        path = dataset_path(view)

        columns = SCHEMAS[view]["Columns"]

        mismatch_counts = Counter()

        compared_counts = Counter()

        records = 0

        with path.open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.reader(file)

            header = next(reader)

            require(
                f"{filename}: exact column order",
                header == columns
            )

            cursor = connection.execute(
                ordered_query(view)
            )

            for csv_record in reader:

                sql_record = cursor.fetchone()

                require_row = (
                    sql_record is not None
                    and len(csv_record) == len(columns)
                )

                if not require_row:

                    raise RuntimeError(
                        f"Record structure mismatch: {filename}"
                    )

                for column, csv_value, sql_value in zip(
                    columns,
                    csv_record,
                    sql_record
                ):

                    compared_counts[column] += 1

                    if csv_value != encode_value(sql_value):

                        mismatch_counts[column] += 1

                records += 1

            require(
                f"{filename}: no unexported SQL records",
                cursor.fetchone() is None
            )

        require(
            f"{filename}: exact reconciled record count",
            records == specification["Expected_Records"]
        )

        mismatches = sum(
            mismatch_counts.values()
        )

        compared = sum(
            compared_counts.values()
        )

        control(
            f"{filename}: zero cell mismatches",
            mismatches == 0,
            f"Cells compared={compared}"
        )

        for column in columns:

            CELL_VALIDATION.append({
                "Run_ID": RUN_ID,
                "Dataset": filename,
                "Source_View": view,
                "Column": column,
                "Cells_Compared":
                    compared_counts[column],
                "Cell_Mismatches":
                    mismatch_counts[column],
                "Status":
                    "PASS"
                    if mismatch_counts[column] == 0
                    else "FAIL"
            })

        total_compared += compared

        total_mismatches += mismatches

    require(
        "Every exported cell reconciled",
        total_compared == METRICS["Exported_Cells"]
    )

    require(
        "Zero SQL-to-CSV cell mismatches",
        total_mismatches == 0
    )

    METRICS.update({
        "Exported_Cells_Reconciled": total_compared,
        "Exported_Cell_Mismatches": total_mismatches
    })


# ============================================================
# 10. PRIMARY KEY VALIDATION
# ============================================================

def validate_primary_keys():

    section("ANALYTICAL PRIMARY KEY VALIDATION")

    total_duplicates = 0
    total_null_keys = 0

    for view, specification in DATASET_INDEX.items():

        filename = specification["Filename"]

        keys = specification["Keys"]

        observed = set()

        duplicates = 0
        null_keys = 0
        records = 0

        with dataset_path(view).open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            for row in reader:

                key = tuple(
                    decode_value(row[column])
                    for column in keys
                )

                if any(
                    value is None or value == ""
                    for value in key
                ):

                    null_keys += 1

                if key in observed:

                    duplicates += 1

                observed.add(key)

                records += 1

        control(
            f"{filename}: zero duplicate primary keys",
            duplicates == 0
        )

        control(
            f"{filename}: zero null primary keys",
            null_keys == 0
        )

        control(
            f"{filename}: unique key count",
            len(observed) == records
        )

        KEY_VALIDATION.append({
            "Run_ID": RUN_ID,
            "Dataset": filename,
            "Primary_Key": "|".join(keys),
            "Records": records,
            "Distinct_Keys": len(observed),
            "Duplicate_Keys": duplicates,
            "Null_Keys": null_keys,
            "Composite_Key": len(keys) > 1,
            "Status":
                "PASS"
                if duplicates == 0 and null_keys == 0
                else "FAIL"
        })

        total_duplicates += duplicates

        total_null_keys += null_keys

    require(
        "20 analytical primary keys validated",
        len(KEY_VALIDATION) == 20
    )

    METRICS.update({
        "Analytical_Primary_Keys_Validated":
            len(KEY_VALIDATION),
        "Duplicate_Primary_Keys": total_duplicates,
        "Null_Primary_Keys": total_null_keys
    })


# ============================================================
# 11. ANALYTICAL RELATIONSHIP SPECIFICATIONS
# ============================================================

def relationship_specifications():

    return [
        (
            "vw_prc_supplier",
            "SupplierID",
            "vw_prc_order_header",
            "SupplierID",
            "Declared source relationship"
        ),
        (
            "vw_prc_supplier",
            "SupplierID",
            "vw_prc_invoice_header",
            "SupplierID",
            "Declared source relationship"
        ),
        (
            "vw_prc_supplier",
            "SupplierID",
            "vw_prc_disbursement_payment",
            "SupplierID",
            "Declared source relationship"
        ),
        (
            "vw_prc_requisition",
            "RequisitionID",
            "vw_prc_requisition_conversion",
            "RequisitionID",
            "Derived grain alignment"
        ),
        (
            "vw_prc_requisition",
            "RequisitionID",
            "vw_prc_order_line",
            "RequisitionID",
            "Declared source relationship"
        ),
        (
            "vw_prc_order_header",
            "PurchaseOrderID",
            "vw_prc_order_line",
            "PurchaseOrderID",
            "Declared source relationship"
        ),
        (
            "vw_prc_order_header",
            "PurchaseOrderID",
            "vw_prc_receipt_header",
            "PurchaseOrderID",
            "Declared source relationship"
        ),
        (
            "vw_prc_receipt_header",
            "GoodsReceiptID",
            "vw_prc_receipt_line",
            "GoodsReceiptID",
            "Declared source relationship"
        ),
        (
            "vw_prc_order_line",
            "POLineID",
            "vw_prc_receipt_line",
            "POLineID",
            "Declared source relationship"
        ),
        (
            "vw_prc_order_line",
            "POLineID",
            "vw_prc_order_fulfilment",
            "POLineID",
            "Derived grain alignment"
        ),
        (
            "vw_prc_order_header",
            "PurchaseOrderID",
            "vw_prc_delivery_performance",
            "PurchaseOrderID",
            "Derived grain alignment"
        ),
        (
            "vw_prc_order_header",
            "PurchaseOrderID",
            "vw_prc_invoice_header",
            "PurchaseOrderID",
            "Declared source relationship"
        ),
        (
            "vw_prc_invoice_header",
            "PurchaseInvoiceID",
            "vw_prc_invoice_line",
            "PurchaseInvoiceID",
            "Declared source relationship"
        ),
        (
            "vw_prc_order_line",
            "POLineID",
            "vw_prc_invoice_line",
            "POLineID",
            "Declared source relationship"
        ),
        (
            "vw_prc_invoice_line",
            "PILineID",
            "vw_prc_three_way_matching",
            "PILineID",
            "Derived grain alignment"
        ),
        (
            "vw_prc_invoice_line",
            "PILineID",
            "vw_prc_purchase_price_variance",
            "PILineID",
            "Derived grain alignment"
        ),
        (
            "vw_prc_invoice_header",
            "PurchaseInvoiceID",
            "vw_prc_disbursement_payment",
            "PurchaseInvoiceID",
            "Declared source relationship"
        ),
        (
            "vw_prc_invoice_header",
            "PurchaseInvoiceID",
            "vw_prc_invoice_balance",
            "PurchaseInvoiceID",
            "Derived grain alignment"
        ),
        (
            "vw_prc_supplier",
            "SupplierID",
            "vw_prc_supplier_performance",
            "SupplierID",
            "Derived grain alignment"
        )
    ]


# ============================================================
# 12. ANALYTICAL RELATIONSHIP VALIDATION
# ============================================================

def validate_relationships():

    section("ANALYTICAL RELATIONSHIP VALIDATION")

    total_orphans = 0
    total_observations = 0

    cache = {}

    def values(view, column):

        key = (view, column)

        if key not in cache:

            cache[key] = get_csv_column(
                view,
                column
            )

        return cache[key]

    for (
        parent,
        parent_column,
        child,
        child_column,
        provenance
    ) in relationship_specifications():

        relationship = (
            f"{parent}.{parent_column} -> "
            f"{child}.{child_column}"
        )

        require(
            f"Relationship columns exist: {relationship}",
            parent_column in SCHEMAS[parent]["Columns"]
            and child_column in SCHEMAS[child]["Columns"]
        )

        parent_values = values(
            parent,
            parent_column
        )

        child_values = values(
            child,
            child_column
        )

        parent_keys = {
            value
            for value in parent_values
            if value is not None
        }

        child_populated = [
            value
            for value in child_values
            if value is not None
        ]

        child_counts = Counter(
            child_populated
        )

        orphans = sum(
            count
            for value, count in child_counts.items()
            if value not in parent_keys
        )

        parent_unique = (
            len(parent_keys) == len(parent_values)
        )

        null_children = (
            len(child_values)
            - len(child_populated)
        )

        cardinality = (
            "One-to-one"
            if len(child_counts)
            == len(child_populated)
            else "One-to-many"
        )

        control(
            f"Unique parent key: {relationship}",
            parent_unique
        )

        control(
            f"Zero orphan records: {relationship}",
            orphans == 0
        )

        if provenance == "Derived grain alignment":

            control(
                f"Exact derived grain alignment: {relationship}",
                parent_keys == set(child_populated)
                and len(parent_values) == len(child_values)
                and null_children == 0
                and cardinality == "One-to-one"
            )

        RELATIONSHIP_VALIDATION.append({
            "Run_ID": RUN_ID,
            "Parent_Dataset":
                DATASET_INDEX[parent]["Filename"],
            "Parent_Column": parent_column,
            "Child_Dataset":
                DATASET_INDEX[child]["Filename"],
            "Child_Column": child_column,
            "Relationship_Provenance": provenance,
            "Parent_Records": len(parent_values),
            "Child_Records": len(child_values),
            "Populated_Child_Keys":
                len(child_populated),
            "Null_Child_Keys": null_children,
            "Orphan_Child_Keys": orphans,
            "Observed_Cardinality": cardinality,
            "Status":
                "PASS"
                if parent_unique and orphans == 0
                else "FAIL"
        })

        RELATIONSHIP_REGISTER.append({
            "Run_ID": RUN_ID,
            "Parent_Dataset":
                DATASET_INDEX[parent]["Filename"],
            "Parent_Key": parent_column,
            "Child_Dataset":
                DATASET_INDEX[child]["Filename"],
            "Child_Key": child_column,
            "Relationship_Provenance": provenance,
            "Observed_Cardinality": cardinality,
            "Technically_Validated":
                parent_unique and orphans == 0,
            "Recommended_Filter_Direction":
                "Single direction where supported",
            "PowerBI_Active_By_Default": False,
            "Business_Approved": False,
            "Database_Foreign_Key_Created": False,
            "Restriction":
                "Validate semantic model paths before activation"
        })

        total_orphans += orphans

        total_observations += len(child_populated)

    require(
        "Zero orphan analytical relationship records",
        total_orphans == 0
    )

    METRICS.update({
        "Analytical_Relationships_Validated":
            len(RELATIONSHIP_VALIDATION),
        "Relationship_Key_Observations":
            total_observations,
        "Analytical_Relationship_Orphans":
            total_orphans
    })


# ============================================================
# 13. MONETARY AND QUANTITY RECONCILIATION
# ============================================================

def validate_numeric_fields(connection):

    section("EXACT NUMERIC DATASET RECONCILIATION")

    integer_fields = 0
    monetary_fields = 0
    quantity_fields = 0
    intermediate_fields = 0

    numeric_values = 0
    numeric_mismatches = 0

    for view, schema in SCHEMAS.items():

        columns = []

        for column in schema["Columns"]:

            if column == "AverageOrderValueMinor":

                continue

            if (
                column.endswith("Minor")
                or column.endswith("Scaled")
                or column == "VarianceNumerator"
            ):

                columns.append(column)

        if not columns:

            continue

        statistics = {
            column: {
                "Count": 0,
                "Nulls": 0,
                "Sum": 0,
                "Absolute_Sum": 0,
                "Invalid_Types": 0
            }
            for column in columns
        }

        with dataset_path(view).open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            for row in reader:

                for column in columns:

                    value = decode_value(
                        row[column]
                    )

                    profile = statistics[column]

                    if value is None:

                        profile["Nulls"] += 1

                        continue

                    profile["Count"] += 1

                    if not is_integer_text(value):

                        profile["Invalid_Types"] += 1

                        continue

                    number = int(value)

                    profile["Sum"] += number

                    profile["Absolute_Sum"] += abs(number)

        for column in columns:

            profile = statistics[column]

            sql_count, sql_sum = connection.execute(
                f"""
                SELECT
                    COUNT({quote(column)}),
                    SUM({quote(column)})
                FROM {quote(view)}
                """
            ).fetchone()

            expected_sum = (
                0 if sql_sum is None else sql_sum
            )

            passed = (
                profile["Invalid_Types"] == 0
                and profile["Count"] == sql_count
                and profile["Sum"] == expected_sum
                and profile["Absolute_Sum"]
                <= 9223372036854775807
            )

            control(
                f"{view}.{column}: exact integer reconciliation",
                passed
            )

            record = {
                "Run_ID": RUN_ID,
                "Dataset":
                    DATASET_INDEX[view]["Filename"],
                "Source_View": view,
                "Column": column,
                "Populated_Values":
                    profile["Count"],
                "Null_Values": profile["Nulls"],
                "CSV_Integer_Total": profile["Sum"],
                "SQL_Integer_Total": expected_sum,
                "Difference":
                    profile["Sum"] - expected_sum,
                "Invalid_Integer_Types":
                    profile["Invalid_Types"],
                "Business_Aggregation_Approved": False,
                "Status": "PASS" if passed else "FAIL"
            }

            if column.endswith("Scaled"):

                record["Scale_Multiplier"] = 100

                record["Restriction"] = (
                    "Compatible item and UOM only"
                )

                QUANTITY_VALIDATION.append(record)

                quantity_fields += 1

            elif column.endswith("Minor"):

                record["Scale_Multiplier"] = 100

                record["Reporting_Currency"] = (
                    "Unconfirmed"
                )

                record["Restriction"] = (
                    "Diagnostic reconciliation; "
                    "respect measure aggregation class"
                )

                MONETARY_VALIDATION.append(record)

                monetary_fields += 1

            else:

                record["Restriction"] = (
                    "Intermediate calculation; "
                    "not a standalone business measure"
                )

                MONETARY_VALIDATION.append(record)

                intermediate_fields += 1

            integer_fields += 1

            numeric_values += profile["Count"]

            if not passed:

                numeric_mismatches += 1

    require(
        "43 previously validated integer fields preserved",
        integer_fields == 43
    )

    require(
        "Zero numeric reconciliation failures",
        numeric_mismatches == 0
    )

    METRICS.update({
        "Integer_Fields_Reconciled": integer_fields,
        "Monetary_Fields_Reconciled": monetary_fields,
        "Scaled_Quantity_Fields_Reconciled":
            quantity_fields,
        "Intermediate_Fields_Reconciled":
            intermediate_fields,
        "Numeric_Values_Reconciled": numeric_values,
        "Numeric_Reconciliation_Failures":
            numeric_mismatches
    })


# ============================================================
# 14. CORE PROCUREMENT BENCHMARKS
# ============================================================

def validate_core_benchmarks():

    section("CERTIFIED PROCUREMENT BENCHMARKS")

    specifications = [
        (
            "vw_prc_order_header",
            "OrderTotalMinor",
            5395414552
        ),
        (
            "vw_prc_order_line",
            "LineTotalMinor",
            5395414552
        ),
        (
            "vw_prc_receipt_line",
            "ExtendedStandardCostMinor",
            5333688022
        ),
        (
            "vw_prc_invoice_header",
            "SubTotalMinor",
            5630472449
        ),
        (
            "vw_prc_invoice_header",
            "TaxAmountMinor",
            15658838
        ),
        (
            "vw_prc_invoice_header",
            "GrandTotalMinor",
            5646131287
        ),
        (
            "vw_prc_invoice_line",
            "LineTotalMinor",
            5630472449
        ),
        (
            "vw_prc_disbursement_payment",
            "AmountMinor",
            5195154450
        ),
        (
            "vw_prc_purchase_price_variance",
            "PurchasePriceVarianceMinor",
            25657720
        ),
        (
            "vw_prc_invoice_balance",
            "OutstandingBalanceMinor",
            450976837
        ),
        (
            "vw_prc_invoice_balance",
            "ExcessPaymentMinor",
            0
        )
    ]

    passed_count = 0

    for view, column, expected in specifications:

        actual = sum(
            int(value)
            for value in get_csv_column(view, column)
            if value is not None
        )

        passed = control(
            f"Certified benchmark: {view}.{column}",
            actual == expected,
            f"Actual={actual}; Expected={expected}"
        )

        passed_count += int(passed)

    balance_rows = read_csv(
        dataset_path("vw_prc_invoice_balance")
    )

    overdue = sum(
        int(row["OutstandingBalanceMinor"])
        for row in balance_rows
        if decode_value(row["OverdueDays"]) is not None
        and int(row["OverdueDays"]) > 0
    )

    passed_count += int(
        control(
            "Certified overdue balance",
            overdue == 440536291
        )
    )

    cutoffs = {
        row["ReportingCutoff"]
        for row in balance_rows
    }

    require(
        "Fixed reporting cutoff preserved",
        cutoffs == {CUTOFF}
    )

    settled = sum(
        decode_value(row["SettlementDate"]) is not None
        for row in balance_rows
    )

    ontime = sum(
        row["OnTimeSettlement"] == "1"
        for row in balance_rows
    )

    passed_count += int(
        control(
            "Certified settled invoice count",
            settled == 36980
        )
    )

    passed_count += int(
        control(
            "Certified on-time settlement count",
            ontime == 12890
        )
    )

    METRICS.update({
        "Core_Benchmarks_Assessed": 14,
        "Core_Benchmarks_Passed": passed_count,
        "Reporting_Cutoff": CUTOFF
    })


# ============================================================
# 15. AGGREGATION STANDARDS TRANSFER
# ============================================================

def transfer_aggregation_standards():

    section("AGGREGATION STANDARD PRESERVATION")

    standards = read_csv(
        AGGREGATION_REGISTER
    )

    require(
        "24 certified aggregation standards available",
        len(standards) == 24
    )

    for row in standards:

        view = row["Analytical_View"]

        column = row["Column"]

        require(
            f"Aggregation field exists: {view}.{column}",
            view in SCHEMAS
            and column in SCHEMAS[view]["Columns"]
        )

        DATASET_AGGREGATION.append({
            "Run_ID": RUN_ID,
            "Previous_Run_ID": row["Run_ID"],
            "Dataset":
                DATASET_INDEX[view]["Filename"],
            "Source_View": view,
            "Column": column,
            "Measure": row["Measure"],
            "Aggregation_Classification":
                row["Aggregation_Classification"],
            "Analytical_Grain":
                row["Analytical_Grain"],
            "Technical_Aggregation_Method":
                row["Approved_Technical_Method"],
            "Restriction": row["Restriction"],
            "Reporting_Currency": "Unconfirmed",
            "Business_Approved": False
        })

    require(
        "All aggregation standards transferred",
        len(DATASET_AGGREGATION) == 24
    )

    METRICS["Aggregation_Standards_Transferred"] = (
        len(DATASET_AGGREGATION)
    )


# ============================================================
# 16. KPI CONTINUITY TRANSFER
# ============================================================

def transfer_kpi_continuity():

    section("KPI CONTINUITY PRESERVATION")

    continuity = read_csv(
        KPI_CONTINUITY_REGISTER
    )

    kpis = read_csv(
        KPI_VALIDATION_REGISTER
    )

    require(
        "10 KPI continuity records available",
        len(continuity) == 10
    )

    require(
        "Nine provisional KPI calculations available",
        len(kpis) == 9
    )

    require(
        "All provisional KPI calculations passed",
        all(
            row["Technical_Status"] == "PASS"
            for row in kpis
        )
    )

    for row in continuity:

        copied = dict(row)

        copied["Previous_Run_ID"] = row["Run_ID"]

        copied["Run_ID"] = RUN_ID

        copied["Mapping_Approved"] = False

        copied["Original_Register_Modified"] = False

        KPI_CONTINUITY.append(copied)

    require(
        "All original enterprise KPI identifiers preserved",
        {
            row["Original_Enterprise_KPI_ID"]
            for row in KPI_CONTINUITY
            if row["Original_Enterprise_KPI_ID"]
            != "Supplementary"
        }
        == {
            f"PRC{number:02d}"
            for number in range(1, 10)
        }
    )

    METRICS.update({
        "KPI_Continuity_Records_Transferred":
            len(KPI_CONTINUITY),
        "Provisional_KPI_Calculations_Preserved":
            len(kpis),
        "Procurement_KPIs_Certified": 0
    })


# ============================================================
# 17. GOVERNANCE AND MODEL RESTRICTIONS
# ============================================================

def establish_review_register():

    section("ANALYTICAL MODEL GOVERNANCE")

    items = [
        (
            "Reporting currency",
            "Enterprise reporting currency remains unconfirmed",
            "Do not assign USD or another currency automatically."
        ),
        (
            "Financial integration",
            "Procurement-to-ledger integration is not approved",
            "Do not combine procurement and finance amounts "
            "as equivalent accounting measures."
        ),
        (
            "KPI governance",
            "All procurement KPI calculations remain provisional",
            "No business KPI certification has been performed."
        ),
        (
            "KPI continuity",
            "Original enterprise KPI mapping remains outstanding",
            "Retain original PRC01-PRC09 definitions."
        ),
        (
            "Quantity aggregation",
            "Mixed-item quantities are not additive",
            "Aggregate only compatible items and units of measure."
        ),
        (
            "Monetary precision",
            "Minor-unit fields require whole-number import",
            "Divide by 100 for presentation."
        ),
        (
            "Source formula differences",
            "86 order-line and 144 invoice-line differences retained",
            "Recorded line totals remain unchanged."
        ),
        (
            "Price variance",
            "Line-level rounding must be preserved",
            "Do not round only after aggregating variance."
        ),
        (
            "Snapshot aggregation",
            "Invoice balances are fixed-cutoff diagnostic snapshots",
            f"Reporting cutoff={CUTOFF}."
        ),
        (
            "Relationship modelling",
            "Validated relationships are not an active Power BI model",
            "Avoid ambiguous filter paths and fact-to-fact fan-out."
        ),
        (
            "Cross-department dimensions",
            "Shared Item, Employee and Warehouse dimensions not exported here",
            "Reuse conformed enterprise dimensions after validation."
        ),
        (
            "CSV import",
            "CSV files do not contain enforced data types",
            f"Interpret {NULL_TOKEN} as null; "
            "apply the supplied data dictionary."
        ),
        (
            "Forecasting",
            "Aggregate and snapshot datasets have different temporal grains",
            "Do not use full-history supplier summaries "
            "as historical prediction features."
        ),
        (
            "Period coverage",
            "Observed months may be incomplete",
            "Check date coverage before comparing period growth."
        ),
        (
            "Undeclared relationships",
            "Undeclared receipt and requisition links not activated",
            "Retain for separate relationship governance review."
        )
    ]

    for category, description, details in items:

        review(
            category,
            description,
            details
        )


# ============================================================
# 18. DATABASE AND EVIDENCE PRESERVATION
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

    for filename, expected_hash in DATASET_HASHES.items():

        path = STAGING_DATASETS / filename

        control(
            f"Staged dataset preserved: {filename}",
            path.is_file()
            and sha256(path) == expected_hash
        )

    METRICS["Databases_Preserved"] = sum(
        row["Unchanged"]
        for row in PRESERVATION
    )


# ============================================================
# 19. ANALYTICAL DATA MODEL DOCUMENTATION
# ============================================================

def generate_documentation():

    section("ANALYTICAL DATA MODEL DOCUMENTATION")

    document = (
        ARCHIVE
        / "Procurement_Analytical_Data_Model.md"
    )

    lines = [
        "# Procurement Analytical Data Model",
        "",
        "## Document control",
        "",
        "| Attribute | Value |",
        "|---|---|",
        "| Project | Enterprise Business Health Intelligence |",
        "| Department | Procurement and Accounts Payable |",
        "| Stage | 4.7.4.5 |",
        "| Version | 1.0 |",
        f"| Dataset preparation run | {RUN_ID} |",
        f"| Previous precision run | {PREVIOUS_RUN_ID} |",
        f"| Reporting cutoff | {CUTOFF} |",
        "| Reporting currency | Unconfirmed |",
        "| Business approval | Outstanding |",
        "",
        "## 1. Purpose",
        "",
        "This model provides technically validated procurement "
        "datasets for departmental exploratory analysis, Excel, "
        "Power BI, SQL reporting and predictive analytics.",
        "",
        "The datasets preserve the certified production SQL "
        "analytical layer without changing source records.",
        "",
        "## 2. Dataset inventory",
        "",
        "| Dataset | Category | Grain | Records | Columns |",
        "|---|---|---|---:|---:|"
    ]

    for row in INVENTORY:

        lines.append(
            f"| {row['Dataset']} "
            f"| {row['Dataset_Category']} "
            f"| {row['Analytical_Grain']} "
            f"| {row['Records']:,} "
            f"| {row['Columns']} |"
        )

    lines.extend([
        "",
        "## 3. Analytical model design",
        "",
        "The procurement model is a multi-fact analytical "
        "architecture rather than a single flattened table.",
        "",
        "- Supplier is a reusable analytical dimension.",
        "- Requisition, order, receipt, invoice and payment "
        "datasets retain their original transaction grain.",
        "- Derived facts preserve the grain of their "
        "corresponding transaction entities.",
        "- Invoice balances represent a fixed reporting snapshot.",
        "- Monthly and supplier summaries are preaggregated outputs.",
        "- Summary tables must not be appended to transaction facts.",
        "",
        "## 4. Validated relationship register",
        "",
        "| Parent dataset | Child dataset | Key | Cardinality |",
        "|---|---|---|---|"
    ])

    for row in RELATIONSHIP_REGISTER:

        lines.append(
            f"| {row['Parent_Dataset']} "
            f"| {row['Child_Dataset']} "
            f"| {row['Child_Key']} "
            f"| {row['Observed_Cardinality']} |"
        )

    lines.extend([
        "",
        "These relationships are technically assessed candidates. "
        "They are not automatically activated in Power BI.",
        "",
        "Use a conformed dimensional model with controlled "
        "filter propagation. Avoid multiple active paths between "
        "the same analytical entities.",
        "",
        "## 5. Monetary representation",
        "",
        "- Import validated minor-unit columns as whole numbers.",
        "- Divide monetary minor units by 100 for presentation.",
        "- Preserve integer values during aggregation.",
        "- Do not sum unit costs or unweighted averages.",
        "- Do not assign an enterprise reporting currency.",
        "",
        "## 6. Quantity representation",
        "",
        "- Scaled quantity fields use a multiplier of 100.",
        "- Aggregate only compatible item and UOM groups.",
        "- Mixed-item totals are technical diagnostics only.",
        "",
        "## 7. Aggregation standards",
        "",
        "| Measure | Classification | Method |",
        "|---|---|---|"
    ])

    for row in DATASET_AGGREGATION:

        lines.append(
            f"| {row['Measure']} "
            f"| {row['Aggregation_Classification']} "
            f"| {row['Technical_Aggregation_Method']} |"
        )

    lines.extend([
        "",
        "## 8. Power BI import guidance",
        "",
        "1. Import the required CSV datasets using Power Query.",
        f"2. Replace the exact null token `{NULL_TOKEN}` with null.",
        "3. Apply column types from the analytical data dictionary.",
        "4. Preserve identifiers as text where documented.",
        "5. Use whole-number types for integer monetary fields.",
        "6. Establish role-appropriate date dimensions.",
        "7. Validate relationship paths before activation.",
        "8. Calculate ratios from numerators and denominators.",
        "9. Do not sum repeated header amounts at line grain.",
        "",
        "## 9. Python import guidance",
        "",
        "```python",
        "import pandas as pd",
        "",
        'df = pd.read_csv(',
        '    "Fact_Purchase_Order.csv",',
        '    dtype="string",',
        '    keep_default_na=False,',
        '    na_values=[r"\\N"]',
        ')',
        "",
        'df["OrderTotalMinor"] = (',
        '    df["OrderTotalMinor"].astype("Int64")',
        ')',
        "```",
        "",
        "Apply the documented data types to other columns "
        "after import.",
        "",
        "## 10. Excel import guidance",
        "",
        "Import through Power Query rather than opening CSVs "
        "directly. Preserve identifier formats, explicit nulls "
        "and validated integer monetary fields.",
        "",
        "Excel numeric precision is limited to 15 significant "
        "digits. Review numeric fields before converting large "
        "integers to Excel worksheet numbers.",
        "",
        "## 11. Predictive analytics restrictions",
        "",
        "Use event-date transaction datasets for chronological "
        "training and evaluation.",
        "",
        "Do not use information that becomes available after "
        "the prediction date.",
        "",
        "Full-history supplier performance summaries and "
        "fixed-cutoff balances must not be used as historical "
        "features without time-aware reconstruction.",
        "",
        "## 12. KPI continuity",
        "",
        "The original enterprise KPI register is preserved. "
        "Provisional procurement identifiers remain subject "
        "to business mapping approval.",
        "",
        "Average purchase order value is supplementary.",
        "",
        "Purchase commitments are not recognised expenditure. "
        "Invoice balances are not certified general-ledger AP.",
        "",
        "## 13. Governance",
        "",
        "- Business metric approval remains outstanding.",
        "- Enterprise reporting currency remains unconfirmed.",
        "- Financial integration remains unapproved.",
        "- Original enterprise KPI mapping remains unapproved.",
        "- No new database foreign keys have been created.",
        "- No procurement KPI has received business certification.",
        "",
        "## 14. Validation evidence",
        "",
        "Refer to the Script 28 dataset inventory, dictionary, "
        "cell reconciliation, relationship register and "
        "technical certificate."
    ])

    document.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    require(
        "Procurement analytical model document generated",
        document.is_file()
        and document.stat().st_size > 0
    )

    return document


# ============================================================
# 20. DATASET README
# ============================================================

def generate_dataset_readme():

    path = STAGING_DATASETS / "README.md"

    content = f"""# Procurement and Accounts Payable

## Dataset preparation

Project: Enterprise Business Health Intelligence

Stage: 4.7.4.5

Run ID: {RUN_ID}

Source: Certified procurement SQL analytical views

## Dataset inventory

- Analytical datasets: {len(INVENTORY)}
- Analytical records: {METRICS['Exported_Records']:,}
- Analytical columns across datasets: {len(DICTIONARY)}
- Reporting cutoff: {CUTOFF}

## Import conventions

- Encoding: UTF-8 with BOM.
- Format: CSV with header row.
- Null token: `{NULL_TOKEN}`.
- Empty strings are distinct from null values.
- Monetary minor-unit multiplier: 100.
- Scaled quantity multiplier: 100.
- Preserve original identifier values.

## Important restrictions

The datasets have undergone technical validation but are
not business-certified financial reports.

Enterprise reporting currency is unconfirmed.

Procurement commitments, receipt costs, invoices and
payments represent different transaction stages.

Do not combine these amounts as a single expenditure total.

Use the analytical data dictionary and aggregation register
before constructing measures.

Do not sum balances across reporting cutoffs.

The supplier and monthly summary datasets must not be
appended to transaction-level fact datasets.

## Supporting documentation

Refer to:

- Procurement_Analytical_Data_Model.md
- Procurement_Calculation_Standards.md
- Script 28 dataset inventory and validation reports
- Script 28 analytical dataset certificate

The underlying source is an educational business dataset.
It should not be represented as verified internal records
of an actual operating company.
"""

    path.write_text(
        content,
        encoding="utf-8"
    )

    return path


# ============================================================
# 21. REPORT GENERATION
# ============================================================

def write_reports():

    datasets = {
        "prerequisites": PREREQUISITES,
        "inventory": INVENTORY,
        "dictionary": DICTIONARY,
        "cells": CELL_VALIDATION,
        "keys": KEY_VALIDATION,
        "relationships": RELATIONSHIP_VALIDATION,
        "relationship_register": RELATIONSHIP_REGISTER,
        "monetary": MONETARY_VALIDATION,
        "quantity": QUANTITY_VALIDATION,
        "aggregation": DATASET_AGGREGATION,
        "kpi_continuity": KPI_CONTINUITY,
        "publication": PUBLICATION_REGISTER,
        "preservation": PRESERVATION,

        "review": [
            row
            for row in EXCEPTIONS
            if row["Severity"] == "REVIEW"
        ],

        "controls": CONTROLS,
        "exceptions": EXCEPTIONS
    }

    for key, records in datasets.items():

        write_csv(
            ARCHIVE / FILES[key],
            records
        )


def technical_status():

    return (
        bool(CONTROLS)
        and all(
            row["Status"] == "PASS"
            for row in CONTROLS
        )
        and not any(
            row["Severity"] == "CRITICAL"
            for row in EXCEPTIONS
        )
        and len(HASHES_AFTER) == 4
        and HASHES_AFTER == HASHES_BEFORE
        and len(INVENTORY) == EXPECTED_VIEWS
        and METRICS.get("Exported_Records")
        == EXPECTED_RECORDS
        and METRICS.get("Exported_Cell_Mismatches")
        == 0
        and METRICS.get("Analytical_Relationship_Orphans")
        == 0
    )


def generate_summary(passed, published):

    lines = [
        "=" * 78,
        "PROCUREMENT ANALYTICAL DATASET PREPARATION SUMMARY",
        "=" * 78,
        f"Run ID: {RUN_ID}",
        "Stage: 4.7.4.5",
        f"Previous Precision Run: {PREVIOUS_RUN_ID}",
        "",
        (
            "Status: PASSED - ANALYTICAL DATASETS PREPARED"
            if passed and published
            else "Status: FAILED OR PUBLICATION INCOMPLETE"
        ),
        "",
        f"Validation Controls Assessed: {len(CONTROLS)}",
        f"Validation Controls Passed: "
        f"{sum(row['Status'] == 'PASS' for row in CONTROLS)}",
        f"Validation Controls Failed: "
        f"{sum(row['Status'] == 'FAIL' for row in CONTROLS)}",
        f"Critical Exceptions: "
        f"{sum(row['Severity'] == 'CRITICAL' for row in EXCEPTIONS)}",
        f"Review Exceptions: "
        f"{sum(row['Severity'] == 'REVIEW' for row in EXCEPTIONS)}",
        ""
    ]

    for key, value in METRICS.items():

        lines.append(
            f"{key.replace('_', ' ')}: {value}"
        )

    lines.extend([
        "",
        f"Technical Validation Passed: {passed}",
        f"Analytical Dataset Publication Completed: {published}",
        f"All Databases Unchanged: "
        f"{len(HASHES_AFTER) == 4 and HASHES_AFTER == HASHES_BEFORE}",
        "Source Data Modifications: 0",
        "Production SQL Definitions Modified: False",
        "New Database Foreign Keys Created: 0",
        "Business Metric Approval Completed: False",
        "Original Enterprise KPI Mapping Approved: False",
        "Procurement KPIs Certified: 0",
        "Enterprise Reporting Currency Confirmed: False",
        "Financial Integration Approved: False",
        f"Evidence Publication Completed: {published}",
        f"Ready For Script 29: {passed and published}",
        f"Execution Time Seconds: "
        f"{time.perf_counter() - START_TIME:.2f}",
        f"Dataset Destination: {DATASET_DESTINATION}",
        f"Run Archive: {ARCHIVE}"
    ])

    return "\n".join(lines)


def generate_certificate(passed, published, document):

    report_hashes = {}

    for key, filename in FILES.items():

        if key in ("certificate", "log"):

            continue

        path = ARCHIVE / filename

        if path.is_file():

            report_hashes[filename] = sha256(path)

    certificate = {
        "Project":
            "Enterprise Business Health Intelligence",

        "Stage": "4.7.4.5",

        "Script":
            "28_procurement_analytical_dataset_preparation.py",

        "Version": "1.0",

        "Run_ID": RUN_ID,

        "Previous_Precision_Run_ID":
            PREVIOUS_RUN_ID,

        "Status":
            "PASSED - PROCUREMENT ANALYTICAL DATASETS PREPARED"
            if passed and published
            else "FAILED OR PUBLICATION INCOMPLETE",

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

        "Technical_Validation_Passed": passed,

        "Stage_4_7_4_5_Technically_Completed":
            passed and published,

        "Ready_For_Procurement_Final_Technical_Certification":
            passed and published,

        "Ready_For_Script_29":
            passed and published,

        "Analytical_Dataset_Publication_Completed":
            published,

        "Evidence_Publication_Completed":
            published,

        "Dataset_Destination":
            str(DATASET_DESTINATION),

        "Dataset_Count":
            len(INVENTORY),

        "Dataset_SHA256":
            DATASET_HASHES,

        "Dataset_README_SHA256":
            sha256(STAGING_DATASETS / "README.md")
            if (STAGING_DATASETS / "README.md").is_file()
            else None,

        "Database_SHA256_Before":
            HASHES_BEFORE,

        "Database_SHA256_After":
            HASHES_AFTER,

        "All_Databases_Unchanged":
            len(HASHES_AFTER) == 4
            and HASHES_AFTER == HASHES_BEFORE,

        "Database_Modifications_Performed": False,

        "Source_Data_Modifications": 0,

        "New_Database_Foreign_Keys_Created": 0,

        "Business_Metric_Approval_Completed": False,

        "Original_Enterprise_KPI_Mapping_Approved": False,

        "Procurement_KPIs_Certified": 0,

        "Enterprise_Reporting_Currency_Confirmed": False,

        "Financial_Integration_Approved": False,

        "Dataset_Preparation_Metrics": METRICS,

        "Input_Evidence_SHA256":
            EVIDENCE_HASHES,

        "Validation_Report_SHA256":
            report_hashes,

        "Analytical_Data_Model_Document":
            document.name
            if document is not None
            else None,

        "Analytical_Data_Model_SHA256":
            sha256(document)
            if document is not None
            and document.is_file()
            else None,

        "Completion_Date":
            datetime.now().isoformat(timespec="seconds")
    }

    (ARCHIVE / FILES["certificate"]).write_text(
        json.dumps(
            certificate,
            indent=4,
            default=str
        ),
        encoding="utf-8"
    )


# ============================================================
# 22. CONTROLLED PUBLICATION
# ============================================================

def copy_exclusive(source, destination, published):

    expected_hash = sha256(source)

    with source.open("rb") as input_file:

        with destination.open("xb") as output_file:

            published.append(
                (destination, None)
            )

            shutil.copyfileobj(
                input_file,
                output_file
            )

    actual_hash = sha256(destination)

    if actual_hash != expected_hash:

        raise RuntimeError(
            f"Publication checksum mismatch: {destination}"
        )

    published[-1] = (
        destination,
        actual_hash
    )

    return actual_hash


def publish_evidence(document):

    section("CONTROLLED DATASET AND EVIDENCE PUBLICATION")

    require(
        "Technical validation completed before publication",
        technical_status()
    )

    VALIDATION.mkdir(
        parents=True,
        exist_ok=True
    )

    DOCUMENTATION.mkdir(
        parents=True,
        exist_ok=True
    )

    DATASET_ROOT.mkdir(
        parents=True,
        exist_ok=True
    )

    document_destination = (
        DOCUMENTATION / document.name
    )

    require(
        "No dataset publication collision",
        not DATASET_DESTINATION.exists()
    )

    require(
        "No document publication collision",
        not document_destination.exists()
    )

    require(
        "No validation report publication collision",
        not any(
            (VALIDATION / filename).exists()
            for filename in FILES.values()
        )
    )

    published = []

    directory_created = False

    try:

        DATASET_DESTINATION.mkdir(
            exist_ok=False
        )

        directory_created = True

        for filename, expected_hash in DATASET_HASHES.items():

            source = STAGING_DATASETS / filename

            destination = DATASET_DESTINATION / filename

            require(
                f"Staged checksum before publication: {filename}",
                sha256(source) == expected_hash
            )

            actual_hash = copy_exclusive(
                source,
                destination,
                published
            )

            require(
                f"Published dataset checksum: {filename}",
                actual_hash == expected_hash
            )

            PUBLICATION_REGISTER.append({
                "Run_ID": RUN_ID,
                "Artifact_Type": "Analytical dataset",
                "Artifact": filename,
                "Destination": str(destination),
                "SHA256": actual_hash,
                "Status": "PASS"
            })

        readme = STAGING_DATASETS / "README.md"

        readme_destination = (
            DATASET_DESTINATION / "README.md"
        )

        readme_hash = copy_exclusive(
            readme,
            readme_destination,
            published
        )

        PUBLICATION_REGISTER.append({
            "Run_ID": RUN_ID,
            "Artifact_Type": "Dataset documentation",
            "Artifact": "README.md",
            "Destination": str(readme_destination),
            "SHA256": readme_hash,
            "Status": "PASS"
        })

        document_hash = copy_exclusive(
            document,
            document_destination,
            published
        )

        PUBLICATION_REGISTER.append({
            "Run_ID": RUN_ID,
            "Artifact_Type": "Analytical data model",
            "Artifact": document.name,
            "Destination": str(document_destination),
            "SHA256": document_hash,
            "Status": "PASS"
        })

        require(
            "All 20 analytical datasets published",
            len(list(
                DATASET_DESTINATION.glob("*.csv")
            )) == 20
        )

        require(
            "Published dataset inventory exact",
            {
                path.name
                for path in DATASET_DESTINATION.glob("*.csv")
            }
            == set(DATASET_HASHES)
        )

        for name, path in DATABASES.items():

            require(
                f"{name}: final publication preservation",
                sha256(path) == HASHES_BEFORE[name]
                and not sidecars(path)
            )

        METRICS["Datasets_Published"] = 20

        METRICS["Supporting_Documents_Published"] = 2

        require(
            "Dataset and documentation publication validated",
            len(PUBLICATION_REGISTER) == 22
        )

        write_reports()

        for key, filename in FILES.items():

            if key in (
                "summary",
                "certificate",
                "log"
            ):

                continue

            copy_exclusive(
                ARCHIVE / filename,
                VALIDATION / filename,
                published
            )

        summary = generate_summary(
            True,
            True
        )

        (ARCHIVE / FILES["summary"]).write_text(
            summary,
            encoding="utf-8"
        )

        (ARCHIVE / FILES["log"]).write_text(
            "\n".join(LOG_LINES)
            + "\n\n"
            + summary,
            encoding="utf-8"
        )

        generate_certificate(
            True,
            True,
            document
        )

        # Publish the certificate last.

        for key in (
            "summary",
            "log",
            "certificate"
        ):

            filename = FILES[key]

            copy_exclusive(
                ARCHIVE / filename,
                VALIDATION / filename,
                published
            )

        return True

    except Exception:

        # Remove only files created by this execution.
        # Preserve files that appear to have been modified
        # externally during publication.

        for path, expected_hash in reversed(published):

            try:

                if not path.exists():

                    continue

                if (
                    expected_hash is not None
                    and sha256(path) == expected_hash
                ):

                    path.unlink()

                else:

                    log(
                        "CLEANUP REVIEW REQUIRED: "
                        f"{path}"
                    )

            except OSError as error:

                log(
                    f"CLEANUP WARNING: {path}: {error}"
                )

        if directory_created:

            try:

                DATASET_DESTINATION.rmdir()

            except OSError:

                log(
                    "Dataset directory retained because "
                    "it is not empty or cannot be removed."
                )

        METRICS["Datasets_Published"] = 0

        METRICS["Supporting_Documents_Published"] = 0

        raise


# ============================================================
# 23. MAIN EXECUTION
# ============================================================

def main():

    section(
        "PROCUREMENT ANALYTICAL DATASET PREPARATION"
    )

    log(f"Run ID: {RUN_ID}")

    log(f"Project Directory: {ROOT}")

    document = None

    completed = False

    published = False

    try:

        validate_prerequisites()

        with closing(
            readonly_connection()
        ) as connection:

            connection.execute("BEGIN")

            validate_production(connection)

            validate_supplier_privacy()

            export_datasets(connection)

            validate_exported_cells(connection)

            validate_primary_keys()

            validate_relationships()

            validate_numeric_fields(connection)

            validate_core_benchmarks()

            connection.rollback()

        transfer_aggregation_standards()

        transfer_kpi_continuity()

        establish_review_register()

        document = generate_documentation()

        generate_dataset_readme()

        completed = True

    except Exception as error:

        control(
            "Dataset preparation execution completed",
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

    passed = completed and technical_status()

    if passed:

        try:

            published = publish_evidence(
                document
            )

        except Exception as error:

            control(
                "Controlled dataset publication",
                False,
                str(error)
            )

            log(traceback.format_exc())

            published = False

    passed = (
        completed
        and technical_status()
    )

    if not published:

        write_reports()

        summary = generate_summary(
            passed,
            False
        )

        (ARCHIVE / FILES["summary"]).write_text(
            summary,
            encoding="utf-8"
        )

        (ARCHIVE / FILES["log"]).write_text(
            "\n".join(LOG_LINES)
            + "\n\n"
            + summary,
            encoding="utf-8"
        )

        generate_certificate(
            passed,
            False,
            document
        )

    final_summary = (
        ARCHIVE / FILES["summary"]
    ).read_text(
        encoding="utf-8"
    )

    print(
        "\n" + final_summary,
        flush=True
    )

    if passed and published:

        print(
            "\nSUCCESS: Ready for Script 29.",
            flush=True
        )

        return 0

    print(
        "\nSTOP: Review archived dataset validation evidence.",
        flush=True
    )

    return 1


if __name__ == "__main__":

    raise SystemExit(main())