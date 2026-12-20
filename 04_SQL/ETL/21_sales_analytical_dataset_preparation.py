"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE

Stage 4.7.3.5
Script 21 - Sales Analytical Dataset Preparation

Version: 1.0

Objectives:
    1. Verify previous sales technical certification.
    2. Protect the certified production database.
    3. Prepare conformed analytical dimensions.
    4. Export validated sales analytical facts.
    5. Preserve monetary precision.
    6. Validate analytical grains and relationships.
    7. Reconcile exported commercial amounts.
    8. Generate analytical model documentation.
    9. Prepare datasets for Power BI, Excel and Python.

Important:
    Technical validation does not constitute business
    metric approval or external financial certification.
"""

import csv
import json
import sqlite3
import hashlib
import shutil
import time
import traceback

from pathlib import Path
from datetime import datetime, date, timedelta
from decimal import Decimal
from collections import defaultdict


# ==========================================================
# 1. PROJECT CONFIGURATION
# ==========================================================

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

ANALYTICAL_ROOT = (
    ROOT
    / "02_Data"
    / "Processed"
    / "03_Analytical_Datasets"
)

OUTPUT = (
    ANALYTICAL_ROOT
    / "02_Sales_Customer_Management"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

STAGING = (
    ANALYTICAL_ROOT
    / f"_sales_staging_{RUN_ID}"
)

DIMENSIONS = STAGING / "Dimensions"

FACTS = STAGING / "Facts"

PREVIOUS_CERTIFICATE = (
    VALIDATION
    / "254_sales_precision_certificate.json"
)

RECOVERY_CERTIFICATE = (
    VALIDATION
    / "237_sales_recovery_certificate.json"
)

EXPECTED_DATABASE_HASH = (
    "A5E569601036852E665055562091165D84"
    "D2B1209F49572C193BE2F50CB64264"
)

START_TIME = time.perf_counter()

CONTROLS = []
EXCEPTIONS = []
MANIFEST = []
DICTIONARY = []
RELATIONSHIPS = []
RECONCILIATIONS = []
PRIVACY_REGISTER = []
LOG = []

DATASETS = {}
DATASET_KEYS = {}
DATASET_COLUMNS = {}

CONNECTION = None

DATABASE_HASH_BEFORE = None
DATABASE_HASH_AFTER = None

PREVIOUS_EVIDENCE = {}

TECHNICAL_PASSED = False
PUBLICATION_COMPLETED = False

PREVIOUS_RUN_ID = None
PREVIOUS_REVIEW_EXCEPTIONS = None

ZERO = Decimal("0")

VALIDATION.mkdir(
    parents=True,
    exist_ok=True
)

DOCUMENTATION.mkdir(
    parents=True,
    exist_ok=True
)


# ==========================================================
# 2. OUTPUT REPORT CONFIGURATION
# ==========================================================

REPORTS = {

    "manifest":
        "256_sales_analytical_dataset_manifest.csv",

    "dictionary":
        "257_sales_analytical_data_dictionary.csv",

    "relationships":
        "258_sales_dimensional_relationships.csv",

    "reconciliation":
        "259_sales_dataset_reconciliation.csv",

    "privacy":
        "260_sales_data_governance_register.csv",

    "controls":
        "261_sales_dataset_validation_controls.csv",

    "exceptions":
        "262_sales_dataset_validation_exceptions.csv",

    "summary":
        "263_sales_dataset_preparation_summary.txt",

    "certificate":
        "264_sales_dataset_preparation_certificate.json",

    "log":
        "265_sales_dataset_preparation_execution.log"

}

MODEL_DOCUMENT = (
    DOCUMENTATION
    / "Sales_Analytical_Data_Model.md"
)


# ==========================================================
# 3. SUPPORT FUNCTIONS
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

        row[1]

        for row in rows(
            f"PRAGMA table_info({quote(object_name)})"
        )

    ]


def decimal_value(value):

    if value is None or value == "":

        return ZERO

    result = Decimal(str(value))

    if not result.is_finite():

        raise ValueError(
            f"Non-finite decimal: {value}"
        )

    return result


def minor_value(value):

    if value is None or value == "":

        return None

    number = decimal_value(value)

    if number != number.to_integral_value():

        raise ValueError(
            f"Non-integer monetary minor unit: {value}"
        )

    return int(number)


def is_missing(value):

    return (
        value is None
        or str(value).strip() == ""
    )


def csv_value(value):

    if value is None:

        return ""

    if isinstance(value, Decimal):

        return format(value, "f")

    return value


def write_csv(path, records, fieldnames=None):

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if fieldnames is None:

        fieldnames = list(
            dict.fromkeys(
                key
                for record in records
                for key in record
            )
        )

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(

            file,

            fieldnames=fieldnames,

            extrasaction="raise"

        )

        writer.writeheader()

        for record in records:

            writer.writerow({

                key: csv_value(value)

                for key, value in record.items()

            })


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        return list(reader)


def read_json(path):

    with path.open(
        "r",
        encoding="utf-8-sig"
    ) as file:

        return json.load(file)


def query_records(sql, parameters=()):

    cursor = CONNECTION.execute(
        sql,
        parameters
    )

    names = [
        item[0]
        for item in cursor.description
    ]

    require(
        "SQL result column names are unique",
        len(names) == len(set(names))
    )

    return [

        dict(zip(names, row))

        for row in cursor

    ]


def normalised_key(record, key_columns):

    return tuple(

        str(record[column])

        if not is_missing(record[column])

        else None

        for column in key_columns

    )


def reporting_period(year, month):

    if is_missing(year) or is_missing(month):

        return None

    return f"{int(year):04d}-{int(month):02d}"


# ==========================================================
# 4. ANALYTICAL VIEW CONFIGURATION
# ==========================================================

FACT_CONFIG = [

    {
        "name": "sales_fact_order_header",
        "view": "vw_sales_order_header",
        "keys": ["SalesOrderID"],
        "expected": 5819,
        "grain": "One recorded sales order"
    },

    {
        "name": "sales_fact_order_line",
        "view": "vw_sales_order_line",
        "keys": ["SalesOrderLineID"],
        "expected": 22269,
        "grain": "One recorded sales order line"
    },

    {
        "name": "sales_fact_invoice_header",
        "view": "vw_sales_invoice_header",
        "keys": ["SalesInvoiceID"],
        "expected": 20914,
        "grain": "One recorded sales invoice"
    },

    {
        "name": "sales_fact_invoice_line",
        "view": "vw_sales_invoice_line",
        "keys": ["SalesInvoiceLineID"],
        "expected": 27933,
        "grain": "One recorded sales invoice line"
    },

    {
        "name": "sales_fact_shipment_line",
        "view": "vw_sales_shipment_line",
        "keys": ["ShipmentLineID"],
        "expected": 27503,
        "grain": "One shipment line"
    },

    {
        "name": "sales_fact_order_fulfilment",
        "view": "vw_sales_order_fulfilment",
        "keys": ["SalesOrderLineID"],
        "expected": 22269,
        "grain": "One order line with shipment summary"
    },

    {
        "name": "sales_fact_return_line",
        "view": "vw_sales_return_line",
        "keys": ["SalesReturnLineID"],
        "expected": 637,
        "grain": "One recorded return line"
    },

    {
        "name": "sales_fact_shipment_return_summary",
        "view": "vw_sales_shipment_return_summary",
        "keys": ["ShipmentLineID"],
        "expected": 27503,
        "grain": "One shipment line with return summary"
    },

    {
        "name": "sales_fact_credit_memo",
        "view": "vw_sales_credit_memo",
        "keys": ["CreditMemoID"],
        "expected": 612,
        "grain": "One recorded credit memo"
    },

    {
        "name": "sales_fact_customer_refund",
        "view": "vw_sales_customer_refund",
        "keys": ["CustomerRefundID"],
        "expected": 222,
        "grain": "One recorded customer refund"
    },

    {
        "name": "sales_fact_service_billing",
        "view": "vw_sales_service_billing",
        "keys": ["ServiceBillingLineID"],
        "expected": 439,
        "grain": "One service billing line"
    },

    {
        "name": "sales_fact_service_time",
        "view": "vw_sales_service_time",
        "keys": ["ServiceTimeEntryID"],
        "expected": 2872,
        "grain": "One service time entry"
    },

    {
        "name": "sales_fact_service_engagement",
        "view": "vw_sales_service_engagement_summary",
        "keys": ["ServiceEngagementID"],
        "expected": 239,
        "grain": "One service engagement summary"
    },

    {
        "name": "sales_fact_commission_accrual",
        "view": "vw_sales_commission_accrual",
        "keys": ["SalesCommissionAccrualID"],
        "expected": 27933,
        "grain": "One commission accrual"
    },

    {
        "name": "sales_fact_commission_adjustment",
        "view": "vw_sales_commission_adjustment",
        "keys": ["SalesCommissionAdjustmentID"],
        "expected": 637,
        "grain": "One commission adjustment"
    },

    {
        "name": "sales_fact_commission_payment",
        "view": "vw_sales_commission_payment",
        "keys": ["SalesCommissionPaymentID"],
        "expected": 196,
        "grain": "One commission payment"
    },

    {
        "name": "sales_fact_customer_monthly_activity",
        "view": "vw_sales_customer_monthly_activity",
        "keys": [
            "CustomerID",
            "CalendarYear",
            "CalendarMonth"
        ],
        "expected": 3868,
        "grain": "One customer per observed order month"
    },

    {
        "name": "sales_fact_monthly_order_performance",
        "view": "vw_sales_monthly_order_performance",
        "keys": [
            "CalendarYear",
            "CalendarMonth"
        ],
        "expected": 36,
        "grain": "One observed order reporting month"
    },

    {
        "name": "sales_fact_monthly_invoice_performance",
        "view": "vw_sales_monthly_invoice_performance",
        "keys": [
            "CalendarYear",
            "CalendarMonth"
        ],
        "expected": 36,
        "grain": "One observed invoice reporting month"
    }

]


# ==========================================================
# 5. DATA GOVERNANCE CONFIGURATION
# ==========================================================

EXCLUDED_EXACT = {

    "firstname",
    "lastname",
    "middlename",
    "fullname",
    "employeename",
    "contactname",
    "contactperson",
    "email",
    "emailaddress",
    "phone",
    "phonenumber",
    "mobilephone",
    "fax",
    "address",
    "address1",
    "address2",
    "streetaddress",
    "postalcode",
    "zipcode",
    "dateofbirth",
    "birthdate",
    "ssn",
    "socialsecuritynumber",
    "bankaccount",
    "bankaccountnumber",
    "routingnumber",
    "taxidentificationnumber",
    "nationalid",
    "referencenumber",
    "notes",
    "comments",
    "description"

}

EXCLUDED_FRAGMENTS = (

    "email",
    "phone",
    "password",
    "bankaccount",
    "socialsecurity",
    "contactname",
    "streetaddress",
    "billingaddress",
    "shippingaddress",
    "personaladdress",
    "dateofbirth"

)


def privacy_filter(
    source_name,
    available_columns,
    allowed_columns=None
):

    selected = []

    for column in available_columns:

        normalised = "".join(

            character.lower()

            for character in column

            if character.isalnum()

        )

        excluded = (

            normalised in EXCLUDED_EXACT

            or any(

                fragment in normalised

                for fragment in EXCLUDED_FRAGMENTS

            )

        )

        if allowed_columns is not None:

            excluded = (

                excluded

                or column not in allowed_columns

            )

        PRIVACY_REGISTER.append({

            "Run_ID": RUN_ID,

            "Source": source_name,

            "Column": column,

            "Exported": not excluded,

            "Decision": (

                "Excluded by analytical minimisation policy"

                if excluded

                else "Retained for analytical use"

            )

        })

        if not excluded:

            selected.append(column)

    return selected


# ==========================================================
# 6. DATA DICTIONARY FUNCTIONS
# ==========================================================

def analytical_type(column, values):

    populated = [

        value

        for value in values

        if not is_missing(value)

    ]

    if column.endswith("Minor"):

        return "Whole Number"

    if column.endswith("ID"):

        return "Text"

    if column == "DateKey":

        return "Text"

    if column == "ReportingPeriodKey":

        return "Text"

    if column in {

        "CalendarYear",
        "CalendarMonth",
        "CalendarQuarter",
        "DayOfMonth",
        "DayOfWeekNumber",
        "MonthNumber",
        "QuarterNumber",
        "YearMonthSort"

    }:

        return "Whole Number"

    if (

        column.endswith("Date")

        or column == "Date"

    ):

        try:

            for value in populated:

                date.fromisoformat(str(value))

            return "Date"

        except ValueError:

            return "Text"

    if populated and all(

        isinstance(value, int)

        for value in populated

    ):

        return "Whole Number"

    if populated and all(

        isinstance(value, (int, float, Decimal))

        for value in populated

    ):

        return "Decimal Number"

    return "Text"


def aggregation_rule(column, dataset_type):

    if dataset_type == "Dimension":

        return "Do not summarise"

    if column.endswith("ID"):

        return "Do not summarise"

    if column.endswith("Minor"):

        if any(

            word in column.lower()

            for word in (

                "unitprice",
                "hourlyrate",
                "costrate",
                "creditlimit",
                "listprice"

            )

        ):

            return "Non-additive monetary attribute"

        return (

            "Sum only within the declared grain; "
            "do not combine overlapping fact tables"

        )

    if any(

        word in column.lower()

        for word in (

            "pct",
            "percentage",
            "average",
            "ratio",
            "rate",
            "discount"

        )

    ):

        return "Non-additive; recompute from components"

    if "quantity" in column.lower():

        return "Aggregate only within compatible item/UOM"

    if "customers" in column.lower():

        return "Non-additive across reporting periods"

    return "Review analytical meaning before aggregation"


# ==========================================================
# 7. DATASET EXPORT FUNCTION
# ==========================================================

def export_dataset(

    name,

    dataset_type,

    records,

    key_columns,

    source,

    grain,

    expected_records=None

):

    require(

        f"{name}: records available",

        len(records) > 0

    )

    fieldnames = list(records[0])

    require(

        f"{name}: consistent record structure",

        all(

            list(record) == fieldnames

            for record in records

        )

    )

    require(

        f"{name}: key columns present",

        all(

            column in fieldnames

            for column in key_columns

        )

    )

    if expected_records is not None:

        require(

            f"{name}: expected record count",

            len(records) == expected_records,

            f"Expected={expected_records}; "
            f"Actual={len(records)}"

        )

    keys = [

        normalised_key(
            record,
            key_columns
        )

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

        f"{name}: no missing primary keys",

        missing_keys == 0

    )

    require(

        f"{name}: analytical grain is unique",

        duplicate_keys == 0

    )

    monetary_columns = [

        column

        for column in fieldnames

        if column.endswith("Minor")

    ]

    for column in monetary_columns:

        for record in records:

            record[column] = minor_value(
                record[column]
            )

        require(

            f"{name}.{column}: integer monetary precision",

            all(

                record[column] is None

                or isinstance(record[column], int)

                for record in records

            )

        )

    directory = (

        DIMENSIONS

        if dataset_type == "Dimension"

        else FACTS

    )

    path = directory / f"{name}.csv"

    write_csv(
        path,
        records,
        fieldnames
    )

    exported = read_csv(path)

    require(

        f"{name}: exported row count reconciled",

        len(exported) == len(records)

    )

    require(

        f"{name}: exported column structure reconciled",

        list(exported[0]) == fieldnames

    )

    mismatch_count = 0

    for source_record, exported_record in zip(

        records,

        exported

    ):

        for column in fieldnames:

            expected = str(
                csv_value(source_record[column])
            )

            if exported_record[column] != expected:

                mismatch_count += 1

    require(

        f"{name}: exported cells reconciled",

        mismatch_count == 0,

        f"Mismatched cells={mismatch_count}"

    )

    for column in monetary_columns:

        original_total = sum(

            minor_value(record[column]) or 0

            for record in records

        )

        exported_total = sum(

            minor_value(record[column]) or 0

            for record in exported

        )

        require(

            f"{name}.{column}: monetary export reconciliation",

            original_total == exported_total

        )

        RECONCILIATIONS.append({

            "Run_ID": RUN_ID,

            "Dataset": name,

            "Measure": column,

            "Source_Value": original_total,

            "Exported_Value": exported_total,

            "Difference": (

                exported_total - original_total

            ),

            "Status": "PASS",

            "Interpretation": (

                "Technical column checksum; "
                "not necessarily an additive KPI"

            )

        })

    DATASETS[name] = records

    DATASET_KEYS[name] = key_columns

    DATASET_COLUMNS[name] = fieldnames

    MANIFEST.append({

        "Run_ID": RUN_ID,

        "Dataset": name,

        "Dataset_Type": dataset_type,

        "Source": source,

        "Analytical_Grain": grain,

        "Primary_Key": "|".join(key_columns),

        "Record_Count": len(records),

        "Column_Count": len(fieldnames),

        "Missing_Primary_Keys": missing_keys,

        "Duplicate_Primary_Keys": duplicate_keys,

        "Monetary_Columns": len(monetary_columns),

        "Cell_Mismatches": mismatch_count,

        "Relative_Path": str(

            path.relative_to(STAGING)

        ),

        "File_Size_Bytes": path.stat().st_size,

        "SHA256": sha256_file(path),

        "Technical_Status": "PASS",

        "Business_Approved": False

    })

    for column in fieldnames:

        values = [

            record[column]

            for record in records

        ]

        missing = sum(

            is_missing(value)

            for value in values

        )

        DICTIONARY.append({

            "Run_ID": RUN_ID,

            "Dataset": name,

            "Dataset_Type": dataset_type,

            "Column": column,

            "Analytical_Type": analytical_type(

                column,

                values

            ),

            "Primary_Key": column in key_columns,

            "Record_Count": len(records),

            "Missing_Records": missing,

            "Missing_Percentage": round(

                100 * missing / len(records),

                6

            ),

            "Aggregation_Rule": aggregation_rule(

                column,

                dataset_type

            ),

            "Business_Semantics_Approved": False

        })

    log(

        f"EXPORTED: {name} | "

        f"{len(records):,} rows | "

        f"{len(fieldnames)} columns"

    )


# ==========================================================
# 8. DIMENSIONAL RELATIONSHIP VALIDATION
# ==========================================================

def validate_relationship(

    parent,

    parent_column,

    child,

    child_column,

    relationship_role,

    optional=True,

    active_recommended=True

):

    parent_records = DATASETS[parent]

    child_records = DATASETS[child]

    parent_values = {

        str(record[parent_column])

        for record in parent_records

        if not is_missing(record[parent_column])

    }

    parent_populated = sum(

        not is_missing(record[parent_column])

        for record in parent_records

    )

    require(

        f"{parent}.{parent_column}: unique dimension key",

        len(parent_values) == parent_populated

    )

    null_count = 0
    orphan_count = 0
    matched_count = 0

    orphan_examples = set()

    for record in child_records:

        value = record[child_column]

        if is_missing(value):

            null_count += 1

        elif str(value) not in parent_values:

            orphan_count += 1

            if len(orphan_examples) < 10:

                orphan_examples.add(str(value))

        else:

            matched_count += 1

    passed = (

        orphan_count == 0

        and (optional or null_count == 0)

    )

    check(

        f"Relationship: {parent} -> "
        f"{child}.{child_column}",

        passed,

        f"Matched={matched_count}; "
        f"Null={null_count}; "
        f"Orphans={orphan_count}"

    )

    RELATIONSHIPS.append({

        "Run_ID": RUN_ID,

        "Parent_Dataset": parent,

        "Parent_Key": parent_column,

        "Child_Dataset": child,

        "Child_Key": child_column,

        "Relationship_Role": relationship_role,

        "Cardinality": "One-to-many",

        "Filter_Direction": "Single",

        "Active_Recommended": active_recommended,

        "Child_Records": len(child_records),

        "Matched_Records": matched_count,

        "Null_Records": null_count,

        "Orphan_Records": orphan_count,

        "Optional_Key": optional,

        "Orphan_Examples": "|".join(

            sorted(orphan_examples)

        ),

        "Technical_Status": (

            "PASS" if passed else "FAIL"

        ),

        "PowerBI_Relationship_Created": False

    })


# ==========================================================
# 9. BUSINESS RECONCILIATION FUNCTION
# ==========================================================

def reconcile_measure(

    description,

    source_value,

    analytical_value,

    interpretation=""

):

    source_value = decimal_value(source_value)

    analytical_value = decimal_value(
        analytical_value
    )

    difference = (

        analytical_value - source_value

    )

    passed = difference == ZERO

    check(

        description,

        passed,

        f"Source={source_value}; "
        f"Analytical={analytical_value}; "
        f"Difference={difference}"

    )

    RECONCILIATIONS.append({

        "Run_ID": RUN_ID,

        "Dataset": "Cross-dataset reconciliation",

        "Measure": description,

        "Source_Value": str(source_value),

        "Exported_Value": str(analytical_value),

        "Difference": str(difference),

        "Status": "PASS" if passed else "FAIL",

        "Interpretation": interpretation

    })


def sum_field(dataset, column):

    return sum(

        decimal_value(record[column])

        for record in DATASETS[dataset]

    )


# ==========================================================
# 10. MAIN EXECUTION
# ==========================================================

try:

    heading(
        "SCRIPT 21 - SALES ANALYTICAL DATASET PREPARATION"
    )

    log(f"Run ID: {RUN_ID}")

    # ------------------------------------------------------
    # 10.1 Initial prerequisite verification
    # ------------------------------------------------------

    require(

        "Project directory exists",

        ROOT.is_dir()

    )

    require(

        "Production database exists",

        DATABASE.is_file()

    )

    require(

        "Previous precision certificate exists",

        PREVIOUS_CERTIFICATE.is_file()

    )

    require(

        "Sales recovery certificate exists",

        RECOVERY_CERTIFICATE.is_file()

    )

    require(

        "Final sales analytical directory does not exist",

        not OUTPUT.exists(),

        "Existing published datasets will not be overwritten."

    )

    previous = read_json(
        PREVIOUS_CERTIFICATE
    )

    recovery = read_json(
        RECOVERY_CERTIFICATE
    )

    PREVIOUS_RUN_ID = previous.get(
        "Run_ID"
    )

    PREVIOUS_REVIEW_EXCEPTIONS = previous.get(
        "Review_Exceptions"
    )

    require(

        "Previous sales precision validation passed",

        previous.get(
            "Technical_Validation_Passed"
        ) is True

    )

    require(

        "Stage 4.7.3.4 technically completed",

        previous.get(
            "Stage_4_7_3_4_Technically_Completed"
        ) is True

    )

    require(

        "Previous stage authorises dataset preparation",

        previous.get(
            "Ready_For_Sales_Analytical_Dataset_Preparation"
        ) is True

    )

    require(

        "Previous validation has no critical exceptions",

        previous.get(
            "Critical_Exceptions"
        ) == 0

    )

    require(

        "Previous validation has no failed controls",

        previous.get(
            "Validation_Controls_Failed"
        ) == 0

    )

    require(

        "Previous monetary precision mismatches equal zero",

        previous.get(
            "Monetary_Precision_Mismatches"
        ) == 0

    )

    require(

        "Previous monetary field coverage confirmed",

        previous.get(
            "Monetary_Fields_Validated"
        ) == 42

    )

    require(

        "Previous monetary value coverage confirmed",

        previous.get(
            "Monetary_Values_Validated"
        ) == 390748

    )

    require(

        "Previous production database remained unchanged",

        previous.get(
            "Production_Unchanged"
        ) is True

    )

    require(

        "Sales production promotion passed",

        recovery.get(
            "Production_Promotion_Passed"
        ) is True

    )

    require(

        "Previous precision certificate has a run identifier",

        bool(PREVIOUS_RUN_ID)

    )

    DATABASE_HASH_BEFORE = sha256_file(
        DATABASE
    )

    require(

        "Certified production database checksum",

        DATABASE_HASH_BEFORE
        == EXPECTED_DATABASE_HASH

    )

    require(

        "Precision certificate checksum agrees with database",

        previous.get(
            "Production_SHA256_After"
        ) == DATABASE_HASH_BEFORE

    )

    require(

        "Recovery certificate checksum agrees with database",

        recovery.get(
            "Production_SHA256_After"
        ) == DATABASE_HASH_BEFORE

    )

    PREVIOUS_EVIDENCE[

        PREVIOUS_CERTIFICATE.name

    ] = sha256_file(
        PREVIOUS_CERTIFICATE
    )

    PREVIOUS_EVIDENCE[

        RECOVERY_CERTIFICATE.name

    ] = sha256_file(
        RECOVERY_CERTIFICATE
    )

    # Verify the precision-stage report checksums.

    report_hashes = previous.get(

        "Validation_Report_SHA256",

        {}

    )

    require(

        "Previous report checksum register available",

        isinstance(report_hashes, dict)
        and len(report_hashes) > 0

    )

    for filename, expected_hash in report_hashes.items():

        report_name = Path(filename).name

        path = VALIDATION / report_name

        require(

            f"Previous evidence exists: {report_name}",

            path.is_file()

        )

        actual_hash = sha256_file(path)

        require(

            f"Previous evidence checksum: {report_name}",

            actual_hash == str(expected_hash).upper()

        )

        PREVIOUS_EVIDENCE[report_name] = actual_hash

    # ------------------------------------------------------
    # 10.2 Create isolated staging directories
    # ------------------------------------------------------

    DIMENSIONS.mkdir(

        parents=True,

        exist_ok=False

    )

    FACTS.mkdir(

        parents=True,

        exist_ok=False

    )

    log(
        f"Staging directory: {STAGING}"
    )

    # ------------------------------------------------------
    # 10.3 Open production database in read-only mode
    # ------------------------------------------------------

    heading(
        "READ-ONLY DATABASE VERIFICATION"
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

        "SQLite database integrity",

        rows("PRAGMA integrity_check") == [("ok",)]

    )

    require(

        "No database foreign key violations",

        len(rows("PRAGMA foreign_key_check")) == 0

    )

    actual_views = {

        row[0]

        for row in rows("""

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

    require(

        "All 20 certified sales views available",

        len(sales_views) == 20

    )

    require(

        "All eight finance views preserved",

        len(finance_views) == 8

    )

    expected_views = {

        config["view"]

        for config in FACT_CONFIG

    } | {"vw_sales_customer"}

    require(

        "Expected sales analytical view inventory",

        sales_views == expected_views

    )

    for config in FACT_CONFIG:

        actual_count = scalar(

            f"SELECT COUNT(*) "
            f"FROM {quote(config['view'])}"

        )

        require(

            f"{config['view']}: certified record count",

            actual_count == config["expected"]

        )

    # ------------------------------------------------------
    # 10.4 Customer dimension
    # ------------------------------------------------------

    heading(
        "CUSTOMER DIMENSION"
    )

    customer_allowed = {

        "CustomerID",
        "CustomerName",
        "CustomerSegment",
        "Industry",
        "Region",
        "City",
        "State",
        "Country",
        "CustomerSince",
        "SalesRepEmployeeID",
        "PaymentTerms",
        "IsActive",
        "CreditLimitMinor"

    }

    customer_columns = privacy_filter(

        "vw_sales_customer",

        columns("vw_sales_customer"),

        customer_allowed

    )

    customer_records = query_records(

        f"SELECT "
        f"{', '.join(map(quote, customer_columns))} "
        f"FROM vw_sales_customer "
        f"ORDER BY CustomerID"

    )

    export_dataset(

        name="sales_dim_customer",

        dataset_type="Dimension",

        records=customer_records,

        key_columns=["CustomerID"],

        source="vw_sales_customer",

        grain="One customer",

        expected_records=220

    )

    # ------------------------------------------------------
    # 10.5 Item dimension
    # ------------------------------------------------------

    heading(
        "ITEM DIMENSION"
    )

    item_allowed = {

        "ItemID",
        "ItemCode",
        "ItemName",
        "ItemGroup",
        "ItemType",
        "UnitOfMeasure",
        "SupplyMode",
        "ProductionLeadTimeDays",
        "TaxCategory",
        "CollectionName",
        "StyleFamily",
        "PrimaryMaterial",
        "Finish",
        "Color",
        "SizeDescriptor",
        "LifecycleStatus",
        "LaunchDate",
        "IsActive"

    }

    item_columns = privacy_filter(

        "Item",

        columns("Item"),

        item_allowed

    )

    require(

        "Item unit of measure is available",

        "UnitOfMeasure" in item_columns

    )

    item_records = query_records(

        f"SELECT "
        f"{', '.join(map(quote, item_columns))} "
        f"FROM Item "
        f"ORDER BY ItemID"

    )

    export_dataset(

        name="sales_dim_item",

        dataset_type="Dimension",

        records=item_records,

        key_columns=["ItemID"],

        source="Item",

        grain="One enterprise item",

        expected_records=266

    )

    # ------------------------------------------------------
    # 10.6 Employee dimension
    # ------------------------------------------------------

    heading(
        "EMPLOYEE DIMENSION"
    )

    employee_allowed = {

        "EmployeeID",
        "Department",
        "DepartmentID",
        "DepartmentName",
        "JobTitle",
        "Position",
        "EmploymentStatus",
        "EmployeeType",
        "CostCenterID",
        "IsActive"

    }

    employee_columns = privacy_filter(

        "Employee",

        columns("Employee"),

        employee_allowed

    )

    require(

        "Employee identifier available",

        "EmployeeID" in employee_columns

    )

    employee_records = query_records(

        f"SELECT "
        f"{', '.join(map(quote, employee_columns))} "
        f"FROM Employee "
        f"ORDER BY EmployeeID"

    )

    export_dataset(

        name="sales_dim_employee",

        dataset_type="Dimension",

        records=employee_records,

        key_columns=["EmployeeID"],

        source="Employee",

        grain="One employee; restricted analytical attributes",

        expected_records=120

    )

    # ------------------------------------------------------
    # 10.7 Export all sales fact tables
    # ------------------------------------------------------

    heading(
        "SALES FACT TABLE PREPARATION"
    )

    observed_dates = set()

    fact_periods = set()

    for config in FACT_CONFIG:

        view = config["view"]

        selected_columns = privacy_filter(

            view,

            columns(view)

        )

        require(

            f"{view}: primary grain columns retained",

            all(

                key in selected_columns

                for key in config["keys"]

            )

        )

        select_expression = ", ".join(

            map(quote, selected_columns)

        )

        order_expression = ", ".join(

            map(quote, config["keys"])

        )

        records = query_records(

            f"SELECT {select_expression} "

            f"FROM {quote(view)} "

            f"ORDER BY {order_expression}"

        )

        for record in records:

            # Add a conformed reporting-period key.

            if (

                "CalendarYear" in record

                and "CalendarMonth" in record

            ):

                period = reporting_period(

                    record["CalendarYear"],

                    record["CalendarMonth"]

                )

                record["ReportingPeriodKey"] = period

                if period:

                    fact_periods.add(period)

            # Identify valid date attributes.
            # Timestamp fields are not treated as dates.

            for column in selected_columns:

                if not column.endswith("Date"):

                    continue

                value = record[column]

                if is_missing(value):

                    continue

                try:

                    parsed = date.fromisoformat(
                        str(value)
                    )

                except ValueError:

                    continue

                observed_dates.add(parsed)

        export_dataset(

            name=config["name"],

            dataset_type="Fact",

            records=records,

            key_columns=config["keys"],

            source=view,

            grain=config["grain"],

            expected_records=config["expected"]

        )

    # ------------------------------------------------------
    # 10.8 Calendar date dimension
    # ------------------------------------------------------

    heading(
        "CONFORMED CALENDAR DIMENSION"
    )

    require(

        "Observed sales dates available",

        len(observed_dates) > 0

    )

    first_date = min(observed_dates)

    last_date = max(observed_dates)

    calendar_start = date(

        first_date.year,

        1,

        1

    )

    calendar_end = date(

        last_date.year,

        12,

        31

    )

    calendar_records = []

    current = calendar_start

    while current <= calendar_end:

        quarter = (

            (current.month - 1) // 3 + 1

        )

        calendar_records.append({

            "DateKey": current.isoformat(),

            "Date": current.isoformat(),

            "CalendarYear": current.year,

            "CalendarQuarter": quarter,

            "QuarterLabel": f"Q{quarter}",

            "CalendarMonth": current.month,

            "MonthName": current.strftime("%B"),

            "MonthShortName": current.strftime("%b"),

            "YearMonth": current.strftime("%Y-%m"),

            "YearMonthSort": (

                current.year * 100 + current.month

            ),

            "DayOfMonth": current.day,

            "DayOfWeekNumber": current.isoweekday(),

            "DayName": current.strftime("%A"),

            "IsWeekend": int(

                current.isoweekday() >= 6

            ),

            "ReportingPeriodKey": current.strftime(

                "%Y-%m"

            )

        })

        current += timedelta(days=1)

    expected_calendar_days = (

        calendar_end - calendar_start

    ).days + 1

    export_dataset(

        name="sales_dim_date",

        dataset_type="Dimension",

        records=calendar_records,

        key_columns=["DateKey"],

        source="Derived from observed sales dates",

        grain="One calendar date",

        expected_records=expected_calendar_days

    )

    # ------------------------------------------------------
    # 10.9 Reporting period dimension
    # ------------------------------------------------------

    heading(
        "REPORTING PERIOD DIMENSION"
    )

    order_periods = {

        record["ReportingPeriodKey"]

        for record in DATASETS[

            "sales_fact_monthly_order_performance"

        ]

    }

    invoice_periods = {

        record["ReportingPeriodKey"]

        for record in DATASETS[

            "sales_fact_monthly_invoice_performance"

        ]

    }

    require(

        "Observed order reporting months",

        len(order_periods) == 36

    )

    require(

        "Observed invoice reporting months",

        len(invoice_periods) == 36

    )

    period_records = []

    for period in sorted(fact_periods):

        year, month = map(

            int,

            period.split("-")

        )

        quarter = (month - 1) // 3 + 1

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

        period_records.append({

            "ReportingPeriodKey": period,

            "CalendarYear": year,

            "CalendarMonth": month,

            "CalendarQuarter": quarter,

            "QuarterLabel": f"Q{quarter}",

            "MonthName": month_start.strftime("%B"),

            "YearMonthSort": year * 100 + month,

            "PeriodStartDate": month_start.isoformat(),

            "PeriodEndDate": month_end.isoformat(),

            "HasObservedOrders": int(

                period in order_periods

            ),

            "HasObservedInvoices": int(

                period in invoice_periods

            ),

            "PeriodCompletenessConfirmed": 0

        })

    export_dataset(

        name="sales_dim_reporting_period",

        dataset_type="Dimension",

        records=period_records,

        key_columns=["ReportingPeriodKey"],

        source="Observed fact reporting periods",

        grain="One observed sales reporting month"

    )

    # ------------------------------------------------------
    # 10.10 Validate dimension and fact inventory
    # ------------------------------------------------------

    heading(
        "ANALYTICAL DATASET INVENTORY"
    )

    dimension_count = sum(

        record["Dataset_Type"] == "Dimension"

        for record in MANIFEST

    )

    fact_count = sum(

        record["Dataset_Type"] == "Fact"

        for record in MANIFEST

    )

    require(

        "Five analytical dimensions prepared",

        dimension_count == 5

    )

    require(

        "Nineteen analytical facts prepared",

        fact_count == 19

    )

    require(

        "Total analytical dataset inventory",

        len(MANIFEST) == 24

    )

    # ------------------------------------------------------
    # 10.11 Validate conformed relationships
    # ------------------------------------------------------

    heading(
        "DIMENSIONAL RELATIONSHIP VALIDATION"
    )

    primary_date_roles = {

        "sales_fact_order_header": "OrderDate",

        "sales_fact_order_line": "OrderDate",

        "sales_fact_invoice_header": "InvoiceDate",

        "sales_fact_invoice_line": "InvoiceDate",

        "sales_fact_shipment_line": "ShipmentDate",

        "sales_fact_order_fulfilment": "OrderDate",

        "sales_fact_return_line": "ReturnDate",

        "sales_fact_shipment_return_summary": "ShipmentDate",

        "sales_fact_credit_memo": "CreditMemoDate",

        "sales_fact_customer_refund": "RefundDate",

        "sales_fact_service_billing": "BillingPeriodStartDate",

        "sales_fact_service_time": "WorkDate",

        "sales_fact_commission_accrual": "AccrualDate",

        "sales_fact_commission_adjustment": "AdjustmentDate",

        "sales_fact_commission_payment": "PaymentDate"

    }

    for config in FACT_CONFIG:

        child = config["name"]

        child_columns = DATASET_COLUMNS[child]

        if "CustomerID" in child_columns:

            validate_relationship(

                "sales_dim_customer",

                "CustomerID",

                child,

                "CustomerID",

                "Customer",

                optional=True

            )

        if "ItemID" in child_columns:

            validate_relationship(

                "sales_dim_item",

                "ItemID",

                child,

                "ItemID",

                "Commercial item",

                optional=True

            )

        # Employee relationships are role-specific.

        employee_roles = [

            column

            for column in (

                "SalesRepEmployeeID",

                "EmployeeID",

                "ApprovedByEmployeeID",

                "CreatedByEmployeeID"

            )

            if column in child_columns

        ]

        for index, column in enumerate(employee_roles):

            validate_relationship(

                "sales_dim_employee",

                "EmployeeID",

                child,

                column,

                column,

                optional=True,

                active_recommended=(index == 0)

            )

        # Date relationships use role-playing semantics.
        # Only the primary transaction date is proposed
        # as active.

        primary_date = primary_date_roles.get(child)

        for column in child_columns:

            if not column.endswith("Date"):

                continue

            values = [

                record[column]

                for record in DATASETS[child]

                if not is_missing(record[column])

            ]

            if not values:

                continue

            try:

                for value in values:

                    date.fromisoformat(str(value))

            except ValueError:

                review(

                    "Temporal semantics",

                    f"{child}.{column} not linked "
                    "to the calendar dimension",

                    "Non-date or timestamp values detected."

                )

                continue

            validate_relationship(

                "sales_dim_date",

                "DateKey",

                child,

                column,

                f"Date role: {column}",

                optional=True,

                active_recommended=(

                    column == primary_date

                )

            )

        if "ReportingPeriodKey" in child_columns:

            validate_relationship(

                "sales_dim_reporting_period",

                "ReportingPeriodKey",

                child,

                "ReportingPeriodKey",

                "Monthly reporting period",

                optional=False,

                active_recommended=(

                    child in {

                        "sales_fact_customer_monthly_activity",

                        "sales_fact_monthly_order_performance",

                        "sales_fact_monthly_invoice_performance"

                    }

                )

            )

    # ------------------------------------------------------
    # 10.12 Reconcile commercial amounts
    # ------------------------------------------------------

    heading(
        "COMMERCIAL AGGREGATION RECONCILIATION"
    )

    reconcile_measure(

        "Recorded sales order count",

        scalar("SELECT COUNT(*) FROM SalesOrder"),

        len(DATASETS["sales_fact_order_header"]),

        "Recorded orders, not recognised revenue"

    )

    reconcile_measure(

        "Recorded invoice count",

        scalar("SELECT COUNT(*) FROM SalesInvoice"),

        len(DATASETS["sales_fact_invoice_header"]),

        "Recorded commercial invoices"

    )

    reconcile_measure(

        "Recorded order value in minor units",

        previous["Recorded_Order_Value_Minor"],

        sum_field(

            "sales_fact_order_header",

            "OrderTotalMinor"

        ),

        "Commercial order value"

    )

    reconcile_measure(

        "Recorded invoice grand total in minor units",

        previous["Recorded_Invoice_Grand_Total_Minor"],

        sum_field(

            "sales_fact_invoice_header",

            "GrandTotalMinor"

        ),

        "Includes recorded freight and tax"

    )

    reconcile_measure(

        "Order header and line totals",

        sum_field(

            "sales_fact_order_header",

            "OrderTotalMinor"

        ),

        sum_field(

            "sales_fact_order_line",

            "LineTotalMinor"

        ),

        "Alternative representations of order value"

    )

    reconcile_measure(

        "Invoice subtotal and line totals",

        sum_field(

            "sales_fact_invoice_header",

            "SubTotalMinor"

        ),

        sum_field(

            "sales_fact_invoice_line",

            "LineTotalMinor"

        ),

        "Invoice subtotal excludes header freight and tax"

    )

    reconcile_measure(

        "Monthly order value reconciliation",

        sum_field(

            "sales_fact_order_header",

            "OrderTotalMinor"

        ),

        sum_field(

            "sales_fact_monthly_order_performance",

            "RecordedOrderValueMinor"

        ),

        "Monthly aggregate must not be added to detail"

    )

    reconcile_measure(

        "Monthly invoice grand total reconciliation",

        sum_field(

            "sales_fact_invoice_header",

            "GrandTotalMinor"

        ),

        sum_field(

            "sales_fact_monthly_invoice_performance",

            "RecordedInvoiceGrandTotalMinor"

        ),

        "Monthly aggregate must not be added to detail"

    )

    reconcile_measure(

        "Customer monthly order value reconciliation",

        sum_field(

            "sales_fact_order_header",

            "OrderTotalMinor"

        ),

        sum_field(

            "sales_fact_customer_monthly_activity",

            "RecordedOrderValueMinor"

        ),

        "Customer-month aggregate"

    )

    reconcile_measure(

        "Customer monthly order count reconciliation",

        len(DATASETS["sales_fact_order_header"]),

        sum_field(

            "sales_fact_customer_monthly_activity",

            "OrderCount"

        )

    )

    reconcile_measure(

        "Monthly order count reconciliation",

        len(DATASETS["sales_fact_order_header"]),

        sum_field(

            "sales_fact_monthly_order_performance",

            "OrderCount"

        )

    )

    reconcile_measure(

        "Monthly invoice count reconciliation",

        len(DATASETS["sales_fact_invoice_header"]),

        sum_field(

            "sales_fact_monthly_invoice_performance",

            "InvoiceCount"

        )

    )

    # ------------------------------------------------------
    # 10.13 Reconcile individual order and invoice grains
    # ------------------------------------------------------

    heading(
        "DOCUMENT-LEVEL RECONCILIATION"
    )

    order_lines = defaultdict(int)

    for record in DATASETS[

        "sales_fact_order_line"

    ]:

        order_lines[record["SalesOrderID"]] += (

            minor_value(record["LineTotalMinor"]) or 0

        )

    order_mismatches = 0

    order_header_keys = set()

    for record in DATASETS[

        "sales_fact_order_header"

    ]:

        key = record["SalesOrderID"]

        order_header_keys.add(key)

        if order_lines.get(key, 0) != minor_value(

            record["OrderTotalMinor"]

        ):

            order_mismatches += 1

    require(

        "All order header totals reconcile to lines",

        order_mismatches == 0,

        f"Mismatched orders={order_mismatches}"

    )

    require(

        "No order lines reference missing order headers",

        set(order_lines).issubset(order_header_keys)

    )

    invoice_lines = defaultdict(int)

    for record in DATASETS[

        "sales_fact_invoice_line"

    ]:

        invoice_lines[record["SalesInvoiceID"]] += (

            minor_value(record["LineTotalMinor"]) or 0

        )

    invoice_mismatches = 0

    invoice_header_keys = set()

    for record in DATASETS[

        "sales_fact_invoice_header"

    ]:

        key = record["SalesInvoiceID"]

        invoice_header_keys.add(key)

        if invoice_lines.get(key, 0) != minor_value(

            record["SubTotalMinor"]

        ):

            invoice_mismatches += 1

    require(

        "All invoice subtotals reconcile to lines",

        invoice_mismatches == 0,

        f"Mismatched invoices={invoice_mismatches}"

    )

    require(

        "No invoice lines reference missing invoice headers",

        set(invoice_lines).issubset(invoice_header_keys)

    )

    # ------------------------------------------------------
    # 10.14 Reconcile fulfilment classifications
    # ------------------------------------------------------

    heading(
        "ORDER FULFILMENT RECONCILIATION"
    )

    fulfilment_counts = defaultdict(int)

    for record in DATASETS[

        "sales_fact_order_fulfilment"

    ]:

        fulfilment_counts[

            record["FulfilmentClassification"]

        ] += 1

    expected_fulfilment = {

        "Fully shipped": 21638,

        "Partially shipped": 179,

        "No observed shipment": 452

    }

    for classification, expected in (

        expected_fulfilment.items()

    ):

        reconcile_measure(

            f"Fulfilment classification: {classification}",

            expected,

            fulfilment_counts.get(

                classification,

                0

            ),

            "Observed order-line classification"

        )

    require(

        "All fulfilment records accounted for",

        sum(fulfilment_counts.values()) == 22269

    )

    require(

        "No unexpected fulfilment classifications",

        set(fulfilment_counts)
        == set(expected_fulfilment)

    )

    # ------------------------------------------------------
    # 10.15 Reconcile shipment and return quantities
    # ------------------------------------------------------

    heading(
        "SHIPMENT AND RETURN RECONCILIATION"
    )

    shipment_by_order_line = defaultdict(Decimal)

    for record in DATASETS[

        "sales_fact_shipment_line"

    ]:

        shipment_by_order_line[

            record["SalesOrderLineID"]

        ] += decimal_value(

            record["QuantityShipped"]

        )

    quantity_mismatches = 0

    for record in DATASETS[

        "sales_fact_order_fulfilment"

    ]:

        expected = shipment_by_order_line.get(

            record["SalesOrderLineID"],

            ZERO

        )

        actual = decimal_value(

            record["ShippedQuantity"]

        )

        if abs(expected - actual) > Decimal("0.000001"):

            quantity_mismatches += 1

    require(

        "Shipment quantities reconcile by order line",

        quantity_mismatches == 0,

        f"Mismatches={quantity_mismatches}"

    )

    returns_by_shipment = defaultdict(Decimal)

    for record in DATASETS[

        "sales_fact_return_line"

    ]:

        returns_by_shipment[

            record["ShipmentLineID"]

        ] += decimal_value(

            record["QuantityReturned"]

        )

    return_mismatches = 0

    for record in DATASETS[

        "sales_fact_shipment_return_summary"

    ]:

        expected = returns_by_shipment.get(

            record["ShipmentLineID"],

            ZERO

        )

        actual = decimal_value(

            record["ReturnedQuantity"]

        )

        if abs(expected - actual) > Decimal("0.000001"):

            return_mismatches += 1

    require(

        "Returned quantities reconcile by shipment line",

        return_mismatches == 0,

        f"Mismatches={return_mismatches}"

    )

    # ------------------------------------------------------
    # 10.16 Service contribution reconciliation
    # ------------------------------------------------------

    heading(
        "SERVICE CONTRIBUTION RECONCILIATION"
    )

    reconcile_measure(

        "Recorded service billing",

        sum_field(

            "sales_fact_service_billing",

            "LineAmountMinor"

        ),

        sum_field(

            "sales_fact_service_engagement",

            "RecordedBillingMinor"

        ),

        "Recorded service billing, not recognised revenue"

    )

    reconcile_measure(

        "Recorded service labour cost",

        sum_field(

            "sales_fact_service_time",

            "ExtendedCostMinor"

        ),

        sum_field(

            "sales_fact_service_engagement",

            "RecordedLabourCostMinor"

        ),

        "Recorded labour cost only"

    )

    reconcile_measure(

        "Diagnostic service labour contribution",

        sum_field(

            "sales_fact_service_billing",

            "LineAmountMinor"

        ) - sum_field(

            "sales_fact_service_time",

            "ExtendedCostMinor"

        ),

        sum_field(

            "sales_fact_service_engagement",

            "DiagnosticLabourContributionMinor"

        ),

        "Excludes other service delivery costs"

    )

    # ------------------------------------------------------
    # 10.17 Carry forward business limitations
    # ------------------------------------------------------

    heading(
        "BUSINESS SEMANTICS AND GOVERNANCE REVIEW"
    )

    limitations = [

        (
            "Prior review exceptions",

            f"{PREVIOUS_REVIEW_EXCEPTIONS} previous "
            "sales precision review exceptions remain "
            "subject to business assessment."
        ),

        (
            "Reporting currency",

            "Enterprise reporting currency is unconfirmed."
        ),

        (
            "Revenue recognition",

            "Recorded commercial invoices must not be "
            "treated as recognised accounting revenue."
        ),

        (
            "Invoice-to-ledger reconciliation",

            "Previously identified invoice-to-ledger "
            "differences remain unresolved."
        ),

        (
            "Commission adjustment signs",

            "Recorded adjustment signs are preserved. "
            "Accounting sign interpretation is unapproved."
        ),

        (
            "Mixed units of measure",

            "Quantity measures must be aggregated within "
            "compatible item and unit-of-measure groups."
        ),

        (
            "Transaction statuses",

            "Recorded transaction populations are retained. "
            "No new business status exclusions are authorised."
        ),

        (
            "Customer retention",

            "Observed purchasing behaviour is not proof "
            "of contractual customer retention."
        ),

        (
            "Service contribution",

            "Recorded billing less labour cost is a "
            "diagnostic contribution measure, not net profit."
        ),

        (
            "Discount calculation",

            "Recorded line totals are retained. "
            "Discount reconstruction remains unapproved."
        ),

        (
            "Reporting period completeness",

            "Calendar coverage does not establish "
            "business-period completeness."
        ),

        (
            "Non-additive measures",

            "Ratios, averages, rates and distinct customer "
            "counts must be recomputed at the reporting grain."
        ),

        (
            "Overlapping fact tables",

            "Headers, lines and summaries represent "
            "overlapping commercial transactions. "
            "Their totals must not be added together."
        ),

        (
            "Power BI relationship implementation",

            "Relationships are proposed and technically "
            "checked but have not been implemented or "
            "tested inside Power BI."
        ),

        (
            "Privacy and data minimisation",

            "Rule-based column exclusions are applied. "
            "A manual privacy review is required before "
            "public GitHub publication."
        ),

        (
            "Business KPI certification",

            "No sales KPI has received final business approval."
        )

    ]

    for category, description in limitations:

        review(

            category,

            description

        )

    # ------------------------------------------------------
    # 10.18 Final database preservation
    # ------------------------------------------------------

    heading(
        "FINAL DATABASE PRESERVATION"
    )

    require(

        "No database changes performed by connection",

        CONNECTION.total_changes == 0

    )

    CONNECTION.close()

    CONNECTION = None

    DATABASE_HASH_AFTER = sha256_file(
        DATABASE
    )

    require(

        "Production database checksum unchanged",

        DATABASE_HASH_BEFORE == DATABASE_HASH_AFTER

    )

    # ------------------------------------------------------
    # 10.19 Verify final staged dataset checksums
    # ------------------------------------------------------

    heading(
        "FINAL ANALYTICAL FILE VERIFICATION"
    )

    for record in MANIFEST:

        path = STAGING / record["Relative_Path"]

        require(

            f"{record['Dataset']}: staged file exists",

            path.is_file()

        )

        require(

            f"{record['Dataset']}: final checksum verified",

            sha256_file(path) == record["SHA256"]

        )

    failed_controls = sum(

        record["Status"] == "FAIL"

        for record in CONTROLS

    )

    critical_exceptions = sum(

        record["Severity"] == "CRITICAL"

        for record in EXCEPTIONS

    )

    require(

        "No failed analytical validation controls",

        failed_controls == 0

    )

    require(

        "No critical analytical exceptions",

        critical_exceptions == 0

    )

    # ------------------------------------------------------
    # 10.20 Publish validated analytical datasets
    # ------------------------------------------------------

    heading(
        "VALIDATED DATASET PUBLICATION"
    )

    require(

        "Publication destination remains unused",

        not OUTPUT.exists()

    )

    STAGING.rename(OUTPUT)

    PUBLICATION_COMPLETED = True

    for record in MANIFEST:

        final_path = OUTPUT / record["Relative_Path"]

        require(

            f"{record['Dataset']}: published checksum verified",

            final_path.is_file()

            and sha256_file(final_path) == record["SHA256"]

        )

        record["Published_Path"] = str(final_path)

    TECHNICAL_PASSED = True

    log(
        f"Validated datasets published to: {OUTPUT}"
    )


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

    # Quarantine published files if a post-publication
    # validation failure occurred.

    if (

        PUBLICATION_COMPLETED

        and not TECHNICAL_PASSED

        and OUTPUT.exists()

    ):

        quarantine = (

            ANALYTICAL_ROOT

            / f"_sales_failed_publication_{RUN_ID}"

        )

        try:

            OUTPUT.rename(quarantine)

            PUBLICATION_COMPLETED = False

            log(
                f"Failed publication quarantined: "
                f"{quarantine}"
            )

        except OSError as error:

            log(
                f"CRITICAL: Publication quarantine "
                f"failed: {error}"
            )


# ==========================================================
# 12. FINAL VALIDATION STATISTICS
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

dimension_count = sum(

    record["Dataset_Type"] == "Dimension"

    for record in MANIFEST

)

fact_count = sum(

    record["Dataset_Type"] == "Fact"

    for record in MANIFEST

)

dimension_records = sum(

    record["Record_Count"]

    for record in MANIFEST

    if record["Dataset_Type"] == "Dimension"

)

fact_records = sum(

    record["Record_Count"]

    for record in MANIFEST

    if record["Dataset_Type"] == "Fact"

)

total_records = (

    dimension_records + fact_records

)

total_columns = sum(

    record["Column_Count"]

    for record in MANIFEST

)

total_cells = sum(

    record["Record_Count"]

    * record["Column_Count"]

    for record in MANIFEST

)

total_monetary_columns = sum(

    record["Monetary_Columns"]

    for record in MANIFEST

)

total_orphans = sum(

    record["Orphan_Records"]

    for record in RELATIONSHIPS

)

total_relationships = len(
    RELATIONSHIPS
)

failed_relationships = sum(

    record["Technical_Status"] == "FAIL"

    for record in RELATIONSHIPS

)

failed_reconciliations = sum(

    record["Status"] == "FAIL"

    for record in RECONCILIATIONS

)

excluded_columns = sum(

    not record["Exported"]

    for record in PRIVACY_REGISTER

)

database_unchanged = (

    DATABASE_HASH_BEFORE is not None

    and DATABASE_HASH_BEFORE == DATABASE_HASH_AFTER

)

success_rate = (

    100 * passed_controls / total_controls

    if total_controls else 0

)

TECHNICAL_PASSED = (

    TECHNICAL_PASSED

    and PUBLICATION_COMPLETED

    and failed_controls == 0

    and critical_exceptions == 0

    and failed_relationships == 0

    and failed_reconciliations == 0

    and database_unchanged

)

STATUS = (

    "PASSED - SALES ANALYTICAL DATASETS PREPARED"

    if TECHNICAL_PASSED

    else "FAILED - REVIEW REQUIRED"

)


# ==========================================================
# 13. EXPORT VALIDATION REPORTS
# ==========================================================

heading(
    "VALIDATION REPORT GENERATION"
)

report_records = {

    "manifest": MANIFEST,

    "dictionary": DICTIONARY,

    "relationships": RELATIONSHIPS,

    "reconciliation": RECONCILIATIONS,

    "privacy": PRIVACY_REGISTER,

    "controls": CONTROLS,

    "exceptions": EXCEPTIONS

}

report_hashes = {}

for report_key, records in report_records.items():

    path = VALIDATION / REPORTS[report_key]

    write_csv(

        path,

        records

    )

    report_hashes[path.name] = sha256_file(path)

    log(

        f"REPORT: {path.name} | "

        f"{len(records):,} records"

    )


# ==========================================================
# 14. GENERATE ANALYTICAL MODEL DOCUMENTATION
# ==========================================================

if TECHNICAL_PASSED:

    documentation = [

        "# Sales Analytical Data Model",

        "",

        "## Enterprise Business Health Intelligence",

        "",

        "Stage 4.7.3.5 — Sales Analytical Dataset Preparation",

        "",

        f"Technical run: `{RUN_ID}`",

        "",

        f"Previous precision run: `{PREVIOUS_RUN_ID}`",

        "",

        "## 1. Model purpose",

        "",

        "The model supports commercial performance analysis, "

        "customer behaviour assessment, order fulfilment, "

        "returns, service activity and commission analysis.",

        "",

        "## 2. Dataset inventory",

        "",

        "| Dataset | Type | Grain | Records |",

        "|---|---|---|---:|"

    ]

    for record in MANIFEST:

        documentation.append(

            f"| `{record['Dataset']}` "

            f"| {record['Dataset_Type']} "

            f"| {record['Analytical_Grain']} "

            f"| {record['Record_Count']:,} |"

        )

    documentation.extend([

        "",

        "## 3. Dimensional modelling standards",

        "",

        "- Use single-direction dimension-to-fact filters.",

        "- Keep transaction identifiers as text.",

        "- Do not automatically create fact-to-fact relationships.",

        "- Preserve separate transaction and summary grains.",

        "- Use role-playing dates or inactive date relationships.",

        "- Avoid activating multiple date paths simultaneously.",

        "- Use reporting-period dimensions for monthly summaries.",

        "- Review all proposed relationships before activation.",

        "",

        "## 4. Relationship inventory",

        "",

        "| Parent | Child | Child key | Active proposed | Orphans |",

        "|---|---|---|---|---:|"

    ])

    for record in RELATIONSHIPS:

        documentation.append(

            f"| `{record['Parent_Dataset']}` "

            f"| `{record['Child_Dataset']}` "

            f"| `{record['Child_Key']}` "

            f"| {record['Active_Recommended']} "

            f"| {record['Orphan_Records']} |"

        )

    documentation.extend([

        "",

        "## 5. Monetary precision",

        "",

        "Monetary columns ending in `Minor` are exported "

        "as exact integer minor-unit values.",

        "",

        "The source scale is 100. Divide by 100 only when "

        "presenting approved monetary measures.",

        "",

        "The enterprise reporting currency remains unconfirmed.",

        "",

        "## 6. Aggregation restrictions",

        "",

        "- Do not add order headers and order lines together.",

        "- Do not add invoice headers and invoice lines together.",

        "- Do not add monthly summaries to transaction totals.",

        "- Recompute ratios and averages at the selected grain.",

        "- Do not sum distinct customer counts across months.",

        "- Aggregate quantities only within compatible units.",

        "- Commercial invoice amounts are not recognised revenue.",

        "",

        "## 7. Data governance",

        "",

        "Customer contact information and unnecessary employee "

        "personal attributes are excluded using column rules.",

        "",

        "The model retains customer organisation names and "

        "operational identifiers. Public release requires "

        "manual privacy review.",

        "",

        "## 8. Business review limitations",

        ""

    ])

    for record in EXCEPTIONS:

        if record["Severity"] == "REVIEW":

            documentation.append(

                f"- **{record['Category']}:** "

                f"{record['Description']}"

            )

    documentation.extend([

        "",

        "## 9. Technical validation results",

        "",

        f"- Dimensions: {dimension_count}",

        f"- Fact tables: {fact_count}",

        f"- Analytical records: {total_records:,}",

        f"- Relationships validated: {total_relationships}",

        f"- Relationship orphans: {total_orphans}",

        f"- Controls passed: {passed_controls}/{total_controls}",

        f"- Critical exceptions: {critical_exceptions}",

        f"- Review exceptions: {review_exceptions}",

        f"- Production database unchanged: {database_unchanged}",

        "",

        "## 10. Certification boundary",

        "",

        "This document represents internal technical validation "

        "of the analytical dataset preparation process.",

        "",

        "It does not represent final KPI approval, external "

        "financial certification, or completed Power BI testing."

    ])

    MODEL_DOCUMENT.write_text(

        "\n".join(documentation),

        encoding="utf-8"

    )

    log(
        f"DOCUMENTATION: {MODEL_DOCUMENT}"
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

    "SALES ANALYTICAL DATASET PREPARATION",

    "STAGE 4.7.3.5",

    "=" * 78,

    f"Run ID: {RUN_ID}",

    f"Previous precision run: {PREVIOUS_RUN_ID}",

    f"Status: {STATUS}",

    "",

    "DATABASE PRESERVATION",

    "-" * 78,

    f"Production checksum before: {DATABASE_HASH_BEFORE}",

    f"Production checksum after: {DATABASE_HASH_AFTER}",

    f"Production database unchanged: {database_unchanged}",

    "",

    "ANALYTICAL DATASET INVENTORY",

    "-" * 78,

    f"Dimensions prepared: {dimension_count}",

    f"Fact tables prepared: {fact_count}",

    f"Total analytical datasets: {len(MANIFEST)}",

    f"Dimension records: {dimension_records:,}",

    f"Fact records: {fact_records:,}",

    f"Total analytical records: {total_records:,}",

    f"Total analytical columns: {total_columns:,}",

    f"Total analytical cells: {total_cells:,}",

    f"Monetary minor-unit columns: {total_monetary_columns}",

    "",

    "DIMENSIONAL RELATIONSHIPS",

    "-" * 78,

    f"Relationships validated: {total_relationships}",

    f"Relationship failures: {failed_relationships}",

    f"Relationship orphan records: {total_orphans}",

    "",

    "RECONCILIATION AND GOVERNANCE",

    "-" * 78,

    f"Reconciliation checks: {len(RECONCILIATIONS)}",

    f"Failed reconciliations: {failed_reconciliations}",

    f"Column exclusion decisions: {excluded_columns}",

    f"Previous sales review exceptions: "
    f"{PREVIOUS_REVIEW_EXCEPTIONS}",

    "Business metric approval completed: False",

    "Sales KPIs certified: 0",

    "Enterprise reporting currency confirmed: False",

    "Power BI relationships implemented: False",

    "",

    "=" * 78,

    "FINAL VALIDATION STATUS",

    "=" * 78,

    f"Validation controls assessed: {total_controls}",

    f"Validation controls passed: {passed_controls}",

    f"Validation controls failed: {failed_controls}",

    f"Validation success rate: {success_rate:.2f}%",

    f"Critical exceptions: {critical_exceptions}",

    f"Review exceptions: {review_exceptions}",

    f"Dataset publication completed: {PUBLICATION_COMPLETED}",

    f"Sales analytical dataset preparation passed: "
    f"{TECHNICAL_PASSED}",

    f"Stage 4.7.3.5 technically completed: "
    f"{TECHNICAL_PASSED}",

    f"Ready for final sales technical certification: "
    f"{TECHNICAL_PASSED}",

    f"Execution time in seconds: {elapsed}",

    f"Completion date: {completion_date}",

    "",

    f"Published dataset directory: {OUTPUT}",

    f"Staging directory: {STAGING}",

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

report_hashes[summary_path.name] = sha256_file(

    summary_path

)


# ==========================================================
# 16. TECHNICAL CERTIFICATE
# ==========================================================

certificate = {

    "Project": "Enterprise Business Health Intelligence",

    "Stage": "4.7.3.5",

    "Script": "21_sales_analytical_dataset_preparation.py",

    "Version": "1.0",

    "Run_ID": RUN_ID,

    "Previous_Precision_Run_ID": PREVIOUS_RUN_ID,

    "Status": STATUS,

    "Production_Database": str(DATABASE),

    "Production_SHA256_Before": DATABASE_HASH_BEFORE,

    "Production_SHA256_After": DATABASE_HASH_AFTER,

    "Production_Unchanged": database_unchanged,

    "Analytical_Output_Directory": str(OUTPUT),

    "Dimensions": dimension_count,

    "Fact_Tables": fact_count,

    "Total_Analytical_Datasets": len(MANIFEST),

    "Dimension_Records": dimension_records,

    "Fact_Records": fact_records,

    "Total_Analytical_Records": total_records,

    "Total_Analytical_Columns": total_columns,

    "Total_Analytical_Cells": total_cells,

    "Monetary_Minor_Unit_Columns": total_monetary_columns,

    "Relationships_Validated": total_relationships,

    "Failed_Relationships": failed_relationships,

    "Relationship_Orphans": total_orphans,

    "Reconciliation_Checks": len(RECONCILIATIONS),

    "Failed_Reconciliations": failed_reconciliations,

    "Validation_Controls_Assessed": total_controls,

    "Validation_Controls_Passed": passed_controls,

    "Validation_Controls_Failed": failed_controls,

    "Critical_Exceptions": critical_exceptions,

    "Review_Exceptions": review_exceptions,

    "Previous_Review_Exceptions": PREVIOUS_REVIEW_EXCEPTIONS,

    "Dataset_Publication_Completed": PUBLICATION_COMPLETED,

    "Technical_Validation_Passed": TECHNICAL_PASSED,

    "Stage_4_7_3_5_Technically_Completed": TECHNICAL_PASSED,

    "Ready_For_Final_Sales_Technical_Certification":

        TECHNICAL_PASSED,

    "Business_Metric_Approval_Completed": False,

    "Sales_KPIs_Certified": 0,

    "Enterprise_Reporting_Currency_Confirmed": False,

    "PowerBI_Relationships_Implemented": False,

    "Previous_Evidence_SHA256": PREVIOUS_EVIDENCE,

    "Validation_Report_SHA256": report_hashes,

    "Analytical_Dataset_SHA256": {

        record["Relative_Path"]: record["SHA256"]

        for record in MANIFEST

    },

    "Model_Document_SHA256": (

        sha256_file(MODEL_DOCUMENT)

        if TECHNICAL_PASSED and MODEL_DOCUMENT.is_file()

        else None

    ),

    "Completion_Date": completion_date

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

log(
    f"Final validation status: {STATUS}"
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

    f"\nTechnical certificate:\n{certificate_path}",

    flush=True

)

if not TECHNICAL_PASSED:

    raise SystemExit(1)

raise SystemExit(0)