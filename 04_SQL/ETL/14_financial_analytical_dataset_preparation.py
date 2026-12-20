"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
============================================================
Stage 4.7.2.5
Financial Analytical Dataset Preparation

Script:
    14_financial_analytical_dataset_preparation.py

Version:
    1.0

Objectives:
    1. Extract validated financial SQL views.
    2. Prepare financial dimension and fact tables.
    3. Preserve exact monetary precision.
    4. Validate analytical primary and foreign keys.
    5. Reconcile exported financial datasets.
    6. Establish Power BI and Excel import specifications.
    7. Protect the production SQLite database.

Database access:
    READ ONLY

Certification scope:
    Technical analytical dataset preparation.

Financial classifications and accounting definitions
remain provisional.
============================================================
"""

import csv
import hashlib
import os
import re
import shutil
import sqlite3
import traceback

from collections import defaultdict
from datetime import datetime, date
from decimal import Decimal, getcontext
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

PRECISION_SUMMARY = (
    VALIDATION
    / "125_financial_precision_summary.txt"
)

ANALYTICAL_ROOT = (
    ROOT
    / "02_Data"
    / "Processed"
    / "03_Analytical_Datasets"
)

FINANCE_ROOT = (
    ANALYTICAL_ROOT
    / "01_Finance_Accounting"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

STAGING_ROOT = (
    ANALYTICAL_ROOT
    / f".finance_staging_{RUN_ID}"
)

DIMENSIONS = STAGING_ROOT / "Dimensions"

FACTS = STAGING_ROOT / "Facts"

EXPECTED_LEDGER_RECORDS = 815921

EXPECTED_DEBIT_MINOR = 73194990831

EXPECTED_CREDIT_MINOR = 73194990831

EXPECTED_ACCOUNT_COUNT = 104

EXPECTED_MONTHS = 38

EXPECTED_QUARTERS = 13

EXPECTED_YEARS = 4

EXPECTED_ACCOUNT_ACTIVITY = 2247

EXPECTED_COST_CENTRE_GROUPS = 396

EXPECTED_UNALLOCATED_LEDGER_RECORDS = 115623

EXPECTED_OPENING_RECORDS = 18

EXPECTED_CLOSING_RECORDS = 134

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
    "GrossProfitMarginPct",
    "OperatingProfitMarginPct"
}

UNALLOCATED_KEY = "__UNALLOCATED__"

RATIO_TOLERANCE = Decimal("0.00000001")

VALIDATION.mkdir(
    parents=True,
    exist_ok=True
)

DOCUMENTATION.mkdir(
    parents=True,
    exist_ok=True
)

ANALYTICAL_ROOT.mkdir(
    parents=True,
    exist_ok=True
)

OUTPUTS = {
    "inventory":
        VALIDATION
        / "127_financial_dataset_inventory.csv",

    "schema":
        VALIDATION
        / "128_financial_dataset_schema.csv",

    "reconciliation":
        VALIDATION
        / "129_financial_dataset_reconciliation.csv",

    "keys":
        VALIDATION
        / "130_financial_dimension_key_validation.csv",

    "relationships":
        VALIDATION
        / "131_financial_dataset_relationships.csv",

    "types":
        VALIDATION
        / "132_financial_dataset_import_type_mapping.csv",

    "controls":
        VALIDATION
        / "133_financial_dataset_preparation_controls.csv",

    "exceptions":
        VALIDATION
        / "134_financial_dataset_preparation_exceptions.csv",

    "summary":
        VALIDATION
        / "135_financial_dataset_preparation_summary.txt",

    "log":
        VALIDATION
        / "136_financial_dataset_preparation_execution.log"
}


# ============================================================
# 2. EXECUTION STATE
# ============================================================

phase = "Initialisation"

connection = None

controls = []
exceptions = []
inventory = []
schema_register = []
reconciliation = []
key_validation = []
relationships = []
type_mapping = []

dataset_registry = {}

database_hash_before = None
database_hash_after = None
certified_database_hash = None

execution_completed = False
datasets_published = False

preserved_dataset_path = None

account_keys = set()
period_keys = set()
cost_centre_keys = set()

ledger_records = 0

ledger_debit_minor = 0
ledger_credit_minor = 0

ledger_unallocated = 0

ledger_opening = 0
ledger_closing = 0

ledger_management_totals = defaultdict(int)

ledger_monthly_totals = defaultdict(
    lambda: defaultdict(int)
)

ledger_account_totals = defaultdict(
    lambda: defaultdict(int)
)

ledger_cost_totals = defaultdict(
    lambda: defaultdict(int)
)

ledger_income_totals = defaultdict(
    lambda: defaultdict(int)
)

monthly_rows = []
quarterly_rows = []
annual_rows = []

business_review_requirements = [
    "Financial reporting currency remains unconfirmed.",

    "Financial account categories and management "
    "expense classifications remain provisional.",

    "Budget and BudgetLine reconciliation remains "
    "unresolved. Budget variance is excluded.",

    "Observed reporting periods do not independently "
    "establish complete fiscal years.",

    "Calculated profit before tax remains subject "
    "to accounting definition approval.",

    "Monthly trial balance represents monthly ledger "
    "movements rather than cumulative closing balances.",

    "JournalEntry.TotalAmount accounting definition "
    "remains subject to reconciliation.",

    "Actual Excel and Power BI import and calculation "
    "testing remains pending.",

    "Formal business rounding policy remains unapproved."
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
            f"Required summary field missing: {label}"
        )

    if len(set(matches)) != 1:

        raise RuntimeError(
            f"Conflicting summary values: {label}"
        )

    return matches[-1]


def require_integer(value):

    if type(value) is not int:

        raise TypeError(
            f"Expected INTEGER; received "
            f"{type(value).__name__}: {value}"
        )

    return value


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


def money_text(minor):

    return format(
        Decimal(minor) / Decimal("100"),
        ".2f"
    )


def calculate_ratio(numerator, denominator):

    if denominator <= 0:

        return None

    return (
        Decimal(numerator)
        / Decimal(denominator)
        * Decimal("100")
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


def cost_centre_key(value):

    if value is None or value == "":

        return UNALLOCATED_KEY

    return str(value)


def normalise_value(value):

    if value is None:

        return ""

    if isinstance(value, Decimal):

        return format(value, "f")

    return value


def canonical_row(row, fields):

    return [
        str(normalise_value(row.get(field)))

        for field in fields
    ]


def update_row_hash(digest, values):

    # Length-prefix encoding prevents delimiter ambiguity.

    for value in values:

        encoded = value.encode("utf-8")

        digest.update(
            len(encoded).to_bytes(8, "big")
        )

        digest.update(encoded)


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


def write_report(path, records, default_fields):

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


def complete_income_formulas(group):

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


def add_income_group(target, source):

    for field in BASE_MONEY_FIELDS:

        target[field] += require_integer(
            source[field]
        )


def compare_amount(
    dataset,
    group,
    measure,
    expected,
    actual
):

    passed = expected == actual

    reconciliation.append({
        "Run_ID": RUN_ID,
        "Dataset": dataset,
        "Reporting_Group": str(group),
        "Measure": measure,
        "Expected_Value": expected,
        "Actual_Value": actual,
        "Difference": actual - expected,
        "Validation_Passed": passed
    })

    return passed


def compare_ratio(expected, actual):

    if expected is None:

        return actual is None

    if actual is None:

        return False

    return (
        abs(
            Decimal(str(actual)) - expected
        )
        <= RATIO_TOLERANCE
    )


def add_monetary_display_fields(row):

    result = dict(row)

    for field, value in row.items():

        if field.endswith("Minor"):

            if value is None:

                result[
                    field[:-5] + "Amount"
                ] = None

            else:

                result[
                    field[:-5] + "Amount"
                ] = money_text(
                    require_integer(value)
                )

    return result


# ============================================================
# 4. DATASET EXPORT AND INDEPENDENT CSV VALIDATION
# ============================================================

def export_dataset(
    filename,
    rows,
    dataset_type,
    grain,
    primary_key,
    source,
    expected_count=None,
    foreign_keys=None
):

    foreign_keys = foreign_keys or {}

    folder = (
        DIMENSIONS

        if dataset_type == "Dimension"

        else FACTS
    )

    path = folder / filename

    iterator = iter(rows)

    first_row = next(
        iterator,
        None
    )

    if first_row is None:

        raise RuntimeError(
            f"Dataset unexpectedly empty: {filename}"
        )

    fields = list(first_row.keys())

    for key in primary_key:

        if key not in fields:

            raise RuntimeError(
                f"Primary key field missing: "
                f"{filename}.{key}"
            )

    for key in foreign_keys:

        if key not in fields:

            raise RuntimeError(
                f"Foreign key field missing: "
                f"{filename}.{key}"
            )

    seen_keys = set()

    null_counts = defaultdict(int)

    observed_types = defaultdict(set)

    foreign_key_failures = defaultdict(int)

    source_digest = hashlib.sha256()

    monetary_totals = defaultdict(int)

    record_count = 0

    def combined_iterator():

        yield first_row

        yield from iterator

    log(
        f"Exporting {filename}"
    )

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.writer(file)

        writer.writerow(fields)

        for row in combined_iterator():

            if set(row) != set(fields):

                raise RuntimeError(
                    f"Inconsistent export schema: "
                    f"{filename}"
                )

            record_count += 1

            key = tuple(
                str(row[column])

                for column in primary_key
            )

            if any(
                row[column] is None
                or str(row[column]) == ""

                for column in primary_key
            ):

                raise RuntimeError(
                    f"Missing primary key: "
                    f"{filename}, row {record_count}"
                )

            if key in seen_keys:

                raise RuntimeError(
                    f"Duplicate primary key: "
                    f"{filename}, {key}"
                )

            seen_keys.add(key)

            for column, allowed_values in (
                foreign_keys.items()
            ):

                if str(row[column]) not in allowed_values:

                    foreign_key_failures[column] += 1

            for column, value in row.items():

                if value is None or value == "":

                    null_counts[column] += 1

                else:

                    observed_types[column].add(
                        type(value).__name__
                    )

                if (
                    column.endswith("Minor")

                    and value is not None
                ):

                    monetary_totals[column] += (
                        require_integer(value)
                    )

            values = canonical_row(
                row,
                fields
            )

            update_row_hash(
                source_digest,
                values
            )

            writer.writerow(values)

            if record_count % 100000 == 0:

                log(
                    f"{filename}: "
                    f"{record_count:,} rows exported"
                )

        file.flush()

        os.fsync(file.fileno())

    if expected_count is not None:

        check(
            f"{filename}: expected record count",
            expected_count,
            record_count
        )

    check(
        f"{filename}: unique primary keys",
        record_count,
        len(seen_keys)
    )

    key_validation.append({
        "Run_ID": RUN_ID,
        "Dataset": filename,
        "Dataset_Type": dataset_type,
        "Primary_Key": " + ".join(primary_key),
        "Record_Count": record_count,
        "Unique_Key_Count": len(seen_keys),
        "Missing_Key_Count": 0,
        "Duplicate_Key_Count": 0,
        "Validation_Passed": True
    })

    for column in foreign_keys:

        check(
            f"{filename}: {column} orphan records",
            0,
            foreign_key_failures[column]
        )

    # Independently reopen and validate the CSV.

    csv_digest = hashlib.sha256()

    csv_count = 0

    csv_monetary_totals = defaultdict(int)

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.reader(file)

        actual_header = next(reader)

        check(
            f"{filename}: exported column order",
            fields,
            actual_header
        )

        monetary_positions = {
            index: column

            for index, column in enumerate(fields)

            if column.endswith("Minor")
        }

        for values in reader:

            csv_count += 1

            if len(values) != len(fields):

                raise RuntimeError(
                    f"Invalid CSV row width: "
                    f"{filename}"
                )

            update_row_hash(
                csv_digest,
                values
            )

            for index, column in (
                monetary_positions.items()
            ):

                value = values[index]

                if value != "":

                    csv_monetary_totals[column] += (
                        int(value)
                    )

    check(
        f"{filename}: CSV record reconciliation",
        record_count,
        csv_count
    )

    check(
        f"{filename}: CSV content reconciliation",
        source_digest.hexdigest(),
        csv_digest.hexdigest()
    )

    check(
        f"{filename}: monetary totals preserved",
        dict(monetary_totals),
        dict(csv_monetary_totals)
    )

    for field, expected in monetary_totals.items():

        compare_amount(
            filename,
            "Complete exported dataset",
            field,
            expected,
            csv_monetary_totals[field]
        )

    relative_path = (
        path.relative_to(STAGING_ROOT)
    )

    inventory.append({
        "Run_ID": RUN_ID,
        "Dataset": filename,
        "Dataset_Type": dataset_type,
        "Reporting_Grain": grain,
        "Source": source,
        "Record_Count": record_count,
        "Column_Count": len(fields),
        "Primary_Key": " + ".join(primary_key),
        "File_Size_Bytes": path.stat().st_size,
        "SHA256": sha256_file(path),
        "Relative_Path": str(relative_path),
        "Technical_Validation_Passed": True,
        "Business_Reporting_Approved": False
    })

    for position, field in enumerate(
        fields,
        start=1
    ):

        schema_register.append({
            "Run_ID": RUN_ID,
            "Dataset": filename,
            "Column_Position": position,
            "Column_Name": field,
            "Observed_Python_Types": " | ".join(
                sorted(observed_types[field])
            ),
            "Missing_Values": null_counts[field],
            "Primary_Key_Component":
                field in primary_key,
            "Foreign_Key":
                field in foreign_keys,
            "Monetary_Minor_Unit":
                field.endswith("Minor")
        })

        # Explicit import policy prevents identifier
        # conversion and accidental ratio aggregation.

        if field.endswith("Minor"):

            python_type = "int"
            powerbi_type = "Whole Number"
            excel_type = "Numeric whole number"
            aggregation = "Sum within valid fact grain"

        elif field in RATIO_FIELDS:

            python_type = "Decimal or float"
            powerbi_type = "Decimal Number"
            excel_type = "Numeric"
            aggregation = "Do not summarize"

        elif field.endswith("Amount"):

            python_type = "Decimal from text"
            powerbi_type = "Fixed Decimal Number"
            excel_type = "Numeric for presentation"
            aggregation = (
                "Display only; use minor units "
                "for authoritative totals"
            )

        elif (
            field.endswith("ID")

            or field.endswith("Key")

            or field == "AccountNumber"

            or field == "VoucherNumber"

            or field == "EntryNumber"
        ):

            python_type = "str"
            powerbi_type = "Text"
            excel_type = "Text"
            aggregation = "Do not summarize"

        elif field in {
            "PostingDate",
            "FirstPostingDate",
            "LastPostingDate",
            "PeriodStartDate",
            "PeriodEndDate"
        }:

            python_type = "date"
            powerbi_type = "Date"
            excel_type = "Date"
            aggregation = "Do not summarize"

        elif observed_types[field] == {"int"}:

            python_type = "int"
            powerbi_type = "Whole Number"
            excel_type = "Numeric whole number"

            aggregation = (
                "Sum within valid fact grain"

                if field == "LedgerRecordCount"

                else "Do not summarize"
            )

        else:

            python_type = "str"
            powerbi_type = "Text"
            excel_type = "Text"
            aggregation = "Do not summarize"

        type_mapping.append({
            "Run_ID": RUN_ID,
            "Dataset": filename,
            "Column_Name": field,
            "Python_Type": python_type,
            "Power_BI_Type": powerbi_type,
            "Excel_Type": excel_type,
            "Aggregation_Policy": aggregation,
            "Actual_Application_Import_Tested": False
        })

    dataset_registry[filename] = {
        "Record_Count": record_count,
        "Monetary_Totals": dict(monetary_totals),
        "Path": path
    }

    log(
        f"Dataset validated: {filename}; "
        f"{record_count:,} records"
    )

    return record_count


# ============================================================
# 5. DIMENSION RELATIONSHIP REGISTER
# ============================================================

def register_relationship(
    parent_dataset,
    parent_key,
    child_dataset,
    child_key,
    cardinality="One-to-many"
):

    relationships.append({
        "Run_ID": RUN_ID,
        "Parent_Dataset": parent_dataset,
        "Parent_Key": parent_key,
        "Child_Dataset": child_dataset,
        "Child_Key": child_key,
        "Cardinality": cardinality,
        "Cross_Filter_Direction": "Single",
        "Orphan_Records": 0,
        "Technical_Key_Validation_Passed": True,
        "Power_BI_Relationship_Created": False
    })


# ============================================================
# 6. MAIN EXECUTION
# ============================================================

try:

    log("=" * 70)

    log(
        "FINANCIAL ANALYTICAL DATASET PREPARATION"
    )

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

    check(
        "Production database exists",
        True,
        DATABASE.is_file()
    )

    check(
        "Financial precision summary exists",
        True,
        PRECISION_SUMMARY.is_file()
    )

    precision_text = (
        PRECISION_SUMMARY.read_text(
            encoding="utf-8-sig"
        )
    )

    required_certification = {
        "Financial precision validation passed":
            "True",

        "Production database unchanged":
            "True",

        "Validation execution completed":
            "True",

        "Validation controls failed":
            "0",

        "Critical exceptions":
            "0",

        "Monetary aggregation failures":
            "0",

        "Financial ratio validation failures":
            "0",

        "Reporting period reconciliation failures":
            "0",

        "Ready for financial analytical dataset preparation":
            "True"
    }

    for field, expected in (
        required_certification.items()
    ):

        check(
            f"Stage 13: {field}",
            expected,
            summary_value(
                precision_text,
                field
            )
        )

    certified_database_hash = summary_value(
        precision_text,
        "Database checksum after"
    ).upper()

    check(
        "Certified checksum format valid",
        True,
        bool(
            re.fullmatch(
                r"[A-F0-9]{64}",
                certified_database_hash
            )
        )
    )

    check(
        "Database sidecars absent",
        [],
        sidecars(DATABASE)
    )

    database_hash_before = sha256_file(
        DATABASE
    )

    check(
        "Production database checksum",
        certified_database_hash,
        database_hash_before
    )

    check(
        "Staging directory does not exist",
        False,
        STAGING_ROOT.exists()
    )

    DIMENSIONS.mkdir(
        parents=True,
        exist_ok=False
    )

    FACTS.mkdir(
        parents=True,
        exist_ok=False
    )


    # ========================================================
    # 8. READ-ONLY DATABASE CONNECTION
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
        "Financial view inventory",

        sorted(EXPECTED_VIEWS),

        sorted(actual_views)
    )


    # ========================================================
    # 9. FINANCIAL ACCOUNT DIMENSION
    # ========================================================

    phase = "Account dimension preparation"

    account_rows = [
        dict(row)

        for row in connection.execute("""
            SELECT *
            FROM vw_fin_account_mapping
            ORDER BY AccountID
        """)
    ]

    check(
        "Account mapping record count",
        EXPECTED_ACCOUNT_COUNT,
        len(account_rows)
    )

    account_lookup = {}

    for row in account_rows:

        account_id = str(
            row["AccountID"]
        )

        if account_id in account_lookup:

            raise RuntimeError(
                f"Duplicate AccountID: {account_id}"
            )

        if row["MappingConsistent"] != 1:

            raise RuntimeError(
                f"Inconsistent account mapping: "
                f"{account_id}"
            )

        row["AccountID"] = account_id

        row["ClassificationStatus"] = "Provisional"

        row["BusinessClassificationApproved"] = 0

        account_lookup[account_id] = row

    account_keys = set(
        account_lookup
    )

    export_dataset(
        filename="fin_dim_account.csv",

        rows=account_rows,

        dataset_type="Dimension",

        grain="One row per financial account",

        primary_key=["AccountID"],

        source="vw_fin_account_mapping",

        expected_count=EXPECTED_ACCOUNT_COUNT
    )


    # ========================================================
    # 10. REPORTING PERIOD DIMENSION
    # ========================================================

    phase = "Reporting period dimension preparation"

    period_rows = []

    period_lookup = {}

    period_source = connection.execute("""
        SELECT
            FiscalYear,
            FiscalPeriod,
            MIN(PostingDate) AS FirstPostingDate,
            MAX(PostingDate) AS LastPostingDate,
            COUNT(*) AS LedgerRecordCount
        FROM GLEntry
        GROUP BY
            FiscalYear,
            FiscalPeriod
        ORDER BY
            FiscalYear,
            FiscalPeriod
    """)

    month_names = [
        "January", "February", "March",
        "April", "May", "June",
        "July", "August", "September",
        "October", "November", "December"
    ]

    for row in period_source:

        year = int(
            row["FiscalYear"]
        )

        period = int(
            row["FiscalPeriod"]
        )

        quarter = fiscal_quarter(
            period
        )

        key = period_key(
            year,
            period
        )

        first_date = date.fromisoformat(
            row["FirstPostingDate"]
        )

        last_date = date.fromisoformat(
            row["LastPostingDate"]
        )

        if (
            first_date.year != year

            or last_date.year != year

            or first_date.month != period

            or last_date.month != period
        ):

            raise RuntimeError(
                f"Fiscal period and posting date "
                f"mismatch: {key}"
            )

        start_date = date(
            year,
            period,
            1
        )

        if period == 12:

            next_month = date(
                year + 1,
                1,
                1
            )

        else:

            next_month = date(
                year,
                period + 1,
                1
            )

        from datetime import timedelta

        end_date = (
            next_month
            - timedelta(days=1)
        )

        record = {
            "PeriodKey": key,

            "FiscalYear": year,

            "FiscalPeriod": period,

            "FiscalQuarter": quarter,

            "QuarterKey": quarter_key(
                year,
                quarter
            ),

            "MonthName": month_names[
                period - 1
            ],

            "MonthShortName": month_names[
                period - 1
            ][:3],

            "YearMonth": key,

            "YearMonthSort": (
                year * 100 + period
            ),

            "PeriodStartDate":
                start_date.isoformat(),

            "PeriodEndDate":
                end_date.isoformat(),

            "FirstPostingDate":
                first_date.isoformat(),

            "LastPostingDate":
                last_date.isoformat(),

            "PeriodObserved": 1,

            "PeriodCompletenessConfirmed": 0
        }

        if key in period_lookup:

            raise RuntimeError(
                f"Duplicate reporting period: {key}"
            )

        period_lookup[key] = record

        period_rows.append(record)

    period_keys = set(
        period_lookup
    )

    check(
        "Observed reporting periods",
        EXPECTED_MONTHS,
        len(period_rows)
    )

    export_dataset(
        filename="fin_dim_reporting_period.csv",

        rows=period_rows,

        dataset_type="Dimension",

        grain="One row per observed fiscal month",

        primary_key=["PeriodKey"],

        source="GLEntry fiscal period coverage",

        expected_count=EXPECTED_MONTHS
    )


    # ========================================================
    # 11. COST CENTRE DIMENSION
    # ========================================================

    phase = "Cost centre dimension preparation"

    cost_source = [
        dict(row)

        for row in connection.execute("""
            SELECT *
            FROM CostCenter
            ORDER BY CostCenterID
        """)
    ]

    check(
        "Cost centre source populated",
        True,
        bool(cost_source)
    )

    cost_rows = []

    cost_lookup = {}

    for row in cost_source:

        source_id = row["CostCenterID"]

        if source_id is None or source_id == "":

            raise RuntimeError(
                "Missing CostCenterID."
            )

        key = str(source_id)

        if key == UNALLOCATED_KEY:

            raise RuntimeError(
                "Reserved unallocated key conflicts "
                "with source data."
            )

        if key in cost_lookup:

            raise RuntimeError(
                f"Duplicate cost centre: {key}"
            )

        record = dict(row)

        record["CostCenterID"] = key

        record["CostCenterKey"] = key

        record["IsUnallocated"] = 0

        cost_lookup[key] = record

        cost_rows.append(record)

    # Add a clearly labelled analytical member.
    # This does not create a source business record.

    unallocated = {
        field: None

        for field in cost_rows[0]
    }

    unallocated["CostCenterKey"] = (
        UNALLOCATED_KEY
    )

    unallocated["CostCenterID"] = None

    unallocated["CostCenterName"] = "Unallocated"

    unallocated["IsUnallocated"] = 1

    cost_lookup[
        UNALLOCATED_KEY
    ] = unallocated

    cost_rows.append(
        unallocated
    )

    cost_centre_keys = set(
        cost_lookup
    )

    export_dataset(
        filename="fin_dim_cost_centre.csv",

        rows=cost_rows,

        dataset_type="Dimension",

        grain=(
            "One row per source cost centre "
            "plus unallocated member"
        ),

        primary_key=["CostCenterKey"],

        source="CostCenter",

        expected_count=len(cost_source) + 1
    )


    # ========================================================
    # 12. GENERAL LEDGER FACT
    # ========================================================

    phase = "General ledger fact preparation"

    income_category_mapping = {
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

    def ledger_generator():

        global ledger_records

        global ledger_debit_minor
        global ledger_credit_minor

        global ledger_unallocated

        global ledger_opening
        global ledger_closing

        query = """
            SELECT *
            FROM vw_fin_general_ledger
            ORDER BY GLEntryID
        """

        for source_row in connection.execute(query):

            row = dict(source_row)

            ledger_records += 1

            account_id = str(
                row["AccountID"]
            )

            key = period_key(
                row["FiscalYear"],
                row["FiscalPeriod"]
            )

            cost_key = cost_centre_key(
                row["CostCenterID"]
            )

            debit = require_integer(
                row["DebitMinor"]
            )

            credit = require_integer(
                row["CreditMinor"]
            )

            if debit != exact_minor(
                row["OriginalDebit"]
            ):

                raise RuntimeError(
                    f"Debit conversion mismatch: "
                    f"{row['GLEntryID']}"
                )

            if credit != exact_minor(
                row["OriginalCredit"]
            ):

                raise RuntimeError(
                    f"Credit conversion mismatch: "
                    f"{row['GLEntryID']}"
                )

            ledger_debit_minor += debit

            ledger_credit_minor += credit

            movement = debit - credit

            classification = row[
                "TransactionClassification"
            ]

            category = row[
                "FinancialCategory"
            ]

            if classification not in {
                "Opening",
                "Closing",
                "Ordinary"
            }:

                raise RuntimeError(
                    f"Invalid ledger classification: "
                    f"{classification}"
                )

            if cost_key == UNALLOCATED_KEY:

                ledger_unallocated += 1

            if classification == "Opening":

                ledger_opening += 1

            elif classification == "Closing":

                ledger_closing += 1

            monthly = ledger_monthly_totals[key]

            monthly["DebitMinor"] += debit

            monthly["CreditMinor"] += credit

            monthly["LedgerRecordCount"] += 1

            account_group = ledger_account_totals[
                (key, account_id)
            ]

            account_group["TotalDebitMinor"] += debit

            account_group["TotalCreditMinor"] += credit

            account_group[
                "NetDebitMovementMinor"
            ] += movement

            account_group[
                "LedgerRecordCount"
            ] += 1

            movement_field = {
                "Opening": "OpeningMovementMinor",
                "Closing": "ClosingMovementMinor",
                "Ordinary": "OrdinaryMovementMinor"
            }[classification]

            account_group[
                movement_field
            ] += movement

            # Ensure every observed period is represented.

            ledger_income_totals[key]

            if classification == "Ordinary":

                if category in income_category_mapping:

                    field, sign = (
                        income_category_mapping[category]
                    )

                    ledger_income_totals[
                        key
                    ][field] += movement * sign

                if category in {
                    "Operating Expenses",
                    "Cost of Goods Sold"
                }:

                    cost_group = ledger_cost_totals[
                        (key, cost_key)
                    ]

                    cost_group[
                        "LedgerRecordCount"
                    ] += 1

                    if category == "Operating Expenses":

                        cost_group[
                            "OperatingExpensesMinor"
                        ] += movement

                        expense_category = (
                            row["ManagementExpenseCategory"]

                            or "Unclassified operating expense"
                        )

                        management_key = (
                            key,
                            cost_key,
                            expense_category
                        )

                        ledger_management_totals[
                            management_key
                        ] += movement

                    else:

                        cost_group[
                            "COGSMinor"
                        ] += movement

            row["AccountID"] = account_id

            row["PeriodKey"] = key

            row["CostCenterKey"] = cost_key

            row["NetDebitMovementMinor"] = movement

            row["FiscalQuarter"] = fiscal_quarter(
                row["FiscalPeriod"]
            )

            row["ReportingCurrency"] = "Unconfirmed"

            row["ReportingStatus"] = "Provisional"

            yield add_monetary_display_fields(
                row
            )

    export_dataset(
        filename="fin_fact_general_ledger.csv",

        rows=ledger_generator(),

        dataset_type="Fact",

        grain="One row per general ledger entry",

        primary_key=["GLEntryID"],

        source="vw_fin_general_ledger",

        expected_count=EXPECTED_LEDGER_RECORDS,

        foreign_keys={
            "AccountID": account_keys,
            "PeriodKey": period_keys,
            "CostCenterKey": cost_centre_keys
        }
    )

    check(
        "Ledger debit reconciliation",

        EXPECTED_DEBIT_MINOR,

        ledger_debit_minor
    )

    check(
        "Ledger credit reconciliation",

        EXPECTED_CREDIT_MINOR,

        ledger_credit_minor
    )

    check(
        "Ledger exact balance",

        0,

        ledger_debit_minor
        - ledger_credit_minor
    )

    check(
        "Unallocated ledger records",

        EXPECTED_UNALLOCATED_LEDGER_RECORDS,

        ledger_unallocated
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

    for dimension, key in [
        ("fin_dim_account.csv", "AccountID"),

        ("fin_dim_reporting_period.csv", "PeriodKey"),

        ("fin_dim_cost_centre.csv", "CostCenterKey")
    ]:

        register_relationship(
            dimension,
            key,
            "fin_fact_general_ledger.csv",
            key
        )


    # ========================================================
    # 13. ACCOUNT ACTIVITY FACT
    # ========================================================

    phase = "Account activity fact preparation"

    account_activity_rows = []

    observed_account_groups = set()

    account_activity_mismatches = 0

    activity_fields = [
        "LedgerRecordCount",
        "TotalDebitMinor",
        "TotalCreditMinor",
        "NetDebitMovementMinor",
        "OpeningMovementMinor",
        "ClosingMovementMinor",
        "OrdinaryMovementMinor"
    ]

    for source_row in connection.execute("""
        SELECT *
        FROM vw_fin_account_activity
        ORDER BY
            FiscalYear,
            FiscalPeriod,
            AccountID
    """):

        row = dict(source_row)

        row["AccountID"] = str(
            row["AccountID"]
        )

        row["PeriodKey"] = period_key(
            row["FiscalYear"],
            row["FiscalPeriod"]
        )

        group = (
            row["PeriodKey"],
            row["AccountID"]
        )

        if group not in ledger_account_totals:

            raise RuntimeError(
                f"Unexpected account group: {group}"
            )

        observed_account_groups.add(group)

        expected = ledger_account_totals[group]

        for field in activity_fields:

            passed = compare_amount(
                "fin_fact_account_activity.csv",
                group,
                field,
                expected.get(field, 0),
                require_integer(row[field])
            )

            if not passed:

                account_activity_mismatches += 1

        row["ReportingCurrency"] = "Unconfirmed"

        row["ReportingStatus"] = "Provisional"

        account_activity_rows.append(
            add_monetary_display_fields(row)
        )

    check(
        "Account activity group coverage",

        set(ledger_account_totals),

        observed_account_groups
    )

    check(
        "Account activity reconciliation failures",

        0,

        account_activity_mismatches
    )

    export_dataset(
        filename="fin_fact_account_activity.csv",

        rows=account_activity_rows,

        dataset_type="Fact",

        grain="One row per account and fiscal month",

        primary_key=[
            "AccountID",
            "PeriodKey"
        ],

        source="vw_fin_account_activity",

        expected_count=EXPECTED_ACCOUNT_ACTIVITY,

        foreign_keys={
            "AccountID": account_keys,
            "PeriodKey": period_keys
        }
    )

    register_relationship(
        "fin_dim_account.csv",
        "AccountID",
        "fin_fact_account_activity.csv",
        "AccountID"
    )

    register_relationship(
        "fin_dim_reporting_period.csv",
        "PeriodKey",
        "fin_fact_account_activity.csv",
        "PeriodKey"
    )


    # ========================================================
    # 14. MONTHLY TRIAL BALANCE FACT
    # ========================================================

    phase = "Monthly trial balance fact preparation"

    trial_rows = []

    trial_mismatches = 0

    for source_row in connection.execute("""
        SELECT *
        FROM vw_fin_monthly_trial_balance
        ORDER BY FiscalYear, FiscalPeriod
    """):

        row = dict(source_row)

        key = period_key(
            row["FiscalYear"],
            row["FiscalPeriod"]
        )

        row["PeriodKey"] = key

        expected = ledger_monthly_totals[key]

        comparisons = {
            "LedgerRecordCount":
                expected["LedgerRecordCount"],

            "TotalDebitMinor":
                expected["DebitMinor"],

            "TotalCreditMinor":
                expected["CreditMinor"],

            "BalanceDifferenceMinor":
                expected["DebitMinor"]
                - expected["CreditMinor"],

            "PeriodBalanced": 1
        }

        for field, expected_value in (
            comparisons.items()
        ):

            passed = compare_amount(
                "fin_fact_monthly_trial_balance.csv",
                key,
                field,
                expected_value,
                require_integer(row[field])
            )

            if not passed:

                trial_mismatches += 1

        row["ReportingCurrency"] = "Unconfirmed"

        row["ReportingStatus"] = "Provisional"

        trial_rows.append(
            add_monetary_display_fields(row)
        )

    check(
        "Monthly trial balance reconciliation failures",

        0,

        trial_mismatches
    )

    export_dataset(
        filename="fin_fact_monthly_trial_balance.csv",

        rows=trial_rows,

        dataset_type="Fact",

        grain="One row per fiscal month",

        primary_key=["PeriodKey"],

        source="vw_fin_monthly_trial_balance",

        expected_count=EXPECTED_MONTHS,

        foreign_keys={
            "PeriodKey": period_keys
        }
    )

    register_relationship(
        "fin_dim_reporting_period.csv",
        "PeriodKey",
        "fin_fact_monthly_trial_balance.csv",
        "PeriodKey",
        cardinality="One-to-one"
    )


    # ========================================================
    # 15. MONTHLY INCOME STATEMENT FACT
    # ========================================================

    phase = "Monthly income statement preparation"

    monthly_mismatches = 0

    for source_row in connection.execute("""
        SELECT *
        FROM vw_fin_monthly_income_statement
        ORDER BY FiscalYear, FiscalPeriod
    """):

        row = dict(source_row)

        key = period_key(
            row["FiscalYear"],
            row["FiscalPeriod"]
        )

        row["PeriodKey"] = key

        row["FiscalQuarter"] = fiscal_quarter(
            row["FiscalPeriod"]
        )

        row["QuarterKey"] = quarter_key(
            row["FiscalYear"],
            row["FiscalQuarter"]
        )

        expected = complete_income_formulas(
            ledger_income_totals[key]
        )

        for field in MONEY_FIELDS:

            passed = compare_amount(
                "fin_fact_monthly_income_statement.csv",
                key,
                field,
                expected[field],
                require_integer(row[field])
            )

            if not passed:

                monthly_mismatches += 1

        for field in RATIO_FIELDS:

            if not compare_ratio(
                expected[field],
                row[field]
            ):

                monthly_mismatches += 1

        row["PeriodCompletenessConfirmed"] = 0

        monthly_rows.append(row)

    check(
        "Monthly income statement reconciliation failures",

        0,

        monthly_mismatches
    )

    export_dataset(
        filename="fin_fact_monthly_income_statement.csv",

        rows=(
            add_monetary_display_fields(row)

            for row in monthly_rows
        ),

        dataset_type="Fact",

        grain="One row per fiscal month",

        primary_key=["PeriodKey"],

        source="vw_fin_monthly_income_statement",

        expected_count=EXPECTED_MONTHS,

        foreign_keys={
            "PeriodKey": period_keys
        }
    )

    register_relationship(
        "fin_dim_reporting_period.csv",
        "PeriodKey",
        "fin_fact_monthly_income_statement.csv",
        "PeriodKey",
        cardinality="One-to-one"
    )


    # ========================================================
    # 16. QUARTERLY INCOME STATEMENT FACT
    # ========================================================

    phase = "Quarterly income statement preparation"

    quarterly_groups = defaultdict(
        lambda: defaultdict(int)
    )

    quarterly_source_groups = defaultdict(
        lambda: defaultdict(int)
    )

    quarterly_periods = defaultdict(set)

    quarterly_dates = defaultdict(list)

    for row in monthly_rows:

        year = int(
            row["FiscalYear"]
        )

        quarter = fiscal_quarter(
            row["FiscalPeriod"]
        )

        group = (
            year,
            quarter
        )

        add_income_group(
            quarterly_groups[group],
            row
        )

        quarterly_periods[group].add(
            int(row["FiscalPeriod"])
        )

        quarterly_dates[group].extend([
            row["FirstPostingDate"],
            row["LastPostingDate"]
        ])

    for key, values in ledger_income_totals.items():

        year, period = map(
            int,
            key.split("-")
        )

        group = (
            year,
            fiscal_quarter(period)
        )

        for field in BASE_MONEY_FIELDS:

            quarterly_source_groups[
                group
            ][field] += values.get(
                field,
                0
            )

    check(
        "Quarterly reporting group coverage",

        set(quarterly_source_groups),

        set(quarterly_groups)
    )

    quarterly_mismatches = 0

    for group in sorted(quarterly_groups):

        year, quarter = group

        expected = complete_income_formulas(
            quarterly_source_groups[group]
        )

        actual = complete_income_formulas(
            quarterly_groups[group]
        )

        for field in MONEY_FIELDS:

            passed = compare_amount(
                "fin_fact_quarterly_income_statement.csv",
                group,
                field,
                expected[field],
                actual[field]
            )

            if not passed:

                quarterly_mismatches += 1

        observed_periods = len(
            quarterly_periods[group]
        )

        record = {
            "QuarterKey": quarter_key(
                year,
                quarter
            ),

            "FiscalYear": year,

            "FiscalQuarter": quarter,

            "ObservedReportingPeriods":
                observed_periods,

            "FirstPostingDate":
                min(quarterly_dates[group]),

            "LastPostingDate":
                max(quarterly_dates[group]),

            "PeriodCoverage":
                "3 periods observed"

                if observed_periods == 3

                else "Partial quarter coverage",

            "PeriodCompletenessConfirmed": 0,

            "ReportingCurrency": "Unconfirmed",

            "ReportingStatus": "Provisional"
        }

        record.update(actual)

        quarterly_rows.append(record)

    check(
        "Quarterly income statement reconciliation failures",

        0,

        quarterly_mismatches
    )

    export_dataset(
        filename="fin_fact_quarterly_income_statement.csv",

        rows=(
            add_monetary_display_fields(row)

            for row in quarterly_rows
        ),

        dataset_type="Fact",

        grain="One row per fiscal quarter",

        primary_key=["QuarterKey"],

        source=(
            "Monthly income statement aggregation "
            "reconciled against ledger"
        ),

        expected_count=EXPECTED_QUARTERS
    )


    # ========================================================
    # 17. ANNUAL INCOME STATEMENT FACT
    # ========================================================

    phase = "Annual income statement preparation"

    annual_month_groups = defaultdict(
        lambda: defaultdict(int)
    )

    annual_quarter_groups = defaultdict(
        lambda: defaultdict(int)
    )

    annual_month_counts = defaultdict(int)

    for row in monthly_rows:

        year = int(
            row["FiscalYear"]
        )

        add_income_group(
            annual_month_groups[year],
            row
        )

        annual_month_counts[year] += 1

    for row in quarterly_rows:

        year = int(
            row["FiscalYear"]
        )

        add_income_group(
            annual_quarter_groups[year],
            row
        )

    annual_mismatches = 0

    for source_row in connection.execute("""
        SELECT *
        FROM vw_fin_annual_income_statement
        ORDER BY FiscalYear
    """):

        row = dict(source_row)

        year = int(
            row["FiscalYear"]
        )

        monthly_expected = complete_income_formulas(
            annual_month_groups[year]
        )

        quarterly_expected = complete_income_formulas(
            annual_quarter_groups[year]
        )

        for field in MONEY_FIELDS:

            actual = require_integer(
                row[field]
            )

            for label, expected in [
                ("Monthly rollup", monthly_expected),

                ("Quarterly rollup", quarterly_expected)
            ]:

                passed = compare_amount(
                    "fin_fact_annual_income_statement.csv",
                    f"{year} - {label}",
                    field,
                    expected[field],
                    actual
                )

                if not passed:

                    annual_mismatches += 1

        for field in RATIO_FIELDS:

            if not compare_ratio(
                monthly_expected[field],
                row[field]
            ):

                annual_mismatches += 1

        if (
            row["ObservedReportingPeriods"]

            != annual_month_counts[year]
        ):

            annual_mismatches += 1

        row["PeriodCompletenessConfirmed"] = 0

        annual_rows.append(row)

    check(
        "Annual income statement reconciliation failures",

        0,

        annual_mismatches
    )

    export_dataset(
        filename="fin_fact_annual_income_statement.csv",

        rows=(
            add_monetary_display_fields(row)

            for row in annual_rows
        ),

        dataset_type="Fact",

        grain="One row per fiscal year",

        primary_key=["FiscalYear"],

        source="vw_fin_annual_income_statement",

        expected_count=EXPECTED_YEARS
    )


    # ========================================================
    # 18. COST CENTRE EXPENSE FACT
    # ========================================================

    phase = "Cost centre expense preparation"

    cost_expense_rows = []

    cost_expense_mismatches = 0

    observed_cost_groups = set()

    for source_row in connection.execute("""
        SELECT *
        FROM vw_fin_cost_centre_expenses
        ORDER BY
            FiscalYear,
            FiscalPeriod,
            CostCenterID
    """):

        row = dict(source_row)

        key = period_key(
            row["FiscalYear"],
            row["FiscalPeriod"]
        )

        cost_key = cost_centre_key(
            row["CostCenterID"]
        )

        row["PeriodKey"] = key

        row["CostCenterKey"] = cost_key

        group = (
            key,
            cost_key
        )

        if group not in ledger_cost_totals:

            raise RuntimeError(
                f"Unexpected cost centre group: {group}"
            )

        observed_cost_groups.add(group)

        expected = ledger_cost_totals[group]

        expected_combined = (
            expected.get(
                "OperatingExpensesMinor",
                0
            )

            + expected.get(
                "COGSMinor",
                0
            )
        )

        comparisons = {
            "OperatingExpensesMinor":
                expected.get(
                    "OperatingExpensesMinor",
                    0
                ),

            "COGSMinor":
                expected.get(
                    "COGSMinor",
                    0
                ),

            "CombinedOperatingCostsMinor":
                expected_combined,

            "LedgerRecordCount":
                expected["LedgerRecordCount"]
        }

        for field, expected_value in (
            comparisons.items()
        ):

            passed = compare_amount(
                "fin_fact_cost_centre_expenses.csv",
                group,
                field,
                expected_value,
                require_integer(row[field])
            )

            if not passed:

                cost_expense_mismatches += 1

        row["ReportingCurrency"] = "Unconfirmed"

        row["ReportingStatus"] = "Provisional"

        cost_expense_rows.append(
            add_monetary_display_fields(row)
        )

    check(
        "Cost centre expense group coverage",

        set(ledger_cost_totals),

        observed_cost_groups
    )

    check(
        "Cost centre expense reconciliation failures",

        0,

        cost_expense_mismatches
    )

    export_dataset(
        filename="fin_fact_cost_centre_expenses.csv",

        rows=cost_expense_rows,

        dataset_type="Fact",

        grain="One row per cost centre and fiscal month",

        primary_key=[
            "PeriodKey",
            "CostCenterKey"
        ],

        source="vw_fin_cost_centre_expenses",

        expected_count=EXPECTED_COST_CENTRE_GROUPS,

        foreign_keys={
            "PeriodKey": period_keys,
            "CostCenterKey": cost_centre_keys
        }
    )

    register_relationship(
        "fin_dim_reporting_period.csv",
        "PeriodKey",
        "fin_fact_cost_centre_expenses.csv",
        "PeriodKey"
    )

    register_relationship(
        "fin_dim_cost_centre.csv",
        "CostCenterKey",
        "fin_fact_cost_centre_expenses.csv",
        "CostCenterKey"
    )


    # ========================================================
    # 19. MANAGEMENT EXPENSE FACT
    # ========================================================

    phase = "Management expense preparation"

    management_rows = []

    management_monthly_totals = defaultdict(int)

    management_cost_totals = defaultdict(int)

    for group, amount in sorted(
        ledger_management_totals.items()
    ):

        key, cost_key, expense_category = group

        year, period = map(
            int,
            key.split("-")
        )

        record = {
            "PeriodKey": key,

            "FiscalYear": year,

            "FiscalPeriod": period,

            "FiscalQuarter": fiscal_quarter(
                period
            ),

            "CostCenterKey": cost_key,

            "ManagementExpenseCategory":
                expense_category,

            "OperatingExpensesMinor":
                amount,

            "ReportingCurrency": "Unconfirmed",

            "ReportingStatus": "Provisional"
        }

        management_monthly_totals[
            key
        ] += amount

        management_cost_totals[
            (key, cost_key)
        ] += amount

        management_rows.append(
            add_monetary_display_fields(record)
        )

    management_mismatches = 0

    for row in monthly_rows:

        key = row["PeriodKey"]

        passed = compare_amount(
            "fin_fact_management_expenses.csv",

            key,

            "OperatingExpensesMinor",

            row["OperatingExpensesMinor"],

            management_monthly_totals.get(
                key,
                0
            )
        )

        if not passed:

            management_mismatches += 1

    for row in cost_expense_rows:

        group = (
            row["PeriodKey"],
            row["CostCenterKey"]
        )

        passed = compare_amount(
            "fin_fact_management_expenses.csv",

            group,

            "OperatingExpensesMinor",

            row["OperatingExpensesMinor"],

            management_cost_totals.get(
                group,
                0
            )
        )

        if not passed:

            management_mismatches += 1

    check(
        "Management expense reconciliation failures",

        0,

        management_mismatches
    )

    export_dataset(
        filename="fin_fact_management_expenses.csv",

        rows=management_rows,

        dataset_type="Fact",

        grain=(
            "One row per fiscal month, cost centre "
            "and management expense category"
        ),

        primary_key=[
            "PeriodKey",
            "CostCenterKey",
            "ManagementExpenseCategory"
        ],

        source=(
            "Ordinary operating expense entries "
            "from vw_fin_general_ledger"
        ),

        expected_count=len(
            ledger_management_totals
        ),

        foreign_keys={
            "PeriodKey": period_keys,
            "CostCenterKey": cost_centre_keys
        }
    )

    register_relationship(
        "fin_dim_reporting_period.csv",
        "PeriodKey",
        "fin_fact_management_expenses.csv",
        "PeriodKey"
    )

    register_relationship(
        "fin_dim_cost_centre.csv",
        "CostCenterKey",
        "fin_fact_management_expenses.csv",
        "CostCenterKey"
    )


    # ========================================================
    # 20. CROSS-DATASET FINANCIAL RECONCILIATION
    # ========================================================

    phase = "Cross-dataset financial reconciliation"

    ledger_dataset = dataset_registry[
        "fin_fact_general_ledger.csv"
    ]["Monetary_Totals"]

    account_dataset = dataset_registry[
        "fin_fact_account_activity.csv"
    ]["Monetary_Totals"]

    trial_dataset = dataset_registry[
        "fin_fact_monthly_trial_balance.csv"
    ]["Monetary_Totals"]

    monthly_dataset = dataset_registry[
        "fin_fact_monthly_income_statement.csv"
    ]["Monetary_Totals"]

    quarterly_dataset = dataset_registry[
        "fin_fact_quarterly_income_statement.csv"
    ]["Monetary_Totals"]

    annual_dataset = dataset_registry[
        "fin_fact_annual_income_statement.csv"
    ]["Monetary_Totals"]

    cost_dataset = dataset_registry[
        "fin_fact_cost_centre_expenses.csv"
    ]["Monetary_Totals"]

    management_dataset = dataset_registry[
        "fin_fact_management_expenses.csv"
    ]["Monetary_Totals"]

    check(
        "Ledger versus account activity debit",

        ledger_dataset["DebitMinor"],

        account_dataset["TotalDebitMinor"]
    )

    check(
        "Ledger versus account activity credit",

        ledger_dataset["CreditMinor"],

        account_dataset["TotalCreditMinor"]
    )

    check(
        "Ledger versus trial balance debit",

        ledger_dataset["DebitMinor"],

        trial_dataset["TotalDebitMinor"]
    )

    check(
        "Ledger versus trial balance credit",

        ledger_dataset["CreditMinor"],

        trial_dataset["TotalCreditMinor"]
    )

    for field in MONEY_FIELDS:

        check(
            f"Monthly versus quarterly: {field}",

            monthly_dataset[field],

            quarterly_dataset[field]
        )

        check(
            f"Monthly versus annual: {field}",

            monthly_dataset[field],

            annual_dataset[field]
        )

    check(
        "Income statement versus cost centre OpEx",

        monthly_dataset["OperatingExpensesMinor"],

        cost_dataset["OperatingExpensesMinor"]
    )

    check(
        "Income statement versus cost centre COGS",

        monthly_dataset["COGSMinor"],

        cost_dataset["COGSMinor"]
    )

    check(
        "Income statement versus management expenses",

        monthly_dataset["OperatingExpensesMinor"],

        management_dataset["OperatingExpensesMinor"]
    )

    check(
        "All financial reconciliation comparisons passed",

        True,

        all(
            row["Validation_Passed"]

            for row in reconciliation
        )
    )

    check(
        "Analytical dataset count",

        11,

        len(inventory)
    )

    check(
        "Dimension dataset count",

        3,

        sum(
            row["Dataset_Type"] == "Dimension"

            for row in inventory
        )
    )

    check(
        "Fact dataset count",

        8,

        sum(
            row["Dataset_Type"] == "Fact"

            for row in inventory
        )
    )

    check(
        "All analytical primary keys valid",

        True,

        all(
            row["Validation_Passed"]

            for row in key_validation
        )
    )

    check(
        "All proposed dimension relationships valid",

        True,

        all(
            row[
                "Technical_Key_Validation_Passed"
            ]

            for row in relationships
        )
    )

    check(
        "Production database record changes",

        0,

        connection.total_changes
    )


    # ========================================================
    # 21. BUSINESS REVIEW REQUIREMENTS
    # ========================================================

    phase = "Business interpretation review"

    for requirement in business_review_requirements:

        issue(
            "Review",
            requirement
        )

    issue(
        "Review",

        "Quarterly and annual income statement facts "
        "are standalone aggregate datasets. They must "
        "not be joined directly to a non-unique fiscal "
        "month dimension using QuarterKey or FiscalYear."
    )

    issue(
        "Review",

        "Transaction, account activity, income statement "
        "and cost expense facts represent overlapping "
        "financial activity at different grains. "
        "Do not sum monetary values across these facts."
    )

    issue(
        "Review",

        "The unallocated cost centre member is an "
        "analytical dimension member, not an original "
        "business entity."
    )

    execution_completed = True

    log(
        "Financial analytical dataset preparation completed."
    )


# ============================================================
# 22. ERROR HANDLING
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
# 23. FINAL DATABASE PROTECTION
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

            database_hash_before,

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

            f"Database verification failed: {error}"
        )


# ============================================================
# 24. PREPUBLICATION CERTIFICATION
# ============================================================

database_unchanged = (
    database_hash_before is not None

    and database_hash_before
    == database_hash_after
    == certified_database_hash
)

prepublication_passed = (
    execution_completed

    and database_unchanged

    and len(inventory) == 11

    and all(
        row["Passed"]

        for row in controls
    )

    and not any(
        row["Priority"] == "Critical"

        for row in exceptions
    )

    and all(
        row["Validation_Passed"]

        for row in reconciliation
    )
)


# ============================================================
# 25. CONTROLLED DATASET PUBLICATION
# ============================================================

if prepublication_passed:

    phase = "Controlled analytical dataset publication"

    try:

        # Preserve any previously published datasets.

        if FINANCE_ROOT.exists():

            preserved_dataset_path = (
                ANALYTICAL_ROOT
                / f"01_Finance_Accounting_Preserved_{RUN_ID}"
            )

            if preserved_dataset_path.exists():

                raise RuntimeError(
                    "Preservation destination already exists."
                )

            FINANCE_ROOT.rename(
                preserved_dataset_path
            )

            log(
                f"Previous analytical datasets preserved: "
                f"{preserved_dataset_path}"
            )

        try:

            STAGING_ROOT.rename(
                FINANCE_ROOT
            )

            # Verify every published file checksum.

            for row in inventory:

                final_path = (
                    FINANCE_ROOT
                    / row["Relative_Path"]
                )

                check(
                    f"Published file exists: "
                    f"{row['Dataset']}",

                    True,

                    final_path.is_file()
                )

                check(
                    f"Published checksum: "
                    f"{row['Dataset']}",

                    row["SHA256"],

                    sha256_file(final_path)
                )

                row["Published_Path"] = str(
                    final_path
                )

            published_csv_files = list(
                FINANCE_ROOT.rglob("*.csv")
            )

            check(
                "Published analytical CSV count",

                11,

                len(published_csv_files)
            )

            datasets_published = True

        except BaseException:

            # Preserve unsuccessful publication
            # and restore previous datasets.

            if FINANCE_ROOT.exists():

                failed_path = (
                    ANALYTICAL_ROOT
                    / f"Finance_Failed_{RUN_ID}"
                )

                FINANCE_ROOT.rename(
                    failed_path
                )

                log(
                    f"Failed publication preserved: "
                    f"{failed_path}"
                )

            if (
                preserved_dataset_path is not None

                and preserved_dataset_path.exists()

                and not FINANCE_ROOT.exists()
            ):

                preserved_dataset_path.rename(
                    FINANCE_ROOT
                )

                log(
                    "Previous analytical datasets restored."
                )

            raise

    except BaseException as error:

        datasets_published = False

        issue(
            "Critical",

            f"Dataset publication failed: {error}"
        )

        log(
            traceback.format_exc()
        )


# ============================================================
# 26. FINAL VALIDATION REPORTS
# ============================================================

phase = "Validation report generation"

try:

    write_report(
        OUTPUTS["inventory"],

        inventory,

        [
            "Run_ID",
            "Dataset",
            "Dataset_Type",
            "Reporting_Grain",
            "Record_Count",
            "Column_Count",
            "Primary_Key",
            "SHA256",
            "Technical_Validation_Passed"
        ]
    )

    write_report(
        OUTPUTS["schema"],

        schema_register,

        [
            "Run_ID",
            "Dataset",
            "Column_Position",
            "Column_Name",
            "Observed_Python_Types",
            "Missing_Values"
        ]
    )

    write_report(
        OUTPUTS["reconciliation"],

        reconciliation,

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
        OUTPUTS["keys"],

        key_validation,

        [
            "Run_ID",
            "Dataset",
            "Primary_Key",
            "Record_Count",
            "Unique_Key_Count",
            "Missing_Key_Count",
            "Duplicate_Key_Count",
            "Validation_Passed"
        ]
    )

    write_report(
        OUTPUTS["relationships"],

        relationships,

        [
            "Run_ID",
            "Parent_Dataset",
            "Parent_Key",
            "Child_Dataset",
            "Child_Key",
            "Cardinality",
            "Orphan_Records",
            "Technical_Key_Validation_Passed"
        ]
    )

    write_report(
        OUTPUTS["types"],

        type_mapping,

        [
            "Run_ID",
            "Dataset",
            "Column_Name",
            "Python_Type",
            "Power_BI_Type",
            "Excel_Type",
            "Aggregation_Policy"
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

        f"Report generation failed: {error}"
    )

    log(
        traceback.format_exc()
    )


# ============================================================
# 27. ANALYTICAL DATA MODEL DOCUMENTATION
# ============================================================

documentation_generated = False

if (
    prepublication_passed

    and datasets_published

    and reports_generated
):

    phase = "Analytical model documentation"

    try:

        documentation = """
# Financial Analytical Data Model

## Purpose

This analytical layer supports departmental exploratory
analysis, financial modelling and executive reporting
for the Enterprise Business Health Intelligence project.

## Data Architecture

The financial datasets were prepared from the
validated production SQLite database.

The analytical layer contains three dimension tables
and eight fact tables.

## Dimension Tables

### fin_dim_account

Grain: One row per financial account.

Primary key: AccountID.

Financial classifications remain provisional.

### fin_dim_reporting_period

Grain: One row per observed fiscal month.

Primary key: PeriodKey.

Fiscal quarters are derived from fiscal periods.

Observed periods do not establish independently
confirmed fiscal period completeness.

### fin_dim_cost_centre

Grain: One row per source cost centre, plus an
analytical unallocated member.

Primary key: CostCenterKey.

The reserved __UNALLOCATED__ key represents
transactions without a source cost centre.

It is not an original business entity.

## Fact Tables

### fin_fact_general_ledger

Transaction-level financial activity.

Primary key: GLEntryID.

Includes opening, closing and ordinary entries.

### fin_fact_account_activity

Account and fiscal month financial movements.

Primary key: AccountID + PeriodKey.

### fin_fact_monthly_trial_balance

Monthly ledger debit and credit movements.

Primary key: PeriodKey.

This is not a cumulative closing trial balance.

### fin_fact_monthly_income_statement

Monthly provisional financial performance.

Primary key: PeriodKey.

Opening and closing entries are excluded from
period earnings.

### fin_fact_quarterly_income_statement

Quarterly provisional financial performance.

Primary key: QuarterKey.

### fin_fact_annual_income_statement

Annual provisional financial performance.

Primary key: FiscalYear.

### fin_fact_cost_centre_expenses

Ordinary operating expenses and cost of goods sold
by fiscal month and cost centre.

Primary key: PeriodKey + CostCenterKey.

### fin_fact_management_expenses

Ordinary operating expenses by fiscal month,
cost centre and management expense category.

Primary key:

PeriodKey + CostCenterKey + ManagementExpenseCategory.

## Monetary Precision

Columns ending in Minor contain validated integer
minor units.

The ledger uses a scaling factor of 100.

Columns ending in Amount provide formatted decimal
amounts for presentation.

Authoritative monetary calculations must use
integer minor-unit columns.

Do not aggregate both the Minor and Amount versions
of the same financial measure.

Reporting currency remains unconfirmed.

## Financial Ratios

Gross profit margin and operating profit margin
must be recalculated from aggregated monetary amounts.

Do not average precomputed monthly percentages.

The exported percentage columns use percentage
points, for example 25.0 represents 25 percent.

When creating Power BI measures formatted as
Percentage, use a decimal ratio such as 0.25.

## Power BI Modelling

Use dimension-to-fact relationships where supported
by the relationship validation register.

Use single-direction filtering for one-to-many
dimension relationships.

Power BI one-to-one relationships may require
bidirectional filtering. Review these relationships
during actual semantic model implementation.

Do not create direct relationships between
transaction-level and aggregate fact tables.

Use the monthly income statement as the primary
source for financial performance reporting.

Quarterly and annual facts are standalone
reconciliation and reporting datasets.

Do not connect these aggregate facts to a
non-unique monthly dimension using FiscalYear
or QuarterKey.

If required, create separate unique year and
quarter dimensions during semantic modelling.

## Double Counting Prevention

The ledger, account activity, trial balance,
income statements and expense facts represent
overlapping financial activity at different grains.

Do not append these facts into one monetary table.

Do not sum the same financial measure across
multiple fact tables.

## Excel Import

Import identifiers as text.

Import minor-unit monetary columns as whole numbers.

Import presentation amounts using explicitly
controlled numeric types.

Actual Excel import and calculation validation
remains pending.

## Power BI Import

Import identifiers as Text.

Import minor-unit monetary columns as Whole Number.

Use Fixed Decimal Number for compatible
presentation amounts.

Use Decimal Number for approximate ratios.

Disable automatic summarisation for identifiers,
period numbers, flags and precomputed percentages.

Actual Power BI import and DAX validation
remains pending.

## Certification Scope

The analytical datasets are technically reconciled.

This does not establish:

- Confirmed reporting currency.
- Formal accounting approval.
- Audited financial statements.
- Certified business KPIs.
- Approved budget variance.
- Independently confirmed fiscal year completeness.
- Actual Excel or Power BI application compatibility.

The outstanding financial business review
requirements remain applicable.
"""

        documentation += (
            "\n\n## Validation Run\n\n"
            f"Run ID: {RUN_ID}\n\n"
            f"Production SHA256: "
            f"{database_hash_after}\n"
        )

        documentation_path = (
            DOCUMENTATION
            / "Financial_Analytical_Data_Model.md"
        )

        write_text(
            documentation_path,

            documentation.strip() + "\n"
        )

        documentation_generated = True

        log(
            f"Documentation saved: "
            f"{documentation_path.name}"
        )

    except BaseException as error:

        issue(
            "Critical",

            f"Documentation generation failed: {error}"
        )


# ============================================================
# 28. FINAL CERTIFICATION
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

reconciliation_failures = sum(
    not row["Validation_Passed"]

    for row in reconciliation
)

dimension_count = sum(
    row["Dataset_Type"] == "Dimension"

    for row in inventory
)

fact_count = sum(
    row["Dataset_Type"] == "Fact"

    for row in inventory
)

total_exported_records = sum(
    row["Record_Count"]

    for row in inventory
)

success_rate = (
    passed_controls / len(controls) * 100

    if controls

    else 0
)

preparation_passed = (
    prepublication_passed

    and datasets_published

    and reports_generated

    and documentation_generated

    and database_unchanged

    and failed_controls == 0

    and critical_exceptions == 0

    and reconciliation_failures == 0
)


# ============================================================
# 29. FINAL EXECUTIVE SUMMARY
# ============================================================

summary = [
    "=" * 70,

    "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",

    "FINANCIAL ANALYTICAL DATASET PREPARATION",

    "STAGE 4.7.2.5",

    "=" * 70,

    f"Run ID: {RUN_ID}",

    "",

    "DATABASE PROTECTION",

    "-" * 70,

    f"Production database: {DATABASE}",

    f"Certified production checksum: "
    f"{certified_database_hash}",

    f"Database checksum before: "
    f"{database_hash_before}",

    f"Database checksum after: "
    f"{database_hash_after}",

    f"Production database unchanged: "
    f"{database_unchanged}",

    "",

    "ANALYTICAL DATASET INVENTORY",

    "-" * 70
]

for row in inventory:

    summary.append(
        f"{row['Dataset']}: "
        f"{row['Record_Count']:,} records; "
        f"{row['Column_Count']} columns"
    )

summary.extend([
    "",

    "FINANCIAL RECONCILIATION",

    "-" * 70,

    f"Ledger records exported: "
    f"{ledger_records:,}",

    f"Exact ledger debit: "
    f"{money_text(ledger_debit_minor)}",

    f"Exact ledger credit: "
    f"{money_text(ledger_credit_minor)}",

    f"Exact ledger balance difference: "
    f"{money_text(ledger_debit_minor - ledger_credit_minor)}",

    f"Unallocated ledger records: "
    f"{ledger_unallocated:,}",

    f"Opening ledger records: "
    f"{ledger_opening:,}",

    f"Closing ledger records: "
    f"{ledger_closing:,}",

    f"Monthly income statement records: "
    f"{len(monthly_rows)}",

    f"Quarterly income statement records: "
    f"{len(quarterly_rows)}",

    f"Annual income statement records: "
    f"{len(annual_rows)}",

    "",

    "ANALYTICAL DATA MODEL",

    "-" * 70,

    f"Dimension datasets: {dimension_count}",

    f"Fact datasets: {fact_count}",

    f"Total analytical datasets: {len(inventory)}",

    f"Total exported records across datasets: "
    f"{total_exported_records:,}",

    "Exported record totals include overlapping "
    "analytical reporting grains.",

    f"Dataset columns documented: "
    f"{len(schema_register)}",

    f"Primary key definitions validated: "
    f"{len(key_validation)}",

    f"Dimension relationships validated: "
    f"{len(relationships)}",

    f"Import type mappings generated: "
    f"{len(type_mapping)}",

    "",

    "VALIDATION EXCEPTIONS",

    "-" * 70
])

for row in exceptions:

    summary.append(
        f"[{row['Priority']}] "
        f"{row['Phase']}: "
        f"{row['Issue']}"
    )

if not exceptions:

    summary.append(
        "No exceptions recorded."
    )

summary.extend([
    "",

    "=" * 70,

    "FINAL FINANCIAL ANALYTICAL DATASET ASSESSMENT",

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

    f"Financial reconciliation comparisons: "
    f"{len(reconciliation)}",

    f"Financial reconciliation failures: "
    f"{reconciliation_failures}",

    f"Dimension datasets prepared: "
    f"{dimension_count}",

    f"Fact datasets prepared: "
    f"{fact_count}",

    f"Financial analytical datasets prepared: "
    f"{len(inventory)}",

    f"Primary key definitions validated: "
    f"{len(key_validation)}",

    f"Dimension relationships validated: "
    f"{len(relationships)}",

    f"Production database unchanged: "
    f"{database_unchanged}",

    f"Validation execution completed: "
    f"{execution_completed}",

    f"Analytical datasets published: "
    f"{datasets_published}",

    f"Validation reports generated: "
    f"{reports_generated}",

    f"Analytical model documentation generated: "
    f"{documentation_generated}",

    f"Financial analytical dataset preparation passed: "
    f"{preparation_passed}",

    f"Ready for final financial view reconciliation: "
    f"{preparation_passed}",

    "Financial reporting currency confirmed: False",

    "Financial KPIs certified: 0",

    "Financial reporting approved: False",

    "Excel application validation completed: False",

    "Power BI application validation completed: False",

    f"Analytical dataset destination: "
    f"{FINANCE_ROOT}",

    f"Previous dataset preservation path: "
    f"{preserved_dataset_path}",

    f"Staging directory: "
    f"{STAGING_ROOT}",

    "Certification scope: Technical analytical "
    "dataset preparation and reconciliation",

    f"Completion date: "
    f"{datetime.now():%Y-%m-%d %H:%M:%S}"
])

summary_text = "\n".join(summary)

try:

    # Refresh exceptions in case report or documentation
    # generation introduced additional issues.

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
        "Financial analytical dataset preparation "
        f"passed: {preparation_passed}"
    )

    log("=" * 70)

except BaseException as error:

    preparation_passed = False

    print(
        f"Final summary generation failed: {error}",

        flush=True
    )


# ============================================================
# 30. EXECUTION EXIT STATUS
# ============================================================

if not preparation_passed:

    raise SystemExit(1)

raise SystemExit(0)