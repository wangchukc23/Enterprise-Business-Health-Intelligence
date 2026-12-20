
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
============================================================
Script: 45C2_payroll_independent_aggregation_validation.py
Version: 1.0

Purpose:
    Independently reconstruct and validate the remaining
    eight payroll analytical views from source tables.

Database access:
    READ ONLY

Production promotion:
    PROHIBITED

Dependencies:
    Python standard library only.
============================================================
"""

from pathlib import Path
from collections import defaultdict, Counter
from datetime import datetime
from decimal import Decimal
import csv
import hashlib
import json
import math
import sqlite3
import time


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DB = ROOT / "04_SQL" / "Database"
DEV = DB / "Development"
BACKUPS = DB / "Backups"

PRODUCTION = DB / "enterprise_business_health.db"

PAYROLL = DEV / "enterprise_business_health_payroll_dev.db"

PREVIOUS_RUN = "20261213_055554_176507"

PREVIOUS_SHA256 = (
    "0519228BBB9AE2A9550F72F4474F7CED"
    "23BC980DAD9DCE6279B5EFF50E5AE4CD"
)

PREVIOUS_ARCHIVE = (
    BACKUPS
    / "Payroll_Independent_Source_Validation_Runs"
    / PREVIOUS_RUN
)

PREVIOUS_SUMMARY = (
    PREVIOUS_ARCHIVE
    / "960_payroll_independent_source_summary.json"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    BACKUPS
    / "Payroll_Independent_Aggregation_Validation_Runs"
    / RUN_ID
)

ABS_TOL = 1e-6
REL_TOL = 1e-12

DATABASES = {
    "Production": PRODUCTION,
    "Finance Development":
        DEV / "enterprise_business_health_dev.db",
    "Sales Development":
        DEV / "enterprise_business_health_sales_dev.db",
    "Procurement Development":
        DEV / "enterprise_business_health_procurement_dev.db",
    "Manufacturing Development":
        DEV / "enterprise_business_health_manufacturing_dev.db",
    "Inventory Development":
        DEV / "enterprise_business_health_inventory_dev.db",
    "HR Development":
        DEV / "enterprise_business_health_hr_dev.db",
    "Payroll Development": PAYROLL,
}

TARGETS = {
    "vw_payroll_line_type_summary": (
        539, 6, ("PayrollPeriodID", "LineType")
    ),
    "vw_payroll_period_summary": (
        79, 14, ("PayrollPeriodID",)
    ),
    "vw_payroll_cost_center_summary": (
        770, 11,
        ("PayrollPeriodID", "HistoricalCostCenterID")
    ),
    "vw_payroll_monthly_summary": (
        107, 10,
        ("ReportingBasis", "ReportingMonth")
    ),
    "vw_payroll_liability_summary": (
        231, 4,
        ("PayrollPeriodID", "LiabilityType")
    ),
    "vw_payroll_liability_reconciliation": (
        231, 6,
        ("PayrollPeriodID", "LiabilityType")
    ),
    "vw_payroll_workforce_reconciliation": (
        8200, 14,
        ("EmployeeID", "PayrollPeriodID")
    ),
    "vw_payroll_data_quality": (
        11, 2, ("Diagnostic",)
    ),
}

MONEY_FIELDS = (
    "GrossPay",
    "EmployeeWithholdings",
    "NetPay",
    "EmployerPayrollTax",
    "EmployerBenefits",
)

EARNINGS_TYPES = {
    "Regular Earnings",
    "Overtime Earnings",
    "Salary Earnings",
}

LIABILITY_TYPES = (
    "Employee Tax Withholding",
    "Employer Payroll Tax",
    "Benefits and Other Deductions",
)

KNOWN_LINE_TYPES = EARNINGS_TYPES | {
    "Benefits Deduction",
    "Employee Tax Withholding",
    "Employer Benefits",
    "Employer Payroll Tax",
}

CONTROLS = []
EVENTS = []
EVIDENCE = []
INVENTORY = []
COMPARISONS = []
COVERAGE = []
DIAGNOSTICS = []
BENCHMARKS = []
PRESERVATION = []
GOVERNANCE = []

BEFORE = {}
EVIDENCE_BEFORE = {}


# ============================================================
# 2. GENERAL UTILITIES
# ============================================================

def sha256(path):
    digest = hashlib.sha256()

    with path.open("rb") as handle:
        for block in iter(
            lambda: handle.read(1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def log(message):
    stamp = datetime.now().strftime("%H:%M:%S")

    print(f"[{stamp}] {message}", flush=True)

    EVENTS.append({
        "Time": stamp,
        "Event": message,
    })


def control(name, expected, actual, fatal=True):
    passed = expected == actual

    CONTROLS.append({
        "Control_ID": len(CONTROLS) + 1,
        "Control": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL",
    })

    if not passed and fatal:
        raise RuntimeError(f"Control failed: {name}")

    return passed


def read_csv(path):
    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as handle:
        return list(csv.DictReader(handle))


def write_csv(path, records):
    if not records:
        path.write_text(
            "No_Records\n",
            encoding="utf-8-sig"
        )
        return

    fields = list(records[0])

    for record in records:
        for key in record:
            if key not in fields:
                fields.append(key)

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(records)


def open_readonly(path):
    if not path.is_file():
        raise FileNotFoundError(path)

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True,
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA query_only = ON")

    control(
        f"Read-only protection: {path.name}",
        1,
        connection.execute(
            "PRAGMA query_only"
        ).fetchone()[0]
    )

    return connection


def read_table(connection, table, columns):
    quoted = ", ".join(
        f'"{column}"' for column in columns
    )

    return [
        dict(row)
        for row in connection.execute(
            f'SELECT {quoted} FROM "{table}"'
        )
    ]


def exact_money(value):
    if value is None:
        return None

    number = Decimal(str(value))

    if not number.is_finite():
        raise ValueError("Non-finite monetary value")

    scaled = number * Decimal(100)

    if scaled != scaled.to_integral_value():
        raise ValueError(
            "Monetary value exceeds registered scale"
        )

    result = int(scaled)

    if abs(result) > 9223372036854775807:
        raise OverflowError("SQLite integer limit exceeded")

    return result


def decimal_number(value):
    if value is None:
        return None

    number = Decimal(str(value))

    if not number.is_finite():
        raise ValueError("Invalid numerical value")

    return number


def sql_sum(values):
    valid = [
        value for value in values
        if value is not None
    ]

    return sum(valid) if valid else None


def nullable_add(*values):
    if any(value is None for value in values):
        return None

    return sum(values)


def nullable_subtract(first, second):
    if first is None or second is None:
        return None

    return first - second


def equal_value(expected, actual):
    if expected is None or actual is None:
        return expected is None and actual is None

    if isinstance(expected, Decimal):
        if not isinstance(actual, (int, float)):
            return False

        return math.isclose(
            float(expected),
            float(actual),
            abs_tol=ABS_TOL,
            rel_tol=REL_TOL,
        )

    if isinstance(expected, int):
        return (
            isinstance(actual, int)
            and expected == actual
        )

    if isinstance(expected, float):
        if not isinstance(actual, (int, float)):
            return False

        return math.isclose(
            expected,
            actual,
            abs_tol=ABS_TOL,
            rel_tol=REL_TOL,
        )

    return (
        type(expected) is type(actual)
        and expected == actual
    )


def unique_index(records, columns, name):
    result = {}

    for record in records:
        key = tuple(
            record[column] for column in columns
        )

        if any(value is None for value in key):
            raise RuntimeError(
                f"NULL analytical key: {name}"
            )

        if key in result:
            raise RuntimeError(
                f"Duplicate analytical key: {name}"
            )

        result[key] = record

    control(
        f"Unique complete grain: {name}",
        len(records),
        len(result),
    )

    return result


def group_records(records, columns):
    groups = defaultdict(list)

    for record in records:
        key = tuple(
            record[column] for column in columns
        )

        groups[key].append(record)

    return groups


# ============================================================
# 3. HISTORICAL EVIDENCE AUTHENTICATION
# ============================================================

def verify_history():
    control(
        "Previous summary exists",
        True,
        PREVIOUS_SUMMARY.is_file(),
    )

    observed = sha256(PREVIOUS_SUMMARY)

    control(
        "Previous summary SHA256",
        PREVIOUS_SHA256,
        observed,
    )

    EVIDENCE_BEFORE[PREVIOUS_SUMMARY] = observed

    EVIDENCE.append({
        "File": PREVIOUS_SUMMARY.name,
        "Expected_SHA256": PREVIOUS_SHA256,
        "Actual_SHA256": observed,
        "Verified": True,
    })

    previous = json.loads(
        PREVIOUS_SUMMARY.read_text(
            encoding="utf-8-sig"
        )
    )

    required = {
        "Run_ID": PREVIOUS_RUN,
        "Script": "45C1",
        "Script_Version": "1.1",
        "Controls_Assessed": 1354,
        "Controls_Passed": 1354,
        "Controls_Failed": 0,
        "Structurally_Validated_Views": 26,
        "Independently_Validated_Source_Views": 18,
        "Independently_Validated_Columns": 211,
        "Total_Payroll_Columns": 278,
        "Pending_Independent_Columns": 67,
        "Independent_Cell_Comparisons": 5106127,
        "Independent_Cell_Differences": 0,
        "Expected_NULL_Comparisons": 428670,
        "Actual_NULL_Comparisons": 428670,
        "All_Protected_Databases_Unchanged": True,
        "Independent_Source_Validation_Passed": True,
        "Ready_For_Script_45C2": True,
        "Production_Database_Promoted": False,
        "Execution_Error": None,
    }

    for field, expected in required.items():
        control(
            f"Historical summary: {field}",
            expected,
            previous.get(field),
        )

    report_hashes = previous["Report_SHA256"]

    control(
        "Registered supporting reports",
        9,
        len(report_hashes),
    )

    for filename, expected in report_hashes.items():
        control(
            f"Safe evidence filename: {filename}",
            filename,
            Path(filename).name,
        )

        path = PREVIOUS_ARCHIVE / filename

        actual = sha256(path)

        control(
            f"Historical report SHA256: {filename}",
            expected,
            actual,
        )

        EVIDENCE_BEFORE[path] = actual

        EVIDENCE.append({
            "File": filename,
            "Expected_SHA256": expected,
            "Actual_SHA256": actual,
            "Verified": True,
        })

    historical_controls = read_csv(
        PREVIOUS_ARCHIVE
        / "958_payroll_independent_controls.csv"
    )

    control(
        "Historical control records",
        1354,
        len(historical_controls),
    )

    control(
        "Historical failed controls",
        0,
        sum(
            row["Status"] != "PASS"
            for row in historical_controls
        ),
    )

    comparisons = read_csv(
        PREVIOUS_ARCHIVE
        / "953_payroll_independent_comparisons.csv"
    )

    control(
        "Historical comparison columns",
        211,
        len(comparisons),
    )

    control(
        "Historical comparison total",
        5106127,
        sum(
            int(row["Comparisons"])
            for row in comparisons
        ),
    )

    control(
        "Historical cell differences",
        0,
        sum(
            int(row["Differences"])
            for row in comparisons
        ),
    )

    coverage = read_csv(
        PREVIOUS_ARCHIVE
        / "954_payroll_independent_column_coverage.csv"
    )

    control(
        "Historical coverage records",
        278,
        len(coverage),
    )

    validated = {
        (row["View"], row["Column"])
        for row in coverage
        if row["Independently_Validated"] == "True"
    }

    pending = {
        (row["View"], row["Column"])
        for row in coverage
        if row["Independently_Validated"] == "False"
    }

    control("Historical validated columns", 211, len(validated))
    control("Historical pending columns", 67, len(pending))

    control(
        "Historical coverage disjoint",
        0,
        len(validated & pending),
    )

    control(
        "Pending view registry",
        set(TARGETS),
        {view for view, column in pending},
    )

    historical_pairs = {
        (row["View"], row["Column"])
        for row in comparisons
    }

    control(
        "Historical comparison coverage agreement",
        validated,
        historical_pairs,
    )

    return previous, coverage, pending


# ============================================================
# 4. DATABASE FINGERPRINT PROTECTION
# ============================================================

def protect_databases():
    historical = read_csv(
        PREVIOUS_ARCHIVE
        / "957_payroll_independent_preservation.csv"
    )

    expected_hashes = {
        row["Database"]: row["After_SHA256"]
        for row in historical
    }

    control(
        "Protected database registry",
        set(DATABASES),
        set(expected_hashes),
    )

    for name, path in DATABASES.items():
        control(
            f"Database exists: {name}",
            True,
            path.is_file(),
        )

        for suffix in ("-wal", "-journal"):
            sidecar = Path(str(path) + suffix)

            control(
                f"No active transaction sidecar: "
                f"{name} {suffix}",
                False,
                sidecar.exists(),
            )

        actual = sha256(path)

        BEFORE[name] = actual

        control(
            f"Registered database fingerprint: {name}",
            expected_hashes[name],
            actual,
        )


# ============================================================
# 5. INDEPENDENT SOURCE LOADING
# ============================================================

def load_sources(source):
    tables = {}

    tables["period"] = read_table(
        source,
        "PayrollPeriod",
        (
            "PayrollPeriodID",
            "PeriodStartDate",
            "PeriodEndDate",
            "PayDate",
            "Status",
        ),
    )

    tables["register"] = read_table(
        source,
        "PayrollRegister",
        (
            "PayrollRegisterID",
            "PayrollPeriodID",
            "EmployeeID",
            "CostCenterID",
            *MONEY_FIELDS,
        ),
    )

    tables["line"] = read_table(
        source,
        "PayrollRegisterLine",
        (
            "PayrollRegisterLineID",
            "PayrollRegisterID",
            "LineType",
            "Amount",
            "LaborTimeEntryID",
        ),
    )

    tables["payment"] = read_table(
        source,
        "PayrollPayment",
        (
            "PayrollPaymentID",
            "PayrollRegisterID",
        ),
    )

    tables["liability"] = read_table(
        source,
        "PayrollLiabilityRemittance",
        (
            "PayrollLiabilityRemittanceID",
            "PayrollPeriodID",
            "LiabilityType",
            "Amount",
        ),
    )

    tables["employee"] = read_table(
        source,
        "Employee",
        ("EmployeeID", "CostCenterID"),
    )

    tables["cost_center"] = read_table(
        source,
        "CostCenter",
        ("CostCenterID", "CostCenterName"),
    )

    tables["labor"] = read_table(
        source,
        "LaborTimeEntry",
        (
            "LaborTimeEntryID",
            "EmployeeID",
            "PayrollPeriodID",
            "RegularHours",
            "OvertimeHours",
        ),
    )

    tables["clock"] = read_table(
        source,
        "TimeClockEntry",
        (
            "TimeClockEntryID",
            "EmployeeID",
            "PayrollPeriodID",
            "RegularHours",
            "OvertimeHours",
        ),
    )

    tables["overtime"] = read_table(
        source,
        "OvertimeApproval",
        (
            "OvertimeApprovalID",
            "EmployeeID",
            "PayrollPeriodID",
            "ApprovedHours",
        ),
    )

    tables["absence"] = read_table(
        source,
        "EmployeeAbsence",
        (
            "EmployeeAbsenceID",
            "EmployeeID",
            "PayrollPeriodID",
            "HoursAbsent",
        ),
    )

    tables["commission"] = read_table(
        source,
        "SalesCommissionPayment",
        (
            "SalesCommissionPaymentID",
            "SalesRepEmployeeID",
            "PeriodStartDate",
            "PeriodEndDate",
        ),
    )

    expected_counts = {
        "period": 79,
        "register": 8197,
        "line": 127572,
        "payment": 8194,
        "liability": 231,
        "employee": 120,
        "cost_center": 10,
        "labor": 68859,
        "clock": 52967,
        "overtime": 18145,
        "absence": 38,
        "commission": 196,
    }

    for name, expected in expected_counts.items():
        control(
            f"Source record count: {name}",
            expected,
            len(tables[name]),
        )

    for register in tables["register"]:
        for field in MONEY_FIELDS:
            register[field + "_S100"] = exact_money(
                register[field]
            )

    for name in ("line", "liability"):
        for row in tables[name]:
            row["Amount_S100"] = exact_money(
                row["Amount"]
            )

    return tables


# ============================================================
# 6. PAYROLL LINE TYPE SUMMARY
# ============================================================

def build_line_type_summary(tables):
    register_index = {
        row["PayrollRegisterID"]: row
        for row in tables["register"]
    }

    groups = defaultdict(list)

    for line in tables["line"]:
        register = register_index[
            line["PayrollRegisterID"]
        ]

        key = (
            register["PayrollPeriodID"],
            line["LineType"],
        )

        groups[key].append(line)

    result = []

    for (period, category), lines in groups.items():
        amounts = [
            line["Amount_S100"]
            for line in lines
        ]

        result.append({
            "PayrollPeriodID": period,
            "LineType": category,
            "LineCount": len(lines),
            "RegisterCount": len({
                line["PayrollRegisterID"]
                for line in lines
            }),
            "ValidAmountCount": sum(
                value is not None
                for value in amounts
            ),
            "RecordedAmount_S100": sql_sum(amounts),
        })

    control(
        "Line summary source completeness",
        len(tables["line"]),
        sum(row["LineCount"] for row in result),
    )

    return result


# ============================================================
# 7. SHARED REGISTER AGGREGATION
# ============================================================

def aggregate_registers(registers):
    result = {
        "RegisterCount": len(registers),
        "RecordedEmployeeCount": len({
            row["EmployeeID"]
            for row in registers
            if row["EmployeeID"] is not None
        }),
    }

    for field in MONEY_FIELDS:
        column = field + "_S100"

        result[column] = sql_sum(
            row[column] for row in registers
        )

    result["DerivedEmployerCost_S100"] = sql_sum(
        nullable_add(
            row["GrossPay_S100"],
            row["EmployerPayrollTax_S100"],
            row["EmployerBenefits_S100"],
        )
        for row in registers
    )

    return result


def build_period_summary(tables):
    groups = group_records(
        tables["register"],
        ("PayrollPeriodID",),
    )

    result = []

    for period in tables["period"]:
        key = (period["PayrollPeriodID"],)

        registers = groups.get(key, [])

        result.append({
            "PayrollPeriodID": key[0],
            "PeriodStartDate":
                period["PeriodStartDate"],
            "PeriodEndDate":
                period["PeriodEndDate"],
            "ScheduledPayDate":
                period["PayDate"],
            "PeriodStatus":
                period["Status"],
            **aggregate_registers(registers),
            "CoverageStatus": (
                "REGISTER_RECORDS_PRESENT"
                if registers
                else "NO_REGISTER_RECORDS"
            ),
        })

    empty = [
        row for row in result
        if row["RegisterCount"] == 0
    ]

    control(
        "Periods without registers",
        2,
        len(empty),
    )

    for row in empty:
        control(
            "Empty period preserves NULL monetary sums",
            True,
            all(
                row[field + "_S100"] is None
                for field in MONEY_FIELDS
            )
            and row["DerivedEmployerCost_S100"] is None,
        )

    return result


# ============================================================
# 8. HISTORICAL COST CENTER SUMMARY
# ============================================================

def build_cost_center_summary(tables):
    names = {
        row["CostCenterID"]: row["CostCenterName"]
        for row in tables["cost_center"]
    }

    groups = group_records(
        tables["register"],
        ("PayrollPeriodID", "CostCenterID"),
    )

    result = []

    for (period, center), registers in groups.items():
        result.append({
            "PayrollPeriodID": period,
            "HistoricalCostCenterID": center,
            "CostCenterName": names.get(center),
            **aggregate_registers(registers),
        })

    control(
        "Cost center summary register completeness",
        8197,
        sum(
            row["RegisterCount"]
            for row in result
        ),
    )

    return result


# ============================================================
# 9. MONTHLY REPORTING BASIS VALIDATION
# ============================================================

def build_monthly_summary(tables):
    periods = {
        row["PayrollPeriodID"]: row
        for row in tables["period"]
    }

    bases = {
        "PERIOD_START": "PeriodStartDate",
        "PERIOD_END": "PeriodEndDate",
        "SCHEDULED_PAY_DATE": "PayDate",
    }

    groups = defaultdict(list)

    for register in tables["register"]:
        period = periods[
            register["PayrollPeriodID"]
        ]

        for basis, date_field in bases.items():
            value = period[date_field]

            month = (
                value[:7]
                if value is not None
                else None
            )

            groups[(basis, month)].append(register)

    result = []

    for (basis, month), registers in groups.items():
        result.append({
            "ReportingBasis": basis,
            "ReportingMonth": month,
            **aggregate_registers(registers),
        })

    expected_months = {
        "PERIOD_START": 35,
        "PERIOD_END": 36,
        "SCHEDULED_PAY_DATE": 36,
    }

    for basis, expected in expected_months.items():
        selected = [
            row for row in result
            if row["ReportingBasis"] == basis
        ]

        control(
            f"Monthly group count: {basis}",
            expected,
            len(selected),
        )

        control(
            f"Monthly register completeness: {basis}",
            8197,
            sum(
                row["RegisterCount"]
                for row in selected
            ),
        )

    return result


# ============================================================
# 10. LIABILITY SUMMARY
# ============================================================

def build_liability_summary(tables):
    groups = group_records(
        tables["liability"],
        ("PayrollPeriodID", "LiabilityType"),
    )

    result = []

    for (period, category), rows in groups.items():
        result.append({
            "PayrollPeriodID": period,
            "LiabilityType": category,
            "RemittanceRecordCount": len(rows),
            "RecordedRemittance_S100": sql_sum(
                row["Amount_S100"]
                for row in rows
            ),
        })

    control(
        "Liability remittance completeness",
        231,
        sum(
            row["RemittanceRecordCount"]
            for row in result
        ),
    )

    return result


# ============================================================
# 11. INDEPENDENT LINE ACCOUNTING RECONSTRUCTION
# ============================================================

def reconstruct_line_accounting(tables):
    groups = group_records(
        tables["line"],
        ("PayrollRegisterID",),
    )

    result = []

    for register in tables["register"]:
        register_id = register["PayrollRegisterID"]

        lines = groups.get((register_id,), [])

        earnings = [
            row for row in lines
            if row["LineType"] in EARNINGS_TYPES
        ]

        def category_sum(category):
            return sql_sum(
                row["Amount_S100"]
                for row in lines
                if row["LineType"] == category
            )

        observed = sql_sum(
            row["Amount_S100"]
            for row in earnings
        )

        employee_benefits = category_sum(
            "Benefits Deduction"
        )

        employee_tax = category_sum(
            "Employee Tax Withholding"
        )

        employer_benefits = category_sum(
            "Employer Benefits"
        )

        employer_tax = category_sum(
            "Employer Payroll Tax"
        )

        invalid_amounts = sum(
            row["Amount_S100"] is None
            for row in lines
        )

        invalid_earnings = sum(
            row["Amount_S100"] is None
            for row in earnings
        )

        unknown_categories = sum(
            row["LineType"] not in KNOWN_LINE_TYPES
            for row in lines
        )

        deductions = nullable_add(
            employee_benefits,
            employee_tax,
        )

        gross = register["GrossPay_S100"]
        withholding = register["EmployeeWithholdings_S100"]
        net = register["NetPay_S100"]

        supported_zero = (
            bool(lines)
            and len(earnings) == 0
            and invalid_amounts == 0
            and unknown_categories == 0
            and gross == 0
            and employee_benefits is not None
            and employee_tax is not None
            and employer_benefits is not None
            and employer_tax is not None
            and employer_benefits
                == register["EmployerBenefits_S100"]
            and employer_tax
                == register["EmployerPayrollTax_S100"]
            and deductions is not None
            and deductions == withholding
            and nullable_subtract(gross, withholding)
                is not None
            and nullable_subtract(gross, withholding)
                == net
        )

        if supported_zero:
            analytical_earnings = 0

        elif lines and invalid_earnings == 0:
            analytical_earnings = observed

        else:
            analytical_earnings = None

        result.append({
            "PayrollRegisterID": register_id,
            "PayrollPeriodID":
                register["PayrollPeriodID"],
            "EmployeeTax_S100": employee_tax,
            "LineEmployerTax_S100": employer_tax,
            "EmployeeBenefits_S100": employee_benefits,
            "LineEmployerBenefits_S100":
                employer_benefits,
            "SupportedZeroEarningsFlag":
                int(supported_zero),
            "AnalyticalEarnings_S100":
                analytical_earnings,
        })

    control(
        "Supported zero earnings reconstruction",
        64,
        sum(
            row["SupportedZeroEarningsFlag"]
            for row in result
        ),
    )

    control(
        "Unresolved analytical earnings",
        0,
        sum(
            row["AnalyticalEarnings_S100"] is None
            for row in result
        ),
    )

    return result


# ============================================================
# 12. LIABILITY RECONCILIATION
# ============================================================

def build_liability_reconciliation(
    accounting,
    liability_summary,
):
    groups = group_records(
        accounting,
        ("PayrollPeriodID",),
    )

    remittances = unique_index(
        liability_summary,
        ("PayrollPeriodID", "LiabilityType"),
        "Independent liability summary",
    )

    result = []
    expected_keys = set()

    for (period,), rows in groups.items():
        components = {
            "Employee Tax Withholding": sql_sum(
                row["EmployeeTax_S100"]
                for row in rows
            ),
            "Employer Payroll Tax": sql_sum(
                row["LineEmployerTax_S100"]
                for row in rows
            ),
            "Benefits and Other Deductions": sql_sum(
                nullable_add(
                    row["EmployeeBenefits_S100"],
                    row["LineEmployerBenefits_S100"],
                )
                for row in rows
            ),
        }

        for category, amount in components.items():
            key = (period, category)

            expected_keys.add(key)

            remittance = remittances.get(key, {})

            recorded = remittance.get(
                "RecordedRemittance_S100"
            )

            result.append({
                "PayrollPeriodID": period,
                "LiabilityType": category,
                "ExpectedAmount_S100": amount,
                "RecordedRemittance_S100": recorded,
                "RemittanceRecordCount":
                    remittance.get(
                        "RemittanceRecordCount"
                    ),
                "Difference_S100":
                    nullable_subtract(amount, recorded),
            })

    control(
        "Expected liability keys missing remittance",
        0,
        len(expected_keys - set(remittances)),
    )

    control(
        "Remittance keys missing expected liability",
        0,
        len(set(remittances) - expected_keys),
    )

    control(
        "Liability reconciliation exact positions",
        231,
        sum(
            row["Difference_S100"] == 0
            for row in result
        ),
    )

    return result


# ============================================================
# 13. WORKFORCE RECONCILIATION
# ============================================================

def build_workforce_reconciliation(tables):
    keys = ("EmployeeID", "PayrollPeriodID")

    register_index = unique_index(
        tables["register"],
        keys,
        "Payroll employee-period",
    )

    specifications = {
        "labor": (
            "LaborRecords",
            {
                "RegularHours":
                    "ManufacturingRegularHours",
                "OvertimeHours":
                    "ManufacturingOvertimeHours",
            },
        ),
        "clock": (
            "ClockRecords",
            {
                "RegularHours":
                    "ClockRegularHours",
                "OvertimeHours":
                    "ClockOvertimeHours",
            },
        ),
        "overtime": (
            "OvertimeApprovalRecords",
            {
                "ApprovedHours":
                    "RecordedApprovedHours",
            },
        ),
        "absence": (
            "AbsenceRecords",
            {
                "HoursAbsent":
                    "RecordedAbsenceHours",
            },
        ),
    }

    streams = {}
    union_keys = set(register_index)

    for name, specification in specifications.items():
        count_field, measures = specification

        groups = group_records(
            tables[name],
            keys,
        )

        aggregated = {}

        for key, records in groups.items():
            values = {
                count_field: len(records)
            }

            for source_field, output_field in measures.items():
                values[output_field] = sql_sum(
                    decimal_number(
                        row[source_field]
                    )
                    for row in records
                )

            aggregated[key] = values

        streams[name] = aggregated
        union_keys.update(aggregated)

        control(
            f"Workforce source completeness: {name}",
            len(tables[name]),
            sum(
                row[count_field]
                for row in aggregated.values()
            ),
        )

        DIAGNOSTICS.append({
            "Diagnostic":
                f"{name}: employee-period groups",
            "Observed_Count": len(aggregated),
            "Interpretation":
                "Independent source aggregation",
        })

        DIAGNOSTICS.append({
            "Diagnostic":
                f"{name}: groups without payroll register",
            "Observed_Count":
                len(set(aggregated) - set(register_index)),
            "Interpretation":
                "Coverage difference; not proof of unpaid work",
        })

    result = []

    for employee, period in union_keys:
        key = (employee, period)

        register = register_index.get(key)

        row = {
            "EmployeeID": employee,
            "PayrollPeriodID": period,
            "PayrollRegisterID": (
                register["PayrollRegisterID"]
                if register
                else None
            ),
        }

        for name, specification in specifications.items():
            count_field, measures = specification

            values = streams[name].get(key, {})

            row[count_field] = values.get(count_field)

            for output_field in measures.values():
                row[output_field] = values.get(
                    output_field
                )

        row["PayrollRegisterPresentFlag"] = int(
            register is not None
        )

        result.append(row)

    control(
        "Workforce union employee-period keys",
        8200,
        len(union_keys),
    )

    control(
        "Workforce keys with payroll registers",
        8197,
        sum(
            row["PayrollRegisterPresentFlag"]
            for row in result
        ),
    )

    control(
        "Workforce keys without payroll registers",
        3,
        sum(
            row["PayrollRegisterPresentFlag"] == 0
            for row in result
        ),
    )

    return result


# ============================================================
# 14. COMMISSION OVERLAP DIAGNOSTICS
# ============================================================

def commission_overlap(tables):
    periods = {
        row["PayrollPeriodID"]: row
        for row in tables["period"]
    }

    employee_periods = defaultdict(list)

    for register in tables["register"]:
        employee_periods[
            register["EmployeeID"]
        ].append(
            periods[register["PayrollPeriodID"]]
        )

    def overlaps(period, payment):
        values = (
            period["PeriodStartDate"],
            period["PeriodEndDate"],
            payment["PeriodStartDate"],
            payment["PeriodEndDate"],
        )

        if any(value is None for value in values):
            return False

        return (
            period["PeriodStartDate"]
                <= payment["PeriodEndDate"]
            and period["PeriodEndDate"]
                >= payment["PeriodStartDate"]
        )

    calendar_overlap = 0
    employee_overlap = 0

    for payment in tables["commission"]:
        if any(
            overlaps(period, payment)
            for period in tables["period"]
        ):
            calendar_overlap += 1

        if any(
            overlaps(period, payment)
            for period in employee_periods.get(
                payment["SalesRepEmployeeID"],
                []
            )
        ):
            employee_overlap += 1

    DIAGNOSTICS.extend([
        {
            "Diagnostic":
                "Commission calendar-period overlap",
            "Observed_Count": calendar_overlap,
            "Interpretation":
                "Calendar interval overlap only",
        },
        {
            "Diagnostic":
                "Commission employee-specific overlap",
            "Observed_Count": employee_overlap,
            "Interpretation":
                "Employee and payroll interval overlap",
        },
        {
            "Diagnostic":
                "Commission without employee-specific overlap",
            "Observed_Count":
                len(tables["commission"]) - employee_overlap,
            "Interpretation":
                "No duplicate payment conclusion",
        },
    ])

    control(
        "Employee overlap cannot exceed calendar overlap",
        True,
        employee_overlap <= calendar_overlap,
    )

    return employee_overlap


# ============================================================
# 15. DATA QUALITY VIEW RECONSTRUCTION
# ============================================================

def build_data_quality(
    tables,
    accounting,
    period_summary,
):
    register_index = {
        row["PayrollRegisterID"]: row
        for row in tables["register"]
    }

    employee_index = {
        row["EmployeeID"]: row
        for row in tables["employee"]
    }

    labor_index = {
        row["LaborTimeEntryID"]: row
        for row in tables["labor"]
    }

    payment_registers = {
        row["PayrollRegisterID"]
        for row in tables["payment"]
    }

    labor_disagreements = 0

    for line in tables["line"]:
        labor = labor_index.get(
            line["LaborTimeEntryID"]
        )

        if labor is None:
            continue

        register = register_index[
            line["PayrollRegisterID"]
        ]

        if (
            register["EmployeeID"] is None
            or labor["EmployeeID"] is None
            or register["EmployeeID"]
                != labor["EmployeeID"]
        ):
            labor_disagreements += 1

    center_disagreements = 0
    gross_net_exceptions = 0

    for register in tables["register"]:
        employee = employee_index.get(
            register["EmployeeID"]
        )

        if employee is not None:
            if (
                register["CostCenterID"] is None
                or employee["CostCenterID"] is None
                or register["CostCenterID"]
                    != employee["CostCenterID"]
            ):
                center_disagreements += 1

        calculated = nullable_subtract(
            register["GrossPay_S100"],
            register["EmployeeWithholdings_S100"],
        )

        if (
            calculated is None
            or register["NetPay_S100"] is None
            or calculated != register["NetPay_S100"]
        ):
            gross_net_exceptions += 1

    employee_overlap = commission_overlap(tables)

    diagnostics = {
        "PAYROLL_REGISTER_COUNT":
            len(tables["register"]),

        "PAYROLL_LINE_COUNT":
            len(tables["line"]),

        "SUPPORTED_ZERO_EARNINGS":
            sum(
                row["SupportedZeroEarningsFlag"]
                for row in accounting
            ),

        "MISSING_PAYMENT_RECORD":
            sum(
                row["PayrollRegisterID"]
                    not in payment_registers
                for row in tables["register"]
            ),

        "PERIOD_WITHOUT_REGISTERS":
            sum(
                row["RegisterCount"] == 0
                for row in period_summary
            ),

        "LABOR_EMPLOYEE_DISAGREEMENT":
            labor_disagreements,

        "HISTORICAL_COST_CENTER_DISAGREEMENT":
            center_disagreements,

        "COMMISSION_PAYROLL_PERIOD_OVERLAP":
            employee_overlap,

        "COMMISSION_WITHOUT_PAYROLL_PERIOD_OVERLAP":
            len(tables["commission"]) - employee_overlap,

        "UNRESOLVED_EARNINGS":
            sum(
                row["AnalyticalEarnings_S100"] is None
                for row in accounting
            ),

        "GROSS_NET_RECONCILIATION_EXCEPTION":
            gross_net_exceptions,
    }

    expected = {
        "PAYROLL_REGISTER_COUNT": 8197,
        "PAYROLL_LINE_COUNT": 127572,
        "SUPPORTED_ZERO_EARNINGS": 64,
        "MISSING_PAYMENT_RECORD": 3,
        "PERIOD_WITHOUT_REGISTERS": 2,
        "LABOR_EMPLOYEE_DISAGREEMENT": 6,
        "HISTORICAL_COST_CENTER_DISAGREEMENT": 3,
        "UNRESOLVED_EARNINGS": 0,
        "GROSS_NET_RECONCILIATION_EXCEPTION": 0,
    }

    for name, count in expected.items():
        control(
            f"Independent diagnostic: {name}",
            count,
            diagnostics[name],
        )

    return [
        {
            "Diagnostic": name,
            "ObservedCount": count,
        }
        for name, count in diagnostics.items()
    ]


# ============================================================
# 16. INDEPENDENT CELL COMPARISON
# ============================================================

def compare_view(connection, name, expected_rows):
    expected_count, expected_columns, keys = TARGETS[name]

    cursor = connection.execute(
        f'SELECT * FROM "{name}"'
    )

    columns = [
        item[0] for item in cursor.description
    ]

    actual_rows = [
        dict(row) for row in cursor.fetchall()
    ]

    control(
        f"{name}: expected row count",
        expected_count,
        len(expected_rows),
    )

    control(
        f"{name}: actual row count",
        expected_count,
        len(actual_rows),
    )

    control(
        f"{name}: column count",
        expected_columns,
        len(columns),
    )

    for row in expected_rows:
        if set(row) != set(columns):
            raise RuntimeError(
                f"Independent schema mismatch: {name}"
            )

    control(
        f"{name}: independent schema",
        set(columns),
        set(expected_rows[0]),
    )

    expected_index = unique_index(
        expected_rows,
        keys,
        name + " expected",
    )

    actual_index = unique_index(
        actual_rows,
        keys,
        name + " actual",
    )

    control(
        f"{name}: missing actual keys",
        0,
        len(set(expected_index) - set(actual_index)),
    )

    control(
        f"{name}: unexpected actual keys",
        0,
        len(set(actual_index) - set(expected_index)),
    )

    view_differences = 0

    for column in columns:
        comparisons = 0
        differences = 0
        expected_nulls = 0
        actual_nulls = 0

        for key, expected_row in expected_index.items():
            expected = expected_row[column]
            actual = actual_index[key][column]

            comparisons += 1
            expected_nulls += int(expected is None)
            actual_nulls += int(actual is None)

            if not equal_value(expected, actual):
                differences += 1

        COMPARISONS.append({
            "View": name,
            "Column": column,
            "Comparisons": comparisons,
            "Matches": comparisons - differences,
            "Differences": differences,
            "Expected_NULLs": expected_nulls,
            "Actual_NULLs": actual_nulls,
        })

        view_differences += differences

        control(
            f"{name}.{column}: comparisons",
            expected_count,
            comparisons,
        )

        control(
            f"{name}.{column}: NULL preservation",
            expected_nulls,
            actual_nulls,
            fatal=False,
        )

        control(
            f"{name}.{column}: cell differences",
            0,
            differences,
            fatal=False,
        )

    INVENTORY.append({
        "View": name,
        "Rows": len(actual_rows),
        "Columns": len(columns),
        "Cells": len(actual_rows) * len(columns),
        "Differences": view_differences,
        "Grain": " | ".join(keys),
    })

    log(
        f"{name}: {len(actual_rows):,} rows; "
        f"{len(columns)} columns; "
        f"{view_differences} differences"
    )


# ============================================================
# 17. CROSS-AGGREGATION BENCHMARKS
# ============================================================

def validate_benchmarks(tables, results):
    baseline = aggregate_registers(
        tables["register"]
    )

    measures = (
        "RegisterCount",
        *(
            field + "_S100"
            for field in MONEY_FIELDS
        ),
        "DerivedEmployerCost_S100",
    )

    selections = {
        "PERIOD": results[
            "vw_payroll_period_summary"
        ],
        "COST_CENTER": results[
            "vw_payroll_cost_center_summary"
        ],
    }

    monthly = results[
        "vw_payroll_monthly_summary"
    ]

    for basis in (
        "PERIOD_START",
        "PERIOD_END",
        "SCHEDULED_PAY_DATE",
    ):
        selections[basis] = [
            row for row in monthly
            if row["ReportingBasis"] == basis
        ]

    for basis, records in selections.items():
        for measure in measures:
            expected = baseline[measure]

            actual = sql_sum(
                row[measure]
                for row in records
            )

            passed = control(
                f"Cross-aggregation: {basis}.{measure}",
                expected,
                actual,
                fatal=False,
            )

            BENCHMARKS.append({
                "Reporting_Basis": basis,
                "Measure": measure,
                "Expected": expected,
                "Actual": actual,
                "Status":
                    "PASS" if passed else "FAIL",
            })

    control(
        "Cross-aggregation benchmark count",
        35,
        len(BENCHMARKS),
    )

    # Distinct employee counts are deliberately not
    # summed across periods, months or cost centers.

    DIAGNOSTICS.append({
        "Diagnostic":
            "Distinct employee aggregation policy",
        "Observed_Count": 0,
        "Interpretation":
            "Distinct counts are non-additive",
    })


# ============================================================
# 18. CUMULATIVE INDEPENDENT COVERAGE
# ============================================================

def assess_coverage(previous_coverage, pending):
    current = {
        (row["View"], row["Column"]): row
        for row in COMPARISONS
    }

    control(
        "Supplementary comparison registry",
        pending,
        set(current),
    )

    control(
        "Supplementary views",
        8,
        len(INVENTORY),
    )

    control(
        "Supplementary rows",
        10168,
        sum(
            row["Rows"]
            for row in INVENTORY
        ),
    )

    control(
        "Supplementary columns",
        67,
        len(COMPARISONS),
    )

    control(
        "Supplementary cell comparisons",
        131012,
        sum(
            row["Comparisons"]
            for row in COMPARISONS
        ),
    )

    control(
        "Supplementary cell differences",
        0,
        sum(
            row["Differences"]
            for row in COMPARISONS
        ),
    )

    for row in previous_coverage:
        key = (row["View"], row["Column"])

        historical = (
            row["Independently_Validated"] == "True"
        )

        supplementary = (
            key in current
            and current[key]["Differences"] == 0
            and current[key]["Comparisons"]
                == int(row["Rows"])
        )

        validated = historical or supplementary

        COVERAGE.append({
            "View": row["View"],
            "Column": row["Column"],
            "Rows": int(row["Rows"]),
            "Independently_Validated": validated,
            "Validation_Stage": (
                "45C1" if historical
                else "45C2" if supplementary
                else "PENDING"
            ),
        })

    validated = [
        row for row in COVERAGE
        if row["Independently_Validated"]
    ]

    control(
        "Cumulative validated columns",
        278,
        len(validated),
    )

    control(
        "Cumulative validated views",
        26,
        len({
            row["View"]
            for row in validated
        }),
    )

    control(
        "Cumulative validated cells",
        5237139,
        sum(
            row["Rows"]
            for row in validated
        ),
    )


# ============================================================
# 19. GOVERNANCE AND DESIGN REVIEW
# ============================================================

def register_governance():
    rules = {
        "Currency confirmed": False,
        "Monetary unit confirmed": False,
        "Full monetary precision certified": False,
        "Final aggregation certified": False,
        "Payroll rounding policy approved": False,
        "Overtime policy approved": False,
        "Actual payment amount certified": False,
        "Payroll to finance reconciled": False,
        "Commission payroll overlap resolved": False,
        "Historical payroll completeness confirmed": False,
        "Monthly accounting basis approved": False,
        "Statutory payroll compliance certified": False,
        "Operating system permissions verified": False,
        "Business approval completed": False,
        "Public release approved": False,
        "Production promotion authorized": False,
        "SQL design review pending": True,
        "Commission source-line exception review pending": True,
        "Hours-rate missing amount review pending": True,
        "Aggregate NULL completeness review pending": True,
        "Monthly reporting bases kept separate": True,
        "Workforce hours streams kept separate": True,
        "Liability bidirectional coverage assessed": True,
    }

    for rule, value in rules.items():
        GOVERNANCE.append({
            "Governance_Rule": rule,
            "Status": value,
        })


# ============================================================
# 20. FINAL PRESERVATION VERIFICATION
# ============================================================

def verify_preservation():
    for name, path in DATABASES.items():
        before = BEFORE.get(name)

        after = (
            sha256(path)
            if path.is_file()
            else None
        )

        unchanged = (
            before is not None
            and before == after
        )

        PRESERVATION.append({
            "Database": name,
            "Before_SHA256": before,
            "After_SHA256": after,
            "Unchanged": unchanged,
        })

        control(
            f"Final database preservation: {name}",
            True,
            unchanged,
            fatal=False,
        )

    for path, before in EVIDENCE_BEFORE.items():
        after = (
            sha256(path)
            if path.is_file()
            else None
        )

        control(
            f"Final evidence preservation: {path.name}",
            before,
            after,
            fatal=False,
        )


# ============================================================
# 21. EXECUTION CONTROLLER
# ============================================================

def main():
    started = time.perf_counter()

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False
    )

    source = None
    payroll = None
    error = None

    print("=" * 78)
    print("PAYROLL INDEPENDENT AGGREGATION VALIDATION")
    print("=" * 78)
    print(f"Run ID: {RUN_ID}")
    print("Version: 1.0")
    print("Database access: READ ONLY")
    print("Production promotion: PROHIBITED")
    print("=" * 78)

    try:
        log("[1/10] Authenticating Script 45C1 evidence")

        previous, previous_coverage, pending = (
            verify_history()
        )

        log("[2/10] Protecting eight database fingerprints")

        protect_databases()

        source = open_readonly(PRODUCTION)
        payroll = open_readonly(PAYROLL)

        log("[3/10] Loading independent source tables")

        tables = load_sources(source)

        log("[4/10] Reconstructing payroll summaries")

        results = {}

        results["vw_payroll_line_type_summary"] = (
            build_line_type_summary(tables)
        )

        results["vw_payroll_period_summary"] = (
            build_period_summary(tables)
        )

        results["vw_payroll_cost_center_summary"] = (
            build_cost_center_summary(tables)
        )

        results["vw_payroll_monthly_summary"] = (
            build_monthly_summary(tables)
        )

        log("[5/10] Reconstructing liability balances")

        accounting = reconstruct_line_accounting(tables)

        liability_summary = build_liability_summary(
            tables
        )

        results["vw_payroll_liability_summary"] = (
            liability_summary
        )

        results["vw_payroll_liability_reconciliation"] = (
            build_liability_reconciliation(
                accounting,
                liability_summary,
            )
        )

        log("[6/10] Reconstructing workforce and diagnostics")

        results["vw_payroll_workforce_reconciliation"] = (
            build_workforce_reconciliation(tables)
        )

        results["vw_payroll_data_quality"] = (
            build_data_quality(
                tables,
                accounting,
                results["vw_payroll_period_summary"],
            )
        )

        control(
            "Independent reconstruction registry",
            set(TARGETS),
            set(results),
        )

        log("[7/10] Comparing all supplementary cells")

        for name in TARGETS:
            compare_view(
                payroll,
                name,
                results[name],
            )

        log("[8/10] Validating cross-aggregation benchmarks")

        validate_benchmarks(
            tables,
            results,
        )

        log("[9/10] Assessing cumulative coverage")

        assess_coverage(
            previous_coverage,
            pending,
        )

        register_governance()

        control(
            "All validation controls passed",
            0,
            sum(
                row["Status"] != "PASS"
                for row in CONTROLS
            ),
        )

    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"

        log(f"EXECUTION ERROR: {error}")

    finally:
        if source is not None:
            source.close()

        if payroll is not None:
            payroll.close()

        log("Verifying final database and evidence fingerprints")

        try:
            verify_preservation()

        except Exception as exc:
            preservation_error = (
                f"{type(exc).__name__}: {exc}"
            )

            if error is None:
                error = preservation_error

            log(
                "PRESERVATION ERROR: "
                + preservation_error
            )

    log("[10/10] Writing validation evidence")

    supplementary_cells = sum(
        row["Comparisons"]
        for row in COMPARISONS
    )

    supplementary_differences = sum(
        row["Differences"]
        for row in COMPARISONS
    )

    expected_nulls = sum(
        row["Expected_NULLs"]
        for row in COMPARISONS
    )

    actual_nulls = sum(
        row["Actual_NULLs"]
        for row in COMPARISONS
    )

    validated_columns = sum(
        row["Independently_Validated"]
        for row in COVERAGE
    )

    validated_views = len({
        row["View"]
        for row in COVERAGE
        if row["Independently_Validated"]
    })

    preserved = (
        len(PRESERVATION) == 8
        and all(
            row["Unchanged"]
            for row in PRESERVATION
        )
    )

    failed_controls = sum(
        row["Status"] != "PASS"
        for row in CONTROLS
    )

    passed_controls = sum(
        row["Status"] == "PASS"
        for row in CONTROLS
    )

    full_coverage = (
        validated_columns == 278
        and validated_views == 26
    )

    passed = (
        error is None
        and failed_controls == 0
        and len(EVIDENCE) == 10
        and preserved
        and full_coverage
        and supplementary_cells == 131012
        and supplementary_differences == 0
        and expected_nulls == actual_nulls
    )

    reports = {
        "961_payroll_aggregation_evidence.csv":
            EVIDENCE,

        "962_payroll_aggregation_inventory.csv":
            INVENTORY,

        "963_payroll_aggregation_comparisons.csv":
            COMPARISONS,

        "964_payroll_cumulative_column_coverage.csv":
            COVERAGE,

        "965_payroll_aggregation_benchmarks.csv":
            BENCHMARKS,

        "966_payroll_aggregation_diagnostics.csv":
            DIAGNOSTICS,

        "967_payroll_aggregation_governance.csv":
            GOVERNANCE,

        "968_payroll_aggregation_preservation.csv":
            PRESERVATION,

        "969_payroll_aggregation_controls.csv":
            CONTROLS,

        "970_payroll_aggregation_events.csv":
            EVENTS,
    }

    report_hashes = {}

    for filename, records in reports.items():
        path = ARCHIVE / filename

        write_csv(path, records)

        report_hashes[filename] = sha256(path)

    reports_verified = all(
        sha256(ARCHIVE / filename) == expected
        for filename, expected in report_hashes.items()
    )

    passed = passed and reports_verified

    summary = {
        "Run_ID": RUN_ID,
        "Script": "45C2",
        "Script_Version": "1.0",

        "Previous_Run_ID": PREVIOUS_RUN,
        "Previous_Summary_SHA256": PREVIOUS_SHA256,

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Controls_Assessed": len(CONTROLS),
        "Controls_Passed": passed_controls,
        "Controls_Failed": failed_controls,

        "Previous_Independent_Views": 18,
        "Supplementary_Views": len(INVENTORY),
        "Combined_Independent_Views": validated_views,

        "Previous_Independent_Columns": 211,
        "Supplementary_Columns": len(COMPARISONS),
        "Combined_Independent_Columns": validated_columns,
        "Total_Payroll_Columns": 278,

        "Supplementary_Rows": sum(
            row["Rows"]
            for row in INVENTORY
        ),

        "Previous_Independent_Cell_Comparisons":
            5106127,

        "Supplementary_Cell_Comparisons":
            supplementary_cells,

        "Combined_Independent_Cell_Comparisons":
            5106127 + supplementary_cells,

        "Supplementary_Cell_Differences":
            supplementary_differences,

        "Supplementary_Expected_NULLs":
            expected_nulls,

        "Supplementary_Actual_NULLs":
            actual_nulls,

        "Aggregation_Benchmarks_Assessed":
            len(BENCHMARKS),

        "Aggregation_Benchmarks_Passed":
            sum(
                row["Status"] == "PASS"
                for row in BENCHMARKS
            ),

        "Full_Independent_Column_Coverage":
            full_coverage,

        "Absolute_Floating_Tolerance": ABS_TOL,
        "Relative_Floating_Tolerance": REL_TOL,

        "All_Protected_Databases_Unchanged":
            preserved,

        "Source_Data_Modifications": 0,
        "SQL_Definition_Modifications": 0,
        "New_Foreign_Keys_Created": 0,

        "Employee_Compensation_Records_Exported": 0,
        "Employee_Personal_Records_Exported": 0,

        "Currency_Confirmed": False,
        "Monetary_Unit_Confirmed": False,
        "Full_Monetary_Precision_Certified": False,
        "Final_Aggregation_Certified": False,
        "Payroll_Rounding_Policy_Approved": False,
        "Overtime_Policy_Approved": False,
        "Actual_Payment_Amount_Certified": False,
        "Payroll_To_Finance_Reconciled": False,
        "Commission_Payroll_Overlap_Resolved": False,
        "Historical_Payroll_Completeness_Confirmed": False,
        "Monthly_Accounting_Basis_Approved": False,
        "Statutory_Payroll_Compliance_Certified": False,
        "Operating_System_Permissions_Verified": False,

        "SQL_Design_Review_Pending": True,
        "Business_KPIs_Certified": 0,
        "Business_Approval_Completed": False,
        "Public_Release_Approved": False,

        "Supporting_Reports_Verified":
            reports_verified,

        "Independent_Aggregation_Validation_Passed":
            passed,

        "Ready_For_SQL_Design_Review": passed,

        "Ready_For_Script_45D": False,
        "Ready_For_Production_Promotion": False,
        "Production_Database_Promoted": False,

        "Execution_Error": error,

        "Execution_Time_Seconds": round(
            time.perf_counter() - started,
            2,
        ),

        "Run_Archive": str(ARCHIVE),

        "Report_SHA256": report_hashes,
    }

    summary_path = (
        ARCHIVE
        / "971_payroll_independent_aggregation_summary.json"
    )

    summary_path.write_text(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    summary_hash = sha256(summary_path)

    print("\n" + "=" * 78)
    print("PAYROLL INDEPENDENT AGGREGATION VALIDATION COMPLETION")
    print("=" * 78)

    for key, value in summary.items():
        if key == "Report_SHA256":
            continue

        print(
            f"{key.replace('_', ' ')}: {value}"
        )

    print(f"\nSummary SHA256: {summary_hash}")

    print("=" * 78)
    print("FINAL SUMMARY JSON")
    print(json.dumps(summary, indent=2))
    print("=" * 78)

    if passed:
        print("INDEPENDENT AGGREGATION VALIDATION PASSED.")
        print("FULL INDEPENDENT COLUMN COVERAGE ACHIEVED.")
        print("READY FOR CONTROLLED SQL DESIGN REVIEW.")
        print("PRODUCTION PROMOTION NOT AUTHORIZED.")
    else:
        print("INDEPENDENT AGGREGATION VALIDATION REQUIRES REVIEW.")
        print("DO NOT PROCEED TO PRODUCTION PROMOTION.")

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
