"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
============================================================
Stage 4.7.3.2
Sales Metric Definitions and Formula Assessment

Script: 17_sales_metric_definition.py
Version: 1.0

Database access: READ ONLY
Dependencies: Python standard library

Outputs:
    Validation files 161-177

Purpose:
    Investigate commercial calculation rules, reconcile
    related transactions, and establish technically
    defensible sales KPI definitions.
============================================================
"""

import csv
import hashlib
import os
import re
import sqlite3
import traceback

from pathlib import Path
from datetime import datetime, date
from decimal import Decimal, getcontext, ROUND_HALF_UP
from collections import Counter, defaultdict


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

getcontext().prec = 100

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DATABASE = (
    ROOT / "04_SQL" / "Database"
    / "enterprise_business_health.db"
)

VALIDATION = ROOT / "04_SQL" / "Validation"

VALIDATION.mkdir(parents=True, exist_ok=True)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

START_TIME = datetime.now()

ZERO = Decimal("0")
ONE = Decimal("1")
HUNDRED = Decimal("100")
CENT = Decimal("0.01")

EXPECTED_DATABASE_HASH = (
    "794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0"
)

EXPECTED_SALES_TABLES = 25
EXPECTED_SALES_RECORDS = 180546
EXPECTED_SALES_COLUMNS = 288

EXPECTED_LEDGER_TOTAL = Decimal("731949908.31")

EXPECTED_FINANCIAL_VIEWS = {
    "vw_fin_account_mapping",
    "vw_fin_journal_classification",
    "vw_fin_general_ledger",
    "vw_fin_account_activity",
    "vw_fin_monthly_trial_balance",
    "vw_fin_monthly_income_statement",
    "vw_fin_annual_income_statement",
    "vw_fin_cost_centre_expenses"
}


# ============================================================
# 2. OUTPUT CONFIGURATION
# ============================================================

OUTPUT_NAMES = {

    "mapping":
        "161_sales_measure_mapping.csv",

    "orders":
        "162_sales_order_reconciliation.csv",

    "invoices":
        "163_sales_invoice_reconciliation.csv",

    "discounts":
        "164_sales_discount_formula_assessment.csv",

    "customers":
        "165_customer_activity_assessment.csv",

    "retention":
        "166_customer_retention_assessment.csv",

    "fulfilment":
        "167_sales_fulfilment_assessment.csv",

    "returns":
        "168_sales_return_reconciliation.csv",

    "credits":
        "169_credit_refund_reconciliation.csv",

    "services":
        "170_service_billing_reconciliation.csv",

    "commissions":
        "171_sales_commission_reconciliation.csv",

    "financial":
        "172_sales_financial_integration.csv",

    "kpis":
        "173_sales_kpi_definition_register.csv",

    "controls":
        "174_sales_metric_validation_controls.csv",

    "exceptions":
        "175_sales_metric_review_exceptions.csv",

    "summary":
        "176_sales_metric_definition_summary.txt",

    "log":
        "177_sales_metric_definition_execution.log"
}

OUTPUTS = {
    key: VALIDATION / filename
    for key, filename in OUTPUT_NAMES.items()
}

reports = {
    key: []
    for key in OUTPUTS
    if key not in {"summary", "log"}
}

connection = None

data = {}
schemas = {}

phase = "Initialisation"

database_hash_before = None
database_hash_after = None

execution_completed = False
reports_generated = False

statistics = {}

formula_results = {}

relationship_results = {}


# ============================================================
# 3. SUPPORT FUNCTIONS
# ============================================================

def log(message):

    line = (
        f"[{datetime.now():%Y-%m-%d %H:%M:%S}] "
        f"{message}"
    )

    print(line, flush=True)

    with OUTPUTS["log"].open(
        "a", encoding="utf-8"
    ) as file:

        file.write(line + "\n")


def add_report(key, **values):

    reports[key].append({
        "Run_ID": RUN_ID,
        **values
    })


def issue(priority, area, message):

    add_report(
        "exceptions",
        Phase=phase,
        Priority=priority,
        Area=area,
        Issue=str(message),
        Business_Approval_Required=(
            priority == "Review"
        )
    )

    log(f"{priority.upper()}: {area}: {message}")


def check(name, expected, actual, fatal=True):

    passed = expected == actual

    add_report(
        "controls",
        Phase=phase,
        Validation_Control=name,
        Expected_Result=str(expected),
        Actual_Result=str(actual),
        Passed=passed
    )

    if passed:

        log(f"PASS: {name}")

    else:

        message = (
            f"Expected {expected}; received {actual}"
        )

        issue("Critical", name, message)

        if fatal:

            raise RuntimeError(
                f"{name}: {message}"
            )

    return passed


def qi(value):

    return '"' + str(value).replace('"', '""') + '"'


def missing(value):

    return (
        value is None
        or str(value).strip() == ""
    )


def dec(value):

    if missing(value):

        raise ValueError(
            "Missing numeric value"
        )

    result = Decimal(str(value))

    if not result.is_finite():

        raise ValueError(
            f"Nonfinite value: {value}"
        )

    return result


def optional_decimal(value):

    return None if missing(value) else dec(value)


def text(value):

    if value is None:

        return ""

    if isinstance(value, Decimal):

        return format(value, "f")

    return str(value)


def money(value):

    return value.quantize(
        CENT,
        rounding=ROUND_HALF_UP
    )


def percentage(numerator, denominator):

    if denominator == 0:

        return ""

    return text(
        (
            Decimal(numerator)
            / Decimal(denominator)
            * HUNDRED
        ).quantize(
            Decimal("0.000001"),
            rounding=ROUND_HALF_UP
        )
    )


def parse_date(value):

    if missing(value):

        return None

    return date.fromisoformat(str(value))


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(8 * 1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()


def sidecars():

    return [

        str(Path(str(DATABASE) + suffix))

        for suffix in [
            "-journal",
            "-wal",
            "-shm"
        ]

        if Path(
            str(DATABASE) + suffix
        ).exists()
    ]


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def write_text(path, content):

    temporary = path.with_suffix(
        path.suffix + ".tmp"
    )

    temporary.write_text(
        content,
        encoding="utf-8"
    )

    os.replace(temporary, path)


def write_report(key, default_fields):

    fields = list(default_fields)

    for row in reports[key]:

        for field in row:

            if field not in fields:

                fields.append(field)

    path = OUTPUTS[key]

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
        writer.writerows(reports[key])

    os.replace(temporary, path)

    log(f"Report saved: {path.name}")


def certification_value(content, label):

    values = re.findall(
        r"^" + re.escape(label)
        + r":[ \t]*(.*?)[ \t]*$",
        content,
        flags=re.MULTILINE
    )

    values = [
        value.strip()
        for value in values
    ]

    if not values:

        raise RuntimeError(
            f"Certification field missing: {label}"
        )

    if len(set(values)) != 1:

        raise RuntimeError(
            f"Conflicting certification field: {label}"
        )

    return values[-1]


def index_rows(table, key):

    result = {}

    for row in data[table]:

        value = row[key]

        if missing(value):

            raise RuntimeError(
                f"Missing key: {table}.{key}"
            )

        if value in result:

            raise RuntimeError(
                f"Duplicate key: {table}.{key}"
            )

        result[value] = row

    return result


def group_rows(table, key):

    result = defaultdict(list)

    for row in data[table]:

        if not missing(row[key]):

            result[row[key]].append(row)

    return result


def sum_field(rows, field):

    """
    Returns exact total, populated count and missing count.

    Missing values are not silently treated as valid zeros.
    """

    total = ZERO
    populated = 0
    missing_count = 0

    for row in rows:

        value = row[field]

        if missing(value):

            missing_count += 1

        else:

            total += dec(value)
            populated += 1

    return total, populated, missing_count


def observed_distribution(rows, field):

    counts = Counter(
        "<NULL>" if missing(row[field])
        else str(row[field])
        for row in rows
    )

    return "; ".join(
        f"{key}: {value}"
        for key, value in sorted(counts.items())
    )


def relationship_test(
    parent_table,
    parent_key,
    child_table,
    child_key
):

    parents = index_rows(
        parent_table,
        parent_key
    )

    populated = 0
    unmatched = 0
    missing_count = 0

    for row in data[child_table]:

        value = row[child_key]

        if missing(value):

            missing_count += 1
            continue

        populated += 1

        if value not in parents:

            unmatched += 1

    result = {

        "Parent_Table": parent_table,

        "Parent_Key": parent_key,

        "Child_Table": child_table,

        "Child_Key": child_key,

        "Child_Records": len(data[child_table]),

        "Populated_Child_Keys": populated,

        "Missing_Child_Keys": missing_count,

        "Unmatched_Child_Keys": unmatched,

        "Matched_Child_Keys": populated - unmatched,

        "Technical_Compatibility": (
            populated > 0
            and unmatched == 0
        )
    }

    name = (
        f"{parent_table}.{parent_key}"
        f" -> {child_table}.{child_key}"
    )

    relationship_results[name] = result

    check(
        f"Relationship population: {name}",
        len(data[child_table]),
        populated + missing_count
    )

    if unmatched:

        issue(
            "Review",
            "Relationship assessment",
            f"{name}: {unmatched} unmatched records."
        )

    return result


# ============================================================
# 4. VERIFIED SOURCE SCHEMA
# ============================================================

REQUIRED_FIELDS = {

    "Customer": [
        "CustomerID",
        "CustomerSegment",
        "Region",
        "Industry",
        "CustomerSince",
        "CreditLimit",
        "IsActive"
    ],

    "SalesOrder": [
        "SalesOrderID",
        "CustomerID",
        "OrderDate",
        "RequestedDeliveryDate",
        "Status",
        "OrderTotal"
    ],

    "SalesOrderLine": [
        "SalesOrderLineID",
        "SalesOrderID",
        "ItemID",
        "Quantity",
        "BaseListPrice",
        "UnitPrice",
        "Discount",
        "LineTotal",
        "PricingMethod"
    ],

    "SalesInvoice": [
        "SalesInvoiceID",
        "SalesOrderID",
        "CustomerID",
        "InvoiceDate",
        "SubTotal",
        "FreightAmount",
        "TaxAmount",
        "GrandTotal",
        "Status"
    ],

    "SalesInvoiceLine": [
        "SalesInvoiceLineID",
        "SalesInvoiceID",
        "SalesOrderLineID",
        "ShipmentLineID",
        "Quantity",
        "BaseListPrice",
        "UnitPrice",
        "Discount",
        "LineTotal",
        "PricingMethod"
    ],

    "Shipment": [
        "ShipmentID",
        "SalesOrderID",
        "ShipmentDate",
        "DeliveryDate",
        "Status",
        "FreightCost",
        "BillableFreightAmount"
    ],

    "ShipmentLine": [
        "ShipmentLineID",
        "ShipmentID",
        "SalesOrderLineID",
        "QuantityShipped",
        "ExtendedStandardCost"
    ],

    "SalesReturn": [
        "SalesReturnID",
        "SalesOrderID",
        "CustomerID",
        "ReturnDate",
        "ReasonCode",
        "Status"
    ],

    "SalesReturnLine": [
        "SalesReturnLineID",
        "SalesReturnID",
        "ShipmentLineID",
        "QuantityReturned",
        "ExtendedStandardCost"
    ],

    "CreditMemo": [
        "CreditMemoID",
        "OriginalSalesInvoiceID",
        "SalesReturnID",
        "CustomerID",
        "CreditMemoDate",
        "SubTotal",
        "FreightCreditAmount",
        "TaxAmount",
        "GrandTotal",
        "Status"
    ],

    "CreditMemoLine": [
        "CreditMemoLineID",
        "CreditMemoID",
        "SalesReturnLineID",
        "Quantity",
        "BaseListPrice",
        "UnitPrice",
        "Discount",
        "LineTotal",
        "PricingMethod"
    ],

    "CustomerRefund": [
        "CustomerRefundID",
        "CreditMemoID",
        "CustomerID",
        "RefundDate",
        "Amount"
    ],

    "ServiceEngagement": [
        "ServiceEngagementID",
        "CustomerID",
        "SalesOrderID",
        "SalesOrderLineID",
        "StartDate",
        "EndDate",
        "PlannedHours",
        "HourlyRate",
        "Status"
    ],

    "ServiceEngagementAssignment": [
        "ServiceEngagementAssignmentID",
        "ServiceEngagementID",
        "AssignedHours",
        "Status"
    ],

    "ServiceTimeEntry": [
        "ServiceTimeEntryID",
        "ServiceEngagementID",
        "WorkDate",
        "BillableHours",
        "NonBillableHours",
        "CostRateUsed",
        "ExtendedCost",
        "BillingStatus"
    ],

    "ServiceBillingLine": [
        "ServiceBillingLineID",
        "ServiceEngagementID",
        "SalesInvoiceLineID",
        "BillingPeriodStartDate",
        "BillingPeriodEndDate",
        "BilledHours",
        "HourlyRate",
        "LineAmount",
        "Status"
    ],

    "PromotionProgram": [
        "PromotionID",
        "DiscountPct",
        "EffectiveStartDate",
        "EffectiveEndDate",
        "Status"
    ],

    "PriceList": [
        "PriceListID",
        "CurrencyCode",
        "EffectiveStartDate",
        "EffectiveEndDate",
        "Status"
    ],

    "PriceListLine": [
        "PriceListLineID",
        "PriceListID",
        "ItemID",
        "MinimumQuantity",
        "UnitPrice",
        "MinimumUnitPrice",
        "Status"
    ],

    "PriceOverrideApproval": [
        "PriceOverrideApprovalID",
        "SalesOrderLineID",
        "ReferenceUnitPrice",
        "RequestedUnitPrice",
        "ApprovedUnitPrice",
        "Status"
    ],

    "SalesCommissionAccrual": [
        "SalesCommissionAccrualID",
        "SalesInvoiceID",
        "SalesInvoiceLineID",
        "SalesCommissionRateID",
        "CommissionBaseAmount",
        "CommissionRatePct",
        "CommissionAmount",
        "AccrualDate",
        "Status"
    ],

    "SalesCommissionAdjustment": [
        "SalesCommissionAdjustmentID",
        "SalesCommissionAccrualID",
        "CreditMemoID",
        "CreditMemoLineID",
        "CommissionBaseReductionAmount",
        "CommissionRatePct",
        "CommissionAdjustmentAmount",
        "AdjustmentDate",
        "Status"
    ],

    "SalesCommissionPayment": [
        "SalesCommissionPaymentID",
        "PaymentDate",
        "PeriodStartDate",
        "PeriodEndDate",
        "GrossAccrualAmount",
        "AdjustmentAmount",
        "NetPaymentAmount",
        "Status"
    ],

    "SalesCommissionPaymentLine": [
        "SalesCommissionPaymentLineID",
        "SalesCommissionPaymentID",
        "SourceDocumentType",
        "SourceDocumentID",
        "SourceLineID",
        "Amount"
    ],

    "SalesCommissionRate": [
        "SalesCommissionRateID",
        "RevenueType",
        "CustomerSegment",
        "RatePct",
        "EffectiveStartDate",
        "EffectiveEndDate",
        "Status"
    ]
}


# ============================================================
# 5. FORMULA TESTING FUNCTIONS
# ============================================================

def assess_formulas(
    report_key,
    assessment_name,
    table,
    target_field,
    formulas,
    group_field=None
):

    groups = defaultdict(list)

    groups["ALL RECORDS"] = data[table]

    if group_field:

        for row in data[table]:

            value = row[group_field]

            label = (
                "<NULL>"
                if missing(value)
                else str(value)
            )

            groups[
                f"{group_field}={label}"
            ].append(row)

    results = []

    for group_name, rows in groups.items():

        for formula_name, formula in formulas.items():

            tested = 0
            excluded = 0
            exact_matches = 0
            rounded_matches = 0
            informative_tested = 0
            informative_matches = 0

            absolute_difference = ZERO
            maximum_difference = ZERO

            for row in rows:

                try:

                    actual = dec(row[target_field])

                    predicted = formula(row)

                    if not predicted.is_finite():

                        raise ValueError(
                            "Nonfinite formula result"
                        )

                except (
                    ValueError,
                    ArithmeticError,
                    TypeError
                ):

                    excluded += 1
                    continue

                tested += 1

                difference = abs(
                    actual - predicted
                )

                absolute_difference += difference

                maximum_difference = max(
                    maximum_difference,
                    difference
                )

                exact_matches += int(
                    actual == predicted
                )

                rounded_match = (
                    actual == money(predicted)
                )

                rounded_matches += int(
                    rounded_match
                )

                informative = True

                if "Discount" in row:

                    informative = (
                        not missing(row["Discount"])
                        and dec(row["Discount"]) != ZERO
                    )

                if informative:

                    informative_tested += 1

                    informative_matches += int(
                        rounded_match
                    )

            result = {

                "Assessment": assessment_name,

                "Table_Name": table,

                "Target_Field": target_field,

                "Record_Group": group_name,

                "Candidate_Formula": formula_name,

                "Source_Records": len(rows),

                "Tested_Records": tested,

                "Excluded_Records": excluded,

                "Exact_Matches": exact_matches,

                "Rounded_Matches": rounded_matches,

                "Rounded_Mismatches": (
                    tested - rounded_matches
                ),

                "Rounded_Match_Percentage": percentage(
                    rounded_matches,
                    tested
                ),

                "Informative_Records_Tested": (
                    informative_tested
                ),

                "Informative_Records_Matched": (
                    informative_matches
                ),

                "Informative_Match_Percentage": percentage(
                    informative_matches,
                    informative_tested
                ),

                "Total_Absolute_Difference": text(
                    absolute_difference
                ),

                "Maximum_Absolute_Difference": text(
                    maximum_difference
                ),

                "All_Tested_Records_Match": (
                    tested > 0
                    and tested == rounded_matches
                ),

                "Complete_Population_Match": (
                    tested > 0
                    and excluded == 0
                    and tested == rounded_matches
                ),

                "Rounding_Method_Tested": (
                    "Two decimals; ROUND_HALF_UP"
                ),

                "Business_Formula_Approved": False
            }

            add_report(report_key, **result)

            results.append(result)

            check(
                f"Formula population: {table}; "
                f"{group_name}; {formula_name}",
                len(rows),
                tested + excluded
            )

    formula_results[assessment_name] = results

    return results


def line_formula_candidates():

    return {

        "Quantity * UnitPrice":

            lambda r:
                dec(r["Quantity"])
                * dec(r["UnitPrice"]),

        "Quantity * UnitPrice - Discount":

            lambda r:
                dec(r["Quantity"])
                * dec(r["UnitPrice"])
                - dec(r["Discount"]),

        "Quantity * (UnitPrice - Discount)":

            lambda r:
                dec(r["Quantity"])
                * (
                    dec(r["UnitPrice"])
                    - dec(r["Discount"])
                ),

        "Quantity * UnitPrice * (1 - Discount)":

            lambda r:
                dec(r["Quantity"])
                * dec(r["UnitPrice"])
                * (
                    ONE - dec(r["Discount"])
                ),

        "Quantity * UnitPrice * (1 - Discount / 100)":

            lambda r:
                dec(r["Quantity"])
                * dec(r["UnitPrice"])
                * (
                    ONE
                    - dec(r["Discount"]) / HUNDRED
                ),

        "Quantity * BaseListPrice - Discount":

            lambda r:
                dec(r["Quantity"])
                * dec(r["BaseListPrice"])
                - dec(r["Discount"]),

        "Quantity * (BaseListPrice - Discount)":

            lambda r:
                dec(r["Quantity"])
                * (
                    dec(r["BaseListPrice"])
                    - dec(r["Discount"])
                ),

        "Quantity * BaseListPrice * (1 - Discount)":

            lambda r:
                dec(r["Quantity"])
                * dec(r["BaseListPrice"])
                * (
                    ONE - dec(r["Discount"])
                ),

        "Quantity * BaseListPrice * (1 - Discount / 100)":

            lambda r:
                dec(r["Quantity"])
                * dec(r["BaseListPrice"])
                * (
                    ONE
                    - dec(r["Discount"]) / HUNDRED
                )
    }


# ============================================================
# 6. MAIN EXECUTION
# ============================================================

try:

    OUTPUTS["log"].write_text(
        "",
        encoding="utf-8"
    )

    log("=" * 70)
    log("SALES METRIC DEFINITIONS AND FORMULA ASSESSMENT")
    log(f"Run ID: {RUN_ID}")
    log("=" * 70)

    write_text(
        OUTPUTS["summary"],
        f"Run ID: {RUN_ID}\n"
        "Status: IN PROGRESS - NOT CERTIFIED\n"
    )


    # ========================================================
    # 7. PREREQUISITE VALIDATION
    # ========================================================

    phase = "Prerequisite validation"

    required_files = [

        DATABASE,

        VALIDATION
        / "148_sales_attribute_assessment.csv",

        VALIDATION
        / "159_sales_assessment_summary.txt",

        VALIDATION
        / "145_final_financial_certification_summary.txt"
    ]

    for path in required_files:

        check(
            f"Required file exists: {path.name}",
            True,
            path.is_file()
        )

    previous_summary = (

        VALIDATION
        / "159_sales_assessment_summary.txt"

    ).read_text(encoding="utf-8-sig")

    for label in [

        "Sales technical assessment passed",

        "Ready for Stage 4.7.3.2",

        "Production database unchanged"
    ]:

        check(
            f"Previous assessment: {label}",
            "True",
            certification_value(
                previous_summary,
                label
            )
        )

    previous_hash = certification_value(
        previous_summary,
        "Database checksum after"
    ).upper()

    check(
        "Previous assessment checksum",
        EXPECTED_DATABASE_HASH,
        previous_hash
    )

    financial_summary = (

        VALIDATION
        / "145_final_financial_certification_summary.txt"

    ).read_text(encoding="utf-8-sig")

    check(
        "Financial certification checksum",
        EXPECTED_DATABASE_HASH,
        certification_value(
            financial_summary,
            "Database checksum after"
        ).upper()
    )

    check(
        "Production database sidecars absent",
        [],
        sidecars()
    )

    database_hash_before = sha256_file(
        DATABASE
    )

    check(
        "Certified production checksum",
        EXPECTED_DATABASE_HASH,
        database_hash_before
    )


    # ========================================================
    # 8. READ-ONLY DATABASE CONNECTION
    # ========================================================

    phase = "Database integrity"

    connection = sqlite3.connect(
        DATABASE.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=120
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 120000")
    connection.execute("BEGIN")

    check(
        "Read-only protection enabled",
        1,
        connection.execute(
            "PRAGMA query_only"
        ).fetchone()[0]
    )

    check(
        "Database integrity",
        ["ok"],
        [
            row[0]
            for row in connection.execute(
                "PRAGMA integrity_check"
            )
        ]
    )

    check(
        "Foreign-key violations",
        0,
        sum(
            1
            for _ in connection.execute(
                "PRAGMA foreign_key_check"
            )
        )
    )

    business_tables = [

        row[0]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT GLOB 'sqlite_*'
              AND name NOT GLOB 'audit_*'
        """)
    ]

    check(
        "Enterprise business tables preserved",
        82,
        len(business_tables)
    )

    enterprise_records = sum(

        connection.execute(
            f"SELECT COUNT(*) FROM {qi(table)}"
        ).fetchone()[0]

        for table in business_tables
    )

    check(
        "Enterprise records preserved",
        2270230,
        enterprise_records
    )

    views = {

        row[0]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
              AND name GLOB 'vw_fin_*'
        """)
    }

    check(
        "Financial views preserved",
        EXPECTED_FINANCIAL_VIEWS,
        views
    )


    # ========================================================
    # 9. SOURCE SCHEMA VALIDATION
    # ========================================================

    phase = "Source schema validation"

    attribute_profile = read_csv(
        VALIDATION
        / "148_sales_attribute_assessment.csv"
    )

    expected_schema = defaultdict(set)

    for row in attribute_profile:

        expected_schema[
            row["Table_Name"]
        ].add(
            row["Column_Name"]
        )

    check(
        "Previous attribute profile coverage",
        EXPECTED_SALES_COLUMNS,
        len(attribute_profile)
    )

    check(
        "Previous attribute profile table coverage",
        EXPECTED_SALES_TABLES,
        len(expected_schema)
    )

    check(
        "Sales table scope",
        set(expected_schema),
        set(REQUIRED_FIELDS)
    )

    for table, fields in REQUIRED_FIELDS.items():

        actual_fields = {

            row["name"]

            for row in connection.execute(
                f"PRAGMA table_info({qi(table)})"
            )
        }

        schemas[table] = actual_fields

        check(
            f"{table}: certified schema preserved",
            expected_schema[table],
            actual_fields
        )

        check(
            f"{table}: required analytical fields",
            set(fields),
            set(fields) & actual_fields
        )

        data[table] = [

            dict(row)

            for row in connection.execute(
                f"SELECT * FROM {qi(table)}"
            )
        ]

        log(
            f"Loaded {table}: "
            f"{len(data[table]):,} records"
        )

    check(
        "Sales source records",
        EXPECTED_SALES_RECORDS,
        sum(
            len(rows)
            for rows in data.values()
        )
    )

    check(
        "Sales source attributes",
        EXPECTED_SALES_COLUMNS,
        sum(
            len(columns)
            for columns in schemas.values()
        )
    )


    # ========================================================
    # 10. SALES MEASURE MAPPING
    # ========================================================

    phase = "Sales measure mapping"

    measure_definitions = [

        (
            "SalesOrder", "OrderTotal",
            "Commercial order value",
            "Header",
            "OrderDate",
            "Sum eligible orders only"
        ),

        (
            "SalesOrderLine", "LineTotal",
            "Commercial order line value",
            "Line",
            "Parent OrderDate",
            "Sum eligible order lines"
        ),

        (
            "SalesOrderLine", "Quantity",
            "Ordered quantity",
            "Line",
            "Parent OrderDate",
            "Do not combine incompatible units"
        ),

        (
            "SalesOrderLine", "BaseListPrice",
            "Reference unit price",
            "Line",
            "Parent OrderDate",
            "Do not sum unit prices"
        ),

        (
            "SalesOrderLine", "UnitPrice",
            "Transaction unit price",
            "Line",
            "Parent OrderDate",
            "Quantity-weighted analysis"
        ),

        (
            "SalesOrderLine", "Discount",
            "Discount candidate",
            "Line",
            "Parent OrderDate",
            "Formula assessment required"
        ),

        (
            "SalesInvoice", "SubTotal",
            "Invoice subtotal",
            "Header",
            "InvoiceDate",
            "Separate from tax and freight"
        ),

        (
            "SalesInvoice", "GrandTotal",
            "Gross invoiced amount",
            "Header",
            "InvoiceDate",
            "Not automatically recognised revenue"
        ),

        (
            "SalesInvoice", "FreightAmount",
            "Invoiced freight",
            "Header",
            "InvoiceDate",
            "Sum eligible invoices"
        ),

        (
            "SalesInvoice", "TaxAmount",
            "Invoiced tax",
            "Header",
            "InvoiceDate",
            "Exclude from revenue unless justified"
        ),

        (
            "SalesInvoiceLine", "LineTotal",
            "Invoice line value",
            "Line",
            "Parent InvoiceDate",
            "Do not add to invoice header totals"
        ),

        (
            "ShipmentLine", "QuantityShipped",
            "Shipped quantity",
            "Line",
            "Parent ShipmentDate",
            "Match original order line"
        ),

        (
            "ShipmentLine", "ExtendedStandardCost",
            "Shipped standard cost",
            "Line",
            "Parent ShipmentDate",
            "Not automatically recognised COGS"
        ),

        (
            "Shipment", "FreightCost",
            "Shipment freight cost",
            "Header",
            "ShipmentDate",
            "Separate from billable freight"
        ),

        (
            "Shipment", "BillableFreightAmount",
            "Billable shipment freight",
            "Header",
            "ShipmentDate",
            "Potential invoice overlap"
        ),

        (
            "SalesReturnLine", "QuantityReturned",
            "Returned quantity",
            "Line",
            "Parent ReturnDate",
            "Match original shipment line"
        ),

        (
            "SalesReturnLine", "ExtendedStandardCost",
            "Returned standard cost",
            "Line",
            "Parent ReturnDate",
            "Not equivalent to refund value"
        ),

        (
            "CreditMemo", "GrandTotal",
            "Gross credit amount",
            "Header",
            "CreditMemoDate",
            "Do not add refunds to credits"
        ),

        (
            "CreditMemoLine", "LineTotal",
            "Credit memo line value",
            "Line",
            "Parent CreditMemoDate",
            "Reconcile with credit subtotal"
        ),

        (
            "CustomerRefund", "Amount",
            "Refund payment amount",
            "Transaction",
            "RefundDate",
            "Separate cash movement"
        ),

        (
            "ServiceEngagement", "PlannedHours",
            "Planned service hours",
            "Engagement",
            "StartDate",
            "Planning measure"
        ),

        (
            "ServiceTimeEntry", "BillableHours",
            "Recorded billable hours",
            "Time entry",
            "WorkDate",
            "Eligibility requires approval"
        ),

        (
            "ServiceTimeEntry", "NonBillableHours",
            "Recorded nonbillable hours",
            "Time entry",
            "WorkDate",
            "Separate from billable hours"
        ),

        (
            "ServiceTimeEntry", "ExtendedCost",
            "Recorded service labour cost",
            "Time entry",
            "WorkDate",
            "Not total service cost"
        ),

        (
            "ServiceBillingLine", "BilledHours",
            "Service billed hours",
            "Billing line",
            "BillingPeriodEndDate",
            "Separate from worked hours"
        ),

        (
            "ServiceBillingLine", "LineAmount",
            "Service billing value",
            "Billing line",
            "BillingPeriodEndDate",
            "Avoid invoice revenue duplication"
        ),

        (
            "SalesCommissionAccrual", "CommissionAmount",
            "Accrued commission",
            "Accrual",
            "AccrualDate",
            "Separate from cash payments"
        ),

        (
            "SalesCommissionAdjustment",
            "CommissionAdjustmentAmount",
            "Commission adjustment",
            "Adjustment",
            "AdjustmentDate",
            "Sign convention requires testing"
        ),

        (
            "SalesCommissionPayment", "NetPaymentAmount",
            "Commission payment",
            "Payment",
            "PaymentDate",
            "Separate from commission expense"
        ),

        (
            "SalesCommissionPaymentLine", "Amount",
            "Commission payment allocation",
            "Payment line",
            "Parent PaymentDate",
            "Reconcile with payment header"
        )
    ]

    for (
        table,
        field,
        measure,
        grain,
        date_field,
        restriction
    ) in measure_definitions:

        total, populated, absent = sum_field(
            data[table],
            field
        )

        add_report(
            "mapping",

            Table_Name=table,
            Source_Field=field,
            Proposed_Measure=measure,
            Proposed_Grain=grain,
            Proposed_Reporting_Date=date_field,

            Source_Records=len(data[table]),

            Populated_Records=populated,

            Missing_Records=absent,

            Exact_Diagnostic_Total=(
                text(total)
                if populated else ""
            ),

            Aggregation_Restriction=restriction,

            Currency_Confirmed=False,

            Business_Definition_Approved=False
        )

        check(
            f"Measure population: {table}.{field}",
            len(data[table]),
            populated + absent
        )

    statistics["measure_mappings"] = len(
        reports["mapping"]
    )


    # ========================================================
    # 11. RELATIONSHIP ASSESSMENT
    # ========================================================

    phase = "Commercial relationship assessment"

    relationship_specs = [

        (
            "Customer", "CustomerID",
            "SalesOrder", "CustomerID"
        ),

        (
            "SalesOrder", "SalesOrderID",
            "SalesOrderLine", "SalesOrderID"
        ),

        (
            "SalesOrder", "SalesOrderID",
            "SalesInvoice", "SalesOrderID"
        ),

        (
            "SalesInvoice", "SalesInvoiceID",
            "SalesInvoiceLine", "SalesInvoiceID"
        ),

        (
            "SalesOrderLine", "SalesOrderLineID",
            "SalesInvoiceLine", "SalesOrderLineID"
        ),

        (
            "SalesOrder", "SalesOrderID",
            "Shipment", "SalesOrderID"
        ),

        (
            "Shipment", "ShipmentID",
            "ShipmentLine", "ShipmentID"
        ),

        (
            "SalesOrderLine", "SalesOrderLineID",
            "ShipmentLine", "SalesOrderLineID"
        ),

        (
            "ShipmentLine", "ShipmentLineID",
            "SalesInvoiceLine", "ShipmentLineID"
        ),

        (
            "SalesReturn", "SalesReturnID",
            "SalesReturnLine", "SalesReturnID"
        ),

        (
            "ShipmentLine", "ShipmentLineID",
            "SalesReturnLine", "ShipmentLineID"
        ),

        (
            "SalesInvoice", "SalesInvoiceID",
            "CreditMemo", "OriginalSalesInvoiceID"
        ),

        (
            "CreditMemo", "CreditMemoID",
            "CreditMemoLine", "CreditMemoID"
        ),

        (
            "SalesReturnLine", "SalesReturnLineID",
            "CreditMemoLine", "SalesReturnLineID"
        ),

        (
            "CreditMemo", "CreditMemoID",
            "CustomerRefund", "CreditMemoID"
        ),

        (
            "ServiceEngagement", "ServiceEngagementID",
            "ServiceTimeEntry", "ServiceEngagementID"
        ),

        (
            "ServiceEngagement", "ServiceEngagementID",
            "ServiceBillingLine", "ServiceEngagementID"
        ),

        (
            "SalesInvoiceLine", "SalesInvoiceLineID",
            "ServiceBillingLine", "SalesInvoiceLineID"
        ),

        (
            "SalesCommissionAccrual",
            "SalesCommissionAccrualID",
            "SalesCommissionAdjustment",
            "SalesCommissionAccrualID"
        ),

        (
            "SalesCommissionPayment",
            "SalesCommissionPaymentID",
            "SalesCommissionPaymentLine",
            "SalesCommissionPaymentID"
        ),

        (
            "SalesCommissionRate",
            "SalesCommissionRateID",
            "SalesCommissionAccrual",
            "SalesCommissionRateID"
        )
    ]

    for specification in relationship_specs:

        result = relationship_test(
            *specification
        )

        add_report(
            "mapping",

            Assessment_Type="Relationship test",

            **result,

            Analytical_Join_Approved=False
        )

    statistics["relationships_assessed"] = len(
        relationship_results
    )


    # ========================================================
    # 12. SALES ORDER RECONCILIATION
    # ========================================================

    phase = "Sales order reconciliation"

    orders = index_rows(
        "SalesOrder",
        "SalesOrderID"
    )

    order_lines = group_rows(
        "SalesOrderLine",
        "SalesOrderID"
    )

    order_exact_matches = 0
    order_mismatches = 0
    order_not_comparable = 0

    for order_id, order in orders.items():

        lines = order_lines.get(
            order_id, []
        )

        line_total, populated, absent = sum_field(
            lines,
            "LineTotal"
        )

        header_total = optional_decimal(
            order["OrderTotal"]
        )

        comparable = (

            header_total is not None

            and len(lines) > 0

            and absent == 0
        )

        difference = (

            header_total - line_total

            if comparable else None
        )

        exact_match = (
            comparable
            and difference == ZERO
        )

        if not comparable:

            order_not_comparable += 1

        elif exact_match:

            order_exact_matches += 1

        else:

            order_mismatches += 1

        add_report(
            "orders",

            SalesOrderID=order_id,

            CustomerID=order["CustomerID"],

            OrderDate=order["OrderDate"],

            OrderStatus=order["Status"],

            Order_Line_Count=len(lines),

            Populated_Line_Amounts=populated,

            Missing_Line_Amounts=absent,

            Header_Order_Total=text(header_total),

            Sum_Of_Line_Totals=text(line_total),

            Header_Line_Difference=text(difference),

            Comparable=comparable,

            Exact_Match=exact_match,

            Status_Eligibility_Approved=False
        )

    check(
        "Order reconciliation coverage",
        len(orders),
        len(reports["orders"])
    )

    check(
        "Order reconciliation classification",
        len(orders),
        order_exact_matches
        + order_mismatches
        + order_not_comparable
    )

    statistics.update({

        "order_exact_matches":
            order_exact_matches,

        "order_mismatches":
            order_mismatches,

        "order_not_comparable":
            order_not_comparable
    })

    if order_mismatches or order_not_comparable:

        issue(
            "Review",
            "Order reconciliation",
            f"{order_mismatches} mismatches; "
            f"{order_not_comparable} noncomparable orders."
        )


    # ========================================================
    # 13. SALES INVOICE RECONCILIATION
    # ========================================================

    phase = "Sales invoice reconciliation"

    invoices = index_rows(
        "SalesInvoice",
        "SalesInvoiceID"
    )

    invoice_lines = group_rows(
        "SalesInvoiceLine",
        "SalesInvoiceID"
    )

    invoice_subtotal_matches = 0
    invoice_subtotal_mismatches = 0
    invoice_subtotal_excluded = 0

    invoice_grand_matches = 0
    invoice_grand_mismatches = 0
    invoice_grand_excluded = 0

    for invoice_id, invoice in invoices.items():

        lines = invoice_lines.get(
            invoice_id, []
        )

        line_total, populated, absent = sum_field(
            lines,
            "LineTotal"
        )

        subtotal = optional_decimal(
            invoice["SubTotal"]
        )

        freight = optional_decimal(
            invoice["FreightAmount"]
        )

        tax = optional_decimal(
            invoice["TaxAmount"]
        )

        grand_total = optional_decimal(
            invoice["GrandTotal"]
        )

        subtotal_comparable = (

            subtotal is not None

            and bool(lines)

            and absent == 0
        )

        subtotal_difference = (

            subtotal - line_total

            if subtotal_comparable else None
        )

        grand_comparable = all(

            value is not None

            for value in [
                subtotal,
                freight,
                tax,
                grand_total
            ]
        )

        calculated_grand = (

            subtotal + freight + tax

            if grand_comparable else None
        )

        grand_difference = (

            grand_total - calculated_grand

            if grand_comparable else None
        )

        subtotal_match = (

            subtotal_comparable

            and subtotal_difference == ZERO
        )

        grand_match = (

            grand_comparable

            and grand_difference == ZERO
        )

        if not subtotal_comparable:

            invoice_subtotal_excluded += 1

        elif subtotal_match:

            invoice_subtotal_matches += 1

        else:

            invoice_subtotal_mismatches += 1

        if not grand_comparable:

            invoice_grand_excluded += 1

        elif grand_match:

            invoice_grand_matches += 1

        else:

            invoice_grand_mismatches += 1

        add_report(
            "invoices",

            SalesInvoiceID=invoice_id,

            SalesOrderID=invoice["SalesOrderID"],

            CustomerID=invoice["CustomerID"],

            InvoiceDate=invoice["InvoiceDate"],

            InvoiceStatus=invoice["Status"],

            Invoice_Line_Count=len(lines),

            Missing_Line_Amounts=absent,

            Header_Subtotal=text(subtotal),

            Sum_Of_Line_Totals=text(line_total),

            Subtotal_Difference=text(
                subtotal_difference
            ),

            Subtotal_Comparable=subtotal_comparable,

            Subtotal_Exact_Match=subtotal_match,

            Freight_Amount=text(freight),

            Tax_Amount=text(tax),

            Header_Grand_Total=text(grand_total),

            Calculated_Grand_Total=text(
                calculated_grand
            ),

            Grand_Total_Difference=text(
                grand_difference
            ),

            Grand_Total_Comparable=grand_comparable,

            Grand_Total_Exact_Match=grand_match,

            Recognised_Revenue_Approved=False
        )

    check(
        "Invoice reconciliation coverage",
        len(invoices),
        len(reports["invoices"])
    )

    check(
        "Invoice subtotal classification",
        len(invoices),
        invoice_subtotal_matches
        + invoice_subtotal_mismatches
        + invoice_subtotal_excluded
    )

    check(
        "Invoice grand total classification",
        len(invoices),
        invoice_grand_matches
        + invoice_grand_mismatches
        + invoice_grand_excluded
    )

    statistics.update({

        "invoice_subtotal_matches":
            invoice_subtotal_matches,

        "invoice_subtotal_mismatches":
            invoice_subtotal_mismatches,

        "invoice_subtotal_excluded":
            invoice_subtotal_excluded,

        "invoice_grand_matches":
            invoice_grand_matches,

        "invoice_grand_mismatches":
            invoice_grand_mismatches,

        "invoice_grand_excluded":
            invoice_grand_excluded
    })

    if (
        invoice_subtotal_mismatches
        or invoice_grand_mismatches
        or invoice_subtotal_excluded
        or invoice_grand_excluded
    ):

        issue(
            "Review",
            "Invoice reconciliation",
            "Invoice subtotal or grand total "
            "exceptions require investigation."
        )


    # ========================================================
    # 14. DISCOUNT FORMULA ASSESSMENT
    # ========================================================

    phase = "Discount formula assessment"

    for table in [

        "SalesOrderLine",
        "SalesInvoiceLine",
        "CreditMemoLine"
    ]:

        assess_formulas(
            report_key="discounts",

            assessment_name=f"{table} pricing",

            table=table,

            target_field="LineTotal",

            formulas=line_formula_candidates(),

            group_field="PricingMethod"
        )

        assess_formulas(
            report_key="discounts",

            assessment_name=f"{table} discount field",

            table=table,

            target_field="Discount",

            formulas={

                "BaseListPrice - UnitPrice":

                    lambda r:
                        dec(r["BaseListPrice"])
                        - dec(r["UnitPrice"]),

                "Quantity * (BaseListPrice - UnitPrice)":

                    lambda r:
                        dec(r["Quantity"])
                        * (
                            dec(r["BaseListPrice"])
                            - dec(r["UnitPrice"])
                        ),

                "(BaseListPrice - UnitPrice) / BaseListPrice":

                    lambda r:
                        (
                            dec(r["BaseListPrice"])
                            - dec(r["UnitPrice"])
                        )
                        / dec(r["BaseListPrice"]),

                "(BaseListPrice - UnitPrice) / BaseListPrice * 100":

                    lambda r:
                        (
                            dec(r["BaseListPrice"])
                            - dec(r["UnitPrice"])
                        )
                        / dec(r["BaseListPrice"])
                        * HUNDRED
            },

            group_field="PricingMethod"
        )

    statistics["discount_formula_tests"] = len(
        reports["discounts"]
    )

    issue(
        "Review",
        "Discount methodology",
        "Formula agreement must be assessed by pricing "
        "method and informative nonzero-discount records. "
        "No formula is automatically approved."
    )


    # ========================================================
    # 15. CUSTOMER ACTIVITY ASSESSMENT
    # ========================================================

    phase = "Customer activity assessment"

    customers = index_rows(
        "Customer",
        "CustomerID"
    )

    customer_orders = group_rows(
        "SalesOrder",
        "CustomerID"
    )

    customer_invoices = group_rows(
        "SalesInvoice",
        "CustomerID"
    )

    customers_with_orders = 0
    repeat_customers = 0

    for customer_id, customer in customers.items():

        linked_orders = customer_orders.get(
            customer_id, []
        )

        linked_invoices = customer_invoices.get(
            customer_id, []
        )

        order_total, order_populated, order_missing = (
            sum_field(
                linked_orders,
                "OrderTotal"
            )
        )

        invoice_total, invoice_populated, invoice_missing = (
            sum_field(
                linked_invoices,
                "GrandTotal"
            )
        )

        dates = [

            parse_date(row["OrderDate"])

            for row in linked_orders

            if not missing(row["OrderDate"])
        ]

        count = len(linked_orders)

        customers_with_orders += int(count > 0)

        repeat_customers += int(count >= 2)

        add_report(
            "customers",

            CustomerID=customer_id,

            CustomerSegment=customer["CustomerSegment"],

            Region=customer["Region"],

            Industry=customer["Industry"],

            CustomerSince=customer["CustomerSince"],

            Master_IsActive=customer["IsActive"],

            CreditLimit=customer["CreditLimit"],

            Observed_Order_Count=count,

            Observed_Invoice_Count=len(linked_invoices),

            Has_Observed_Orders=count > 0,

            Has_Multiple_Observed_Orders=count >= 2,

            First_Observed_Order_Date=(
                min(dates).isoformat()
                if dates else ""
            ),

            Last_Observed_Order_Date=(
                max(dates).isoformat()
                if dates else ""
            ),

            Observed_Order_Value=text(order_total),

            Missing_Order_Amounts=order_missing,

            Observed_Invoice_Grand_Total=text(
                invoice_total
            ),

            Missing_Invoice_Amounts=invoice_missing,

            Order_Status_Distribution=observed_distribution(
                linked_orders,
                "Status"
            ),

            Invoice_Status_Distribution=observed_distribution(
                linked_invoices,
                "Status"
            ),

            Approved_Status_Filter_Applied=False,

            Customer_KPI_Approved=False
        )

    check(
        "Customer activity profile coverage",
        len(customers),
        len(reports["customers"])
    )

    statistics.update({

        "customer_count":
            len(customers),

        "customers_with_orders":
            customers_with_orders,

        "customers_without_orders":
            len(customers) - customers_with_orders,

        "repeat_customers":
            repeat_customers
    })


    # ========================================================
    # 16. CUSTOMER RETENTION ASSESSMENT
    # ========================================================

    phase = "Customer retention assessment"

    annual_customers = defaultdict(set)

    annual_months = defaultdict(set)

    annual_order_counts = Counter()

    annual_customer_orders = defaultdict(Counter)

    status_counts = Counter()

    excluded_orders = 0

    for row in data["SalesOrder"]:

        customer_id = row["CustomerID"]

        if (

            customer_id not in customers

            or missing(row["OrderDate"])
        ):

            excluded_orders += 1
            continue

        order_date = parse_date(
            row["OrderDate"]
        )

        year = order_date.year

        annual_customers[year].add(
            customer_id
        )

        annual_months[year].add(
            order_date.month
        )

        annual_order_counts[year] += 1

        annual_customer_orders[year][
            customer_id
        ] += 1

        status_counts[
            (year, str(row["Status"]))
        ] += 1

    check(
        "Retention source population",
        len(data["SalesOrder"]),
        sum(annual_order_counts.values())
        + excluded_orders
    )

    for year in sorted(annual_customers):

        current = annual_customers[year]

        prior = annual_customers.get(
            year - 1, set()
        )

        retained = current & prior

        prior_observed = (
            year - 1 in annual_customers
        )

        not_returning = prior - current

        not_in_prior = current - prior

        earlier_customers = set()

        for earlier_year, members in (
            annual_customers.items()
        ):

            if earlier_year < year:

                earlier_customers.update(members)

        first_observed = (
            current - earlier_customers
        )

        reactivated = (

            current

            & earlier_customers

        ) - prior

        repeat_count = sum(

            count >= 2

            for count in (
                annual_customer_orders[year].values()
            )
        )

        comparable_month_coverage = (

            annual_months[year]
            == set(range(1, 13))

            and annual_months.get(
                year - 1, set()
            )
            == set(range(1, 13))
        )

        add_report(
            "retention",

            Calendar_Year=year,

            Observed_Months=len(
                annual_months[year]
            ),

            Observed_Order_Count=annual_order_counts[year],

            Observed_Purchasing_Customers=len(current),

            Observed_Repeat_Customers=repeat_count,

            Observed_Repeat_Rate_Pct=percentage(
                repeat_count,
                len(current)
            ),

            Prior_Year_Observed=prior_observed,

            Prior_Year_Customers=(
                len(prior)
                if prior_observed else ""
            ),

            Retained_Customers=(
                len(retained)
                if prior_observed else ""
            ),

            Prior_Customers_Not_Observed_Current_Year=(
                len(not_returning)
                if prior_observed else ""
            ),

            Customers_Not_In_Prior_Year=(
                len(not_in_prior)
                if prior_observed else ""
            ),

            First_Observed_Customers=len(
                first_observed
            ),

            Reactivated_Observed_Customers=(
                len(reactivated)
                if prior_observed else ""
            ),

            Diagnostic_Retention_Rate_Pct=(
                percentage(
                    len(retained),
                    len(prior)
                )
                if prior_observed else ""
            ),

            Both_Years_Have_12_Observed_Months=(
                comparable_month_coverage
            ),

            Complete_Reporting_Period_Confirmed=False,

            Approved_Status_Filter_Applied=False,

            Retention_KPI_Approved=False
        )

        check(
            f"{year}: observed customer classification",
            len(current),
            len(retained) + len(not_in_prior)
        )

    statistics["retention_years"] = len(
        reports["retention"]
    )

    issue(
        "Review",
        "Customer retention",
        "First observed customers are not necessarily "
        "newly acquired customers. Partial years and "
        "unapproved order statuses limit interpretation."
    )


    # ========================================================
    # 17. ORDER FULFILMENT ASSESSMENT
    # ========================================================

    phase = "Order fulfilment assessment"

    shipments = index_rows(
        "Shipment",
        "ShipmentID"
    )

    shipments_by_order_line = group_rows(
        "ShipmentLine",
        "SalesOrderLineID"
    )

    fulfilment_counts = Counter()

    total_ordered_quantity = ZERO
    total_shipped_quantity = ZERO

    total_capped_quantity = ZERO

    for line in data["SalesOrderLine"]:

        line_id = line["SalesOrderLineID"]

        order = orders.get(
            line["SalesOrderID"]
        )

        linked_shipments = (
            shipments_by_order_line.get(
                line_id, []
            )
        )

        ordered_quantity = optional_decimal(
            line["Quantity"]
        )

        shipped_quantity, populated, absent = (
            sum_field(
                linked_shipments,
                "QuantityShipped"
            )
        )

        valid = (

            ordered_quantity is not None

            and ordered_quantity > ZERO

            and shipped_quantity >= ZERO

            and absent == 0
        )

        capped_quantity = None

        if not valid:

            category = "Not comparable"

        elif shipped_quantity == ZERO:

            category = "No observed shipment"

        elif shipped_quantity < ordered_quantity:

            category = "Partially shipped"

        elif shipped_quantity == ordered_quantity:

            category = "Fully shipped"

        else:

            category = "Shipped above ordered quantity"

        fulfilment_counts[category] += 1

        if valid:

            capped_quantity = min(
                shipped_quantity,
                ordered_quantity
            )

            total_ordered_quantity += ordered_quantity

            total_shipped_quantity += shipped_quantity

            total_capped_quantity += capped_quantity

        requested_date = (

            parse_date(
                order["RequestedDeliveryDate"]
            )

            if order else None
        )

        delivery_dates = []

        missing_delivery_dates = 0

        unmatched_shipments = 0

        inconsistent_order_links = 0

        for shipment_line in linked_shipments:

            shipment = shipments.get(
                shipment_line["ShipmentID"]
            )

            if shipment is None:

                unmatched_shipments += 1
                continue

            if (
                shipment["SalesOrderID"]
                != line["SalesOrderID"]
            ):

                inconsistent_order_links += 1

            delivered = parse_date(
                shipment["DeliveryDate"]
            )

            if delivered is None:

                missing_delivery_dates += 1

            else:

                delivery_dates.append(delivered)

        last_delivery = (

            max(delivery_dates)

            if delivery_dates else None
        )

        delivery_comparable = (

            valid

            and shipped_quantity >= ordered_quantity

            and requested_date is not None

            and last_delivery is not None

            and missing_delivery_dates == 0

            and unmatched_shipments == 0

            and inconsistent_order_links == 0
        )

        delivery_delay = (

            (last_delivery - requested_date).days

            if delivery_comparable else None
        )

        add_report(
            "fulfilment",

            SalesOrderLineID=line_id,

            SalesOrderID=line["SalesOrderID"],

            ItemID=line["ItemID"],

            OrderStatus=(
                order["Status"]
                if order else ""
            ),

            Ordered_Quantity=text(
                ordered_quantity
            ),

            Observed_Shipped_Quantity=text(
                shipped_quantity
            ),

            Capped_Shipped_Quantity=text(
                capped_quantity
            ),

            Shipment_Line_Count=len(
                linked_shipments
            ),

            Missing_Shipment_Quantities=absent,

            Fulfilment_Classification=category,

            Quantity_Comparable=valid,

            Diagnostic_Fulfilment_Pct=(
                percentage(
                    capped_quantity,
                    ordered_quantity
                )
                if valid else ""
            ),

            Requested_Delivery_Date=(
                requested_date.isoformat()
                if requested_date else ""
            ),

            Last_Observed_Delivery_Date=(
                last_delivery.isoformat()
                if last_delivery else ""
            ),

            Missing_Delivery_Dates=(
                missing_delivery_dates
            ),

            Unmatched_Shipment_Headers=(
                unmatched_shipments
            ),

            Inconsistent_Order_Links=(
                inconsistent_order_links
            ),

            Delivery_Comparable=delivery_comparable,

            Delivery_Delay_Days=delivery_delay,

            Delivered_By_Requested_Date=(
                delivery_delay <= 0
                if delivery_comparable else ""
            ),

            Status_Filter_Approved=False,

            Fulfilment_KPI_Approved=False
        )

    check(
        "Fulfilment assessment coverage",
        len(data["SalesOrderLine"]),
        len(reports["fulfilment"])
    )

    check(
        "Fulfilment classification reconciliation",
        len(data["SalesOrderLine"]),
        sum(fulfilment_counts.values())
    )

    statistics["fulfilment_counts"] = dict(
        fulfilment_counts
    )

    statistics["ordered_quantity"] = text(
        total_ordered_quantity
    )

    statistics["shipped_quantity"] = text(
        total_shipped_quantity
    )

    statistics["capped_fulfilment_pct"] = percentage(
        total_capped_quantity,
        total_ordered_quantity
    )

    issue(
        "Review",
        "Order fulfilment",
        "Enterprise quantity aggregation requires "
        "compatible units of measure and approved "
        "treatment of cancellations, services and "
        "shipment statuses."
    )


    # ========================================================
    # 18. SALES RETURN RECONCILIATION
    # ========================================================

    phase = "Sales return reconciliation"

    returns_by_shipment = group_rows(
        "SalesReturnLine",
        "ShipmentLineID"
    )

    return_headers = index_rows(
        "SalesReturn",
        "SalesReturnID"
    )

    return_excess_cases = 0

    return_shipped_total = ZERO
    return_quantity_total = ZERO

    matched_return_lines = 0

    for shipment_line in data["ShipmentLine"]:

        shipment_line_id = (
            shipment_line["ShipmentLineID"]
        )

        linked_returns = returns_by_shipment.get(
            shipment_line_id, []
        )

        shipped = optional_decimal(
            shipment_line["QuantityShipped"]
        )

        returned, populated, absent = sum_field(
            linked_returns,
            "QuantityReturned"
        )

        matched_return_lines += len(
            linked_returns
        )

        comparable = (

            shipped is not None

            and shipped > ZERO

            and returned >= ZERO

            and absent == 0
        )

        excess = (

            comparable

            and returned > shipped
        )

        return_excess_cases += int(excess)

        if comparable:

            return_shipped_total += shipped

            return_quantity_total += returned

        status_distribution = Counter()

        for return_line in linked_returns:

            header = return_headers.get(
                return_line["SalesReturnID"]
            )

            if header:

                status_distribution[
                    str(header["Status"])
                ] += 1

        add_report(
            "returns",

            ShipmentLineID=shipment_line_id,

            SalesOrderLineID=(
                shipment_line["SalesOrderLineID"]
            ),

            ItemID=shipment_line["ItemID"],

            Shipped_Quantity=text(shipped),

            Observed_Returned_Quantity=text(returned),

            Return_Line_Count=len(linked_returns),

            Missing_Return_Quantities=absent,

            Return_Status_Distribution="; ".join(
                f"{key}: {value}"
                for key, value in sorted(
                    status_distribution.items()
                )
            ),

            Comparable=comparable,

            Returned_Above_Shipped=excess,

            Diagnostic_Return_Rate_Pct=(
                percentage(returned, shipped)
                if comparable else ""
            ),

            Return_Status_Filter_Approved=False,

            Return_KPI_Approved=False
        )

    check(
        "Return reconciliation shipment coverage",
        len(data["ShipmentLine"]),
        len(reports["returns"])
    )

    statistics.update({

        "return_lines_linked":
            matched_return_lines,

        "return_lines_unlinked":
            len(data["SalesReturnLine"])
            - matched_return_lines,

        "returns_above_shipped":
            return_excess_cases,

        "diagnostic_return_rate":
            percentage(
                return_quantity_total,
                return_shipped_total
            )
    })

    if return_excess_cases:

        issue(
            "Review",
            "Sales returns",
            f"{return_excess_cases} shipment lines "
            "have returned quantities above shipped quantities."
        )


    # ========================================================
    # 19. CREDIT MEMO AND REFUND RECONCILIATION
    # ========================================================

    phase = "Credit and refund reconciliation"

    credit_lines = group_rows(
        "CreditMemoLine",
        "CreditMemoID"
    )

    refunds_by_credit = group_rows(
        "CustomerRefund",
        "CreditMemoID"
    )

    credits_by_invoice = group_rows(
        "CreditMemo",
        "OriginalSalesInvoiceID"
    )

    credit_subtotal_matches = 0
    credit_grand_matches = 0
    refund_above_credit = 0

    for credit in data["CreditMemo"]:

        credit_id = credit["CreditMemoID"]

        lines = credit_lines.get(
            credit_id, []
        )

        refunds = refunds_by_credit.get(
            credit_id, []
        )

        subtotal = optional_decimal(
            credit["SubTotal"]
        )

        freight = optional_decimal(
            credit["FreightCreditAmount"]
        )

        tax = optional_decimal(
            credit["TaxAmount"]
        )

        grand_total = optional_decimal(
            credit["GrandTotal"]
        )

        line_total, populated, missing_lines = (
            sum_field(lines, "LineTotal")
        )

        refund_total, refund_populated, missing_refunds = (
            sum_field(refunds, "Amount")
        )

        subtotal_comparable = (

            subtotal is not None

            and bool(lines)

            and missing_lines == 0
        )

        subtotal_match = (

            subtotal_comparable

            and subtotal == line_total
        )

        grand_comparable = all(

            value is not None

            for value in [
                subtotal,
                freight,
                tax,
                grand_total
            ]
        )

        grand_calculated = (

            subtotal + freight + tax

            if grand_comparable else None
        )

        grand_match = (

            grand_comparable

            and grand_total == grand_calculated
        )

        refund_comparable = (

            grand_total is not None

            and missing_refunds == 0

            and grand_total >= ZERO

            and refund_total >= ZERO
        )

        excess = (

            refund_comparable

            and refund_total > grand_total
        )

        credit_subtotal_matches += int(
            subtotal_match
        )

        credit_grand_matches += int(
            grand_match
        )

        refund_above_credit += int(excess)

        invoice = invoices.get(
            credit["OriginalSalesInvoiceID"]
        )

        add_report(
            "credits",

            Assessment_Type="Credit memo reconciliation",

            CreditMemoID=credit_id,

            OriginalSalesInvoiceID=(
                credit["OriginalSalesInvoiceID"]
            ),

            CreditMemoDate=credit["CreditMemoDate"],

            CreditStatus=credit["Status"],

            Credit_Line_Count=len(lines),

            Missing_Credit_Line_Amounts=missing_lines,

            Credit_Subtotal=text(subtotal),

            Sum_Credit_Line_Totals=text(line_total),

            Subtotal_Comparable=subtotal_comparable,

            Subtotal_Exact_Match=subtotal_match,

            Credit_Grand_Total=text(grand_total),

            Calculated_Credit_Grand_Total=text(
                grand_calculated
            ),

            Grand_Total_Comparable=grand_comparable,

            Grand_Total_Exact_Match=grand_match,

            Refund_Count=len(refunds),

            Observed_Refund_Total=text(refund_total),

            Missing_Refund_Amounts=missing_refunds,

            Refund_Comparable=refund_comparable,

            Refund_Above_Credit=excess,

            Original_Invoice_Matched=(
                invoice is not None
            ),

            Business_Reconciliation_Approved=False
        )

    invoice_credit_excess = 0

    for invoice_id, invoice in invoices.items():

        linked_credits = credits_by_invoice.get(
            invoice_id, []
        )

        if not linked_credits:

            continue

        credit_total, populated, absent = sum_field(
            linked_credits,
            "GrandTotal"
        )

        invoice_total = optional_decimal(
            invoice["GrandTotal"]
        )

        comparable = (

            invoice_total is not None

            and invoice_total >= ZERO

            and credit_total >= ZERO

            and absent == 0
        )

        excess = (

            comparable

            and credit_total > invoice_total
        )

        invoice_credit_excess += int(excess)

        add_report(
            "credits",

            Assessment_Type="Invoice credit exposure",

            OriginalSalesInvoiceID=invoice_id,

            Invoice_Grand_Total=text(invoice_total),

            Linked_Credit_Count=len(linked_credits),

            Observed_Credit_Total=text(credit_total),

            Missing_Credit_Amounts=absent,

            Comparable=comparable,

            Credits_Above_Invoice_Total=excess,

            Business_Reconciliation_Approved=False
        )

    check(
        "Credit memo assessment coverage",
        len(data["CreditMemo"]),
        sum(
            row["Assessment_Type"]
            == "Credit memo reconciliation"
            for row in reports["credits"]
        )
    )

    statistics.update({

        "credit_subtotal_matches":
            credit_subtotal_matches,

        "credit_grand_matches":
            credit_grand_matches,

        "refund_above_credit":
            refund_above_credit,

        "credit_above_invoice":
            invoice_credit_excess
    })

    issue(
        "Review",
        "Credit and refund accounting",
        "Credits and refunds represent different "
        "commercial and settlement stages. They must "
        "not be combined as independent revenue deductions."
    )


    # ========================================================
    # 20. SERVICE BILLING RECONCILIATION
    # ========================================================

    phase = "Service billing reconciliation"

    assess_formulas(

        report_key="services",

        assessment_name="Service billing amount",

        table="ServiceBillingLine",

        target_field="LineAmount",

        formulas={

            "BilledHours * HourlyRate":

                lambda r:
                    dec(r["BilledHours"])
                    * dec(r["HourlyRate"])
        },

        group_field="Status"
    )

    assess_formulas(

        report_key="services",

        assessment_name="Service labour cost",

        table="ServiceTimeEntry",

        target_field="ExtendedCost",

        formulas={

            "(BillableHours + NonBillableHours) * CostRateUsed":

                lambda r:
                    (
                        dec(r["BillableHours"])
                        + dec(r["NonBillableHours"])
                    )
                    * dec(r["CostRateUsed"]),

            "BillableHours * CostRateUsed":

                lambda r:
                    dec(r["BillableHours"])
                    * dec(r["CostRateUsed"])
        },

        group_field="BillingStatus"
    )

    service_time = group_rows(
        "ServiceTimeEntry",
        "ServiceEngagementID"
    )

    service_billing = group_rows(
        "ServiceBillingLine",
        "ServiceEngagementID"
    )

    billing_by_invoice_line = group_rows(
        "ServiceBillingLine",
        "SalesInvoiceLineID"
    )

    invoice_line_index = index_rows(
        "SalesInvoiceLine",
        "SalesInvoiceLineID"
    )

    for engagement in data["ServiceEngagement"]:

        engagement_id = (
            engagement["ServiceEngagementID"]
        )

        time_rows = service_time.get(
            engagement_id, []
        )

        billing_rows = service_billing.get(
            engagement_id, []
        )

        billable, _, missing_billable = sum_field(
            time_rows,
            "BillableHours"
        )

        nonbillable, _, missing_nonbillable = sum_field(
            time_rows,
            "NonBillableHours"
        )

        labour_cost, _, missing_cost = sum_field(
            time_rows,
            "ExtendedCost"
        )

        billed_hours, _, missing_billed = sum_field(
            billing_rows,
            "BilledHours"
        )

        billing_amount, _, missing_amount = sum_field(
            billing_rows,
            "LineAmount"
        )

        comparable = (

            bool(time_rows)

            and bool(billing_rows)

            and missing_cost == 0

            and missing_amount == 0
        )

        add_report(
            "services",

            Assessment="Engagement activity",

            ServiceEngagementID=engagement_id,

            CustomerID=engagement["CustomerID"],

            EngagementStatus=engagement["Status"],

            Planned_Hours=engagement["PlannedHours"],

            Time_Entry_Count=len(time_rows),

            Billing_Line_Count=len(billing_rows),

            Observed_Billable_Hours=text(billable),

            Observed_Nonbillable_Hours=text(nonbillable),

            Observed_Billed_Hours=text(billed_hours),

            Recorded_Labour_Cost=text(labour_cost),

            Observed_Billing_Amount=text(billing_amount),

            Missing_Billable_Hours=missing_billable,

            Missing_Nonbillable_Hours=missing_nonbillable,

            Missing_Cost_Amounts=missing_cost,

            Missing_Billed_Hours=missing_billed,

            Missing_Billing_Amounts=missing_amount,

            Billing_Less_Recorded_Labour_Cost=(
                text(billing_amount - labour_cost)
                if comparable else ""
            ),

            Full_Service_Profitability_Validated=False
        )

    service_invoice_matches = 0
    service_invoice_mismatches = 0

    for invoice_line_id, billing_rows in (
        billing_by_invoice_line.items()
    ):

        invoice_line = invoice_line_index.get(
            invoice_line_id
        )

        total, populated, absent = sum_field(
            billing_rows,
            "LineAmount"
        )

        invoice_amount = (

            optional_decimal(
                invoice_line["LineTotal"]
            )

            if invoice_line else None
        )

        comparable = (

            invoice_amount is not None

            and absent == 0
        )

        exact_match = (

            comparable

            and total == invoice_amount
        )

        service_invoice_matches += int(
            exact_match
        )

        service_invoice_mismatches += int(
            comparable and not exact_match
        )

        add_report(
            "services",

            Assessment="Service invoice overlap",

            SalesInvoiceLineID=invoice_line_id,

            Service_Billing_Line_Count=len(
                billing_rows
            ),

            Observed_Service_Billing_Total=text(total),

            Invoice_Line_Total=text(invoice_amount),

            Difference=(
                text(total - invoice_amount)
                if comparable else ""
            ),

            Invoice_Line_Matched=(
                invoice_line is not None
            ),

            Comparable=comparable,

            Exact_Match=exact_match,

            Additive_To_Invoice_Revenue=False
        )

    check(
        "Service engagement coverage",
        len(data["ServiceEngagement"]),
        sum(
            row["Assessment"]
            == "Engagement activity"
            for row in reports["services"]
        )
    )

    statistics.update({

        "service_invoice_matches":
            service_invoice_matches,

        "service_invoice_mismatches":
            service_invoice_mismatches
    })

    issue(
        "Review",
        "Service profitability",
        "Billing less recorded labour cost is not "
        "full service profit. Overheads, materials, "
        "status eligibility and timing require review."
    )


    # ========================================================
    # 21. SALES COMMISSION RECONCILIATION
    # ========================================================

    phase = "Sales commission reconciliation"

    assess_formulas(

        report_key="commissions",

        assessment_name="Commission accrual formula",

        table="SalesCommissionAccrual",

        target_field="CommissionAmount",

        formulas={

            "CommissionBaseAmount * CommissionRatePct / 100":

                lambda r:
                    dec(r["CommissionBaseAmount"])
                    * dec(r["CommissionRatePct"])
                    / HUNDRED,

            "CommissionBaseAmount * CommissionRatePct":

                lambda r:
                    dec(r["CommissionBaseAmount"])
                    * dec(r["CommissionRatePct"])
        },

        group_field="Status"
    )

    assess_formulas(

        report_key="commissions",

        assessment_name="Commission adjustment formula",

        table="SalesCommissionAdjustment",

        target_field="CommissionAdjustmentAmount",

        formulas={

            "BaseReduction * Rate / 100":

                lambda r:
                    dec(
                        r["CommissionBaseReductionAmount"]
                    )
                    * dec(r["CommissionRatePct"])
                    / HUNDRED,

            "-BaseReduction * Rate / 100":

                lambda r:
                    -dec(
                        r["CommissionBaseReductionAmount"]
                    )
                    * dec(r["CommissionRatePct"])
                    / HUNDRED,

            "BaseReduction * Rate":

                lambda r:
                    dec(
                        r["CommissionBaseReductionAmount"]
                    )
                    * dec(r["CommissionRatePct"]),

            "-BaseReduction * Rate":

                lambda r:
                    -dec(
                        r["CommissionBaseReductionAmount"]
                    )
                    * dec(r["CommissionRatePct"])
        },

        group_field="Status"
    )

    assess_formulas(

        report_key="commissions",

        assessment_name="Commission payment formula",

        table="SalesCommissionPayment",

        target_field="NetPaymentAmount",

        formulas={

            "GrossAccrualAmount + AdjustmentAmount":

                lambda r:
                    dec(r["GrossAccrualAmount"])
                    + dec(r["AdjustmentAmount"]),

            "GrossAccrualAmount - AdjustmentAmount":

                lambda r:
                    dec(r["GrossAccrualAmount"])
                    - dec(r["AdjustmentAmount"])
        },

        group_field="Status"
    )

    commission_payment_lines = group_rows(
        "SalesCommissionPaymentLine",
        "SalesCommissionPaymentID"
    )

    payment_matches = 0
    payment_mismatches = 0
    payment_excluded = 0

    for payment in data["SalesCommissionPayment"]:

        payment_id = (
            payment["SalesCommissionPaymentID"]
        )

        lines = commission_payment_lines.get(
            payment_id, []
        )

        total, populated, absent = sum_field(
            lines,
            "Amount"
        )

        net_payment = optional_decimal(
            payment["NetPaymentAmount"]
        )

        comparable = (

            net_payment is not None

            and bool(lines)

            and absent == 0
        )

        difference = (

            net_payment - total

            if comparable else None
        )

        exact_match = (

            comparable

            and difference == ZERO
        )

        if not comparable:

            payment_excluded += 1

        elif exact_match:

            payment_matches += 1

        else:

            payment_mismatches += 1

        add_report(
            "commissions",

            Assessment="Payment line reconciliation",

            SalesCommissionPaymentID=payment_id,

            PaymentDate=payment["PaymentDate"],

            PaymentStatus=payment["Status"],

            Gross_Accrual_Amount=(
                payment["GrossAccrualAmount"]
            ),

            Adjustment_Amount=payment["AdjustmentAmount"],

            Net_Payment_Amount=text(net_payment),

            Payment_Line_Count=len(lines),

            Payment_Line_Total=text(total),

            Missing_Line_Amounts=absent,

            Difference=text(difference),

            Comparable=comparable,

            Exact_Match=exact_match,

            Business_Reconciliation_Approved=False
        )

    check(
        "Commission payment reconciliation coverage",
        len(data["SalesCommissionPayment"]),
        payment_matches
        + payment_mismatches
        + payment_excluded
    )

    statistics.update({

        "commission_payment_matches":
            payment_matches,

        "commission_payment_mismatches":
            payment_mismatches,

        "commission_payment_excluded":
            payment_excluded
    })


    # ========================================================
    # 22. PRICE LIST CURRENCY ASSESSMENT
    # ========================================================

    phase = "Currency reference assessment"

    currencies = Counter(

        "<NULL>"
        if missing(row["CurrencyCode"])
        else str(row["CurrencyCode"])

        for row in data["PriceList"]
    )

    for currency, count in sorted(
        currencies.items()
    ):

        add_report(
            "financial",

            Assessment_Type="Price list currency reference",

            Source_Table="PriceList",

            CurrencyCode=currency,

            Record_Count=count,

            Enterprise_Reporting_Currency_Confirmed=False
        )

    check(
        "Price list currency profile coverage",
        len(data["PriceList"]),
        sum(currencies.values())
    )

    statistics["price_list_currencies"] = dict(
        currencies
    )


    # ========================================================
    # 23. SALES AND FINANCIAL INTEGRATION
    # ========================================================

    phase = "Sales and financial integration"

    annual_sources = [

        (
            "SalesOrder",
            "OrderDate",
            "OrderTotal"
        ),

        (
            "SalesInvoice",
            "InvoiceDate",
            "SubTotal"
        ),

        (
            "SalesInvoice",
            "InvoiceDate",
            "GrandTotal"
        ),

        (
            "SalesInvoice",
            "InvoiceDate",
            "FreightAmount"
        ),

        (
            "SalesInvoice",
            "InvoiceDate",
            "TaxAmount"
        ),

        (
            "CreditMemo",
            "CreditMemoDate",
            "SubTotal"
        ),

        (
            "CreditMemo",
            "CreditMemoDate",
            "GrandTotal"
        ),

        (
            "CustomerRefund",
            "RefundDate",
            "Amount"
        ),

        (
            "ServiceBillingLine",
            "BillingPeriodEndDate",
            "LineAmount"
        ),

        (
            "SalesCommissionAccrual",
            "AccrualDate",
            "CommissionAmount"
        ),

        (
            "SalesCommissionAdjustment",
            "AdjustmentDate",
            "CommissionAdjustmentAmount"
        ),

        (
            "SalesCommissionPayment",
            "PaymentDate",
            "NetPaymentAmount"
        )
    ]

    for table, date_field, amount_field in annual_sources:

        totals = defaultdict(
            lambda: ZERO
        )

        counts = Counter()

        excluded = 0

        for row in data[table]:

            if (

                missing(row[date_field])

                or missing(row[amount_field])
            ):

                excluded += 1
                continue

            year = parse_date(
                row[date_field]
            ).year

            totals[year] += dec(
                row[amount_field]
            )

            counts[year] += 1

        check(
            f"Annual source coverage: {table}.{amount_field}",
            len(data[table]),
            sum(counts.values()) + excluded
        )

        for year in sorted(totals):

            add_report(
                "financial",

                Assessment_Type="Commercial annual diagnostic",

                Source_Table=table,

                Source_Field=amount_field,

                Reporting_Date_Field=date_field,

                Calendar_Year=year,

                Record_Count=counts[year],

                Exact_Amount=text(totals[year]),

                Excluded_Records_All_Years=excluded,

                Status_Filter_Applied=False,

                Comparable_To_Recognised_Revenue=False,

                Business_Reconciliation_Approved=False
            )

    ledger_totals = defaultdict(
        lambda: {
            "debit": ZERO,
            "credit": ZERO,
            "records": 0
        }
    )

    ledger_documents = defaultdict(
        lambda: {
            "records": 0,
            "debit": ZERO,
            "credit": ZERO
        }
    )

    for row in connection.execute("""
        SELECT
            FiscalYear,
            SourceDocumentType,
            SourceDocumentID,
            Debit,
            Credit
        FROM GLEntry
    """):

        year = row["FiscalYear"]

        document_type = row["SourceDocumentType"]

        document_id = row["SourceDocumentID"]

        debit = dec(row["Debit"])

        credit = dec(row["Credit"])

        group = ledger_totals[
            (year, document_type)
        ]

        group["records"] += 1
        group["debit"] += debit
        group["credit"] += credit

        document = ledger_documents[
            (document_type, document_id)
        ]

        document["records"] += 1
        document["debit"] += debit
        document["credit"] += credit

    check(
        "General ledger debit preserved",
        EXPECTED_LEDGER_TOTAL,
        sum(
            row["debit"]
            for row in ledger_totals.values()
        )
    )

    check(
        "General ledger credit preserved",
        EXPECTED_LEDGER_TOTAL,
        sum(
            row["credit"]
            for row in ledger_totals.values()
        )
    )

    check(
        "General ledger record coverage",
        815921,
        sum(
            row["records"]
            for row in ledger_totals.values()
        )
    )

    for (year, document_type), totals in (
        ledger_totals.items()
    ):

        add_report(
            "financial",

            Assessment_Type="Ledger document activity",

            Fiscal_Year=year,

            Source_Document_Type=document_type,

            Ledger_Record_Count=totals["records"],

            Exact_Debit=text(totals["debit"]),

            Exact_Credit=text(totals["credit"]),

            Exact_Net_Debit=text(
                totals["debit"]
                - totals["credit"]
            ),

            Recognised_Revenue_Approved=False
        )

    for table, key in [

        ("SalesInvoice", "SalesInvoiceID"),

        ("CreditMemo", "CreditMemoID"),

        ("CustomerRefund", "CustomerRefundID"),

        (
            "SalesCommissionAccrual",
            "SalesCommissionAccrualID"
        ),

        (
            "SalesCommissionAdjustment",
            "SalesCommissionAdjustmentID"
        ),

        (
            "SalesCommissionPayment",
            "SalesCommissionPaymentID"
        )
    ]:

        source_ids = set(
            index_rows(table, key)
        )

        documents = {

            document_id: values

            for (
                document_type,
                document_id
            ), values in ledger_documents.items()

            if document_type == table
        }

        matched = source_ids & set(documents)

        unmatched_ledger = set(documents) - source_ids

        unmatched_source = source_ids - set(documents)

        add_report(
            "financial",

            Assessment_Type="Ledger source identifier coverage",

            Source_Table=table,

            Source_Field=key,

            Source_Document_Count=len(source_ids),

            Ledger_Document_Count=len(documents),

            Matched_Document_Count=len(matched),

            Source_Documents_Without_Ledger_Link=len(
                unmatched_source
            ),

            Ledger_Documents_Without_Source_Link=len(
                unmatched_ledger
            ),

            Exact_Document_Type_Filter=table,

            Business_Reconciliation_Approved=False
        )

    for row in connection.execute("""
        SELECT
            FiscalYear,
            ObservedReportingPeriods,
            GrossRevenueMinor,
            RevenueDeductionsMinor,
            NetRevenueMinor,
            ProfitBeforeTaxMinor,
            ReportingCurrency,
            ReportingStatus
        FROM vw_fin_annual_income_statement
        ORDER BY FiscalYear
    """):

        add_report(
            "financial",

            Assessment_Type="Financial income statement reference",

            Fiscal_Year=row["FiscalYear"],

            Observed_Reporting_Periods=(
                row["ObservedReportingPeriods"]
            ),

            Financial_Gross_Revenue=text(
                dec(row["GrossRevenueMinor"])
                / HUNDRED
            ),

            Financial_Revenue_Deductions=text(
                dec(row["RevenueDeductionsMinor"])
                / HUNDRED
            ),

            Financial_Net_Revenue=text(
                dec(row["NetRevenueMinor"])
                / HUNDRED
            ),

            Financial_Profit_Before_Tax=text(
                dec(row["ProfitBeforeTaxMinor"])
                / HUNDRED
            ),

            Reporting_Currency=row["ReportingCurrency"],

            Reporting_Status=row["ReportingStatus"],

            Business_Reconciliation_Approved=False
        )

    issue(
        "Review",
        "Financial integration",
        "Commercial totals and ledger references are "
        "separate diagnostic measures. Account-level "
        "posting semantics must be reconciled before "
        "commercial values are labelled recognised revenue."
    )


    # ========================================================
    # 24. SALES KPI DEFINITION REGISTER
    # ========================================================

    phase = "Sales KPI definition register"

    kpi_definitions = [

        (
            "SAL01",
            "Total sales order value",
            "SalesOrder.OrderTotal",
            "SUM eligible OrderTotal",
            "SalesOrderID",
            "OrderDate",
            "Provisional candidate",
            "Approve eligible statuses and reconcile "
            "header-line amounts."
        ),

        (
            "SAL02",
            "Total sales orders",
            "SalesOrder.SalesOrderID",
            "COUNT DISTINCT eligible SalesOrderID",
            "SalesOrderID",
            "OrderDate",
            "Provisional candidate",
            "Define eligible order statuses."
        ),

        (
            "SAL03",
            "Average order value",
            "SalesOrder.OrderTotal; SalesOrderID",
            "Eligible order value / eligible order count",
            "SalesOrderID",
            "OrderDate",
            "Provisional candidate",
            "Use identical eligibility filters "
            "for numerator and denominator."
        ),

        (
            "SAL04",
            "Sales growth rate",
            "SalesOrder.OrderTotal",
            "(Current comparable value - prior comparable "
            "value) / prior comparable value * 100",
            "Reporting period",
            "OrderDate",
            "Provisional candidate",
            "Confirm complete comparable periods "
            "and nonzero prior value."
        ),

        (
            "SAL05",
            "Active customers",
            "SalesOrder.CustomerID; Customer.CustomerID",
            "COUNT DISTINCT customers with eligible orders",
            "CustomerID and reporting period",
            "OrderDate",
            "Provisional candidate",
            "Distinguish transaction activity from "
            "Customer.IsActive."
        ),

        (
            "SAL06",
            "Repeat purchase rate",
            "SalesOrder.CustomerID; SalesOrderID",
            "Customers with at least two eligible orders "
            "/ customers with eligible orders * 100",
            "CustomerID and reporting period",
            "OrderDate",
            "Provisional candidate",
            "Confirm reporting window and eligible orders."
        ),

        (
            "SAL07",
            "Customer retention rate",
            "SalesOrder.CustomerID; OrderDate",
            "Customers observed in both comparable periods "
            "/ prior-period customers * 100",
            "Customer cohort",
            "OrderDate",
            "Provisional candidate",
            "Confirm period completeness and "
            "customer eligibility."
        ),

        (
            "SAL08",
            "Revenue concentration",
            "SalesInvoice.CustomerID; SubTotal; "
            "CreditMemo.OriginalSalesInvoiceID; "
            "CreditMemo.SubTotal",
            "Customer eligible net revenue "
            "/ total eligible net revenue * 100",
            "CustomerID and reporting period",
            "InvoiceDate and credit reporting date",
            "Deferred definition",
            "Recognised revenue and credit allocation "
            "must be reconciled."
        ),

        (
            "SAL09",
            "Sales return rate",
            "ShipmentLine.QuantityShipped; "
            "SalesReturnLine.QuantityReturned",
            "Eligible returned quantity "
            "/ corresponding eligible shipped quantity * 100",
            "Shipment line or compatible item group",
            "Shipment cohort and return cutoff",
            "Provisional candidate",
            "Confirm units, return statuses and "
            "observation cutoff."
        ),

        (
            "SAL10",
            "Discount rate",
            "SalesOrderLine.BaseListPrice; "
            "UnitPrice; Discount; Quantity; LineTotal",
            "Validated discount amount "
            "/ validated pre-discount value * 100",
            "SalesOrderLineID",
            "Parent OrderDate",
            "Deferred definition",
            "Select empirically supported discount "
            "formula by pricing method."
        ),

        (
            "SAL11",
            "Order fulfilment rate",
            "SalesOrderLine.Quantity; "
            "ShipmentLine.QuantityShipped",
            "Eligible capped shipped quantity "
            "/ eligible ordered quantity * 100",
            "Order line or compatible item group",
            "Order cohort and shipment cutoff",
            "Provisional candidate",
            "Approve status eligibility, units, "
            "partial shipments and service treatment."
        ),

        (
            "SAL12",
            "Service billing revenue",
            "ServiceBillingLine.LineAmount; "
            "SalesInvoiceLineID",
            "SUM eligible service billing LineAmount",
            "ServiceBillingLineID",
            "BillingPeriodEndDate",
            "Provisional candidate",
            "Confirm billing statuses and avoid "
            "double counting invoice revenue."
        )
    ]

    for (
        kpi_id,
        name,
        fields,
        formula,
        grain,
        reporting_date,
        readiness,
        review
    ) in kpi_definitions:

        add_report(
            "kpis",

            KPI_ID=kpi_id,

            KPI_Name=name,

            Proposed_Source_Fields=fields,

            Proposed_Formula=formula,

            Proposed_Analytical_Grain=grain,

            Proposed_Reporting_Date=reporting_date,

            Definition_Readiness=readiness,

            Required_Review=review,

            Zero_Denominator_Policy=(
                "Return NULL or not applicable"
            ),

            Missing_Value_Policy=(
                "Preserve missing values; "
                "report exclusions explicitly"
            ),

            Financial_Precision_Policy=(
                "Exact Decimal; integer scaling only "
                "after compatibility validation"
            ),

            Business_Formula_Approved=False,

            Analytical_Join_Approved=False,

            KPI_Validated=False,

            KPI_Certified=False,

            SQL_View_Created=False
        )

    check(
        "Sales KPI definition coverage",
        12,
        len(reports["kpis"])
    )

    check(
        "Unique sales KPI identifiers",
        12,
        len({
            row["KPI_ID"]
            for row in reports["kpis"]
        })
    )


    # ========================================================
    # 25. OUTSTANDING BUSINESS REVIEW REQUIREMENTS
    # ========================================================

    phase = "Business review requirements"

    outstanding_reviews = [

        (
            "Transaction eligibility",
            "Approve eligible order, invoice, shipment, "
            "return and service statuses."
        ),

        (
            "Commercial currency",
            "Price list currency does not establish "
            "enterprise reporting currency."
        ),

        (
            "Header and line aggregation",
            "Never add header totals to their "
            "corresponding line totals."
        ),

        (
            "Discount rounding",
            "ROUND_HALF_UP is a tested candidate "
            "rather than an approved business policy."
        ),

        (
            "Customer concentration",
            "Order concentration, invoice concentration "
            "and recognised revenue concentration differ."
        ),

        (
            "Reporting periods",
            "Observed calendar months do not independently "
            "establish complete reporting periods."
        ),

        (
            "Shipment timing",
            "Use explicit shipment observation cutoffs "
            "when comparing order cohorts."
        ),

        (
            "Returns timing",
            "Returns may occur in periods after "
            "the original shipment."
        ),

        (
            "Quantity units",
            "Do not combine product quantities and "
            "service quantities without compatible units."
        ),

        (
            "Commission accounting",
            "Accruals, adjustments and cash payments "
            "must remain separate analytical measures."
        ),

        (
            "Commission allocations",
            "Polymorphic SourceDocumentType, "
            "SourceDocumentID and SourceLineID require "
            "additional source-level allocation testing."
        ),

        (
            "Service billing dates",
            "BillingPeriodEndDate is a proposed reporting "
            "date, not an approved recognition date."
        ),

        (
            "Sales and finance integration",
            "Account-level revenue reconciliation "
            "remains outstanding."
        ),

        (
            "Promotion effectiveness",
            "Observed pricing and promotion associations "
            "do not establish causal promotional effects."
        ),

        (
            "Profitability decline",
            "The cause of the observed 2026 financial "
            "profitability decline remains unestablished."
        )
    ]

    for area, message in outstanding_reviews:

        issue(
            "Review",
            area,
            message
        )


    # ========================================================
    # 26. FINAL TECHNICAL VALIDATION
    # ========================================================

    phase = "Final technical controls"

    check(
        "Sales tables assessed",
        EXPECTED_SALES_TABLES,
        len(data)
    )

    check(
        "Sales records preserved",
        EXPECTED_SALES_RECORDS,
        sum(
            len(rows)
            for rows in data.values()
        )
    )

    check(
        "Sales attributes preserved",
        EXPECTED_SALES_COLUMNS,
        sum(
            len(columns)
            for columns in schemas.values()
        )
    )

    check(
        "Sales order reconciliation coverage",
        len(data["SalesOrder"]),
        len(reports["orders"])
    )

    check(
        "Sales invoice reconciliation coverage",
        len(data["SalesInvoice"]),
        len(reports["invoices"])
    )

    check(
        "Customer activity coverage",
        len(data["Customer"]),
        len(reports["customers"])
    )

    check(
        "Order line fulfilment coverage",
        len(data["SalesOrderLine"]),
        len(reports["fulfilment"])
    )

    check(
        "Shipment line return coverage",
        len(data["ShipmentLine"]),
        len(reports["returns"])
    )

    check(
        "Sales KPIs certified",
        0,
        sum(
            row["KPI_Certified"]
            for row in reports["kpis"]
        )
    )

    check(
        "Database records modified",
        0,
        connection.total_changes
    )

    execution_completed = True

    log(
        "Sales metric definition assessment completed."
    )


# ============================================================
# 27. ERROR HANDLING
# ============================================================

except BaseException as error:

    execution_completed = False

    issue(
        "Critical",
        "Execution",
        f"{type(error).__name__}: {error}"
    )

    log(traceback.format_exc())


# ============================================================
# 28. DATABASE PROTECTION
# ============================================================

finally:

    phase = "Final database protection"

    if connection is not None:

        try:

            connection.rollback()

            connection.close()

            log(
                "Read-only database connection closed."
            )

        except Exception as error:

            execution_completed = False

            issue(
                "Critical",
                "Database closure",
                str(error)
            )

    try:

        if DATABASE.is_file():

            database_hash_after = sha256_file(
                DATABASE
            )

        check(
            "Production database checksum unchanged",
            True,
            (
                database_hash_before is not None

                and database_hash_before
                    == database_hash_after
                    == EXPECTED_DATABASE_HASH
            ),
            fatal=False
        )

        check(
            "Final database sidecars absent",
            [],
            sidecars(),
            fatal=False
        )

    except Exception as error:

        execution_completed = False

        issue(
            "Critical",
            "Database protection",
            str(error)
        )


# ============================================================
# 29. GENERATE VALIDATION FILES 161-175
# ============================================================

phase = "Validation report generation"

REPORT_FIELDS = {

    "mapping": [
        "Run_ID",
        "Table_Name",
        "Source_Field",
        "Proposed_Measure"
    ],

    "orders": [
        "Run_ID",
        "SalesOrderID",
        "Header_Order_Total",
        "Sum_Of_Line_Totals",
        "Exact_Match"
    ],

    "invoices": [
        "Run_ID",
        "SalesInvoiceID",
        "Header_Subtotal",
        "Header_Grand_Total"
    ],

    "discounts": [
        "Run_ID",
        "Assessment",
        "Table_Name",
        "Candidate_Formula"
    ],

    "customers": [
        "Run_ID",
        "CustomerID",
        "Observed_Order_Count"
    ],

    "retention": [
        "Run_ID",
        "Calendar_Year",
        "Observed_Purchasing_Customers"
    ],

    "fulfilment": [
        "Run_ID",
        "SalesOrderLineID",
        "Fulfilment_Classification"
    ],

    "returns": [
        "Run_ID",
        "ShipmentLineID",
        "Observed_Returned_Quantity"
    ],

    "credits": [
        "Run_ID",
        "Assessment_Type",
        "CreditMemoID"
    ],

    "services": [
        "Run_ID",
        "Assessment",
        "ServiceEngagementID"
    ],

    "commissions": [
        "Run_ID",
        "Assessment",
        "SalesCommissionPaymentID"
    ],

    "financial": [
        "Run_ID",
        "Assessment_Type",
        "Source_Table"
    ],

    "kpis": [
        "Run_ID",
        "KPI_ID",
        "KPI_Name",
        "Definition_Readiness"
    ],

    "controls": [
        "Run_ID",
        "Phase",
        "Validation_Control",
        "Expected_Result",
        "Actual_Result",
        "Passed"
    ],

    "exceptions": [
        "Run_ID",
        "Phase",
        "Priority",
        "Area",
        "Issue"
    ]
}

try:

    for key, fields in REPORT_FIELDS.items():

        write_report(key, fields)

    reports_generated = all(

        OUTPUTS[key].is_file()

        for key in REPORT_FIELDS
    )

except BaseException as error:

    reports_generated = False

    issue(
        "Critical",
        "Report generation",
        str(error)
    )

    log(traceback.format_exc())


# ============================================================
# 30. FINAL ASSESSMENT STATUS
# ============================================================

database_unchanged = (

    database_hash_before is not None

    and database_hash_before
        == database_hash_after
        == EXPECTED_DATABASE_HASH
)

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

success_rate = (

    passed_controls
    / len(reports["controls"])
    * 100

    if reports["controls"] else 0
)

assessment_passed = (

    execution_completed

    and reports_generated

    and database_unchanged

    and failed_controls == 0

    and critical_exceptions == 0

    and len(reports["kpis"]) == 12
)

provisional_kpis = sum(

    row["Definition_Readiness"]
    == "Provisional candidate"

    for row in reports["kpis"]
)

deferred_kpis = sum(

    row["Definition_Readiness"]
    == "Deferred definition"

    for row in reports["kpis"]
)

elapsed = (

    datetime.now() - START_TIME

).total_seconds()


# ============================================================
# 31. FINAL EXECUTIVE SUMMARY
# ============================================================

summary = [

    "=" * 70,

    "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",

    "SALES METRIC DEFINITIONS AND FORMULA ASSESSMENT",

    "STAGE 4.7.3.2",

    "=" * 70,

    f"Run ID: {RUN_ID}",

    "",

    "DATABASE PROTECTION",

    "-" * 70,

    f"Database checksum before: {database_hash_before}",

    f"Database checksum after: {database_hash_after}",

    f"Production database unchanged: {database_unchanged}",

    "",

    "SOURCE COVERAGE",

    "-" * 70,

    f"Sales tables assessed: {len(data)}",

    f"Sales records assessed: "
    f"{sum(len(rows) for rows in data.values()):,}",

    f"Sales attributes assessed: "
    f"{sum(len(columns) for columns in schemas.values())}",

    f"Sales measure mappings: "
    f"{statistics.get('measure_mappings', 0)}",

    f"Commercial relationships assessed: "
    f"{len(relationship_results)}",

    "",

    "SALES ORDER RECONCILIATION",

    "-" * 70,

    f"Orders assessed: {len(reports['orders']):,}",

    f"Exact header-line matches: "
    f"{statistics.get('order_exact_matches', 0):,}",

    f"Header-line mismatches: "
    f"{statistics.get('order_mismatches', 0):,}",

    f"Noncomparable orders: "
    f"{statistics.get('order_not_comparable', 0):,}",

    "",

    "SALES INVOICE RECONCILIATION",

    "-" * 70,

    f"Invoices assessed: {len(reports['invoices']):,}",

    f"Invoice subtotal exact matches: "
    f"{statistics.get('invoice_subtotal_matches', 0):,}",

    f"Invoice subtotal mismatches: "
    f"{statistics.get('invoice_subtotal_mismatches', 0):,}",

    f"Invoice subtotal exclusions: "
    f"{statistics.get('invoice_subtotal_excluded', 0):,}",

    f"Invoice grand total exact matches: "
    f"{statistics.get('invoice_grand_matches', 0):,}",

    f"Invoice grand total mismatches: "
    f"{statistics.get('invoice_grand_mismatches', 0):,}",

    f"Invoice grand total exclusions: "
    f"{statistics.get('invoice_grand_excluded', 0):,}",

    "",

    "DISCOUNT FORMULA ASSESSMENT",

    "-" * 70,

    f"Discount formula assessment records: "
    f"{len(reports['discounts'])}",

    "Approved discount formulas: 0"
]


# ============================================================
# 32. INCLUDE BEST OBSERVED FORMULA CANDIDATES
# ============================================================

for assessment_name, results in formula_results.items():

    overall = [

        row

        for row in results

        if row["Record_Group"] == "ALL RECORDS"

        and row["Tested_Records"] > 0
    ]

    if not overall:

        continue

    def formula_score(row):

        informative = (
            row["Informative_Records_Tested"]
        )

        if informative:

            return (

                Decimal(
                    row["Informative_Records_Matched"]
                )
                / Decimal(informative)
            )

        return (

            Decimal(row["Rounded_Matches"])

            / Decimal(row["Tested_Records"])
        )

    best_score = max(
        formula_score(row)
        for row in overall
    )

    best_candidates = [

        row

        for row in overall

        if formula_score(row) == best_score
    ]

    summary.extend([

        "",

        f"Assessment: {assessment_name}",

        f"Highest-scoring formula candidates: "
        f"{len(best_candidates)}"
    ])

    for candidate in best_candidates:

        summary.append(

            f"  {candidate['Candidate_Formula']}: "

            f"{candidate['Rounded_Matches']:,}/"

            f"{candidate['Tested_Records']:,} "

            "rounded matches; "

            f"informative matches "

            f"{candidate['Informative_Records_Matched']:,}/"

            f"{candidate['Informative_Records_Tested']:,}; "

            f"excluded {candidate['Excluded_Records']:,}"
        )

    summary.append(
        "  Interpretation: diagnostic candidate only."
    )


# ============================================================
# 33. REMAINING SUMMARY SECTIONS
# ============================================================

summary.extend([

    "",

    "CUSTOMER ACTIVITY",

    "-" * 70,

    f"Customer master records: "
    f"{statistics.get('customer_count', 0):,}",

    f"Customers with observed orders: "
    f"{statistics.get('customers_with_orders', 0):,}",

    f"Customers without observed orders: "
    f"{statistics.get('customers_without_orders', 0):,}",

    f"Customers with multiple observed orders: "
    f"{statistics.get('repeat_customers', 0):,}",

    f"Customer retention years assessed: "
    f"{statistics.get('retention_years', 0)}",

    "Customer KPI status filters approved: False",

    "",

    "CUSTOMER RETENTION DIAGNOSTICS",

    "-" * 70
])

for row in reports["retention"]:

    summary.append(

        f"{row['Calendar_Year']}: "

        f"{row['Observed_Months']} observed months; "

        f"{row['Observed_Purchasing_Customers']} customers; "

        f"repeat rate "

        f"{row['Observed_Repeat_Rate_Pct'] or 'N/A'}%; "

        f"retention "

        f"{row['Diagnostic_Retention_Rate_Pct'] or 'N/A'}%"
    )

summary.extend([

    "",

    "ORDER FULFILMENT",

    "-" * 70,

    f"Order lines assessed: "
    f"{len(reports['fulfilment']):,}"
])

for category, count in sorted(

    statistics.get(
        "fulfilment_counts", {}
    ).items()
):

    summary.append(
        f"{category}: {count:,}"
    )

summary.extend([

    f"Diagnostic ordered quantity: "
    f"{statistics.get('ordered_quantity', '')}",

    f"Diagnostic shipped quantity: "
    f"{statistics.get('shipped_quantity', '')}",

    f"Diagnostic capped fulfilment percentage: "
    f"{statistics.get('capped_fulfilment_pct', '')}",

    "Enterprise quantity aggregation approved: False",

    "",

    "SALES RETURNS",

    "-" * 70,

    f"Shipment lines assessed: "
    f"{len(reports['returns']):,}",

    f"Return lines linked to shipments: "
    f"{statistics.get('return_lines_linked', 0):,}",

    f"Return lines without matched shipments: "
    f"{statistics.get('return_lines_unlinked', 0):,}",

    f"Returned quantities above shipped quantities: "
    f"{statistics.get('returns_above_shipped', 0):,}",

    f"Diagnostic return rate percentage: "
    f"{statistics.get('diagnostic_return_rate', '')}",

    "",

    "CREDIT MEMOS AND REFUNDS",

    "-" * 70,

    f"Credit subtotal exact matches: "
    f"{statistics.get('credit_subtotal_matches', 0):,}",

    f"Credit grand total exact matches: "
    f"{statistics.get('credit_grand_matches', 0):,}",

    f"Refund amounts above linked credit totals: "
    f"{statistics.get('refund_above_credit', 0):,}",

    f"Credit totals above original invoice totals: "
    f"{statistics.get('credit_above_invoice', 0):,}",

    "",

    "SERVICE BILLING",

    "-" * 70,

    f"Service invoice amount matches: "
    f"{statistics.get('service_invoice_matches', 0):,}",

    f"Service invoice amount mismatches: "
    f"{statistics.get('service_invoice_mismatches', 0):,}",

    "Full service profitability validated: False",

    "",

    "SALES COMMISSIONS",

    "-" * 70,

    f"Commission payment exact matches: "
    f"{statistics.get('commission_payment_matches', 0):,}",

    f"Commission payment mismatches: "
    f"{statistics.get('commission_payment_mismatches', 0):,}",

    f"Commission payment exclusions: "
    f"{statistics.get('commission_payment_excluded', 0):,}",

    "",

    "CURRENCY AND FINANCIAL INTEGRATION",

    "-" * 70,

    f"Observed price list currency distribution: "
    f"{statistics.get('price_list_currencies', {})}",

    f"Financial integration assessment records: "
    f"{len(reports['financial']):,}",

    "Enterprise reporting currency confirmed: False",

    "Sales-to-finance business reconciliation approved: False",

    "",

    "SALES KPI DEFINITION STATUS",

    "-" * 70,

    f"Sales KPI definitions assessed: "
    f"{len(reports['kpis'])}",

    f"Provisional KPI candidates: {provisional_kpis}",

    f"Deferred KPI definitions: {deferred_kpis}",

    "Business formulas approved: 0",

    "Analytical joins approved: 0",

    "Sales KPIs validated: 0",

    "Sales KPIs certified: 0",

    "Sales analytical views created: 0",

    "",

    "=" * 70,

    "FINAL SALES METRIC ASSESSMENT STATUS",

    "=" * 70,

    f"Validation controls assessed: "
    f"{len(reports['controls'])}",

    f"Validation controls passed: {passed_controls}",

    f"Validation controls failed: {failed_controls}",

    f"Validation success rate: {success_rate:.2f}%",

    f"Critical exceptions: {critical_exceptions}",

    f"Review exceptions: {review_exceptions}",

    f"Production database unchanged: {database_unchanged}",

    f"Validation execution completed: {execution_completed}",

    f"Validation reports generated: {reports_generated}",

    f"Sales metric definition assessment passed: "
    f"{assessment_passed}",

    f"Ready for sales SQL preimplementation assessment: "
    f"{assessment_passed}",

    "Business metric approval completed: False",

    "Assessment scope: Technical formula testing "
    "and provisional metric definitions",

    f"Execution time in seconds: {elapsed:.2f}",

    f"Completion date: {datetime.now():%Y-%m-%d %H:%M:%S}"
])

summary_text = "\n".join(summary)


# ============================================================
# 34. PUBLISH FINAL RESULTS
# ============================================================

try:

    write_report(
        "exceptions",
        REPORT_FIELDS["exceptions"]
    )

    write_text(
        OUTPUTS["summary"],
        summary_text
    )

    print(
        "\n" + summary_text,
        flush=True
    )

    log(
        f"Summary saved: {OUTPUTS['summary'].name}"
    )

    log(
        "Sales metric definition assessment passed: "
        f"{assessment_passed}"
    )

    log("=" * 70)

except BaseException as error:

    assessment_passed = False

    print(
        f"Final output publication failed: {error}",
        flush=True
    )


# ============================================================
# 35. EXECUTION EXIT STATUS
# ============================================================

if not assessment_passed:

    raise SystemExit(1)

raise SystemExit(0)