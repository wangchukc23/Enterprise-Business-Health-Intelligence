"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
============================================================
Stage 4.7.2.3.2C
Independent Financial View Validation

Script: 12E_financial_view_validation.py
Version: 1.0

Purpose:
    Independently validate financial SQL views against the
    original certified enterprise database.

Database access:
    Read-only.

Financial arithmetic:
    Decimal and exact scaled integers.

Certification scope:
    Technical reconciliation, not accounting approval.
============================================================
"""

import csv
import hashlib
import math
import os
import sqlite3
import traceback

from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, getcontext
from itertools import zip_longest
from pathlib import Path

import pandas as pd


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

getcontext().prec = 100

ROOT = Path(
    r"D:\Academic\Project"
    r"\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"

VALIDATION = SQL_ROOT / "Validation"

SOURCE_DATABASE = (
    SQL_ROOT
    / "Database"
    / "enterprise_business_health.db"
)

DEV_DATABASE = (
    SQL_ROOT
    / "Database"
    / "Development"
    / "enterprise_business_health_dev.db"
)

ACCOUNT_MAPPING = (
    VALIDATION
    / "64_financial_account_mapping.csv"
)

DEVELOPMENT_REPORT = (
    VALIDATION
    / "97_financial_view_development_summary.txt"
)

MANIFEST = (
    ROOT
    / "02_Data"
    / "Data_Quality_Reports"
    / "64_processed_dataset_manifest.csv"
)

EXPECTED_SOURCE_HASH = (
    "09830195C350F6175CFA194C5E91B9578"
    "72328D514D6FFCD9781BD9DC02BC988"
)

EXPECTED_BUSINESS_TABLES = 82
EXPECTED_BUSINESS_RECORDS = 2270230
EXPECTED_BUSINESS_COLUMNS = 922

EXPECTED_LEDGER_RECORDS = 815921
EXPECTED_LEDGER_MINOR = 73194990831

EXPECTED_ACCOUNTS = 104
EXPECTED_JOURNALS = 851

EXPECTED_ACCOUNT_PERIODS = 2247
EXPECTED_MONTHLY_PERIODS = 38
EXPECTED_ANNUAL_PERIODS = 4

EXPECTED_OPENING_JOURNALS = 1
EXPECTED_CLOSING_JOURNALS = 6
EXPECTED_ORDINARY_JOURNALS = 844

EXPECTED_OPENING_LEDGER_ROWS = 18
EXPECTED_CLOSING_LEDGER_ROWS = 134
EXPECTED_JOURNAL_LEDGER_ROWS = 2821

EXPECTED_UNALLOCATED_ROWS = 115623

EXPECTED_EARNINGS_TRANSFER = 1474827422

PROGRESS_INTERVAL = 100000

MARGIN_TOLERANCE = 1e-9

VALIDATION.mkdir(
    parents=True,
    exist_ok=True
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

LOG_PATH = (
    VALIDATION
    / "111_financial_view_validation_execution.log"
)

SUMMARY_PATH = (
    VALIDATION
    / "110_financial_view_validation_summary.txt"
)

VIEW_NAMES = [
    "vw_fin_account_mapping",
    "vw_fin_journal_classification",
    "vw_fin_general_ledger",
    "vw_fin_account_activity",
    "vw_fin_monthly_trial_balance",
    "vw_fin_monthly_income_statement",
    "vw_fin_annual_income_statement",
    "vw_fin_cost_centre_expenses"
]

OUTPUT_FILES = {
    "views":
        "99_financial_view_record_validation.csv",

    "ledger":
        "100_financial_ledger_reconciliation.csv",

    "accounts":
        "101_financial_account_activity_validation.csv",

    "trial":
        "102_monthly_trial_balance_validation.csv",

    "monthly":
        "103_monthly_income_statement_validation.csv",

    "annual":
        "104_annual_income_statement_validation.csv",

    "earnings":
        "105_annual_earnings_reconciliation.csv",

    "cost":
        "106_cost_centre_expense_validation.csv",

    "preservation":
        "107_business_data_preservation.csv",

    "controls":
        "108_financial_view_validation_controls.csv",

    "exceptions":
        "109_financial_view_validation_exceptions.csv"
}


# ============================================================
# 2. VALIDATION CONTAINERS
# ============================================================

reports = {
    name: []
    for name in OUTPUT_FILES
}

controls = reports["controls"]
exceptions = reports["exceptions"]

source = None
development = None

source_hash_before = None
source_hash_after = None

development_hash_before = None
development_hash_after = None

source_unchanged = False
development_unchanged = False

phase = "Initialisation"

execution_completed = False

source_ledger_count = 0
source_debit_total = 0
source_credit_total = 0

validated_business_records = 0
validated_business_columns = 0

validated_views = set()

ledger_classification = Counter()

account_activity = {}

monthly_trial = {}

monthly_income = {}

annual_income = {}

cost_centre_expenses = {}

journal_balances = {}

journal_links = set()

earnings_transfers = defaultdict(int)

earnings_journal_ids = defaultdict(set)

unallocated_rows = 0

unmatched_journals = 0

unmatched_cost_centres = 0

unmatched_accounts = 0

journal_date_mismatches = 0

journal_number_mismatches = 0

financial_validation_passed = False


# ============================================================
# 3. FINANCIAL DEFINITIONS
# ============================================================

BASE_INCOME_FIELDS = [
    "GrossRevenueMinor",
    "RevenueDeductionsMinor",
    "COGSMinor",
    "OperatingExpensesMinor",
    "OtherIncomeMinor",
    "OtherGainsLossesMinor",
    "OtherExpensesMinor"
]

DERIVED_INCOME_FIELDS = [
    "NetRevenueMinor",
    "GrossProfitMinor",
    "OperatingProfitMinor",
    "ProfitBeforeTaxMinor"
]

ALL_INCOME_FIELDS = (
    BASE_INCOME_FIELDS
    + DERIVED_INCOME_FIELDS
)

MARGIN_FIELDS = [
    "GrossProfitMarginPct",
    "OperatingProfitMarginPct"
]

CATEGORY_RULES = {
    ("Revenue", "Operating Revenue"):
        "Gross Operating Revenue",

    ("Revenue", "Contra Revenue"):
        "Contra Revenue",

    ("Expense", "COGS"):
        "Cost of Goods Sold",

    ("Expense", "Operating Expense"):
        "Operating Expenses",

    ("Revenue", "Other Income"):
        "Other Income",

    ("Revenue", "Other Income or Expense"):
        "Other Gains or Losses",

    ("Expense", "Other Expense"):
        "Other Expenses",

    ("Asset", "Current Asset"):
        "Current Assets",

    ("Asset", "Contra Current Asset"):
        "Contra Current Assets",

    ("Asset", "Fixed Asset"):
        "Gross Fixed Assets",

    ("Asset", "Contra Fixed Asset"):
        "Accumulated Depreciation",

    ("Asset", "Noncurrent Asset"):
        "Other Noncurrent Assets",

    ("Liability", "Current Liability"):
        "Current Liabilities",

    ("Liability", "Long-Term Liability"):
        "Long-Term Liabilities",

    ("Equity", "Equity"):
        "Equity",

    ("Equity", "Contra Equity"):
        "Contra Equity",

    ("Equity", "Closing"):
        "Closing Account"
}

INCOME_CATEGORY_FIELDS = {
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

CLOSING_TYPES = {
    "Year-End Close - P&L to Income Summary",
    "Year-End Close - Income Summary to Retained Earnings"
}

EARNINGS_TRANSFER_TYPE = (
    "Year-End Close - Income Summary to Retained Earnings"
)


# ============================================================
# 4. GENERAL SUPPORT FUNCTIONS
# ============================================================

def log(message):

    line = (
        f"[{datetime.now():%Y-%m-%d %H:%M:%S}] "
        f"{message}"
    )

    print(
        line,
        flush=True
    )

    with LOG_PATH.open(
        "a",
        encoding="utf-8"
    ) as file:

        file.write(line + "\n")

        file.flush()

        os.fsync(file.fileno())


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


def qi(identifier):

    return (
        '"'
        + str(identifier).replace('"', '""')
        + '"'
    )


def issue(priority, message):

    exceptions.append({
        "Phase": phase,
        "Priority": priority,
        "Issue": str(message)
    })

    log(
        f"{priority.upper()}: {message}"
    )


def check(name, expected, actual, fatal=False):

    passed = expected == actual

    controls.append({
        "Phase": phase,
        "Validation_Control": name,
        "Expected_Result": expected,
        "Actual_Result": actual,
        "Passed": passed
    })

    if passed:

        log(f"PASS: {name}")

    else:

        message = (
            f"{name}: expected {expected}; "
            f"received {actual}"
        )

        issue("Critical", message)

        if fatal:

            raise RuntimeError(message)

    return passed


def scalar(connection, query, parameters=()):

    row = connection.execute(
        query,
        parameters
    ).fetchone()

    return row[0] if row else None


def check_sidecars(path):

    return [
        suffix
        for suffix in (
            "-journal",
            "-wal",
            "-shm"
        )
        if Path(
            str(path) + suffix
        ).exists()
    ]


def connect_read_only(path):

    connection = sqlite3.connect(
        path.resolve().as_uri()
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

    return connection


def read_rows(connection, query):

    cursor = connection.execute(query)

    while True:

        rows = cursor.fetchmany(10000)

        if not rows:
            break

        yield from rows


def exact_minor(value):

    if value is None:

        raise ValueError(
            "Unexpected NULL monetary value."
        )

    amount = Decimal(str(value))

    if not amount.is_finite():

        raise ValueError(
            f"Non-finite monetary value: {value}"
        )

    scaled = amount * 100

    if scaled != scaled.to_integral_value():

        raise ValueError(
            f"Unsupported monetary scale: {value}"
        )

    result = int(scaled)

    if not -(2**63) <= result <= 2**63 - 1:

        raise OverflowError(
            f"Monetary value outside SQLite integer range: {value}"
        )

    return result


def major_units(value):

    return format(
        Decimal(value) / Decimal(100),
        ".2f"
    )


def same_value(expected, actual, field=None):

    if expected is None or actual is None:

        return expected is None and actual is None

    if field in MARGIN_FIELDS:

        try:

            return math.isclose(
                float(expected),
                float(actual),
                rel_tol=0.0,
                abs_tol=MARGIN_TOLERANCE
            )

        except (ValueError, TypeError):

            return False

    return expected == actual


def journal_classification(entry_type):

    if entry_type == "Opening":

        return "Opening"

    if entry_type in CLOSING_TYPES:

        return "Closing"

    return "Ordinary"


def account_category(account_type, account_subtype):

    if account_subtype == "Header":

        return "Header Account"

    return CATEGORY_RULES.get(
        (account_type, account_subtype)
    )


def financial_statement(account_type, category):

    if category == "Header Account":

        return "Header"

    if category == "Closing Account":

        return "Closing Control"

    if account_type in ("Revenue", "Expense"):

        return "Income Statement"

    return "Balance Sheet"


def update_dates(record, posting_date):

    if record["FirstPostingDate"] is None:

        record["FirstPostingDate"] = posting_date

    else:

        record["FirstPostingDate"] = min(
            record["FirstPostingDate"],
            posting_date
        )

    if record["LastPostingDate"] is None:

        record["LastPostingDate"] = posting_date

    else:

        record["LastPostingDate"] = max(
            record["LastPostingDate"],
            posting_date
        )


def income_template():

    return {
        **{
            field: 0
            for field in BASE_INCOME_FIELDS
        },
        "FirstPostingDate": None,
        "LastPostingDate": None
    }


def calculate_income_statement(record):

    result = dict(record)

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

    revenue = result["NetRevenueMinor"]

    if revenue > 0:

        result["GrossProfitMarginPct"] = float(
            Decimal(100)
            * Decimal(result["GrossProfitMinor"])
            / Decimal(revenue)
        )

        result["OperatingProfitMarginPct"] = float(
            Decimal(100)
            * Decimal(result["OperatingProfitMinor"])
            / Decimal(revenue)
        )

    else:

        result["GrossProfitMarginPct"] = None

        result["OperatingProfitMarginPct"] = None

    result["ReportingCurrency"] = "Unconfirmed"

    result["ReportingStatus"] = "Provisional"

    return result


def register_view_result(
    view_name,
    expected_count,
    actual_count,
    mismatches
):

    passed = (
        expected_count == actual_count
        and mismatches == 0
    )

    reports["views"].append({
        "View_Name": view_name,
        "Expected_Record_Count": expected_count,
        "Actual_Record_Count": actual_count,
        "Record_Count_Difference":
            actual_count - expected_count,
        "Mismatch_Count": mismatches,
        "Validation_Passed": passed,
        "Business_Approval": False
    })

    check(
        f"{view_name}: record count",
        expected_count,
        actual_count
    )

    check(
        f"{view_name}: mismatches",
        0,
        mismatches
    )

    if passed:

        validated_views.add(view_name)


def compare_grouped_view(
    view_name,
    expected_records,
    key_fields,
    report_name
):

    log(f"Evaluating view: {view_name}")

    actual_records = {}

    duplicate_keys = 0
    actual_count = 0

    for row in read_rows(
        development,
        f"SELECT * FROM {qi(view_name)}"
    ):

        record = dict(row)

        key = tuple(
            record[field]
            for field in key_fields
        )

        actual_count += 1

        if key in actual_records:

            duplicate_keys += 1

        else:

            actual_records[key] = record

    mismatches = duplicate_keys

    all_keys = (
        set(expected_records)
        | set(actual_records)
    )

    for key in sorted(
        all_keys,
        key=repr
    ):

        expected = expected_records.get(key)

        actual = actual_records.get(key)

        output = {
            field: value
            for field, value in zip(
                key_fields,
                key
            )
        }

        differing_fields = []

        if expected is None:

            differing_fields.append(
                "Unexpected group"
            )

        elif actual is None:

            differing_fields.append(
                "Missing group"
            )

        else:

            for field, expected_value in expected.items():

                actual_value = actual.get(field)

                output[
                    f"Expected_{field}"
                ] = expected_value

                output[
                    f"Actual_{field}"
                ] = actual_value

                if (
                    isinstance(expected_value, (int, float))
                    and isinstance(actual_value, (int, float))
                ):

                    output[
                        f"Difference_{field}"
                    ] = actual_value - expected_value

                if (
                    field not in actual
                    or not same_value(
                        expected_value,
                        actual_value,
                        field
                    )
                ):

                    differing_fields.append(field)

        passed = not differing_fields

        if not passed:

            mismatches += 1

        output["Differing_Fields"] = (
            "; ".join(differing_fields)
        )

        output["Validation_Passed"] = passed

        reports[report_name].append(output)

    register_view_result(
        view_name,
        len(expected_records),
        actual_count,
        mismatches
    )

    return actual_records


# ============================================================
# 5. VALIDATION EXECUTION
# ============================================================

try:

    log("=" * 70)

    log(
        "INDEPENDENT FINANCIAL VIEW VALIDATION"
    )

    log(f"Run ID: {RUN_ID}")

    log("=" * 70)

    SUMMARY_PATH.write_text(
        f"Run ID: {RUN_ID}\n"
        "Assessment status: IN PROGRESS - NOT CERTIFIED\n"
        f"Progress log: {LOG_PATH}\n",
        encoding="utf-8"
    )


    # ========================================================
    # 6. PREIMPLEMENTATION CHECKS
    # ========================================================

    phase = "Preimplementation checks"

    for path in [
        SOURCE_DATABASE,
        DEV_DATABASE,
        ACCOUNT_MAPPING,
        DEVELOPMENT_REPORT,
        MANIFEST
    ]:

        check(
            f"Required file: {path.name}",
            True,
            path.is_file(),
            fatal=True
        )

    check(
        "Separate database files",
        False,
        SOURCE_DATABASE.samefile(
            DEV_DATABASE
        ),
        fatal=True
    )

    development_report_text = (
        DEVELOPMENT_REPORT.read_text(
            encoding="utf-8"
        )
    )

    check(
        "Stage 12D previously passed",
        True,
        (
            "Financial view development passed: True"
            in development_report_text
        ),
        fatal=True
    )

    check(
        "Stage 12D committed eight views",
        True,
        (
            "Financial views committed: 8"
            in development_report_text
        ),
        fatal=True
    )

    check(
        "Original database sidecars absent",
        [],
        check_sidecars(SOURCE_DATABASE),
        fatal=True
    )

    check(
        "Development database sidecars absent",
        [],
        check_sidecars(DEV_DATABASE),
        fatal=True
    )

    source_hash_before = sha256_file(
        SOURCE_DATABASE
    )

    development_hash_before = sha256_file(
        DEV_DATABASE
    )

    check(
        "Original certified checksum",
        EXPECTED_SOURCE_HASH,
        source_hash_before,
        fatal=True
    )

    source = connect_read_only(
        SOURCE_DATABASE
    )

    development = connect_read_only(
        DEV_DATABASE
    )

    check(
        "Original connection query-only",
        1,
        scalar(
            source,
            "PRAGMA query_only"
        ),
        fatal=True
    )

    check(
        "Development connection query-only",
        1,
        scalar(
            development,
            "PRAGMA query_only"
        ),
        fatal=True
    )


    # ========================================================
    # 7. DATABASE INTEGRITY VALIDATION
    # ========================================================

    phase = "Database integrity"

    for label, connection in [
        ("Original", source),
        ("Development", development)
    ]:

        log(
            f"Checking {label.lower()} database integrity"
        )

        integrity = [
            tuple(row)
            for row in connection.execute(
                "PRAGMA integrity_check"
            )
        ]

        check(
            f"{label} database integrity",
            [("ok",)],
            integrity,
            fatal=True
        )

        foreign_key_violations = sum(
            1
            for _ in connection.execute(
                "PRAGMA foreign_key_check"
            )
        )

        check(
            f"{label} foreign-key violations",
            0,
            foreign_key_violations,
            fatal=True
        )

    original_views = {
        row[0]
        for row in source.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
        """)
    }

    development_views = {
        row[0]
        for row in development.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
        """)
    }

    check(
        "Original financial views",
        [],
        sorted(
            name
            for name in original_views
            if name.startswith("vw_fin_")
        ),
        fatal=True
    )

    check(
        "Development financial view inventory",
        sorted(VIEW_NAMES),
        sorted(
            name
            for name in development_views
            if name.startswith("vw_fin_")
        ),
        fatal=True
    )

    check(
        "Development total view inventory",
        sorted(
            original_views
            | set(VIEW_NAMES)
        ),
        sorted(development_views),
        fatal=True
    )


    # ========================================================
    # 8. COMPLETE BUSINESS DATA PRESERVATION
    # ========================================================

    phase = "Business data preservation"

    manifest = pd.read_csv(
        MANIFEST,
        dtype=str,
        keep_default_na=False
    )

    check(
        "Manifest table count",
        EXPECTED_BUSINESS_TABLES,
        len(manifest),
        fatal=True
    )

    check(
        "Manifest unique table count",
        EXPECTED_BUSINESS_TABLES,
        manifest["Table_Name"].nunique(),
        fatal=True
    )

    business_tables = set(
        manifest["Table_Name"]
    )

    source_tables = {
        row[0]
        for row in source.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
        """)
    }

    development_tables = {
        row[0]
        for row in development.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
        """)
    }

    check(
        "Original business table inventory",
        True,
        business_tables.issubset(
            source_tables
        ),
        fatal=True
    )

    check(
        "Development table inventory preserved",
        sorted(source_tables),
        sorted(development_tables),
        fatal=True
    )

    check(
        "Original total table count",
        85,
        len(source_tables),
        fatal=True
    )

    # Compare existing tables, indexes and triggers.
    # New financial views are intentionally excluded.

    schema_query = """
        SELECT type, name, tbl_name, sql
        FROM sqlite_master
        WHERE type IN (
            'table',
            'index',
            'trigger'
        )
        ORDER BY type, name
    """

    source_schema = [
        tuple(row)
        for row in source.execute(
            schema_query
        )
    ]

    development_schema = [
        tuple(row)
        for row in development.execute(
            schema_query
        )
    ]

    check(
        "Existing database schema preserved",
        True,
        source_schema == development_schema,
        fatal=True
    )

    manifest_lookup = {
        row["Table_Name"]: row
        for row in manifest.to_dict(
            orient="records"
        )
    }

    sentinel = object()

    for position, table in enumerate(
        sorted(source_tables),
        start=1
    ):

        log(
            f"Comparing table {position}/"
            f"{len(source_tables)}: {table}"
        )

        source_info = [
            tuple(row)
            for row in source.execute(
                f"PRAGMA table_info({qi(table)})"
            )
        ]

        development_info = [
            tuple(row)
            for row in development.execute(
                f"PRAGMA table_info({qi(table)})"
            )
        ]

        schema_preserved = (
            source_info == development_info
        )

        primary_key = [
            row[1]
            for row in sorted(
                source_info,
                key=lambda item: item[5]
            )
            if row[5] > 0
        ]

        if primary_key:

            order_clause = ", ".join(
                qi(column)
                for column in primary_key
            )

        else:

            order_clause = ", ".join(
                qi(row[1])
                for row in source_info
            )

        query = (
            f"SELECT * FROM {qi(table)} "
            f"ORDER BY {order_clause}"
        )

        source_count = 0
        development_count = 0

        row_mismatches = 0

        for source_row, dev_row in zip_longest(
            read_rows(source, query),
            read_rows(development, query),
            fillvalue=sentinel
        ):

            if source_row is not sentinel:

                source_count += 1

            if dev_row is not sentinel:

                development_count += 1

            if (
                source_row is sentinel
                or dev_row is sentinel
            ):

                row_mismatches += 1

            else:

                source_values = tuple(
                    source_row
                )

                development_values = tuple(
                    dev_row
                )

                if (
                    source_values
                    != development_values
                    or any(
                        type(a) is not type(b)
                        for a, b in zip(
                            source_values,
                            development_values
                        )
                    )
                ):

                    row_mismatches += 1

            if (
                source_count > 0
                and source_count
                % PROGRESS_INTERVAL == 0
            ):

                log(
                    f"{table}: "
                    f"{source_count:,} rows compared"
                )

        expected_count = source_count

        expected_columns = len(
            source_info
        )

        if table in business_tables:

            expected_count = int(
                manifest_lookup[table][
                    "Record_Count"
                ]
            )

            expected_columns = int(
                manifest_lookup[table][
                    "Column_Count"
                ]
            )

            validated_business_records += (
                source_count
            )

            validated_business_columns += (
                len(source_info)
            )

        passed = (
            schema_preserved
            and source_count == expected_count
            and development_count == expected_count
            and len(source_info) == expected_columns
            and row_mismatches == 0
        )

        reports["preservation"].append({
            "Table_Name": table,
            "Business_Table":
                table in business_tables,
            "Expected_Records": expected_count,
            "Original_Records": source_count,
            "Development_Records": development_count,
            "Expected_Columns": expected_columns,
            "Original_Columns": len(source_info),
            "Development_Columns":
                len(development_info),
            "Schema_Preserved": schema_preserved,
            "Row_Mismatches": row_mismatches,
            "Validation_Passed": passed
        })

        if not passed:

            issue(
                "Critical",
                f"Business data preservation failed: {table}"
            )

    check(
        "Business records preserved",
        EXPECTED_BUSINESS_RECORDS,
        validated_business_records
    )

    check(
        "Business columns preserved",
        EXPECTED_BUSINESS_COLUMNS,
        validated_business_columns
    )

    check(
        "All original tables preserved",
        True,
        all(
            row["Validation_Passed"]
            for row in reports["preservation"]
        ),
        fatal=True
    )


    # ========================================================
    # 9. INDEPENDENT ACCOUNT CLASSIFICATION
    # ========================================================

    phase = "Account mapping validation"

    mapping = pd.read_csv(
        ACCOUNT_MAPPING,
        dtype=str,
        keep_default_na=False
    )

    check(
        "Account mapping count",
        EXPECTED_ACCOUNTS,
        len(mapping),
        fatal=True
    )

    check(
        "Unique account mapping identifiers",
        EXPECTED_ACCOUNTS,
        mapping["AccountID"].nunique(),
        fatal=True
    )

    mapping_lookup = {
        row["AccountID"]: row
        for row in mapping.to_dict(
            orient="records"
        )
    }

    accounts = {}

    expected_account_view = {}

    for row in source.execute(
        "SELECT * FROM Account"
    ):

        account = dict(row)

        account_id = account["AccountID"]

        mapped = mapping_lookup.get(
            account_id
        )

        if mapped is None:

            raise RuntimeError(
                f"Missing account mapping: {account_id}"
            )

        category = account_category(
            account["AccountType"],
            account["AccountSubType"]
        )

        if category is None:

            raise RuntimeError(
                "Unrecognised account classification: "
                f"{account_id}, "
                f"{account['AccountType']}, "
                f"{account['AccountSubType']}"
            )

        statement = financial_statement(
            account["AccountType"],
            category
        )

        if (
            category
            != mapped["Financial_Category"]
        ):

            issue(
                "Critical",
                f"Account category disagreement: {account_id}"
            )

        if (
            statement
            != mapped["Financial_Statement"]
        ):

            issue(
                "Critical",
                f"Financial statement disagreement: {account_id}"
            )

        identity_fields = [
            "AccountNumber",
            "AccountName",
            "AccountType",
            "AccountSubType",
            "NormalBalance"
        ]

        consistent = all(
            str(
                account[field]
                if account[field] is not None
                else ""
            )
            == mapped[field]
            for field in identity_fields
        )

        if not consistent:

            issue(
                "Critical",
                f"Account identity disagreement: {account_id}"
            )

        account["FinancialCategory"] = category

        account["FinancialStatement"] = statement

        account["ManagementExpenseCategory"] = (
            mapped["Management_Expense_Category"]
        )

        accounts[account_id] = account

        expected_account_view[
            (account_id,)
        ] = {
            "AccountNumber":
                account["AccountNumber"],

            "AccountName":
                account["AccountName"],

            "AccountType":
                account["AccountType"],

            "AccountSubType":
                account["AccountSubType"],

            "NormalBalance":
                account["NormalBalance"],

            "ParentAccountID":
                account["ParentAccountID"],

            "IsActive":
                account["IsActive"],

            "FinancialCategory":
                category,

            "FinancialStatement":
                statement,

            "ManagementExpenseCategory":
                account["ManagementExpenseCategory"],

            "MappingConsistent":
                int(consistent)
        }

    check(
        "Original account records",
        EXPECTED_ACCOUNTS,
        len(accounts)
    )

    compare_grouped_view(
        "vw_fin_account_mapping",
        expected_account_view,
        ["AccountID"],
        "accounts"
    )


    # ========================================================
    # 10. JOURNAL CLASSIFICATION VALIDATION
    # ========================================================

    phase = "Journal classification validation"

    journals = {}

    expected_journal_view = {}

    journal_type_counts = Counter()

    for row in source.execute(
        "SELECT * FROM JournalEntry"
    ):

        journal = dict(row)

        journal_id = journal[
            "JournalEntryID"
        ]

        classification = (
            journal_classification(
                journal["EntryType"]
            )
        )

        journal[
            "JournalClassification"
        ] = classification

        journals[journal_id] = journal

        journal_type_counts[
            classification
        ] += 1

        expected_journal_view[
            (journal_id,)
        ] = {
            "EntryNumber":
                journal["EntryNumber"],

            "PostingDate":
                journal["PostingDate"],

            "EntryType":
                journal["EntryType"],

            "Description":
                journal["Description"],

            "TotalAmount":
                journal["TotalAmount"],

            "JournalClassification":
                classification
        }

    check(
        "Original journal records",
        EXPECTED_JOURNALS,
        len(journals)
    )

    check(
        "Opening journals",
        EXPECTED_OPENING_JOURNALS,
        journal_type_counts["Opening"]
    )

    check(
        "Closing journals",
        EXPECTED_CLOSING_JOURNALS,
        journal_type_counts["Closing"]
    )

    check(
        "Ordinary journals",
        EXPECTED_ORDINARY_JOURNALS,
        journal_type_counts["Ordinary"]
    )

    compare_grouped_view(
        "vw_fin_journal_classification",
        expected_journal_view,
        ["JournalEntryID"],
        "ledger"
    )


    # ========================================================
    # 11. COST CENTRE REFERENCE
    # ========================================================

    phase = "Cost centre reference validation"

    cost_centres = {
        row["CostCenterID"]: dict(row)
        for row in source.execute(
            "SELECT * FROM CostCenter"
        )
    }

    cost_columns = {
        row[1]
        for row in source.execute(
            'PRAGMA table_info("CostCenter")'
        )
    }

    cost_name_field = next(
        (
            column
            for column in [
                "CostCenterName",
                "Name",
                "CostCenterDescription",
                "Description"
            ]
            if column in cost_columns
        ),
        "CostCenterID"
    )

    log(
        f"Cost centre name field: {cost_name_field}"
    )


    # ========================================================
    # 12. INDEPENDENT GENERAL LEDGER RECONCILIATION
    # ========================================================

    phase = "General ledger reconciliation"

    source_query = """
        SELECT *
        FROM GLEntry
        ORDER BY GLEntryID
    """

    view_query = """
        SELECT *
        FROM vw_fin_general_ledger
        ORDER BY GLEntryID
    """

    actual_ledger_count = 0

    actual_debit_total = 0
    actual_credit_total = 0

    ledger_mismatches = 0

    ledger_mismatch_examples = 0

    monetary_conversion_mismatches = 0

    actual_classification = Counter()

    log(
        "Beginning independent transaction-level reconciliation"
    )

    for raw_row, view_row in zip_longest(
        read_rows(source, source_query),
        read_rows(development, view_query),
        fillvalue=sentinel
    ):

        if view_row is not sentinel:

            actual_ledger_count += 1

            actual = dict(view_row)

            actual_debit_total += (
                actual["DebitMinor"]
            )

            actual_credit_total += (
                actual["CreditMinor"]
            )

            actual_classification[
                actual["TransactionClassification"]
            ] += 1

        else:

            actual = None

        if raw_row is sentinel:

            ledger_mismatches += 1

            continue

        raw = dict(raw_row)

        source_ledger_count += 1

        ledger_id = raw["GLEntryID"]

        debit = exact_minor(
            raw["Debit"]
        )

        credit = exact_minor(
            raw["Credit"]
        )

        if debit < 0 or credit < 0:

            issue(
                "Critical",
                f"Negative debit or credit: {ledger_id}"
            )

        source_debit_total += debit

        source_credit_total += credit

        net = debit - credit

        year = raw["FiscalYear"]

        period = raw["FiscalPeriod"]

        posting_date = raw["PostingDate"]

        account_id = raw["AccountID"]

        account = accounts.get(
            account_id
        )

        if account is None:

            unmatched_accounts += 1

            raise RuntimeError(
                f"Unmatched ledger account: {account_id}"
            )

        category = account[
            "FinancialCategory"
        ]

        journal = None

        journal_related = (
            raw["SourceDocumentType"]
            == "JournalEntry"
            or raw["VoucherType"]
            == "JournalEntry"
        )

        classification = "Ordinary"

        if journal_related:

            journal = journals.get(
                raw["SourceDocumentID"]
            )

            if journal is None:

                unmatched_journals += 1

                classification = (
                    "Unmatched Journal"
                )

            else:

                classification = journal[
                    "JournalClassification"
                ]

                journal_id = journal[
                    "JournalEntryID"
                ]

                journal_links.add(
                    journal_id
                )

                if (
                    posting_date
                    != journal["PostingDate"]
                ):

                    journal_date_mismatches += 1

                if (
                    raw["VoucherNumber"]
                    != journal["EntryNumber"]
                ):

                    journal_number_mismatches += 1

                balance = journal_balances.setdefault(
                    journal_id,
                    {
                        "DebitMinor": 0,
                        "CreditMinor": 0,
                        "LedgerRecordCount": 0
                    }
                )

                balance["DebitMinor"] += debit

                balance["CreditMinor"] += credit

                balance["LedgerRecordCount"] += 1

        ledger_classification[
            classification
        ] += 1

        cost_id = raw["CostCenterID"]

        if cost_id is None:

            cost_name = "Unallocated"

            unallocated_rows += 1

        elif cost_id not in cost_centres:

            cost_name = "Unmatched cost centre"

            unmatched_cost_centres += 1

        else:

            cost_name = cost_centres[
                cost_id
            ].get(cost_name_field)

            if cost_name is None:

                cost_name = cost_id

        expected = {
            "GLEntryID": ledger_id,

            "PostingDate": posting_date,

            "FiscalYear": year,

            "FiscalPeriod": period,

            "AccountID": account_id,

            "AccountNumber":
                account["AccountNumber"],

            "AccountName":
                account["AccountName"],

            "AccountType":
                account["AccountType"],

            "AccountSubType":
                account["AccountSubType"],

            "NormalBalance":
                account["NormalBalance"],

            "FinancialCategory":
                category,

            "FinancialStatement":
                account["FinancialStatement"],

            "ManagementExpenseCategory":
                account["ManagementExpenseCategory"],

            "CostCenterID": cost_id,

            "CostCenterName": cost_name,

            "VoucherType":
                raw["VoucherType"],

            "VoucherNumber":
                raw["VoucherNumber"],

            "SourceDocumentType":
                raw["SourceDocumentType"],

            "SourceDocumentID":
                raw["SourceDocumentID"],

            "SourceLineID":
                raw["SourceLineID"],

            "JournalEntryID":
                journal["JournalEntryID"]
                if journal else None,

            "EntryType":
                journal["EntryType"]
                if journal else None,

            "TransactionClassification":
                classification,

            "OriginalDebit":
                raw["Debit"],

            "OriginalCredit":
                raw["Credit"],

            "DebitMinor": debit,

            "CreditMinor": credit,

            "Description":
                raw["Description"]
        }

        differences = []

        if actual is None:

            differences.append(
                "Missing ledger record"
            )

        else:

            for field, expected_value in expected.items():

                if (
                    field not in actual
                    or not same_value(
                        expected_value,
                        actual[field],
                        field
                    )
                ):

                    differences.append(
                        field
                    )

            if (
                debit != actual["DebitMinor"]
                or credit != actual["CreditMinor"]
                or type(actual["DebitMinor"]) is not int
                or type(actual["CreditMinor"]) is not int
            ):

                monetary_conversion_mismatches += 1

                if not differences:

                    differences.append(
                        "Monetary storage type"
                    )

        if differences:

            ledger_mismatches += 1

            if ledger_mismatch_examples < 100:

                reports["ledger"].append({
                    "Record_Type":
                        "Ledger mismatch",

                    "GLEntryID":
                        ledger_id,

                    "Differing_Fields":
                        "; ".join(differences),

                    "Validation_Passed":
                        False
                })

                ledger_mismatch_examples += 1


        # ----------------------------------------------------
        # Independent account activity
        # ----------------------------------------------------

        account_key = (
            year,
            period,
            account_id
        )

        activity = account_activity.setdefault(
            account_key,
            {
                "AccountNumber":
                    account["AccountNumber"],

                "AccountName":
                    account["AccountName"],

                "AccountType":
                    account["AccountType"],

                "AccountSubType":
                    account["AccountSubType"],

                "FinancialCategory":
                    category,

                "LedgerRecordCount": 0,

                "TotalDebitMinor": 0,

                "TotalCreditMinor": 0,

                "NetDebitMovementMinor": 0,

                "OpeningMovementMinor": 0,

                "ClosingMovementMinor": 0,

                "OrdinaryMovementMinor": 0
            }
        )

        activity["LedgerRecordCount"] += 1

        activity["TotalDebitMinor"] += debit

        activity["TotalCreditMinor"] += credit

        activity["NetDebitMovementMinor"] += net

        movement_field = (
            f"{classification}MovementMinor"
        )

        if movement_field in activity:

            activity[movement_field] += net


        # ----------------------------------------------------
        # Independent monthly trial balance
        # ----------------------------------------------------

        month_key = (
            year,
            period
        )

        trial = monthly_trial.setdefault(
            month_key,
            {
                "LedgerRecordCount": 0,

                "TotalDebitMinor": 0,

                "TotalCreditMinor": 0,

                "BalanceDifferenceMinor": 0,

                "PeriodBalanced": 0,

                "BalanceScope":
                    "Monthly ledger movement"
            }
        )

        trial["LedgerRecordCount"] += 1

        trial["TotalDebitMinor"] += debit

        trial["TotalCreditMinor"] += credit

        trial["BalanceDifferenceMinor"] += net


        # ----------------------------------------------------
        # Independent monthly income statement
        # ----------------------------------------------------

        income = monthly_income.setdefault(
            month_key,
            income_template()
        )

        update_dates(
            income,
            posting_date
        )

        if (
            classification == "Ordinary"
            and category in INCOME_CATEGORY_FIELDS
        ):

            field, sign = (
                INCOME_CATEGORY_FIELDS[category]
            )

            income[field] += net * sign


        # ----------------------------------------------------
        # Independent cost centre expenses
        # ----------------------------------------------------

        if (
            classification == "Ordinary"
            and category in (
                "Operating Expenses",
                "Cost of Goods Sold"
            )
        ):

            cost_key = (
                year,
                period,
                cost_id,
                cost_name
            )

            expense = (
                cost_centre_expenses.setdefault(
                    cost_key,
                    {
                        "LedgerRecordCount": 0,

                        "OperatingExpensesMinor": 0,

                        "COGSMinor": 0,

                        "CombinedOperatingCostsMinor": 0
                    }
                )
            )

            expense["LedgerRecordCount"] += 1

            if category == "Operating Expenses":

                expense[
                    "OperatingExpensesMinor"
                ] += net

            else:

                expense["COGSMinor"] += net

            expense[
                "CombinedOperatingCostsMinor"
            ] += net


        # ----------------------------------------------------
        # Recorded retained earnings transfers
        # ----------------------------------------------------

        if (
            journal is not None
            and journal["EntryType"]
            == EARNINGS_TRANSFER_TYPE
            and str(account["AccountNumber"])
            == "3030"
        ):

            earnings_transfers[year] += (
                credit - debit
            )

            earnings_journal_ids[year].add(
                journal["JournalEntryID"]
            )

        if (
            source_ledger_count
            % PROGRESS_INTERVAL == 0
        ):

            log(
                "General ledger progress: "
                f"{source_ledger_count:,}/"
                f"{EXPECTED_LEDGER_RECORDS:,}"
            )

    register_view_result(
        "vw_fin_general_ledger",
        source_ledger_count,
        actual_ledger_count,
        ledger_mismatches
    )

    check(
        "Original general ledger records",
        EXPECTED_LEDGER_RECORDS,
        source_ledger_count
    )

    check(
        "Original exact debit total",
        EXPECTED_LEDGER_MINOR,
        source_debit_total
    )

    check(
        "Original exact credit total",
        EXPECTED_LEDGER_MINOR,
        source_credit_total
    )

    check(
        "View exact debit total",
        source_debit_total,
        actual_debit_total
    )

    check(
        "View exact credit total",
        source_credit_total,
        actual_credit_total
    )

    check(
        "Original ledger balance",
        0,
        source_debit_total
        - source_credit_total
    )

    check(
        "View ledger balance",
        0,
        actual_debit_total
        - actual_credit_total
    )

    check(
        "Monetary conversion mismatches",
        0,
        monetary_conversion_mismatches
    )

    check(
        "Opening ledger records",
        EXPECTED_OPENING_LEDGER_ROWS,
        ledger_classification["Opening"]
    )

    check(
        "Closing ledger records",
        EXPECTED_CLOSING_LEDGER_ROWS,
        ledger_classification["Closing"]
    )

    check(
        "Ledger classifications preserved",
        dict(ledger_classification),
        dict(actual_classification)
    )

    check(
        "Unmatched journal records",
        0,
        unmatched_journals
    )

    check(
        "Unmatched account records",
        0,
        unmatched_accounts
    )

    check(
        "Unmatched cost centre records",
        0,
        unmatched_cost_centres
    )

    check(
        "Unallocated cost centre records",
        EXPECTED_UNALLOCATED_ROWS,
        unallocated_rows
    )

    check(
        "Journal posting date mismatches",
        0,
        journal_date_mismatches
    )

    check(
        "Journal voucher number mismatches",
        0,
        journal_number_mismatches
    )

    check(
        "Distinct journals linked to ledger",
        EXPECTED_JOURNALS,
        len(journal_links)
    )

    check(
        "Journal-linked ledger records",
        EXPECTED_JOURNAL_LEDGER_ROWS,
        sum(
            row["LedgerRecordCount"]
            for row in journal_balances.values()
        )
    )

    unbalanced_journals = sum(
        1
        for row in journal_balances.values()
        if (
            row["DebitMinor"]
            != row["CreditMinor"]
        )
    )

    check(
        "Unbalanced individual journals",
        0,
        unbalanced_journals
    )

    for measure, expected_value, actual_value in [
        (
            "Ledger records",
            source_ledger_count,
            actual_ledger_count
        ),
        (
            "Total debit minor",
            source_debit_total,
            actual_debit_total
        ),
        (
            "Total credit minor",
            source_credit_total,
            actual_credit_total
        ),
        (
            "Net ledger movement minor",
            source_debit_total - source_credit_total,
            actual_debit_total - actual_credit_total
        )
    ]:

        reports["ledger"].append({
            "Record_Type":
                "Ledger reconciliation",

            "Measure":
                measure,

            "Original_Value":
                expected_value,

            "View_Value":
                actual_value,

            "Difference":
                actual_value - expected_value,

            "Validation_Passed":
                expected_value == actual_value
        })


    # ========================================================
    # 13. ACCOUNT ACTIVITY VALIDATION
    # ========================================================

    phase = "Account activity validation"

    check(
        "Independent account-period groups",
        EXPECTED_ACCOUNT_PERIODS,
        len(account_activity)
    )

    compare_grouped_view(
        "vw_fin_account_activity",
        account_activity,
        [
            "FiscalYear",
            "FiscalPeriod",
            "AccountID"
        ],
        "accounts"
    )

    check(
        "Account activity debit reconciliation",
        source_debit_total,
        sum(
            row["TotalDebitMinor"]
            for row in account_activity.values()
        )
    )

    check(
        "Account activity credit reconciliation",
        source_credit_total,
        sum(
            row["TotalCreditMinor"]
            for row in account_activity.values()
        )
    )

    activity_movement_mismatches = sum(
        1
        for row in account_activity.values()
        if (
            row["NetDebitMovementMinor"]
            != (
                row["OpeningMovementMinor"]
                + row["ClosingMovementMinor"]
                + row["OrdinaryMovementMinor"]
            )
        )
    )

    check(
        "Account movement classification differences",
        0,
        activity_movement_mismatches
    )


    # ========================================================
    # 14. MONTHLY TRIAL BALANCE VALIDATION
    # ========================================================

    phase = "Monthly trial balance validation"

    for record in monthly_trial.values():

        record["PeriodBalanced"] = int(
            record["BalanceDifferenceMinor"] == 0
        )

    check(
        "Independent monthly trial balance groups",
        EXPECTED_MONTHLY_PERIODS,
        len(monthly_trial)
    )

    check(
        "Unbalanced monthly periods",
        0,
        sum(
            1
            for row in monthly_trial.values()
            if not row["PeriodBalanced"]
        )
    )

    compare_grouped_view(
        "vw_fin_monthly_trial_balance",
        monthly_trial,
        [
            "FiscalYear",
            "FiscalPeriod"
        ],
        "trial"
    )


    # ========================================================
    # 15. MONTHLY INCOME STATEMENT VALIDATION
    # ========================================================

    phase = "Monthly income statement validation"

    monthly_income = {
        key: calculate_income_statement(record)
        for key, record in monthly_income.items()
    }

    check(
        "Independent monthly income statements",
        EXPECTED_MONTHLY_PERIODS,
        len(monthly_income)
    )

    compare_grouped_view(
        "vw_fin_monthly_income_statement",
        monthly_income,
        [
            "FiscalYear",
            "FiscalPeriod"
        ],
        "monthly"
    )


    # ========================================================
    # 16. ANNUAL INCOME STATEMENT VALIDATION
    # ========================================================

    phase = "Annual income statement validation"

    annual_base = {}

    annual_periods = defaultdict(set)

    for (year, period), record in monthly_income.items():

        annual_periods[year].add(
            period
        )

        annual_record = annual_base.setdefault(
            year,
            income_template()
        )

        for field in BASE_INCOME_FIELDS:

            annual_record[field] += (
                record[field]
            )

        update_dates(
            annual_record,
            record["FirstPostingDate"]
        )

        update_dates(
            annual_record,
            record["LastPostingDate"]
        )

    for year, record in annual_base.items():

        annual_record = (
            calculate_income_statement(
                record
            )
        )

        observed_periods = len(
            annual_periods[year]
        )

        annual_record[
            "ObservedReportingPeriods"
        ] = observed_periods

        annual_record["PeriodCoverage"] = (
            "12 periods observed"
            if observed_periods == 12
            else "Partial year coverage"
        )

        annual_income[
            (year,)
        ] = annual_record

    check(
        "Independent annual reporting groups",
        EXPECTED_ANNUAL_PERIODS,
        len(annual_income)
    )

    compare_grouped_view(
        "vw_fin_annual_income_statement",
        annual_income,
        ["FiscalYear"],
        "annual"
    )

    for field in ALL_INCOME_FIELDS:

        monthly_total = sum(
            row[field]
            for row in monthly_income.values()
        )

        annual_total = sum(
            row[field]
            for row in annual_income.values()
        )

        check(
            f"Monthly-to-annual reconciliation: {field}",
            monthly_total,
            annual_total
        )


    # ========================================================
    # 17. ANNUAL EARNINGS RECONCILIATION
    # ========================================================

    phase = "Annual earnings reconciliation"

    check(
        "Recorded earnings transfer journals",
        3,
        sum(
            len(ids)
            for ids in earnings_journal_ids.values()
        )
    )

    check(
        "Recorded earnings transfer total",
        EXPECTED_EARNINGS_TRANSFER,
        sum(
            earnings_transfers.values()
        )
    )

    for (year,), record in sorted(
        annual_income.items()
    ):

        calculated_profit = record[
            "ProfitBeforeTaxMinor"
        ]

        recorded_transfer = (
            earnings_transfers.get(year)
        )

        difference = None

        if recorded_transfer is None:

            status = (
                "No recorded earnings transfer"
            )

        else:

            difference = (
                calculated_profit
                - recorded_transfer
            )

            if difference == 0:

                status = (
                    "Exact numerical agreement"
                )

            else:

                status = (
                    "Accounting review required"
                )

                issue(
                    "Review",
                    f"Fiscal year {year}: "
                    "calculated profit before tax differs "
                    "from recorded retained earnings transfer "
                    f"by {major_units(difference)}."
                )

        reports["earnings"].append({
            "FiscalYear": year,

            "ObservedReportingPeriods":
                record["ObservedReportingPeriods"],

            "PeriodCoverage":
                record["PeriodCoverage"],

            "CalculatedProfitBeforeTaxMinor":
                calculated_profit,

            "CalculatedProfitBeforeTax":
                major_units(calculated_profit),

            "RecordedEarningsTransferMinor":
                recorded_transfer,

            "RecordedEarningsTransfer":
                (
                    major_units(recorded_transfer)
                    if recorded_transfer is not None
                    else None
                ),

            "DifferenceMinor":
                difference,

            "Difference":
                (
                    major_units(difference)
                    if difference is not None
                    else None
                ),

            "ReconciliationStatus":
                status,

            "BusinessDefinitionConfirmed":
                False
        })


    # ========================================================
    # 18. COST CENTRE EXPENSE VALIDATION
    # ========================================================

    phase = "Cost centre expense validation"

    compare_grouped_view(
        "vw_fin_cost_centre_expenses",
        cost_centre_expenses,
        [
            "FiscalYear",
            "FiscalPeriod",
            "CostCenterID",
            "CostCenterName"
        ],
        "cost"
    )

    cost_by_month = defaultdict(
        lambda: {
            "OperatingExpensesMinor": 0,
            "COGSMinor": 0
        }
    )

    for key, record in cost_centre_expenses.items():

        year, period, _, _ = key

        month_key = (
            year,
            period
        )

        cost_by_month[month_key][
            "OperatingExpensesMinor"
        ] += record["OperatingExpensesMinor"]

        cost_by_month[month_key][
            "COGSMinor"
        ] += record["COGSMinor"]

    cost_reconciliation_failures = 0

    for month_key, income in monthly_income.items():

        costs = cost_by_month.get(
            month_key,
            {
                "OperatingExpensesMinor": 0,
                "COGSMinor": 0
            }
        )

        for field in [
            "OperatingExpensesMinor",
            "COGSMinor"
        ]:

            if costs[field] != income[field]:

                cost_reconciliation_failures += 1

                issue(
                    "Critical",
                    f"Cost centre reconciliation mismatch: "
                    f"{month_key}, {field}"
                )

    check(
        "Cost centre monthly reconciliation failures",
        0,
        cost_reconciliation_failures
    )

    check(
        "Total operating expenses reconciliation",
        sum(
            row["OperatingExpensesMinor"]
            for row in monthly_income.values()
        ),
        sum(
            row["OperatingExpensesMinor"]
            for row in cost_centre_expenses.values()
        )
    )

    check(
        "Total cost of goods sold reconciliation",
        sum(
            row["COGSMinor"]
            for row in monthly_income.values()
        ),
        sum(
            row["COGSMinor"]
            for row in cost_centre_expenses.values()
        )
    )


    # ========================================================
    # 19. BUSINESS REVIEW REQUIREMENTS
    # ========================================================

    phase = "Business interpretation review"

    issue(
        "Review",
        "Financial reporting currency remains unconfirmed."
    )

    issue(
        "Review",
        "Financial account categories and management expense "
        "classifications remain provisional."
    )

    issue(
        "Review",
        "Budget and BudgetLine reconciliation remains unresolved. "
        "Budget variance is not certified."
    )

    issue(
        "Review",
        "Annual period coverage represents observed fiscal periods, "
        "not independently confirmed complete fiscal years."
    )

    issue(
        "Review",
        "Calculated profit before tax has not been independently "
        "approved as an accounting reporting measure."
    )

    issue(
        "Review",
        "Monthly trial balance represents monthly ledger movements, "
        "not cumulative account closing balances."
    )

    issue(
        "Review",
        "JournalEntry.TotalAmount is preserved but its accounting "
        "definition has not been independently reconciled."
    )


    # ========================================================
    # 20. FINAL TECHNICAL CONTROLS
    # ========================================================

    phase = "Final technical controls"

    check(
        "All eight financial views independently validated",
        sorted(VIEW_NAMES),
        sorted(validated_views)
    )

    check(
        "Original connection data changes",
        0,
        source.total_changes
    )

    check(
        "Development connection data changes",
        0,
        development.total_changes
    )

    check(
        "Signed 64-bit financial aggregation safety",
        True,
        (
            source_debit_total
            + source_credit_total
            <= 2**63 - 1
        )
    )

    execution_completed = True


# ============================================================
# 21. EXCEPTION HANDLING
# ============================================================

except KeyboardInterrupt:

    issue(
        "Critical",
        "Validation interrupted by the user."
    )

except Exception as error:

    issue(
        "Critical",
        f"{type(error).__name__}: {error}"
    )

    log(
        traceback.format_exc()
    )


# ============================================================
# 22. DATABASE PROTECTION VERIFICATION
# ============================================================

finally:

    phase = "Final database protection"

    for label, connection in [
        ("Original", source),
        ("Development", development)
    ]:

        if connection is not None:

            try:

                connection.rollback()

                connection.close()

                log(
                    f"{label} read-only connection closed."
                )

            except Exception as error:

                issue(
                    "Critical",
                    f"Connection closure failure: "
                    f"{label}: {error}"
                )

    try:

        if SOURCE_DATABASE.is_file():

            source_hash_after = sha256_file(
                SOURCE_DATABASE
            )

        if DEV_DATABASE.is_file():

            development_hash_after = sha256_file(
                DEV_DATABASE
            )

        source_unchanged = (
            source_hash_before is not None
            and source_hash_before
            == source_hash_after
            == EXPECTED_SOURCE_HASH
        )

        development_unchanged = (
            development_hash_before is not None
            and development_hash_before
            == development_hash_after
        )

        check(
            "Original database unchanged",
            True,
            source_unchanged
        )

        check(
            "Development database unchanged",
            True,
            development_unchanged
        )

        check(
            "Final original database sidecars",
            [],
            check_sidecars(
                SOURCE_DATABASE
            )
        )

        check(
            "Final development database sidecars",
            [],
            check_sidecars(
                DEV_DATABASE
            )
        )

    except Exception as error:

        issue(
            "Critical",
            f"Final checksum verification failed: {error}"
        )


# ============================================================
# 23. FINAL VALIDATION ASSESSMENT
# ============================================================

passed_controls = sum(
    1
    for control in controls
    if control["Passed"]
)

failed_controls = (
    len(controls)
    - passed_controls
)

critical_exceptions = sum(
    1
    for exception in exceptions
    if exception["Priority"] == "Critical"
)

review_exceptions = sum(
    1
    for exception in exceptions
    if exception["Priority"] == "Review"
)

financial_validation_passed = (
    execution_completed
    and failed_controls == 0
    and critical_exceptions == 0
    and len(validated_views) == 8
    and source_unchanged
    and development_unchanged
)

validation_success_rate = (
    100 * passed_controls / len(controls)
    if controls else 0
)


# ============================================================
# 24. EXPORT VALIDATION REPORTS
# ============================================================

phase = "Report generation"

EMPTY_REPORT_COLUMNS = {
    "views": [
        "View_Name",
        "Expected_Record_Count",
        "Actual_Record_Count",
        "Record_Count_Difference",
        "Mismatch_Count",
        "Validation_Passed",
        "Business_Approval"
    ],

    "ledger": [
        "Record_Type",
        "Measure",
        "Original_Value",
        "View_Value",
        "Difference",
        "Validation_Passed"
    ],

    "accounts": [
        "FiscalYear",
        "FiscalPeriod",
        "AccountID",
        "Validation_Passed"
    ],

    "trial": [
        "FiscalYear",
        "FiscalPeriod",
        "Validation_Passed"
    ],

    "monthly": [
        "FiscalYear",
        "FiscalPeriod",
        "Validation_Passed"
    ],

    "annual": [
        "FiscalYear",
        "Validation_Passed"
    ],

    "earnings": [
        "FiscalYear",
        "ReconciliationStatus",
        "BusinessDefinitionConfirmed"
    ],

    "cost": [
        "FiscalYear",
        "FiscalPeriod",
        "CostCenterID",
        "CostCenterName",
        "Validation_Passed"
    ],

    "preservation": [
        "Table_Name",
        "Expected_Records",
        "Original_Records",
        "Development_Records",
        "Row_Mismatches",
        "Validation_Passed"
    ],

    "controls": [
        "Phase",
        "Validation_Control",
        "Expected_Result",
        "Actual_Result",
        "Passed"
    ],

    "exceptions": [
        "Phase",
        "Priority",
        "Issue"
    ]
}

for report_name, filename in OUTPUT_FILES.items():

    path = VALIDATION / filename

    records = reports[report_name]

    if records:

        # Use object dtype to avoid coercing nullable integer
        # financial amounts to floating-point values.

        dataframe = pd.DataFrame(
            records,
            dtype=object
        )

    else:

        dataframe = pd.DataFrame(
            columns=EMPTY_REPORT_COLUMNS[
                report_name
            ]
        )

    temporary_path = path.with_suffix(
        ".csv.tmp"
    )

    dataframe.to_csv(
        temporary_path,
        index=False,
        encoding="utf-8-sig"
    )

    os.replace(
        temporary_path,
        path
    )

    log(
        f"Report saved: {filename}"
    )


# ============================================================
# 25. EXECUTIVE FINANCIAL VALIDATION SUMMARY
# ============================================================

summary = []

summary.append("=" * 70)

summary.append(
    "ENTERPRISE BUSINESS HEALTH INTELLIGENCE"
)

summary.append(
    "INDEPENDENT FINANCIAL VIEW VALIDATION"
)

summary.append(
    "STAGE 4.7.2.3.2C"
)

summary.append("=" * 70)

summary.append(
    f"Run ID: {RUN_ID}"
)

summary.append(
    f"Original database: {SOURCE_DATABASE}"
)

summary.append(
    f"Development database: {DEV_DATABASE}"
)

summary.append("")

summary.append(
    "DATABASE PROTECTION"
)

summary.append("-" * 70)

summary.append(
    f"Original checksum before: {source_hash_before}"
)

summary.append(
    f"Original checksum after: {source_hash_after}"
)

summary.append(
    f"Development checksum before: {development_hash_before}"
)

summary.append(
    f"Development checksum after: {development_hash_after}"
)

summary.append(
    f"Original database unchanged: {source_unchanged}"
)

summary.append(
    f"Development database unchanged: {development_unchanged}"
)

summary.append("")

summary.append(
    "ENTERPRISE DATA PRESERVATION"
)

summary.append("-" * 70)

summary.append(
    f"Business records assessed: "
    f"{validated_business_records:,}"
)

summary.append(
    f"Business columns assessed: "
    f"{validated_business_columns:,}"
)

summary.append(
    f"Total tables compared: "
    f"{len(reports['preservation'])}"
)

summary.append(
    f"Tables passing preservation checks: "
    f"{sum(row['Validation_Passed'] for row in reports['preservation'])}"
)

summary.append("")

summary.append(
    "GENERAL LEDGER RECONCILIATION"
)

summary.append("-" * 70)

summary.append(
    f"General ledger records: "
    f"{source_ledger_count:,}"
)

summary.append(
    f"Exact total debit: "
    f"{major_units(source_debit_total)}"
)

summary.append(
    f"Exact total credit: "
    f"{major_units(source_credit_total)}"
)

summary.append(
    f"Ledger balance difference: "
    f"{major_units(source_debit_total - source_credit_total)}"
)

summary.append(
    f"Opening ledger records: "
    f"{ledger_classification['Opening']}"
)

summary.append(
    f"Closing ledger records: "
    f"{ledger_classification['Closing']}"
)

summary.append(
    f"Ordinary ledger records: "
    f"{ledger_classification['Ordinary']}"
)

summary.append(
    f"Unallocated cost centre records: "
    f"{unallocated_rows}"
)

summary.append(
    f"Unmatched journals: "
    f"{unmatched_journals}"
)

summary.append("")

summary.append(
    "FINANCIAL VIEW VALIDATION"
)

summary.append("-" * 70)

if reports["views"]:

    summary.append(
        pd.DataFrame(
            reports["views"]
        ).to_string(index=False)
    )

else:

    summary.append(
        "No financial views fully assessed."
    )

summary.append("")

summary.append(
    "PROVISIONAL ANNUAL FINANCIAL RESULTS"
)

summary.append("-" * 70)

for (year,), record in sorted(
    annual_income.items()
):

    summary.append(
        f"Fiscal year: {year}"
    )

    summary.append(
        f"Observed periods: "
        f"{record['ObservedReportingPeriods']}"
    )

    summary.append(
        f"Coverage: "
        f"{record['PeriodCoverage']}"
    )

    summary.append(
        f"Net revenue: "
        f"{major_units(record['NetRevenueMinor'])}"
    )

    summary.append(
        f"Cost of goods sold: "
        f"{major_units(record['COGSMinor'])}"
    )

    summary.append(
        f"Gross profit: "
        f"{major_units(record['GrossProfitMinor'])}"
    )

    summary.append(
        f"Operating expenses: "
        f"{major_units(record['OperatingExpensesMinor'])}"
    )

    summary.append(
        f"Operating profit: "
        f"{major_units(record['OperatingProfitMinor'])}"
    )

    summary.append(
        f"Calculated profit before tax: "
        f"{major_units(record['ProfitBeforeTaxMinor'])}"
    )

    gross_margin = record[
        "GrossProfitMarginPct"
    ]

    operating_margin = record[
        "OperatingProfitMarginPct"
    ]

    summary.append(
        "Gross profit margin: "
        + (
            f"{gross_margin:.4f}%"
            if gross_margin is not None
            else "Not applicable"
        )
    )

    summary.append(
        "Operating profit margin: "
        + (
            f"{operating_margin:.4f}%"
            if operating_margin is not None
            else "Not applicable"
        )
    )

    summary.append(
        "Reporting currency: Unconfirmed"
    )

    summary.append("")

summary.append(
    "ANNUAL EARNINGS RECONCILIATION"
)

summary.append("-" * 70)

if reports["earnings"]:

    summary.append(
        pd.DataFrame(
            reports["earnings"]
        ).to_string(index=False)
    )

else:

    summary.append(
        "Annual earnings reconciliation not completed."
    )

summary.append("")

summary.append(
    "VALIDATION EXCEPTIONS"
)

summary.append("-" * 70)

if exceptions:

    for exception in exceptions:

        summary.append(
            f"[{exception['Priority']}] "
            f"{exception['Phase']}: "
            f"{exception['Issue']}"
        )

else:

    summary.append(
        "No exceptions identified."
    )

summary.append("")

summary.append("=" * 70)

summary.append(
    "FINAL INDEPENDENT FINANCIAL VALIDATION ASSESSMENT"
)

summary.append("=" * 70)

summary.append(
    f"Validation controls assessed: {len(controls)}"
)

summary.append(
    f"Validation controls passed: {passed_controls}"
)

summary.append(
    f"Validation controls failed: {failed_controls}"
)

summary.append(
    f"Validation success rate: "
    f"{validation_success_rate:.2f}%"
)

summary.append(
    f"Critical exceptions: {critical_exceptions}"
)

summary.append(
    f"Review exceptions: {review_exceptions}"
)

summary.append(
    f"Financial views independently validated: "
    f"{len(validated_views)}"
)

summary.append(
    f"Account-period groups assessed: "
    f"{len(account_activity)}"
)

summary.append(
    f"Monthly reporting groups assessed: "
    f"{len(monthly_income)}"
)

summary.append(
    f"Annual reporting groups assessed: "
    f"{len(annual_income)}"
)

summary.append(
    f"Cost centre reporting groups assessed: "
    f"{len(cost_centre_expenses)}"
)

summary.append(
    f"Original database unchanged: {source_unchanged}"
)

summary.append(
    f"Development database unchanged: "
    f"{development_unchanged}"
)

summary.append(
    f"Validation execution completed: "
    f"{execution_completed}"
)

summary.append(
    f"Independent financial validation passed: "
    f"{financial_validation_passed}"
)

summary.append(
    f"Eligible for controlled promotion review: "
    f"{financial_validation_passed}"
)

summary.append(
    "Production database promotion performed: False"
)

summary.append(
    "Financial reporting currency confirmed: False"
)

summary.append(
    "Financial KPIs certified: 0"
)

summary.append(
    "Financial reporting approved: False"
)

summary.append(
    "Certification scope: Independent technical "
    "and numerical reconciliation"
)

summary.append(
    f"Completion date: "
    f"{datetime.now():%Y-%m-%d %H:%M:%S}"
)

summary_text = "\n".join(summary)

temporary_summary = SUMMARY_PATH.with_suffix(
    ".txt.tmp"
)

temporary_summary.write_text(
    summary_text,
    encoding="utf-8"
)

os.replace(
    temporary_summary,
    SUMMARY_PATH
)

print(
    "\n" + summary_text,
    flush=True
)

log(
    f"Summary saved: {SUMMARY_PATH}"
)

log(
    f"Independent financial validation passed: "
    f"{financial_validation_passed}"
)

log("=" * 70)

if not financial_validation_passed:

    raise SystemExit(1)