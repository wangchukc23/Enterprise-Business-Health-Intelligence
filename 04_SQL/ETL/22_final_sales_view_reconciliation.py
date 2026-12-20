"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE

Stage 4.7.3.6
Script 22 - Final Sales and Customer Management
Technical Certification

Version: 1.0

Objectives
----------
1. Verify previous technical certifications.
2. Verify production database integrity.
3. Independently validate all 20 sales analytical views.
4. Validate all 24 published analytical datasets.
5. Reconcile exported data against database sources.
6. Validate exact monetary minor-unit precision.
7. Independently validate dimensional relationships.
8. Reconcile commercial and operational measures.
9. Assess financial integration limitations.
10. Assess readiness of all 12 proposed sales KPIs.
11. Consolidate outstanding review requirements.
12. Generate final departmental technical certification.

Certification boundary
----------------------
Internal technical certification only.

This script does not establish:
- Final business KPI approval.
- External financial audit certification.
- Confirmed enterprise reporting currency.
- Completed Power BI implementation.
"""

import csv
import json
import sqlite3
import hashlib
import traceback
import time

from pathlib import Path
from datetime import datetime, date, timedelta
from decimal import Decimal, ROUND_HALF_UP, getcontext
from collections import defaultdict, Counter


# ==========================================================
# 1. PROJECT CONFIGURATION
# ==========================================================

getcontext().prec = 100

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DATABASE = (
    ROOT
    / "04_SQL"
    / "Database"
    / "enterprise_business_health.db"
)

VALIDATION = ROOT / "04_SQL" / "Validation"

DOCUMENTATION = ROOT / "09_Documentation"

ANALYTICAL_DIRECTORY = (
    ROOT
    / "02_Data"
    / "Processed"
    / "03_Analytical_Datasets"
    / "02_Sales_Customer_Management"
)

MODEL_DOCUMENT = (
    DOCUMENTATION
    / "Sales_Analytical_Data_Model.md"
)

STANDARDS_DOCUMENT = (
    DOCUMENTATION
    / "Sales_Calculation_Standards.md"
)

FINAL_DOCUMENT = (
    DOCUMENTATION
    / "Sales_Customer_Management_Technical_Certification.md"
)

EXPECTED_DATABASE_HASH = (
    "A5E569601036852E665055562091165D84"
    "D2B1209F49572C193BE2F50CB64264"
)

EXPECTED_BUSINESS_TABLES = 82
EXPECTED_BUSINESS_RECORDS = 2270230
EXPECTED_BUSINESS_ATTRIBUTES = 922
EXPECTED_PRIMARY_KEYS = 82
EXPECTED_FOREIGN_KEYS = 98

EXPECTED_SALES_VIEWS = 20
EXPECTED_FINANCE_VIEWS = 8
EXPECTED_SALES_VIEW_RECORDS = 192157

EXPECTED_DIMENSIONS = 5
EXPECTED_FACTS = 19
EXPECTED_DATASETS = 24

EXPECTED_DIMENSION_RECORDS = 2103
EXPECTED_FACT_RECORDS = 191937
EXPECTED_ANALYTICAL_RECORDS = 194040
EXPECTED_ANALYTICAL_COLUMNS = 453
EXPECTED_ANALYTICAL_CELLS = 4477643

EXPECTED_RELATIONSHIPS = 97
EXPECTED_MONETARY_COLUMNS = 43

EXPECTED_ORDER_VALUE_MINOR = 8750009156
EXPECTED_INVOICE_TOTAL_MINOR = 9272754164

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

START_TIME = time.perf_counter()

ZERO = Decimal("0")
CENT = Decimal("0.01")
QUANTITY_TOLERANCE = Decimal("0.000001")

VALIDATION.mkdir(parents=True, exist_ok=True)
DOCUMENTATION.mkdir(parents=True, exist_ok=True)


# ==========================================================
# 2. OUTPUT CONFIGURATION
# ==========================================================

REPORTS = {
    "prerequisites":
        "266_sales_certification_prerequisites.csv",

    "views":
        "267_sales_final_view_validation.csv",

    "datasets":
        "268_sales_final_dataset_validation.csv",

    "relationships":
        "269_sales_final_relationship_validation.csv",

    "measures":
        "270_sales_final_measure_reconciliation.csv",

    "kpis":
        "271_sales_kpi_readiness_register.csv",

    "reviews":
        "272_sales_final_review_register.csv",

    "controls":
        "273_sales_final_validation_controls.csv",

    "exceptions":
        "274_sales_final_validation_exceptions.csv",

    "summary":
        "275_sales_final_certification_summary.txt",

    "certificate":
        "276_sales_final_certificate.json",

    "log":
        "277_sales_final_certification_execution.log"
}


# ==========================================================
# 3. EXECUTION REGISTERS
# ==========================================================

PREREQUISITES = []
VIEW_VALIDATION = []
DATASET_VALIDATION = []
RELATIONSHIP_VALIDATION = []
MEASURE_RECONCILIATION = []
KPI_READINESS = []
REVIEW_REGISTER = []
CONTROLS = []
EXCEPTIONS = []
LOG = []

DATASETS = {}
DATASET_COLUMNS = {}
DATASET_MANIFEST = {}

CERTIFICATES = {}
EVIDENCE_HASHES = {}
PUBLISHED_HASHES = {}

CONNECTION = None

DATABASE_HASH_BEFORE = None
DATABASE_HASH_AFTER = None

TECHNICAL_PASSED = False

BUSINESS_TABLE_COUNT = 0
BUSINESS_RECORD_COUNT = 0
BUSINESS_ATTRIBUTE_COUNT = 0
PRIMARY_KEY_COUNT = 0
FOREIGN_KEY_COUNT = 0

SALES_VIEW_COUNT = 0
FINANCE_VIEW_COUNT = 0
SALES_VIEW_RECORD_COUNT = 0

DIMENSION_COUNT = 0
FACT_COUNT = 0
DIMENSION_RECORD_COUNT = 0
FACT_RECORD_COUNT = 0

ANALYTICAL_RECORD_COUNT = 0
ANALYTICAL_COLUMN_COUNT = 0
ANALYTICAL_CELL_COUNT = 0

MONETARY_COLUMN_COUNT = 0
MONETARY_VALUE_COUNT = 0
MONETARY_MISMATCH_COUNT = 0

DIRECT_CELL_COMPARISONS = 0
DIRECT_CELL_MISMATCHES = 0

RELATIONSHIP_ORPHANS = 0

FINAL_MEASURE_COMPARISONS = 0
FINAL_MEASURE_MISMATCHES = 0


# ==========================================================
# 4. EXPECTED SALES VIEW INVENTORY
# ==========================================================

EXPECTED_VIEWS = {
    "vw_sales_customer":
        (220, ["CustomerID"]),

    "vw_sales_order_header":
        (5819, ["SalesOrderID"]),

    "vw_sales_order_line":
        (22269, ["SalesOrderLineID"]),

    "vw_sales_invoice_header":
        (20914, ["SalesInvoiceID"]),

    "vw_sales_invoice_line":
        (27933, ["SalesInvoiceLineID"]),

    "vw_sales_shipment_line":
        (27503, ["ShipmentLineID"]),

    "vw_sales_order_fulfilment":
        (22269, ["SalesOrderLineID"]),

    "vw_sales_return_line":
        (637, ["SalesReturnLineID"]),

    "vw_sales_shipment_return_summary":
        (27503, ["ShipmentLineID"]),

    "vw_sales_credit_memo":
        (612, ["CreditMemoID"]),

    "vw_sales_customer_refund":
        (222, ["CustomerRefundID"]),

    "vw_sales_service_billing":
        (439, ["ServiceBillingLineID"]),

    "vw_sales_service_time":
        (2872, ["ServiceTimeEntryID"]),

    "vw_sales_service_engagement_summary":
        (239, ["ServiceEngagementID"]),

    "vw_sales_commission_accrual":
        (27933, ["SalesCommissionAccrualID"]),

    "vw_sales_commission_adjustment":
        (637, ["SalesCommissionAdjustmentID"]),

    "vw_sales_commission_payment":
        (196, ["SalesCommissionPaymentID"]),

    "vw_sales_customer_monthly_activity":
        (
            3868,
            ["CustomerID", "CalendarYear", "CalendarMonth"]
        ),

    "vw_sales_monthly_order_performance":
        (36, ["CalendarYear", "CalendarMonth"]),

    "vw_sales_monthly_invoice_performance":
        (36, ["CalendarYear", "CalendarMonth"])
}


# ==========================================================
# 5. EXPECTED FINANCE VIEW INVENTORY
# ==========================================================

EXPECTED_FINANCE = {
    "vw_fin_account_mapping": 104,
    "vw_fin_journal_classification": 851,
    "vw_fin_general_ledger": 815921,
    "vw_fin_account_activity": 2247,
    "vw_fin_monthly_trial_balance": 38,
    "vw_fin_monthly_income_statement": 38,
    "vw_fin_annual_income_statement": 4,
    "vw_fin_cost_centre_expenses": 396
}


# ==========================================================
# 6. EXPECTED DATASET INVENTORY
# ==========================================================

EXPECTED_DATASET_NAMES = {
    "sales_dim_customer",
    "sales_dim_item",
    "sales_dim_employee",
    "sales_dim_date",
    "sales_dim_reporting_period",

    "sales_fact_order_header",
    "sales_fact_order_line",
    "sales_fact_invoice_header",
    "sales_fact_invoice_line",
    "sales_fact_shipment_line",
    "sales_fact_order_fulfilment",
    "sales_fact_return_line",
    "sales_fact_shipment_return_summary",
    "sales_fact_credit_memo",
    "sales_fact_customer_refund",
    "sales_fact_service_billing",
    "sales_fact_service_time",
    "sales_fact_service_engagement",
    "sales_fact_commission_accrual",
    "sales_fact_commission_adjustment",
    "sales_fact_commission_payment",
    "sales_fact_customer_monthly_activity",
    "sales_fact_monthly_order_performance",
    "sales_fact_monthly_invoice_performance"
}


# ==========================================================
# 7. GENERAL SUPPORT FUNCTIONS
# ==========================================================

def log(message):

    timestamp = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    entry = f"[{timestamp}] {message}"

    LOG.append(entry)

    print(entry, flush=True)


def heading(title):

    log("=" * 78)
    log(title)
    log("=" * 78)


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(chunk)

    return digest.hexdigest().upper()


def quote(identifier):

    return '"' + str(identifier).replace(
        '"', '""'
    ) + '"'


def is_missing(value):

    return (
        value is None
        or str(value).strip() == ""
    )


def truth(value):

    return (
        value is True
        or str(value).strip().lower()
        in {"true", "1", "yes"}
    )


def decimal_value(value):

    if is_missing(value):

        return ZERO

    number = Decimal(str(value))

    if not number.is_finite():

        raise ValueError(
            f"Non-finite numeric value: {value}"
        )

    return number


def minor_value(value):

    if is_missing(value):

        return None

    number = decimal_value(value)

    if number != number.to_integral_value():

        raise ValueError(
            f"Non-integer minor-unit amount: {value}"
        )

    return int(number)


def source_to_minor(value):

    if is_missing(value):

        return None

    number = decimal_value(value)

    rounded = number.quantize(
        CENT,
        rounding=ROUND_HALF_UP
    )

    if number != rounded:

        raise ValueError(
            f"Source amount exceeds certified scale: {value}"
        )

    return int(rounded * 100)


def csv_value(value):

    if value is None:

        return ""

    if isinstance(value, Decimal):

        return format(value, "f")

    return value


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def read_json(path):

    with path.open(
        "r",
        encoding="utf-8-sig"
    ) as file:

        return json.load(file)


def write_csv(path, records):

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fieldnames = list(
        dict.fromkeys(
            key
            for record in records
            for key in record
        )
    )

    if not fieldnames:

        fieldnames = ["Run_ID", "Status"]

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()

        for record in records:

            writer.writerow({
                key: csv_value(value)
                for key, value in record.items()
            })


def check(description, condition, details=""):

    passed = bool(condition)

    CONTROLS.append({
        "Run_ID": RUN_ID,
        "Control": description,
        "Status": "PASS" if passed else "FAIL",
        "Details": str(details)
    })

    log(
        f"{'PASS' if passed else 'FAIL'}: "
        f"{description}"
    )

    if not passed:

        EXCEPTIONS.append({
            "Run_ID": RUN_ID,
            "Severity": "CRITICAL",
            "Category": "Validation control",
            "Description": description,
            "Details": str(details)
        })

    return passed


def require(description, condition, details=""):

    if not check(
        description,
        condition,
        details
    ):

        raise RuntimeError(
            f"{description}: {details}"
        )


def review(category, description, details=""):

    REVIEW_REGISTER.append({
        "Run_ID": RUN_ID,
        "Category": category,
        "Description": description,
        "Details": str(details),
        "Resolution_Status": "OPEN",
        "Business_Approved": False
    })

    EXCEPTIONS.append({
        "Run_ID": RUN_ID,
        "Severity": "REVIEW",
        "Category": category,
        "Description": description,
        "Details": str(details)
    })

    log(f"REVIEW: {description}")


def rows(sql, parameters=()):

    return CONNECTION.execute(
        sql,
        parameters
    ).fetchall()


def scalar(sql, parameters=()):

    result = CONNECTION.execute(
        sql,
        parameters
    ).fetchone()

    return result[0] if result else None


def columns(object_name):

    return [
        record[1]
        for record in rows(
            f"PRAGMA table_info({quote(object_name)})"
        )
    ]


def query_records(sql, parameters=()):

    cursor = CONNECTION.execute(
        sql,
        parameters
    )

    fieldnames = [
        item[0]
        for item in cursor.description
    ]

    return [
        dict(zip(fieldnames, record))
        for record in cursor
    ]


def record_key(record, key_columns):

    return tuple(
        None
        if is_missing(record[column])
        else str(record[column])
        for column in key_columns
    )


def index_records(records, key_columns):

    result = {}

    for record in records:

        key = record_key(
            record,
            key_columns
        )

        if key in result:

            raise ValueError(
                f"Duplicate analytical key: {key}"
            )

        result[key] = record

    return result


def sum_field(dataset, column):

    return sum(
        (
            decimal_value(record[column])
            for record in DATASETS[dataset]
        ),
        ZERO
    )


def sum_source_minor(table, column):

    total = 0

    for value, in CONNECTION.execute(
        f"SELECT {quote(column)} "
        f"FROM {quote(table)}"
    ):

        total += source_to_minor(value) or 0

    return total


def safe_relative_path(base, relative):

    base = base.resolve()

    result = (base / relative).resolve()

    if not result.is_relative_to(base):

        raise ValueError(
            f"Unsafe relative path: {relative}"
        )

    return result


# ==========================================================
# 8. CERTIFICATION EVIDENCE FUNCTIONS
# ==========================================================

def verify_evidence(path, expected_hash=None):

    require(
        f"Evidence exists: {path.name}",
        path.is_file()
    )

    actual_hash = sha256_file(path)

    if expected_hash is not None:

        require(
            f"Evidence checksum: {path.name}",
            actual_hash == str(expected_hash).upper()
        )

    EVIDENCE_HASHES[str(path)] = actual_hash

    return actual_hash


def verify_certificate(
    filename,
    required_flags,
    expected_values=None
):

    path = VALIDATION / filename

    actual_hash = verify_evidence(path)

    certificate = read_json(path)

    CERTIFICATES[filename] = certificate

    for flag in required_flags:

        require(
            f"{filename}: {flag}",
            certificate.get(flag) is True
        )

    if expected_values:

        for field, expected in expected_values.items():

            require(
                f"{filename}: {field}",
                certificate.get(field) == expected,
                (
                    f"Expected={expected}; "
                    f"Actual={certificate.get(field)}"
                )
            )

    PREREQUISITES.append({
        "Run_ID": RUN_ID,
        "Evidence_File": filename,
        "Previous_Run_ID": certificate.get("Run_ID"),
        "Previous_Status": certificate.get("Status"),
        "SHA256": actual_hash,
        "Technical_Status": "PASS"
    })

    return certificate


def verify_report_register(
    certificate,
    register_name
):

    register = certificate.get(
        register_name,
        {}
    )

    require(
        f"{register_name}: evidence register available",
        isinstance(register, dict)
        and len(register) > 0
    )

    for filename, expected_hash in register.items():

        path = VALIDATION / Path(filename).name

        verify_evidence(
            path,
            expected_hash
        )


# ==========================================================
# 9. MEASURE RECONCILIATION FUNCTIONS
# ==========================================================

def reconcile(
    measure,
    source_value,
    analytical_value,
    scope,
    tolerance=ZERO
):

    global FINAL_MEASURE_COMPARISONS
    global FINAL_MEASURE_MISMATCHES

    source_value = decimal_value(source_value)

    analytical_value = decimal_value(
        analytical_value
    )

    difference = (
        analytical_value - source_value
    )

    passed = abs(difference) <= tolerance

    FINAL_MEASURE_COMPARISONS += 1

    if not passed:

        FINAL_MEASURE_MISMATCHES += 1

    check(
        measure,
        passed,
        (
            f"Source={source_value}; "
            f"Analytical={analytical_value}; "
            f"Difference={difference}"
        )
    )

    MEASURE_RECONCILIATION.append({
        "Run_ID": RUN_ID,
        "Measure": measure,
        "Source_Value": source_value,
        "Analytical_Value": analytical_value,
        "Difference": difference,
        "Tolerance": tolerance,
        "Interpretation": scope,
        "Status": "PASS" if passed else "FAIL"
    })


def reconcile_groups(
    description,
    source_groups,
    analytical_groups,
    scope,
    tolerance=ZERO
):

    global FINAL_MEASURE_COMPARISONS
    global FINAL_MEASURE_MISMATCHES

    all_keys = (
        set(source_groups)
        | set(analytical_groups)
    )

    mismatches = 0

    for key in all_keys:

        source_value = decimal_value(
            source_groups.get(key, ZERO)
        )

        analytical_value = decimal_value(
            analytical_groups.get(key, ZERO)
        )

        FINAL_MEASURE_COMPARISONS += 1

        if abs(
            source_value - analytical_value
        ) > tolerance:

            mismatches += 1

    FINAL_MEASURE_MISMATCHES += mismatches

    same_keys = (
        set(source_groups)
        == set(analytical_groups)
    )

    check(
        description,
        mismatches == 0 and same_keys,
        (
            f"Groups={len(all_keys)}; "
            f"Mismatches={mismatches}; "
            f"Key sets match={same_keys}"
        )
    )

    MEASURE_RECONCILIATION.append({
        "Run_ID": RUN_ID,
        "Measure": description,
        "Source_Value": len(source_groups),
        "Analytical_Value": len(analytical_groups),
        "Difference": mismatches,
        "Tolerance": tolerance,
        "Interpretation": scope,
        "Status": (
            "PASS"
            if mismatches == 0 and same_keys
            else "FAIL"
        )
    })


# ==========================================================
# 10. MAIN EXECUTION
# ==========================================================

try:

    heading(
        "SCRIPT 22 - FINAL SALES TECHNICAL CERTIFICATION"
    )

    log(f"Run ID: {RUN_ID}")

    # ------------------------------------------------------
    # 10.1 Project and database prerequisites
    # ------------------------------------------------------

    require(
        "Project root exists",
        ROOT.is_dir()
    )

    require(
        "Production database exists",
        DATABASE.is_file()
    )

    require(
        "Published sales analytical directory exists",
        ANALYTICAL_DIRECTORY.is_dir()
    )

    DATABASE_HASH_BEFORE = sha256_file(
        DATABASE
    )

    require(
        "Certified production database checksum",
        DATABASE_HASH_BEFORE
        == EXPECTED_DATABASE_HASH
    )

    # ------------------------------------------------------
    # 10.2 Verify production promotion certificate
    # ------------------------------------------------------

    heading(
        "PREVIOUS CERTIFICATION VERIFICATION"
    )

    recovery = verify_certificate(
        "237_sales_recovery_certificate.json",

        [
            "Production_Promotion_Passed",
            "Stage_4_7_3_3_Technically_Completed",
            "Ready_For_Sales_Precision_Validation"
        ],

        {
            "Production_SHA256_After":
                DATABASE_HASH_BEFORE,

            "Business_Tables": 82,
            "Business_Records": 2270230,
            "Business_Attributes": 922,
            "Primary_Keys": 82,
            "Foreign_Keys": 98,
            "Financial_Views": 8,
            "Sales_Views": 20,
            "Critical_Exceptions": 0,
            "Validation_Controls_Failed": 0
        }
    )

    verify_report_register(
        recovery,
        "Recovery_Report_SHA256"
    )

    # ------------------------------------------------------
    # 10.3 Verify precision certificate
    # ------------------------------------------------------

    precision = verify_certificate(
        "254_sales_precision_certificate.json",

        [
            "Technical_Validation_Passed",
            "Stage_4_7_3_4_Technically_Completed",
            "Ready_For_Sales_Analytical_Dataset_Preparation",
            "Production_Unchanged"
        ],

        {
            "Production_SHA256_After":
                DATABASE_HASH_BEFORE,

            "Monetary_Fields_Validated": 42,
            "Monetary_Values_Validated": 390748,
            "Monetary_Precision_Mismatches": 0,
            "Sales_Orders_Assessed": 5819,
            "Sales_Invoices_Assessed": 20914,
            "Sales_Calculation_Standards": 12,
            "Validation_Controls_Failed": 0,
            "Critical_Exceptions": 0
        }
    )

    verify_report_register(
        precision,
        "Validation_Report_SHA256"
    )

    require(
        "Precision certificate recovery lineage",
        precision.get("Recovery_Run_ID")
        == recovery.get("Run_ID")
    )

    # ------------------------------------------------------
    # 10.4 Verify analytical preparation certificate
    # ------------------------------------------------------

    preparation = verify_certificate(
        "264_sales_dataset_preparation_certificate.json",

        [
            "Technical_Validation_Passed",
            "Stage_4_7_3_5_Technically_Completed",
            "Ready_For_Final_Sales_Technical_Certification",
            "Dataset_Publication_Completed",
            "Production_Unchanged"
        ],

        {
            "Production_SHA256_After":
                DATABASE_HASH_BEFORE,

            "Dimensions": 5,
            "Fact_Tables": 19,
            "Total_Analytical_Datasets": 24,
            "Dimension_Records": 2103,
            "Fact_Records": 191937,
            "Total_Analytical_Records": 194040,
            "Total_Analytical_Columns": 453,
            "Total_Analytical_Cells": 4477643,
            "Monetary_Minor_Unit_Columns": 43,
            "Relationships_Validated": 97,
            "Failed_Relationships": 0,
            "Relationship_Orphans": 0,
            "Failed_Reconciliations": 0,
            "Validation_Controls_Assessed": 720,
            "Validation_Controls_Passed": 720,
            "Validation_Controls_Failed": 0,
            "Critical_Exceptions": 0
        }
    )

    verify_report_register(
        preparation,
        "Validation_Report_SHA256"
    )

    require(
        "Dataset preparation certificate lineage",
        preparation.get("Previous_Precision_Run_ID")
        == precision.get("Run_ID")
    )

    require(
        "Dataset preparation certificate identifies current run",
        bool(preparation.get("Run_ID"))
    )

    verify_evidence(
        MODEL_DOCUMENT,
        preparation.get("Model_Document_SHA256")
    )

    verify_evidence(
        STANDARDS_DOCUMENT,
        precision.get("Calculation_Standards_SHA256")
    )

    # ------------------------------------------------------
    # 10.5 Verify previous control reports
    # ------------------------------------------------------

    heading(
        "PREVIOUS VALIDATION CONTROL RECONCILIATION"
    )

    control_sources = [
        (
            "251_sales_precision_validation_controls.csv",
            precision
        ),
        (
            "261_sales_dataset_validation_controls.csv",
            preparation
        )
    ]

    for filename, certificate in control_sources:

        previous_controls = read_csv(
            VALIDATION / filename
        )

        # Validate the actual schema of each historical report.
        # Script 20 uses Passed=True/False.
        # Script 21 uses Status=PASS/FAIL.

        require(
            f"{filename}: previous controls available",
            bool(previous_controls)
        )

        expected_status_column = {
            "251_sales_precision_validation_controls.csv": "Passed",
            "261_sales_dataset_validation_controls.csv": "Status"
        }[filename]

        require(
            f"{filename}: expected status column available",
            all(
                expected_status_column in record
                for record in previous_controls
            )
        )

        require(
            f"{filename}: run identifier column available",
            all(
                "Run_ID" in record
                for record in previous_controls
            )
        )

        status_values = [
            str(record[expected_status_column]).strip().upper()
            for record in previous_controls
        ]

        if expected_status_column == "Passed":

            valid_statuses = {"TRUE", "FALSE"}
            pass_value = "TRUE"
            fail_value = "FALSE"

        else:

            valid_statuses = {"PASS", "FAIL"}
            pass_value = "PASS"
            fail_value = "FAIL"

        require(
            f"{filename}: recognised validation status values",
            all(
                value in valid_statuses
                for value in status_values
            )
        )

        passed = sum(
            value == pass_value
            for value in status_values
        )

        failed = sum(
            value == fail_value
            for value in status_values
        )

        require(
            f"{filename}: all controls classified",
            passed + failed == len(previous_controls)
        )

        require(
            f"{filename}: failed control count agrees with certificate",
            failed == certificate["Validation_Controls_Failed"]
        )

        require(
            f"{filename}: all assessed controls passed",
            passed == len(previous_controls)
        )

        require(
            f"{filename}: control count",
            len(previous_controls)
            == certificate["Validation_Controls_Assessed"]
        )

        require(
            f"{filename}: passed controls",
            passed
            == certificate["Validation_Controls_Passed"]
        )

        require(
            f"{filename}: no failed controls",
            failed == 0
        )

        require(
            f"{filename}: consistent run lineage",
            all(
                record["Run_ID"] == certificate["Run_ID"]
                for record in previous_controls
            )
        )

    # ------------------------------------------------------
    # 10.6 Open production database read-only
    # ------------------------------------------------------

    heading(
        "ENTERPRISE DATABASE INTEGRITY"
    )

    CONNECTION = sqlite3.connect(
        DATABASE.resolve().as_uri()
        + "?mode=ro",
        uri=True
    )

    CONNECTION.execute(
        "PRAGMA query_only = ON"
    )

    require(
        "Read-only query protection enabled",
        scalar("PRAGMA query_only") == 1
    )

    require(
        "SQLite integrity check",
        rows("PRAGMA integrity_check") == [("ok",)]
    )

    require(
        "No foreign key violations",
        len(rows("PRAGMA foreign_key_check")) == 0
    )

    all_tables = [
        record[0]
        for record in rows("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """)
    ]

    audit_tables = [
        table
        for table in all_tables
        if table.startswith("audit_")
    ]

    business_tables = [
        table
        for table in all_tables
        if not table.startswith("audit_")
    ]

    BUSINESS_TABLE_COUNT = len(
        business_tables
    )

    require(
        "Enterprise business table count",
        BUSINESS_TABLE_COUNT
        == EXPECTED_BUSINESS_TABLES
    )

    require(
        "Enterprise audit table count",
        len(audit_tables) == 3
    )

    for table in business_tables:

        table_info = rows(
            f"PRAGMA table_info({quote(table)})"
        )

        foreign_keys = rows(
            f"PRAGMA foreign_key_list({quote(table)})"
        )

        record_count = scalar(
            f"SELECT COUNT(*) FROM {quote(table)}"
        )

        BUSINESS_RECORD_COUNT += record_count

        BUSINESS_ATTRIBUTE_COUNT += len(
            table_info
        )

        PRIMARY_KEY_COUNT += int(
            any(
                record[5] > 0
                for record in table_info
            )
        )

        FOREIGN_KEY_COUNT += len({
            record[0]
            for record in foreign_keys
        })

    require(
        "Enterprise business record count",
        BUSINESS_RECORD_COUNT
        == EXPECTED_BUSINESS_RECORDS
    )

    require(
        "Enterprise business attribute count",
        BUSINESS_ATTRIBUTE_COUNT
        == EXPECTED_BUSINESS_ATTRIBUTES
    )

    require(
        "Enterprise primary key count",
        PRIMARY_KEY_COUNT
        == EXPECTED_PRIMARY_KEYS
    )

    require(
        "Enterprise foreign key count",
        FOREIGN_KEY_COUNT
        == EXPECTED_FOREIGN_KEYS
    )

    # ------------------------------------------------------
    # 10.7 Validate analytical view inventory
    # ------------------------------------------------------

    heading(
        "SALES AND FINANCE VIEW INVENTORY"
    )

    actual_views = {
        record[0]
        for record in rows("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
        """)
    }

    sales_views = {
        name
        for name in actual_views
        if name.startswith("vw_sales_")
    }

    finance_views = {
        name
        for name in actual_views
        if name.startswith("vw_fin_")
    }

    SALES_VIEW_COUNT = len(sales_views)

    FINANCE_VIEW_COUNT = len(finance_views)

    require(
        "Expected sales view inventory",
        sales_views == set(EXPECTED_VIEWS)
    )

    require(
        "Expected finance view inventory",
        finance_views == set(EXPECTED_FINANCE)
    )

    require(
        "Total analytical view count",
        len(actual_views) == 28
    )

    for view, expected in EXPECTED_FINANCE.items():

        actual = scalar(
            f"SELECT COUNT(*) FROM {quote(view)}"
        )

        require(
            f"{view}: preserved record count",
            actual == expected
        )

        VIEW_VALIDATION.append({
            "Run_ID": RUN_ID,
            "Department": "Finance and Accounting",
            "View": view,
            "Expected_Records": expected,
            "Actual_Records": actual,
            "Technical_Status": "PASS"
        })

    # ------------------------------------------------------
    # 10.8 Independently validate all sales view grains
    # ------------------------------------------------------

    heading(
        "INDEPENDENT SALES VIEW GRAIN VALIDATION"
    )

    for view, configuration in EXPECTED_VIEWS.items():

        expected_count, key_columns = configuration

        actual_count = scalar(
            f"SELECT COUNT(*) FROM {quote(view)}"
        )

        SALES_VIEW_RECORD_COUNT += actual_count

        require(
            f"{view}: expected record count",
            actual_count == expected_count
        )

        view_columns = columns(view)

        require(
            f"{view}: expected grain columns",
            all(
                key in view_columns
                for key in key_columns
            )
        )

        key_expression = ", ".join(
            map(quote, key_columns)
        )

        duplicate_count = scalar(
            f"""
            SELECT COUNT(*)
            FROM (
                SELECT {key_expression}
                FROM {quote(view)}
                GROUP BY {key_expression}
                HAVING COUNT(*) > 1
            )
            """
        )

        missing_expression = " OR ".join(
            (
                f"{quote(key)} IS NULL "
                f"OR TRIM(CAST({quote(key)} AS TEXT)) = ''"
            )
            for key in key_columns
        )

        missing_count = scalar(
            f"""
            SELECT COUNT(*)
            FROM {quote(view)}
            WHERE {missing_expression}
            """
        )

        require(
            f"{view}: unique analytical grain",
            duplicate_count == 0
        )

        require(
            f"{view}: no missing grain identifiers",
            missing_count == 0
        )

        VIEW_VALIDATION.append({
            "Run_ID": RUN_ID,
            "Department": "Sales and Customer Management",
            "View": view,
            "Expected_Records": expected_count,
            "Actual_Records": actual_count,
            "Grain": "|".join(key_columns),
            "Duplicate_Grains": duplicate_count,
            "Missing_Grains": missing_count,
            "Column_Count": len(view_columns),
            "Technical_Status": "PASS"
        })

    require(
        "Total sales analytical view records",
        SALES_VIEW_RECORD_COUNT
        == EXPECTED_SALES_VIEW_RECORDS
    )

    # ------------------------------------------------------
    # 10.9 Load published dataset manifest
    # ------------------------------------------------------

    heading(
        "PUBLISHED ANALYTICAL DATASET INVENTORY"
    )

    manifest = read_csv(
        VALIDATION
        / "256_sales_analytical_dataset_manifest.csv"
    )

    require(
        "Published dataset manifest contains 24 records",
        len(manifest) == EXPECTED_DATASETS
    )

    require(
        "Expected published dataset names",
        {
            record["Dataset"]
            for record in manifest
        }
        == EXPECTED_DATASET_NAMES
    )

    require(
        "Dataset manifest run lineage",
        all(
            record["Run_ID"] == preparation["Run_ID"]
            for record in manifest
        )
    )

    certificate_hashes = preparation.get(
        "Analytical_Dataset_SHA256",
        {}
    )

    require(
        "Published dataset checksum register",
        len(certificate_hashes)
        == EXPECTED_DATASETS
    )

    require(
        "Manifest and certificate path inventories agree",
        {
            Path(record["Relative_Path"]).as_posix()
            for record in manifest
        }
        ==
        {
            Path(path).as_posix()
            for path in certificate_hashes
        }
    )

    expected_paths = {
        safe_relative_path(
            ANALYTICAL_DIRECTORY,
            record["Relative_Path"]
        )
        for record in manifest
    }

    actual_paths = {
        path.resolve()
        for path in ANALYTICAL_DIRECTORY.rglob("*.csv")
    }

    require(
        "Published CSV inventory contains no missing or extra files",
        actual_paths == expected_paths
    )

    # ------------------------------------------------------
    # 10.10 Independently validate published CSV files
    # ------------------------------------------------------

    heading(
        "PUBLISHED DATASET CHECKSUM AND GRAIN VALIDATION"
    )

    for entry in manifest:

        name = entry["Dataset"]

        path = safe_relative_path(
            ANALYTICAL_DIRECTORY,
            entry["Relative_Path"]
        )

        require(
            f"{name}: published file exists",
            path.is_file()
        )

        actual_hash = sha256_file(path)

        require(
            f"{name}: manifest checksum",
            actual_hash == entry["SHA256"].upper()
        )

        require(
            f"{name}: certificate checksum",
            actual_hash
            == certificate_hashes[
                entry["Relative_Path"]
            ].upper()
        )

        PUBLISHED_HASHES[str(path)] = actual_hash

        records = read_csv(path)

        expected_records = int(
            entry["Record_Count"]
        )

        expected_columns = int(
            entry["Column_Count"]
        )

        require(
            f"{name}: record count",
            len(records) == expected_records
        )

        require(
            f"{name}: nonempty analytical dataset",
            bool(records)
        )

        fieldnames = list(records[0])

        require(
            f"{name}: column count",
            len(fieldnames) == expected_columns
        )

        key_columns = entry[
            "Primary_Key"
        ].split("|")

        keys = [
            record_key(record, key_columns)
            for record in records
        ]

        missing_keys = sum(
            any(value is None for value in key)
            for key in keys
        )

        duplicate_keys = (
            len(keys) - len(set(keys))
        )

        require(
            f"{name}: no missing analytical keys",
            missing_keys == 0
        )

        require(
            f"{name}: no duplicate analytical keys",
            duplicate_keys == 0
        )

        monetary_columns = [
            column
            for column in fieldnames
            if column.endswith("Minor")
        ]

        MONETARY_COLUMN_COUNT += len(
            monetary_columns
        )

        require(
            f"{name}: monetary column inventory",
            len(monetary_columns)
            == int(entry["Monetary_Columns"])
        )

        dataset_monetary_values = 0
        dataset_monetary_errors = 0

        for column in monetary_columns:

            for record in records:

                if is_missing(record[column]):

                    continue

                dataset_monetary_values += 1

                try:

                    minor_value(record[column])

                except Exception:

                    dataset_monetary_errors += 1

        MONETARY_VALUE_COUNT += (
            dataset_monetary_values
        )

        MONETARY_MISMATCH_COUNT += (
            dataset_monetary_errors
        )

        require(
            f"{name}: exact integer monetary storage",
            dataset_monetary_errors == 0
        )

        DATASETS[name] = records

        DATASET_COLUMNS[name] = fieldnames

        DATASET_MANIFEST[name] = entry

        ANALYTICAL_RECORD_COUNT += len(records)

        ANALYTICAL_COLUMN_COUNT += len(fieldnames)

        ANALYTICAL_CELL_COUNT += (
            len(records) * len(fieldnames)
        )

        if entry["Dataset_Type"] == "Dimension":

            DIMENSION_COUNT += 1

            DIMENSION_RECORD_COUNT += len(records)

        elif entry["Dataset_Type"] == "Fact":

            FACT_COUNT += 1

            FACT_RECORD_COUNT += len(records)

        else:

            raise ValueError(
                f"Unexpected dataset type: {name}"
            )

        DATASET_VALIDATION.append({
            "Run_ID": RUN_ID,
            "Dataset": name,
            "Dataset_Type": entry["Dataset_Type"],
            "Source": entry["Source"],
            "Record_Count": len(records),
            "Column_Count": len(fieldnames),
            "Cell_Count": len(records) * len(fieldnames),
            "Missing_Keys": missing_keys,
            "Duplicate_Keys": duplicate_keys,
            "Monetary_Columns": len(monetary_columns),
            "Monetary_Values": dataset_monetary_values,
            "Monetary_Storage_Errors":
                dataset_monetary_errors,
            "SHA256": actual_hash,
            "Technical_Status": "PASS"
        })

    require(
        "Five analytical dimensions",
        DIMENSION_COUNT == EXPECTED_DIMENSIONS
    )

    require(
        "Nineteen analytical facts",
        FACT_COUNT == EXPECTED_FACTS
    )

    require(
        "Dimension record total",
        DIMENSION_RECORD_COUNT
        == EXPECTED_DIMENSION_RECORDS
    )

    require(
        "Fact record total",
        FACT_RECORD_COUNT
        == EXPECTED_FACT_RECORDS
    )

    require(
        "Total analytical record count",
        ANALYTICAL_RECORD_COUNT
        == EXPECTED_ANALYTICAL_RECORDS
    )

    require(
        "Total analytical column count",
        ANALYTICAL_COLUMN_COUNT
        == EXPECTED_ANALYTICAL_COLUMNS
    )

    require(
        "Total analytical cell count",
        ANALYTICAL_CELL_COUNT
        == EXPECTED_ANALYTICAL_CELLS
    )

    require(
        "Total monetary minor-unit column count",
        MONETARY_COLUMN_COUNT
        == EXPECTED_MONETARY_COLUMNS
    )

    # ------------------------------------------------------
    # 10.11 Independently reconcile database and CSV cells
    # ------------------------------------------------------

    heading(
        "DATABASE-TO-DATASET CELL RECONCILIATION"
    )

    for name, records in DATASETS.items():

        entry = DATASET_MANIFEST[name]

        source = entry["Source"]

        if source not in (
            set(EXPECTED_VIEWS)
            | {"Item", "Employee"}
        ):

            continue

        source_columns = set(
            columns(source)
        )

        direct_columns = [
            column
            for column in DATASET_COLUMNS[name]
            if column in source_columns
        ]

        key_columns = entry[
            "Primary_Key"
        ].split("|")

        require(
            f"{name}: direct source key coverage",
            all(
                key in direct_columns
                for key in key_columns
            )
        )

        select_expression = ", ".join(
            map(quote, direct_columns)
        )

        source_records = query_records(
            f"SELECT {select_expression} "
            f"FROM {quote(source)}"
        )

        source_index = index_records(
            source_records,
            key_columns
        )

        exported_index = index_records(
            records,
            key_columns
        )

        require(
            f"{name}: source and exported key sets",
            set(source_index)
            == set(exported_index)
        )

        compared_cells = 0
        mismatched_cells = 0

        for key, source_record in source_index.items():

            exported_record = exported_index[key]

            for column in direct_columns:

                compared_cells += 1

                expected = source_record[column]

                actual = exported_record[column]

                if column.endswith("Minor"):

                    matches = (
                        minor_value(expected)
                        == minor_value(actual)
                    )

                else:

                    matches = (
                        str(csv_value(expected))
                        == actual
                    )

                if not matches:

                    mismatched_cells += 1

        DIRECT_CELL_COMPARISONS += compared_cells

        DIRECT_CELL_MISMATCHES += mismatched_cells

        require(
            f"{name}: direct source cell reconciliation",
            mismatched_cells == 0,
            (
                f"Compared={compared_cells}; "
                f"Mismatches={mismatched_cells}"
            )
        )

        # Validate the derived reporting-period key.

        if "ReportingPeriodKey" in DATASET_COLUMNS[name]:

            if {
                "CalendarYear",
                "CalendarMonth"
            }.issubset(DATASET_COLUMNS[name]):

                period_errors = 0

                for record in records:

                    expected_period = (
                        f"{int(record['CalendarYear']):04d}-"
                        f"{int(record['CalendarMonth']):02d}"
                    )

                    if (
                        record["ReportingPeriodKey"]
                        != expected_period
                    ):

                        period_errors += 1

                require(
                    f"{name}: derived reporting-period key",
                    period_errors == 0
                )

    # ------------------------------------------------------
    # 10.12 Independently validate calendar dimension
    # ------------------------------------------------------

    heading(
        "CALENDAR AND REPORTING PERIOD VALIDATION"
    )

    calendar = DATASETS["sales_dim_date"]

    actual_dates = sorted(
        date.fromisoformat(record["Date"])
        for record in calendar
    )

    expected_days = (
        actual_dates[-1] - actual_dates[0]
    ).days + 1

    require(
        "Calendar dimension has continuous daily coverage",
        expected_days == len(actual_dates)
    )

    calendar_errors = 0

    for record in calendar:

        current = date.fromisoformat(
            record["Date"]
        )

        quarter = (
            (current.month - 1) // 3 + 1
        )

        conditions = [
            record["DateKey"] == current.isoformat(),

            int(record["CalendarYear"])
            == current.year,

            int(record["CalendarMonth"])
            == current.month,

            int(record["CalendarQuarter"])
            == quarter,

            int(record["DayOfMonth"])
            == current.day,

            int(record["DayOfWeekNumber"])
            == current.isoweekday(),

            record["ReportingPeriodKey"]
            == current.strftime("%Y-%m"),

            int(record["YearMonthSort"])
            == current.year * 100 + current.month
        ]

        if not all(conditions):

            calendar_errors += 1

    require(
        "Derived calendar attributes reconcile",
        calendar_errors == 0
    )

    observed_periods = {
        record["ReportingPeriodKey"]

        for name, records in DATASETS.items()

        if DATASET_MANIFEST[name]["Dataset_Type"]
        == "Fact"

        for record in records

        if "ReportingPeriodKey" in record

        and not is_missing(
            record["ReportingPeriodKey"]
        )
    }

    period_dimension = {
        record["ReportingPeriodKey"]
        for record in DATASETS[
            "sales_dim_reporting_period"
        ]
    }

    require(
        "Reporting-period dimension matches observed fact periods",
        observed_periods == period_dimension
    )

    period_errors = 0

    for record in DATASETS[
        "sales_dim_reporting_period"
    ]:

        year, month = map(
            int,
            record["ReportingPeriodKey"].split("-")
        )

        month_start = date(
            year,
            month,
            1
        )

        next_month = (
            date(year + 1, 1, 1)
            if month == 12
            else date(year, month + 1, 1)
        )

        month_end = (
            next_month - timedelta(days=1)
        )

        if (
            record["PeriodStartDate"]
            != month_start.isoformat()

            or record["PeriodEndDate"]
            != month_end.isoformat()

            or int(record["CalendarYear"]) != year

            or int(record["CalendarMonth"]) != month
        ):

            period_errors += 1

    require(
        "Reporting-period boundaries reconcile",
        period_errors == 0
    )

    # ------------------------------------------------------
    # 10.13 Revalidate all dimensional relationships
    # ------------------------------------------------------

    heading(
        "INDEPENDENT DIMENSIONAL RELATIONSHIP VALIDATION"
    )

    relationship_register = read_csv(
        VALIDATION
        / "258_sales_dimensional_relationships.csv"
    )

    require(
        "Expected dimensional relationship inventory",
        len(relationship_register)
        == EXPECTED_RELATIONSHIPS
    )

    relationship_signatures = set()

    for entry in relationship_register:

        parent = entry["Parent_Dataset"]

        child = entry["Child_Dataset"]

        parent_key = entry["Parent_Key"]

        child_key = entry["Child_Key"]

        signature = (
            parent,
            parent_key,
            child,
            child_key
        )

        require(
            f"Unique relationship: {signature}",
            signature not in relationship_signatures
        )

        relationship_signatures.add(signature)

        parent_records = DATASETS[parent]

        child_records = DATASETS[child]

        parent_values = [
            record[parent_key]
            for record in parent_records
            if not is_missing(record[parent_key])
        ]

        parent_set = set(parent_values)

        require(
            f"{parent}.{parent_key}: unique parent keys",
            len(parent_values) == len(parent_set)
        )

        matched = 0
        nulls = 0
        orphans = 0

        for record in child_records:

            value = record[child_key]

            if is_missing(value):

                nulls += 1

            elif value not in parent_set:

                orphans += 1

            else:

                matched += 1

        RELATIONSHIP_ORPHANS += orphans

        optional = truth(
            entry["Optional_Key"]
        )

        passed = (
            orphans == 0
            and (optional or nulls == 0)
        )

        require(
            f"Relationship integrity: {child}.{child_key}",
            passed
        )

        require(
            f"Relationship counts: {child}.{child_key}",
            (
                matched == int(entry["Matched_Records"])

                and nulls == int(entry["Null_Records"])

                and orphans == int(entry["Orphan_Records"])

                and len(child_records)
                == int(entry["Child_Records"])
            )
        )

        RELATIONSHIP_VALIDATION.append({
            "Run_ID": RUN_ID,
            "Parent_Dataset": parent,
            "Parent_Key": parent_key,
            "Child_Dataset": child,
            "Child_Key": child_key,
            "Matched_Records": matched,
            "Null_Records": nulls,
            "Orphan_Records": orphans,
            "Optional_Key": optional,
            "Active_Recommended":
                entry["Active_Recommended"],
            "Technical_Status": "PASS",
            "PowerBI_Implemented": False
        })

    require(
        "No dimensional relationship orphans",
        RELATIONSHIP_ORPHANS == 0
    )

    # ------------------------------------------------------
    # 10.14 Independent source monetary validation
    # ------------------------------------------------------

    heading(
        "INDEPENDENT COMMERCIAL MONETARY RECONCILIATION"
    )

    monetary_mappings = [
        (
            "Customer",
            "CreditLimit",
            "sales_dim_customer",
            "CreditLimitMinor",
            "CustomerID"
        ),
        (
            "SalesOrder",
            "OrderTotal",
            "sales_fact_order_header",
            "OrderTotalMinor",
            "SalesOrderID"
        ),
        (
            "SalesOrderLine",
            "BaseListPrice",
            "sales_fact_order_line",
            "BaseListPriceMinor",
            "SalesOrderLineID"
        ),
        (
            "SalesOrderLine",
            "UnitPrice",
            "sales_fact_order_line",
            "UnitPriceMinor",
            "SalesOrderLineID"
        ),
        (
            "SalesOrderLine",
            "LineTotal",
            "sales_fact_order_line",
            "LineTotalMinor",
            "SalesOrderLineID"
        ),
        (
            "SalesInvoice",
            "SubTotal",
            "sales_fact_invoice_header",
            "SubTotalMinor",
            "SalesInvoiceID"
        ),
        (
            "SalesInvoice",
            "FreightAmount",
            "sales_fact_invoice_header",
            "FreightAmountMinor",
            "SalesInvoiceID"
        ),
        (
            "SalesInvoice",
            "TaxAmount",
            "sales_fact_invoice_header",
            "TaxAmountMinor",
            "SalesInvoiceID"
        ),
        (
            "SalesInvoice",
            "GrandTotal",
            "sales_fact_invoice_header",
            "GrandTotalMinor",
            "SalesInvoiceID"
        ),
        (
            "SalesInvoiceLine",
            "BaseListPrice",
            "sales_fact_invoice_line",
            "BaseListPriceMinor",
            "SalesInvoiceLineID"
        ),
        (
            "SalesInvoiceLine",
            "UnitPrice",
            "sales_fact_invoice_line",
            "UnitPriceMinor",
            "SalesInvoiceLineID"
        ),
        (
            "SalesInvoiceLine",
            "LineTotal",
            "sales_fact_invoice_line",
            "LineTotalMinor",
            "SalesInvoiceLineID"
        ),
        (
            "ShipmentLine",
            "ExtendedStandardCost",
            "sales_fact_shipment_line",
            "ExtendedStandardCostMinor",
            "ShipmentLineID"
        ),
        (
            "SalesReturnLine",
            "ExtendedStandardCost",
            "sales_fact_return_line",
            "ExtendedStandardCostMinor",
            "SalesReturnLineID"
        ),
        (
            "CreditMemo",
            "SubTotal",
            "sales_fact_credit_memo",
            "SubTotalMinor",
            "CreditMemoID"
        ),
        (
            "CreditMemo",
            "FreightCreditAmount",
            "sales_fact_credit_memo",
            "FreightCreditAmountMinor",
            "CreditMemoID"
        ),
        (
            "CreditMemo",
            "TaxAmount",
            "sales_fact_credit_memo",
            "TaxAmountMinor",
            "CreditMemoID"
        ),
        (
            "CreditMemo",
            "GrandTotal",
            "sales_fact_credit_memo",
            "GrandTotalMinor",
            "CreditMemoID"
        ),
        (
            "CustomerRefund",
            "Amount",
            "sales_fact_customer_refund",
            "AmountMinor",
            "CustomerRefundID"
        ),
        (
            "ServiceBillingLine",
            "HourlyRate",
            "sales_fact_service_billing",
            "HourlyRateMinor",
            "ServiceBillingLineID"
        ),
        (
            "ServiceBillingLine",
            "LineAmount",
            "sales_fact_service_billing",
            "LineAmountMinor",
            "ServiceBillingLineID"
        ),
        (
            "ServiceTimeEntry",
            "CostRateUsed",
            "sales_fact_service_time",
            "CostRateUsedMinor",
            "ServiceTimeEntryID"
        ),
        (
            "ServiceTimeEntry",
            "ExtendedCost",
            "sales_fact_service_time",
            "ExtendedCostMinor",
            "ServiceTimeEntryID"
        ),
        (
            "ServiceEngagement",
            "HourlyRate",
            "sales_fact_service_engagement",
            "HourlyRateMinor",
            "ServiceEngagementID"
        ),
        (
            "SalesCommissionAccrual",
            "CommissionBaseAmount",
            "sales_fact_commission_accrual",
            "CommissionBaseAmountMinor",
            "SalesCommissionAccrualID"
        ),
        (
            "SalesCommissionAccrual",
            "CommissionAmount",
            "sales_fact_commission_accrual",
            "CommissionAmountMinor",
            "SalesCommissionAccrualID"
        ),
        (
            "SalesCommissionAdjustment",
            "CommissionBaseReductionAmount",
            "sales_fact_commission_adjustment",
            "CommissionBaseReductionAmountMinor",
            "SalesCommissionAdjustmentID"
        ),
        (
            "SalesCommissionAdjustment",
            "CommissionAdjustmentAmount",
            "sales_fact_commission_adjustment",
            "CommissionAdjustmentAmountMinor",
            "SalesCommissionAdjustmentID"
        ),
        (
            "SalesCommissionPayment",
            "GrossAccrualAmount",
            "sales_fact_commission_payment",
            "GrossAccrualAmountMinor",
            "SalesCommissionPaymentID"
        ),
        (
            "SalesCommissionPayment",
            "AdjustmentAmount",
            "sales_fact_commission_payment",
            "AdjustmentAmountMinor",
            "SalesCommissionPaymentID"
        ),
        (
            "SalesCommissionPayment",
            "NetPaymentAmount",
            "sales_fact_commission_payment",
            "NetPaymentAmountMinor",
            "SalesCommissionPaymentID"
        )
    ]

    independent_monetary_values = 0

    independent_monetary_mismatches = 0

    for (
        source_table,
        source_column,
        dataset,
        analytical_column,
        key_column
    ) in monetary_mappings:

        require(
            f"{source_table}.{source_column}: source column exists",
            source_column in columns(source_table)
        )

        require(
            f"{dataset}.{analytical_column}: exported column exists",
            analytical_column in DATASET_COLUMNS[dataset]
        )

        source_values = {
            str(key): source_to_minor(value)

            for key, value in rows(
                f"SELECT {quote(key_column)}, "
                f"{quote(source_column)} "
                f"FROM {quote(source_table)}"
            )
        }

        analytical_values = {
            record[key_column]:
                minor_value(record[analytical_column])

            for record in DATASETS[dataset]
        }

        require(
            f"{dataset}.{analytical_column}: source key coverage",
            set(source_values)
            == set(analytical_values)
        )

        mismatches = sum(
            source_values[key]
            != analytical_values[key]

            for key in source_values
        )

        independent_monetary_values += len(
            source_values
        )

        independent_monetary_mismatches += mismatches

        require(
            f"{dataset}.{analytical_column}: exact source conversion",
            mismatches == 0
        )

        reconcile(
            f"{source_table}.{source_column}: column checksum",

            sum(
                value or 0
                for value in source_values.values()
            ),

            sum(
                value or 0
                for value in analytical_values.values()
            ),

            "Technical monetary reconciliation; "
            "not necessarily an additive business measure"
        )

    require(
        "Independent monetary source comparisons passed",
        independent_monetary_mismatches == 0
    )

    # ------------------------------------------------------
    # 10.15 Commercial headline measures
    # ------------------------------------------------------

    heading(
        "COMMERCIAL HEADLINE MEASURES"
    )

    order_count = len(
        DATASETS["sales_fact_order_header"]
    )

    invoice_count = len(
        DATASETS["sales_fact_invoice_header"]
    )

    order_value_minor = sum_field(
        "sales_fact_order_header",
        "OrderTotalMinor"
    )

    invoice_total_minor = sum_field(
        "sales_fact_invoice_header",
        "GrandTotalMinor"
    )

    reconcile(
        "Recorded sales order count",
        scalar("SELECT COUNT(*) FROM SalesOrder"),
        order_count,
        "Recorded order population"
    )

    reconcile(
        "Recorded sales invoice count",
        scalar("SELECT COUNT(*) FROM SalesInvoice"),
        invoice_count,
        "Recorded invoice population"
    )

    reconcile(
        "Recorded order value against certification",
        EXPECTED_ORDER_VALUE_MINOR,
        order_value_minor,
        "Commercial order value in minor units"
    )

    reconcile(
        "Recorded invoice total against certification",
        EXPECTED_INVOICE_TOTAL_MINOR,
        invoice_total_minor,
        "Recorded invoice grand total; not recognised revenue"
    )

    reconcile(
        "Order header and line aggregation",
        order_value_minor,
        sum_field(
            "sales_fact_order_line",
            "LineTotalMinor"
        ),
        "Alternative representations of order value"
    )

    reconcile(
        "Invoice subtotal and line aggregation",
        sum_field(
            "sales_fact_invoice_header",
            "SubTotalMinor"
        ),
        sum_field(
            "sales_fact_invoice_line",
            "LineTotalMinor"
        ),
        "Invoice subtotal excluding freight and tax"
    )

    average_order_value = (
        order_value_minor
        / Decimal(100)
        / Decimal(order_count)
    ).quantize(
        CENT,
        rounding=ROUND_HALF_UP
    )

    require(
        "Average order value reconciles",
        average_order_value
        == Decimal("15036.96")
    )

    # ------------------------------------------------------
    # 10.16 Document-level order reconciliation
    # ------------------------------------------------------

    heading(
        "DOCUMENT-LEVEL ORDER AND INVOICE RECONCILIATION"
    )

    order_headers = {
        record["SalesOrderID"]:
            decimal_value(record["OrderTotalMinor"])

        for record in DATASETS[
            "sales_fact_order_header"
        ]
    }

    order_lines = defaultdict(Decimal)

    for record in DATASETS[
        "sales_fact_order_line"
    ]:

        order_lines[
            record["SalesOrderID"]
        ] += decimal_value(
            record["LineTotalMinor"]
        )

    reconcile_groups(
        "Individual sales order header-line reconciliation",
        order_headers,
        order_lines,
        "One reconciliation per sales order"
    )

    invoice_headers = {
        record["SalesInvoiceID"]:
            decimal_value(record["SubTotalMinor"])

        for record in DATASETS[
            "sales_fact_invoice_header"
        ]
    }

    invoice_lines = defaultdict(Decimal)

    for record in DATASETS[
        "sales_fact_invoice_line"
    ]:

        invoice_lines[
            record["SalesInvoiceID"]
        ] += decimal_value(
            record["LineTotalMinor"]
        )

    reconcile_groups(
        "Individual invoice header-line reconciliation",
        invoice_headers,
        invoice_lines,
        "One reconciliation per invoice"
    )

    # ------------------------------------------------------
    # 10.17 Monthly and customer-month reconciliation
    # ------------------------------------------------------

    heading(
        "MONTHLY COMMERCIAL PERFORMANCE RECONCILIATION"
    )

    order_month_values = defaultdict(Decimal)

    order_month_counts = Counter()

    order_month_customers = defaultdict(set)

    customer_month_values = defaultdict(Decimal)

    customer_month_counts = Counter()

    for record in DATASETS[
        "sales_fact_order_header"
    ]:

        period = record["ReportingPeriodKey"]

        customer = record["CustomerID"]

        value = decimal_value(
            record["OrderTotalMinor"]
        )

        order_month_values[period] += value

        order_month_counts[period] += 1

        order_month_customers[period].add(
            customer
        )

        key = (customer, period)

        customer_month_values[key] += value

        customer_month_counts[key] += 1

    monthly_order_records = DATASETS[
        "sales_fact_monthly_order_performance"
    ]

    reconcile_groups(
        "Monthly recorded order values",

        order_month_values,

        {
            record["ReportingPeriodKey"]:
                decimal_value(
                    record["RecordedOrderValueMinor"]
                )

            for record in monthly_order_records
        },

        "Monthly order-value aggregation"
    )

    reconcile_groups(
        "Monthly recorded order counts",

        order_month_counts,

        {
            record["ReportingPeriodKey"]:
                int(record["OrderCount"])

            for record in monthly_order_records
        },

        "Monthly transaction counts"
    )

    reconcile_groups(
        "Monthly observed purchasing customers",

        {
            key: len(value)
            for key, value in order_month_customers.items()
        },

        {
            record["ReportingPeriodKey"]:
                int(record["ObservedPurchasingCustomers"])

            for record in monthly_order_records
        },

        "Distinct customer counts are non-additive"
    )

    customer_month_records = DATASETS[
        "sales_fact_customer_monthly_activity"
    ]

    reconcile_groups(
        "Customer-month recorded order values",

        customer_month_values,

        {
            (
                record["CustomerID"],
                record["ReportingPeriodKey"]
            ):
                decimal_value(
                    record["RecordedOrderValueMinor"]
                )

            for record in customer_month_records
        },

        "One customer per observed order month"
    )

    reconcile_groups(
        "Customer-month recorded order counts",

        customer_month_counts,

        {
            (
                record["CustomerID"],
                record["ReportingPeriodKey"]
            ):
                int(record["OrderCount"])

            for record in customer_month_records
        },

        "Customer-month order frequency"
    )

    invoice_month_values = defaultdict(Decimal)

    invoice_month_counts = Counter()

    invoice_month_customers = defaultdict(set)

    for record in DATASETS[
        "sales_fact_invoice_header"
    ]:

        period = record["ReportingPeriodKey"]

        invoice_month_values[period] += (
            decimal_value(record["GrandTotalMinor"])
        )

        invoice_month_counts[period] += 1

        invoice_month_customers[period].add(
            record["CustomerID"]
        )

    monthly_invoice_records = DATASETS[
        "sales_fact_monthly_invoice_performance"
    ]

    reconcile_groups(
        "Monthly recorded invoice grand totals",

        invoice_month_values,

        {
            record["ReportingPeriodKey"]:
                decimal_value(
                    record["RecordedInvoiceGrandTotalMinor"]
                )

            for record in monthly_invoice_records
        },

        "Commercial invoice aggregation"
    )

    reconcile_groups(
        "Monthly recorded invoice counts",

        invoice_month_counts,

        {
            record["ReportingPeriodKey"]:
                int(record["InvoiceCount"])

            for record in monthly_invoice_records
        },

        "Monthly invoice transaction counts"
    )

    reconcile_groups(
        "Monthly observed invoiced customers",

        {
            key: len(value)
            for key, value in invoice_month_customers.items()
        },

        {
            record["ReportingPeriodKey"]:
                int(record["ObservedInvoicedCustomers"])

            for record in monthly_invoice_records
        },

        "Distinct invoiced customers"
    )

    # ------------------------------------------------------
    # 10.18 Customer behaviour validation
    # ------------------------------------------------------

    heading(
        "CUSTOMER BEHAVIOUR VALIDATION"
    )

    customer_order_counts = Counter(
        record["CustomerID"]

        for record in DATASETS[
            "sales_fact_order_header"
        ]
    )

    observed_customers = len(
        customer_order_counts
    )

    inactive_observed_customers = (
        len(DATASETS["sales_dim_customer"])
        - observed_customers
    )

    require(
        "Observed purchasing customer population",
        observed_customers == 211
    )

    require(
        "Customers without observed orders",
        inactive_observed_customers == 9
    )

    annual_customers = defaultdict(Counter)

    for record in DATASETS[
        "sales_fact_order_header"
    ]:

        year = int(record["CalendarYear"])

        annual_customers[year][
            record["CustomerID"]
        ] += 1

    expected_annual = {
        2024: (210, 208),
        2025: (210, 208),
        2026: (209, 204)
    }

    for year, expected in expected_annual.items():

        expected_customers, expected_repeat = expected

        customers = annual_customers[year]

        repeat = sum(
            count >= 2
            for count in customers.values()
        )

        reconcile(
            f"{year}: observed purchasing customers",
            expected_customers,
            len(customers),
            "Observed purchasing population"
        )

        reconcile(
            f"{year}: observed repeat customers",
            expected_repeat,
            repeat,
            "At least two recorded orders within the year"
        )

    for year in (2025, 2026):

        previous_customers = set(
            annual_customers[year - 1]
        )

        current_customers = set(
            annual_customers[year]
        )

        retained = len(
            previous_customers
            & current_customers
        )

        retention = (
            Decimal(retained)
            / Decimal(len(previous_customers))
            * 100
        )

        log(
            f"{year} observed customer retention: "
            f"{retention:.6f}%"
        )

        MEASURE_RECONCILIATION.append({
            "Run_ID": RUN_ID,
            "Measure":
                f"{year}: observed customer retention",

            "Source_Value":
                len(previous_customers),

            "Analytical_Value":
                retained,

            "Difference": "",

            "Tolerance": "",

            "Interpretation":
                f"Observed retention={retention:.6f}%; "
                "not contractual retention",

            "Status": "DIAGNOSTIC"
        })

    # ------------------------------------------------------
    # 10.19 Independently reconstruct fulfilment
    # ------------------------------------------------------

    heading(
        "INDEPENDENT ORDER FULFILMENT VALIDATION"
    )

    ordered_quantities = {
        str(key): decimal_value(quantity)

        for key, quantity in rows("""
            SELECT SalesOrderLineID, Quantity
            FROM SalesOrderLine
        """)
    }

    shipped_quantities = defaultdict(Decimal)

    for key, quantity in rows("""
        SELECT SalesOrderLineID, QuantityShipped
        FROM ShipmentLine
    """):

        shipped_quantities[str(key)] += (
            decimal_value(quantity)
        )

    require(
        "Shipment order-line identifiers are valid",
        set(shipped_quantities).issubset(
            ordered_quantities
        )
    )

    fulfilment_records = {
        record["SalesOrderLineID"]: record

        for record in DATASETS[
            "sales_fact_order_fulfilment"
        ]
    }

    require(
        "Fulfilment analytical grain covers all order lines",
        set(fulfilment_records)
        == set(ordered_quantities)
    )

    fulfilment_mismatches = 0

    fulfilment_classifications = Counter()

    for key, ordered in ordered_quantities.items():

        shipped = shipped_quantities.get(
            key,
            ZERO
        )

        if ordered <= ZERO:

            classification = (
                "Nonpositive order quantity"
            )

        elif shipped <= ZERO:

            classification = (
                "No observed shipment"
            )

        elif shipped > (
            ordered + QUANTITY_TOLERANCE
        ):

            classification = "Overshipped"

        elif shipped >= (
            ordered - QUANTITY_TOLERANCE
        ):

            classification = "Fully shipped"

        else:

            classification = "Partially shipped"

        record = fulfilment_records[key]

        conditions = [
            abs(
                decimal_value(record["OrderedQuantity"])
                - ordered
            ) <= QUANTITY_TOLERANCE,

            abs(
                decimal_value(record["ShippedQuantity"])
                - shipped
            ) <= QUANTITY_TOLERANCE,

            record["FulfilmentClassification"]
            == classification
        ]

        FINAL_MEASURE_COMPARISONS += len(
            conditions
        )

        errors = sum(
            not condition
            for condition in conditions
        )

        fulfilment_mismatches += errors

        fulfilment_classifications[
            classification
        ] += 1

    FINAL_MEASURE_MISMATCHES += (
        fulfilment_mismatches
    )

    require(
        "Independent order-line fulfilment reconstruction",
        fulfilment_mismatches == 0
    )

    expected_fulfilment = {
        "Fully shipped": 21638,
        "Partially shipped": 179,
        "No observed shipment": 452
    }

    require(
        "Expected fulfilment classification inventory",
        dict(fulfilment_classifications)
        == expected_fulfilment
    )

    for classification, expected in (
        expected_fulfilment.items()
    ):

        reconcile(
            f"Fulfilment: {classification}",

            expected,

            fulfilment_classifications[
                classification
            ],

            "Order-line classification, not quantity-weighted rate"
        )

    # ------------------------------------------------------
    # 10.20 Independently validate returns
    # ------------------------------------------------------

    heading(
        "INDEPENDENT SHIPMENT RETURN VALIDATION"
    )

    shipment_source = {
        str(key): decimal_value(quantity)

        for key, quantity in rows("""
            SELECT ShipmentLineID, QuantityShipped
            FROM ShipmentLine
        """)
    }

    return_source = defaultdict(Decimal)

    return_counts = Counter()

    for key, quantity in rows("""
        SELECT ShipmentLineID, QuantityReturned
        FROM SalesReturnLine
    """):

        return_source[str(key)] += (
            decimal_value(quantity)
        )

        return_counts[str(key)] += 1

    require(
        "Return shipment-line identifiers are valid",
        set(return_source).issubset(
            shipment_source
        )
    )

    shipment_return_records = {
        record["ShipmentLineID"]: record

        for record in DATASETS[
            "sales_fact_shipment_return_summary"
        ]
    }

    require(
        "Shipment-return analytical grain coverage",
        set(shipment_return_records)
        == set(shipment_source)
    )

    return_mismatches = 0

    for key, shipped in shipment_source.items():

        record = shipment_return_records[key]

        expected_returned = return_source.get(
            key,
            ZERO
        )

        conditions = [
            abs(
                decimal_value(record["ShippedQuantity"])
                - shipped
            ) <= QUANTITY_TOLERANCE,

            abs(
                decimal_value(record["ReturnedQuantity"])
                - expected_returned
            ) <= QUANTITY_TOLERANCE,

            int(record["ReturnLineCount"])
            == return_counts.get(key, 0)
        ]

        FINAL_MEASURE_COMPARISONS += len(
            conditions
        )

        return_mismatches += sum(
            not condition
            for condition in conditions
        )

    FINAL_MEASURE_MISMATCHES += (
        return_mismatches
    )

    require(
        "Independent shipment-return reconstruction",
        return_mismatches == 0
    )

    # ------------------------------------------------------
    # 10.21 Credit memo and refund reconciliation
    # ------------------------------------------------------

    heading(
        "CREDIT MEMO AND REFUND RECONCILIATION"
    )

    credit_headers = {
        record["CreditMemoID"]:
            decimal_value(record["SubTotalMinor"])

        for record in DATASETS[
            "sales_fact_credit_memo"
        ]
    }

    credit_lines = defaultdict(Decimal)

    for credit_id, amount in rows("""
        SELECT CreditMemoID, LineTotal
        FROM CreditMemoLine
    """):

        credit_lines[str(credit_id)] += (
            source_to_minor(amount) or 0
        )

    reconcile_groups(
        "Credit memo header-line reconciliation",
        credit_headers,
        credit_lines,
        "Recorded credit memo subtotal"
    )

    credit_totals = {
        record["CreditMemoID"]:
            decimal_value(record["GrandTotalMinor"])

        for record in DATASETS[
            "sales_fact_credit_memo"
        ]
    }

    refunds_by_credit = defaultdict(Decimal)

    for record in DATASETS[
        "sales_fact_customer_refund"
    ]:

        refunds_by_credit[
            record["CreditMemoID"]
        ] += decimal_value(
            record["AmountMinor"]
        )

    require(
        "Refund credit memo identifiers are valid",
        set(refunds_by_credit).issubset(
            credit_totals
        )
    )

    excessive_refunds = sum(
        amount > credit_totals[key]

        for key, amount in refunds_by_credit.items()
    )

    require(
        "No aggregated refunds exceed recorded credit totals",
        excessive_refunds == 0
    )

    # ------------------------------------------------------
    # 10.22 Service contribution reconciliation
    # ------------------------------------------------------

    heading(
        "INDEPENDENT SERVICE CONTRIBUTION VALIDATION"
    )

    billing_by_engagement = defaultdict(Decimal)

    labour_by_engagement = defaultdict(Decimal)

    for key, amount in rows("""
        SELECT ServiceEngagementID, LineAmount
        FROM ServiceBillingLine
    """):

        billing_by_engagement[str(key)] += (
            source_to_minor(amount) or 0
        )

    for key, amount in rows("""
        SELECT ServiceEngagementID, ExtendedCost
        FROM ServiceTimeEntry
    """):

        labour_by_engagement[str(key)] += (
            source_to_minor(amount) or 0
        )

    service_mismatches = 0

    for record in DATASETS[
        "sales_fact_service_engagement"
    ]:

        key = record["ServiceEngagementID"]

        billing = billing_by_engagement.get(
            key,
            ZERO
        )

        labour = labour_by_engagement.get(
            key,
            ZERO
        )

        contribution = billing - labour

        conditions = [
            decimal_value(
                record["RecordedBillingMinor"]
            ) == billing,

            decimal_value(
                record["RecordedLabourCostMinor"]
            ) == labour,

            decimal_value(
                record["DiagnosticLabourContributionMinor"]
            ) == contribution
        ]

        FINAL_MEASURE_COMPARISONS += len(
            conditions
        )

        service_mismatches += sum(
            not condition
            for condition in conditions
        )

    FINAL_MEASURE_MISMATCHES += (
        service_mismatches
    )

    require(
        "Service engagement contribution reconstruction",
        service_mismatches == 0
    )

    reconcile(
        "Total recorded service billing",

        sum(
            billing_by_engagement.values(),
            ZERO
        ),

        sum_field(
            "sales_fact_service_engagement",
            "RecordedBillingMinor"
        ),

        "Recorded service billing, not recognised revenue"
    )

    reconcile(
        "Total recorded service labour cost",

        sum(
            labour_by_engagement.values(),
            ZERO
        ),

        sum_field(
            "sales_fact_service_engagement",
            "RecordedLabourCostMinor"
        ),

        "Recorded labour cost only"
    )

    # ------------------------------------------------------
    # 10.23 Commission payment reconciliation
    # ------------------------------------------------------

    heading(
        "INDEPENDENT COMMISSION PAYMENT VALIDATION"
    )

    payment_lines = defaultdict(Decimal)

    for key, amount in rows("""
        SELECT SalesCommissionPaymentID, Amount
        FROM SalesCommissionPaymentLine
    """):

        payment_lines[str(key)] += (
            source_to_minor(amount) or 0
        )

    payment_headers = {
        record["SalesCommissionPaymentID"]:
            decimal_value(record["NetPaymentAmountMinor"])

        for record in DATASETS[
            "sales_fact_commission_payment"
        ]
    }

    reconcile_groups(
        "Commission payment header-line reconciliation",
        payment_headers,
        payment_lines,
        "Recorded net commission payment"
    )

    # ------------------------------------------------------
    # 10.24 Financial integration assessment
    # ------------------------------------------------------

    heading(
        "SALES AND FINANCE INTEGRATION REVIEW"
    )

    total_debit_minor = sum_source_minor(
        "GLEntry",
        "Debit"
    )

    total_credit_minor = sum_source_minor(
        "GLEntry",
        "Credit"
    )

    reconcile(
        "Enterprise general ledger debit-credit balance",
        total_debit_minor,
        total_credit_minor,
        "Exact accounting ledger balance"
    )

    require(
        "Previously certified general ledger debit total",
        total_debit_minor == 73194990831
    )

    require(
        "Previously certified general ledger credit total",
        total_credit_minor == 73194990831
    )

    financial_integration_report = read_csv(
        VALIDATION
        / "249_sales_financial_integration.csv"
    )

    require(
        "Previous financial integration evidence available",
        len(financial_integration_report) > 0
    )

    review(
        "Sales-to-finance integration",
        "Commercial invoice amounts are not recognised revenue.",
        "Previously identified invoice-to-ledger differences "
        "remain unresolved. No accounting adjustment is made."
    )

    review(
        "Commission accounting",
        "Commission adjustment sign interpretation remains open.",
        "Recorded source signs are preserved."
    )

    # ------------------------------------------------------
    # 10.25 KPI readiness assessment
    # ------------------------------------------------------

    heading(
        "SALES KPI READINESS ASSESSMENT"
    )

    standards = read_csv(
        VALIDATION
        / "250_sales_calculation_standards.csv"
    )

    require(
        "Twelve sales calculation standards available",
        len(standards) == 12
    )

    expected_kpis = {
        f"SAL{number:02d}"
        for number in range(1, 13)
    }

    require(
        "Sales KPI identifier coverage",
        {
            record["KPI_ID"]
            for record in standards
        }
        == expected_kpis
    )

    readiness = {
        "SAL01": (
            "PROVISIONAL",
            "Recorded order value validated."
        ),
        "SAL02": (
            "PROVISIONAL",
            "Recorded order count validated."
        ),
        "SAL03": (
            "PROVISIONAL",
            "Average order value validated."
        ),
        "SAL04": (
            "PROVISIONAL",
            "Period values validated; growth requires "
            "comparable reporting periods."
        ),
        "SAL05": (
            "PROVISIONAL",
            "Observed purchasing customers validated."
        ),
        "SAL06": (
            "PROVISIONAL",
            "Observed repeat purchasing validated."
        ),
        "SAL07": (
            "PROVISIONAL",
            "Observed retention can be calculated; "
            "contractual retention is unconfirmed."
        ),
        "SAL08": (
            "PROVISIONAL",
            "Customer concentration inputs available; "
            "final concentration metric requires approval."
        ),
        "SAL09": (
            "PROVISIONAL",
            "Return quantities validated at shipment-line "
            "grain; mixed-UOM aggregation prohibited."
        ),
        "SAL10": (
            "DEFERRED",
            "Discount reconstruction requires business review."
        ),
        "SAL11": (
            "PROVISIONAL",
            "Order-line fulfilment classification validated."
        ),
        "SAL12": (
            "DEFERRED",
            "Recognised revenue interpretation requires "
            "financial and business approval."
        )
    }

    for record in standards:

        kpi_id = record["KPI_ID"]

        status, explanation = readiness[kpi_id]

        KPI_READINESS.append({
            "Run_ID": RUN_ID,
            "KPI_ID": kpi_id,
            "KPI_Name": record["KPI_Name"],
            "Source_Table": record.get("Source_Table", ""),
            "Analytical_Grain":
                record.get("Analytical_Grain", ""),
            "Calculation_Formula":
                record.get("Calculation_Formula", ""),
            "Aggregation_Rule":
                record.get("Aggregation_Rule", ""),
            "Previous_Technical_Status":
                record.get("Technical_Status", ""),
            "Readiness_Status": status,
            "Readiness_Explanation": explanation,
            "Business_Approved": False,
            "KPI_Certified": False,
            "Currency_Confirmed": False
        })

    require(
        "Twelve sales KPI readiness decisions",
        len(KPI_READINESS) == 12
    )

    # ------------------------------------------------------
    # 10.26 Consolidate outstanding review requirements
    # ------------------------------------------------------

    heading(
        "OUTSTANDING BUSINESS REVIEW REQUIREMENTS"
    )

    review_sources = [
        "252_sales_precision_validation_exceptions.csv",
        "262_sales_dataset_validation_exceptions.csv"
    ]

    review_signatures = set()

    for filename in review_sources:

        previous_exceptions = read_csv(
            VALIDATION / filename
        )

        for record in previous_exceptions:

            if record.get("Severity") != "REVIEW":

                continue

            category = record.get(
                "Category",
                "Business review"
            )

            description = record.get(
                "Description",
                ""
            )

            details = record.get(
                "Details",
                ""
            )

            signature = (
                category,
                description,
                details
            )

            if signature in review_signatures:

                continue

            review_signatures.add(signature)

            REVIEW_REGISTER.append({
                "Run_ID": RUN_ID,
                "Category": category,
                "Description": description,
                "Details": details,
                "Source_Report": filename,
                "Previous_Run_ID":
                    record.get("Run_ID", ""),
                "Resolution_Status": "OPEN",
                "Business_Approved": False
            })

    additional_reviews = [
        (
            "Reporting currency",
            "Enterprise reporting currency is unconfirmed."
        ),
        (
            "Business KPI approval",
            "No sales KPI has received final business approval."
        ),
        (
            "Power BI implementation",
            "Dimensional relationships have been validated "
            "but not implemented or tested in Power BI."
        ),
        (
            "Public data governance",
            "Rule-based privacy exclusions do not replace "
            "manual review before public GitHub publication."
        ),
        (
            "Overlapping analytical grains",
            "Headers, lines and aggregate facts must not "
            "be added together."
        ),
        (
            "Mixed units of measure",
            "Quantity aggregation requires compatible "
            "items and units of measure."
        ),
        (
            "Customer retention",
            "Observed purchasing retention is not evidence "
            "of contractual retention."
        ),
        (
            "External certification",
            "Internal technical certification does not "
            "constitute an external financial audit."
        )
    ]

    for category, description in additional_reviews:

        review(
            category,
            description
        )

    # ------------------------------------------------------
    # 10.27 Validate data governance evidence
    # ------------------------------------------------------

    heading(
        "DATA GOVERNANCE EVIDENCE VALIDATION"
    )

    governance = read_csv(
        VALIDATION
        / "260_sales_data_governance_register.csv"
    )

    excluded = sum(
        not truth(record["Exported"])
        for record in governance
    )

    require(
        "Expected analytical column exclusion decisions",
        excluded == 36
    )

    prohibited_names = {
        "firstname",
        "lastname",
        "middlename",
        "fullname",
        "employeename",
        "email",
        "emailaddress",
        "phone",
        "phonenumber",
        "ssn",
        "socialsecuritynumber",
        "bankaccountnumber",
        "dateofbirth",
        "password"
    }

    prohibited_columns = []

    for dataset, fieldnames in DATASET_COLUMNS.items():

        for column in fieldnames:

            normalised = "".join(
                character.lower()

                for character in column

                if character.isalnum()
            )

            if normalised in prohibited_names:

                prohibited_columns.append(
                    f"{dataset}.{column}"
                )

    require(
        "No explicitly prohibited personal-data columns",
        len(prohibited_columns) == 0,
        prohibited_columns
    )

    # ------------------------------------------------------
    # 10.28 Verify production database preservation
    # ------------------------------------------------------

    heading(
        "FINAL DATABASE AND FILE PRESERVATION"
    )

    require(
        "No production database changes performed",
        CONNECTION.total_changes == 0
    )

    CONNECTION.close()

    CONNECTION = None

    DATABASE_HASH_AFTER = sha256_file(
        DATABASE
    )

    require(
        "Production database checksum unchanged",
        DATABASE_HASH_BEFORE
        == DATABASE_HASH_AFTER
    )

    for filename, expected_hash in (
        PUBLISHED_HASHES.items()
    ):

        path = Path(filename)

        require(
            f"Published dataset preserved: {path.name}",
            path.is_file()
            and sha256_file(path) == expected_hash
        )

    for filename, expected_hash in (
        EVIDENCE_HASHES.items()
    ):

        path = Path(filename)

        require(
            f"Previous evidence preserved: {path.name}",
            path.is_file()
            and sha256_file(path) == expected_hash
        )

    # ------------------------------------------------------
    # 10.29 Final certification gates
    # ------------------------------------------------------

    heading(
        "FINAL TECHNICAL CERTIFICATION GATES"
    )

    require(
        "All direct source cell comparisons passed",
        DIRECT_CELL_MISMATCHES == 0
    )

    require(
        "All monetary storage comparisons passed",
        MONETARY_MISMATCH_COUNT == 0
    )

    require(
        "All independent measure comparisons passed",
        FINAL_MEASURE_MISMATCHES == 0
    )

    require(
        "All dimensional relationships passed",
        RELATIONSHIP_ORPHANS == 0
    )

    require(
        "All published analytical datasets verified",
        len(DATASET_VALIDATION)
        == EXPECTED_DATASETS
    )

    require(
        "All sales analytical views verified",
        SALES_VIEW_COUNT
        == EXPECTED_SALES_VIEWS
    )

    require(
        "All previous finance analytical views preserved",
        FINANCE_VIEW_COUNT
        == EXPECTED_FINANCE_VIEWS
    )

    require(
        "No failed final validation controls",
        not any(
            record["Status"] == "FAIL"
            for record in CONTROLS
        )
    )

    require(
        "No critical final validation exceptions",
        not any(
            record["Severity"] == "CRITICAL"
            for record in EXCEPTIONS
        )
    )

    TECHNICAL_PASSED = True


# ==========================================================
# 11. EXCEPTION HANDLING
# ==========================================================

except Exception as error:

    TECHNICAL_PASSED = False

    EXCEPTIONS.append({
        "Run_ID": RUN_ID,
        "Severity": "CRITICAL",
        "Category": "Execution failure",
        "Description": type(error).__name__,
        "Details": str(error)
    })

    log(
        f"CRITICAL: {type(error).__name__}: {error}"
    )

    error_traceback = traceback.format_exc()

    LOG.append(error_traceback)

    print(error_traceback, flush=True)


finally:

    if CONNECTION is not None:

        CONNECTION.close()

        CONNECTION = None

    if DATABASE.is_file():

        DATABASE_HASH_AFTER = sha256_file(
            DATABASE
        )

    if (
        DATABASE_HASH_BEFORE is not None

        and DATABASE_HASH_AFTER
        != DATABASE_HASH_BEFORE
    ):

        TECHNICAL_PASSED = False

        EXCEPTIONS.append({
            "Run_ID": RUN_ID,
            "Severity": "CRITICAL",
            "Category": "Database preservation",
            "Description": "Production checksum changed",
            "Details": DATABASE_HASH_AFTER
        })


# ==========================================================
# 12. FINAL CERTIFICATION STATISTICS
# ==========================================================

total_controls = len(CONTROLS)

passed_controls = sum(
    record["Status"] == "PASS"
    for record in CONTROLS
)

failed_controls = sum(
    record["Status"] == "FAIL"
    for record in CONTROLS
)

critical_exceptions = sum(
    record["Severity"] == "CRITICAL"
    for record in EXCEPTIONS
)

review_exceptions = sum(
    record["Severity"] == "REVIEW"
    for record in EXCEPTIONS
)

provisional_kpis = sum(
    record["Readiness_Status"] == "PROVISIONAL"
    for record in KPI_READINESS
)

deferred_kpis = sum(
    record["Readiness_Status"] == "DEFERRED"
    for record in KPI_READINESS
)

failed_measure_checks = sum(
    record["Status"] == "FAIL"
    for record in MEASURE_RECONCILIATION
)

database_unchanged = (
    DATABASE_HASH_BEFORE is not None

    and DATABASE_HASH_BEFORE
    == DATABASE_HASH_AFTER
)

success_rate = (
    100 * passed_controls / total_controls
    if total_controls
    else 0
)

TECHNICAL_PASSED = (
    TECHNICAL_PASSED

    and failed_controls == 0

    and critical_exceptions == 0

    and failed_measure_checks == 0

    and database_unchanged
)

STATUS = (
    "PASSED - SALES AND CUSTOMER MANAGEMENT "
    "TECHNICALLY CERTIFIED"

    if TECHNICAL_PASSED

    else "FAILED - REVIEW REQUIRED"
)


# ==========================================================
# 13. EXPORT VALIDATION REPORTS
# ==========================================================

heading(
    "FINAL CERTIFICATION REPORT GENERATION"
)

report_records = {
    "prerequisites": PREREQUISITES,
    "views": VIEW_VALIDATION,
    "datasets": DATASET_VALIDATION,
    "relationships": RELATIONSHIP_VALIDATION,
    "measures": MEASURE_RECONCILIATION,
    "kpis": KPI_READINESS,
    "reviews": REVIEW_REGISTER,
    "controls": CONTROLS,
    "exceptions": EXCEPTIONS
}

report_hashes = {}

for report_key, records in report_records.items():

    path = VALIDATION / REPORTS[report_key]

    write_csv(path, records)

    report_hashes[path.name] = sha256_file(path)

    log(
        f"REPORT: {path.name} | "
        f"{len(records):,} records"
    )


# ==========================================================
# 14. FINAL DEPARTMENTAL DOCUMENTATION
# ==========================================================

if TECHNICAL_PASSED:

    document = [
        "# Sales and Customer Management",

        "## Final Technical Certification",

        "",

        "**Project:** Enterprise Business Health Intelligence",

        "",

        "**Stage:** 4.7.3.6",

        "",

        f"**Certification run:** `{RUN_ID}`",

        "",

        "**Status:** Technically certified",

        "",

        "## 1. Executive Summary",

        "",

        "The Sales and Customer Management analytical "
        "implementation has completed its internal technical "
        "validation process. The production database, "
        "analytical SQL views, published datasets, "
        "dimensional relationships and independently "
        "reconstructed commercial measures have been "
        "reconciled successfully.",

        "",

        "## 2. Completed Technical Milestones",

        "",

        "| Stage | Milestone | Status |",

        "|---|---|---|",

        "| 4.7.3.1 | Sales data assessment | Completed |",

        "| 4.7.3.2 | Sales metric definition | Completed |",

        "| 4.7.3.3 | SQL analytical view development | Completed |",

        "| 4.7.3.4 | Precision and aggregation | Completed |",

        "| 4.7.3.5 | Analytical dataset preparation | Completed |",

        "| 4.7.3.6 | Final technical certification | Completed |",

        "",

        "## 3. Technical Certification Results",

        "",

        "| Validation component | Result |",

        "|---|---:|",

        f"| Sales analytical views | {SALES_VIEW_COUNT} |",

        f"| Preserved finance views | {FINANCE_VIEW_COUNT} |",

        f"| Analytical datasets | {len(DATASET_VALIDATION)} |",

        f"| Dimensions | {DIMENSION_COUNT} |",

        f"| Fact tables | {FACT_COUNT} |",

        f"| Analytical records | {ANALYTICAL_RECORD_COUNT:,} |",

        f"| Analytical cells | {ANALYTICAL_CELL_COUNT:,} |",

        f"| Direct cell comparisons | {DIRECT_CELL_COMPARISONS:,} |",

        f"| Direct cell mismatches | {DIRECT_CELL_MISMATCHES} |",

        f"| Dimensional relationships | {len(RELATIONSHIP_VALIDATION)} |",

        f"| Relationship orphans | {RELATIONSHIP_ORPHANS} |",

        f"| Independent measure comparisons | {FINAL_MEASURE_COMPARISONS:,} |",

        f"| Measure mismatches | {FINAL_MEASURE_MISMATCHES} |",

        f"| Controls passed | {passed_controls}/{total_controls} |",

        f"| Critical exceptions | {critical_exceptions} |",

        "",

        "## 4. Preliminary Commercial Findings",

        "",

        "| Measure | Recorded value |",

        "|---|---:|",

        f"| Recorded orders | {order_count:,} |",

        f"| Recorded invoices | {invoice_count:,} |",

        f"| Recorded order value | {order_value_minor / 100:,.2f} |",

        f"| Recorded invoice grand total | {invoice_total_minor / 100:,.2f} |",

        f"| Average order value | {average_order_value:,.2f} |",

        f"| Observed purchasing customers | {observed_customers} |",

        f"| Customers without observed orders | {inactive_observed_customers} |",

        "| Fully shipped order lines | 21,638 |",

        "| Partially shipped order lines | 179 |",

        "| Order lines without observed shipment | 452 |",

        "",

        "The enterprise reporting currency remains unconfirmed. "
        "Recorded commercial invoices must not be interpreted "
        "as recognised accounting revenue.",

        "",

        "## 5. KPI Readiness",

        "",

        "| KPI | Metric | Readiness |",

        "|---|---|---|"
    ]

    for record in KPI_READINESS:

        document.append(
            f"| {record['KPI_ID']} "
            f"| {record['KPI_Name']} "
            f"| {record['Readiness_Status']} |"
        )

    document.extend([
        "",

        f"- Provisional KPIs: {provisional_kpis}",

        f"- Deferred KPIs: {deferred_kpis}",

        "- Business-approved KPIs: 0",

        "- Fully certified business KPIs: 0",

        "",

        "## 6. Outstanding Business Review Requirements",

        ""
    ])

    for record in REVIEW_REGISTER:

        document.append(
            f"- **{record['Category']}:** "
            f"{record['Description']}"
        )

    document.extend([
        "",

        "## 7. Analytical Model Governance",

        "",

        "- Preserve transaction and aggregate grains separately.",

        "- Store identifiers as text.",

        "- Preserve exact integer monetary minor units.",

        "- Recompute non-additive measures at the reporting grain.",

        "- Aggregate quantities only within compatible units.",

        "- Use approved dimension-to-fact filter directions.",

        "- Review personal information before public publication.",

        "",

        "## 8. Certification Boundary",

        "",

        "This certification establishes internal technical "
        "readiness for subsequent exploratory analysis, "
        "KPI development and dashboard implementation.",

        "",

        "It does not establish final business metric approval, "
        "external financial certification, confirmed reporting "
        "currency or completed Power BI implementation.",

        "",

        "## 9. Next Department",

        "",

        "Stage 4.7.4 — Procurement and Accounts Payable.",

        "",

        "The Sales and Customer Management technical "
        "implementation is complete."
    ])

    FINAL_DOCUMENT.write_text(
        "\n".join(document),
        encoding="utf-8"
    )

    log(
        f"DOCUMENTATION: {FINAL_DOCUMENT}"
    )


# ==========================================================
# 15. FINAL EXECUTION SUMMARY
# ==========================================================

elapsed = round(
    time.perf_counter() - START_TIME,
    2
)

completion_date = datetime.now().strftime(
    "%Y-%m-%d %H:%M:%S"
)

summary = [
    "=" * 78,

    "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",

    "FINAL SALES AND CUSTOMER MANAGEMENT CERTIFICATION",

    "STAGE 4.7.3.6",

    "=" * 78,

    f"Run ID: {RUN_ID}",

    f"Status: {STATUS}",

    "",

    "DATABASE PRESERVATION",

    "-" * 78,

    f"Production checksum before: {DATABASE_HASH_BEFORE}",

    f"Production checksum after: {DATABASE_HASH_AFTER}",

    f"Production database unchanged: {database_unchanged}",

    f"Business tables: {BUSINESS_TABLE_COUNT}",

    f"Business records: {BUSINESS_RECORD_COUNT:,}",

    f"Business attributes: {BUSINESS_ATTRIBUTE_COUNT}",

    f"Primary keys: {PRIMARY_KEY_COUNT}",

    f"Foreign keys: {FOREIGN_KEY_COUNT}",

    "",

    "ANALYTICAL VIEW VALIDATION",

    "-" * 78,

    f"Sales analytical views: {SALES_VIEW_COUNT}",

    f"Finance analytical views preserved: {FINANCE_VIEW_COUNT}",

    f"Sales analytical view records: {SALES_VIEW_RECORD_COUNT:,}",

    "",

    "PUBLISHED ANALYTICAL DATASETS",

    "-" * 78,

    f"Dimensions: {DIMENSION_COUNT}",

    f"Fact tables: {FACT_COUNT}",

    f"Analytical datasets validated: {len(DATASET_VALIDATION)}",

    f"Dimension records: {DIMENSION_RECORD_COUNT:,}",

    f"Fact records: {FACT_RECORD_COUNT:,}",

    f"Total analytical records: {ANALYTICAL_RECORD_COUNT:,}",

    f"Total analytical columns: {ANALYTICAL_COLUMN_COUNT}",

    f"Total analytical cells: {ANALYTICAL_CELL_COUNT:,}",

    f"Direct source cell comparisons: {DIRECT_CELL_COMPARISONS:,}",

    f"Direct source cell mismatches: {DIRECT_CELL_MISMATCHES}",

    "",

    "MONETARY PRECISION",

    "-" * 78,

    f"Monetary minor-unit columns: {MONETARY_COLUMN_COUNT}",

    f"Populated monetary values assessed: {MONETARY_VALUE_COUNT:,}",

    f"Monetary storage mismatches: {MONETARY_MISMATCH_COUNT}",

    "",

    "DIMENSIONAL AND MEASURE RECONCILIATION",

    "-" * 78,

    f"Relationships validated: {len(RELATIONSHIP_VALIDATION)}",

    f"Relationship orphans: {RELATIONSHIP_ORPHANS}",

    f"Independent measure comparisons: {FINAL_MEASURE_COMPARISONS:,}",

    f"Independent measure mismatches: {FINAL_MEASURE_MISMATCHES}",

    f"Failed measure checks: {failed_measure_checks}",

    "",

    "KPI READINESS AND BUSINESS GOVERNANCE",

    "-" * 78,

    f"Sales KPIs assessed: {len(KPI_READINESS)}",

    f"Provisional sales KPIs: {provisional_kpis}",

    f"Deferred sales KPIs: {deferred_kpis}",

    f"Outstanding review register entries: {len(REVIEW_REGISTER)}",

    "Business metric approval completed: False",

    "Sales KPIs certified: 0",

    "Enterprise reporting currency confirmed: False",

    "Power BI relationships implemented: False",

    "",

    "=" * 78,

    "FINAL TECHNICAL CERTIFICATION",

    "=" * 78,

    f"Validation controls assessed: {total_controls}",

    f"Validation controls passed: {passed_controls}",

    f"Validation controls failed: {failed_controls}",

    f"Validation success rate: {success_rate:.2f}%",

    f"Critical exceptions: {critical_exceptions}",

    f"New review exceptions: {review_exceptions}",

    f"Sales technical certification passed: {TECHNICAL_PASSED}",

    f"Stage 4.7.3.6 technically completed: {TECHNICAL_PASSED}",

    f"Stage 4.7.3 technically completed: {TECHNICAL_PASSED}",

    f"Ready for Procurement and Accounts Payable: {TECHNICAL_PASSED}",

    f"Execution time in seconds: {elapsed}",

    f"Completion date: {completion_date}",

    "=" * 78
]

summary_text = "\n".join(summary)

summary_path = (
    VALIDATION
    / REPORTS["summary"]
)

summary_path.write_text(
    summary_text,
    encoding="utf-8"
)

report_hashes[summary_path.name] = (
    sha256_file(summary_path)
)


# ==========================================================
# 16. FINAL MACHINE-READABLE CERTIFICATE
# ==========================================================

certificate = {
    "Project":
        "Enterprise Business Health Intelligence",

    "Department":
        "Sales and Customer Management",

    "Stage":
        "4.7.3.6",

    "Script":
        "22_final_sales_view_reconciliation.py",

    "Version":
        "1.0",

    "Run_ID":
        RUN_ID,

    "Status":
        STATUS,

    "Production_Database":
        str(DATABASE),

    "Production_SHA256_Before":
        DATABASE_HASH_BEFORE,

    "Production_SHA256_After":
        DATABASE_HASH_AFTER,

    "Production_Unchanged":
        database_unchanged,

    "Business_Tables":
        BUSINESS_TABLE_COUNT,

    "Business_Records":
        BUSINESS_RECORD_COUNT,

    "Business_Attributes":
        BUSINESS_ATTRIBUTE_COUNT,

    "Primary_Keys":
        PRIMARY_KEY_COUNT,

    "Foreign_Keys":
        FOREIGN_KEY_COUNT,

    "Sales_Views":
        SALES_VIEW_COUNT,

    "Finance_Views_Preserved":
        FINANCE_VIEW_COUNT,

    "Sales_Analytical_View_Records":
        SALES_VIEW_RECORD_COUNT,

    "Dimensions":
        DIMENSION_COUNT,

    "Fact_Tables":
        FACT_COUNT,

    "Analytical_Datasets":
        len(DATASET_VALIDATION),

    "Dimension_Records":
        DIMENSION_RECORD_COUNT,

    "Fact_Records":
        FACT_RECORD_COUNT,

    "Analytical_Records":
        ANALYTICAL_RECORD_COUNT,

    "Analytical_Columns":
        ANALYTICAL_COLUMN_COUNT,

    "Analytical_Cells":
        ANALYTICAL_CELL_COUNT,

    "Direct_Cell_Comparisons":
        DIRECT_CELL_COMPARISONS,

    "Direct_Cell_Mismatches":
        DIRECT_CELL_MISMATCHES,

    "Monetary_Minor_Unit_Columns":
        MONETARY_COLUMN_COUNT,

    "Monetary_Values_Assessed":
        MONETARY_VALUE_COUNT,

    "Monetary_Mismatches":
        MONETARY_MISMATCH_COUNT,

    "Relationships_Validated":
        len(RELATIONSHIP_VALIDATION),

    "Relationship_Orphans":
        RELATIONSHIP_ORPHANS,

    "Independent_Measure_Comparisons":
        FINAL_MEASURE_COMPARISONS,

    "Independent_Measure_Mismatches":
        FINAL_MEASURE_MISMATCHES,

    "Sales_KPIs_Assessed":
        len(KPI_READINESS),

    "Provisional_KPIs":
        provisional_kpis,

    "Deferred_KPIs":
        deferred_kpis,

    "Outstanding_Review_Entries":
        len(REVIEW_REGISTER),

    "Validation_Controls_Assessed":
        total_controls,

    "Validation_Controls_Passed":
        passed_controls,

    "Validation_Controls_Failed":
        failed_controls,

    "Critical_Exceptions":
        critical_exceptions,

    "New_Review_Exceptions":
        review_exceptions,

    "Technical_Validation_Passed":
        TECHNICAL_PASSED,

    "Stage_4_7_3_6_Technically_Completed":
        TECHNICAL_PASSED,

    "Stage_4_7_3_Technically_Completed":
        TECHNICAL_PASSED,

    "Ready_For_Procurement_Accounts_Payable":
        TECHNICAL_PASSED,

    "Business_Metric_Approval_Completed":
        False,

    "Sales_KPIs_Certified":
        0,

    "Enterprise_Reporting_Currency_Confirmed":
        False,

    "PowerBI_Relationships_Implemented":
        False,

    "Previous_Certificate_Run_IDs": {
        filename: record.get("Run_ID")

        for filename, record in CERTIFICATES.items()
    },

    "Previous_Evidence_SHA256":
        EVIDENCE_HASHES,

    "Published_Analytical_Dataset_SHA256":
        PUBLISHED_HASHES,

    "Validation_Report_SHA256":
        report_hashes,

    "Technical_Certification_Document_SHA256": (
        sha256_file(FINAL_DOCUMENT)

        if TECHNICAL_PASSED
        and FINAL_DOCUMENT.is_file()

        else None
    ),

    "Completion_Date":
        completion_date
}

certificate_path = (
    VALIDATION
    / REPORTS["certificate"]
)

certificate_path.write_text(
    json.dumps(
        certificate,
        indent=4,
        ensure_ascii=False
    ),
    encoding="utf-8"
)


# ==========================================================
# 17. EXECUTION LOG AND TERMINAL OUTPUT
# ==========================================================

log(
    f"Final certification status: {STATUS}"
)

log_path = (
    VALIDATION
    / REPORTS["log"]
)

log_path.write_text(
    "\n".join(LOG),
    encoding="utf-8"
)

print(
    "\n" + summary_text,
    flush=True
)

print(
    f"\nSummary report:\n{summary_path}",
    flush=True
)

print(
    f"\nFinal technical certificate:\n{certificate_path}",
    flush=True
)

if TECHNICAL_PASSED:

    print(
        f"\nTechnical certification document:\n"
        f"{FINAL_DOCUMENT}",
        flush=True
    )

    print(
        "\nNEXT STAGE: "
        "4.7.4 - PROCUREMENT AND ACCOUNTS PAYABLE",
        flush=True
    )

    raise SystemExit(0)

raise SystemExit(1)