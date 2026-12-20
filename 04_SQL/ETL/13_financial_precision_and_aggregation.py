"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
============================================================
Stage 4.7.2.4
Financial Precision and Aggregation Validation

Script:
    13_financial_precision_and_aggregation.py

Version:
    1.0

Objectives:
    1. Validate exact monetary calculations.
    2. Reconcile monthly, quarterly and annual reporting.
    3. Independently validate financial ratios.
    4. Assess floating-point and rounding risks.
    5. Assess Excel and Power BI numeric compatibility.
    6. Establish financial calculation standards.

Database access:
    READ ONLY

Certification scope:
    Technical financial precision and aggregation validation.

Financial reporting currency and accounting definitions
remain subject to business review.
============================================================
"""

import csv
import hashlib
import math
import os
import re
import sqlite3
import traceback

from collections import defaultdict
from datetime import datetime
from decimal import (
    Decimal,
    ROUND_HALF_UP,
    ROUND_HALF_EVEN,
    getcontext
)
from pathlib import Path


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

getcontext().prec = 100

ROOT = Path(
    r"D:\Academic\Project"
    r"\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"

DATABASE = (
    SQL_ROOT
    / "Database"
    / "enterprise_business_health.db"
)

VALIDATION = SQL_ROOT / "Validation"

PROMOTION_SUMMARY = (
    VALIDATION
    / "116_financial_promotion_summary.txt"
)

DOCUMENTATION = ROOT / "09_Documentation"

VALIDATION.mkdir(
    parents=True,
    exist_ok=True
)

DOCUMENTATION.mkdir(
    parents=True,
    exist_ok=True
)

EXPECTED_DATABASE_HASH = (
    "794BCDD9B343EC053C5C9E93867D4696189"
    "E071962FD3255E2AAF14FEB3C53B0"
)

EXPECTED_LEDGER_RECORDS = 815921

EXPECTED_DEBIT = Decimal("731949908.31")
EXPECTED_CREDIT = Decimal("731949908.31")

EXPECTED_MONTHS = 38
EXPECTED_YEARS = 4

EXPECTED_VIEWS = {
    "vw_fin_account_mapping",
    "vw_fin_journal_classification",
    "vw_fin_general_ledger",
    "vw_fin_account_activity",
    "vw_fin_monthly_trial_balance",
    "vw_fin_monthly_income_statement",
    "vw_fin_annual_income_statement",
    "vw_fin_cost_centre_expenses"
}

MONEY_FIELDS = [
    "GrossRevenueMinor",
    "RevenueDeductionsMinor",
    "NetRevenueMinor",
    "COGSMinor",
    "GrossProfitMinor",
    "OperatingExpensesMinor",
    "OperatingProfitMinor",
    "OtherIncomeMinor",
    "OtherGainsLossesMinor",
    "OtherExpensesMinor",
    "ProfitBeforeTaxMinor"
]

BASE_MONEY_FIELDS = [
    "GrossRevenueMinor",
    "RevenueDeductionsMinor",
    "COGSMinor",
    "OperatingExpensesMinor",
    "OtherIncomeMinor",
    "OtherGainsLossesMinor",
    "OtherExpensesMinor"
]

RATIO_FIELDS = {
    "GrossProfitMarginPct": "GrossProfitMinor",
    "OperatingProfitMarginPct": "OperatingProfitMinor"
}

MINOR_SCALE = 100

SIGNED_INT64_MAX = 2**63 - 1

SIGNED_INT64_MIN = -(2**63)

IEEE754_EXACT_INTEGER_LIMIT = 2**53

EXCEL_CONSERVATIVE_INTEGER_LIMIT = (
    10**15 - 1
)

POWERBI_FIXED_DECIMAL_MAX = Decimal(
    "922337203685477.5807"
)

POWERBI_FIXED_DECIMAL_MIN = Decimal(
    "-922337203685477.5808"
)

RATIO_TOLERANCE = Decimal("0.00000001")

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

OUTPUTS = {
    "controls":
        VALIDATION
        / "118_financial_precision_controls.csv",

    "monetary":
        VALIDATION
        / "119_monetary_aggregation_validation.csv",

    "periods":
        VALIDATION
        / "120_reporting_period_reconciliation.csv",

    "ratios":
        VALIDATION
        / "121_financial_ratio_validation.csv",

    "rounding":
        VALIDATION
        / "122_rounding_risk_assessment.csv",

    "compatibility":
        VALIDATION
        / "123_cross_platform_numeric_compatibility.csv",

    "exceptions":
        VALIDATION
        / "124_financial_precision_exceptions.csv",

    "summary":
        VALIDATION
        / "125_financial_precision_summary.txt",

    "log":
        VALIDATION
        / "126_financial_precision_execution.log"
}

STANDARDS_PATH = (
    DOCUMENTATION
    / "Financial_Calculation_Standards.md"
)


# ============================================================
# 2. EXECUTION STATE
# ============================================================

controls = []
monetary_results = []
period_results = []
ratio_results = []
rounding_results = []
compatibility_results = []
exceptions = []

phase = "Initialisation"

connection = None

database_hash_before = None
database_hash_after = None

execution_completed = False

ledger_records = 0

exact_debit = Decimal("0")
exact_credit = Decimal("0")

debit_minor_total = 0
credit_minor_total = 0

float_debit_total = 0.0
float_credit_total = 0.0

combined_absolute_minor = 0
maximum_transaction_minor = 0

monthly_source = defaultdict(
    lambda: defaultdict(int)
)

quarterly_source = defaultdict(
    lambda: defaultdict(int)
)

annual_source = defaultdict(
    lambda: defaultdict(int)
)

monthly_view_rows = []
annual_view_rows = []

quarterly_records = []

observed_minor_values = []

ledger_periods = set()

roundtrip_failures = 0
sqlite_conversion_failures = 0
invalid_amounts = 0

business_review_requirements = [
    "Financial reporting currency remains unconfirmed.",

    "Financial account categories and management "
    "expense classifications remain provisional.",

    "Budget and BudgetLine reconciliation remains "
    "unresolved. Budget variance is not certified.",

    "Observed fiscal periods do not independently "
    "establish complete fiscal years.",

    "Calculated profit before tax remains subject "
    "to accounting definition approval.",

    "Monthly trial balance represents monthly ledger "
    "movements rather than cumulative closing balances.",

    "JournalEntry.TotalAmount accounting definition "
    "remains subject to reconciliation."
]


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
        "a",
        encoding="utf-8"
    ) as file:

        file.write(line + "\n")

        file.flush()

        os.fsync(file.fileno())


def issue(priority, message):

    exceptions.append({
        "Run_ID": RUN_ID,
        "Phase": phase,
        "Priority": priority,
        "Issue": str(message)
    })

    log(
        f"{priority.upper()}: {message}"
    )


def check(
    name,
    expected,
    actual,
    fatal=True
):

    passed = expected == actual

    controls.append({
        "Run_ID": RUN_ID,
        "Phase": phase,
        "Validation_Control": name,
        "Expected_Result": str(expected),
        "Actual_Result": str(actual),
        "Passed": passed
    })

    if passed:

        log(f"PASS: {name}")

    else:

        message = (
            f"{name}: expected {expected}; "
            f"received {actual}"
        )

        issue(
            "Critical",
            message
        )

        if fatal:

            raise RuntimeError(message)

    return passed


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        while True:

            block = file.read(
                8 * 1024 * 1024
            )

            if not block:

                break

            digest.update(block)

    return digest.hexdigest().upper()


def sidecars(path):

    return [
        str(Path(str(path) + suffix))

        for suffix in (
            "-journal",
            "-wal",
            "-shm"
        )

        if Path(
            str(path) + suffix
        ).exists()
    ]


def summary_value(text, label):

    matches = re.findall(
        r"^"
        + re.escape(label)
        + r":\s*(.*?)\s*$",

        text,

        flags=re.MULTILINE
    )

    if not matches:

        raise RuntimeError(
            f"Certification field missing: {label}"
        )

    if len(set(matches)) != 1:

        raise RuntimeError(
            f"Conflicting certification values: {label}"
        )

    return matches[-1]


def decimal_value(value):

    if value is None:

        raise ValueError(
            "Unexpected missing monetary value."
        )

    number = Decimal(str(value))

    if not number.is_finite():

        raise ValueError(
            f"Non-finite numeric value: {value}"
        )

    return number


def to_minor(value):

    number = decimal_value(value)

    scaled = number * MINOR_SCALE

    if scaled != scaled.to_integral_value():

        raise ValueError(
            f"Amount exceeds two decimal places: {value}"
        )

    integer = int(scaled)

    if not (
        SIGNED_INT64_MIN
        <= integer
        <= SIGNED_INT64_MAX
    ):

        raise OverflowError(
            f"Scaled integer exceeds signed 64-bit range: "
            f"{value}"
        )

    return integer


def require_integer(value):

    if type(value) is not int:

        raise TypeError(
            f"Expected SQLite INTEGER; received "
            f"{type(value).__name__}: {value}"
        )

    return value


def from_minor(value):

    return (
        Decimal(value)
        / Decimal(MINOR_SCALE)
    )


def money_text(value):

    return format(
        from_minor(value),
        ".2f"
    )


def calculate_ratio(
    numerator_minor,
    denominator_minor
):

    if denominator_minor <= 0:

        return None

    return (
        Decimal(numerator_minor)
        / Decimal(denominator_minor)
        * Decimal("100")
    )


def fiscal_quarter(period):

    period = int(period)

    if not 1 <= period <= 12:

        raise ValueError(
            f"Invalid fiscal period: {period}"
        )

    return (
        (period - 1) // 3
    ) + 1


def empty_financial_group():

    return {
        field: 0
        for field in MONEY_FIELDS
    }


def complete_financial_formulas(group):

    result = empty_financial_group()

    for field in BASE_MONEY_FIELDS:

        result[field] = int(
            group.get(field, 0)
        )

    result["NetRevenueMinor"] = (
        result["GrossRevenueMinor"]
        - result["RevenueDeductionsMinor"]
    )

    result["GrossProfitMinor"] = (
        result["NetRevenueMinor"]
        - result["COGSMinor"]
    )

    result["OperatingProfitMinor"] = (
        result["GrossProfitMinor"]
        - result["OperatingExpensesMinor"]
    )

    result["ProfitBeforeTaxMinor"] = (
        result["OperatingProfitMinor"]
        + result["OtherIncomeMinor"]
        + result["OtherGainsLossesMinor"]
        - result["OtherExpensesMinor"]
    )

    return result


def add_group(target, source):

    for field in BASE_MONEY_FIELDS:

        target[field] += int(
            source.get(field, 0)
        )


def write_csv(
    path,
    records,
    default_fields
):

    fields = list(default_fields)

    for row in records:

        for field in row:

            if field not in fields:

                fields.append(field)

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

        writer.writerows(records)

        file.flush()

        os.fsync(file.fileno())

    os.replace(
        temporary,
        path
    )

    log(
        f"Report saved: {path.name}"
    )


def write_text(path, text):

    temporary = path.with_suffix(
        path.suffix + ".tmp"
    )

    with temporary.open(
        "w",
        encoding="utf-8"
    ) as file:

        file.write(text)

        file.flush()

        os.fsync(file.fileno())

    os.replace(
        temporary,
        path
    )


def compare_monetary(
    scope,
    group_key,
    field,
    expected,
    actual
):

    difference = actual - expected

    passed = difference == 0

    monetary_results.append({
        "Run_ID": RUN_ID,
        "Reporting_Scope": scope,
        "Reporting_Group": str(group_key),
        "Financial_Measure": field,
        "Expected_Minor_Units": expected,
        "Actual_Minor_Units": actual,
        "Difference_Minor_Units": difference,
        "Expected_Amount": money_text(expected),
        "Actual_Amount": money_text(actual),
        "Difference_Amount": money_text(difference),
        "Exact_Agreement": passed
    })

    observed_minor_values.extend([
        expected,
        actual
    ])

    return passed


def compare_ratio(
    scope,
    group_key,
    ratio_name,
    numerator,
    denominator,
    actual,
    comparison_basis
):

    expected = calculate_ratio(
        numerator,
        denominator
    )

    if expected is None:

        difference = None

        passed = actual is None

    elif actual is None:

        difference = None

        passed = False

    else:

        actual_decimal = decimal_value(
            actual
        )

        difference = (
            actual_decimal - expected
        )

        passed = (
            abs(difference)
            <= RATIO_TOLERANCE
        )

    ratio_results.append({
        "Run_ID": RUN_ID,
        "Reporting_Scope": scope,
        "Reporting_Group": str(group_key),
        "Ratio_Name": ratio_name,
        "Numerator_Minor": numerator,
        "Denominator_Minor": denominator,
        "Expected_Percentage":
            str(expected) if expected is not None else "",
        "Actual_Percentage":
            str(actual) if actual is not None else "",
        "Difference_Percentage_Points":
            str(difference)
            if difference is not None else "",
        "Tolerance_Percentage_Points":
            str(RATIO_TOLERANCE),
        "Comparison_Basis": comparison_basis,
        "Validation_Passed": passed
    })

    return passed


# ============================================================
# 4. MAIN VALIDATION
# ============================================================

try:

    log("=" * 70)

    log(
        "FINANCIAL PRECISION AND AGGREGATION VALIDATION"
    )

    log(f"Run ID: {RUN_ID}")

    log("=" * 70)

    write_text(
        OUTPUTS["summary"],

        f"Run ID: {RUN_ID}\n"
        "Validation status: IN PROGRESS - NOT CERTIFIED\n"
    )


    # ========================================================
    # 5. PREREQUISITES
    # ========================================================

    phase = "Prerequisite validation"

    check(
        "Production database exists",
        True,
        DATABASE.is_file()
    )

    check(
        "Production promotion summary exists",
        True,
        PROMOTION_SUMMARY.is_file()
    )

    promotion_text = (
        PROMOTION_SUMMARY.read_text(
            encoding="utf-8-sig"
        )
    )

    required_certification = {
        "Controlled promotion passed": "True",

        "Production database promotion performed":
            "True",

        "Validation controls failed": "0",

        "Critical exceptions": "0",

        "Financial views promoted": "8",

        "Original backup preserved": "True",

        "Development database unchanged": "True"
    }

    for field, expected in required_certification.items():

        check(
            f"Stage 12F: {field}",

            expected,

            summary_value(
                promotion_text,
                field
            )
        )

    check(
        "Production database sidecars absent",
        [],
        sidecars(DATABASE)
    )

    database_hash_before = sha256_file(
        DATABASE
    )

    check(
        "Certified production database checksum",

        EXPECTED_DATABASE_HASH,

        database_hash_before
    )

    check(
        "Promotion summary checksum agrees",

        EXPECTED_DATABASE_HASH,

        summary_value(
            promotion_text,
            "Final production checksum"
        ).upper()
    )


    # ========================================================
    # 6. READ-ONLY DATABASE CONNECTION
    # ========================================================

    phase = "Database integrity"

    connection = sqlite3.connect(
        DATABASE.resolve().as_uri()
        + "?mode=ro",

        uri=True,

        timeout=120
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA query_only = ON"
    )

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    connection.execute(
        "PRAGMA busy_timeout = 120000"
    )

    connection.execute(
        "PRAGMA temp_store = FILE"
    )

    connection.execute(
        "PRAGMA cache_size = -32768"
    )

    connection.execute("BEGIN")

    check(
        "Read-only query protection enabled",

        1,

        connection.execute(
            "PRAGMA query_only"
        ).fetchone()[0]
    )

    integrity = [
        row[0]

        for row in connection.execute(
            "PRAGMA integrity_check"
        )
    ]

    check(
        "Database integrity",
        ["ok"],
        integrity
    )

    foreign_key_violations = sum(
        1

        for _ in connection.execute(
            "PRAGMA foreign_key_check"
        )
    )

    check(
        "Foreign-key violations",
        0,
        foreign_key_violations
    )

    actual_views = {
        row[0]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
              AND name LIKE 'vw_fin_%'
        """)
    }

    check(
        "Financial view inventory",

        sorted(EXPECTED_VIEWS),

        sorted(actual_views)
    )


    # ========================================================
    # 7. LOAD ACCOUNT CLASSIFICATION
    # ========================================================

    phase = "Financial classification preparation"

    account_mapping = {}

    for row in connection.execute("""
        SELECT
            AccountID,
            FinancialCategory,
            MappingConsistent
        FROM vw_fin_account_mapping
    """):

        account_id = row["AccountID"]

        if account_id in account_mapping:

            raise RuntimeError(
                f"Duplicate account mapping: {account_id}"
            )

        if row["MappingConsistent"] != 1:

            raise RuntimeError(
                f"Inconsistent account mapping: {account_id}"
            )

        account_mapping[account_id] = (
            row["FinancialCategory"]
        )

    check(
        "Unique financial account mappings",
        104,
        len(account_mapping)
    )


    # ========================================================
    # 8. LOAD JOURNAL CLASSIFICATION
    # ========================================================

    journal_mapping = {}

    journal_class_counts = defaultdict(int)

    for row in connection.execute("""
        SELECT
            JournalEntryID,
            JournalClassification
        FROM vw_fin_journal_classification
    """):

        journal_id = row["JournalEntryID"]

        if journal_id in journal_mapping:

            raise RuntimeError(
                f"Duplicate journal mapping: {journal_id}"
            )

        classification = row[
            "JournalClassification"
        ]

        if classification not in {
            "Opening",
            "Closing",
            "Ordinary"
        }:

            raise RuntimeError(
                f"Unexpected journal classification: "
                f"{classification}"
            )

        journal_mapping[journal_id] = (
            classification
        )

        journal_class_counts[
            classification
        ] += 1

    check(
        "Unique journal classifications",
        851,
        len(journal_mapping)
    )

    check(
        "Opening journals",
        1,
        journal_class_counts["Opening"]
    )

    check(
        "Closing journals",
        6,
        journal_class_counts["Closing"]
    )

    check(
        "Ordinary journals",
        844,
        journal_class_counts["Ordinary"]
    )


    # ========================================================
    # 9. EXACT TRANSACTION-LEVEL MONETARY VALIDATION
    # ========================================================

    phase = "Transaction-level monetary precision"

    log(
        "Scanning original general ledger records."
    )

    log(
        "Exact Decimal calculations and SQLite scaled "
        "integer conversions will be compared."
    )

    classification_counts = defaultdict(int)

    monthly_ledger = defaultdict(
        lambda: {
            "DebitMinor": 0,
            "CreditMinor": 0,
            "Records": 0
        }
    )

    category_mapping = {
        "Gross Operating Revenue":
            ("GrossRevenueMinor", -1),

        "Contra Revenue":
            ("RevenueDeductionsMinor", 1),

        "Cost of Goods Sold":
            ("COGSMinor", 1),

        "Operating Expenses":
            ("OperatingExpensesMinor", 1),

        "Other Income":
            ("OtherIncomeMinor", -1),

        "Other Gains or Losses":
            ("OtherGainsLossesMinor", -1),

        "Other Expenses":
            ("OtherExpensesMinor", 1)
    }

    query = """
        SELECT
            GLEntryID,
            FiscalYear,
            FiscalPeriod,
            AccountID,
            VoucherType,
            SourceDocumentType,
            SourceDocumentID,
            Debit,
            Credit,

            CAST(
                ROUND(
                    CAST(Debit AS REAL) * 100,
                    0
                )
                AS INTEGER
            ) AS SQLiteDebitMinor,

            CAST(
                ROUND(
                    CAST(Credit AS REAL) * 100,
                    0
                )
                AS INTEGER
            ) AS SQLiteCreditMinor

        FROM GLEntry
    """

    for row in connection.execute(query):

        ledger_records += 1

        debit = decimal_value(
            row["Debit"]
        )

        credit = decimal_value(
            row["Credit"]
        )

        if debit < 0 or credit < 0:

            invalid_amounts += 1

        debit_minor = to_minor(debit)

        credit_minor = to_minor(credit)

        if (
            from_minor(debit_minor) != debit

            or

            from_minor(credit_minor) != credit
        ):

            roundtrip_failures += 1

        if (
            debit_minor
            != row["SQLiteDebitMinor"]

            or

            credit_minor
            != row["SQLiteCreditMinor"]
        ):

            sqlite_conversion_failures += 1

        exact_debit += debit

        exact_credit += credit

        debit_minor_total += debit_minor

        credit_minor_total += credit_minor

        # Deliberately use ordinary floating-point
        # accumulation for diagnostic comparison.

        float_debit_total += float(debit)

        float_credit_total += float(credit)

        combined_absolute_minor += (
            abs(debit_minor)
            + abs(credit_minor)
        )

        maximum_transaction_minor = max(
            maximum_transaction_minor,

            abs(debit_minor),

            abs(credit_minor)
        )

        year = int(row["FiscalYear"])

        period = int(row["FiscalPeriod"])

        quarter = fiscal_quarter(period)

        month_key = (year, period)

        ledger_periods.add(month_key)

        monthly_ledger[
            month_key
        ]["DebitMinor"] += debit_minor

        monthly_ledger[
            month_key
        ]["CreditMinor"] += credit_minor

        monthly_ledger[
            month_key
        ]["Records"] += 1

        account_id = row["AccountID"]

        if account_id not in account_mapping:

            raise RuntimeError(
                f"Unmapped account: {account_id}"
            )

        category = account_mapping[
            account_id
        ]

        journal_related = (
            row["VoucherType"] == "JournalEntry"

            or

            row["SourceDocumentType"] == "JournalEntry"
        )

        if journal_related:

            journal_id = row[
                "SourceDocumentID"
            ]

            if journal_id not in journal_mapping:

                raise RuntimeError(
                    f"Unmatched journal: {journal_id}"
                )

            classification = (
                journal_mapping[journal_id]
            )

        else:

            classification = "Ordinary"

        classification_counts[
            classification
        ] += 1

        # Ensure periods without income-statement
        # activity remain represented.

        monthly_source[month_key]

        quarterly_source[
            (year, quarter)
        ]

        annual_source[year]

        # Opening and closing entries are excluded
        # from provisional period earnings.

        if (
            classification == "Ordinary"

            and

            category in category_mapping
        ):

            field, sign = (
                category_mapping[category]
            )

            amount_minor = (
                debit_minor - credit_minor
            ) * sign

            monthly_source[
                month_key
            ][field] += amount_minor

            quarterly_source[
                (year, quarter)
            ][field] += amount_minor

            annual_source[
                year
            ][field] += amount_minor

        if ledger_records % 100000 == 0:

            log(
                f"Ledger records assessed: "
                f"{ledger_records:,} / "
                f"{EXPECTED_LEDGER_RECORDS:,}"
            )

    check(
        "General ledger records assessed",

        EXPECTED_LEDGER_RECORDS,

        ledger_records
    )

    check(
        "Monetary values assessed",

        EXPECTED_LEDGER_RECORDS * 2,

        ledger_records * 2
    )

    check(
        "Negative debit or credit records",

        0,

        invalid_amounts
    )

    check(
        "Decimal-to-integer roundtrip failures",

        0,

        roundtrip_failures
    )

    check(
        "SQLite scaled integer conversion failures",

        0,

        sqlite_conversion_failures
    )

    check(
        "Exact general ledger debit",

        EXPECTED_DEBIT,

        exact_debit
    )

    check(
        "Exact general ledger credit",

        EXPECTED_CREDIT,

        exact_credit
    )

    check(
        "Exact general ledger balance",

        Decimal("0"),

        exact_debit - exact_credit
    )

    check(
        "Scaled integer debit agrees with Decimal",

        exact_debit,

        from_minor(debit_minor_total)
    )

    check(
        "Scaled integer credit agrees with Decimal",

        exact_credit,

        from_minor(credit_minor_total)
    )

    check(
        "Opening ledger records",

        18,

        classification_counts["Opening"]
    )

    check(
        "Closing ledger records",

        134,

        classification_counts["Closing"]
    )

    check(
        "Ordinary ledger records",

        EXPECTED_LEDGER_RECORDS - 18 - 134,

        classification_counts["Ordinary"]
    )

    check(
        "Conservative ledger integer overflow safety",

        True,

        combined_absolute_minor
        <= SIGNED_INT64_MAX
    )

    check(
        "Observed fiscal periods",

        EXPECTED_MONTHS,

        len(ledger_periods)
    )

    check(
        "Observed fiscal years",

        EXPECTED_YEARS,

        len(annual_source)
    )


    # ========================================================
    # 10. MONETARY AGGREGATION COMPARISON
    # ========================================================

    phase = "Monetary aggregation comparison"

    sqlite_totals = connection.execute("""
        SELECT

            SUM(
                CAST(
                    ROUND(
                        CAST(Debit AS REAL) * 100,
                        0
                    )
                    AS INTEGER
                )
            ) AS DebitMinor,

            SUM(
                CAST(
                    ROUND(
                        CAST(Credit AS REAL) * 100,
                        0
                    )
                    AS INTEGER
                )
            ) AS CreditMinor,

            SUM(
                CAST(Debit AS REAL)
            ) AS DebitReal,

            SUM(
                CAST(Credit AS REAL)
            ) AS CreditReal

        FROM GLEntry
    """).fetchone()

    compare_monetary(
        "Enterprise ledger",
        "All periods",
        "TotalDebitMinor",
        debit_minor_total,
        require_integer(
            sqlite_totals["DebitMinor"]
        )
    )

    compare_monetary(
        "Enterprise ledger",
        "All periods",
        "TotalCreditMinor",
        credit_minor_total,
        require_integer(
            sqlite_totals["CreditMinor"]
        )
    )

    check(
        "SQLite exact debit aggregation",

        debit_minor_total,

        sqlite_totals["DebitMinor"]
    )

    check(
        "SQLite exact credit aggregation",

        credit_minor_total,

        sqlite_totals["CreditMinor"]
    )


    # ========================================================
    # 11. FLOATING-POINT RISK ASSESSMENT
    # ========================================================

    phase = "Floating-point precision assessment"

    floating_comparisons = [
        (
            "Python sequential float accumulation",
            "Debit",
            exact_debit,
            float_debit_total
        ),

        (
            "Python sequential float accumulation",
            "Credit",
            exact_credit,
            float_credit_total
        ),

        (
            "SQLite REAL aggregation",
            "Debit",
            exact_debit,
            sqlite_totals["DebitReal"]
        ),

        (
            "SQLite REAL aggregation",
            "Credit",
            exact_credit,
            sqlite_totals["CreditReal"]
        )
    ]

    for method, measure, exact, approximate in (
        floating_comparisons
    ):

        approximate_decimal = (
            Decimal.from_float(
                float(approximate)
            )
        )

        difference = (
            approximate_decimal - exact
        )

        rounded_approximate = (
            approximate_decimal.quantize(
                Decimal("0.01"),

                rounding=ROUND_HALF_UP
            )
        )

        rounded_difference = (
            rounded_approximate - exact
        )

        rounding_results.append({
            "Run_ID": RUN_ID,

            "Assessment_Type":
                "Observed floating-point aggregation",

            "Calculation_Method": method,

            "Financial_Measure": measure,

            "Exact_Value": str(exact),

            "Calculated_Value":
                str(approximate_decimal),

            "Unrounded_Difference":
                str(difference),

            "Rounded_Difference":
                str(rounded_difference),

            "Exact_Agreement":
                difference == 0,

            "Agreement_At_Two_Decimals":
                rounded_difference == 0,

            "Recommended_For_Exact_Finance":
                False
        })


    # ========================================================
    # 12. MONTHLY TRIAL BALANCE VALIDATION
    # ========================================================

    phase = "Monthly trial balance reconciliation"

    trial_balance_rows = list(
        connection.execute("""
            SELECT *
            FROM vw_fin_monthly_trial_balance
            ORDER BY FiscalYear, FiscalPeriod
        """)
    )

    check(
        "Monthly trial balance record count",

        EXPECTED_MONTHS,

        len(trial_balance_rows)
    )

    trial_keys = set()

    trial_mismatches = 0

    for row in trial_balance_rows:

        key = (
            int(row["FiscalYear"]),

            int(row["FiscalPeriod"])
        )

        if key in trial_keys:

            raise RuntimeError(
                f"Duplicate trial balance period: {key}"
            )

        trial_keys.add(key)

        expected = monthly_ledger[key]

        debit_passed = compare_monetary(
            "Monthly trial balance",
            key,
            "TotalDebitMinor",
            expected["DebitMinor"],
            require_integer(
                row["TotalDebitMinor"]
            )
        )

        credit_passed = compare_monetary(
            "Monthly trial balance",
            key,
            "TotalCreditMinor",
            expected["CreditMinor"],
            require_integer(
                row["TotalCreditMinor"]
            )
        )

        difference_passed = (
            row["BalanceDifferenceMinor"]
            == expected["DebitMinor"]
            - expected["CreditMinor"]
            == 0
        )

        count_passed = (
            row["LedgerRecordCount"]
            == expected["Records"]
        )

        balanced_passed = (
            row["PeriodBalanced"] == 1
        )

        if not all([
            debit_passed,
            credit_passed,
            difference_passed,
            count_passed,
            balanced_passed
        ]):

            trial_mismatches += 1

    check(
        "Trial balance period coverage",

        sorted(ledger_periods),

        sorted(trial_keys)
    )

    check(
        "Monthly trial balance mismatches",

        0,

        trial_mismatches
    )


    # ========================================================
    # 13. MONTHLY INCOME STATEMENT VALIDATION
    # ========================================================

    phase = "Monthly financial aggregation"

    log(
        "Evaluating monthly income statement view once."
    )

    monthly_view_rows = [
        dict(row)

        for row in connection.execute("""
            SELECT *
            FROM vw_fin_monthly_income_statement
            ORDER BY FiscalYear, FiscalPeriod
        """)
    ]

    check(
        "Monthly income statement record count",

        EXPECTED_MONTHS,

        len(monthly_view_rows)
    )

    monthly_view_lookup = {}

    monthly_mismatches = 0

    for row in monthly_view_rows:

        key = (
            int(row["FiscalYear"]),

            int(row["FiscalPeriod"])
        )

        if key in monthly_view_lookup:

            raise RuntimeError(
                f"Duplicate monthly income period: {key}"
            )

        monthly_view_lookup[key] = row

        expected = complete_financial_formulas(
            monthly_source[key]
        )

        group_passed = True

        for field in MONEY_FIELDS:

            passed = compare_monetary(
                "Monthly income statement",
                key,
                field,
                expected[field],
                require_integer(row[field])
            )

            group_passed = (
                group_passed and passed
            )

        for ratio_name, numerator_field in (
            RATIO_FIELDS.items()
        ):

            passed = compare_ratio(
                "Monthly income statement",
                key,
                ratio_name,
                expected[numerator_field],
                expected["NetRevenueMinor"],
                row[ratio_name],
                "Independent ledger versus SQLite view"
            )

            group_passed = (
                group_passed and passed
            )

        if not group_passed:

            monthly_mismatches += 1

    check(
        "Monthly income statement period coverage",

        sorted(ledger_periods),

        sorted(monthly_view_lookup)
    )

    check(
        "Monthly income statement mismatches",

        0,

        monthly_mismatches
    )


    # ========================================================
    # 14. QUARTERLY AGGREGATION VALIDATION
    # ========================================================

    phase = "Quarterly financial aggregation"

    quarterly_from_months = defaultdict(
        lambda: defaultdict(int)
    )

    quarterly_month_counts = defaultdict(int)

    for key, row in monthly_view_lookup.items():

        year, period = key

        quarter = fiscal_quarter(period)

        quarter_key = (
            year,
            quarter
        )

        add_group(
            quarterly_from_months[quarter_key],
            row
        )

        quarterly_month_counts[
            quarter_key
        ] += 1

    check(
        "Quarterly reporting group coverage",

        sorted(quarterly_source),

        sorted(quarterly_from_months)
    )

    quarterly_mismatches = 0

    for key in sorted(quarterly_source):

        year, quarter = key

        expected = complete_financial_formulas(
            quarterly_source[key]
        )

        actual = complete_financial_formulas(
            quarterly_from_months[key]
        )

        group_passed = True

        for field in MONEY_FIELDS:

            passed = compare_monetary(
                "Quarterly income statement",
                key,
                field,
                expected[field],
                actual[field]
            )

            group_passed = (
                group_passed and passed
            )

        record = {
            "FiscalYear": year,

            "FiscalQuarter": quarter,

            "ObservedReportingPeriods":
                quarterly_month_counts[key],

            "PeriodCoverage":
                "3 periods observed"

                if quarterly_month_counts[key] == 3

                else "Partial quarter coverage"
        }

        record.update(actual)

        for ratio_name, numerator_field in (
            RATIO_FIELDS.items()
        ):

            ratio = calculate_ratio(
                actual[numerator_field],

                actual["NetRevenueMinor"]
            )

            record[ratio_name] = ratio

            passed = compare_ratio(
                "Quarterly income statement",
                key,
                ratio_name,
                expected[numerator_field],
                expected["NetRevenueMinor"],
                ratio,
                "Direct ledger versus monthly aggregation"
            )

            group_passed = (
                group_passed and passed
            )

        quarterly_records.append(record)

        period_results.append({
            "Run_ID": RUN_ID,

            "Reporting_Scope": "Quarterly",

            "Fiscal_Year": year,

            "Fiscal_Quarter": quarter,

            "Observed_Reporting_Periods":
                quarterly_month_counts[key],

            "Period_Coverage":
                record["PeriodCoverage"],

            "Monetary_Measures_Assessed":
                len(MONEY_FIELDS),

            "Validation_Passed":
                group_passed
        })

        if not group_passed:

            quarterly_mismatches += 1

    check(
        "Quarterly aggregation mismatches",

        0,

        quarterly_mismatches
    )


    # ========================================================
    # 15. ANNUAL AGGREGATION VALIDATION
    # ========================================================

    phase = "Annual financial aggregation"

    log(
        "Evaluating annual income statement view once."
    )

    annual_view_rows = [
        dict(row)

        for row in connection.execute("""
            SELECT *
            FROM vw_fin_annual_income_statement
            ORDER BY FiscalYear
        """)
    ]

    check(
        "Annual income statement record count",

        EXPECTED_YEARS,

        len(annual_view_rows)
    )

    annual_from_months = defaultdict(
        lambda: defaultdict(int)
    )

    annual_from_quarters = defaultdict(
        lambda: defaultdict(int)
    )

    annual_month_counts = defaultdict(int)

    for key, row in monthly_view_lookup.items():

        year = key[0]

        add_group(
            annual_from_months[year],
            row
        )

        annual_month_counts[year] += 1

    for row in quarterly_records:

        year = row["FiscalYear"]

        add_group(
            annual_from_quarters[year],
            row
        )

    annual_keys = set()

    annual_mismatches = 0

    for row in annual_view_rows:

        year = int(row["FiscalYear"])

        if year in annual_keys:

            raise RuntimeError(
                f"Duplicate annual reporting year: {year}"
            )

        annual_keys.add(year)

        direct = complete_financial_formulas(
            annual_source[year]
        )

        monthly = complete_financial_formulas(
            annual_from_months[year]
        )

        quarterly = complete_financial_formulas(
            annual_from_quarters[year]
        )

        group_passed = True

        for field in MONEY_FIELDS:

            view_value = require_integer(
                row[field]
            )

            comparisons = [
                (
                    "Annual direct ledger versus view",
                    direct[field],
                    view_value
                ),

                (
                    "Annual monthly rollup versus view",
                    monthly[field],
                    view_value
                ),

                (
                    "Annual quarterly rollup versus view",
                    quarterly[field],
                    view_value
                )
            ]

            for scope, expected, actual in comparisons:

                passed = compare_monetary(
                    scope,
                    year,
                    field,
                    expected,
                    actual
                )

                group_passed = (
                    group_passed and passed
                )

        for ratio_name, numerator_field in (
            RATIO_FIELDS.items()
        ):

            passed = compare_ratio(
                "Annual income statement",
                year,
                ratio_name,
                direct[numerator_field],
                direct["NetRevenueMinor"],
                row[ratio_name],
                "Ratio of independently aggregated amounts"
            )

            group_passed = (
                group_passed and passed
            )

        coverage_passed = (
            row["ObservedReportingPeriods"]
            == annual_month_counts[year]
        )

        group_passed = (
            group_passed and coverage_passed
        )

        period_results.append({
            "Run_ID": RUN_ID,

            "Reporting_Scope": "Annual",

            "Fiscal_Year": year,

            "Fiscal_Quarter": "",

            "Observed_Reporting_Periods":
                annual_month_counts[year],

            "Period_Coverage":
                row["PeriodCoverage"],

            "Monetary_Measures_Assessed":
                len(MONEY_FIELDS) * 3,

            "Validation_Passed":
                group_passed
        })

        if not group_passed:

            annual_mismatches += 1

    check(
        "Annual reporting year coverage",

        sorted(annual_source),

        sorted(annual_keys)
    )

    check(
        "Annual aggregation mismatches",

        0,

        annual_mismatches
    )


    # ========================================================
    # 16. RATIO AGGREGATION RISK
    # ========================================================

    phase = "Financial ratio aggregation risk"

    for annual_row in annual_view_rows:

        year = int(
            annual_row["FiscalYear"]
        )

        year_months = [
            row

            for row in monthly_view_rows

            if int(row["FiscalYear"]) == year
        ]

        for ratio_name, numerator_field in (
            RATIO_FIELDS.items()
        ):

            correct_ratio = calculate_ratio(
                annual_row[numerator_field],

                annual_row["NetRevenueMinor"]
            )

            available_monthly_ratios = [
                decimal_value(row[ratio_name])

                for row in year_months

                if row[ratio_name] is not None
            ]

            if (
                correct_ratio is None

                or not available_monthly_ratios
            ):

                continue

            simple_average = (
                sum(
                    available_monthly_ratios,

                    Decimal("0")
                )

                / Decimal(
                    len(available_monthly_ratios)
                )
            )

            difference = (
                simple_average - correct_ratio
            )

            rounding_results.append({
                "Run_ID": RUN_ID,

                "Assessment_Type":
                    "Ratio aggregation risk",

                "Calculation_Method":
                    "Unweighted average of monthly ratios",

                "Financial_Measure":
                    f"{year} {ratio_name}",

                "Exact_Value":
                    str(correct_ratio),

                "Calculated_Value":
                    str(simple_average),

                "Unrounded_Difference":
                    str(difference),

                "Rounded_Difference":
                    str(
                        difference.quantize(
                            Decimal("0.01"),

                            rounding=ROUND_HALF_UP
                        )
                    ),

                "Exact_Agreement":
                    difference == 0,

                "Agreement_At_Two_Decimals":
                    (
                        correct_ratio.quantize(
                            Decimal("0.01"),
                            rounding=ROUND_HALF_UP
                        )

                        ==

                        simple_average.quantize(
                            Decimal("0.01"),
                            rounding=ROUND_HALF_UP
                        )
                    ),

                "Recommended_For_Exact_Finance":
                    False
            })


    # ========================================================
    # 17. ROUNDING POLICY ASSESSMENT
    # ========================================================

    phase = "Rounding policy assessment"

    # These are illustrative test values.
    # They are not additional business transactions.

    rounding_examples = [
        Decimal("10.005"),
        Decimal("10.015"),
        Decimal("10.025"),
        Decimal("-10.005"),
        Decimal("-10.015"),
        Decimal("0.005")
    ]

    for value in rounding_examples:

        half_up = value.quantize(
            Decimal("0.01"),

            rounding=ROUND_HALF_UP
        )

        half_even = value.quantize(
            Decimal("0.01"),

            rounding=ROUND_HALF_EVEN
        )

        rounding_results.append({
            "Run_ID": RUN_ID,

            "Assessment_Type":
                "Illustrative rounding policy test",

            "Calculation_Method":
                "ROUND_HALF_UP versus ROUND_HALF_EVEN",

            "Financial_Measure":
                "Illustrative amount",

            "Exact_Value": str(value),

            "Calculated_Value": str(half_up),

            "Alternative_Rounded_Value":
                str(half_even),

            "Unrounded_Difference":
                str(half_up - value),

            "Rounded_Difference":
                str(half_up - half_even),

            "Exact_Agreement":
                half_up == value,

            "Agreement_At_Two_Decimals":
                half_up == half_even,

            "Recommended_For_Exact_Finance":
                "Subject to approved rounding policy"
        })

    illustrative_transactions = [
        Decimal("0.005")
    ] * 100

    transaction_rounded_total = sum(
        (
            value.quantize(
                Decimal("0.01"),

                rounding=ROUND_HALF_UP
            )

            for value in illustrative_transactions
        ),

        Decimal("0")
    )

    aggregate_rounded_total = sum(
        illustrative_transactions,

        Decimal("0")

    ).quantize(
        Decimal("0.01"),

        rounding=ROUND_HALF_UP
    )

    rounding_results.append({
        "Run_ID": RUN_ID,

        "Assessment_Type":
            "Illustrative cumulative rounding risk",

        "Calculation_Method":
            "Round each value versus round aggregate",

        "Financial_Measure":
            "100 illustrative fractional-cent values",

        "Exact_Value":
            str(aggregate_rounded_total),

        "Calculated_Value":
            str(transaction_rounded_total),

        "Unrounded_Difference":
            str(
                transaction_rounded_total
                - aggregate_rounded_total
            ),

        "Rounded_Difference":
            str(
                transaction_rounded_total
                - aggregate_rounded_total
            ),

        "Exact_Agreement":
            (
                transaction_rounded_total
                == aggregate_rounded_total
            ),

        "Agreement_At_Two_Decimals":
            (
                transaction_rounded_total
                == aggregate_rounded_total
            ),

        "Recommended_For_Exact_Finance":
            False
    })


    # ========================================================
    # 18. CROSS-PLATFORM NUMERIC COMPATIBILITY
    # ========================================================

    phase = "Cross-platform numeric compatibility"

    observed_minor_values.extend([
        debit_minor_total,

        credit_minor_total,

        maximum_transaction_minor,

        combined_absolute_minor
    ])

    maximum_observed_minor = max(
        abs(value)

        for value in observed_minor_values
    )

    maximum_observed_amount = from_minor(
        maximum_observed_minor
    )

    # Conservative bound for the validated
    # ledger-derived monetary measures.

    conservative_minor_bound = max(
        maximum_observed_minor,

        combined_absolute_minor
    )

    conservative_amount_bound = from_minor(
        conservative_minor_bound
    )

    compatibility_tests = [
        {
            "Platform": "Python",

            "Numeric_Type": "int",

            "Storage_Basis": "Scaled integer",

            "Assessment_Limit":
                "Arbitrary precision",

            "Compatible": True,

            "Recommended": True,

            "Implementation_Note":
                "Use integer minor units for exact "
                "financial aggregation."
        },

        {
            "Platform": "Python",

            "Numeric_Type": "Decimal",

            "Storage_Basis": "Decimal amount",

            "Assessment_Limit":
                "100 significant digits in this script",

            "Compatible":
                len(str(conservative_minor_bound)) <= 100,

            "Recommended": True,

            "Implementation_Note":
                "Construct Decimal from source text "
                "rather than binary floating-point values."
        },

        {
            "Platform": "SQLite",

            "Numeric_Type": "INTEGER",

            "Storage_Basis": "Scaled integer",

            "Assessment_Limit":
                str(SIGNED_INT64_MAX),

            "Compatible":
                conservative_minor_bound
                <= SIGNED_INT64_MAX,

            "Recommended": True,

            "Implementation_Note":
                "Validate conversion and overflow safety "
                "before using SUM on integer values."
        },

        {
            "Platform": "SQLite",

            "Numeric_Type": "REAL",

            "Storage_Basis": "Binary floating point",

            "Assessment_Limit":
                "IEEE 754 binary64",

            "Compatible":
                math.isfinite(
                    float(conservative_amount_bound)
                ),

            "Recommended": False,

            "Implementation_Note":
                "Suitable for approximate ratios, "
                "not exact monetary aggregation."
        },

        {
            "Platform": "Excel",

            "Numeric_Type": "Numeric whole number",

            "Storage_Basis": "Scaled integer",

            "Assessment_Limit":
                str(EXCEL_CONSERVATIVE_INTEGER_LIMIT),

            "Compatible":
                conservative_minor_bound
                <= EXCEL_CONSERVATIVE_INTEGER_LIMIT,

            "Recommended": True,

            "Implementation_Note":
                "Retain minor units in calculation "
                "columns. Divide by 100 for display."
        },

        {
            "Platform": "Excel",

            "Numeric_Type": "Decimal number",

            "Storage_Basis": "Binary floating point",

            "Assessment_Limit":
                "15 significant decimal digits",

            "Compatible":
                math.isfinite(
                    float(conservative_amount_bound)
                ),

            "Recommended": False,

            "Implementation_Note":
                "Display decimal amounts but do not "
                "assume exact decimal arithmetic."
        },

        {
            "Platform": "Power BI",

            "Numeric_Type": "Whole Number",

            "Storage_Basis": "Scaled integer",

            "Assessment_Limit":
                str(SIGNED_INT64_MAX),

            "Compatible":
                conservative_minor_bound
                <= SIGNED_INT64_MAX,

            "Recommended": True,

            "Implementation_Note":
                "Import validated minor-unit columns "
                "as Whole Number."
        },

        {
            "Platform": "Power BI",

            "Numeric_Type": "Fixed Decimal Number",

            "Storage_Basis":
                "Four decimal places",

            "Assessment_Limit":
                str(POWERBI_FIXED_DECIMAL_MAX),

            "Compatible":
                (
                    conservative_amount_bound
                    <= POWERBI_FIXED_DECIMAL_MAX

                    and

                    -conservative_amount_bound
                    >= POWERBI_FIXED_DECIMAL_MIN
                ),

            "Recommended": True,

            "Implementation_Note":
                "Suitable for two-decimal monetary "
                "amounts within range. Verify DAX "
                "type behaviour for each calculation."
        },

        {
            "Platform": "Power BI",

            "Numeric_Type": "Decimal Number",

            "Storage_Basis": "Binary floating point",

            "Assessment_Limit":
                "IEEE 754 binary64",

            "Compatible":
                math.isfinite(
                    float(conservative_amount_bound)
                ),

            "Recommended": False,

            "Implementation_Note":
                "Use for ratios and approximate "
                "statistics, not exact financial totals."
        },

        {
            "Platform": "CSV",

            "Numeric_Type": "Decimal text",

            "Storage_Basis": "Exact text",

            "Assessment_Limit":
                "Dependent on receiving application",

            "Compatible": True,

            "Recommended": True,

            "Implementation_Note":
                "Export minor-unit integers and "
                "formatted decimal strings separately. "
                "Explicitly control import types."
        }
    ]

    for record in compatibility_tests:

        record.update({
            "Run_ID": RUN_ID,

            "Maximum_Observed_Minor_Units":
                maximum_observed_minor,

            "Maximum_Observed_Amount":
                str(maximum_observed_amount),

            "Conservative_Minor_Unit_Bound":
                conservative_minor_bound,

            "Conservative_Amount_Bound":
                str(conservative_amount_bound),

            "Assessment_Basis":
                "Theoretical numeric range assessment",

            "Application_Execution_Tested":
                False
        })

        compatibility_results.append(record)

    check(
        "IEEE 754 exact integer range compatibility",

        True,

        conservative_minor_bound
        <= IEEE754_EXACT_INTEGER_LIMIT
    )

    check(
        "Recommended numeric types compatible",

        True,

        all(
            row["Compatible"]

            for row in compatibility_results

            if row["Recommended"]
        )
    )


    # ========================================================
    # 19. FINAL AGGREGATION CONTROLS
    # ========================================================

    phase = "Final aggregation controls"

    monetary_failures = sum(
        not row["Exact_Agreement"]

        for row in monetary_results
    )

    ratio_failures = sum(
        not row["Validation_Passed"]

        for row in ratio_results
    )

    period_failures = sum(
        not row["Validation_Passed"]

        for row in period_results
    )

    check(
        "Exact monetary aggregation failures",

        0,

        monetary_failures
    )

    check(
        "Financial ratio validation failures",

        0,

        ratio_failures
    )

    check(
        "Reporting period reconciliation failures",

        0,

        period_failures
    )

    check(
        "Database record changes",

        0,

        connection.total_changes
    )


    # ========================================================
    # 20. BUSINESS REVIEW LIMITATIONS
    # ========================================================

    phase = "Business review limitations"

    for requirement in business_review_requirements:

        issue(
            "Review",
            requirement
        )

    issue(
        "Review",

        "Excel and Power BI compatibility has been "
        "assessed theoretically. Actual application "
        "import and calculation testing remains pending."
    )

    issue(
        "Review",

        "ROUND_HALF_UP is proposed for analytical "
        "presentation. Formal business rounding policy "
        "has not been independently approved."
    )

    execution_completed = True

    log(
        "Financial precision assessment completed."
    )


# ============================================================
# 21. ERROR HANDLING
# ============================================================

except BaseException as error:

    execution_completed = False

    issue(
        "Critical",

        f"{type(error).__name__}: {error}"
    )

    log(
        traceback.format_exc()
    )


# ============================================================
# 22. FINAL DATABASE PROTECTION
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

                f"Database connection closure failed: "
                f"{error}"
            )

    try:

        if DATABASE.is_file():

            database_hash_after = sha256_file(
                DATABASE
            )

        check(
            "Production database checksum unchanged",

            EXPECTED_DATABASE_HASH,

            database_hash_after,

            fatal=False
        )

        check(
            "Final production database sidecars absent",

            [],

            sidecars(DATABASE),

            fatal=False
        )

    except Exception as error:

        execution_completed = False

        issue(
            "Critical",

            f"Final database verification failed: "
            f"{error}"
        )


# ============================================================
# 23. FINAL CERTIFICATION ASSESSMENT
# ============================================================

passed_controls = sum(
    row["Passed"]

    for row in controls
)

failed_controls = (
    len(controls) - passed_controls
)

critical_exceptions = sum(
    row["Priority"] == "Critical"

    for row in exceptions
)

review_exceptions = sum(
    row["Priority"] == "Review"

    for row in exceptions
)

database_unchanged = (
    database_hash_before is not None

    and

    database_hash_before
    == database_hash_after
    == EXPECTED_DATABASE_HASH
)

monetary_failures = sum(
    not row["Exact_Agreement"]

    for row in monetary_results
)

ratio_failures = sum(
    not row["Validation_Passed"]

    for row in ratio_results
)

period_failures = sum(
    not row["Validation_Passed"]

    for row in period_results
)

observed_float_differences = sum(
    (
        row["Assessment_Type"]
        == "Observed floating-point aggregation"

        and

        not row["Exact_Agreement"]
    )

    for row in rounding_results
)

observed_float_rounded_differences = sum(
    (
        row["Assessment_Type"]
        == "Observed floating-point aggregation"

        and

        not row["Agreement_At_Two_Decimals"]
    )

    for row in rounding_results
)

precision_passed = (
    execution_completed

    and failed_controls == 0

    and critical_exceptions == 0

    and monetary_failures == 0

    and ratio_failures == 0

    and period_failures == 0

    and database_unchanged

    and ledger_records == EXPECTED_LEDGER_RECORDS

    and len(monthly_view_rows) == EXPECTED_MONTHS

    and len(annual_view_rows) == EXPECTED_YEARS
)

success_rate = (
    passed_controls / len(controls) * 100

    if controls else 0
)


# ============================================================
# 24. EXPORT VALIDATION REPORTS
# ============================================================

phase = "Validation report generation"

try:

    write_csv(
        OUTPUTS["controls"],

        controls,

        [
            "Run_ID",
            "Phase",
            "Validation_Control",
            "Expected_Result",
            "Actual_Result",
            "Passed"
        ]
    )

    write_csv(
        OUTPUTS["monetary"],

        monetary_results,

        [
            "Run_ID",
            "Reporting_Scope",
            "Reporting_Group",
            "Financial_Measure",
            "Expected_Minor_Units",
            "Actual_Minor_Units",
            "Difference_Minor_Units",
            "Exact_Agreement"
        ]
    )

    write_csv(
        OUTPUTS["periods"],

        period_results,

        [
            "Run_ID",
            "Reporting_Scope",
            "Fiscal_Year",
            "Fiscal_Quarter",
            "Observed_Reporting_Periods",
            "Period_Coverage",
            "Validation_Passed"
        ]
    )

    write_csv(
        OUTPUTS["ratios"],

        ratio_results,

        [
            "Run_ID",
            "Reporting_Scope",
            "Reporting_Group",
            "Ratio_Name",
            "Expected_Percentage",
            "Actual_Percentage",
            "Difference_Percentage_Points",
            "Validation_Passed"
        ]
    )

    write_csv(
        OUTPUTS["rounding"],

        rounding_results,

        [
            "Run_ID",
            "Assessment_Type",
            "Calculation_Method",
            "Financial_Measure",
            "Exact_Value",
            "Calculated_Value",
            "Unrounded_Difference",
            "Rounded_Difference"
        ]
    )

    write_csv(
        OUTPUTS["compatibility"],

        compatibility_results,

        [
            "Run_ID",
            "Platform",
            "Numeric_Type",
            "Storage_Basis",
            "Compatible",
            "Recommended",
            "Application_Execution_Tested"
        ]
    )

    write_csv(
        OUTPUTS["exceptions"],

        exceptions,

        [
            "Run_ID",
            "Phase",
            "Priority",
            "Issue"
        ]
    )


    # ========================================================
    # 25. FINANCIAL CALCULATION STANDARDS
    # ========================================================

    if precision_passed:

        standards = """
# Enterprise Financial Calculation Standards

## 1. Purpose

These standards establish the technical calculation
requirements for the Enterprise Business Health
Intelligence project.

They apply to ledger-derived monetary measures used
in Python, SQLite, Excel and Power BI.

## 2. Monetary Storage

- Preserve original monetary values as exact source text.
- Use Python Decimal for source monetary interpretation.
- Represent validated two-decimal monetary amounts
  using integer minor units.
- Use a scaling factor of 100 for the assessed ledger.
- Do not interpret minor units as a particular currency
  until reporting currency is confirmed.
- Do not assume that all other monetary source columns
  use the same scale without separate validation.

## 3. Aggregation

- Aggregate monetary values using scaled integers.
- Verify signed 64-bit overflow safety before SQL SUM.
- Do not use floating-point totals as authoritative
  financial amounts.
- Reconcile monthly, quarterly and annual totals.
- Derive higher-level financial totals from validated
  component measures.

## 4. Financial Formulas

Net Revenue = Gross Revenue - Revenue Deductions

Gross Profit = Net Revenue - Cost of Goods Sold

Operating Profit = Gross Profit - Operating Expenses

Calculated Profit Before Tax =
Operating Profit + Other Income + Other Gains or Losses
- Other Expenses

These formulas retain the provisional financial account
classification established during Stage 4.7.2.

## 5. Financial Ratios

Gross Profit Margin =
Gross Profit / Net Revenue * 100

Operating Profit Margin =
Operating Profit / Net Revenue * 100

- Recalculate ratios from aggregated monetary values.
- Do not average monthly margin percentages to obtain
  annual margins.
- Return missing values when net revenue is zero
  or negative under the current analytical policy.
- Preserve calculation precision until presentation.

## 6. Rounding

- Do not round already validated integer minor units.
- Avoid unnecessary intermediate rounding.
- Round only at the presentation stage unless a
  documented accounting rule requires otherwise.
- ROUND_HALF_UP is the proposed presentation policy.
- Formal business rounding policy remains unapproved.

## 7. Python

Use:

    from decimal import Decimal

Construct monetary values from exact source text.

    amount = Decimal("1250.45")

    minor_units = int(amount * 100)

Validate the source scale before conversion.

## 8. SQLite

Use validated integer minor-unit columns for SUM.

    SELECT SUM(NetRevenueMinor)
    FROM vw_fin_monthly_income_statement;

Use floating-point division only for approximate ratios
or presentation where appropriate.

## 9. Excel

- Import minor-unit amounts as numeric whole numbers.
- Verify that integer calculations remain within
  the conservative 15-digit precision range.
- Sum minor-unit values before dividing by 100.
- Use number formatting for presentation.
- Actual Excel import and formula testing is pending.

## 10. Power BI

- Import minor-unit monetary columns as Whole Number.
- Consider Fixed Decimal Number for compatible
  decimal monetary values.
- Recalculate ratios from aggregated measures.
- Do not average precomputed margin columns.
- Verify DAX numeric type behaviour and overflow safety.
- Actual Power BI import and DAX testing is pending.

## 11. Reporting Periods

- Fiscal quarters are derived from fiscal periods 1–12.
- Three observed periods indicate observed quarter
  coverage, not independently confirmed completeness.
- Twelve observed periods indicate observed annual
  coverage, not independently confirmed completeness.
- Partial reporting periods must be clearly identified.

## 12. Certification Scope

These standards establish technical precision and
aggregation requirements only.

They do not establish:

- Reporting currency.
- Formal accounting approval.
- Certified financial KPIs.
- Budget variance approval.
- Audited financial statements.
- Actual Excel or Power BI execution compatibility.

The outstanding business review requirements must
remain documented.
"""

        write_text(
            STANDARDS_PATH,

            standards.strip()
            + "\n\n"
            + f"Validation run: {RUN_ID}\n"
        )

        log(
            f"Calculation standards saved: "
            f"{STANDARDS_PATH.name}"
        )


    # ========================================================
    # 26. FINAL EXECUTIVE SUMMARY
    # ========================================================

    summary = [
        "=" * 70,

        "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",

        "FINANCIAL PRECISION AND AGGREGATION VALIDATION",

        "STAGE 4.7.2.4",

        "=" * 70,

        f"Run ID: {RUN_ID}",

        "",

        "DATABASE PROTECTION",

        "-" * 70,

        f"Production database: {DATABASE}",

        f"Database checksum before: "
        f"{database_hash_before}",

        f"Database checksum after: "
        f"{database_hash_after}",

        f"Production database unchanged: "
        f"{database_unchanged}",

        "",

        "MONETARY PRECISION",

        "-" * 70,

        f"Ledger records assessed: "
        f"{ledger_records:,}",

        f"Monetary values assessed: "
        f"{ledger_records * 2:,}",

        f"Exact debit total: "
        f"{exact_debit:.2f}",

        f"Exact credit total: "
        f"{exact_credit:.2f}",

        f"Exact ledger balance difference: "
        f"{exact_debit - exact_credit:.2f}",

        f"Debit minor-unit total: "
        f"{debit_minor_total}",

        f"Credit minor-unit total: "
        f"{credit_minor_total}",

        f"Combined absolute minor units: "
        f"{combined_absolute_minor}",

        f"Maximum transaction minor units: "
        f"{maximum_transaction_minor}",

        f"Decimal roundtrip failures: "
        f"{roundtrip_failures}",

        f"SQLite conversion failures: "
        f"{sqlite_conversion_failures}",

        "",

        "REPORTING PERIOD RECONCILIATION",

        "-" * 70,

        f"Monthly reporting groups assessed: "
        f"{len(monthly_view_rows)}",

        f"Quarterly reporting groups assessed: "
        f"{len(quarterly_records)}",

        f"Annual reporting groups assessed: "
        f"{len(annual_view_rows)}",

        "",

        "ANNUAL FINANCIAL RESULTS",

        "-" * 70
    ]

    for row in annual_view_rows:

        summary.extend([
            f"Fiscal year: {row['FiscalYear']}",

            f"Observed reporting periods: "
            f"{row['ObservedReportingPeriods']}",

            f"Net revenue: "
            f"{money_text(row['NetRevenueMinor'])}",

            f"Gross profit: "
            f"{money_text(row['GrossProfitMinor'])}",

            f"Operating profit: "
            f"{money_text(row['OperatingProfitMinor'])}",

            f"Calculated profit before tax: "
            f"{money_text(row['ProfitBeforeTaxMinor'])}",

            f"Gross profit margin: "
            f"{row['GrossProfitMarginPct']}",

            f"Operating profit margin: "
            f"{row['OperatingProfitMarginPct']}",

            ""
        ])

    summary.extend([
        "FLOATING-POINT AND ROUNDING ASSESSMENT",

        "-" * 70,

        f"Observed floating-point differences: "
        f"{observed_float_differences}",

        f"Observed differences remaining after "
        f"two-decimal rounding: "
        f"{observed_float_rounded_differences}",

        f"Rounding and ratio-risk assessments: "
        f"{len(rounding_results)}",

        "",

        "CROSS-PLATFORM COMPATIBILITY",

        "-" * 70,

        f"Numeric storage options assessed: "
        f"{len(compatibility_results)}",

        f"Compatible storage options: "
        f"{sum(row['Compatible'] for row in compatibility_results)}",

        "Actual Excel execution tested: False",

        "Actual Power BI execution tested: False",

        "",

        "VALIDATION EXCEPTIONS",

        "-" * 70
    ])

    for record in exceptions:

        summary.append(
            f"[{record['Priority']}] "
            f"{record['Phase']}: "
            f"{record['Issue']}"
        )

    if not exceptions:

        summary.append(
            "No exceptions recorded."
        )

    summary.extend([
        "",

        "=" * 70,

        "FINAL FINANCIAL PRECISION ASSESSMENT",

        "=" * 70,

        f"Validation controls assessed: "
        f"{len(controls)}",

        f"Validation controls passed: "
        f"{passed_controls}",

        f"Validation controls failed: "
        f"{failed_controls}",

        f"Validation success rate: "
        f"{success_rate:.2f}%",

        f"Critical exceptions: "
        f"{critical_exceptions}",

        f"Review exceptions: "
        f"{review_exceptions}",

        f"Monetary aggregation comparisons: "
        f"{len(monetary_results)}",

        f"Monetary aggregation failures: "
        f"{monetary_failures}",

        f"Financial ratio comparisons: "
        f"{len(ratio_results)}",

        f"Financial ratio validation failures: "
        f"{ratio_failures}",

        f"Reporting period reconciliation failures: "
        f"{period_failures}",

        f"Monthly reporting groups assessed: "
        f"{len(monthly_view_rows)}",

        f"Quarterly reporting groups assessed: "
        f"{len(quarterly_records)}",

        f"Annual reporting groups assessed: "
        f"{len(annual_view_rows)}",

        f"Production database unchanged: "
        f"{database_unchanged}",

        f"Validation execution completed: "
        f"{execution_completed}",

        f"Financial precision validation passed: "
        f"{precision_passed}",

        f"Financial calculation standards generated: "
        f"{precision_passed and STANDARDS_PATH.is_file()}",

        f"Ready for financial analytical dataset preparation: "
        f"{precision_passed}",

        "Financial reporting currency confirmed: False",

        "Financial KPIs certified: 0",

        "Financial reporting approved: False",

        "Excel application validation completed: False",

        "Power BI application validation completed: False",

        "Certification scope: Technical financial "
        "precision and aggregation validation",

        f"Completion date: "
        f"{datetime.now():%Y-%m-%d %H:%M:%S}"
    ])

    summary_text = "\n".join(
        summary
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
        f"Summary saved: {OUTPUTS['summary']}"
    )

    log(
        f"Financial precision validation passed: "
        f"{precision_passed}"
    )

    log("=" * 70)

except BaseException as error:

    precision_passed = False

    print(
        "\nREPORT GENERATION FAILED",

        flush=True
    )

    print(
        str(error),

        flush=True
    )

    print(
        traceback.format_exc(),

        flush=True
    )


# ============================================================
# 27. EXECUTION EXIT STATUS
# ============================================================

if not precision_passed:

    raise SystemExit(1)

raise SystemExit(0)