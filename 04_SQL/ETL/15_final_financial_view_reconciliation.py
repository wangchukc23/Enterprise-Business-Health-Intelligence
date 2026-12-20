"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
============================================================
Stage 4.7.2.6
Final Financial View Reconciliation

Script:
    15_final_financial_view_reconciliation.py

Version:
    1.0

Database access:
    READ ONLY

Purpose:
    Independent final reconciliation and technical
    certification of the Finance and Accounting
    analytical layer.

Certification limitations:
    - Not an external financial audit.
    - Not formal accounting approval.
    - Reporting currency remains unconfirmed.
    - Financial KPIs remain provisional.
    - Excel and Power BI application testing is pending.
============================================================
"""

import csv
import hashlib
import os
import re
import sqlite3
import traceback

from collections import defaultdict
from datetime import datetime, date
from decimal import Decimal, getcontext
from itertools import zip_longest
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

DOCUMENTATION = ROOT / "09_Documentation"

FINANCE_ROOT = (
    ROOT
    / "02_Data"
    / "Processed"
    / "03_Analytical_Datasets"
    / "01_Finance_Accounting"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

START_TIME = datetime.now()

EXPECTED_LEDGER_RECORDS = 815921

EXPECTED_DEBIT_MINOR = 73194990831

EXPECTED_CREDIT_MINOR = 73194990831

EXPECTED_OPENING_RECORDS = 18

EXPECTED_CLOSING_RECORDS = 134

EXPECTED_UNALLOCATED_RECORDS = 115623

EXPECTED_BUSINESS_TABLES = 82

EXPECTED_BUSINESS_RECORDS = 2270230

EXPECTED_BUSINESS_COLUMNS = 922

EXPECTED_PRIMARY_KEYS = 82

EXPECTED_FOREIGN_KEYS = 98

EXPECTED_DATASETS = 11

EXPECTED_RELATIONSHIPS = 11

EXPECTED_REVIEW_EXCEPTIONS = 12

EXPECTED_TOTAL_EXPORTED_RECORDS = 819962

UNALLOCATED_KEY = "__UNALLOCATED__"

RATIO_TOLERANCE = Decimal("0.00000001")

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

EXPECTED_COUNTS = {
    "fin_dim_account.csv": 104,
    "fin_dim_reporting_period.csv": 38,
    "fin_dim_cost_centre.csv": 11,
    "fin_fact_general_ledger.csv": 815921,
    "fin_fact_account_activity.csv": 2247,
    "fin_fact_monthly_trial_balance.csv": 38,
    "fin_fact_monthly_income_statement.csv": 38,
    "fin_fact_quarterly_income_statement.csv": 13,
    "fin_fact_annual_income_statement.csv": 4,
    "fin_fact_cost_centre_expenses.csv": 396,
    "fin_fact_management_expenses.csv": 1152
}

PRIMARY_KEYS = {
    "fin_dim_account.csv": [
        "AccountID"
    ],

    "fin_dim_reporting_period.csv": [
        "PeriodKey"
    ],

    "fin_dim_cost_centre.csv": [
        "CostCenterKey"
    ],

    "fin_fact_general_ledger.csv": [
        "GLEntryID"
    ],

    "fin_fact_account_activity.csv": [
        "AccountID",
        "PeriodKey"
    ],

    "fin_fact_monthly_trial_balance.csv": [
        "PeriodKey"
    ],

    "fin_fact_monthly_income_statement.csv": [
        "PeriodKey"
    ],

    "fin_fact_quarterly_income_statement.csv": [
        "QuarterKey"
    ],

    "fin_fact_annual_income_statement.csv": [
        "FiscalYear"
    ],

    "fin_fact_cost_centre_expenses.csv": [
        "PeriodKey",
        "CostCenterKey"
    ],

    "fin_fact_management_expenses.csv": [
        "PeriodKey",
        "CostCenterKey",
        "ManagementExpenseCategory"
    ]
}

BASE_MONEY_FIELDS = [
    "GrossRevenueMinor",
    "RevenueDeductionsMinor",
    "COGSMinor",
    "OperatingExpensesMinor",
    "OtherIncomeMinor",
    "OtherGainsLossesMinor",
    "OtherExpensesMinor"
]

MONEY_FIELDS = BASE_MONEY_FIELDS + [
    "NetRevenueMinor",
    "GrossProfitMinor",
    "OperatingProfitMinor",
    "ProfitBeforeTaxMinor"
]

RATIO_FIELDS = [
    "GrossProfitMarginPct",
    "OperatingProfitMarginPct"
]

INCOME_CATEGORY_MAPPING = {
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

VALIDATION.mkdir(
    parents=True,
    exist_ok=True
)

DOCUMENTATION.mkdir(
    parents=True,
    exist_ok=True
)

OUTPUTS = {
    "evidence":
        VALIDATION
        / "137_financial_certification_evidence_register.csv",

    "datasets":
        VALIDATION
        / "138_final_financial_dataset_validation.csv",

    "measures":
        VALIDATION
        / "139_final_financial_measure_reconciliation.csv",

    "relationships":
        VALIDATION
        / "140_final_financial_relationship_validation.csv",

    "kpis":
        VALIDATION
        / "141_financial_kpi_readiness_register.csv",

    "risks":
        VALIDATION
        / "142_financial_outstanding_risk_register.csv",

    "controls":
        VALIDATION
        / "143_final_financial_validation_controls.csv",

    "exceptions":
        VALIDATION
        / "144_final_financial_validation_exceptions.csv",

    "summary":
        VALIDATION
        / "145_final_financial_certification_summary.txt",

    "log":
        VALIDATION
        / "146_final_financial_reconciliation_execution.log"
}


# ============================================================
# 2. EXECUTION STATE
# ============================================================

phase = "Initialisation"

connection = None

controls = []

exceptions = []

evidence_register = []

dataset_validation = []

measure_reconciliation = []

relationship_validation = []

kpi_register = []

risk_register = []

dataset_paths = {}

dataset_hashes_before = {}

dataset_cache = {}

dataset_inventory = {}

dimension_keys = {}

database_hash_before = None

database_hash_after = None

certified_database_hash = None

execution_completed = False

reports_generated = False

documentation_generated = False

datasets_unchanged = False

ledger_records = 0

ledger_debit = 0

ledger_credit = 0

ledger_opening = 0

ledger_closing = 0

ledger_unallocated = 0

ledger_mismatches = 0

monetary_display_mismatches = 0

monthly_ledger = defaultdict(
    lambda: defaultdict(int)
)

account_activity = defaultdict(
    lambda: defaultdict(int)
)

monthly_income = defaultdict(
    lambda: defaultdict(int)
)

cost_expenses = defaultdict(
    lambda: defaultdict(int)
)

management_expenses = defaultdict(int)

period_dates = defaultdict(
    lambda: [None, None]
)

relationship_orphans = defaultdict(int)

annual_profit_results = []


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


def check(name, expected, actual, fatal=True):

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


def quote_identifier(value):

    return (
        '"'
        + str(value).replace('"', '""')
        + '"'
    )


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:

            raise RuntimeError(
                f"CSV header missing: {path}"
            )

        return list(reader)


def read_summary(path):

    return path.read_text(
        encoding="utf-8-sig"
    )


def summary_value(text, label):

    values = re.findall(
        r"^"
        + re.escape(label)
        + r":[ \t]*(.*?)[ \t]*$",

        text,

        flags=re.MULTILINE
    )

    values = [
        value.strip()
        for value in values
    ]

    if not values:

        raise RuntimeError(
            f"Required summary field missing: {label}"
        )

    if len(set(values)) != 1:

        raise RuntimeError(
            f"Conflicting summary values: {label}"
        )

    return values[-1]


def true_value(value):

    return str(value).strip().lower() == "true"


def strict_integer(value):

    if type(value) is int:

        return value

    text = str(value)

    if not re.fullmatch(
        r"-?[0-9]+",
        text
    ):

        raise ValueError(
            f"Invalid integer value: {value}"
        )

    return int(text)


def exact_minor(value):

    amount = Decimal(str(value))

    if not amount.is_finite():

        raise ValueError(
            f"Invalid monetary value: {value}"
        )

    scaled = amount * 100

    if scaled != scaled.to_integral_value():

        raise ValueError(
            f"Unexpected monetary scale: {value}"
        )

    return int(scaled)


def money_text(value):

    return format(
        Decimal(value) / Decimal("100"),
        ".2f"
    )


def period_key(year, period):

    year = int(year)

    period = int(period)

    if not 1 <= period <= 12:

        raise ValueError(
            f"Invalid fiscal period: {period}"
        )

    return f"{year:04d}-{period:02d}"


def fiscal_quarter(period):

    period = int(period)

    if not 1 <= period <= 12:

        raise ValueError(
            f"Invalid fiscal period: {period}"
        )

    return ((period - 1) // 3) + 1


def quarter_key(year, quarter):

    return f"{int(year):04d}-Q{int(quarter)}"


def cost_key(value):

    if value is None or value == "":

        return UNALLOCATED_KEY

    return str(value)


def canonical(value):

    if value is None:

        return ""

    return str(value)


def calculate_ratio(numerator, denominator):

    if denominator <= 0:

        return None

    return (
        Decimal(numerator)
        / Decimal(denominator)
        * Decimal("100")
    )


def ratio_equal(expected, actual):

    if expected is None:

        return actual is None or actual == ""

    if actual is None or actual == "":

        return False

    actual = Decimal(str(actual))

    if not actual.is_finite():

        return False

    return (
        abs(expected - actual)
        <= RATIO_TOLERANCE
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


def write_report(path, rows, default_fields):

    fields = list(default_fields)

    for row in rows:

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

        writer.writerows(rows)

        file.flush()

        os.fsync(file.fileno())

    os.replace(
        temporary,
        path
    )

    log(
        f"Report saved: {path.name}"
    )


def reconcile(
    dataset,
    group,
    measure,
    expected,
    actual
):

    passed = expected == actual

    difference = ""

    if (
        isinstance(expected, int)

        and isinstance(actual, int)
    ):

        difference = actual - expected

    measure_reconciliation.append({
        "Run_ID": RUN_ID,
        "Dataset": dataset,
        "Reporting_Group": str(group),
        "Measure": measure,
        "Expected_Value": expected,
        "Actual_Value": actual,
        "Difference": difference,
        "Validation_Passed": passed
    })

    return passed


def income_formulas(group):

    result = {
        field: int(group.get(field, 0))

        for field in BASE_MONEY_FIELDS
    }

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

    result["GrossProfitMarginPct"] = calculate_ratio(
        result["GrossProfitMinor"],
        result["NetRevenueMinor"]
    )

    result["OperatingProfitMarginPct"] = calculate_ratio(
        result["OperatingProfitMinor"],
        result["NetRevenueMinor"]
    )

    return result


def validate_display_amounts(row):

    failures = 0

    for field, value in row.items():

        if not field.endswith("Minor"):

            continue

        display_field = (
            field[:-5] + "Amount"
        )

        if display_field not in row:

            failures += 1

            continue

        if value == "":

            if row[display_field] != "":

                failures += 1

        else:

            if (
                exact_minor(row[display_field])

                != strict_integer(value)
            ):

                failures += 1

    return failures


# ============================================================
# 4. PREVIOUS CERTIFICATION EVIDENCE
# ============================================================

EVIDENCE_FILES = [
    (
        "Financial assessment",
        "63_financial_assessment_summary.txt"
    ),

    (
        "Financial metric definition",
        "72_financial_metric_definition_summary.txt"
    ),

    (
        "Financial SQL preimplementation",
        "79_financial_sql_preimplementation_summary.txt"
    ),

    (
        "Development database setup",
        "91_financial_development_setup_summary.txt"
    ),

    (
        "Financial view development",
        "97_financial_view_development_summary.txt"
    ),

    (
        "Independent financial view validation",
        "110_financial_view_validation_summary.txt"
    ),

    (
        "Controlled production promotion",
        "116_financial_promotion_summary.txt"
    ),

    (
        "Financial precision validation",
        "125_financial_precision_summary.txt"
    ),

    (
        "Financial analytical dataset preparation",
        "135_financial_dataset_preparation_summary.txt"
    )
]

# Only exact known certification labels are enforced.
# Earlier reports are registered as historical evidence.

REQUIRED_CERTIFICATIONS = {
    "110_financial_view_validation_summary.txt": {
        "Independent financial validation passed":
            "True",

        "Validation controls failed":
            "0",

        "Critical exceptions":
            "0"
    },

    "116_financial_promotion_summary.txt": {
        "Controlled promotion passed":
            "True",

        "Production database promotion performed":
            "True"
    },

    "125_financial_precision_summary.txt": {
        "Financial precision validation passed":
            "True",

        "Production database unchanged":
            "True",

        "Validation controls failed":
            "0",

        "Critical exceptions":
            "0"
    },

    "135_financial_dataset_preparation_summary.txt": {
        "Financial analytical dataset preparation passed":
            "True",

        "Analytical datasets published":
            "True",

        "Production database unchanged":
            "True",

        "Validation controls failed":
            "0",

        "Critical exceptions":
            "0",

        "Financial reconciliation failures":
            "0",

        "Financial analytical datasets prepared":
            "11",

        "Ready for final financial view reconciliation":
            "True"
    }
}


# ============================================================
# 5. EXPECTED DIMENSION RELATIONSHIPS
# ============================================================

EXPECTED_RELATIONSHIP_REGISTER = [
    (
        "fin_dim_account.csv",
        "AccountID",
        "fin_fact_general_ledger.csv",
        "AccountID"
    ),

    (
        "fin_dim_reporting_period.csv",
        "PeriodKey",
        "fin_fact_general_ledger.csv",
        "PeriodKey"
    ),

    (
        "fin_dim_cost_centre.csv",
        "CostCenterKey",
        "fin_fact_general_ledger.csv",
        "CostCenterKey"
    ),

    (
        "fin_dim_account.csv",
        "AccountID",
        "fin_fact_account_activity.csv",
        "AccountID"
    ),

    (
        "fin_dim_reporting_period.csv",
        "PeriodKey",
        "fin_fact_account_activity.csv",
        "PeriodKey"
    ),

    (
        "fin_dim_reporting_period.csv",
        "PeriodKey",
        "fin_fact_monthly_trial_balance.csv",
        "PeriodKey"
    ),

    (
        "fin_dim_reporting_period.csv",
        "PeriodKey",
        "fin_fact_monthly_income_statement.csv",
        "PeriodKey"
    ),

    (
        "fin_dim_reporting_period.csv",
        "PeriodKey",
        "fin_fact_cost_centre_expenses.csv",
        "PeriodKey"
    ),

    (
        "fin_dim_cost_centre.csv",
        "CostCenterKey",
        "fin_fact_cost_centre_expenses.csv",
        "CostCenterKey"
    ),

    (
        "fin_dim_reporting_period.csv",
        "PeriodKey",
        "fin_fact_management_expenses.csv",
        "PeriodKey"
    ),

    (
        "fin_dim_cost_centre.csv",
        "CostCenterKey",
        "fin_fact_management_expenses.csv",
        "CostCenterKey"
    )
]


# ============================================================
# 6. MAIN EXECUTION
# ============================================================

try:

    log("=" * 70)

    log(
        "FINAL FINANCIAL VIEW RECONCILIATION"
    )

    log(f"Run ID: {RUN_ID}")

    log("=" * 70)

    write_text(
        OUTPUTS["summary"],

        f"Run ID: {RUN_ID}\n"
        "Status: IN PROGRESS - NOT CERTIFIED\n"
    )


    # ========================================================
    # 7. PREREQUISITE AND EVIDENCE VALIDATION
    # ========================================================

    phase = "Prerequisite and evidence validation"

    check(
        "Production database exists",
        True,
        DATABASE.is_file()
    )

    check(
        "Financial analytical directory exists",
        True,
        FINANCE_ROOT.is_dir()
    )

    for description, filename in EVIDENCE_FILES:

        path = VALIDATION / filename

        check(
            f"Historical evidence exists: {filename}",
            True,
            path.is_file()
        )

        text = read_summary(path)

        requirements = (
            REQUIRED_CERTIFICATIONS.get(
                filename,
                {}
            )
        )

        for label, expected in requirements.items():

            check(
                f"{filename}: {label}",

                expected,

                summary_value(
                    text,
                    label
                )
            )

        evidence_register.append({
            "Run_ID": RUN_ID,
            "Evidence_Description": description,
            "Evidence_File": filename,
            "File_SHA256": sha256_file(path),
            "Evidence_Exists": True,
            "Certification_Fields_Checked":
                len(requirements),
            "Evidence_Status":
                "Certification fields verified"
                if requirements
                else "Historical evidence registered"
        })

    preparation_summary = read_summary(
        VALIDATION
        / "135_financial_dataset_preparation_summary.txt"
    )

    certified_database_hash = summary_value(
        preparation_summary,
        "Database checksum after"
    ).upper()

    check(
        "Certified production checksum format",

        True,

        bool(
            re.fullmatch(
                r"[A-F0-9]{64}",
                certified_database_hash
            )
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
        "Production database matches certified checksum",

        certified_database_hash,

        database_hash_before
    )


    # ========================================================
    # 8. DATASET INVENTORY AND CHECKSUM VALIDATION
    # ========================================================

    phase = "Published dataset inventory validation"

    inventory_rows = read_csv(
        VALIDATION
        / "127_financial_dataset_inventory.csv"
    )

    check(
        "Published inventory record count",

        EXPECTED_DATASETS,

        len(inventory_rows)
    )

    for row in inventory_rows:

        filename = row["Dataset"]

        if filename in dataset_inventory:

            raise RuntimeError(
                f"Duplicate dataset inventory: {filename}"
            )

        dataset_inventory[filename] = row

    check(
        "Expected analytical dataset inventory",

        set(EXPECTED_COUNTS),

        set(dataset_inventory)
    )

    actual_paths = list(
        FINANCE_ROOT.rglob("*.csv")
    )

    check(
        "Published analytical CSV count",

        EXPECTED_DATASETS,

        len(actual_paths)
    )

    for path in actual_paths:

        if path.name in dataset_paths:

            raise RuntimeError(
                f"Duplicate published filename: {path.name}"
            )

        dataset_paths[path.name] = path

    check(
        "Published analytical filenames",

        set(EXPECTED_COUNTS),

        set(dataset_paths)
    )

    for filename, path in dataset_paths.items():

        record = dataset_inventory[filename]

        expected_hash = record["SHA256"].upper()

        actual_hash = sha256_file(path)

        dataset_hashes_before[filename] = actual_hash

        check(
            f"{filename}: published checksum",

            expected_hash,

            actual_hash
        )

        check(
            f"{filename}: published file size",

            int(record["File_Size_Bytes"]),

            path.stat().st_size
        )

        check(
            f"{filename}: certified record count",

            EXPECTED_COUNTS[filename],

            int(record["Record_Count"])
        )

        check(
            f"{filename}: prior technical validation",

            True,

            true_value(
                record["Technical_Validation_Passed"]
            )
        )


    # ========================================================
    # 9. READ-ONLY PRODUCTION DATABASE VALIDATION
    # ========================================================

    phase = "Production database integrity"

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

    check(
        "Production database integrity",

        ["ok"],

        [
            row[0]

            for row in connection.execute(
                "PRAGMA integrity_check"
            )
        ]
    )

    check(
        "Production database foreign-key violations",

        0,

        sum(
            1

            for _ in connection.execute(
                "PRAGMA foreign_key_check"
            )
        )
    )

    actual_views = {
        row[0]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
              AND name GLOB 'vw_fin_*'
        """)
    }

    check(
        "Production financial view inventory",

        EXPECTED_VIEWS,

        actual_views
    )

    business_tables = [
        row[0]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT GLOB 'sqlite_*'
              AND name NOT GLOB 'audit_*'
            ORDER BY name
        """)
    ]

    check(
        "Production business table count",

        EXPECTED_BUSINESS_TABLES,

        len(business_tables)
    )

    total_records = 0

    total_columns = 0

    total_primary_keys = 0

    total_foreign_keys = 0

    for table in business_tables:

        identifier = quote_identifier(table)

        total_records += connection.execute(
            f"SELECT COUNT(*) FROM {identifier}"
        ).fetchone()[0]

        columns = list(
            connection.execute(
                f"PRAGMA table_info({identifier})"
            )
        )

        total_columns += len(columns)

        total_primary_keys += int(
            any(row["pk"] > 0 for row in columns)
        )

        foreign_keys = list(
            connection.execute(
                f"PRAGMA foreign_key_list({identifier})"
            )
        )

        total_foreign_keys += len({
            row["id"]
            for row in foreign_keys
        })

    check(
        "Production business record count",

        EXPECTED_BUSINESS_RECORDS,

        total_records
    )

    check(
        "Production business column count",

        EXPECTED_BUSINESS_COLUMNS,

        total_columns
    )

    check(
        "Production business primary keys",

        EXPECTED_PRIMARY_KEYS,

        total_primary_keys
    )

    check(
        "Production foreign-key constraints",

        EXPECTED_FOREIGN_KEYS,

        total_foreign_keys
    )


    # ========================================================
    # 10. INDEPENDENT CSV STRUCTURE AND KEY VALIDATION
    # ========================================================

    phase = "Independent analytical CSV validation"

    for filename, path in sorted(
        dataset_paths.items()
    ):

        log(
            f"Independently validating {filename}"
        )

        record_count = 0

        missing_keys = 0

        duplicate_keys = 0

        display_failures = 0

        seen_keys = set()

        cached_rows = []

        with path.open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            fields = reader.fieldnames

            if not fields:

                raise RuntimeError(
                    f"Missing CSV header: {filename}"
                )

            check(
                f"{filename}: unique column names",

                len(fields),

                len(set(fields))
            )

            check(
                f"{filename}: column count",

                int(
                    dataset_inventory[filename][
                        "Column_Count"
                    ]
                ),

                len(fields)
            )

            for row in reader:

                record_count += 1

                if (
                    None in row

                    or any(
                        value is None
                        for value in row.values()
                    )
                ):

                    raise RuntimeError(
                        f"Invalid CSV row width: {filename}"
                    )

                key = tuple(
                    row[column]

                    for column in PRIMARY_KEYS[filename]
                )

                if any(value == "" for value in key):

                    missing_keys += 1

                if key in seen_keys:

                    duplicate_keys += 1

                seen_keys.add(key)

                for column, value in row.items():

                    if (
                        column.endswith("Minor")

                        and value != ""
                    ):

                        strict_integer(value)

                display_failures += (
                    validate_display_amounts(row)
                )

                # Keep the large ledger file out of
                # the in-memory dataset cache.

                if filename != "fin_fact_general_ledger.csv":

                    cached_rows.append(row)

                if record_count % 100000 == 0:

                    log(
                        f"{filename}: "
                        f"{record_count:,} records checked"
                    )

        check(
            f"{filename}: independent record count",

            EXPECTED_COUNTS[filename],

            record_count
        )

        check(
            f"{filename}: missing primary keys",

            0,

            missing_keys
        )

        check(
            f"{filename}: duplicate primary keys",

            0,

            duplicate_keys
        )

        check(
            f"{filename}: monetary display mismatches",

            0,

            display_failures
        )

        dataset_validation.append({
            "Run_ID": RUN_ID,
            "Dataset": filename,
            "Record_Count": record_count,
            "Column_Count": len(fields),
            "Primary_Key":
                " + ".join(PRIMARY_KEYS[filename]),
            "Unique_Key_Count": len(seen_keys),
            "Missing_Keys": missing_keys,
            "Duplicate_Keys": duplicate_keys,
            "Monetary_Display_Mismatches":
                display_failures,
            "SHA256": dataset_hashes_before[filename],
            "Validation_Passed": True
        })

        monetary_display_mismatches += (
            display_failures
        )

        if filename != "fin_fact_general_ledger.csv":

            dataset_cache[filename] = cached_rows

        if filename.startswith("fin_dim_"):

            dimension_keys[filename] = {
                key[0]
                for key in seen_keys
            }

        del seen_keys

    check(
        "Total analytical records independently validated",

        EXPECTED_TOTAL_EXPORTED_RECORDS,

        sum(
            row["Record_Count"]

            for row in dataset_validation
        )
    )


    # ========================================================
    # 11. DIMENSION SOURCE RECONCILIATION
    # ========================================================

    phase = "Dimension source reconciliation"

    account_rows = dataset_cache[
        "fin_dim_account.csv"
    ]

    account_lookup = {
        row["AccountID"]: row

        for row in account_rows
    }

    source_accounts = {
        str(row["AccountID"]): dict(row)

        for row in connection.execute("""
            SELECT *
            FROM vw_fin_account_mapping
        """)
    }

    check(
        "Account dimension source key coverage",

        set(source_accounts),

        set(account_lookup)
    )

    account_mismatches = 0

    for key, source in source_accounts.items():

        actual = account_lookup[key]

        for field, value in source.items():

            if actual.get(field) != canonical(value):

                account_mismatches += 1

        if actual["ClassificationStatus"] != "Provisional":

            account_mismatches += 1

        if actual["BusinessClassificationApproved"] != "0":

            account_mismatches += 1

    check(
        "Account dimension source value mismatches",

        0,

        account_mismatches
    )

    cost_rows = dataset_cache[
        "fin_dim_cost_centre.csv"
    ]

    cost_lookup = {
        row["CostCenterKey"]: row

        for row in cost_rows
    }

    source_costs = {
        str(row["CostCenterID"]): dict(row)

        for row in connection.execute("""
            SELECT *
            FROM CostCenter
        """)
    }

    check(
        "Cost centre dimension source key coverage",

        set(source_costs) | {UNALLOCATED_KEY},

        set(cost_lookup)
    )

    cost_mismatches = 0

    for key, source in source_costs.items():

        actual = cost_lookup[key]

        for field, value in source.items():

            if actual.get(field) != canonical(value):

                cost_mismatches += 1

        if actual["IsUnallocated"] != "0":

            cost_mismatches += 1

    unallocated = cost_lookup[
        UNALLOCATED_KEY
    ]

    check(
        "Unallocated analytical member flag",

        "1",

        unallocated["IsUnallocated"]
    )

    check(
        "Unallocated analytical member source identifier",

        "",

        unallocated["CostCenterID"]
    )

    check(
        "Cost centre dimension source mismatches",

        0,

        cost_mismatches
    )

    reporting_lookup = {
        row["PeriodKey"]: row

        for row in dataset_cache[
            "fin_dim_reporting_period.csv"
        ]
    }


    # ========================================================
    # 12. INDEPENDENT GENERAL LEDGER RECONCILIATION
    # ========================================================

    phase = "Transaction-level ledger reconciliation"

    ledger_path = dataset_paths[
        "fin_fact_general_ledger.csv"
    ]

    ledger_query = """
        SELECT *
        FROM vw_fin_general_ledger
        ORDER BY GLEntryID
    """

    # Independently retrieve original ledger amounts
    # alongside the validated financial view.

    raw_query = """
        SELECT
            GLEntryID,
            PostingDate,
            AccountID,
            FiscalYear,
            FiscalPeriod,
            CostCenterID,
            Debit,
            Credit
        FROM GLEntry
        ORDER BY GLEntryID
    """

    sentinel = object()

    with ledger_path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        view_cursor = connection.execute(
            ledger_query
        )

        raw_cursor = connection.execute(
            raw_query
        )

        for csv_row, view_row, raw_row in zip_longest(
            reader,
            view_cursor,
            raw_cursor,
            fillvalue=sentinel
        ):

            if (
                csv_row is sentinel

                or view_row is sentinel

                or raw_row is sentinel
            ):

                raise RuntimeError(
                    "Ledger source/export record count mismatch."
                )

            ledger_records += 1

            source = dict(view_row)

            raw = dict(raw_row)

            entry_id = csv_row["GLEntryID"]

            row_failed = False

            # Reconcile every exported source-view field.

            for field, value in source.items():

                if csv_row.get(field) != canonical(value):

                    row_failed = True

            for field in [
                "GLEntryID",
                "PostingDate",
                "AccountID",
                "FiscalYear",
                "FiscalPeriod",
                "CostCenterID"
            ]:

                if csv_row[field] != canonical(raw[field]):

                    row_failed = True

            debit = exact_minor(
                raw["Debit"]
            )

            credit = exact_minor(
                raw["Credit"]
            )

            if (
                strict_integer(csv_row["DebitMinor"])
                != debit
            ):

                row_failed = True

            if (
                strict_integer(csv_row["CreditMinor"])
                != credit
            ):

                row_failed = True

            movement = debit - credit

            if (
                strict_integer(
                    csv_row["NetDebitMovementMinor"]
                )

                != movement
            ):

                row_failed = True

            year = int(raw["FiscalYear"])

            period = int(raw["FiscalPeriod"])

            key = period_key(
                year,
                period
            )

            account_id = str(
                raw["AccountID"]
            )

            centre = cost_key(
                raw["CostCenterID"]
            )

            if csv_row["PeriodKey"] != key:

                row_failed = True

            if csv_row["CostCenterKey"] != centre:

                row_failed = True

            if (
                int(csv_row["FiscalQuarter"])

                != fiscal_quarter(period)
            ):

                row_failed = True

            posting_date = date.fromisoformat(
                raw["PostingDate"]
            )

            if (
                posting_date.year != year

                or posting_date.month != period
            ):

                row_failed = True

            if (
                csv_row["ReportingCurrency"]
                != "Unconfirmed"

                or csv_row["ReportingStatus"]
                != "Provisional"
            ):

                row_failed = True

            classification = csv_row[
                "TransactionClassification"
            ]

            category = csv_row[
                "FinancialCategory"
            ]

            if classification not in {
                "Opening",
                "Closing",
                "Ordinary"
            }:

                raise RuntimeError(
                    f"Unexpected transaction classification: "
                    f"{classification}"
                )

            if account_id not in account_lookup:

                relationship_orphans[
                    (
                        "fin_fact_general_ledger.csv",
                        "AccountID"
                    )
                ] += 1

            else:

                if (
                    category

                    != account_lookup[account_id][
                        "FinancialCategory"
                    ]
                ):

                    row_failed = True

            if key not in reporting_lookup:

                relationship_orphans[
                    (
                        "fin_fact_general_ledger.csv",
                        "PeriodKey"
                    )
                ] += 1

            if centre not in cost_lookup:

                relationship_orphans[
                    (
                        "fin_fact_general_ledger.csv",
                        "CostCenterKey"
                    )
                ] += 1

            if row_failed:

                ledger_mismatches += 1

                if ledger_mismatches <= 10:

                    log(
                        f"Ledger mismatch: {entry_id}"
                    )

            ledger_debit += debit

            ledger_credit += credit

            if classification == "Opening":

                ledger_opening += 1

            elif classification == "Closing":

                ledger_closing += 1

            if centre == UNALLOCATED_KEY:

                ledger_unallocated += 1

            # Reconstruct reporting period coverage.

            current_dates = period_dates[key]

            posting_text = raw["PostingDate"]

            if (
                current_dates[0] is None

                or posting_text < current_dates[0]
            ):

                current_dates[0] = posting_text

            if (
                current_dates[1] is None

                or posting_text > current_dates[1]
            ):

                current_dates[1] = posting_text

            # Reconstruct monthly trial balance.

            trial = monthly_ledger[key]

            trial["LedgerRecordCount"] += 1

            trial["TotalDebitMinor"] += debit

            trial["TotalCreditMinor"] += credit

            # Reconstruct account activity.

            account_group = account_activity[
                (account_id, key)
            ]

            account_group["LedgerRecordCount"] += 1

            account_group["TotalDebitMinor"] += debit

            account_group["TotalCreditMinor"] += credit

            account_group[
                "NetDebitMovementMinor"
            ] += movement

            movement_field = {
                "Opening": "OpeningMovementMinor",
                "Closing": "ClosingMovementMinor",
                "Ordinary": "OrdinaryMovementMinor"
            }[classification]

            account_group[
                movement_field
            ] += movement

            # Establish all observed reporting periods.

            monthly_income[key]

            # Exclude opening and closing transactions
            # from provisional operating performance.

            if classification == "Ordinary":

                if category in INCOME_CATEGORY_MAPPING:

                    field, sign = (
                        INCOME_CATEGORY_MAPPING[category]
                    )

                    monthly_income[key][field] += (
                        movement * sign
                    )

                if category in {
                    "Operating Expenses",
                    "Cost of Goods Sold"
                }:

                    expense_group = cost_expenses[
                        (key, centre)
                    ]

                    expense_group[
                        "LedgerRecordCount"
                    ] += 1

                    if category == "Operating Expenses":

                        expense_group[
                            "OperatingExpensesMinor"
                        ] += movement

                        expense_category = (
                            csv_row[
                                "ManagementExpenseCategory"
                            ]

                            or "Unclassified operating expense"
                        )

                        management_expenses[
                            (
                                key,
                                centre,
                                expense_category
                            )
                        ] += movement

                    else:

                        expense_group[
                            "COGSMinor"
                        ] += movement

            if ledger_records % 100000 == 0:

                log(
                    f"Ledger reconciliation: "
                    f"{ledger_records:,} records"
                )

    check(
        "Transaction-level ledger records",

        EXPECTED_LEDGER_RECORDS,

        ledger_records
    )

    check(
        "Transaction-level ledger mismatches",

        0,

        ledger_mismatches
    )

    check(
        "Exact ledger debit minor units",

        EXPECTED_DEBIT_MINOR,

        ledger_debit
    )

    check(
        "Exact ledger credit minor units",

        EXPECTED_CREDIT_MINOR,

        ledger_credit
    )

    check(
        "Exact ledger balance difference",

        0,

        ledger_debit - ledger_credit
    )

    check(
        "Opening ledger records",

        EXPECTED_OPENING_RECORDS,

        ledger_opening
    )

    check(
        "Closing ledger records",

        EXPECTED_CLOSING_RECORDS,

        ledger_closing
    )

    check(
        "Unallocated ledger records",

        EXPECTED_UNALLOCATED_RECORDS,

        ledger_unallocated
    )


    # ========================================================
    # 13. REPORTING PERIOD RECONCILIATION
    # ========================================================

    phase = "Reporting period reconciliation"

    check(
        "Reporting dimension period coverage",

        set(period_dates),

        set(reporting_lookup)
    )

    period_mismatches = 0

    for key, dates in period_dates.items():

        row = reporting_lookup[key]

        year, period = map(
            int,
            key.split("-")
        )

        expected = {
            "FiscalYear": str(year),

            "FiscalPeriod": str(period),

            "FiscalQuarter": str(
                fiscal_quarter(period)
            ),

            "QuarterKey": quarter_key(
                year,
                fiscal_quarter(period)
            ),

            "FirstPostingDate": dates[0],

            "LastPostingDate": dates[1],

            "PeriodCompletenessConfirmed": "0"
        }

        for field, value in expected.items():

            if row[field] != value:

                period_mismatches += 1

    check(
        "Reporting period dimension mismatches",

        0,

        period_mismatches
    )


    # ========================================================
    # 14. ACCOUNT ACTIVITY RECONCILIATION
    # ========================================================

    phase = "Account activity reconciliation"

    filename = "fin_fact_account_activity.csv"

    actual_rows = {
        (
            row["AccountID"],
            row["PeriodKey"]
        ): row

        for row in dataset_cache[filename]
    }

    check(
        "Account activity group coverage",

        set(account_activity),

        set(actual_rows)
    )

    activity_fields = [
        "LedgerRecordCount",
        "TotalDebitMinor",
        "TotalCreditMinor",
        "NetDebitMovementMinor",
        "OpeningMovementMinor",
        "ClosingMovementMinor",
        "OrdinaryMovementMinor"
    ]

    mismatches = 0

    for key, expected in account_activity.items():

        actual = actual_rows[key]

        for field in activity_fields:

            passed = reconcile(
                filename,

                key,

                field,

                expected.get(field, 0),

                strict_integer(actual[field])
            )

            if not passed:

                mismatches += 1

    check(
        "Account activity reconciliation failures",

        0,

        mismatches
    )


    # ========================================================
    # 15. MONTHLY TRIAL BALANCE RECONCILIATION
    # ========================================================

    phase = "Monthly trial balance reconciliation"

    filename = "fin_fact_monthly_trial_balance.csv"

    actual_rows = {
        row["PeriodKey"]: row

        for row in dataset_cache[filename]
    }

    check(
        "Monthly trial balance group coverage",

        set(monthly_ledger),

        set(actual_rows)
    )

    mismatches = 0

    for key, expected in monthly_ledger.items():

        difference = (
            expected["TotalDebitMinor"]

            - expected["TotalCreditMinor"]
        )

        values = dict(expected)

        values["BalanceDifferenceMinor"] = difference

        values["PeriodBalanced"] = int(
            difference == 0
        )

        for field, expected_value in values.items():

            passed = reconcile(
                filename,

                key,

                field,

                expected_value,

                strict_integer(
                    actual_rows[key][field]
                )
            )

            if not passed:

                mismatches += 1

    check(
        "Monthly trial balance reconciliation failures",

        0,

        mismatches
    )


    # ========================================================
    # 16. MONTHLY INCOME STATEMENT RECONCILIATION
    # ========================================================

    phase = "Monthly income statement reconciliation"

    filename = "fin_fact_monthly_income_statement.csv"

    actual_rows = {
        row["PeriodKey"]: row

        for row in dataset_cache[filename]
    }

    check(
        "Monthly income statement period coverage",

        set(monthly_income),

        set(actual_rows)
    )

    mismatches = 0

    for key, source in monthly_income.items():

        expected = income_formulas(source)

        actual = actual_rows[key]

        for field in MONEY_FIELDS:

            passed = reconcile(
                filename,

                key,

                field,

                expected[field],

                strict_integer(actual[field])
            )

            if not passed:

                mismatches += 1

        for field in RATIO_FIELDS:

            passed = ratio_equal(
                expected[field],
                actual[field]
            )

            measure_reconciliation.append({
                "Run_ID": RUN_ID,
                "Dataset": filename,
                "Reporting_Group": key,
                "Measure": field,
                "Expected_Value": expected[field],
                "Actual_Value": actual[field],
                "Difference": "",
                "Validation_Passed": passed
            })

            if not passed:

                mismatches += 1

    check(
        "Monthly income statement reconciliation failures",

        0,

        mismatches
    )


    # ========================================================
    # 17. QUARTERLY AND ANNUAL RECONSTRUCTION
    # ========================================================

    phase = "Quarterly and annual financial reconciliation"

    quarterly_income = defaultdict(
        lambda: defaultdict(int)
    )

    annual_income = defaultdict(
        lambda: defaultdict(int)
    )

    quarterly_periods = defaultdict(set)

    annual_periods = defaultdict(set)

    for key, source in monthly_income.items():

        year, period = map(
            int,
            key.split("-")
        )

        quarter = fiscal_quarter(period)

        qkey = quarter_key(
            year,
            quarter
        )

        ykey = str(year)

        quarterly_periods[qkey].add(key)

        annual_periods[ykey].add(key)

        for field in BASE_MONEY_FIELDS:

            amount = source.get(field, 0)

            quarterly_income[qkey][field] += amount

            annual_income[ykey][field] += amount

    for filename, source_groups, group_field, periods in [
        (
            "fin_fact_quarterly_income_statement.csv",

            quarterly_income,

            "QuarterKey",

            quarterly_periods
        ),

        (
            "fin_fact_annual_income_statement.csv",

            annual_income,

            "FiscalYear",

            annual_periods
        )
    ]:

        actual_rows = {
            row[group_field]: row

            for row in dataset_cache[filename]
        }

        check(
            f"{filename}: reporting group coverage",

            set(source_groups),

            set(actual_rows)
        )

        mismatches = 0

        for key, source in source_groups.items():

            expected = income_formulas(source)

            actual = actual_rows[key]

            for field in MONEY_FIELDS:

                passed = reconcile(
                    filename,

                    key,

                    field,

                    expected[field],

                    strict_integer(actual[field])
                )

                if not passed:

                    mismatches += 1

            for field in RATIO_FIELDS:

                passed = ratio_equal(
                    expected[field],

                    actual[field]
                )

                measure_reconciliation.append({
                    "Run_ID": RUN_ID,
                    "Dataset": filename,
                    "Reporting_Group": key,
                    "Measure": field,
                    "Expected_Value": expected[field],
                    "Actual_Value": actual[field],
                    "Difference": "",
                    "Validation_Passed": passed
                })

                if not passed:

                    mismatches += 1

            if (
                int(actual["ObservedReportingPeriods"])

                != len(periods[key])
            ):

                mismatches += 1

            if filename == "fin_fact_annual_income_statement.csv":

                annual_profit_results.append({
                    "FiscalYear": key,

                    "ObservedReportingPeriods":
                        len(periods[key]),

                    "NetRevenue":
                        money_text(
                            expected["NetRevenueMinor"]
                        ),

                    "GrossProfit":
                        money_text(
                            expected["GrossProfitMinor"]
                        ),

                    "OperatingProfit":
                        money_text(
                            expected["OperatingProfitMinor"]
                        ),

                    "ProfitBeforeTax":
                        money_text(
                            expected["ProfitBeforeTaxMinor"]
                        )
                })

        check(
            f"{filename}: financial reconciliation failures",

            0,

            mismatches
        )


    # ========================================================
    # 18. COST CENTRE EXPENSE RECONCILIATION
    # ========================================================

    phase = "Cost centre expense reconciliation"

    filename = "fin_fact_cost_centre_expenses.csv"

    actual_rows = {
        (
            row["PeriodKey"],
            row["CostCenterKey"]
        ): row

        for row in dataset_cache[filename]
    }

    check(
        "Cost centre expense group coverage",

        set(cost_expenses),

        set(actual_rows)
    )

    mismatches = 0

    for key, expected in cost_expenses.items():

        actual = actual_rows[key]

        values = {
            "LedgerRecordCount":
                expected["LedgerRecordCount"],

            "OperatingExpensesMinor":
                expected.get(
                    "OperatingExpensesMinor",
                    0
                ),

            "COGSMinor":
                expected.get(
                    "COGSMinor",
                    0
                )
        }

        values["CombinedOperatingCostsMinor"] = (
            values["OperatingExpensesMinor"]

            + values["COGSMinor"]
        )

        for field, value in values.items():

            passed = reconcile(
                filename,

                key,

                field,

                value,

                strict_integer(actual[field])
            )

            if not passed:

                mismatches += 1

    check(
        "Cost centre expense reconciliation failures",

        0,

        mismatches
    )


    # ========================================================
    # 19. MANAGEMENT EXPENSE RECONCILIATION
    # ========================================================

    phase = "Management expense reconciliation"

    filename = "fin_fact_management_expenses.csv"

    actual_rows = {
        (
            row["PeriodKey"],
            row["CostCenterKey"],
            row["ManagementExpenseCategory"]
        ): row

        for row in dataset_cache[filename]
    }

    check(
        "Management expense group coverage",

        set(management_expenses),

        set(actual_rows)
    )

    mismatches = 0

    for key, expected in management_expenses.items():

        actual = strict_integer(
            actual_rows[key][
                "OperatingExpensesMinor"
            ]
        )

        passed = reconcile(
            filename,

            key,

            "OperatingExpensesMinor",

            expected,

            actual
        )

        if not passed:

            mismatches += 1

    check(
        "Management expense reconciliation failures",

        0,

        mismatches
    )

    check(
        "Management expenses versus income statement",

        sum(
            group.get(
                "OperatingExpensesMinor",
                0
            )

            for group in monthly_income.values()
        ),

        sum(
            management_expenses.values()
        )
    )


    # ========================================================
    # 20. DIRECT AGGREGATE SQL VIEW RECONCILIATION
    # ========================================================

    phase = "Direct financial SQL view reconciliation"

    view_mappings = [
        (
            "vw_fin_account_activity",

            "fin_fact_account_activity.csv",

            ["AccountID", "PeriodKey"]
        ),

        (
            "vw_fin_monthly_trial_balance",

            "fin_fact_monthly_trial_balance.csv",

            ["PeriodKey"]
        ),

        (
            "vw_fin_monthly_income_statement",

            "fin_fact_monthly_income_statement.csv",

            ["PeriodKey"]
        ),

        (
            "vw_fin_annual_income_statement",

            "fin_fact_annual_income_statement.csv",

            ["FiscalYear"]
        ),

        (
            "vw_fin_cost_centre_expenses",

            "fin_fact_cost_centre_expenses.csv",

            ["PeriodKey", "CostCenterKey"]
        )
    ]

    for view, filename, key_fields in view_mappings:

        lookup = {
            tuple(
                row[field]
                for field in key_fields
            ): row

            for row in dataset_cache[filename]
        }

        observed = set()

        mismatches = 0

        for source_row in connection.execute(
            f"SELECT * FROM {quote_identifier(view)}"
        ):

            source = dict(source_row)

            if "FiscalPeriod" in source:

                source["PeriodKey"] = period_key(
                    source["FiscalYear"],
                    source["FiscalPeriod"]
                )

            if "CostCenterID" in source:

                source["CostCenterKey"] = cost_key(
                    source["CostCenterID"]
                )

            key = tuple(
                canonical(source[field])

                for field in key_fields
            )

            if key in observed:

                raise RuntimeError(
                    f"Duplicate SQL view group: {view}, {key}"
                )

            observed.add(key)

            if key not in lookup:

                mismatches += 1

                continue

            actual = lookup[key]

            for field, value in source.items():

                if field in RATIO_FIELDS:

                    expected = (
                        Decimal(str(value))

                        if value is not None

                        else None
                    )

                    if not ratio_equal(
                        expected,
                        actual.get(field)
                    ):

                        mismatches += 1

                elif (
                    actual.get(field)

                    != canonical(value)
                ):

                    mismatches += 1

        check(
            f"{view}: analytical group coverage",

            set(lookup),

            observed
        )

        check(
            f"{view}: exported value mismatches",

            0,

            mismatches
        )


    # ========================================================
    # 21. DIMENSION RELATIONSHIP VALIDATION
    # ========================================================

    phase = "Final dimensional relationship validation"

    previous_relationships = read_csv(
        VALIDATION
        / "131_financial_dataset_relationships.csv"
    )

    previous_keys = {
        (
            row["Parent_Dataset"],
            row["Parent_Key"],
            row["Child_Dataset"],
            row["Child_Key"]
        )

        for row in previous_relationships
    }

    check(
        "Previously registered relationship count",

        EXPECTED_RELATIONSHIPS,

        len(previous_relationships)
    )

    check(
        "Expected relationship definitions",

        set(EXPECTED_RELATIONSHIP_REGISTER),

        previous_keys
    )

    for (
        parent,
        parent_field,
        child,
        child_field
    ) in EXPECTED_RELATIONSHIP_REGISTER:

        allowed = dimension_keys[parent]

        if child == "fin_fact_general_ledger.csv":

            orphan_count = relationship_orphans[
                (child, child_field)
            ]

        else:

            orphan_count = sum(
                row[child_field] not in allowed

                for row in dataset_cache[child]
            )

        passed = orphan_count == 0

        relationship_validation.append({
            "Run_ID": RUN_ID,
            "Parent_Dataset": parent,
            "Parent_Key": parent_field,
            "Child_Dataset": child,
            "Child_Key": child_field,
            "Orphan_Records": orphan_count,
            "Validation_Passed": passed,
            "Actual_Power_BI_Relationship_Tested": False
        })

        check(
            f"{parent} -> {child}: {child_field} orphans",

            0,

            orphan_count
        )

    check(
        "Final validated relationship count",

        EXPECTED_RELATIONSHIPS,

        len(relationship_validation)
    )


    # ========================================================
    # 22. FINANCIAL KPI READINESS REGISTER
    # ========================================================

    phase = "Financial KPI readiness assessment"

    kpi_definitions = [
        (
            "FIN01",
            "Recognised revenue",
            "NetRevenueMinor / 100",
            "fin_fact_monthly_income_statement.csv",
            "Technically reconciled - provisional",
            "Revenue recognition policy and currency unconfirmed."
        ),

        (
            "FIN02",
            "Cost of goods sold",
            "COGSMinor / 100",
            "fin_fact_monthly_income_statement.csv",
            "Technically reconciled - provisional",
            "Account classification requires business approval."
        ),

        (
            "FIN03",
            "Gross profit",
            "GrossProfitMinor / 100",
            "fin_fact_monthly_income_statement.csv",
            "Technically reconciled - provisional",
            "Depends on provisional revenue and COGS definitions."
        ),

        (
            "FIN04",
            "Gross profit margin",
            "GrossProfitMinor / NetRevenueMinor",
            "fin_fact_monthly_income_statement.csv",
            "Technically reconciled - provisional",
            "Recalculate from aggregated values; "
            "undefined for nonpositive net revenue."
        ),

        (
            "FIN05",
            "Operating expenses",
            "OperatingExpensesMinor / 100",
            "fin_fact_monthly_income_statement.csv",
            "Technically reconciled - provisional",
            "Management expense categories remain provisional."
        ),

        (
            "FIN06",
            "Operating profit",
            "OperatingProfitMinor / 100",
            "fin_fact_monthly_income_statement.csv",
            "Technically reconciled - provisional",
            "Financial classification approval pending."
        ),

        (
            "FIN07",
            "Budget variance",
            "Not approved",
            "Budget; BudgetLine; GLEntry",
            "Deferred",
            "Budget sources remain unreconciled."
        ),

        (
            "FIN08",
            "Accounts receivable outstanding",
            "Not approved",
            "SalesInvoice; CashReceiptApplication; CreditMemo",
            "Deferred",
            "As-of balances and settlement treatment "
            "require additional reconciliation."
        ),

        (
            "FIN09",
            "Accounts payable outstanding",
            "Not approved",
            "PurchaseInvoice; DisbursementPayment",
            "Deferred",
            "Payment allocations and as-of balances "
            "require additional reconciliation."
        ),

        (
            "FIN10",
            "Cash balance",
            "Not approved",
            "Account; GLEntry",
            "Deferred",
            "Cumulative cash balance and opening treatment "
            "require dedicated validation."
        ),

        (
            "FIN11",
            "Outstanding debt",
            "Not approved",
            "DebtAgreement; DebtScheduleLine; GLEntry",
            "Deferred",
            "Debt principal and accounting balances "
            "require dedicated reconciliation."
        ),

        (
            "FIN12",
            "Current ratio",
            "Not approved",
            "Account; GLEntry",
            "Deferred",
            "Validated cumulative current asset and "
            "current liability balances are unavailable."
        )
    ]

    for (
        kpi_id,
        name,
        formula,
        source,
        status,
        limitation
    ) in kpi_definitions:

        technically_ready = status.startswith(
            "Technically reconciled"
        )

        kpi_register.append({
            "Run_ID": RUN_ID,
            "KPI_ID": kpi_id,
            "KPI_Name": name,
            "Proposed_Formula": formula,
            "Analytical_Source": source,
            "Technical_Readiness": status,
            "Technically_Reconciled":
                technically_ready,
            "Business_Approved": False,
            "KPI_Certified": False,
            "Limitation": limitation
        })

    check(
        "Financial KPI catalogue coverage",

        12,

        len(kpi_register)
    )

    check(
        "Technically reconciled provisional KPIs",

        6,

        sum(
            row["Technically_Reconciled"]

            for row in kpi_register
        )
    )

    check(
        "Deferred financial KPIs",

        6,

        sum(
            not row["Technically_Reconciled"]

            for row in kpi_register
        )
    )


    # ========================================================
    # 23. OUTSTANDING FINANCIAL RISK REGISTER
    # ========================================================

    phase = "Outstanding financial risk assessment"

    previous_exceptions = read_csv(
        VALIDATION
        / "134_financial_dataset_preparation_exceptions.csv"
    )

    prior_critical = [
        row

        for row in previous_exceptions

        if row["Priority"].lower() == "critical"
    ]

    prior_review = [
        row

        for row in previous_exceptions

        if row["Priority"].lower() == "review"
    ]

    check(
        "Prior analytical critical exceptions",

        0,

        len(prior_critical)
    )

    check(
        "Prior analytical review requirements",

        EXPECTED_REVIEW_EXCEPTIONS,

        len(prior_review)
    )

    risk_actions = [
        (
            "High",
            "Confirm reporting currency from authoritative "
            "dataset documentation."
        ),

        (
            "High",
            "Review chart-of-accounts classifications "
            "and management expense mappings."
        ),

        (
            "High",
            "Reconcile Budget and BudgetLine definitions "
            "before calculating budget variance."
        ),

        (
            "Medium",
            "Confirm fiscal period completeness before "
            "year-over-year reporting."
        ),

        (
            "High",
            "Obtain approval of profit before tax definition."
        ),

        (
            "High",
            "Develop and reconcile cumulative account balances "
            "before balance sheet reporting."
        ),

        (
            "Medium",
            "Establish JournalEntry.TotalAmount semantics "
            "and reconcile against journal postings."
        ),

        (
            "Medium",
            "Test actual Excel and Power BI imports, "
            "data types and calculations."
        ),

        (
            "Medium",
            "Document and approve formal rounding rules."
        ),

        (
            "Medium",
            "Create unique quarter/year dimensions if "
            "aggregate fact relationships are required."
        ),

        (
            "High",
            "Use appropriate fact grains and prevent "
            "cross-fact monetary double counting."
        ),

        (
            "Low",
            "Retain the unallocated analytical member "
            "and disclose its non-source status."
        )
    ]

    # Match mitigation by topic rather than assuming
    # that the previous CSV row order is unchanged.

    risk_keywords = [
        "currency",
        "account categories",
        "budget",
        "observed reporting periods",
        "profit before tax",
        "monthly trial balance",
        "journalentry.totalamount",
        "excel and power bi",
        "rounding policy",
        "quarterly and annual",
        "overlapping",
        "unallocated cost centre"
    ]

    matched_risks = set()

    for row in prior_review:

        description = row["Issue"]

        description_lower = description.lower()

        matches = [
            index

            for index, keyword in enumerate(risk_keywords)

            if keyword in description_lower
        ]

        if len(matches) != 1:

            raise RuntimeError(
                f"Risk classification requires review: "
                f"{description}"
            )

        index = matches[0]

        if index in matched_risks:

            raise RuntimeError(
                f"Duplicate risk classification: {description}"
            )

        matched_risks.add(index)

        severity, mitigation = risk_actions[index]

        risk_register.append({
            "Run_ID": RUN_ID,

            "Risk_ID": f"FIN-R{index + 1:02d}",

            "Risk_Description": description,

            "Proposed_Severity": severity,

            "Recommended_Mitigation": mitigation,

            "Status": "Open - documented",

            "Blocks_Technical_Department_Progress": False,

            "Business_Risk_Approval_Completed": False
        })

        issue(
            "Review",
            description
        )

    check(
        "Outstanding financial risk coverage",

        EXPECTED_REVIEW_EXCEPTIONS,

        len(risk_register)
    )


    # ========================================================
    # 24. FINAL RECONCILIATION CONTROLS
    # ========================================================

    phase = "Final financial reconciliation controls"

    check(
        "All financial measure comparisons passed",

        True,

        all(
            row["Validation_Passed"]

            for row in measure_reconciliation
        )
    )

    check(
        "All analytical datasets independently validated",

        EXPECTED_DATASETS,

        len(dataset_validation)
    )

    check(
        "All dimensional relationships passed",

        True,

        all(
            row["Validation_Passed"]

            for row in relationship_validation
        )
    )

    check(
        "All monetary display values preserved",

        0,

        monetary_display_mismatches
    )

    check(
        "Production database record changes",

        0,

        connection.total_changes
    )

    execution_completed = True

    log(
        "Final financial reconciliation completed."
    )


# ============================================================
# 25. ERROR HANDLING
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
# 26. FINAL DATABASE AND DATASET PROTECTION
# ============================================================

finally:

    phase = "Final database and dataset protection"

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

                f"Database connection closure failed: {error}"
            )

    try:

        if DATABASE.is_file():

            database_hash_after = sha256_file(
                DATABASE
            )

        check(
            "Production database checksum unchanged",

            True,

            database_hash_before is not None

            and database_hash_before
            == database_hash_after
            == certified_database_hash,

            fatal=False
        )

        check(
            "Final production database sidecars absent",

            [],

            sidecars(DATABASE),

            fatal=False
        )

        final_dataset_checks = []

        for filename, original_hash in (
            dataset_hashes_before.items()
        ):

            path = dataset_paths[filename]

            actual_hash = (
                sha256_file(path)

                if path.is_file()

                else None
            )

            passed = check(
                f"{filename}: final checksum unchanged",

                original_hash,

                actual_hash,

                fatal=False
            )

            final_dataset_checks.append(passed)

        datasets_unchanged = (
            len(final_dataset_checks)
            == EXPECTED_DATASETS

            and all(final_dataset_checks)
        )

        check(
            "Published analytical datasets unchanged",

            True,

            datasets_unchanged,

            fatal=False
        )

    except Exception as error:

        execution_completed = False

        issue(
            "Critical",

            f"Final integrity verification failed: {error}"
        )


# ============================================================
# 27. PRELIMINARY CERTIFICATION
# ============================================================

database_unchanged = (
    database_hash_before is not None

    and database_hash_before
    == database_hash_after
    == certified_database_hash
)

technical_reconciliation_passed = (
    execution_completed

    and database_unchanged

    and datasets_unchanged

    and len(dataset_validation)
    == EXPECTED_DATASETS

    and len(relationship_validation)
    == EXPECTED_RELATIONSHIPS

    and len(risk_register)
    == EXPECTED_REVIEW_EXCEPTIONS

    and all(
        row["Passed"]

        for row in controls
    )

    and all(
        row["Validation_Passed"]

        for row in measure_reconciliation
    )

    and not any(
        row["Priority"] == "Critical"

        for row in exceptions
    )
)


# ============================================================
# 28. VALIDATION REPORT GENERATION
# ============================================================

phase = "Final validation report generation"

try:

    write_report(
        OUTPUTS["evidence"],

        evidence_register,

        [
            "Run_ID",
            "Evidence_Description",
            "Evidence_File",
            "File_SHA256",
            "Evidence_Status"
        ]
    )

    write_report(
        OUTPUTS["datasets"],

        dataset_validation,

        [
            "Run_ID",
            "Dataset",
            "Record_Count",
            "Column_Count",
            "Primary_Key",
            "Validation_Passed"
        ]
    )

    write_report(
        OUTPUTS["measures"],

        measure_reconciliation,

        [
            "Run_ID",
            "Dataset",
            "Reporting_Group",
            "Measure",
            "Expected_Value",
            "Actual_Value",
            "Difference",
            "Validation_Passed"
        ]
    )

    write_report(
        OUTPUTS["relationships"],

        relationship_validation,

        [
            "Run_ID",
            "Parent_Dataset",
            "Parent_Key",
            "Child_Dataset",
            "Child_Key",
            "Orphan_Records",
            "Validation_Passed"
        ]
    )

    write_report(
        OUTPUTS["kpis"],

        kpi_register,

        [
            "Run_ID",
            "KPI_ID",
            "KPI_Name",
            "Proposed_Formula",
            "Technical_Readiness",
            "Business_Approved",
            "KPI_Certified"
        ]
    )

    write_report(
        OUTPUTS["risks"],

        risk_register,

        [
            "Run_ID",
            "Risk_ID",
            "Risk_Description",
            "Proposed_Severity",
            "Recommended_Mitigation",
            "Status"
        ]
    )

    write_report(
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

    write_report(
        OUTPUTS["exceptions"],

        exceptions,

        [
            "Run_ID",
            "Phase",
            "Priority",
            "Issue"
        ]
    )

    reports_generated = True

except BaseException as error:

    reports_generated = False

    issue(
        "Critical",

        f"Validation report generation failed: {error}"
    )

    log(
        traceback.format_exc()
    )


# ============================================================
# 29. DEPARTMENTAL TECHNICAL CERTIFICATION DOCUMENT
# ============================================================

if (
    technical_reconciliation_passed

    and reports_generated
):

    phase = "Departmental certification documentation"

    try:

        documentation = [
            "# Finance and Accounting Technical Certification",

            "",

            "## Enterprise Business Health Intelligence",

            "",

            "### Certification scope",

            "",

            "This document establishes the technical and "
            "numerical reconciliation status of the Finance "
            "and Accounting analytical layer.",

            "",

            "It does not constitute an external financial "
            "audit, formal accounting approval or certification "
            "of business financial statements.",

            "",

            "## 1. Certification information",

            "",

            f"- Run ID: {RUN_ID}",

            f"- Certification date: "
            f"{datetime.now():%Y-%m-%d %H:%M:%S}",

            f"- Production database SHA256: "
            f"{database_hash_after}",

            "- Technical reconciliation status: PASSED",

            "- Financial reporting approval: NOT APPROVED",

            "",

            "## 2. Implementation milestones",

            "",

            "| Milestone | Technical status |",

            "|---|---|",

            "| Financial data and accounting assessment | Completed |",

            "| Financial metric definition | Completed |",

            "| Financial SQL view development | Completed |",

            "| Financial precision validation | Completed |",

            "| Financial analytical dataset preparation | Completed |",

            "| Final financial reconciliation | Passed |",

            "",

            "## 3. Analytical dataset inventory",

            "",

            "| Dataset | Records | Validation |",

            "|---|---:|---|"
        ]

        for row in sorted(
            dataset_validation,

            key=lambda item: item["Dataset"]
        ):

            documentation.append(
                f"| {row['Dataset']} | "
                f"{row['Record_Count']:,} | Passed |"
            )

        documentation.extend([
            "",

            "The exported record count includes overlapping "
            "transaction and aggregate reporting grains.",

            "",

            "## 4. Financial integrity controls",

            "",

            f"- General ledger records: {ledger_records:,}",

            f"- Exact debit total: {money_text(ledger_debit)}",

            f"- Exact credit total: {money_text(ledger_credit)}",

            f"- Exact balance difference: "
            f"{money_text(ledger_debit - ledger_credit)}",

            f"- Transaction-level mismatches: {ledger_mismatches}",

            f"- Financial SQL views: {len(EXPECTED_VIEWS)}",

            f"- Analytical datasets: {len(dataset_validation)}",

            f"- Validated dimensional relationships: "
            f"{len(relationship_validation)}",

            "- Production database unchanged: True",

            "- Published analytical datasets unchanged: True",

            "",

            "## 5. Provisional annual financial results",

            "",

            "Reporting currency remains unconfirmed. "
            "Amounts are expressed in source monetary units.",

            "",

            "| Fiscal year | Observed periods | Net revenue | "
            "Gross profit | Operating profit | Profit before tax |",

            "|---|---:|---:|---:|---:|---:|"
        ])

        for row in sorted(
            annual_profit_results,

            key=lambda item: item["FiscalYear"]
        ):

            documentation.append(
                f"| {row['FiscalYear']} | "
                f"{row['ObservedReportingPeriods']} | "
                f"{row['NetRevenue']} | "
                f"{row['GrossProfit']} | "
                f"{row['OperatingProfit']} | "
                f"{row['ProfitBeforeTax']} |"
            )

        documentation.extend([
            "",

            "Observed periods do not independently establish "
            "complete fiscal years.",

            "",

            "## 6. Financial KPI readiness",

            "",

            "| KPI | Technical readiness |",

            "|---|---|"
        ])

        for row in kpi_register:

            documentation.append(
                f"| {row['KPI_Name']} | "
                f"{row['Technical_Readiness']} |"
            )

        documentation.extend([
            "",

            "Six financial KPIs are technically reconciled "
            "under provisional definitions.",

            "Six financial KPIs remain deferred.",

            "No financial KPI has received formal business "
            "certification.",

            "",

            "## 7. Outstanding financial risks",

            "",

            "| Risk | Proposed severity | Recommended mitigation |",

            "|---|---|---|"
        ])

        for row in sorted(
            risk_register,

            key=lambda item: item["Risk_ID"]
        ):

            documentation.append(
                f"| {row['Risk_ID']}: "
                f"{row['Risk_Description']} | "
                f"{row['Proposed_Severity']} | "
                f"{row['Recommended_Mitigation']} |"
            )

        documentation.extend([
            "",

            "## 8. Financial calculation standards",

            "",

            "Authoritative monetary calculations use "
            "validated integer minor units with a scaling "
            "factor of 100.",

            "",

            "Financial ratios must be recalculated from "
            "aggregated monetary measures rather than "
            "averaging precomputed percentages.",

            "",

            "Opening and closing journal entries are excluded "
            "from provisional operating performance measures.",

            "",

            "The monthly trial balance represents monthly "
            "ledger movements, not cumulative closing balances.",

            "",

            "## 9. Analytical modelling requirements",

            "",

            "Dimension-to-fact relationships have been "
            "technically validated.",

            "",

            "Actual Power BI semantic model relationships "
            "and Excel calculation compatibility remain "
            "subject to application-level testing.",

            "",

            "Transaction and aggregate fact tables must "
            "not be combined in a manner that duplicates "
            "financial activity.",

            "",

            "## 10. Certification conclusion",

            "",

            "The Finance and Accounting analytical layer "
            "has passed final technical reconciliation.",

            "",

            "The project is ready to proceed to Sales and "
            "Customer Management SQL analytical development.",

            "",

            "Outstanding financial business review "
            "requirements remain open and must be retained "
            "throughout subsequent analytical stages."
        ])

        documentation_path = (
            DOCUMENTATION
            / "Finance_Accounting_Technical_Certification.md"
        )

        write_text(
            documentation_path,

            "\n".join(documentation) + "\n"
        )

        documentation_generated = True

        log(
            f"Documentation saved: "
            f"{documentation_path.name}"
        )

    except BaseException as error:

        documentation_generated = False

        issue(
            "Critical",

            f"Certification documentation failed: {error}"
        )


# ============================================================
# 30. FINAL CERTIFICATION STATUS
# ============================================================

passed_controls = sum(
    row["Passed"]

    for row in controls
)

failed_controls = (
    len(controls)
    - passed_controls
)

critical_exceptions = sum(
    row["Priority"] == "Critical"

    for row in exceptions
)

review_exceptions = sum(
    row["Priority"] == "Review"

    for row in exceptions
)

measure_failures = sum(
    not row["Validation_Passed"]

    for row in measure_reconciliation
)

technically_ready_kpis = sum(
    row["Technically_Reconciled"]

    for row in kpi_register
)

deferred_kpis = (
    len(kpi_register)
    - technically_ready_kpis
)

success_rate = (
    passed_controls / len(controls) * 100

    if controls

    else 0
)

final_certification_passed = (
    technical_reconciliation_passed

    and reports_generated

    and documentation_generated

    and failed_controls == 0

    and critical_exceptions == 0

    and measure_failures == 0
)

elapsed_seconds = (
    datetime.now()
    - START_TIME
).total_seconds()


# ============================================================
# 31. FINAL EXECUTIVE SUMMARY
# ============================================================

summary = [
    "=" * 70,

    "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",

    "FINAL FINANCIAL VIEW RECONCILIATION",

    "STAGE 4.7.2.6",

    "=" * 70,

    f"Run ID: {RUN_ID}",

    "",

    "PRODUCTION DATABASE PROTECTION",

    "-" * 70,

    f"Production database: {DATABASE}",

    f"Database checksum before: {database_hash_before}",

    f"Database checksum after: {database_hash_after}",

    f"Production database unchanged: {database_unchanged}",

    f"Published analytical datasets unchanged: "
    f"{datasets_unchanged}",

    "",

    "FINANCIAL CERTIFICATION EVIDENCE",

    "-" * 70,

    f"Historical evidence files registered: "
    f"{len(evidence_register)}",

    "",

    "FINANCIAL ANALYTICAL DATASETS",

    "-" * 70
]

for row in dataset_validation:

    summary.append(
        f"{row['Dataset']}: "
        f"{row['Record_Count']:,} records; "
        f"validation passed"
    )

summary.extend([
    "",

    "LEDGER RECONCILIATION",

    "-" * 70,

    f"Ledger records independently reconciled: "
    f"{ledger_records:,}",

    f"Ledger transaction mismatches: "
    f"{ledger_mismatches}",

    f"Exact ledger debit: "
    f"{money_text(ledger_debit)}",

    f"Exact ledger credit: "
    f"{money_text(ledger_credit)}",

    f"Exact ledger balance difference: "
    f"{money_text(ledger_debit - ledger_credit)}",

    f"Opening ledger records: "
    f"{ledger_opening}",

    f"Closing ledger records: "
    f"{ledger_closing}",

    f"Unallocated ledger records: "
    f"{ledger_unallocated:,}",

    "",

    "PROVISIONAL ANNUAL FINANCIAL PERFORMANCE",

    "-" * 70,

    "Reporting currency: Unconfirmed"
])

for row in sorted(
    annual_profit_results,

    key=lambda item: item["FiscalYear"]
):

    summary.append(
        f"Fiscal year {row['FiscalYear']}: "
        f"{row['ObservedReportingPeriods']} observed periods; "
        f"profit before tax {row['ProfitBeforeTax']}"
    )

summary.extend([
    "",

    "OUTSTANDING FINANCIAL RISKS",

    "-" * 70
])

for row in risk_register:

    summary.append(
        f"{row['Risk_ID']} "
        f"[{row['Proposed_Severity']}]: "
        f"{row['Risk_Description']}"
    )

summary.extend([
    "",

    "=" * 70,

    "FINAL FINANCE AND ACCOUNTING CERTIFICATION",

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

    f"Financial measure comparisons: "
    f"{len(measure_reconciliation):,}",

    f"Financial measure reconciliation failures: "
    f"{measure_failures}",

    f"Analytical datasets independently validated: "
    f"{len(dataset_validation)}",

    f"Total analytical records independently validated: "
    f"{sum(row['Record_Count'] for row in dataset_validation):,}",

    f"Dimensional relationships independently validated: "
    f"{len(relationship_validation)}",

    f"Financial KPI definitions assessed: "
    f"{len(kpi_register)}",

    f"Technically reconciled provisional KPIs: "
    f"{technically_ready_kpis}",

    f"Deferred financial KPIs: "
    f"{deferred_kpis}",

    f"Outstanding financial risks documented: "
    f"{len(risk_register)}",

    f"Production database unchanged: "
    f"{database_unchanged}",

    f"Published analytical datasets unchanged: "
    f"{datasets_unchanged}",

    f"Validation execution completed: "
    f"{execution_completed}",

    f"Validation reports generated: "
    f"{reports_generated}",

    f"Certification documentation generated: "
    f"{documentation_generated}",

    f"Final financial reconciliation passed: "
    f"{final_certification_passed}",

    f"Finance and Accounting technically certified: "
    f"{final_certification_passed}",

    f"Stage 4.7.2 technically completed: "
    f"{final_certification_passed}",

    f"Ready for Stage 4.7.3 Sales and Customer Management: "
    f"{final_certification_passed}",

    "Financial reporting currency confirmed: False",

    "Financial KPIs certified: 0",

    "Financial reporting approved: False",

    "External financial audit completed: False",

    "Excel application validation completed: False",

    "Power BI application validation completed: False",

    "Certification scope: Internal technical and numerical "
    "reconciliation of the financial analytical layer",

    f"Execution time in seconds: "
    f"{elapsed_seconds:.2f}",

    f"Completion date: "
    f"{datetime.now():%Y-%m-%d %H:%M:%S}"
])

summary_text = "\n".join(summary)

try:

    write_report(
        OUTPUTS["exceptions"],

        exceptions,

        [
            "Run_ID",
            "Phase",
            "Priority",
            "Issue"
        ]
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
        "Final financial reconciliation passed: "
        f"{final_certification_passed}"
    )

    log(
        "Finance and Accounting technically certified: "
        f"{final_certification_passed}"
    )

    log("=" * 70)

except BaseException as error:

    final_certification_passed = False

    print(
        f"Final certification output failed: {error}",

        flush=True
    )


# ============================================================
# 32. EXECUTION EXIT STATUS
# ============================================================

if not final_certification_passed:

    raise SystemExit(1)

raise SystemExit(0)