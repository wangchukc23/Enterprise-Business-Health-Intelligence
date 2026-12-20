
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
======================================

Script: 45A3
Title: Payroll Accounting and Monetary Reconciliation
Version: 1.0

Predecessor:
    45A2 - Payroll Supplementary Validation

Database access:
    Strictly read-only.

Privacy:
    Aggregate diagnostics only.
    No employee-level compensation exports.

Financial governance:
    Currency and monetary units remain unconfirmed.
    No statutory or business approval is granted.
"""

from pathlib import Path
from datetime import datetime, date
from decimal import (
    Decimal,
    InvalidOperation,
    ROUND_HALF_UP,
    ROUND_HALF_EVEN,
    ROUND_DOWN,
    localcontext
)
from collections import Counter, defaultdict

import sqlite3
import hashlib
import csv
import json
import time


# ============================================================
# 1. CONFIGURATION
# ============================================================

SCRIPT = "45A3"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DB_DIR = ROOT / "04_SQL" / "Database"
DEV_DIR = DB_DIR / "Development"
BACKUP_DIR = DB_DIR / "Backups"

PRODUCTION_DB = DB_DIR / "enterprise_business_health.db"

PREVIOUS_RUN = "20261212_231327_679589"

PREVIOUS_ARCHIVE = (
    BACKUP_DIR
    / "Payroll_Supplementary_Validation_Runs"
    / PREVIOUS_RUN
)

PREVIOUS_SUMMARY = (
    PREVIOUS_ARCHIVE
    / "909_payroll_supplementary_summary.json"
)

PREVIOUS_SUMMARY_HASH = (
    "DDE398E98D5100D852E7936B2505EA0844E837416325C7AB525349094BA749E1"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    BACKUP_DIR
    / "Payroll_Accounting_Reconciliation_Runs"
    / RUN_ID
)

DATABASES = {

    "Production": (
        PRODUCTION_DB,
        "737345E8B2F1A6685F23FF4D57F574AC5841D01B719162131EBF794A8634E0E1"
    ),

    "Finance Development": (
        DEV_DIR / "enterprise_business_health_dev.db",
        "794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0"
    ),

    "Sales Development": (
        DEV_DIR / "enterprise_business_health_sales_dev.db",
        "A5E569601036852E665055562091165D84D2B1209F49572C193BE2F50CB64264"
    ),

    "Procurement Development": (
        DEV_DIR / "enterprise_business_health_procurement_dev.db",
        "E2D785C29B4205FBAD7D4F8521F68DFDAF3723031C245AD96A0D5181FB350B11"
    ),

    "Manufacturing Development": (
        DEV_DIR / "enterprise_business_health_manufacturing_dev.db",
        "DAEE3DECD67A864EF13D3F6343680FD1EF9B25E8B1C42D21FA3A47D2FB55E2A2"
    ),

    "Inventory Development": (
        DEV_DIR / "enterprise_business_health_inventory_dev.db",
        "7E1C3547B4C6C29EB65BFBE1952024FE76359E3EA86CAACA4F6A1BF33341D998"
    ),

    "HR Development": (
        DEV_DIR / "enterprise_business_health_hr_dev.db",
        "737345E8B2F1A6685F23FF4D57F574AC5841D01B719162131EBF794A8634E0E1"
    )
}

ZERO = Decimal("0")
CENT = Decimal("0.01")
SCALE = Decimal("100")

SQLITE_INTEGER_MAX = 9223372036854775807

EXPECTED_COUNTS = {

    "PayrollPeriod": 79,
    "PayrollRegister": 8197,
    "PayrollRegisterLine": 127572,
    "PayrollPayment": 8194,
    "PayrollLiabilityRemittance": 231,
    "Employee": 120,
    "LaborTimeEntry": 68859,
    "SalesCommissionAccrual": 27933,
    "SalesCommissionAdjustment": 637,
    "SalesCommissionPayment": 196,
    "SalesCommissionPaymentLine": 27795
}

REGISTER_FIELDS = [

    "GrossPay",
    "EmployeeWithholdings",
    "EmployerPayrollTax",
    "EmployerBenefits",
    "NetPay"
]

EARNINGS_TYPES = {

    "Regular Earnings",
    "Overtime Earnings",
    "Salary Earnings"
}

DEDUCTION_TYPES = {

    "Benefits Deduction",
    "Employee Tax Withholding"
}

EXPECTED_LINE_TYPES = (

    EARNINGS_TYPES

    | DEDUCTION_TYPES

    | {
        "Employer Benefits",
        "Employer Payroll Tax"
    }
)


# ============================================================
# 2. EXECUTION STATE
# ============================================================

START = time.perf_counter()

CONTROLS = []
EVENTS = []
EVIDENCE = []

MONETARY = []
ACCOUNTING = []
LIABILITY = []
ROUNDING = []
PAYMENTS = []
PERIODS = []
LABOR = []
COMMISSIONS = []
COST_CENTERS = []
MONTHLY = []
DESIGN = []
GOVERNANCE = []
PRESERVATION = []

BEFORE_HASHES = {}
AFTER_HASHES = {}

PROTECTED_EVIDENCE = {}

SCHEMA = {}
TABLE_COUNTS = {}

REGISTERS = {}
PERIOD_REGISTRY = {}

LINE_TOTALS = defaultdict(
    lambda: defaultdict(Decimal)
)

LINE_COUNTS = defaultdict(Counter)

LINE_INVALID_GROUPS = set()

PREVIOUS_NUMERIC = []

ERROR = None
CONNECTION = None


# ============================================================
# 3. UTILITIES
# ============================================================

def log(message):

    timestamp = datetime.now().isoformat()

    EVENTS.append({

        "Timestamp": timestamp,
        "Event": message
    })

    print(
        f"[{timestamp[11:19]}] {message}",
        flush=True
    )


def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()


def qi(value):

    return '"' + str(value).replace('"', '""') + '"'


def control(category, description, expected, actual):

    passed = expected == actual

    CONTROLS.append({

        "Control_ID":
            f"PAY45A3_{len(CONTROLS) + 1:06d}",

        "Category": category,

        "Description": description,

        "Expected": expected,

        "Actual": actual,

        "Status": "PASS" if passed else "FAIL"
    })

    return passed


def require(category, description, expected, actual):

    if not control(
        category,
        description,
        expected,
        actual
    ):

        raise RuntimeError(
            f"{description}: "
            f"expected={expected!r}; "
            f"actual={actual!r}"
        )


def missing(value):

    return (

        value is None

        or (
            isinstance(value, str)
            and not value.strip()
        )
    )


def dec(value):

    if missing(value):

        return None

    if isinstance(value, bytes):

        return None

    try:

        number = Decimal(str(value).strip())

        return number if number.is_finite() else None

    except (
        InvalidOperation,
        ValueError,
        TypeError
    ):

        return None


def key(value):

    return type(value).__name__, value


def parse_date(value):

    if missing(value):

        return None

    try:

        return date.fromisoformat(str(value).strip())

    except ValueError:

        try:

            return datetime.fromisoformat(

                str(value).strip().replace(
                    "Z", "+00:00"
                )

            ).date()

        except ValueError:

            return None


def month(value):

    parsed = parse_date(value)

    return parsed.strftime("%Y-%m") if parsed else None


def scalar(connection, sql, parameters=()):

    return connection.execute(
        sql,
        parameters
    ).fetchone()[0]


def rows(connection, table, columns):

    require(
        "Schema",
        f"{table}: required columns",
        True,
        set(columns).issubset(
            SCHEMA.get(table, set())
        )
    )

    return connection.execute(

        "SELECT "

        + ", ".join(qi(c) for c in columns)

        + " FROM "

        + qi(table)
    )


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def write_csv(filename, records):

    path = ARCHIVE / filename

    fields = list(dict.fromkeys(

        field

        for record in records

        for field in record
    ))

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        if not fields:

            csv.writer(file).writerow(["No_Records"])

        else:

            writer = csv.DictWriter(

                file,
                fieldnames=fields,
                quoting=csv.QUOTE_ALL
            )

            writer.writeheader()
            writer.writerows(records)

    return path


def write_json(filename, content):

    path = ARCHIVE / filename

    path.write_text(

        json.dumps(
            content,
            indent=2,
            ensure_ascii=False,
            default=str
        ),

        encoding="utf-8"
    )

    return path


def sidecars_absent(path):

    return not any(

        Path(str(path) + suffix).exists()

        for suffix in (
            "-wal",
            "-shm",
            "-journal"
        )
    )


# ============================================================
# 4. DATABASE AND EVIDENCE PRESERVATION
# ============================================================

def verify_databases_before():

    log("[1/15] Verifying protected databases")

    for name, (path, expected) in DATABASES.items():

        require(
            "Database",
            f"{name}: exists",
            True,
            path.is_file()
        )

        require(
            "Database",
            f"{name}: sidecars absent",
            True,
            sidecars_absent(path)
        )

        actual = sha256(path)

        BEFORE_HASHES[name] = actual

        require(
            "Database",
            f"{name}: initial fingerprint",
            expected,
            actual
        )

        log(f"{name}: PASS")


def verify_evidence_file(path, expected):

    require(
        "Evidence",
        f"{path.name}: exists",
        True,
        path.is_file()
    )

    actual = sha256(path)

    require(
        "Evidence",
        f"{path.name}: SHA256",
        expected,
        actual
    )

    PROTECTED_EVIDENCE[path] = expected

    EVIDENCE.append({

        "File": path.name,

        "Expected_SHA256": expected,

        "Actual_SHA256": actual,

        "Status": "PASS"
    })


def verify_previous_run():

    global PREVIOUS_NUMERIC

    log("[2/15] Verifying Script 45A2 evidence")

    verify_evidence_file(
        PREVIOUS_SUMMARY,
        PREVIOUS_SUMMARY_HASH
    )

    summary = json.loads(

        PREVIOUS_SUMMARY.read_text(
            encoding="utf-8-sig"
        )
    )

    checks = {

        "Run_ID": PREVIOUS_RUN,

        "Script": "45A2",

        "Controls_Assessed": 815,

        "Controls_Passed": 815,

        "Controls_Failed": 0,

        "Historical_Evidence_Files_Verified": 17,

        "Historical_Evidence_Preserved": True,

        "Revised_Monetary_Fields": 39,

        "Revised_Other_Numerical_Fields": 25,

        "Invalid_Monetary_Values": 0,

        "Invalid_Other_Numerical_Values": 0,

        "Gross_To_Net_Exact_Matches": 8197,

        "Unique_Complete_Grains": 11,

        "All_Databases_Unchanged": True,

        "Payroll_Supplementary_Validation_Passed": True,

        "Ready_For_Script_45B_Design_Review": True,

        "Business_KPIs_Certified": 0,

        "Public_Release_Approved": False,

        "Execution_Error": None
    }

    for field, expected in checks.items():

        require(
            "Evidence",
            f"Previous summary: {field}",
            expected,
            summary.get(field)
        )

    reports = summary["Report_SHA256"]

    require(
        "Evidence",
        "Previous supporting reports",
        18,
        len(reports)
    )

    for filename, expected in reports.items():

        require(
            "Evidence",
            "Safe report filename",
            filename,
            Path(filename).name
        )

        verify_evidence_file(

            PREVIOUS_ARCHIVE / filename,

            expected
        )

    PREVIOUS_NUMERIC = read_csv(

        PREVIOUS_ARCHIVE

        / "893_payroll_numeric_monetary_validation.csv"
    )

    require(
        "Evidence",
        "Historical numerical registry",
        64,
        len(PREVIOUS_NUMERIC)
    )

    require(
        "Evidence",
        "Total verified files",
        19,
        len(EVIDENCE)
    )


def verify_preservation_after():

    log("[14/15] Verifying final preservation")

    for path, expected in PROTECTED_EVIDENCE.items():

        actual = sha256(path) if path.is_file() else None

        control(
            "Evidence Preservation",
            f"{path.name}: unchanged",
            expected,
            actual
        )

    for name, (path, expected) in DATABASES.items():

        actual = sha256(path) if path.is_file() else None

        AFTER_HASHES[name] = actual

        unchanged = (

            BEFORE_HASHES.get(name) == expected

            and actual == expected

            and sidecars_absent(path)
        )

        PRESERVATION.append({

            "Database": name,

            "Expected_SHA256": expected,

            "SHA256_Before": BEFORE_HASHES.get(name),

            "SHA256_After": actual,

            "Sidecars_Absent": sidecars_absent(path),

            "Unchanged": unchanged
        })

        control(
            "Database Preservation",
            f"{name}: unchanged",
            True,
            unchanged
        )


# ============================================================
# 5. DATABASE CONNECTION AND INVENTORY
# ============================================================

def connect_read_only():

    connection = sqlite3.connect(

        PRODUCTION_DB.resolve().as_uri()

        + "?mode=ro",

        uri=True,

        timeout=60
    )

    try:

        connection.execute("PRAGMA query_only = ON")

        connection.execute("PRAGMA temp_store = MEMORY")

        require(
            "Database",
            "Read-only query mode",
            1,
            scalar(connection, "PRAGMA query_only")
        )

        connection.execute("BEGIN")

        require(
            "Database",
            "Integrity check",
            [("ok",)],
            connection.execute(
                "PRAGMA integrity_check"
            ).fetchall()
        )

        require(
            "Database",
            "Foreign-key violations",
            0,
            sum(
                1

                for _ in connection.execute(
                    "PRAGMA foreign_key_check"
                )
            )
        )

        return connection

    except Exception:

        connection.close()

        raise


def assess_inventory(connection):

    log("[3/15] Verifying enterprise inventory")

    objects = connection.execute("""

        SELECT name, type

        FROM sqlite_master

        WHERE type IN ('table', 'view')

        AND name NOT LIKE 'sqlite_%'

        ORDER BY type, name

    """).fetchall()

    counts = Counter()

    for name, object_type in objects:

        columns = connection.execute(

            f"PRAGMA table_info({qi(name)})"

        ).fetchall()

        row_count = scalar(

            connection,

            f"SELECT COUNT(*) FROM {qi(name)}"
        )

        counts[object_type] += 1

        counts[object_type + "_rows"] += row_count

        counts[object_type + "_cells"] += (

            row_count * len(columns)
        )

        if object_type == "table":

            SCHEMA[name] = {

                column[1]

                for column in columns
            }

            TABLE_COUNTS[name] = row_count

    checks = {

        "table": 85,

        "table_rows": 2270350,

        "view": 122,

        "view_rows": 3107244,

        "view_cells": 57508607
    }

    for field, expected in checks.items():

        require(
            "Inventory",
            field,
            expected,
            counts[field]
        )

    for table, expected in EXPECTED_COUNTS.items():

        require(
            "Inventory",
            f"{table}: row count",
            expected,
            TABLE_COUNTS.get(table)
        )


# ============================================================
# 6. EXACT MONETARY REPRESENTATION
# ============================================================

def scaled_integer(number):

    if number is None:

        return None

    scaled = number * SCALE

    if scaled != scaled.to_integral_value():

        return None

    integer = int(scaled)

    if not (
        -SQLITE_INTEGER_MAX - 1
        <= integer
        <= SQLITE_INTEGER_MAX
    ):

        return None

    if Decimal(integer) / SCALE != number:

        return None

    return integer


def validate_monetary_conversion(connection):

    log("[4/15] Testing exact monetary representation")

    registry = [

        record

        for record in PREVIOUS_NUMERIC

        if record["Classification"].startswith(
            "MONETARY"
        )
    ]

    require(
        "Monetary",
        "Monetary registry coverage",
        39,
        len(registry)
    )

    for record in registry:

        table = record["Table"]

        column = record["Column"]

        classification = record["Classification"]

        counts = Counter()

        scales = Counter()

        absolute_scaled_total = 0

        for (value,) in rows(
            connection,
            table,
            [column]
        ):

            counts["Rows"] += 1

            if value is None:

                counts["Null"] += 1

                continue

            number = dec(value)

            if number is None:

                counts["Invalid"] += 1

                continue

            counts["Valid"] += 1

            scales[

                max(
                    0,
                    -number.as_tuple().exponent
                )

            ] += 1

            scaled = scaled_integer(number)

            if scaled is None:

                counts["Scale100NotExact"] += 1

                continue

            counts["Scale100Exact"] += 1

            absolute_scaled_total += abs(scaled)

            # Independently test a candidate SQLite
            # conversion expression against Decimal.
            #
            # This does not authorize the expression
            # for every possible future source value.

            sql_scaled = scalar(

                connection,

                """
                SELECT CAST(
                    ROUND(
                        CAST(? AS REAL) * 100,
                        0
                    ) AS INTEGER
                )
                """,

                (value,)
            )

            if sql_scaled == scaled:

                counts["SQLiteMatches"] += 1

            else:

                counts["SQLiteDifferences"] += 1

        require(
            "Monetary",
            f"{table}.{column}: historical row coverage",
            int(record["Rows"]),
            counts["Rows"]
        )

        require(
            "Monetary",
            f"{table}.{column}: historical null coverage",
            int(record["Null_Values"]),
            counts["Null"]
        )

        require(
            "Monetary",
            f"{table}.{column}: invalid values",
            0,
            counts["Invalid"]
        )

        require(
            "Monetary",
            f"{table}.{column}: value accounting",
            counts["Rows"],
            counts["Null"]
            + counts["Invalid"]
            + counts["Valid"]
        )

        require(
            "Monetary",
            f"{table}.{column}: conversion accounting",
            counts["Valid"],
            counts["Scale100Exact"]
            + counts["Scale100NotExact"]
        )

        require(
            "Monetary",
            f"{table}.{column}: SQL comparison accounting",
            counts["Scale100Exact"],
            counts["SQLiteMatches"]
            + counts["SQLiteDifferences"]
        )

        eligible = (

            counts["Valid"] > 0

            and counts["Invalid"] == 0

            and counts["Scale100NotExact"] == 0

            and counts["SQLiteDifferences"] == 0
        )

        MONETARY.append({

            "Table": table,

            "Column": column,

            "Classification": classification,

            "Rows": counts["Rows"],

            "Null_Values": counts["Null"],

            "Valid_Values": counts["Valid"],

            "Invalid_Values": counts["Invalid"],

            "Observed_Decimal_Scales":
                json.dumps(dict(scales), sort_keys=True),

            "Scale100_Exact_Conversions":
                counts["Scale100Exact"],

            "Scale100_Ineligible_Values":
                counts["Scale100NotExact"],

            "SQLite_Conversion_Matches":
                counts["SQLiteMatches"],

            "SQLite_Conversion_Differences":
                counts["SQLiteDifferences"],

            "Scale100_Conversion_Eligible": eligible,

            "Conservative_Integer_Sum_Safe":

                eligible

                and absolute_scaled_total
                <= SQLITE_INTEGER_MAX,

            "Rates_Additive": False,

            "Currency_Confirmed": False,

            "Monetary_Unit_Confirmed": False
        })

    log(
        f"Monetary fields assessed: {len(MONETARY)}"
    )


# ============================================================
# 7. PAYROLL REGISTER AND PERIOD REGISTRIES
# ============================================================

def load_registries(connection):

    log("[5/15] Loading controlled accounting registries")

    for period_id, start, end, pay_date, status in rows(

        connection,

        "PayrollPeriod",

        [
            "PayrollPeriodID",
            "PeriodStartDate",
            "PeriodEndDate",
            "PayDate",
            "Status"
        ]
    ):

        require(
            "Registry",
            "Unique payroll period identifier",
            False,
            key(period_id) in PERIOD_REGISTRY
        )

        PERIOD_REGISTRY[key(period_id)] = {

            "Start": start,

            "End": end,

            "PayDate": pay_date,

            "Status": status
        }

    for record in rows(

        connection,

        "PayrollRegister",

        [
            "PayrollRegisterID",
            "EmployeeID",
            "PayrollPeriodID",
            "CostCenterID",
            "Status"
        ]

        + REGISTER_FIELDS
    ):

        register_id = key(record[0])

        require(
            "Registry",
            "Unique payroll register identifier",
            False,
            register_id in REGISTERS
        )

        amounts = {

            field: dec(value)

            for field, value in zip(
                REGISTER_FIELDS,
                record[5:]
            )
        }

        REGISTERS[register_id] = {

            "Employee": key(record[1]),

            "Period": key(record[2]),

            "CostCenter": key(record[3]),

            "Status": record[4],

            **amounts
        }

    require(
        "Registry",
        "Payroll period registry",
        79,
        len(PERIOD_REGISTRY)
    )

    require(
        "Registry",
        "Payroll register registry",
        8197,
        len(REGISTERS)
    )

    employee_periods = {

        (
            record["Employee"],
            record["Period"]
        )

        for record in REGISTERS.values()
    }

    require(
        "Registry",
        "Employee-period uniqueness",
        8197,
        len(employee_periods)
    )


# ============================================================
# 8. FORMULA COMPARISON UTILITIES
# ============================================================

def formula(name, expression):

    return {

        "Formula": name,

        "Expression": expression,

        "Rows_Assessed": 0,

        "Comparable_Rows": 0,

        "Missing_Or_Invalid_Inputs": 0,

        "Exact_Matches": 0,

        "Differences": 0,

        "Business_Approved": False
    }


def compare(result, actual, expected):

    result["Rows_Assessed"] += 1

    if actual is None or expected is None:

        result["Missing_Or_Invalid_Inputs"] += 1

        return

    result["Comparable_Rows"] += 1

    if actual == expected:

        result["Exact_Matches"] += 1

    else:

        result["Differences"] += 1


def finish(result, destination):

    require(
        "Formula",
        result["Formula"] + ": row accounting",
        result["Rows_Assessed"],
        result["Comparable_Rows"]
        + result["Missing_Or_Invalid_Inputs"]
    )

    require(
        "Formula",
        result["Formula"] + ": comparison accounting",
        result["Comparable_Rows"],
        result["Exact_Matches"]
        + result["Differences"]
    )

    result["Full_Exact_Reconciliation"] = (

        result["Rows_Assessed"] > 0

        and result["Rows_Assessed"]
        == result["Exact_Matches"]
    )

    destination.append(result)


def sum_complete(values):

    values = list(values)

    if any(value is None for value in values):

        return None

    return sum(values, ZERO)


# ============================================================
# 9. COMBINED PAYROLL ACCOUNTING
# ============================================================

def reconcile_payroll_accounting(connection):

    log("[6/15] Reconciling payroll header and line amounts")

    counts = Counter()

    observed_types = Counter()

    for register_id, line_type, amount in rows(

        connection,

        "PayrollRegisterLine",

        [
            "PayrollRegisterID",
            "LineType",
            "Amount"
        ]
    ):

        register_id = key(register_id)

        counts["Rows"] += 1

        observed_types[str(line_type)] += 1

        if register_id not in REGISTERS:

            counts["UnmatchedRegister"] += 1

            continue

        counts["MatchedRegister"] += 1

        LINE_COUNTS[register_id][line_type] += 1

        number = dec(amount)

        if number is None:

            LINE_INVALID_GROUPS.add(register_id)

            counts["InvalidAmount"] += 1

            continue

        LINE_TOTALS[register_id][line_type] += number

    require(
        "Payroll Lines",
        "Line row coverage",
        127572,
        counts["Rows"]
    )

    require(
        "Payroll Lines",
        "Observed category registry",
        EXPECTED_LINE_TYPES,
        set(observed_types)
    )

    require(
        "Payroll Lines",
        "Parent register coverage",
        127572,
        counts["MatchedRegister"]
    )

    require(
        "Payroll Lines",
        "Invalid line amounts",
        0,
        counts["InvalidAmount"]
    )

    definitions = [

        (
            "COMBINED_EARNINGS_TO_GROSS",
            "GrossPay",
            EARNINGS_TYPES
        ),

        (
            "COMBINED_DEDUCTIONS_TO_WITHHOLDINGS",
            "EmployeeWithholdings",
            DEDUCTION_TYPES
        ),

        (
            "EMPLOYER_BENEFITS_RECONCILIATION",
            "EmployerBenefits",
            {"Employer Benefits"}
        ),

        (
            "EMPLOYER_TAX_RECONCILIATION",
            "EmployerPayrollTax",
            {"Employer Payroll Tax"}
        )
    ]

    results = {

        name: formula(

            name,

            "SUM("

            + " + ".join(sorted(categories))

            + ") = "

            + target
        )

        for name, target, categories in definitions
    }

    net = formula(

        "GROSS_TO_NET",

        "GrossPay - EmployeeWithholdings = NetPay"
    )

    line_net = formula(

        "LINE_DERIVED_NET_PAY",

        "Combined earnings - combined deductions = NetPay"
    )

    employer_cost = formula(

        "LINE_DERIVED_EMPLOYER_COST",

        "Line earnings + employer benefits + employer tax "
        "= corresponding register component total"
    )

    coverage = Counter()

    for register_id, record in REGISTERS.items():

        totals = LINE_TOTALS.get(register_id, {})

        categories = LINE_COUNTS.get(register_id, {})

        eligible = (

            register_id not in LINE_INVALID_GROUPS

            and bool(categories)
        )

        for name, target, expected_types in definitions:

            present = bool(

                set(categories).intersection(
                    expected_types
                )
            )

            expected = (

                sum(
                    (
                        totals.get(category, ZERO)

                        for category in expected_types
                    ),
                    ZERO
                )

                if eligible and present

                else None
            )

            compare(
                results[name],
                record[target],
                expected
            )

        gross = record["GrossPay"]

        withholding = record["EmployeeWithholdings"]

        expected_net = (

            gross - withholding

            if gross is not None
            and withholding is not None

            else None
        )

        compare(
            net,
            record["NetPay"],
            expected_net
        )

        earnings_present = bool(

            set(categories).intersection(
                EARNINGS_TYPES
            )
        )

        deductions_present = DEDUCTION_TYPES.issubset(
            categories
        )

        if eligible and earnings_present:

            earnings = sum(

                (
                    totals.get(category, ZERO)

                    for category in EARNINGS_TYPES
                ),

                ZERO
            )

        else:

            earnings = None

        deductions = (

            sum(

                (
                    totals.get(category, ZERO)

                    for category in DEDUCTION_TYPES
                ),

                ZERO
            )

            if eligible and deductions_present

            else None
        )

        compare(

            line_net,

            record["NetPay"],

            earnings - deductions

            if earnings is not None
            and deductions is not None

            else None
        )

        recorded_cost = sum_complete([

            record["GrossPay"],

            record["EmployerPayrollTax"],

            record["EmployerBenefits"]
        ])

        derived_cost = sum_complete([

            earnings,

            totals.get("Employer Benefits"),

            totals.get("Employer Payroll Tax")
        ]) if eligible else None

        compare(

            employer_cost,

            recorded_cost,

            derived_cost
        )

        if "Salary Earnings" in categories:

            coverage["SalaryRegisters"] += 1

        if (

            "Regular Earnings" in categories

            or "Overtime Earnings" in categories
        ):

            coverage["HourlyRegisters"] += 1

        if (

            "Salary Earnings" in categories

            and (
                "Regular Earnings" in categories

                or "Overtime Earnings" in categories
            )
        ):

            coverage["MixedSalaryHourlyRegisters"] += 1

        if not categories:

            coverage["RegistersWithoutLines"] += 1

        for category in (

            DEDUCTION_TYPES

            | {
                "Employer Benefits",
                "Employer Payroll Tax"
            }
        ):

            if categories.get(category, 0) != 1:

                coverage[
                    "NonstandardDeductionOrEmployerLineCounts"
                ] += 1

    for result in results.values():

        finish(result, ACCOUNTING)

    for result in (
        net,
        line_net,
        employer_cost
    ):

        finish(result, ACCOUNTING)

    ACCOUNTING.append({

        "Formula": "REGISTER_CATEGORY_COVERAGE",

        "Rows_Assessed": len(REGISTERS),

        **dict(coverage),

        "Business_Approved": False
    })

    require(
        "Accounting",
        "Previously verified gross-to-net matches",
        8197,
        net["Exact_Matches"]
    )

    for result in ACCOUNTING:

        if "Exact_Matches" in result:

            log(

                result["Formula"]

                + ": "

                + str(result["Exact_Matches"])

                + "/"

                + str(result["Rows_Assessed"])
            )


# ============================================================
# 10. LIABILITY REMITTANCE RECONCILIATION
# ============================================================

def reconcile_liabilities(connection):

    log("[7/15] Reconciling payroll liability remittances")

    period_totals = defaultdict(
        lambda: defaultdict(Decimal)
    )

    invalid_periods = set()

    for register_id, record in REGISTERS.items():

        period = record["Period"]

        totals = LINE_TOTALS.get(register_id, {})

        required = [

            totals.get("Benefits Deduction"),

            totals.get("Employee Tax Withholding"),

            totals.get("Employer Benefits"),

            record["EmployerPayrollTax"]
        ]

        if (

            any(value is None for value in required)

            or register_id in LINE_INVALID_GROUPS
        ):

            invalid_periods.add(period)

            continue

        period_totals[period]["BenefitsDeduction"] += (
            required[0]
        )

        period_totals[period]["EmployeeTax"] += (
            required[1]
        )

        period_totals[period]["EmployerBenefits"] += (
            required[2]
        )

        period_totals[period]["EmployerTax"] += (
            required[3]
        )

    mappings = {

        "Employee Tax Withholding": [

            ("EMPLOYEE_TAX_ONLY", ["EmployeeTax"])
        ],

        "Employer Payroll Tax": [

            ("EMPLOYER_TAX_ONLY", ["EmployerTax"])
        ],

        "Benefits and Other Deductions": [

            (
                "EMPLOYEE_BENEFITS_ONLY",
                ["BenefitsDeduction"]
            ),

            (
                "EMPLOYEE_PLUS_EMPLOYER_BENEFITS",
                [
                    "BenefitsDeduction",
                    "EmployerBenefits"
                ]
            )
        ]
    }

    results = {}

    counts = Counter()

    for period_id, liability_type, amount in rows(

        connection,

        "PayrollLiabilityRemittance",

        [
            "PayrollPeriodID",
            "LiabilityType",
            "Amount"
        ]
    ):

        period = key(period_id)

        counts["Rows"] += 1

        counts[str(liability_type)] += 1

        actual = dec(amount)

        for name, components in mappings.get(
            liability_type,
            []
        ):

            if name not in results:

                results[name] = formula(

                    name,

                    "Remittance amount = "

                    + " + ".join(components)
                )

            expected = None

            if (

                period in period_totals

                and period not in invalid_periods
            ):

                expected = sum_complete(

                    period_totals[period].get(component)

                    for component in components
                )

            compare(
                results[name],
                actual,
                expected
            )

    require(
        "Liability",
        "Remittance record coverage",
        231,
        counts["Rows"]
    )

    require(
        "Liability",
        "Observed liability categories",
        set(mappings),
        set(counts) - {"Rows"}
    )

    for result in results.values():

        finish(result, LIABILITY)

        log(

            result["Formula"]

            + ": "

            + str(result["Exact_Matches"])

            + "/"

            + str(result["Rows_Assessed"])
        )


# ============================================================
# 11. HOURS AND RATE ROUNDING
# ============================================================

def investigate_rounding(connection):

    log("[8/15] Investigating hours-rate calculations")

    profiles = defaultdict(Counter)

    modes = {

        "HalfUp": ROUND_HALF_UP,

        "HalfEven": ROUND_HALF_EVEN,

        "Truncate": ROUND_DOWN
    }

    for category, hours, rate, amount in rows(

        connection,

        "PayrollRegisterLine",

        [
            "LineType",
            "Hours",
            "Rate",
            "Amount"
        ]
    ):

        profile = profiles[str(category)]

        profile["Rows"] += 1

        hours = dec(hours)

        rate = dec(rate)

        amount = dec(amount)

        if any(

            value is None

            for value in (
                hours,
                rate,
                amount
            )
        ):

            profile["NotComparable"] += 1

            continue

        profile["Comparable"] += 1

        calculated = hours * rate

        difference = abs(calculated - amount)

        if difference == ZERO:

            profile["UnroundedExact"] += 1

        if difference <= CENT:

            profile["WithinOneHundredth"] += 1

        if difference > CENT:

            profile["OutsideOneHundredth"] += 1

        for label, mode in modes.items():

            rounded = calculated.quantize(
                CENT,
                rounding=mode
            )

            if rounded == amount:

                profile[label + "Matches"] += 1

        if category == "Overtime Earnings":

            for multiplier in (

                Decimal("1.5"),

                Decimal("2")
            ):

                adjusted = (

                    calculated * multiplier

                ).quantize(

                    CENT,

                    rounding=ROUND_HALF_UP
                )

                if adjusted == amount:

                    profile[

                        f"Multiplier_{multiplier}_Matches"

                    ] += 1

    for category, profile in sorted(profiles.items()):

        require(
            "Rounding",
            f"{category}: row accounting",
            profile["Rows"],
            profile["Comparable"]
            + profile["NotComparable"]
        )

        require(
            "Rounding",
            f"{category}: difference accounting",
            profile["Comparable"],
            profile["WithinOneHundredth"]
            + profile["OutsideOneHundredth"]
        )

        ROUNDING.append({

            "Line_Type": category,

            "Rows": profile["Rows"],

            "Comparable_Rows": profile["Comparable"],

            "Not_Comparable": profile["NotComparable"],

            "Unrounded_Exact":
                profile["UnroundedExact"],

            "Unrounded_Differences":

                profile["Comparable"]

                - profile["UnroundedExact"],

            "Within_One_Hundredth":
                profile["WithinOneHundredth"],

            "Outside_One_Hundredth":
                profile["OutsideOneHundredth"],

            "Half_Up_Matches":
                profile["HalfUpMatches"],

            "Half_Even_Matches":
                profile["HalfEvenMatches"],

            "Truncation_Matches":
                profile["TruncateMatches"],

            "Overtime_1_5_Multiplier_Matches":
                profile["Multiplier_1.5_Matches"],

            "Overtime_2_Multiplier_Matches":
                profile["Multiplier_2_Matches"],

            "Rounding_Policy_Approved": False,

            "Overtime_Policy_Approved": False,

            "Recorded_Amount_Replaced": False
        })

    require(
        "Rounding",
        "Payroll line coverage",
        127572,
        sum(row["Rows"] for row in ROUNDING)
    )

    require(
        "Rounding",
        "Historical unrounded discrepancies",
        81617,
        sum(
            row["Unrounded_Differences"]
            for row in ROUNDING
        )
    )


# ============================================================
# 12. PAYMENT AND PERIOD COMPLETENESS
# ============================================================

def assess_payments_and_periods(connection):

    log("[9/15] Investigating payment and period coverage")

    payment_counts = Counter()

    for (register_id,) in rows(

        connection,

        "PayrollPayment",

        ["PayrollRegisterID"]
    ):

        payment_counts[key(register_id)] += 1

    missing_registers = (

        set(REGISTERS)

        - set(payment_counts)
    )

    unknown_registers = (

        set(payment_counts)

        - set(REGISTERS)
    )

    require(
        "Payments",
        "Payment records",
        8194,
        sum(payment_counts.values())
    )

    require(
        "Payments",
        "Missing register payment references",
        3,
        len(missing_registers)
    )

    require(
        "Payments",
        "Unknown register payment references",
        0,
        len(unknown_registers)
    )

    status_counts = Counter()

    for register_id in missing_registers:

        status_counts[

            str(REGISTERS[register_id]["Status"])

        ] += 1

    PAYMENTS.append({

        "Diagnostic": "MISSING_PAYMENT_REFERENCE_PROFILE",

        "Payroll_Registers": len(REGISTERS),

        "Registers_With_Payment_References":

            len(set(REGISTERS).intersection(payment_counts)),

        "Registers_Without_Payment_References":

            len(missing_registers),

        "Missing_Reference_Status_Distribution":

            json.dumps(dict(status_counts), sort_keys=True),

        "Actual_Unpaid_Payroll_Confirmed": False,

        "Actual_Payment_Amount_Certified": False
    })

    register_counts = Counter(

        record["Period"]

        for record in REGISTERS.values()
    )

    periods_without_registers = (

        set(PERIOD_REGISTRY)

        - set(register_counts)
    )

    require(
        "Periods",
        "Periods without payroll registers",
        2,
        len(periods_without_registers)
    )

    for period in sorted(
        periods_without_registers,
        key=str
    ):

        record = PERIOD_REGISTRY[period]

        PERIODS.append({

            "Diagnostic": "PERIOD_WITHOUT_PAYROLL_RECORDS",

            "Period_Start": record["Start"],

            "Period_End": record["End"],

            "Scheduled_Pay_Date": record["PayDate"],

            "Recorded_Period_Status": record["Status"],

            "Register_Count": 0,

            "Missing_Payroll_Confirmed": False
        })

    PERIODS.append({

        "Diagnostic": "OVERALL_PERIOD_COVERAGE",

        "Source_Periods": len(PERIOD_REGISTRY),

        "Periods_With_Registers":

            len(set(PERIOD_REGISTRY).intersection(register_counts)),

        "Periods_Without_Registers":

            len(periods_without_registers),

        "Historical_Completeness_Confirmed": False
    })


# ============================================================
# 13. LABOR REFERENCE DISAGREEMENTS
# ============================================================

def assess_labor_references(connection):

    log("[10/15] Investigating payroll labor references")

    labor_registry = {}

    for labor_id, employee_id, period_id in rows(

        connection,

        "LaborTimeEntry",

        [
            "LaborTimeEntryID",
            "EmployeeID",
            "PayrollPeriodID"
        ]
    ):

        labor_registry[key(labor_id)] = (

            key(employee_id),

            key(period_id)
        )

    counts = Counter()

    for register_id, labor_id in rows(

        connection,

        "PayrollRegisterLine",

        [
            "PayrollRegisterID",
            "LaborTimeEntryID"
        ]
    ):

        counts["Rows"] += 1

        if missing(labor_id):

            counts["MissingLaborReference"] += 1

            continue

        labor = labor_registry.get(key(labor_id))

        register = REGISTERS.get(key(register_id))

        if labor is None:

            counts["UnmatchedLabor"] += 1

            continue

        if register is None:

            counts["UnmatchedRegister"] += 1

            continue

        employee_match = (

            labor[0] == register["Employee"]
        )

        period_match = (

            labor[1] == register["Period"]
        )

        if employee_match and period_match:

            counts["FullAgreement"] += 1

        elif not employee_match and period_match:

            counts["EmployeeOnlyDisagreement"] += 1

        elif employee_match and not period_match:

            counts["PeriodOnlyDisagreement"] += 1

        else:

            counts["BothDisagree"] += 1

    disagreements = (

        counts["EmployeeOnlyDisagreement"]

        + counts["PeriodOnlyDisagreement"]

        + counts["BothDisagree"]
    )

    require(
        "Labor",
        "Labor-reference row accounting",
        counts["Rows"],
        sum(

            value

            for name, value in counts.items()

            if name != "Rows"
        )
    )

    require(
        "Labor",
        "Historical reference disagreements",
        6,
        disagreements
    )

    require(
        "Labor",
        "Historical reference agreements",
        92118,
        counts["FullAgreement"]
    )

    LABOR.append({

        "Diagnostic": "PAYROLL_LABOR_REFERENCE_RECONCILIATION",

        **dict(counts),

        "Total_Disagreements": disagreements,

        "Source_References_Corrected": False,

        "Relationship_Approved": False
    })


# ============================================================
# 14. COMMISSION SOURCE RECONCILIATION
# ============================================================

def reconcile_commissions(connection):

    log("[11/15] Reconciling commission source documents")

    accruals = {}

    adjustments = {}

    for source_id, employee_id, amount in rows(

        connection,

        "SalesCommissionAccrual",

        [
            "SalesCommissionAccrualID",
            "SalesRepEmployeeID",
            "CommissionAmount"
        ]
    ):

        accruals[key(source_id)] = (

            key(employee_id),

            dec(amount)
        )

    for source_id, employee_id, amount in rows(

        connection,

        "SalesCommissionAdjustment",

        [
            "SalesCommissionAdjustmentID",
            "SalesRepEmployeeID",
            "CommissionAdjustmentAmount"
        ]
    ):

        adjustments[key(source_id)] = (

            key(employee_id),

            dec(amount)
        )

    payment_registry = {}

    header_formula = formula(

        "COMMISSION_HEADER_NET",

        "GrossAccrualAmount - AdjustmentAmount "
        "= NetPaymentAmount"
    )

    for record in rows(

        connection,

        "SalesCommissionPayment",

        [
            "SalesCommissionPaymentID",
            "SalesRepEmployeeID",
            "PaymentDate",
            "PeriodStartDate",
            "PeriodEndDate",
            "GrossAccrualAmount",
            "AdjustmentAmount",
            "NetPaymentAmount"
        ]
    ):

        gross = dec(record[5])

        adjustment = dec(record[6])

        net = dec(record[7])

        payment_registry[key(record[0])] = {

            "Employee": key(record[1]),

            "PaymentDate": record[2],

            "Start": record[3],

            "End": record[4],

            "Net": net
        }

        compare(

            header_formula,

            net,

            gross - adjustment

            if gross is not None
            and adjustment is not None

            else None
        )

    finish(header_formula, COMMISSIONS)

    require(
        "Commission",
        "Historical header reconciliation",
        196,
        header_formula["Exact_Matches"]
    )

    profiles = defaultdict(Counter)

    totals = defaultdict(Decimal)

    invalid_groups = set()

    payment_line_counts = Counter()

    for record in rows(

        connection,

        "SalesCommissionPaymentLine",

        [
            "SalesCommissionPaymentID",
            "SourceDocumentType",
            "SourceDocumentID",
            "SourceLineID",
            "SalesRepEmployeeID",
            "Amount"
        ]
    ):

        payment_id = key(record[0])

        source_type = str(record[1])

        source_document = key(record[2])

        source_line = key(record[3])

        employee = key(record[4])

        amount = dec(record[5])

        profile = profiles[source_type]

        profile["Rows"] += 1

        payment_line_counts[payment_id] += 1

        payment = payment_registry.get(payment_id)

        if payment is None:

            profile["UnmatchedPayment"] += 1

        elif employee != payment["Employee"]:

            profile["PaymentEmployeeDisagreement"] += 1

        else:

            profile["PaymentEmployeeAgreement"] += 1

        if amount is None:

            invalid_groups.add(payment_id)

        else:

            totals[payment_id] += amount

        # Assess both possible source identifiers.
        # These are candidate relationships only.

        for label, registry in (

            ("Accrual", accruals),

            ("Adjustment", adjustments)
        ):

            for field, identifier in (

                ("Document", source_document),

                ("Line", source_line)
            ):

                source = registry.get(identifier)

                prefix = label + field

                if source is None:

                    profile[prefix + "Unmatched"] += 1

                    continue

                profile[prefix + "Matched"] += 1

                if employee == source[0]:

                    profile[prefix + "EmployeeAgreement"] += 1

                if amount is not None and source[1] is not None:

                    if amount == source[1]:

                        profile[prefix + "PositiveExact"] += 1

                    if amount == -source[1]:

                        profile[prefix + "NegativeExact"] += 1

    line_formula = formula(

        "COMMISSION_PAYMENT_LINE_TOTAL",

        "SUM(PaymentLine.Amount) = NetPaymentAmount"
    )

    for payment_id, payment in payment_registry.items():

        compare(

            line_formula,

            payment["Net"],

            totals.get(payment_id)

            if payment_id not in invalid_groups

            and payment_id in payment_line_counts

            else None
        )

    finish(line_formula, COMMISSIONS)

    require(
        "Commission",
        "Historical payment line reconciliation",
        196,
        line_formula["Exact_Matches"]
    )

    require(
        "Commission",
        "Commission line coverage",
        27795,
        sum(
            profile["Rows"]
            for profile in profiles.values()
        )
    )

    for category, profile in sorted(profiles.items()):

        COMMISSIONS.append({

            "Formula": "COMMISSION_SOURCE_DOCUMENT_PROFILE",

            "Source_Document_Type": category,

            **dict(profile),

            "Source_Relationship_Approved": False
        })

    # Assess whether commission recipients and payment
    # dates overlap with payroll records.
    # Temporal overlap is not proof of double counting.

    employee_period_registry = {

        (
            record["Employee"],
            record["Period"]
        )

        for record in REGISTERS.values()
    }

    counts = Counter()

    for payment in payment_registry.values():

        counts["CommissionPayments"] += 1

        paid = parse_date(payment["PaymentDate"])

        if paid is None:

            counts["InvalidPaymentDate"] += 1

            continue

        matching_periods = []

        for period_id, period in PERIOD_REGISTRY.items():

            start = parse_date(period["Start"])

            end = parse_date(period["End"])

            if (

                start is not None

                and end is not None

                and start <= paid <= end
            ):

                matching_periods.append(period_id)

        if len(matching_periods) != 1:

            counts["NoUniquePayrollPeriod"] += 1

            continue

        employee_period = (

            payment["Employee"],

            matching_periods[0]
        )

        if employee_period in employee_period_registry:

            counts["PayrollEmployeePeriodOverlap"] += 1

        else:

            counts["NoPayrollEmployeePeriodOverlap"] += 1

    require(
        "Commission",
        "Commission overlap accounting",
        counts["CommissionPayments"],
        sum(

            value

            for name, value in counts.items()

            if name != "CommissionPayments"
        )
    )

    COMMISSIONS.append({

        "Formula": "COMMISSION_PAYROLL_TEMPORAL_OVERLAP",

        **dict(counts),

        "Actual_Compensation_Double_Counting_Confirmed": False,

        "Commission_Payroll_Overlap_Resolved": False
    })


# ============================================================
# 15. COST CENTER AND MONTHLY REPORTING
# ============================================================

def assess_cost_centers_and_months(connection):

    log("[12/15] Assessing reporting dimensions")

    cost_centers = {

        key(value)

        for (value,) in rows(

            connection,

            "CostCenter",

            ["CostCenterID"]
        )
    }

    employees = {}

    for employee_id, cost_center in rows(

        connection,

        "Employee",

        [
            "EmployeeID",
            "CostCenterID"
        ]
    ):

        employees[key(employee_id)] = key(cost_center)

    counts = Counter()

    for record in REGISTERS.values():

        counts["Rows"] += 1

        if record["CostCenter"] in cost_centers:

            counts["ValidRecordedCostCenter"] += 1

        else:

            counts["UnmatchedRecordedCostCenter"] += 1

        current = employees.get(record["Employee"])

        if current is None:

            counts["UnmatchedEmployee"] += 1

        elif current == record["CostCenter"]:

            counts["CurrentCostCenterAgreement"] += 1

        else:

            counts["CurrentCostCenterDisagreement"] += 1

    require(
        "Cost Center",
        "Recorded cost center accounting",
        8197,
        counts["ValidRecordedCostCenter"]
        + counts["UnmatchedRecordedCostCenter"]
    )

    COST_CENTERS.append({

        "Diagnostic": "HISTORICAL_COST_CENTER_REFERENCE",

        **dict(counts),

        "Historical_Allocation_Approved": False,

        "Current_Cost_Center_Substituted": False
    })

    monthly_counts = {

        "PeriodStart": Counter(),

        "PeriodEnd": Counter(),

        "ScheduledPayDate": Counter()
    }

    comparison = Counter()

    for record in REGISTERS.values():

        period = PERIOD_REGISTRY.get(record["Period"])

        comparison["Rows"] += 1

        if period is None:

            comparison["MissingPeriod"] += 1

            continue

        start_month = month(period["Start"])

        end_month = month(period["End"])

        pay_month = month(period["PayDate"])

        monthly_counts["PeriodStart"][start_month] += 1

        monthly_counts["PeriodEnd"][end_month] += 1

        monthly_counts["ScheduledPayDate"][pay_month] += 1

        if start_month != end_month:

            comparison["CrossMonthPayrollPeriod"] += 1

        if end_month != pay_month:

            comparison["EndMonthPayMonthDifference"] += 1

        if None in (
            start_month,
            end_month,
            pay_month
        ):

            comparison["MissingDateBasis"] += 1

    for basis, groups in monthly_counts.items():

        require(
            "Monthly Reporting",
            f"{basis}: row coverage",
            comparison["Rows"]
            - comparison["MissingPeriod"],
            sum(groups.values())
        )

        MONTHLY.append({

            "Diagnostic": "MONTHLY_BASIS_COVERAGE",

            "Reporting_Basis": basis,

            "Distinct_Valid_Months":

                len(
                    [
                        group

                        for group in groups

                        if group is not None
                    ]
                ),

            "Rows_Assigned":

                sum(groups.values()) - groups.get(None, 0),

            "Rows_Without_Valid_Month":

                groups.get(None, 0),

            "Accounting_Recognition_Basis_Approved": False
        })

    MONTHLY.append({

        "Diagnostic": "MONTHLY_BASIS_COMPARISON",

        **dict(comparison),

        "Monthly_Reporting_Basis_Approved": False
    })


# ============================================================
# 16. SQL DEVELOPMENT READINESS
# ============================================================

def build_design():

    log("[13/15] Building controlled SQL design register")

    definitions = [

        ("period", "PayrollPeriodID", "SOURCE"),

        ("register", "PayrollRegisterID", "SOURCE"),

        ("register_line", "PayrollRegisterLineID", "SOURCE"),

        ("payment", "PayrollPaymentID", "SOURCE"),

        (
            "liability_remittance",
            "PayrollLiabilityRemittanceID",
            "SOURCE"
        ),

        (
            "employee_compensation",
            "EmployeeID",
            "RESTRICTED_SOURCE"
        ),

        (
            "gross_net_reconciliation",
            "PayrollRegisterID",
            "ACCOUNTING"
        ),

        (
            "employer_cost",
            "PayrollRegisterID",
            "CANDIDATE_FORMULA"
        ),

        (
            "line_reconciliation",
            "PayrollRegisterID",
            "ACCOUNTING"
        ),

        (
            "line_type_summary",
            "LineType",
            "AGGREGATE"
        ),

        (
            "hours_rate_reconciliation",
            "PayrollRegisterLineID",
            "DIAGNOSTIC"
        ),

        (
            "payment_reconciliation",
            "PayrollRegisterID",
            "DIAGNOSTIC"
        ),

        (
            "period_summary",
            "PayrollPeriodID",
            "AGGREGATE"
        ),

        (
            "cost_center_summary",
            "CostCenterID",
            "AGGREGATE"
        ),

        (
            "monthly_summary",
            "YearMonth",
            "DATE_BASIS_REVIEW"
        ),

        (
            "liability_summary",
            "PayrollPeriodID|LiabilityType",
            "AGGREGATE"
        ),

        (
            "liability_reconciliation",
            "PayrollPeriodID|LiabilityType",
            "ACCOUNTING"
        ),

        (
            "workforce_reconciliation",
            "EmployeeID|PayrollPeriodID",
            "DIAGNOSTIC"
        ),

        (
            "labor_reference_reconciliation",
            "PayrollRegisterLineID",
            "DIAGNOSTIC"
        ),

        (
            "commission_rate",
            "SalesCommissionRateID",
            "RESTRICTED_SOURCE"
        ),

        (
            "commission_accrual",
            "SalesCommissionAccrualID",
            "RESTRICTED_SOURCE"
        ),

        (
            "commission_adjustment",
            "SalesCommissionAdjustmentID",
            "RESTRICTED_SOURCE"
        ),

        (
            "commission_payment",
            "SalesCommissionPaymentID",
            "RESTRICTED_SOURCE"
        ),

        (
            "commission_payment_line",
            "SalesCommissionPaymentLineID",
            "RESTRICTED_SOURCE"
        ),

        (
            "commission_reconciliation",
            "SalesCommissionPaymentID",
            "ACCOUNTING"
        ),

        (
            "data_quality",
            "DiagnosticCode",
            "DIAGNOSTIC"
        )
    ]

    for name, grain, category in definitions:

        DESIGN.append({

            "Proposed_View": "vw_payroll_" + name,

            "Candidate_Grain": grain,

            "Design_Category": category,

            "Access_Classification":
                "RESTRICTED_PENDING_ACCESS_REVIEW",

            "Requires_Independent_Validation": True,

            "SQL_Created": False,

            "Business_Approved": False,

            "Public_Release_Approved": False
        })

    rules = [

        "Preserve all protected databases.",

        "Preserve all historical evidence.",

        "Use exact Decimal arithmetic for validation.",

        "Retain recorded monetary source values.",

        "Use scale100 only for independently eligible fields.",

        "Validate integer aggregation overflow bounds.",

        "Do not assume currency or minor units.",

        "Do not assume original source precision is recoverable.",

        "Do not sum compensation rates.",

        "Do not silently replace missing amounts with zero.",

        "Do not infer payroll policy from matching formulas.",

        "Retain recorded line amounts separately from calculated amounts.",

        "Do not approve a rounding policy from observed agreement alone.",

        "Do not infer unpaid payroll from missing payment references.",

        "Do not infer missing payroll from empty calendar periods.",

        "Preserve labor-reference disagreements.",

        "Prevent register-to-line join multiplication.",

        "Do not combine overlapping workforce hours.",

        "Do not substitute current employee cost center for historical allocation.",

        "Identify the date basis of every monthly measure.",

        "Do not equate scheduled pay date with actual payment date.",

        "Keep commission accruals separate from commission payments.",

        "Do not combine commission and payroll expenditure without overlap resolution.",

        "Do not infer financial posting relationships.",

        "Do not certify statutory payroll compliance.",

        "Do not export individual compensation records.",

        "Do not export direct personal identifiers.",

        "Restrict access to payroll diagnostics.",

        "Do not publish payroll source data to GitHub.",

        "Operating system permissions remain unverified.",

        "Business approval remains outstanding.",

        "No public release approval is granted.",

        "No production promotion is permitted during assessment."
    ]

    for index, rule in enumerate(rules, start=1):

        GOVERNANCE.append({

            "Rule_ID": f"PAY45A3_GOV_{index:03d}",

            "Rule": rule,

            "Business_Approved": False,

            "Public_Release_Approved": False
        })


# ============================================================
# 17. CONSOLIDATED VALIDATION
# ============================================================

def consolidate():

    checks = [

        ("Historical evidence", 19, len(EVIDENCE)),

        ("Monetary fields", 39, len(MONETARY)),

        ("Accounting reports", 8, len(ACCOUNTING)),

        ("Liability formulas", 4, len(LIABILITY)),

        ("Payroll line categories", 7, len(ROUNDING)),

        ("Payment diagnostics", 1, len(PAYMENTS)),

        ("Period diagnostics", 3, len(PERIODS)),

        ("Labor diagnostics", 1, len(LABOR)),

        ("Cost center diagnostics", 1, len(COST_CENTERS)),

        ("Monthly diagnostics", 4, len(MONTHLY)),

        ("Proposed SQL views", 26, len(DESIGN)),

        ("Governance rules", 33, len(GOVERNANCE))
    ]

    for description, expected, actual in checks:

        require(
            "Consolidation",
            description,
            expected,
            actual
        )

    require(
        "Consolidation",
        "Commission diagnostics completed",
        True,
        len(COMMISSIONS) >= 4
    )

    require(
        "Consolidation",
        "Approved SQL views",
        0,
        sum(
            record["Business_Approved"]
            for record in DESIGN
        )
    )


# ============================================================
# 18. REPORT GENERATION
# ============================================================

def generate_reports():

    log("[15/15] Generating reconciliation reports")

    reports = {

        "910_payroll_accounting_evidence.csv":
            EVIDENCE,

        "911_payroll_exact_monetary_conversion.csv":
            MONETARY,

        "912_payroll_combined_accounting_reconciliation.csv":
            ACCOUNTING,

        "913_payroll_liability_reconciliation.csv":
            LIABILITY,

        "914_payroll_hours_rate_rounding.csv":
            ROUNDING,

        "915_payroll_payment_reference_diagnostics.csv":
            PAYMENTS,

        "916_payroll_period_completeness.csv":
            PERIODS,

        "917_payroll_labor_reference_diagnostics.csv":
            LABOR,

        "918_payroll_commission_source_reconciliation.csv":
            COMMISSIONS,

        "919_payroll_cost_center_allocation.csv":
            COST_CENTERS,

        "920_payroll_monthly_reporting_basis.csv":
            MONTHLY,

        "921_payroll_final_sql_design_candidates.csv":
            DESIGN,

        "922_payroll_accounting_governance.csv":
            GOVERNANCE,

        "923_payroll_accounting_database_preservation.csv":
            PRESERVATION,

        "924_payroll_accounting_validation_controls.csv":
            CONTROLS,

        "925_payroll_accounting_events.csv":
            EVENTS
    }

    hashes = {}

    for filename, records in reports.items():

        path = write_csv(filename, records)

        hashes[filename] = sha256(path)

    return hashes


# ============================================================
# 19. FINAL SUMMARY
# ============================================================

def build_summary(hashes):

    passed = sum(

        record["Status"] == "PASS"

        for record in CONTROLS
    )

    failed = len(CONTROLS) - passed

    unchanged = (

        len(PRESERVATION) == 7

        and all(

            record["Unchanged"]

            for record in PRESERVATION
        )
    )

    historical_controls = [

        record

        for record in CONTROLS

        if record["Category"]
        == "Evidence Preservation"
    ]

    evidence_preserved = (

        len(EVIDENCE) == 19

        and len(historical_controls) == 19

        and all(

            record["Status"] == "PASS"

            for record in historical_controls
        )
    )

    accounting_results = {

        record["Formula"]: {

            "Rows_Assessed":
                record["Rows_Assessed"],

            "Exact_Matches":
                record["Exact_Matches"],

            "Differences":
                record["Differences"],

            "Missing_Or_Invalid_Inputs":
                record["Missing_Or_Invalid_Inputs"],

            "Full_Exact_Reconciliation":
                record["Full_Exact_Reconciliation"]
        }

        for record in ACCOUNTING

        if "Exact_Matches" in record
    }

    liability_results = {

        record["Formula"]: {

            "Rows_Assessed":
                record["Rows_Assessed"],

            "Exact_Matches":
                record["Exact_Matches"],

            "Differences":
                record["Differences"],

            "Full_Exact_Reconciliation":
                record["Full_Exact_Reconciliation"]
        }

        for record in LIABILITY
    }

    # Explicitly distinguish diagnostic completion
    # from accounting formula certification.

    critical_formulas = [

        "COMBINED_EARNINGS_TO_GROSS",

        "COMBINED_DEDUCTIONS_TO_WITHHOLDINGS",

        "EMPLOYER_BENEFITS_RECONCILIATION",

        "EMPLOYER_TAX_RECONCILIATION",

        "GROSS_TO_NET",

        "LINE_DERIVED_NET_PAY",

        "LINE_DERIVED_EMPLOYER_COST"
    ]

    accounting_exact = all(

        accounting_results.get(
            name,
            {}
        ).get(
            "Full_Exact_Reconciliation",
            False
        )

        for name in critical_formulas
    )

    core_monetary_fields = {

        (
            "PayrollRegister",
            column
        )

        for column in REGISTER_FIELDS
    }

    core_monetary_fields.update({

        ("PayrollRegisterLine", "Amount"),

        ("PayrollLiabilityRemittance", "Amount")
    })

    eligible_fields = {

        (
            record["Table"],
            record["Column"]
        )

        for record in MONETARY

        if record["Scale100_Conversion_Eligible"]

        and record["Conservative_Integer_Sum_Safe"]
    }

    core_scale_eligible = core_monetary_fields.issubset(
        eligible_fields
    )

    assessment_passed = (

        ERROR is None

        and failed == 0

        and unchanged

        and evidence_preserved

        and len(MONETARY) == 39

        and len(ACCOUNTING) == 8

        and len(LIABILITY) == 4

        and len(DESIGN) == 26

        and len(hashes) == 16
    )

    ready_for_controlled_development = (

        assessment_passed

        and accounting_exact

        and core_scale_eligible
    )

    return {

        "Run_ID": RUN_ID,

        "Script": SCRIPT,

        "Script_Version": VERSION,

        "Previous_Run_ID": PREVIOUS_RUN,

        "Previous_Summary_SHA256":
            PREVIOUS_SUMMARY_HASH,

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Historical_Evidence_Preserved":
            evidence_preserved,

        "Monetary_Fields_Assessed":
            len(MONETARY),

        "Monetary_Value_Positions_Assessed":
            sum(
                record["Rows"]
                for record in MONETARY
            ),

        "Exact_Scale100_Conversions":
            sum(
                record["Scale100_Exact_Conversions"]
                for record in MONETARY
            ),

        "Scale100_Ineligible_Values":
            sum(
                record["Scale100_Ineligible_Values"]
                for record in MONETARY
            ),

        "SQLite_Conversion_Differences":
            sum(
                record["SQLite_Conversion_Differences"]
                for record in MONETARY
            ),

        "Scale100_Eligible_Fields":
            sum(
                record["Scale100_Conversion_Eligible"]
                for record in MONETARY
            ),

        "Core_Payroll_Monetary_Fields_Eligible":
            core_scale_eligible,

        "Accounting_Formulas_Assessed":
            len(accounting_results),

        "Accounting_Formula_Results":
            accounting_results,

        "Core_Accounting_Formulas_Exact":
            accounting_exact,

        "Liability_Formula_Results":
            liability_results,

        "Payroll_Line_Types_Assessed":
            len(ROUNDING),

        "Hours_Rate_Unrounded_Differences":
            sum(
                record["Unrounded_Differences"]
                for record in ROUNDING
            ),

        "Hours_Rate_Half_Up_Matches":
            sum(
                record["Half_Up_Matches"]
                for record in ROUNDING
            ),

        "Hours_Rate_Half_Even_Matches":
            sum(
                record["Half_Even_Matches"]
                for record in ROUNDING
            ),

        "Hours_Rate_Truncation_Matches":
            sum(
                record["Truncation_Matches"]
                for record in ROUNDING
            ),

        "Payment_Diagnostics":
            len(PAYMENTS),

        "Period_Diagnostics":
            len(PERIODS),

        "Labor_Diagnostics":
            len(LABOR),

        "Commission_Diagnostics":
            len(COMMISSIONS),

        "Cost_Center_Diagnostics":
            len(COST_CENTERS),

        "Monthly_Reporting_Diagnostics":
            len(MONTHLY),

        "Proposed_SQL_Views":
            len(DESIGN),

        "Governance_Rules":
            len(GOVERNANCE),

        "Controls_Assessed":
            len(CONTROLS),

        "Controls_Passed":
            passed,

        "Controls_Failed":
            failed,

        "Database_SHA256_Before":
            BEFORE_HASHES,

        "Database_SHA256_After":
            AFTER_HASHES,

        "All_Databases_Unchanged":
            unchanged,

        "Source_Data_Modifications": 0,

        "SQL_Views_Created": 0,

        "New_Foreign_Keys_Created": 0,

        "Employee_Compensation_Records_Exported": 0,

        "Employee_Personal_Records_Exported": 0,

        "Currency_Confirmed": False,

        "Monetary_Unit_Confirmed": False,

        "Full_Monetary_Precision_Certified": False,

        "Payroll_Rounding_Policy_Approved": False,

        "Overtime_Policy_Approved": False,

        "Payroll_Line_Mapping_Business_Approved": False,

        "Actual_Payment_Amount_Certified": False,

        "Employer_Labor_Cost_Business_Approved": False,

        "Payroll_To_Finance_Reconciled": False,

        "Commission_Payroll_Overlap_Resolved": False,

        "Historical_Payroll_Completeness_Confirmed": False,

        "Historical_Cost_Center_Allocation_Approved": False,

        "Monthly_Accounting_Basis_Approved": False,

        "Statutory_Payroll_Compliance_Certified": False,

        "Operating_System_Permissions_Verified": False,

        "Business_KPIs_Certified": 0,

        "Business_Approval_Completed": False,

        "Public_Release_Approved": False,

        "Production_Database_Promoted": False,

        "Payroll_Accounting_Assessment_Passed":
            assessment_passed,

        "Ready_For_Script_45B_Design_Review":
            assessment_passed,

        "Ready_For_Controlled_SQL_Development":
            ready_for_controlled_development,

        "Ready_For_Unconditional_SQL_Development":
            False,

        "Execution_Error": ERROR,

        "Execution_Time_Seconds":
            round(time.perf_counter() - START, 2),

        "Run_Archive": str(ARCHIVE),

        "Report_SHA256": hashes
    }


# ============================================================
# 20. MAIN EXECUTION
# ============================================================

def main():

    global CONNECTION
    global ERROR

    ARCHIVE.mkdir(

        parents=True,

        exist_ok=False
    )

    print("=" * 78)

    print("PAYROLL ACCOUNTING AND MONETARY RECONCILIATION")

    print("=" * 78)

    print("Run ID:", RUN_ID)

    print("Script version:", VERSION)

    print("Previous run:", PREVIOUS_RUN)

    print("Database access: READ ONLY")

    print("Compensation record export: PROHIBITED")

    print("Currency assumptions: PROHIBITED")

    print("=" * 78)

    try:

        verify_databases_before()

        verify_previous_run()

        CONNECTION = connect_read_only()

        assess_inventory(CONNECTION)

        with localcontext() as context:

            context.prec = 80

            validate_monetary_conversion(
                CONNECTION
            )

            load_registries(
                CONNECTION
            )

            reconcile_payroll_accounting(
                CONNECTION
            )

            reconcile_liabilities(
                CONNECTION
            )

            investigate_rounding(
                CONNECTION
            )

            assess_payments_and_periods(
                CONNECTION
            )

            assess_labor_references(
                CONNECTION
            )

            reconcile_commissions(
                CONNECTION
            )

            assess_cost_centers_and_months(
                CONNECTION
            )

        build_design()

        consolidate()

    except Exception as error:

        ERROR = (

            f"{type(error).__name__}: {error}"
        )

        log(f"EXECUTION ERROR: {ERROR}")

        control(
            "Execution",
            "Assessment completed",
            True,
            False
        )

    finally:

        if CONNECTION is not None:

            try:

                CONNECTION.rollback()

            finally:

                CONNECTION.close()

                CONNECTION = None

        verify_preservation_after()

    hashes = generate_reports()

    summary = build_summary(hashes)

    summary_path = write_json(

        "926_payroll_accounting_reconciliation_summary.json",

        summary
    )

    print()

    print("=" * 78)

    print("PAYROLL ACCOUNTING RECONCILIATION COMPLETION")

    print("=" * 78)

    for field, value in summary.items():

        if isinstance(value, dict):

            continue

        print(

            field.replace("_", " ") + ":",

            value
        )

    print()

    print("ACCOUNTING FORMULA RESULTS")

    for name, result in summary[
        "Accounting_Formula_Results"
    ].items():

        print(

            name,

            "| Exact:", result["Exact_Matches"],

            "| Assessed:", result["Rows_Assessed"],

            "| Differences:", result["Differences"],

            "| Missing:", result["Missing_Or_Invalid_Inputs"]
        )

    print()

    print("LIABILITY FORMULA RESULTS")

    for name, result in summary[
        "Liability_Formula_Results"
    ].items():

        print(

            name,

            "| Exact:", result["Exact_Matches"],

            "| Assessed:", result["Rows_Assessed"],

            "| Differences:", result["Differences"]
        )

    print()

    print("Summary SHA256:", sha256(summary_path))

    print("=" * 78)

    print("FINAL SUMMARY JSON")

    print(

        json.dumps(

            summary,

            indent=2,

            ensure_ascii=False,

            default=str
        )
    )

    print("=" * 78)

    if not summary[
        "Payroll_Accounting_Assessment_Passed"
    ]:

        print("PAYROLL ACCOUNTING ASSESSMENT FAILED.")

        print("REVIEW VALIDATION CONTROLS.")

        raise SystemExit(1)

    print("PAYROLL ACCOUNTING ASSESSMENT PASSED.")

    if summary[
        "Ready_For_Controlled_SQL_Development"
    ]:

        print("READY FOR CONTROLLED SCRIPT 45B DEVELOPMENT.")

    else:

        print("ACCOUNTING OR MONETARY DESIGN REVIEW REQUIRED.")

    print("UNCONDITIONAL SQL DEVELOPMENT NOT APPROVED.")


if __name__ == "__main__":

    main()
