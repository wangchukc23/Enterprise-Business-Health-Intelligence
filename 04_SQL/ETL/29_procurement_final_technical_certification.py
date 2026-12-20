"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
======================================================================
Stage 4.7.4.6
Script 29: Procurement Final Technical Certification

Version: 1.0
Database access: Read-only
Dependencies: Python standard library

Objectives:
    1. Verify the historical procurement evidence chain.
    2. Validate production and development database preservation.
    3. Independently reconcile published analytical datasets.
    4. Validate analytical primary keys and relationships.
    5. Reconcile monetary and scaled quantity fields.
    6. Verify procurement benchmark calculations.
    7. Preserve aggregation standards and KPI continuity.
    8. Consolidate unresolved review exceptions.
    9. Publish final departmental technical certification.
   10. Establish readiness for Manufacturing and Production.
======================================================================
"""

from pathlib import Path
from datetime import datetime
from decimal import Decimal, localcontext
from collections import Counter
from contextlib import closing
from itertools import zip_longest

import sqlite3
import hashlib
import csv
import json
import math
import time
import traceback
import shutil


# =====================================================================
# 1. CONFIGURATION
# =====================================================================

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

PREVIOUS_RUN_ID = "20261211_061704_081950"

PREVIOUS_CERTIFICATE = (
    VALIDATION
    / "447_procurement_analytical_dataset_certificate.json"
)

MODEL_DOCUMENT = (
    DOCUMENTATION
    / "Procurement_Analytical_Data_Model.md"
)

STANDARDS_DOCUMENT = (
    DOCUMENTATION
    / "Procurement_Calculation_Standards.md"
)

FINAL_DOCUMENT = (
    DOCUMENTATION
    / "Procurement_Accounts_Payable_Technical_Certification.md"
)

ARCHIVE = (
    DATABASE
    / "Backups"
    / "Procurement_Final_Certification_Runs"
    / RUN_ID
)

ARCHIVE.mkdir(parents=True, exist_ok=False)

NULL_TOKEN = r"\N"

CUTOFF = "2027-02-23"

EXPECTED = {
    "Production_Tables": 85,
    "Production_Views": 48,
    "Business_Tables": 82,
    "Audit_Tables": 3,
    "Business_Records": 2270230,
    "Business_Columns": 922,
    "Business_Primary_Keys": 82,
    "Foreign_Keys": 98,
    "Finance_Views": 8,
    "Sales_Views": 20,
    "Procurement_Views": 20,
    "Procurement_View_Records": 438170,
    "Procurement_View_Columns": 334,
    "Existing_Finance_Sales_View_Records": 1011756,
    "All_Analytical_View_Records": 1449926,
    "Datasets": 20,
    "Dataset_Records": 438170,
    "Dataset_Columns": 334,
    "Dataset_Cells": 8569368,
    "Dataset_Null_Cells": 103592,
    "Dataset_Size_Bytes": 49214198,
    "Dataset_Primary_Keys": 20,
    "Analytical_Relationships": 19,
    "Relationship_Observations": 587289,
    "Integer_Fields": 43,
    "Monetary_Fields": 39,
    "Scaled_Quantity_Fields": 3,
    "Intermediate_Fields": 1,
    "Numeric_Values": 1005908,
    "Aggregation_Standards": 24,
    "KPI_Continuity_Records": 10,
    "Provisional_KPI_Calculations": 9
}

SOURCE_TABLES = {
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

CONTROLS = []
EXCEPTIONS = []
LOG_LINES = []

EVIDENCE_REGISTER = []
CERTIFICATE_REGISTER = []
DATABASE_REGISTER = []
SOURCE_REGISTER = []
VIEW_REGISTER = []
DATASET_REGISTER = []
CELL_REGISTER = []
KEY_REGISTER = []
RELATIONSHIP_REGISTER = []
NUMERIC_REGISTER = []
BENCHMARK_REGISTER = []
AGGREGATION_REGISTER = []
KPI_REGISTER = []
HISTORICAL_REVIEW_REGISTER = []
GOVERNANCE_REGISTER = []
CERTIFICATION_REGISTER = []

METRICS = {}

HASHES_BEFORE = {}
HASHES_AFTER = {}

VERIFIED_EVIDENCE = {}
VERIFIED_DATASETS = {}

DATASET_INVENTORY = {}
VIEW_INVENTORY = {}
DATA_DICTIONARY = {}

PREVIOUS = {}

REPORTS = {
    "evidence":
        "449_procurement_final_evidence_verification.csv",

    "certificates":
        "450_procurement_certificate_chain.csv",

    "databases":
        "451_procurement_final_database_validation.csv",

    "sources":
        "452_procurement_final_source_validation.csv",

    "views":
        "453_procurement_final_view_validation.csv",

    "datasets":
        "454_procurement_final_dataset_validation.csv",

    "cells":
        "455_procurement_final_cell_reconciliation.csv",

    "keys":
        "456_procurement_final_key_validation.csv",

    "relationships":
        "457_procurement_final_relationship_validation.csv",

    "numeric":
        "458_procurement_final_numeric_reconciliation.csv",

    "benchmarks":
        "459_procurement_final_benchmark_reconciliation.csv",

    "aggregation":
        "460_procurement_final_aggregation_validation.csv",

    "kpis":
        "461_procurement_final_kpi_continuity.csv",

    "historical_reviews":
        "462_procurement_consolidated_review_register.csv",

    "governance":
        "463_procurement_final_governance_register.csv",

    "certification":
        "464_procurement_final_certification_register.csv",

    "controls":
        "465_procurement_final_validation_controls.csv",

    "exceptions":
        "466_procurement_final_validation_exceptions.csv",

    "summary":
        "467_procurement_final_certification_summary.txt",

    "certificate":
        "468_procurement_final_technical_certificate.json",

    "log":
        "469_procurement_final_certification_execution.log"
}


# =====================================================================
# 2. GENERAL SUPPORT FUNCTIONS
# =====================================================================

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

    log(
        f"{'PASS' if passed else 'FAIL'}: {name}"
    )

    if details:

        log(f"    {details}")

    if not passed:

        EXCEPTIONS.append({
            "Run_ID": RUN_ID,
            "Severity": "CRITICAL",
            "Category": "Technical validation",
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


def write_csv(path, records):

    fields = []

    for row in records:

        for field in row:

            if field not in fields:

                fields.append(field)

    if not fields:

        fields = ["Run_ID", "Status"]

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


def readonly_connection(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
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

    return None if value == NULL_TOKEN else value


def is_true(value):

    return str(value).strip().lower() in {
        "true",
        "1",
        "yes"
    }


def exact_minor(value):

    if value is None:

        return None

    with localcontext() as context:

        context.prec = 40

        amount = Decimal(str(value)) * Decimal(100)

        if amount != amount.to_integral_value():

            raise ValueError(
                f"Nonintegral monetary minor units: {value}"
            )

        return int(amount)


def safe_project_path(path):

    path = path.resolve()

    if not path.is_relative_to(ROOT.resolve()):

        raise ValueError(
            f"Path outside project directory: {path}"
        )

    return path


def ordered_query(view, keys):

    ordering = ", ".join(
        quote(key)
        for key in keys
    )

    return (
        f"SELECT * FROM {quote(view)} "
        f"ORDER BY {ordering}"
    )


def status_pass(value):

    return str(value).strip().upper() in {
        "PASS",
        "PASSED",
        "TRUE",
        "1"
    }


def dataset_column(filename, column):

    path = DATASET_ROOT / filename

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        if column not in reader.fieldnames:

            raise KeyError(
                f"Missing dataset column: {filename}.{column}"
            )

        return [
            decode_value(row[column])
            for row in reader
        ]


def expected_metric(name, actual):

    require(
        f"Certified metric: {name}",
        actual == EXPECTED[name],
        f"Actual={actual}; Expected={EXPECTED[name]}"
    )

    METRICS[name] = actual


# =====================================================================
# 3. EVIDENCE VERIFICATION
# =====================================================================

def verify_file(path, expected_hash=None, category="Evidence"):

    path = safe_project_path(path)

    require(
        f"{category} exists: {path.name}",
        path.is_file()
    )

    key = str(path)

    if key in VERIFIED_EVIDENCE:

        actual = VERIFIED_EVIDENCE[key]

    else:

        actual = sha256(path)

        VERIFIED_EVIDENCE[key] = actual

    if expected_hash is not None:

        require(
            f"{category} checksum: {path.name}",
            actual == str(expected_hash).upper()
        )

    EVIDENCE_REGISTER.append({
        "Run_ID": RUN_ID,
        "Evidence_Category": category,
        "Artifact": path.name,
        "Path": key,
        "Expected_SHA256":
            expected_hash or "Not independently supplied",
        "Actual_SHA256": actual,
        "Status": "PASS"
    })

    return actual


def resolve_evidence_path(filename):

    path = Path(filename)

    if path.is_absolute():

        return safe_project_path(path)

    candidates = [
        VALIDATION / path,
        ROOT / path,
        DOCUMENTATION / path
    ]

    existing = [
        candidate.resolve()
        for candidate in candidates
        if candidate.is_file()
    ]

    existing = list(dict.fromkeys(existing))

    if len(existing) != 1:

        raise RuntimeError(
            f"Cannot uniquely resolve evidence: {filename}"
        )

    return safe_project_path(existing[0])


def verify_hash_register(register, category):

    require(
        f"{category}: valid checksum register",
        isinstance(register, dict)
        and bool(register)
    )

    for filename, expected_hash in register.items():

        require(
            f"{category}: valid SHA256 format: {filename}",
            isinstance(expected_hash, str)
            and len(expected_hash) == 64
            and all(
                character in "0123456789abcdefABCDEF"
                for character in expected_hash
            )
        )

        verify_file(
            resolve_evidence_path(filename),
            expected_hash,
            category
        )


# =====================================================================
# 4. SCRIPT 28 PREREQUISITES
# =====================================================================

def validate_prerequisites():

    section("SCRIPT 28 PREREQUISITE CERTIFICATION")

    verify_file(
        PREVIOUS_CERTIFICATE,
        category="Previous certificate"
    )

    PREVIOUS.update(
        read_json(PREVIOUS_CERTIFICATE)
    )

    expected_fields = {
        "Run_ID": PREVIOUS_RUN_ID,
        "Stage": "4.7.4.5",
        "Technical_Validation_Passed": True,
        "Stage_4_7_4_5_Technically_Completed": True,
        "Ready_For_Script_29": True,
        "Validation_Controls_Assessed": 879,
        "Validation_Controls_Passed": 879,
        "Validation_Controls_Failed": 0,
        "Critical_Exceptions": 0,
        "Review_Exceptions": 16,
        "Dataset_Count": 20,
        "Analytical_Dataset_Publication_Completed": True,
        "Evidence_Publication_Completed": True,
        "All_Databases_Unchanged": True,
        "Source_Data_Modifications": 0,
        "New_Database_Foreign_Keys_Created": 0,
        "Business_Metric_Approval_Completed": False,
        "Original_Enterprise_KPI_Mapping_Approved": False,
        "Procurement_KPIs_Certified": 0,
        "Enterprise_Reporting_Currency_Confirmed": False,
        "Financial_Integration_Approved": False
    }

    for field, expected in expected_fields.items():

        require(
            f"Script 28 certificate: {field}",
            PREVIOUS.get(field) == expected
        )

    require(
        "Script 28 database hashes unchanged",
        PREVIOUS["Database_SHA256_Before"]
        == PREVIOUS["Database_SHA256_After"]
    )

    verify_hash_register(
        PREVIOUS["Validation_Report_SHA256"],
        "Script 28 validation report"
    )

    verify_hash_register(
        PREVIOUS["Input_Evidence_SHA256"],
        "Script 28 inherited evidence"
    )

    verify_file(
        MODEL_DOCUMENT,
        PREVIOUS["Analytical_Data_Model_SHA256"],
        "Analytical model documentation"
    )

    verify_file(
        DATASET_ROOT / "README.md",
        PREVIOUS["Dataset_README_SHA256"],
        "Dataset documentation"
    )

    require(
        "Final certification document does not exist",
        not FINAL_DOCUMENT.exists()
    )

    require(
        "No existing Script 29 reports will be overwritten",
        not any(
            (VALIDATION / filename).exists()
            for filename in REPORTS.values()
        )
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
            f"{name}: matches Script 28 checksum",
            actual
            == PREVIOUS["Database_SHA256_After"][name]
        )


# =====================================================================
# 5. HISTORICAL CERTIFICATE CHAIN
# =====================================================================

def validate_certificate_chain():

    section("HISTORICAL PROCUREMENT CERTIFICATE CHAIN")

    # Discover the actual certificate filenames within the
    # procurement evidence range instead of assuming all names.

    certificates = []

    for path in VALIDATION.glob("*.json"):

        prefix = path.name.split("_", 1)[0]

        if not prefix.isdigit():

            continue

        number = int(prefix)

        if not 278 <= number <= 447:

            continue

        if "certificate" not in path.name.lower():

            continue

        if "procurement" not in path.name.lower():

            continue

        certificates.append((number, path))

    certificates.sort()

    require(
        "Historical procurement certificates discovered",
        bool(certificates)
    )

    required_numbers = {
        339,
        350,
        382,
        392,
        406,
        428,
        447
    }

    discovered_numbers = {
        number
        for number, path in certificates
    }

    require(
        "All mandatory procurement certification milestones present",
        required_numbers.issubset(discovered_numbers),
        f"Discovered={sorted(discovered_numbers)}"
    )

    # Earlier assessment and metric-definition stages may
    # use different certificate names or certificate schemas.

    require(
        "Stage 23 assessment certificate present",
        any(
            278 <= number <= 293
            for number in discovered_numbers
        )
    )

    require(
        "Stage 24 metric-definition certificate present",
        any(
            294 <= number <= 316
            for number in discovered_numbers
        )
    )

    require(
        "Stage 26B implementation certificate present",
        any(
            352 <= number <= 361
            for number in discovered_numbers
        )
    )

    certificates_by_run = {}

    for number, path in certificates:

        verify_file(
            path,
            category="Historical certificate"
        )

        certificate = read_json(path)

        status = str(
            certificate.get("Status", "")
        )

        require(
            f"{path.name}: successful status",
            status.upper().startswith("PASS"),
            status
        )

        if "Technical_Validation_Passed" in certificate:

            require(
                f"{path.name}: technical validation passed",
                certificate["Technical_Validation_Passed"]
                is True
            )

        if "Critical_Exceptions" in certificate:

            require(
                f"{path.name}: zero critical exceptions",
                int(certificate["Critical_Exceptions"]) == 0
            )

        if "Validation_Controls_Failed" in certificate:

            require(
                f"{path.name}: zero failed controls",
                int(
                    certificate["Validation_Controls_Failed"]
                ) == 0
            )

        if (
            "Validation_Controls_Assessed" in certificate
            and "Validation_Controls_Passed" in certificate
        ):

            require(
                f"{path.name}: complete control reconciliation",
                int(
                    certificate["Validation_Controls_Assessed"]
                )
                == int(
                    certificate["Validation_Controls_Passed"]
                )
            )

        report_register = certificate.get(
            "Validation_Report_SHA256"
        )

        if report_register:

            verify_hash_register(
                report_register,
                f"Historical reports {number}"
            )

        else:

            review(
                "Historical evidence",
                f"{path.name} has no standard report hash register",
                "Certificate retained; report-level checksum "
                "coverage is limited to available registers."
            )

        run = certificate.get("Run_ID")

        require(
            f"{path.name}: valid run identifier",
            isinstance(run, str)
            and bool(run.strip())
        )

        require(
            f"{path.name}: unique certificate run identifier",
            run not in certificates_by_run
        )

        certificates_by_run[run] = certificate

        CERTIFICATE_REGISTER.append({
            "Run_ID": RUN_ID,
            "Historical_Certificate": path.name,
            "Historical_Run_ID": run,
            "Historical_Stage":
                certificate.get("Stage", ""),
            "Historical_Status": status,
            "Controls_Assessed":
                certificate.get(
                    "Validation_Controls_Assessed",
                    ""
                ),
            "Controls_Passed":
                certificate.get(
                    "Validation_Controls_Passed",
                    ""
                ),
            "Critical_Exceptions":
                certificate.get(
                    "Critical_Exceptions",
                    ""
                ),
            "Report_Hash_Register_Present":
                bool(report_register),
            "Historical_Review_Exceptions":
                certificate.get(
                    "Review_Exceptions",
                    ""
                ),
            "Status": "PASS"
        })

    # Verify the directly documented recent stage transitions.

    chain_links = [
        (
            447,
            "Previous_Precision_Run_ID",
            428
        ),
        (
            406,
            "Previous_Traceability_Run_ID",
            392
        ),
        (
            406,
            "Previous_Independent_Validation_Run_ID",
            382
        )
    ]

    by_number = {
        number: read_json(path)
        for number, path in certificates
    }

    for later, field, earlier in chain_links:

        require(
            f"Certificate continuity: {earlier} -> {later}",
            by_number[later].get(field)
            == by_number[earlier].get("Run_ID")
        )

    # Other links are inspected when their referenced
    # certificate is available in the published evidence.

    resolved_links = 0
    unresolved_links = 0

    for run, certificate in certificates_by_run.items():

        for field, value in certificate.items():

            if not (
                field.startswith("Previous_")
                and field.endswith("_Run_ID")
            ):

                continue

            if not isinstance(value, str) or not value:

                continue

            if value in certificates_by_run:

                control(
                    f"Historical run reference resolved: {field}",
                    value != run,
                    f"{run} -> {value}"
                )

                resolved_links += 1

            else:

                unresolved_links += 1

                review(
                    "Historical certificate continuity",
                    f"Referenced run not in published certificate set: {value}",
                    f"Referencing run={run}; field={field}. "
                    "May represent an archived preflight or setup run."
                )

    precision = by_number[428]

    standards_hash = (
        precision.get("Calculation_Standards_SHA256")
        or precision.get(
            "Calculation_Standards_Document_SHA256"
        )
    )

    require(
        "Precision calculation standards checksum available",
        bool(standards_hash)
    )

    verify_file(
        STANDARDS_DOCUMENT,
        standards_hash,
        "Calculation standards"
    )

    METRICS.update({
        "Historical_Certificates_Verified":
            len(CERTIFICATE_REGISTER),

        "Historical_Run_Links_Resolved":
            resolved_links,

        "Historical_Run_Links_Requiring_Review":
            unresolved_links
    })


# =====================================================================
# 6. DATABASE INTEGRITY
# =====================================================================

def validate_database_integrity():

    section("PRODUCTION AND DEVELOPMENT DATABASE INTEGRITY")

    for name, path in DATABASES.items():

        with closing(
            readonly_connection(path)
        ) as connection:

            integrity = connection.execute(
                "PRAGMA integrity_check"
            ).fetchall()

            violations = connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()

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
            f"{name}: integrity check passed",
            integrity == [("ok",)]
        )

        require(
            f"{name}: zero foreign key violations",
            not violations
        )

        require(
            f"{name}: 85 tables preserved",
            table_count == 85
        )

        DATABASE_REGISTER.append({
            "Run_ID": RUN_ID,
            "Database": name,
            "Path": str(path),
            "Tables": table_count,
            "Views": view_count,
            "Integrity_Check": "PASS",
            "Foreign_Key_Violations": len(violations),
            "SHA256_Before": HASHES_BEFORE[name],
            "SHA256_After": "",
            "Unchanged": "",
            "Status": "PASS"
        })

    require(
        "Four databases independently assessed",
        len(DATABASE_REGISTER) == 4
    )


# =====================================================================
# 7. ENTERPRISE SOURCE SCHEMA VALIDATION
# =====================================================================

def validate_source_schema(connection):

    section("ENTERPRISE SOURCE SCHEMA VALIDATION")

    tables = [
        row[0]
        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        )
    ]

    business_tables = [
        table
        for table in tables
        if not table.startswith("audit_")
    ]

    audit_tables = [
        table
        for table in tables
        if table.startswith("audit_")
    ]

    expected_metric(
        "Production_Tables",
        len(tables)
    )

    expected_metric(
        "Business_Tables",
        len(business_tables)
    )

    expected_metric(
        "Audit_Tables",
        len(audit_tables)
    )

    total_records = 0
    total_columns = 0
    total_primary_keys = 0
    total_foreign_keys = 0

    procurement_records = 0
    procurement_columns = 0

    for table in business_tables:

        schema = connection.execute(
            f"PRAGMA table_info({quote(table)})"
        ).fetchall()

        primary_key = [
            row[1]
            for row in sorted(
                schema,
                key=lambda row: row[5]
            )
            if row[5] > 0
        ]

        foreign_keys = connection.execute(
            f"PRAGMA foreign_key_list({quote(table)})"
        ).fetchall()

        foreign_key_count = len({
            row[0]
            for row in foreign_keys
        })

        records = scalar(
            connection,
            f"SELECT COUNT(*) FROM {quote(table)}"
        )

        require(
            f"{table}: declared primary key preserved",
            bool(primary_key)
        )

        if table in SOURCE_TABLES:

            require(
                f"{table}: certified source record count",
                records == SOURCE_TABLES[table]
            )

            procurement_records += records

            procurement_columns += len(schema)

        SOURCE_REGISTER.append({
            "Run_ID": RUN_ID,
            "Table": table,
            "Department":
                "Procurement"
                if table in SOURCE_TABLES
                else "Other enterprise department",
            "Records": records,
            "Columns": len(schema),
            "Primary_Key": "|".join(primary_key),
            "Foreign_Key_Count": foreign_key_count,
            "Status": "PASS"
        })

        total_records += records

        total_columns += len(schema)

        total_primary_keys += int(bool(primary_key))

        total_foreign_keys += foreign_key_count

    expected_metric(
        "Business_Records",
        total_records
    )

    expected_metric(
        "Business_Columns",
        total_columns
    )

    expected_metric(
        "Business_Primary_Keys",
        total_primary_keys
    )

    expected_metric(
        "Foreign_Keys",
        total_foreign_keys
    )

    require(
        "Nine procurement source tables preserved",
        set(SOURCE_TABLES).issubset(business_tables)
    )

    require(
        "247407 procurement source records preserved",
        procurement_records == 247407
    )

    require(
        "95 procurement source columns preserved",
        procurement_columns == 95
    )

    METRICS.update({
        "Procurement_Source_Tables": 9,
        "Procurement_Source_Records": procurement_records,
        "Procurement_Source_Columns": procurement_columns
    })


# =====================================================================
# 8. ANALYTICAL VIEW VALIDATION
# =====================================================================

def validate_views(connection):

    section("PRODUCTION ANALYTICAL VIEW VALIDATION")

    views = [
        row[0]
        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
            ORDER BY name
            """
        )
    ]

    finance = [
        view
        for view in views
        if view.startswith("vw_fin_")
    ]

    sales = [
        view
        for view in views
        if view.startswith("vw_sales_")
    ]

    procurement = [
        view
        for view in views
        if view.startswith("vw_prc_")
    ]

    expected_metric(
        "Production_Views",
        len(views)
    )

    expected_metric(
        "Finance_Views",
        len(finance)
    )

    expected_metric(
        "Sales_Views",
        len(sales)
    )

    expected_metric(
        "Procurement_Views",
        len(procurement)
    )

    require(
        "Exact procurement view inventory preserved",
        set(procurement) == set(EXPECTED_VIEWS)
    )

    total_records = 0

    procurement_records = 0

    procurement_columns = 0

    existing_records = 0

    for view in views:

        records = scalar(
            connection,
            f"SELECT COUNT(*) FROM {quote(view)}"
        )

        schema = connection.execute(
            f"PRAGMA table_info({quote(view)})"
        ).fetchall()

        columns = [
            row[1]
            for row in schema
        ]

        require(
            f"{view}: unique column names",
            len(columns) == len(set(columns))
        )

        definition = scalar(
            connection,
            """
            SELECT sql
            FROM sqlite_master
            WHERE type = 'view'
              AND name = ?
            """,
            (view,)
        )

        definition_hash = hashlib.sha256(
            definition.encode("utf-8")
        ).hexdigest().upper()

        if view in EXPECTED_VIEWS:

            require(
                f"{view}: certified record count",
                records == EXPECTED_VIEWS[view]
            )

            procurement_records += records

            procurement_columns += len(columns)

            department = "Procurement"

        else:

            existing_records += records

            department = (
                "Finance"
                if view in finance
                else "Sales"
            )

        VIEW_INVENTORY[view] = {
            "Columns": columns,
            "Records": records
        }

        VIEW_REGISTER.append({
            "Run_ID": RUN_ID,
            "View": view,
            "Department": department,
            "Records": records,
            "Columns": len(columns),
            "SQL_Definition_SHA256": definition_hash,
            "Status": "PASS"
        })

        total_records += records

    expected_metric(
        "Procurement_View_Records",
        procurement_records
    )

    expected_metric(
        "Procurement_View_Columns",
        procurement_columns
    )

    expected_metric(
        "Existing_Finance_Sales_View_Records",
        existing_records
    )

    expected_metric(
        "All_Analytical_View_Records",
        total_records
    )


# =====================================================================
# 9. PUBLISHED DATASET INVENTORY
# =====================================================================

def load_dataset_inventory():

    section("PUBLISHED ANALYTICAL DATASET INVENTORY")

    inventory_path = (
        VALIDATION
        / "431_procurement_analytical_dataset_inventory.csv"
    )

    dictionary_path = (
        VALIDATION
        / "432_procurement_analytical_data_dictionary.csv"
    )

    inventory = read_csv(inventory_path)

    dictionary = read_csv(dictionary_path)

    expected_metric(
        "Datasets",
        len(inventory)
    )

    expected_metric(
        "Dataset_Columns",
        len(dictionary)
    )

    for row in inventory:

        filename = row["Dataset"]

        require(
            f"Safe dataset filename: {filename}",
            Path(filename).name == filename
            and filename.endswith(".csv")
        )

        require(
            f"{filename}: unique inventory entry",
            filename not in DATASET_INVENTORY
        )

        require(
            f"{filename}: correct preparation run",
            row["Run_ID"] == PREVIOUS_RUN_ID
        )

        require(
            f"{filename}: known production view",
            row["Source_View"] in EXPECTED_VIEWS
        )

        DATASET_INVENTORY[filename] = row

    for row in dictionary:

        filename = row["Dataset"]

        require(
            f"Dictionary dataset exists: {filename}",
            filename in DATASET_INVENTORY
        )

        DATA_DICTIONARY.setdefault(
            filename,
            []
        ).append(row)

    require(
        "Exact published CSV inventory",
        {
            path.name
            for path in DATASET_ROOT.glob("*.csv")
        }
        == set(DATASET_INVENTORY)
        == set(PREVIOUS["Dataset_SHA256"])
    )

    require(
        "Each procurement view represented exactly once",
        Counter(
            row["Source_View"]
            for row in inventory
        )
        == Counter(EXPECTED_VIEWS.keys())
    )

    for filename, row in DATASET_INVENTORY.items():

        path = DATASET_ROOT / filename

        actual = sha256(path)

        require(
            f"{filename}: published checksum preserved",
            actual
            == PREVIOUS["Dataset_SHA256"][filename]
            == row["SHA256"]
        )

        require(
            f"{filename}: file size preserved",
            path.stat().st_size
            == int(row["File_Size_Bytes"])
        )

        VERIFIED_DATASETS[filename] = actual

    expected_metric(
        "Dataset_Size_Bytes",
        sum(
            (DATASET_ROOT / filename).stat().st_size
            for filename in DATASET_INVENTORY
        )
    )


# =====================================================================
# 10. INDEPENDENT FULL CELL RECONCILIATION
# =====================================================================

def validate_dataset_cells(connection):

    section("INDEPENDENT PUBLISHED DATASET CELL RECONCILIATION")

    total_records = 0
    total_cells = 0
    total_nulls = 0
    total_mismatches = 0

    sentinel = object()

    for filename, inventory in DATASET_INVENTORY.items():

        view = inventory["Source_View"]

        keys = inventory["Primary_Key"].split("|")

        expected_columns = VIEW_INVENTORY[view]["Columns"]

        dictionary = sorted(
            DATA_DICTIONARY[filename],
            key=lambda row: int(row["Column_Position"])
        )

        require(
            f"{filename}: dictionary column order",
            [
                row["Column"]
                for row in dictionary
            ] == expected_columns
        )

        compared = Counter()

        mismatches = Counter()

        nulls = Counter()

        empty_strings = Counter()

        records = 0

        with (DATASET_ROOT / filename).open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.reader(file)

            header = next(reader)

            require(
                f"{filename}: exact SQL header preserved",
                header == expected_columns
            )

            cursor = connection.execute(
                ordered_query(view, keys)
            )

            for csv_row, sql_row in zip_longest(
                reader,
                cursor,
                fillvalue=sentinel
            ):

                if (
                    csv_row is sentinel
                    or sql_row is sentinel
                ):

                    raise RuntimeError(
                        f"SQL and CSV record count mismatch: {filename}"
                    )

                if len(csv_row) != len(header):

                    raise RuntimeError(
                        f"Invalid CSV row width: {filename}"
                    )

                for column, csv_value, sql_value in zip(
                    header,
                    csv_row,
                    sql_row
                ):

                    compared[column] += 1

                    if csv_value != encode_value(sql_value):

                        mismatches[column] += 1

                    if csv_value == NULL_TOKEN:

                        nulls[column] += 1

                    elif csv_value == "":

                        empty_strings[column] += 1

                records += 1

        require(
            f"{filename}: expected records",
            records
            == int(inventory["Records"])
            == EXPECTED_VIEWS[view]
        )

        require(
            f"{filename}: expected column count",
            len(header) == int(inventory["Columns"])
        )

        for dictionary_row in dictionary:

            column = dictionary_row["Column"]

            require(
                f"{filename}.{column}: zero cell mismatches",
                mismatches[column] == 0
            )

            require(
                f"{filename}.{column}: null count preserved",
                nulls[column]
                == int(dictionary_row["Null_Values"])
            )

            require(
                f"{filename}.{column}: empty string count preserved",
                empty_strings[column]
                == int(dictionary_row["Empty_Strings"])
            )

            CELL_REGISTER.append({
                "Run_ID": RUN_ID,
                "Dataset": filename,
                "Source_View": view,
                "Column": column,
                "Cells_Compared": compared[column],
                "Mismatches": mismatches[column],
                "Null_Values": nulls[column],
                "Empty_Strings": empty_strings[column],
                "Status": "PASS"
            })

        cells = sum(compared.values())

        dataset_nulls = sum(nulls.values())

        dataset_mismatches = sum(mismatches.values())

        require(
            f"{filename}: total cells preserved",
            cells == int(inventory["Cells"])
        )

        require(
            f"{filename}: total nulls preserved",
            dataset_nulls
            == int(inventory["Null_Cells"])
        )

        DATASET_REGISTER.append({
            "Run_ID": RUN_ID,
            "Dataset": filename,
            "Source_View": view,
            "Records": records,
            "Columns": len(header),
            "Cells_Compared": cells,
            "Null_Cells": dataset_nulls,
            "Cell_Mismatches": dataset_mismatches,
            "SHA256": VERIFIED_DATASETS[filename],
            "Status": "PASS"
        })

        total_records += records

        total_cells += cells

        total_nulls += dataset_nulls

        total_mismatches += dataset_mismatches

    expected_metric(
        "Dataset_Records",
        total_records
    )

    expected_metric(
        "Dataset_Cells",
        total_cells
    )

    expected_metric(
        "Dataset_Null_Cells",
        total_nulls
    )

    require(
        "Zero published analytical cell mismatches",
        total_mismatches == 0
    )

    METRICS["Dataset_Cell_Mismatches"] = total_mismatches


# =====================================================================
# 11. PRIMARY KEY CERTIFICATION
# =====================================================================

def validate_primary_keys():

    section("FINAL ANALYTICAL PRIMARY KEY CERTIFICATION")

    total_duplicates = 0

    total_null_keys = 0

    for filename, inventory in DATASET_INVENTORY.items():

        keys = inventory["Primary_Key"].split("|")

        seen = set()

        duplicates = 0

        null_keys = 0

        records = 0

        with (DATASET_ROOT / filename).open(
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

                if key in seen:

                    duplicates += 1

                seen.add(key)

                records += 1

        require(
            f"{filename}: zero duplicate keys",
            duplicates == 0
        )

        require(
            f"{filename}: zero null keys",
            null_keys == 0
        )

        require(
            f"{filename}: distinct key reconciliation",
            len(seen) == records
            == int(inventory["Records"])
        )

        KEY_REGISTER.append({
            "Run_ID": RUN_ID,
            "Dataset": filename,
            "Primary_Key": "|".join(keys),
            "Records": records,
            "Distinct_Keys": len(seen),
            "Duplicate_Keys": duplicates,
            "Null_Keys": null_keys,
            "Status": "PASS"
        })

        total_duplicates += duplicates

        total_null_keys += null_keys

    expected_metric(
        "Dataset_Primary_Keys",
        len(KEY_REGISTER)
    )

    METRICS.update({
        "Duplicate_Primary_Keys": total_duplicates,
        "Null_Primary_Keys": total_null_keys
    })


# =====================================================================
# 12. ANALYTICAL RELATIONSHIP CERTIFICATION
# =====================================================================

def validate_relationships():

    section("FINAL ANALYTICAL RELATIONSHIP CERTIFICATION")

    previous = read_csv(
        VALIDATION
        / "435_procurement_dataset_relationship_validation.csv"
    )

    definitions = read_csv(
        VALIDATION
        / "436_procurement_analytical_relationship_register.csv"
    )

    expected_metric(
        "Analytical_Relationships",
        len(previous)
    )

    require(
        "Relationship definition count preserved",
        len(definitions) == len(previous)
    )

    definition_index = {}

    for row in definitions:

        key = (
            row["Parent_Dataset"],
            row["Parent_Key"],
            row["Child_Dataset"],
            row["Child_Key"]
        )

        require(
            f"Unique relationship definition: {key}",
            key not in definition_index
        )

        definition_index[key] = row

        require(
            f"Relationship remains inactive by default: {key}",
            not is_true(
                row["PowerBI_Active_By_Default"]
            )
        )

        require(
            f"Relationship remains business-unapproved: {key}",
            not is_true(row["Business_Approved"])
        )

        require(
            f"No database foreign key created: {key}",
            not is_true(
                row["Database_Foreign_Key_Created"]
            )
        )

    cache = {}

    def values(filename, column):

        key = (filename, column)

        if key not in cache:

            cache[key] = dataset_column(
                filename,
                column
            )

        return cache[key]

    total_observations = 0

    total_orphans = 0

    for row in previous:

        parent = row["Parent_Dataset"]

        parent_column = row["Parent_Column"]

        child = row["Child_Dataset"]

        child_column = row["Child_Column"]

        relationship = (
            parent,
            parent_column,
            child,
            child_column
        )

        require(
            f"Relationship definition preserved: {relationship}",
            relationship in definition_index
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

        populated = [
            value
            for value in child_values
            if value is not None
        ]

        counts = Counter(populated)

        orphans = sum(
            count
            for value, count in counts.items()
            if value not in parent_keys
        )

        cardinality = (
            "One-to-one"
            if len(counts) == len(populated)
            else "One-to-many"
        )

        null_children = (
            len(child_values) - len(populated)
        )

        require(
            f"Relationship parent key unique: {relationship}",
            len(parent_keys) == len(parent_values)
        )

        require(
            f"Relationship zero orphans: {relationship}",
            orphans == 0
        )

        require(
            f"Relationship cardinality preserved: {relationship}",
            cardinality == row["Observed_Cardinality"]
        )

        require(
            f"Relationship observations preserved: {relationship}",
            len(populated)
            == int(row["Populated_Child_Keys"])
        )

        require(
            f"Relationship null keys preserved: {relationship}",
            null_children
            == int(row["Null_Child_Keys"])
        )

        if (
            row["Relationship_Provenance"]
            == "Derived grain alignment"
        ):

            require(
                f"Derived analytical grain preserved: {relationship}",
                parent_keys == set(populated)
                and len(parent_values) == len(child_values)
                and null_children == 0
                and cardinality == "One-to-one"
            )

        RELATIONSHIP_REGISTER.append({
            "Run_ID": RUN_ID,
            "Parent_Dataset": parent,
            "Parent_Column": parent_column,
            "Child_Dataset": child,
            "Child_Column": child_column,
            "Observed_Cardinality": cardinality,
            "Populated_Child_Keys": len(populated),
            "Null_Child_Keys": null_children,
            "Orphan_Keys": orphans,
            "Business_Approved": False,
            "PowerBI_Active_By_Default": False,
            "Status": "PASS"
        })

        total_observations += len(populated)

        total_orphans += orphans

    expected_metric(
        "Relationship_Observations",
        total_observations
    )

    require(
        "Zero analytical relationship orphans",
        total_orphans == 0
    )

    METRICS["Relationship_Orphans"] = total_orphans


# =====================================================================
# 13. EXACT NUMERIC CERTIFICATION
# =====================================================================

def validate_numeric_fields(connection):

    section("FINAL EXACT NUMERIC CERTIFICATION")

    monetary = read_csv(
        VALIDATION
        / "437_procurement_dataset_monetary_reconciliation.csv"
    )

    quantity = read_csv(
        VALIDATION
        / "438_procurement_dataset_quantity_reconciliation.csv"
    )

    specifications = monetary + quantity

    expected_metric(
        "Integer_Fields",
        len(specifications)
    )

    total_values = 0

    monetary_fields = 0

    quantity_fields = 0

    intermediate_fields = 0

    observed_fields = set()

    for row in specifications:

        filename = row["Dataset"]

        view = row["Source_View"]

        column = row["Column"]

        field = (view, column)

        require(
            f"Unique numeric specification: {view}.{column}",
            field not in observed_fields
        )

        observed_fields.add(field)

        require(
            f"Numeric field exists: {view}.{column}",
            filename in DATASET_INVENTORY
            and column in VIEW_INVENTORY[view]["Columns"]
        )

        values = dataset_column(
            filename,
            column
        )

        populated = [
            value
            for value in values
            if value is not None
        ]

        integer_values = []

        for value in populated:

            number = int(value)

            if str(number) != value:

                raise ValueError(
                    f"Noncanonical integer: {view}.{column}"
                )

            integer_values.append(number)

        csv_total = sum(integer_values)

        sql_count, sql_total = connection.execute(
            f"""
            SELECT
                COUNT({quote(column)}),
                SUM({quote(column)})
            FROM {quote(view)}
            """
        ).fetchone()

        sql_total = (
            0 if sql_total is None else sql_total
        )

        require(
            f"{view}.{column}: exact numeric sum",
            csv_total
            == sql_total
            == int(
                Decimal(row["CSV_Integer_Total"])
            )
        )

        require(
            f"{view}.{column}: populated count preserved",
            len(populated)
            == sql_count
            == int(row["Populated_Values"])
        )

        require(
            f"{view}.{column}: null count preserved",
            len(values) - len(populated)
            == int(row["Null_Values"])
        )

        require(
            f"{view}.{column}: safe integer aggregation",
            sum(abs(value) for value in integer_values)
            <= 9223372036854775807
        )

        if column.endswith("Minor"):

            category = "Monetary minor units"

            monetary_fields += 1

        elif column.endswith("Scaled"):

            category = "Scaled quantity"

            quantity_fields += 1

        else:

            category = "Intermediate calculation"

            intermediate_fields += 1

        NUMERIC_REGISTER.append({
            "Run_ID": RUN_ID,
            "Dataset": filename,
            "Source_View": view,
            "Column": column,
            "Numeric_Category": category,
            "Populated_Values": len(populated),
            "CSV_Integer_Total": csv_total,
            "SQL_Integer_Total": sql_total,
            "Difference": csv_total - sql_total,
            "Business_Aggregation_Approved": False,
            "Status": "PASS"
        })

        total_values += len(populated)

    expected_metric(
        "Monetary_Fields",
        monetary_fields
    )

    expected_metric(
        "Scaled_Quantity_Fields",
        quantity_fields
    )

    expected_metric(
        "Intermediate_Fields",
        intermediate_fields
    )

    expected_metric(
        "Numeric_Values",
        total_values
    )

    METRICS["Numeric_Reconciliation_Failures"] = 0


# =====================================================================
# 14. INDEPENDENT SOURCE MONETARY RECONCILIATION
# =====================================================================

def record_benchmark(name, actual, expected, tolerance=0):

    actual_decimal = Decimal(str(actual))

    expected_decimal = Decimal(str(expected))

    difference = actual_decimal - expected_decimal

    passed = abs(difference) <= Decimal(str(tolerance))

    BENCHMARK_REGISTER.append({
        "Run_ID": RUN_ID,
        "Benchmark": name,
        "Independent_Result": str(actual_decimal),
        "Expected_Result": str(expected_decimal),
        "Difference": str(difference),
        "Tolerance": str(tolerance),
        "Status": "PASS" if passed else "FAIL"
    })

    require(
        f"Benchmark: {name}",
        passed,
        f"Actual={actual}; Expected={expected}"
    )


def validate_source_monetary(connection):

    section("INDEPENDENT SOURCE MONETARY BENCHMARKS")

    specifications = [
        (
            "PurchaseOrder",
            "OrderTotal",
            5395414552
        ),
        (
            "PurchaseOrderLine",
            "LineTotal",
            5395414552
        ),
        (
            "GoodsReceiptLine",
            "ExtendedStandardCost",
            5333688022
        ),
        (
            "PurchaseInvoice",
            "SubTotal",
            5630472449
        ),
        (
            "PurchaseInvoice",
            "TaxAmount",
            15658838
        ),
        (
            "PurchaseInvoice",
            "GrandTotal",
            5646131287
        ),
        (
            "PurchaseInvoiceLine",
            "LineTotal",
            5630472449
        ),
        (
            "DisbursementPayment",
            "Amount",
            5195154450
        )
    ]

    totals = {}

    values_validated = 0

    for table, column, expected in specifications:

        total = 0

        for (value,) in connection.execute(
            f"""
            SELECT {quote(column)}
            FROM {quote(table)}
            """
        ):

            if value is None:

                continue

            total += exact_minor(value)

            values_validated += 1

        totals[(table, column)] = total

        record_benchmark(
            f"Source monetary total: {table}.{column}",
            total,
            expected
        )

    record_benchmark(
        "Purchase order header-line reconciliation",
        totals[("PurchaseOrder", "OrderTotal")]
        - totals[("PurchaseOrderLine", "LineTotal")],
        0
    )

    record_benchmark(
        "Purchase invoice header-line reconciliation",
        totals[("PurchaseInvoice", "SubTotal")]
        - totals[("PurchaseInvoiceLine", "LineTotal")],
        0
    )

    record_benchmark(
        "Purchase invoice subtotal plus tax",
        totals[("PurchaseInvoice", "SubTotal")]
        + totals[("PurchaseInvoice", "TaxAmount")],
        totals[("PurchaseInvoice", "GrandTotal")]
    )

    record_benchmark(
        "Aggregate invoice-payment balance equation",
        totals[("PurchaseInvoice", "GrandTotal")]
        - totals[("DisbursementPayment", "Amount")],
        450976837
    )

    METRICS["Independent_Source_Monetary_Values"] = (
        values_validated
    )


# =====================================================================
# 15. CORE ANALYTICAL BENCHMARKS
# =====================================================================

def validate_analytical_benchmarks():

    section("FINAL PROCUREMENT ANALYTICAL BENCHMARKS")

    by_view = {
        row["Source_View"]: filename
        for filename, row in DATASET_INVENTORY.items()
    }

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

    for view, column, expected in specifications:

        actual = sum(
            int(value)
            for value in dataset_column(
                by_view[view],
                column
            )
            if value is not None
        )

        record_benchmark(
            f"Analytical total: {view}.{column}",
            actual,
            expected
        )

    balance = read_csv(
        DATASET_ROOT
        / by_view["vw_prc_invoice_balance"]
    )

    require(
        "Fixed reporting cutoff preserved",
        {
            row["ReportingCutoff"]
            for row in balance
        } == {CUTOFF}
    )

    overdue = sum(
        int(row["OutstandingBalanceMinor"])
        for row in balance
        if decode_value(row["OverdueDays"]) is not None
        and int(row["OverdueDays"]) > 0
    )

    settled = sum(
        decode_value(row["SettlementDate"]) is not None
        for row in balance
    )

    ontime = sum(
        row["OnTimeSettlement"] == "1"
        for row in balance
    )

    record_benchmark(
        "Overdue invoice balance",
        overdue,
        440536291
    )

    record_benchmark(
        "Settled invoices",
        settled,
        36980
    )

    record_benchmark(
        "On-time settled invoices",
        ontime,
        12890
    )

    with localcontext() as context:

        context.prec = 30

        settlement_rate = (
            Decimal(ontime)
            / Decimal(settled)
            * Decimal(100)
        )

        overdue_rate = (
            Decimal(overdue)
            / Decimal(450976837)
            * Decimal(100)
        )

    record_benchmark(
        "On-time settlement percentage",
        settlement_rate,
        Decimal("34.856679"),
        Decimal("0.000001")
    )

    METRICS.update({
        "Recorded_Purchase_Commitments_Minor":
            5395414552,

        "Recorded_Invoice_Total_Minor":
            5646131287,

        "Recorded_Payments_Minor":
            5195154450,

        "Outstanding_Balance_Minor":
            450976837,

        "Overdue_Balance_Minor":
            overdue,

        "Purchase_Price_Variance_Minor":
            25657720,

        "Settled_Invoices":
            settled,

        "On_Time_Settled_Invoices":
            ontime,

        "On_Time_Settlement_Percentage":
            str(
                settlement_rate.quantize(
                    Decimal("0.000001")
                )
            ),

        "Overdue_Balance_Percentage":
            str(
                overdue_rate.quantize(
                    Decimal("0.000001")
                )
            ),

        "Reporting_Cutoff":
            CUTOFF
    })


# =====================================================================
# 16. HISTORICAL INDEPENDENT BENCHMARK PRESERVATION
# Version 1.1 — Corrected tolerance interpretation
# =====================================================================

def validate_historical_benchmarks():

    section("HISTORICAL INDEPENDENT BENCHMARK PRESERVATION")

    rows = read_csv(
        VALIDATION
        / "376_procurement_benchmark_reconciliation.csv"
    )

    require(
        "40 independent procurement benchmarks retained",
        len(rows) == 40
    )

    exact_comparisons = 0

    tolerance_comparisons = 0

    observed_benchmarks = set()

    for row in rows:

        benchmark = row["Benchmark"].strip()

        require(
            f"Unique historical benchmark: {benchmark}",
            bool(benchmark)
            and benchmark not in observed_benchmarks
        )

        observed_benchmarks.add(benchmark)

        require(
            f"Historical benchmark passed: {benchmark}",
            status_pass(row["Status"])
        )

        # -------------------------------------------------------------
        # Validate expected and independently calculated values.
        # -------------------------------------------------------------

        expected_text = str(
            row["Expected_Result"]
        ).strip()

        actual_text = str(
            row["Independent_Result"]
        ).strip()

        require(
            f"Historical benchmark values populated: {benchmark}",
            bool(expected_text)
            and bool(actual_text)
        )

        expected = Decimal(expected_text)

        actual = Decimal(actual_text)

        require(
            f"Historical benchmark values finite: {benchmark}",
            expected.is_finite()
            and actual.is_finite()
        )

        # -------------------------------------------------------------
        # Interpret the original tolerance convention.
        #
        # Blank tolerance:
        #     Exact equality required.
        #
        # Numeric tolerance:
        #     Absolute difference must not exceed tolerance.
        #
        # Invalid nonblank tolerance:
        #     Execution must fail.
        # -------------------------------------------------------------

        tolerance_text = row["Tolerance"]

        if tolerance_text is None:

            tolerance_text = ""

        tolerance_text = str(
            tolerance_text
        ).strip()

        if tolerance_text == "":

            tolerance = Decimal("0")

            comparison_method = "Exact equality"

            exact_comparisons += 1

        else:

            tolerance = Decimal(tolerance_text)

            comparison_method = "Numeric tolerance"

            tolerance_comparisons += 1

        require(
            f"Historical benchmark tolerance valid: {benchmark}",
            tolerance.is_finite()
            and tolerance >= Decimal("0"),
            f"Original tolerance={tolerance_text!r}; "
            f"Effective tolerance={tolerance}"
        )

        # -------------------------------------------------------------
        # Independently recheck historical benchmark arithmetic.
        # Use high precision to preserve long Decimal values.
        # -------------------------------------------------------------

        with localcontext() as context:

            context.prec = max(
                120,
                len(expected.as_tuple().digits) + 20,
                len(actual.as_tuple().digits) + 20
            )

            difference = abs(actual - expected)

            passed = difference <= tolerance

        require(
            f"Historical benchmark arithmetic: {benchmark}",
            passed,
            f"Expected={expected}; "
            f"Actual={actual}; "
            f"Difference={difference}; "
            f"Tolerance={tolerance}; "
            f"Method={comparison_method}"
        )

    # -------------------------------------------------------------
    # Confirm complete benchmark comparison coverage.
    # -------------------------------------------------------------

    require(
        "All historical benchmarks independently rechecked",
        exact_comparisons + tolerance_comparisons == 40
    )

    require(
        "Historical exact-equality benchmark count preserved",
        exact_comparisons == 34,
        f"Actual={exact_comparisons}; Expected=34"
    )

    require(
        "Historical tolerance-based benchmark count preserved",
        tolerance_comparisons == 6,
        f"Actual={tolerance_comparisons}; Expected=6"
    )

    # -------------------------------------------------------------
    # Original procurement benchmark traceability.
    # -------------------------------------------------------------

    traceability = read_csv(
        VALIDATION
        / "385_procurement_benchmark_traceability.csv"
    )

    require(
        "33 original procurement benchmarks traceable",
        len(traceability) == 33
    )

    for row in traceability:

        require(
            f"Original benchmark traceability: "
            f"{row['Original_Measure']}",
            status_pass(row["Status"])
        )

    # -------------------------------------------------------------
    # Historical SQL dependency reconciliation.
    # -------------------------------------------------------------

    dependencies = read_csv(
        VALIDATION
        / "387_procurement_dependency_reconciliation.csv"
    )

    require(
        "40 procurement dependencies retained",
        len(dependencies) == 40
    )

    require(
        "All historical dependency comparisons passed",
        all(
            status_pass(row["Status"])
            for row in dependencies
        )
    )

    # -------------------------------------------------------------
    # Final historical benchmark metrics.
    # -------------------------------------------------------------

    METRICS.update({

        "Historical_Independent_Benchmarks_Verified":
            len(rows),

        "Historical_Exact_Equality_Benchmarks":
            exact_comparisons,

        "Historical_Tolerance_Based_Benchmarks":
            tolerance_comparisons,

        "Historical_Benchmark_Arithmetic_Failures":
            0,

        "Original_Benchmark_Traceability_Records":
            len(traceability),

        "Historical_Dependencies_Verified":
            len(dependencies)
    })

    log(
        f"Historical exact-equality comparisons: "
        f"{exact_comparisons}"
    )

    log(
        f"Historical tolerance-based comparisons: "
        f"{tolerance_comparisons}"
    )

    log(
        "Historical benchmark preservation completed successfully."
    )

# =====================================================================
# 17. AGGREGATION STANDARD CERTIFICATION
# =====================================================================

def validate_aggregation_standards():

    section("FINAL AGGREGATION STANDARD CERTIFICATION")

    previous = read_csv(
        VALIDATION
        / "439_procurement_dataset_aggregation_register.csv"
    )

    expected_metric(
        "Aggregation_Standards",
        len(previous)
    )

    for row in previous:

        filename = row["Dataset"]

        column = row["Column"]

        view = row["Source_View"]

        require(
            f"Aggregation dataset exists: {filename}",
            filename in DATASET_INVENTORY
        )

        require(
            f"Aggregation column exists: {view}.{column}",
            column in VIEW_INVENTORY[view]["Columns"]
        )

        require(
            f"Aggregation restriction retained: {row['Measure']}",
            bool(row["Restriction"].strip())
        )

        require(
            f"Aggregation method retained: {row['Measure']}",
            bool(
                row["Technical_Aggregation_Method"].strip()
            )
        )

        require(
            f"Aggregation business approval remains outstanding: {row['Measure']}",
            not is_true(row["Business_Approved"])
        )

        copied = dict(row)

        copied["Previous_Run_ID"] = row["Run_ID"]

        copied["Run_ID"] = RUN_ID

        copied["Final_Technical_Validation"] = "PASS"

        AGGREGATION_REGISTER.append(copied)


# =====================================================================
# 18. KPI CONTINUITY CERTIFICATION
# =====================================================================

def validate_kpi_continuity():

    section("FINAL PROCUREMENT KPI CONTINUITY")

    continuity = read_csv(
        VALIDATION
        / "440_procurement_dataset_kpi_continuity.csv"
    )

    calculations = read_csv(
        VALIDATION
        / "420_procurement_kpi_calculation_validation.csv"
    )

    expected_metric(
        "KPI_Continuity_Records",
        len(continuity)
    )

    expected_metric(
        "Provisional_KPI_Calculations",
        len(calculations)
    )

    original_ids = {
        row["Original_Enterprise_KPI_ID"]
        for row in continuity
        if row["Original_Enterprise_KPI_ID"]
        != "Supplementary"
    }

    require(
        "Original PRC01-PRC09 identifiers preserved",
        original_ids == {
            f"PRC{number:02d}"
            for number in range(1, 10)
        }
    )

    for row in continuity:

        require(
            "Original KPI register remains unmodified",
            not is_true(
                row["Original_Register_Modified"]
            )
        )

        require(
            "KPI mapping approval remains outstanding",
            not is_true(row["Mapping_Approved"])
        )

        copied = dict(row)

        copied["Previous_Run_ID"] = row["Run_ID"]

        copied["Run_ID"] = RUN_ID

        copied["Business_KPI_Certified"] = False

        copied["Final_Technical_Validation"] = "PASS"

        KPI_REGISTER.append(copied)

    for row in calculations:

        require(
            "Provisional procurement KPI calculation passed",
            status_pass(row["Technical_Status"])
        )

    METRICS["Procurement_KPIs_Certified"] = 0


# =====================================================================
# 19. HISTORICAL REVIEW CONSOLIDATION
# =====================================================================

def consolidate_historical_reviews():

    section("HISTORICAL REVIEW EXCEPTION CONSOLIDATION")

    seen = set()

    files_examined = 0

    for path in sorted(
        VALIDATION.glob("*.csv")
    ):

        prefix = path.name.split("_", 1)[0]

        if not prefix.isdigit():

            continue

        number = int(prefix)

        if not 278 <= number <= 445:

            continue

        lower_name = path.name.lower()

        if "procurement" not in lower_name:

            continue

        if not (
            "exception" in lower_name
            or "review_register" in lower_name
        ):

            continue

        rows = read_csv(path)

        files_examined += 1

        for row in rows:

            severity = str(
                row.get(
                    "Severity",
                    row.get("Exception_Severity", "")
                )
            ).upper()

            if severity == "CRITICAL":

                review(
                    "Historical exception",
                    f"Historical critical exception recorded in {path.name}",
                    "Historical exception retained for traceability. "
                    "Current successful certificates and current "
                    "validation determine technical readiness."
                )

            if severity != "REVIEW":

                continue

            description = (
                row.get("Description")
                or row.get("Issue")
                or row.get("Review_Item")
                or row.get("Finding")
                or row.get("Details")
                or ""
            )

            category = row.get(
                "Category",
                "Historical review"
            )

            details = row.get("Details", "")

            identity = (
                row.get("Run_ID", ""),
                category,
                description,
                details
            )

            if identity in seen:

                continue

            seen.add(identity)

            HISTORICAL_REVIEW_REGISTER.append({
                "Run_ID": RUN_ID,
                "Historical_Run_ID":
                    row.get("Run_ID", ""),
                "Source_Report": path.name,
                "Category": category,
                "Description": description,
                "Details": details,
                "Original_Severity": severity,
                "Final_Disposition":
                    "Retained for governance review",
                "Automatically_Resolved": False,
                "Business_Approved": False
            })

    latest_reviews = read_csv(
        VALIDATION
        / "443_procurement_dataset_review_register.csv"
    )

    require(
        "All 16 Script 28 review records available",
        len(latest_reviews) == 16
    )

    latest_identities = {
        (
            row.get("Run_ID", ""),
            row.get("Category", "Historical review"),
            (
                row.get("Description")
                or row.get("Issue")
                or row.get("Review_Item")
                or row.get("Finding")
                or row.get("Details")
                or ""
            ),
            row.get("Details", "")
        )
        for row in latest_reviews
    }

    require(
        "Latest Script 28 review records retained",
        latest_identities.issubset(seen)
    )

    METRICS.update({
        "Historical_Review_Files_Examined":
            files_examined,

        "Historical_Review_Records_Retained":
            len(HISTORICAL_REVIEW_REGISTER),

        "Latest_Stage_Review_Records_Retained":
            len(latest_reviews)
    })


# =====================================================================
# 20. FINAL GOVERNANCE REGISTER
# =====================================================================

def establish_governance():

    section("FINAL PROCUREMENT GOVERNANCE ASSESSMENT")

    items = [
        (
            "GOV-PRC-01",
            "Enterprise reporting currency",
            "UNCONFIRMED",
            "Do not automatically label all monetary values USD.",
            "Business governance"
        ),
        (
            "GOV-PRC-02",
            "Procurement-to-ledger integration",
            "NOT APPROVED",
            "Operational invoice balances are not certified ledger AP.",
            "Financial integration"
        ),
        (
            "GOV-PRC-03",
            "Original enterprise KPI mapping",
            "PENDING",
            "Preserve original PRC01-PRC09 definitions.",
            "KPI governance"
        ),
        (
            "GOV-PRC-04",
            "Business KPI certification",
            "0 OF 9 CERTIFIED",
            "All procurement KPI calculations remain provisional.",
            "KPI governance"
        ),
        (
            "GOV-PRC-05",
            "Purchase order line formula differences",
            "86 RECORDED DIFFERENCES",
            "Retain recorded source amounts.",
            "Source data interpretation"
        ),
        (
            "GOV-PRC-06",
            "Purchase invoice line formula differences",
            "144 RECORDED DIFFERENCES",
            "Retain recorded source amounts.",
            "Source data interpretation"
        ),
        (
            "GOV-PRC-07",
            "Purchase price variance rounding",
            "LINE-LEVEL ROUNDING REQUIRED",
            "Do not substitute aggregate-level rounding.",
            "Calculation governance"
        ),
        (
            "GOV-PRC-08",
            "Mixed-item quantities",
            "RESTRICTED",
            "Aggregate only compatible items and units of measure.",
            "Aggregation governance"
        ),
        (
            "GOV-PRC-09",
            "Undeclared source relationships",
            "NOT ACTIVATED",
            "Do not infer new database foreign keys.",
            "Relationship governance"
        ),
        (
            "GOV-PRC-10",
            "Analytical relationship activation",
            "PENDING",
            "Validate Power BI filter paths before activation.",
            "Semantic modelling"
        ),
        (
            "GOV-PRC-11",
            "Accounts payable reporting cutoff",
            CUTOFF,
            "Balances are fixed-cutoff diagnostic snapshots.",
            "Temporal governance"
        ),
        (
            "GOV-PRC-12",
            "Excel application validation",
            "NOT PERFORMED",
            "Validate data types and calculations in Excel.",
            "Application validation"
        ),
        (
            "GOV-PRC-13",
            "Power BI application validation",
            "NOT PERFORMED",
            "Validate DAX measures and semantic relationships.",
            "Application validation"
        ),
        (
            "GOV-PRC-14",
            "Predictive analytics",
            "NOT PERFORMED",
            "Prevent future-information leakage.",
            "Machine learning governance"
        ),
        (
            "GOV-PRC-15",
            "Public portfolio disclosure",
            "REVIEW REQUIRED",
            "Confirm dataset redistribution rights and disclosure suitability.",
            "Publication governance"
        ),
        (
            "GOV-PRC-16",
            "Shared enterprise dimensions",
            "INTEGRATION PENDING",
            "Integrate Item, Employee, Warehouse and Date dimensions.",
            "Enterprise integration"
        )
    ]

    for (
        identifier,
        topic,
        status,
        restriction,
        category
    ) in items:

        GOVERNANCE_REGISTER.append({
            "Run_ID": RUN_ID,
            "Governance_ID": identifier,
            "Topic": topic,
            "Status": status,
            "Restriction": restriction,
            "Category": category,
            "Blocks_Technical_Stage_Completion": False,
            "Business_Approval_Completed": False
        })

        review(
            category,
            topic,
            f"{status}: {restriction}"
        )

    METRICS["Governance_Review_Items"] = len(
        GOVERNANCE_REGISTER
    )


# =====================================================================
# 21. FINAL PRESERVATION VERIFICATION
# =====================================================================

def validate_preservation():

    section("FINAL DATABASE AND EVIDENCE PRESERVATION")

    for name, path in DATABASES.items():

        if name not in HASHES_BEFORE:

            continue

        actual = sha256(path)

        HASHES_AFTER[name] = actual

        unchanged = actual == HASHES_BEFORE[name]

        control(
            f"{name}: unchanged during final certification",
            unchanged
        )

        control(
            f"{name}: no SQLite sidecars after certification",
            not sidecars(path)
        )

        for row in DATABASE_REGISTER:

            if row["Database"] == name:

                row["SHA256_After"] = actual

                row["Unchanged"] = unchanged

                row["Status"] = (
                    "PASS" if unchanged else "FAIL"
                )

    for filename, expected_hash in VERIFIED_EVIDENCE.items():

        path = Path(filename)

        control(
            f"Historical evidence preserved: {path.name}",
            path.is_file()
            and sha256(path) == expected_hash
        )

    for filename, expected_hash in VERIFIED_DATASETS.items():

        path = DATASET_ROOT / filename

        control(
            f"Published dataset preserved: {filename}",
            path.is_file()
            and sha256(path) == expected_hash
        )

    METRICS.update({
        "Unique_Evidence_Files_Verified":
            len(VERIFIED_EVIDENCE),

        "Databases_Preserved":
            sum(
                HASHES_AFTER.get(name)
                == expected_hash
                for name, expected_hash
                in HASHES_BEFORE.items()
            ),

        "Published_Datasets_Preserved":
            len(VERIFIED_DATASETS)
    })


# =====================================================================
# 22. FINAL CERTIFICATION REGISTER
# =====================================================================

def establish_certification_register():

    section("DEPARTMENTAL TECHNICAL CERTIFICATION REGISTER")

    requirements = [
        (
            "CERT-PRC-01",
            "Historical evidence chain",
            bool(CERTIFICATE_REGISTER)
        ),
        (
            "CERT-PRC-02",
            "Database integrity",
            len(DATABASE_REGISTER) == 4
        ),
        (
            "CERT-PRC-03",
            "Enterprise source preservation",
            METRICS.get("Business_Records") == 2270230
        ),
        (
            "CERT-PRC-04",
            "Procurement source preservation",
            METRICS.get("Procurement_Source_Records")
            == 247407
        ),
        (
            "CERT-PRC-05",
            "Production analytical views",
            METRICS.get("Procurement_Views") == 20
        ),
        (
            "CERT-PRC-06",
            "Existing finance and sales views",
            METRICS.get(
                "Existing_Finance_Sales_View_Records"
            ) == 1011756
        ),
        (
            "CERT-PRC-07",
            "Published analytical datasets",
            len(DATASET_REGISTER) == 20
        ),
        (
            "CERT-PRC-08",
            "Independent full cell reconciliation",
            METRICS.get("Dataset_Cells") == 8569368
            and METRICS.get("Dataset_Cell_Mismatches") == 0
        ),
        (
            "CERT-PRC-09",
            "Analytical primary key integrity",
            len(KEY_REGISTER) == 20
            and METRICS.get("Duplicate_Primary_Keys") == 0
            and METRICS.get("Null_Primary_Keys") == 0
        ),
        (
            "CERT-PRC-10",
            "Analytical relationship integrity",
            len(RELATIONSHIP_REGISTER) == 19
            and METRICS.get("Relationship_Orphans") == 0
        ),
        (
            "CERT-PRC-11",
            "Exact numeric reconciliation",
            len(NUMERIC_REGISTER) == 43
            and METRICS.get("Numeric_Values") == 1005908
        ),
        (
            "CERT-PRC-12",
            "Independent benchmark calculations",
            bool(BENCHMARK_REGISTER)
            and all(
                row["Status"] == "PASS"
                for row in BENCHMARK_REGISTER
            )
        ),
        (
            "CERT-PRC-13",
            "Aggregation standard preservation",
            len(AGGREGATION_REGISTER) == 24
        ),
        (
            "CERT-PRC-14",
            "KPI continuity",
            len(KPI_REGISTER) == 10
            and METRICS.get("Procurement_KPIs_Certified") == 0
        ),
        (
            "CERT-PRC-15",
            "Historical review preservation",
            METRICS.get(
                "Latest_Stage_Review_Records_Retained"
            ) == 16
        ),
        (
            "CERT-PRC-16",
            "Governance restrictions documented",
            len(GOVERNANCE_REGISTER) == 16
        ),
        (
            "CERT-PRC-17",
            "Database preservation",
            len(HASHES_AFTER) == 4
            and HASHES_BEFORE == HASHES_AFTER
        ),
        (
            "CERT-PRC-18",
            "Published dataset preservation",
            len(VERIFIED_DATASETS) == 20
        )
    ]

    for identifier, requirement, passed in requirements:

        control(
            f"{identifier}: {requirement}",
            passed
        )

        CERTIFICATION_REGISTER.append({
            "Run_ID": RUN_ID,
            "Certification_ID": identifier,
            "Requirement": requirement,
            "Status": "PASS" if passed else "FAIL"
        })

    METRICS.update({
        "Certification_Requirements_Assessed":
            len(CERTIFICATION_REGISTER),

        "Certification_Requirements_Passed":
            sum(
                row["Status"] == "PASS"
                for row in CERTIFICATION_REGISTER
            ),

        "Independent_Final_Benchmarks_Assessed":
            len(BENCHMARK_REGISTER),

        "Independent_Final_Benchmarks_Passed":
            sum(
                row["Status"] == "PASS"
                for row in BENCHMARK_REGISTER
            )
    })


# =====================================================================
# 23. TECHNICAL STATUS
# =====================================================================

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
        and len(CERTIFICATION_REGISTER) == 18
        and all(
            row["Status"] == "PASS"
            for row in CERTIFICATION_REGISTER
        )
        and len(HASHES_AFTER) == 4
        and HASHES_AFTER == HASHES_BEFORE
        and len(DATASET_REGISTER) == 20
        and METRICS.get("Dataset_Cell_Mismatches") == 0
        and METRICS.get("Relationship_Orphans") == 0
        and METRICS.get("Numeric_Reconciliation_Failures") == 0
    )


# =====================================================================
# 24. FINAL CERTIFICATION DOCUMENT
# =====================================================================

def generate_documentation():

    section("FINAL TECHNICAL CERTIFICATION DOCUMENTATION")

    require(
        "Technical requirements satisfied before document generation",
        technical_status()
    )

    path = ARCHIVE / FINAL_DOCUMENT.name

    lines = [
        "# Procurement and Accounts Payable",
        "## Final Technical Certification",
        "",
        "| Document attribute | Value |",
        "|---|---|",
        "| Project | Enterprise Business Health Intelligence |",
        "| Stage | 4.7.4.6 |",
        "| Version | 1.0 |",
        f"| Certification run | {RUN_ID} |",
        f"| Previous dataset preparation run | {PREVIOUS_RUN_ID} |",
        f"| Certification date | {datetime.now().date()} |",
        "| Technical status | PASSED |",
        "| Business approval | Outstanding |",
        "",
        "## 1. Executive certification statement",
        "",
        "The Procurement and Accounts Payable SQL analytical "
        "layer has satisfied the defined technical certification "
        "requirements for source preservation, analytical views, "
        "dataset integrity, monetary precision, relationship "
        "integrity and evidence traceability.",
        "",
        "This certification establishes technical readiness "
        "for subsequent departmental analytics and enterprise "
        "integration. It does not constitute an external audit, "
        "accounting assurance or business KPI approval.",
        "",
        "## 2. Certification scope",
        "",
        "- Nine procurement source tables.",
        "- 247,407 procurement source records.",
        "- 95 procurement source attributes.",
        "- Twenty production analytical views.",
        "- Twenty published analytical datasets.",
        "- 438,170 analytical records.",
        "- 334 analytical columns across datasets.",
        "- 8,569,368 independently reconciled analytical cells.",
        "",
        "## 3. Historical development evidence",
        "",
        "| Certificate | Historical run | Status |",
        "|---|---|---|"
    ]

    for row in CERTIFICATE_REGISTER:

        lines.append(
            f"| {row['Historical_Certificate']} "
            f"| {row['Historical_Run_ID']} "
            f"| {row['Historical_Status']} |"
        )

    lines.extend([
        "",
        "## 4. Technical certification requirements",
        "",
        "| Requirement | Status |",
        "|---|---|"
    ])

    for row in CERTIFICATION_REGISTER:

        lines.append(
            f"| {row['Requirement']} "
            f"| {row['Status']} |"
        )

    lines.extend([
        "",
        "## 5. Published analytical datasets",
        "",
        "| Dataset | Records | Columns | Cell mismatches |",
        "|---|---:|---:|---:|"
    ])

    for row in DATASET_REGISTER:

        lines.append(
            f"| {row['Dataset']} "
            f"| {row['Records']:,} "
            f"| {row['Columns']} "
            f"| {row['Cell_Mismatches']} |"
        )

    lines.extend([
        "",
        "## 6. Monetary precision and reconciliation",
        "",
        "All 43 previously validated integer calculation "
        "fields have been independently reconciled.",
        "",
        "- 39 monetary minor-unit fields.",
        "- 3 scaled quantity fields.",
        "- 1 intermediate calculation field.",
        "- 1,005,908 populated numeric values.",
        "- Zero numeric reconciliation failures.",
        "",
        "## 7. Preliminary procurement diagnostic findings",
        "",
        "| Measure | Recorded or derived value |",
        "|---|---:|",
        "| Purchase commitments | 53,954,145.52 |",
        "| Recorded purchase invoices | 56,461,312.87 |",
        "| Recorded payments | 51,951,544.50 |",
        "| Outstanding invoice balance | 4,509,768.37 |",
        "| Overdue invoice balance | 4,405,362.91 |",
        "| Purchase price variance | 256,577.20 |",
        f"| On-time invoice settlement | "
        f"{METRICS['On_Time_Settlement_Percentage']}% |",
        f"| Overdue share of outstanding balance | "
        f"{METRICS['Overdue_Balance_Percentage']}% |",
        "",
        "The reporting currency remains unconfirmed. "
        "These amounts represent different transaction stages "
        "and must not be combined as a single expenditure measure.",
        "",
        "The accounts payable balances are operational "
        "diagnostics at the fixed reporting cutoff, not "
        "certified general-ledger balances.",
        "",
        "## 8. Analytical relationships",
        "",
        "Nineteen analytical relationships were independently "
        "revalidated across 587,289 populated child-key observations.",
        "",
        "No orphan records, duplicate analytical primary keys "
        "or null analytical primary keys were identified.",
        "",
        "The relationship register does not constitute an "
        "activated Power BI semantic model.",
        "",
        "## 9. KPI continuity",
        "",
        "The original enterprise KPI identifiers PRC01-PRC09 "
        "remain preserved.",
        "",
        "Nine provisional KPI calculations are retained, "
        "together with ten continuity records.",
        "",
        "Zero procurement KPIs have received business certification.",
        "",
        "## 10. Governance restrictions",
        "",
        "| Governance topic | Status | Restriction |",
        "|---|---|---|"
    ])

    for row in GOVERNANCE_REGISTER:

        lines.append(
            f"| {row['Topic']} "
            f"| {row['Status']} "
            f"| {row['Restriction']} |"
        )

    lines.extend([
        "",
        "## 11. Historical review preservation",
        "",
        f"Historical review records retained: "
        f"{len(HISTORICAL_REVIEW_REGISTER)}.",
        "",
        "Historical review records may contain recurring "
        "issues from multiple development stages. Their count "
        "does not represent the number of distinct unresolved "
        "business issues.",
        "",
        "No historical review issue has been automatically "
        "treated as resolved or business-approved.",
        "",
        "## 12. Database preservation",
        "",
        "| Database | SHA256 | Unchanged |",
        "|---|---|---|"
    ])

    for name, checksum in HASHES_AFTER.items():

        lines.append(
            f"| {name} | `{checksum}` | Yes |"
        )

    lines.extend([
        "",
        "## 13. Certification limitations",
        "",
        "- The source is an educational business dataset.",
        "- Technical certification is an internal project control.",
        "- Enterprise reporting currency is unconfirmed.",
        "- Financial integration is not approved.",
        "- Excel application validation remains outstanding.",
        "- Power BI application validation remains outstanding.",
        "- Predictive models have not yet been developed.",
        "- No business KPI certification has been granted.",
        "- Historical certificate hashes establish consistency "
        "with the recorded evidence, not external authenticity.",
        "",
        "## 14. Departmental completion",
        "",
        "Stage 4.7.4 — Procurement and Accounts Payable: "
        "TECHNICALLY COMPLETED.",
        "",
        "The project is ready to proceed to Stage 4.7.5 — "
        "Manufacturing and Production, subject to successful "
        "publication of this certification and its supporting evidence.",
        "",
        "## 15. Certification evidence",
        "",
        "Refer to the final certification register, "
        "validation controls, evidence verification register, "
        "consolidated historical review register and "
        "machine-readable technical certificate."
    ])

    path.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    require(
        "Final certification document generated",
        path.is_file()
        and path.stat().st_size > 0
    )

    return path


# =====================================================================
# 25. REPORT GENERATION
# =====================================================================

def write_reports():

    reports = {
        "evidence": EVIDENCE_REGISTER,
        "certificates": CERTIFICATE_REGISTER,
        "databases": DATABASE_REGISTER,
        "sources": SOURCE_REGISTER,
        "views": VIEW_REGISTER,
        "datasets": DATASET_REGISTER,
        "cells": CELL_REGISTER,
        "keys": KEY_REGISTER,
        "relationships": RELATIONSHIP_REGISTER,
        "numeric": NUMERIC_REGISTER,
        "benchmarks": BENCHMARK_REGISTER,
        "aggregation": AGGREGATION_REGISTER,
        "kpis": KPI_REGISTER,
        "historical_reviews": HISTORICAL_REVIEW_REGISTER,
        "governance": GOVERNANCE_REGISTER,
        "certification": CERTIFICATION_REGISTER,
        "controls": CONTROLS,
        "exceptions": EXCEPTIONS
    }

    for key, records in reports.items():

        write_csv(
            ARCHIVE / REPORTS[key],
            records
        )


def generate_summary(passed, published):

    complete = passed and published

    lines = [
        "=" * 78,
        "PROCUREMENT FINAL TECHNICAL CERTIFICATION SUMMARY",
        "=" * 78,
        f"Run ID: {RUN_ID}",
        "Stage: 4.7.4.6",
        f"Previous Dataset Preparation Run: {PREVIOUS_RUN_ID}",
        "",
        (
            "Status: PASSED - PROCUREMENT TECHNICALLY CERTIFIED"
            if complete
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
        f"Final Certification Publication Completed: {published}",
        f"Stage 4.7.4.6 Technically Completed: {complete}",
        f"Stage 4.7.4 Technically Completed: {complete}",
        f"Procurement Technical Certification Completed: {complete}",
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
        "Excel Application Validation Completed: False",
        "PowerBI Application Validation Completed: False",
        "Machine Learning Validation Completed: False",
        f"Evidence Publication Completed: {published}",
        f"Ready For Manufacturing And Production: {complete}",
        f"Ready For Stage 4.7.5: {complete}",
        f"Execution Time Seconds: "
        f"{time.perf_counter() - START_TIME:.2f}",
        f"Final Documentation: {FINAL_DOCUMENT}",
        f"Run Archive: {ARCHIVE}"
    ])

    return "\n".join(lines)


def generate_certificate(passed, published, document):

    report_hashes = {}

    for key, filename in REPORTS.items():

        if key in ("certificate", "log"):

            continue

        path = ARCHIVE / filename

        if path.is_file():

            report_hashes[filename] = sha256(path)

    complete = passed and published

    certificate = {
        "Project":
            "Enterprise Business Health Intelligence",

        "Stage":
            "4.7.4.6",

        "Script":
            "29_procurement_final_technical_certification.py",

        "Version":
            "1.0",

        "Run_ID":
            RUN_ID,

        "Previous_Dataset_Preparation_Run_ID":
            PREVIOUS_RUN_ID,

        "Status":
            "PASSED - PROCUREMENT TECHNICALLY CERTIFIED"
            if complete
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

        "Technical_Validation_Passed":
            passed,

        "Stage_4_7_4_6_Technically_Completed":
            complete,

        "Stage_4_7_4_Technically_Completed":
            complete,

        "Procurement_Technical_Certification_Completed":
            complete,

        "Ready_For_Manufacturing_And_Production":
            complete,

        "Ready_For_Stage_4_7_5":
            complete,

        "Final_Certification_Publication_Completed":
            published,

        "Evidence_Publication_Completed":
            published,

        "Database_SHA256_Before":
            HASHES_BEFORE,

        "Database_SHA256_After":
            HASHES_AFTER,

        "All_Databases_Unchanged":
            len(HASHES_AFTER) == 4
            and HASHES_AFTER == HASHES_BEFORE,

        "Dataset_SHA256":
            VERIFIED_DATASETS,

        "Source_Data_Modifications":
            0,

        "Production_SQL_Definitions_Modified":
            False,

        "New_Database_Foreign_Keys_Created":
            0,

        "Business_Metric_Approval_Completed":
            False,

        "Original_Enterprise_KPI_Mapping_Approved":
            False,

        "Procurement_KPIs_Certified":
            0,

        "Enterprise_Reporting_Currency_Confirmed":
            False,

        "Financial_Integration_Approved":
            False,

        "Excel_Application_Validation_Completed":
            False,

        "PowerBI_Application_Validation_Completed":
            False,

        "Machine_Learning_Validation_Completed":
            False,

        "Final_Certification_Metrics":
            METRICS,

        "Input_Evidence_SHA256":
            VERIFIED_EVIDENCE,

        "Validation_Report_SHA256":
            report_hashes,

        "Technical_Certification_Document":
            document.name
            if document is not None
            else None,

        "Technical_Certification_Document_SHA256":
            sha256(document)
            if document is not None
            and document.is_file()
            else None,

        "Completion_Date":
            datetime.now().isoformat(timespec="seconds")
    }

    (ARCHIVE / REPORTS["certificate"]).write_text(
        json.dumps(
            certificate,
            indent=4,
            default=str
        ),
        encoding="utf-8"
    )


# =====================================================================
# 26. CONTROLLED PUBLICATION
# =====================================================================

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


def publish_certification(document):

    section("CONTROLLED FINAL CERTIFICATION PUBLICATION")

    require(
        "All technical requirements passed before publication",
        technical_status()
    )

    require(
        "No final document collision",
        not FINAL_DOCUMENT.exists()
    )

    require(
        "No final report collision",
        not any(
            (VALIDATION / filename).exists()
            for filename in REPORTS.values()
        )
    )

    published = []

    try:

        document_hash = copy_exclusive(
            document,
            FINAL_DOCUMENT,
            published
        )

        require(
            "Published final document checksum verified",
            document_hash == sha256(document)
        )

        for name, path in DATABASES.items():

            require(
                f"{name}: final publication preservation",
                sha256(path) == HASHES_BEFORE[name]
                and not sidecars(path)
            )

        for filename, expected_hash in VERIFIED_DATASETS.items():

            require(
                f"{filename}: final publication preservation",
                sha256(DATASET_ROOT / filename)
                == expected_hash
            )

        write_reports()

        for key, filename in REPORTS.items():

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

        (ARCHIVE / REPORTS["summary"]).write_text(
            summary,
            encoding="utf-8"
        )

        (ARCHIVE / REPORTS["log"]).write_text(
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

            filename = REPORTS[key]

            copy_exclusive(
                ARCHIVE / filename,
                VALIDATION / filename,
                published
            )

        return True

    except Exception:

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

        raise


# =====================================================================
# 27. MAIN EXECUTION
# =====================================================================

def main():

    section(
        "PROCUREMENT FINAL TECHNICAL CERTIFICATION"
    )

    log(f"Run ID: {RUN_ID}")

    log(f"Project Directory: {ROOT}")

    completed = False

    published = False

    document = None

    try:

        validate_prerequisites()

        validate_certificate_chain()

        validate_database_integrity()

        with closing(
            readonly_connection(PRODUCTION)
        ) as connection:

            connection.execute("BEGIN")

            validate_source_schema(connection)

            validate_views(connection)

            load_dataset_inventory()

            validate_dataset_cells(connection)

            validate_primary_keys()

            validate_relationships()

            validate_numeric_fields(connection)

            validate_source_monetary(connection)

            validate_analytical_benchmarks()

            connection.rollback()

        validate_historical_benchmarks()

        validate_aggregation_standards()

        validate_kpi_continuity()

        consolidate_historical_reviews()

        establish_governance()

        completed = True

    except Exception as error:

        control(
            "Final technical certification execution",
            False,
            str(error)
        )

        log(traceback.format_exc())

    finally:

        try:

            validate_preservation()

        except Exception as error:

            control(
                "Final preservation verification",
                False,
                str(error)
            )

            log(traceback.format_exc())

    if completed:

        try:

            establish_certification_register()

            if technical_status():

                document = generate_documentation()

        except Exception as error:

            control(
                "Final certification register and documentation",
                False,
                str(error)
            )

            log(traceback.format_exc())

    passed = (
        completed
        and technical_status()
        and document is not None
    )

    if passed:

        try:

            published = publish_certification(
                document
            )

        except Exception as error:

            control(
                "Controlled final certification publication",
                False,
                str(error)
            )

            log(traceback.format_exc())

    passed = (
        completed
        and technical_status()
        and document is not None
    )

    if not published:

        write_reports()

        summary = generate_summary(
            passed,
            False
        )

        (ARCHIVE / REPORTS["summary"]).write_text(
            summary,
            encoding="utf-8"
        )

        (ARCHIVE / REPORTS["log"]).write_text(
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
        ARCHIVE / REPORTS["summary"]
    ).read_text(
        encoding="utf-8"
    )

    print(
        "\n" + final_summary,
        flush=True
    )

    if passed and published:

        print(
            "\nSUCCESS: Procurement and Accounts Payable "
            "technically certified.",
            flush=True
        )

        print(
            "READY: Stage 4.7.5 — Manufacturing and Production.",
            flush=True
        )

        return 0

    print(
        "\nSTOP: Review archived final certification evidence.",
        flush=True
    )

    return 1


if __name__ == "__main__":

    raise SystemExit(main())