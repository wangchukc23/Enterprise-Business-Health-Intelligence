
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
Script 45C1: Independent Payroll Source Validation
Version: 1.0

Read-only validation.
No production promotion.
No employee compensation exports.
"""

from pathlib import Path
from datetime import datetime, date
from decimal import Decimal, getcontext
from collections import Counter, defaultdict
import sqlite3
import hashlib
import json
import csv
import math
import time
import sys

getcontext().prec = 80

# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DB = ROOT / "04_SQL" / "Database"
DEV = DB / "Development"
BACKUPS = DB / "Backups"

PRODUCTION = DB / "enterprise_business_health.db"

PAYROLL = DEV / "enterprise_business_health_payroll_dev.db"

PREVIOUS_RUN = "20261213_052601_926870"

PREVIOUS_SHA256 = (
    "8A418BED0D0C48C81B27137496B6C44D"
    "34B4939549ACF3A70B4D7CDA5739A8A5"
)

PREVIOUS_ARCHIVE = (
    BACKUPS
    / "Payroll_SQL_Development_Runs"
    / PREVIOUS_RUN
)

PREVIOUS_SUMMARY = (
    PREVIOUS_ARCHIVE
    / "950_payroll_sql_development_summary.json"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    BACKUPS
    / "Payroll_Independent_Source_Validation_Runs"
    / RUN_ID
)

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

ABS_TOL = 1e-6
REL_TOL = 1e-12

START = time.perf_counter()

CONTROLS = []
EVENTS = []
EVIDENCE = []
PRESERVATION = []
INVENTORY = []
COMPARISONS = []
DIAGNOSTICS = []
GOVERNANCE = []
REPORT_HASHES = {}

BEFORE_HASHES = {}
EVIDENCE_HASHES = {}
COVERAGE = defaultdict(set)

ERROR = None

# ============================================================
# 2. UTILITIES
# ============================================================

def log(message):

    stamp = datetime.now().strftime("%H:%M:%S")

    print(f"[{stamp}] {message}", flush=True)

    EVENTS.append({
        "Timestamp": stamp,
        "Event": message,
    })


def check(name, passed, expected=None, actual=None):

    CONTROLS.append({
        "Control_ID": len(CONTROLS) + 1,
        "Control": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL",
    })

    if not passed:
        raise RuntimeError(f"Control failed: {name}")


def equal(name, actual, expected):

    check(name, actual == expected, expected, actual)


def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as handle:

        for block in iter(
            lambda: handle.read(1024 * 1024),
            b"",
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def qi(name):

    return '"' + name.replace('"', '""') + '"'


def scalar(connection, sql):

    return connection.execute(sql).fetchone()[0]


def readonly(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True,
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA query_only = ON")

    return connection


def no_sidecars(path):

    return all(
        not Path(str(path) + suffix).exists()
        for suffix in ("-wal", "-shm", "-journal")
    )


def records(connection, table):

    return [
        dict(row)
        for row in connection.execute(
            f"SELECT * FROM {qi(table)}"
        )
    ]


def index(rows, *keys):

    result = {}

    for row in rows:

        key = tuple(row[k] for k in keys)

        if any(value is None for value in key):
            raise RuntimeError("NULL source grain")

        if key in result:
            raise RuntimeError("Duplicate source grain")

        result[key] = row

    return result


def groups(rows, *keys):

    result = defaultdict(list)

    for row in rows:

        key = tuple(row[k] for k in keys)

        result[key].append(row)

    return result


def scaled(value, scale=100):

    if value is None:
        return None

    number = Decimal(str(value))

    integer = number * Decimal(scale)

    if not number.is_finite():
        raise ValueError("Non-finite numerical value")

    if integer != integer.to_integral_value():
        raise ValueError("Inexact integer conversion")

    if abs(integer) > 9223372036854775807:
        raise OverflowError("SQLite integer bound exceeded")

    return int(integer)


def real(value):

    if value is None:
        return None

    number = float(Decimal(str(value)))

    if not math.isfinite(number):
        raise ValueError("Non-finite numerical value")

    return number


def sql_sum(values):

    valid = [v for v in values if v is not None]

    return sum(valid) if valid else None


def add(*values):

    if any(v is None for v in values):
        return None

    return sum(values)


def subtract(first, *others):

    if first is None or any(v is None for v in others):
        return None

    return first - sum(others)


def month(value):

    return value[:7] if value is not None else None


def flag(value):

    return int(bool(value))


def reference_flag(value):

    return int(
        value is not None
        and str(value).strip(" ") != ""
    )


def values_equal(expected, actual):

    if expected is None or actual is None:

        return expected is None and actual is None

    if isinstance(expected, float):

        if not isinstance(actual, (float, int)):
            return False

        return math.isclose(
            expected,
            actual,
            abs_tol=ABS_TOL,
            rel_tol=REL_TOL,
        )

    if isinstance(expected, int):

        return (
            isinstance(actual, int)
            and expected == actual
        )

    return expected == actual


def write_csv(name, rows):

    path = ARCHIVE / name

    fields = list(rows[0]) if rows else ["Status"]

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=fields,
        )

        writer.writeheader()
        writer.writerows(rows)

    REPORT_HASHES[name] = sha256(path)


# ============================================================
# 3. HISTORICAL EVIDENCE VERIFICATION
# ============================================================

def verify_evidence():

    log("[1/10] Verifying Script 45B evidence")

    equal(
        "Previous summary SHA256",
        sha256(PREVIOUS_SUMMARY),
        PREVIOUS_SHA256,
    )

    summary = json.loads(
        PREVIOUS_SUMMARY.read_text(
            encoding="utf-8-sig"
        )
    )

    required = {
        "Run_ID": PREVIOUS_RUN,
        "Script": "45B",
        "Controls_Assessed": 713,
        "Controls_Passed": 713,
        "Controls_Failed": 0,
        "Payroll_Views_Validated": 26,
        "Payroll_Grains_Validated": 26,
        "Payroll_Analytical_Rows": 471887,
        "Payroll_Analytical_Columns": 278,
        "Payroll_Analytical_Cells": 5237139,
        "Development_Transaction_Committed": True,
        "Development_Database_Published": True,
        "All_Protected_Databases_Unchanged": True,
        "Production_Database_Promoted": False,
        "Payroll_SQL_Development_Passed": True,
        "Ready_For_Script_45C1": True,
        "Execution_Error": None,
    }

    for key, expected in required.items():

        equal(
            f"Historical summary: {key}",
            summary.get(key),
            expected,
        )

    EVIDENCE_HASHES[PREVIOUS_SUMMARY] = PREVIOUS_SHA256

    manifest = summary["Report_SHA256"]

    equal("Historical report count", len(manifest), 9)

    equal(
        "Historical report numbering",
        sorted(int(n.split("_")[0]) for n in manifest),
        list(range(941, 950)),
    )

    for name, expected in manifest.items():

        equal("Safe report filename", Path(name).name, name)

        path = PREVIOUS_ARCHIVE / name

        actual = sha256(path)

        equal(f"Historical report: {name}", actual, expected)

        EVIDENCE_HASHES[path] = actual

    for path, digest in EVIDENCE_HASHES.items():

        EVIDENCE.append({
            "File": path.name,
            "SHA256": digest,
            "Verified": True,
        })

    equal("Historical evidence files", len(EVIDENCE), 10)

    return summary


# ============================================================
# 4. DATABASE PRESERVATION
# ============================================================

def verify_databases(summary):

    log("[2/10] Verifying eight protected databases")

    path = (
        PREVIOUS_ARCHIVE
        / "946_payroll_development_preservation.csv"
    )

    with path.open(
        encoding="utf-8-sig",
        newline="",
    ) as handle:

        expected = {
            row["Database"]: row["After_SHA256"]
            for row in csv.DictReader(handle)
        }

    expected["Payroll Development"] = (
        summary["Development_Database_SHA256"]
    )

    equal(
        "Protected database registry",
        set(expected),
        set(DATABASES),
    )

    for label, path in DATABASES.items():

        check(f"{label}: exists", path.is_file())

        check(f"{label}: no sidecars", no_sidecars(path))

        digest = sha256(path)

        equal(f"{label}: SHA256", digest, expected[label])

        BEFORE_HASHES[label] = digest


def verify_preservation():

    log("Verifying final database and evidence fingerprints")

    for label, path in DATABASES.items():

        before = BEFORE_HASHES.get(label)

        after = sha256(path)

        unchanged = before == after

        PRESERVATION.append({
            "Database": label,
            "Before_SHA256": before,
            "After_SHA256": after,
            "Unchanged": unchanged,
        })

        equal(f"{label}: preserved", after, before)

        check(
            f"{label}: final sidecar check",
            no_sidecars(path),
        )

    for path, digest in EVIDENCE_HASHES.items():

        equal(
            f"Preserved evidence: {path.name}",
            sha256(path),
            digest,
        )


# ============================================================
# 5. STRUCTURAL VALIDATION
# ============================================================

def validate_structure(source, development):

    log("[3/10] Validating database structure and all view grains")

    for label, connection, views in (
        ("Production", source, 122),
        ("Payroll Development", development, 148),
    ):

        equal(
            f"{label}: integrity",
            scalar(connection, "PRAGMA integrity_check"),
            "ok",
        )

        equal(
            f"{label}: foreign key violations",
            len(connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()),
            0,
        )

        equal(
            f"{label}: table count",
            scalar(connection, """
                SELECT COUNT(*)
                FROM sqlite_master
                WHERE type = 'table'
                  AND name NOT LIKE 'sqlite_%'
            """),
            85,
        )

        equal(
            f"{label}: view count",
            scalar(connection, """
                SELECT COUNT(*)
                FROM sqlite_master
                WHERE type = 'view'
            """),
            views,
        )

    source_schema = {
        (r["type"], r["name"]): r["sql"]
        for r in source.execute("""
            SELECT type, name, sql
            FROM sqlite_master
            WHERE name NOT LIKE 'sqlite_%'
        """)
    }

    dev_schema = {
        (r["type"], r["name"]): r["sql"]
        for r in development.execute("""
            SELECT type, name, sql
            FROM sqlite_master
            WHERE name NOT LIKE 'sqlite_%'
        """)
    }

    for key, definition in source_schema.items():

        equal(
            f"Existing schema preserved: {key[1]}",
            dev_schema.get(key),
            definition,
        )

    inventory_path = (
        PREVIOUS_ARCHIVE
        / "943_payroll_development_view_inventory.csv"
    )

    grain_path = (
        PREVIOUS_ARCHIVE
        / "944_payroll_development_grains.csv"
    )

    with inventory_path.open(
        encoding="utf-8-sig",
        newline="",
    ) as handle:

        historical = list(csv.DictReader(handle))

    with grain_path.open(
        encoding="utf-8-sig",
        newline="",
    ) as handle:

        grains = {
            r["View"]: r["Grain"].split("|")
            for r in csv.DictReader(handle)
        }

    equal("Historical view inventory", len(historical), 26)

    equal(
        "New development objects",
        set(dev_schema) - set(source_schema),
        {("view", row["View"]) for row in historical},
    )

    for row in historical:

        name = row["View"]

        quoted = qi(name)

        count = scalar(
            development,
            f"SELECT COUNT(*) FROM {quoted}",
        )

        columns = [
            r["name"]
            for r in development.execute(
                f"PRAGMA table_info({quoted})"
            )
        ]

        keys = grains[name]

        null_condition = " OR ".join(
            f"{qi(k)} IS NULL" for k in keys
        )

        grouped = ", ".join(qi(k) for k in keys)

        nulls = scalar(development, f"""
            SELECT COUNT(*)
            FROM {quoted}
            WHERE {null_condition}
        """)

        duplicates = scalar(development, f"""
            SELECT COUNT(*)
            FROM (
                SELECT {grouped}
                FROM {quoted}
                GROUP BY {grouped}
                HAVING COUNT(*) > 1
            )
        """)

        equal(f"{name}: row count", count, int(row["Rows"]))

        equal(
            f"{name}: column count",
            len(columns),
            int(row["Columns"]),
        )

        equal(f"{name}: NULL grain keys", nulls, 0)

        equal(f"{name}: duplicate grains", duplicates, 0)

        INVENTORY.append({
            "View": name,
            "Rows": count,
            "Columns": len(columns),
            "Cells": count * len(columns),
            "Grain": "|".join(keys),
            "Null_Grain_Keys": nulls,
            "Duplicate_Grains": duplicates,
        })

    equal(
        "Total payroll analytical rows",
        sum(r["Rows"] for r in INVENTORY),
        471887,
    )

    equal(
        "Total payroll analytical columns",
        sum(r["Columns"] for r in INVENTORY),
        278,
    )

    equal(
        "Total payroll analytical cells",
        sum(r["Cells"] for r in INVENTORY),
        5237139,
    )


# ============================================================
# 6. INDEPENDENT COMPARISON ENGINE
# ============================================================

def compare_view(
    connection,
    suffix,
    expected_rows,
    grain,
):

    name = "vw_payroll_" + suffix

    expected = index(expected_rows, *grain)

    counts = defaultdict(Counter)

    observed = set()

    cursor = connection.execute(
        f"SELECT * FROM {qi(name)}"
    )

    actual_columns = {
        item[0] for item in cursor.description
    }

    expected_columns = (
        set(expected_rows[0])
        if expected_rows else set()
    )

    check(
        f"{name}: expected columns available",
        expected_columns <= actual_columns,
    )

    for actual in cursor:

        key = tuple(actual[k] for k in grain)

        if key in observed:
            raise RuntimeError(f"{name}: duplicate key")

        observed.add(key)

        if key not in expected:
            continue

        target = expected[key]

        for column, expected_value in target.items():

            actual_value = actual[column]

            result = counts[column]

            result["Comparisons"] += 1

            if expected_value is None:
                result["Expected_NULLs"] += 1

            if actual_value is None:
                result["Actual_NULLs"] += 1

            if values_equal(expected_value, actual_value):
                result["Matches"] += 1
            else:
                result["Differences"] += 1

    equal(
        f"{name}: missing expected keys",
        len(set(expected) - observed),
        0,
    )

    equal(
        f"{name}: unexpected keys",
        len(observed - set(expected)),
        0,
    )

    for column, result in counts.items():

        COMPARISONS.append({
            "View": name,
            "Column": column,
            "Comparisons": result["Comparisons"],
            "Matches": result["Matches"],
            "Differences": result["Differences"],
            "Expected_NULLs": result["Expected_NULLs"],
            "Actual_NULLs": result["Actual_NULLs"],
        })

    for column, result in counts.items():

        equal(
            f"{name}.{column}: differences",
            result["Differences"],
            0,
        )

        equal(
            f"{name}.{column}: comparison coverage",
            result["Comparisons"],
            len(expected),
        )

        equal(
            f"{name}.{column}: NULL preservation",
            result["Actual_NULLs"],
            result["Expected_NULLs"],
        )

        COVERAGE[name].add(column)

    log(
        f"{name}: {len(expected):,} rows; "
        f"{len(expected_columns)} columns independently validated"
    )


# ============================================================
# 7. SOURCE DATA RECONSTRUCTION
# ============================================================

def reconstruct(source, development):

    log("[4/10] Reconstructing source records in Python")

    periods = records(source, "PayrollPeriod")
    registers = records(source, "PayrollRegister")
    lines = records(source, "PayrollRegisterLine")
    payments = records(source, "PayrollPayment")
    remittances = records(source, "PayrollLiabilityRemittance")
    employees = records(source, "Employee")
    labor = records(source, "LaborTimeEntry")

    period_index = index(periods, "PayrollPeriodID")
    employee_index = index(employees, "EmployeeID")
    labor_index = index(labor, "LaborTimeEntryID")

    equal("Source payroll periods", len(periods), 79)
    equal("Source payroll registers", len(registers), 8197)
    equal("Source payroll lines", len(lines), 127572)
    equal("Source payroll payments", len(payments), 8194)
    equal("Source liability records", len(remittances), 231)

    # --------------------------------------------------------
    # VIEW 01: PERIOD
    # --------------------------------------------------------

    expected_periods = []

    for p in periods:

        start = date.fromisoformat(p["PeriodStartDate"])
        end = date.fromisoformat(p["PeriodEndDate"])

        expected_periods.append({
            "PayrollPeriodID": p["PayrollPeriodID"],
            "PeriodNumber": p["PeriodNumber"],
            "PeriodStartDate": p["PeriodStartDate"],
            "PeriodEndDate": p["PeriodEndDate"],
            "ScheduledPayDate": p["PayDate"],
            "FiscalYear": p["FiscalYear"],
            "FiscalPeriod": p["FiscalPeriod"],
            "PeriodStatus": p["Status"],
            "StartMonth": month(p["PeriodStartDate"]),
            "EndMonth": month(p["PeriodEndDate"]),
            "ScheduledPayMonth": month(p["PayDate"]),
            "CalendarDays": (end - start).days + 1,
            "CrossMonthFlag": flag(
                month(p["PeriodStartDate"])
                != month(p["PeriodEndDate"])
            ),
        })

    compare_view(
        development,
        "period",
        expected_periods,
        ["PayrollPeriodID"],
    )

    # --------------------------------------------------------
    # VIEW 02: REGISTER
    # --------------------------------------------------------

    expected_registers = []

    amount_fields = (
        "GrossPay",
        "EmployeeWithholdings",
        "EmployerPayrollTax",
        "EmployerBenefits",
        "NetPay",
    )

    for r in registers:

        p = period_index[(r["PayrollPeriodID"],)]

        row = {
            "PayrollRegisterID": r["PayrollRegisterID"],
            "PayrollPeriodID": r["PayrollPeriodID"],
            "EmployeeID": r["EmployeeID"],
            "HistoricalCostCenterID": r["CostCenterID"],
            "RegisterStatus": r["Status"],
            "PeriodStartDate": p["PeriodStartDate"],
            "PeriodEndDate": p["PeriodEndDate"],
            "ScheduledPayDate": p["PayDate"],
            "StartMonth": month(p["PeriodStartDate"]),
            "EndMonth": month(p["PeriodEndDate"]),
            "ScheduledPayMonth": month(p["PayDate"]),
        }

        for field in amount_fields:

            row[field + "_S100"] = scaled(r[field])

        expected_registers.append(row)

    compare_view(
        development,
        "register",
        expected_registers,
        ["PayrollRegisterID"],
    )

    register_index = index(
        expected_registers,
        "PayrollRegisterID",
    )

    # --------------------------------------------------------
    # VIEW 03: REGISTER LINE
    # --------------------------------------------------------

    expected_lines = []

    for line in lines:

        r = register_index[(line["PayrollRegisterID"],)]

        expected_lines.append({
            "PayrollRegisterLineID":
                line["PayrollRegisterLineID"],
            "PayrollRegisterID": line["PayrollRegisterID"],
            "PayrollPeriodID": r["PayrollPeriodID"],
            "EmployeeID": r["EmployeeID"],
            "HistoricalCostCenterID":
                r["HistoricalCostCenterID"],
            "LineNumber": line["LineNumber"],
            "LineType": line["LineType"],
            "RecordedHours": real(line["Hours"]),
            "RecordedRate_S100": scaled(line["Rate"]),
            "RecordedAmount_S100": scaled(line["Amount"]),
            "WorkOrderID": line["WorkOrderID"],
            "LaborTimeEntryID": line["LaborTimeEntryID"],
        })

    compare_view(
        development,
        "register_line",
        expected_lines,
        ["PayrollRegisterLineID"],
    )

    # --------------------------------------------------------
    # VIEW 04: PAYMENT
    # --------------------------------------------------------

    expected_payments = []

    for p in payments:

        r = register_index[(p["PayrollRegisterID"],)]

        expected_payments.append({
            "PayrollPaymentID": p["PayrollPaymentID"],
            "PayrollRegisterID": p["PayrollRegisterID"],
            "PayrollPeriodID": r["PayrollPeriodID"],
            "EmployeeID": r["EmployeeID"],
            "RecordedPaymentDate": p["PaymentDate"],
            "PaymentMethod": p["PaymentMethod"],
            "ClearedDate": p["ClearedDate"],
            "ReferencePresentFlag":
                reference_flag(p["ReferenceNumber"]),
            "ClearanceDatePresentFlag":
                flag(p["ClearedDate"] is not None),
            "ActualPaymentAmount_S100": None,
        })

    compare_view(
        development,
        "payment",
        expected_payments,
        ["PayrollPaymentID"],
    )

    # --------------------------------------------------------
    # VIEW 05: LIABILITY REMITTANCE
    # --------------------------------------------------------

    expected_remittances = []

    for r in remittances:

        expected_remittances.append({
            "PayrollLiabilityRemittanceID":
                r["PayrollLiabilityRemittanceID"],
            "PayrollPeriodID": r["PayrollPeriodID"],
            "LiabilityType": r["LiabilityType"],
            "RemittanceDate": r["RemittanceDate"],
            "ClearedDate": r["ClearedDate"],
            "RecordedRemittance_S100": scaled(r["Amount"]),
            "ReferencePresentFlag":
                reference_flag(r["ReferenceNumber"]),
        })

    compare_view(
        development,
        "liability_remittance",
        expected_remittances,
        ["PayrollLiabilityRemittanceID"],
    )

    # --------------------------------------------------------
    # VIEWS 06-08: COMPENSATION AND ACCOUNTING
    # --------------------------------------------------------

    log("[5/10] Validating employee and accounting views")

    compensation = []
    gross_net = []
    employer_cost = []

    for r in expected_registers:

        e = employee_index.get((r["EmployeeID"],))

        gross = r["GrossPay_S100"]
        deductions = r["EmployeeWithholdings_S100"]
        net = r["NetPay_S100"]
        tax = r["EmployerPayrollTax_S100"]
        benefits = r["EmployerBenefits_S100"]

        compensation.append({
            "PayrollRegisterID": r["PayrollRegisterID"],
            "EmployeeID": r["EmployeeID"],
            "PayrollPeriodID": r["PayrollPeriodID"],
            "HistoricalCostCenterID":
                r["HistoricalCostCenterID"],
            "CurrentCostCenterID":
                e["CostCenterID"] if e else None,
            "CurrentPayClass":
                e["PayClass"] if e else None,
            "CurrentEmploymentStatus":
                e["EmploymentStatus"] if e else None,
            "GrossPay_S100": gross,
            "EmployeeWithholdings_S100": deductions,
            "EmployerPayrollTax_S100": tax,
            "EmployerBenefits_S100": benefits,
            "NetPay_S100": net,
            "CostCenterAgreementFlag": (
                flag(
                    r["HistoricalCostCenterID"]
                    == e["CostCenterID"]
                )
                if e else None
            ),
        })

        calculated_net = subtract(gross, deductions)

        difference = subtract(calculated_net, net)

        gross_net.append({
            "PayrollRegisterID": r["PayrollRegisterID"],
            "PayrollPeriodID": r["PayrollPeriodID"],
            "GrossPay_S100": gross,
            "EmployeeWithholdings_S100": deductions,
            "NetPay_S100": net,
            "CalculatedNetPay_S100": calculated_net,
            "Difference_S100": difference,
            "ReconciliationStatus": (
                "MISSING_INPUT" if difference is None
                else "EXACT" if difference == 0
                else "DIFFERENCE"
            ),
        })

        employer_cost.append({
            "PayrollRegisterID": r["PayrollRegisterID"],
            "PayrollPeriodID": r["PayrollPeriodID"],
            "EmployeeID": r["EmployeeID"],
            "HistoricalCostCenterID":
                r["HistoricalCostCenterID"],
            "GrossPay_S100": gross,
            "EmployerPayrollTax_S100": tax,
            "EmployerBenefits_S100": benefits,
            "DerivedEmployerCost_S100":
                add(gross, tax, benefits),
        })

    compare_view(
        development,
        "employee_compensation",
        compensation,
        ["PayrollRegisterID"],
    )

    compare_view(
        development,
        "gross_net_reconciliation",
        gross_net,
        ["PayrollRegisterID"],
    )

    compare_view(
        development,
        "employer_cost",
        employer_cost,
        ["PayrollRegisterID"],
    )

    equal(
        "Independent gross-net exact matches",
        sum(
            r["Difference_S100"] == 0
            for r in gross_net
        ),
        8197,
    )

    equal(
        "Historical cost center disagreements",
        sum(
            r["CostCenterAgreementFlag"] == 0
            for r in compensation
        ),
        3,
    )

    # --------------------------------------------------------
    # VIEW 09: LINE RECONCILIATION
    # --------------------------------------------------------

    grouped_lines = groups(
        expected_lines,
        "PayrollRegisterID",
    )

    earnings_types = {
        "Regular Earnings",
        "Overtime Earnings",
        "Salary Earnings",
    }

    known_types = earnings_types | {
        "Benefits Deduction",
        "Employee Tax Withholding",
        "Employer Benefits",
        "Employer Payroll Tax",
    }

    reconciliation = []

    for r in expected_registers:

        detail = grouped_lines[(r["PayrollRegisterID"],)]

        categories = groups(detail, "LineType")

        earnings = [
            line for line in detail
            if line["LineType"] in earnings_types
        ]

        def category_total(category):

            return sql_sum(
                line["RecordedAmount_S100"]
                for line in categories.get((category,), [])
            )

        observed_earnings = sql_sum(
            line["RecordedAmount_S100"]
            for line in earnings
        )

        employee_benefits = category_total(
            "Benefits Deduction"
        )

        employee_tax = category_total(
            "Employee Tax Withholding"
        )

        line_employer_benefits = category_total(
            "Employer Benefits"
        )

        line_employer_tax = category_total(
            "Employer Payroll Tax"
        )

        deductions = add(employee_benefits, employee_tax)

        invalid_amounts = sum(
            line["RecordedAmount_S100"] is None
            for line in detail
        )

        invalid_earnings = sum(
            line["RecordedAmount_S100"] is None
            for line in earnings
        )

        unknown = sum(
            line["LineType"] not in known_types
            for line in detail
        )

        gross = r["GrossPay_S100"]
        withholding = r["EmployeeWithholdings_S100"]
        tax = r["EmployerPayrollTax_S100"]
        benefits = r["EmployerBenefits_S100"]
        net = r["NetPay_S100"]

        supported_zero = (
            not earnings
            and invalid_amounts == 0
            and unknown == 0
            and all(
                value is not None
                for value in (
                    gross, withholding, tax, benefits, net,
                    employee_benefits, employee_tax,
                    line_employer_tax,
                    line_employer_benefits,
                )
            )
            and gross == 0
            and deductions == withholding
            and line_employer_tax == tax
            and line_employer_benefits == benefits
            and subtract(gross, withholding) == net
        )

        analytical_earnings = (
            0 if supported_zero
            else observed_earnings
            if invalid_earnings == 0
            else None
        )

        row = {
            "PayrollRegisterID": r["PayrollRegisterID"],
            "PayrollPeriodID": r["PayrollPeriodID"],
            "GrossPay_S100": gross,
            "EmployeeWithholdings_S100": withholding,
            "EmployerPayrollTax_S100": tax,
            "EmployerBenefits_S100": benefits,
            "NetPay_S100": net,
            "TotalLines": len(detail),
            "EarningsLines": len(earnings),
            "ObservedEarnings_S100": observed_earnings,
            "EmployeeBenefits_S100": employee_benefits,
            "EmployeeTax_S100": employee_tax,
            "LineEmployerBenefits_S100":
                line_employer_benefits,
            "LineEmployerTax_S100": line_employer_tax,
            "LineDeductions_S100": deductions,
            "SupportedZeroEarningsFlag": flag(supported_zero),
            "InvalidEarningsLines": invalid_earnings,
            "InvalidAmountLines": invalid_amounts,
            "AnalyticalEarnings_S100": analytical_earnings,
            "GrossDifference_S100":
                subtract(analytical_earnings, gross),
            "DeductionDifference_S100":
                subtract(deductions, withholding),
            "EmployerBenefitsDifference_S100":
                subtract(line_employer_benefits, benefits),
            "EmployerTaxDifference_S100":
                subtract(line_employer_tax, tax),
            "LineNetDifference_S100":
                subtract(analytical_earnings, deductions, net),
            "EmployerCostDifference_S100":
                subtract(
                    add(
                        analytical_earnings,
                        line_employer_tax,
                        line_employer_benefits,
                    ),
                    gross, tax, benefits,
                ),
        }

        reconciliation.append(row)

    compare_view(
        development,
        "line_reconciliation",
        reconciliation,
        ["PayrollRegisterID"],
    )

    equal(
        "Supported zero-earnings cases",
        sum(
            r["SupportedZeroEarningsFlag"]
            for r in reconciliation
        ),
        64,
    )

    equal(
        "Unresolved earnings cases",
        sum(
            r["AnalyticalEarnings_S100"] is None
            for r in reconciliation
        ),
        0,
    )

    accounting_positions = 8197

    for field in (
        "GrossDifference_S100",
        "DeductionDifference_S100",
        "EmployerBenefitsDifference_S100",
        "EmployerTaxDifference_S100",
        "LineNetDifference_S100",
        "EmployerCostDifference_S100",
    ):

        matches = sum(
            r[field] == 0 for r in reconciliation
        )

        equal(f"Independent formula: {field}", matches, 8197)

        accounting_positions += matches

    equal(
        "Independent accounting positions",
        accounting_positions,
        57379,
    )

    # --------------------------------------------------------
    # VIEW 11: HOURS-RATE DIAGNOSTICS
    # --------------------------------------------------------

    hours_rate = []

    for line in expected_lines:

        if line["LineType"] not in {
            "Regular Earnings",
            "Overtime Earnings",
        }:
            continue

        hours = line["RecordedHours"]
        rate = line["RecordedRate_S100"]
        amount = line["RecordedAmount_S100"]

        calculated = (
            hours * rate
            if hours is not None and rate is not None
            else None
        )

        hours_rate.append({
            "PayrollRegisterLineID":
                line["PayrollRegisterLineID"],
            "PayrollRegisterID": line["PayrollRegisterID"],
            "LineType": line["LineType"],
            "RecordedHours": hours,
            "RecordedRate_S100": rate,
            "RecordedAmount_S100": amount,
            "UnroundedHoursRate_S100": calculated,
            "DiagnosticDifference_S100":
                subtract(calculated, amount),
            "DiagnosticStatus": (
                "MISSING_INPUT"
                if hours is None or rate is None
                else "DIAGNOSTIC_ONLY"
            ),
        })

    compare_view(
        development,
        "hours_rate_reconciliation",
        hours_rate,
        ["PayrollRegisterLineID"],
    )

    equal(
        "Hours-rate diagnostic missing recorded amounts",
        sum(
            r["RecordedAmount_S100"] is None
            for r in hours_rate
        ),
        0,
    )

    # --------------------------------------------------------
    # VIEW 12: PAYMENT RECONCILIATION
    # --------------------------------------------------------

    payment_groups = groups(
        expected_payments,
        "PayrollRegisterID",
    )

    payment_reconciliation = []

    for r in expected_registers:

        detail = payment_groups.get(
            (r["PayrollRegisterID"],),
            [],
        )

        payment_reconciliation.append({
            "PayrollRegisterID": r["PayrollRegisterID"],
            "PayrollPeriodID": r["PayrollPeriodID"],
            "RegisterStatus": r["RegisterStatus"],
            "RecordedNetPay_S100": r["NetPay_S100"],
            "PaymentRecordCount": len(detail),
            "ReferencePresentCount": sum(
                p["ReferencePresentFlag"] for p in detail
            ),
            "ClearanceDatePresentCount": sum(
                p["ClearanceDatePresentFlag"] for p in detail
            ),
            "PaymentCoverageStatus": (
                "PAYMENT_RECORD_PRESENT"
                if detail else "NO_PAYMENT_RECORD"
            ),
            "ActualPaymentAmount_S100": None,
        })

    compare_view(
        development,
        "payment_reconciliation",
        payment_reconciliation,
        ["PayrollRegisterID"],
    )

    equal(
        "Missing payment records",
        sum(
            r["PaymentRecordCount"] == 0
            for r in payment_reconciliation
        ),
        3,
    )

    # --------------------------------------------------------
    # VIEW 19: LABOR REFERENCES
    # --------------------------------------------------------

    log("[6/10] Validating labor references")

    labor_reconciliation = []

    for line in expected_lines:

        ref = line["LaborTimeEntryID"]

        l = labor_index.get((ref,))

        labor_reconciliation.append({
            "PayrollRegisterLineID":
                line["PayrollRegisterLineID"],
            "PayrollRegisterID": line["PayrollRegisterID"],
            "EmployeeID": line["EmployeeID"],
            "PayrollPeriodID": line["PayrollPeriodID"],
            "LaborTimeEntryID": ref,
            "WorkOrderID": line["WorkOrderID"],
            "ReferenceStatus": (
                "NO_REFERENCE" if ref is None
                else "UNMATCHED_REFERENCE" if l is None
                else "MATCHED_REFERENCE"
            ),
            "EmployeeAgreementFlag": (
                None if l is None
                else flag(line["EmployeeID"] == l["EmployeeID"])
            ),
            "PeriodAgreementFlag": (
                None if l is None
                else flag(
                    line["PayrollPeriodID"] == l["PayrollPeriodID"]
                )
            ),
            "WorkOrderAgreementFlag": (
                None
                if l is None
                or line["WorkOrderID"] is None
                or l["WorkOrderID"] is None
                else flag(line["WorkOrderID"] == l["WorkOrderID"])
            ),
        })

    compare_view(
        development,
        "labor_reference_reconciliation",
        labor_reconciliation,
        ["PayrollRegisterLineID"],
    )

    equal(
        "Labor employee disagreements",
        sum(
            r["EmployeeAgreementFlag"] == 0
            for r in labor_reconciliation
        ),
        6,
    )

    # --------------------------------------------------------
    # LIABILITY REVERSE COVERAGE
    # --------------------------------------------------------

    liability_types = {
        "Employee Tax Withholding",
        "Employer Payroll Tax",
        "Benefits and Other Deductions",
    }

    populated_periods = {
        r["PayrollPeriodID"]
        for r in expected_registers
    }

    expected_liability_keys = {
        (period, category)
        for period in populated_periods
        for category in liability_types
    }

    actual_liability_keys = set(index(
        expected_remittances,
        "PayrollPeriodID",
        "LiabilityType",
    ))

    equal(
        "Missing expected liability keys",
        len(expected_liability_keys - actual_liability_keys),
        0,
    )

    equal(
        "Unexpected remittance keys",
        len(actual_liability_keys - expected_liability_keys),
        0,
    )

    equal(
        "Liability period/type coverage",
        len(actual_liability_keys),
        231,
    )

    # Validate completeness before aggregate certification.

    equal(
        "Missing core register monetary values",
        sum(
            r[field + "_S100"] is None
            for r in expected_registers
            for field in amount_fields
        ),
        0,
    )

    equal(
        "Missing payroll line amounts",
        sum(
            r["RecordedAmount_S100"] is None
            for r in expected_lines
        ),
        0,
    )

    equal(
        "Missing remittance amounts",
        sum(
            r["RecordedRemittance_S100"] is None
            for r in expected_remittances
        ),
        0,
    )

    return expected_registers


# ============================================================
# 8. COMMISSION SOURCE VALIDATION
# ============================================================

def validate_commissions(source, development, registers):

    log("[7/10] Independently validating commission streams")

    specifications = [
        (
            "SalesCommissionRate",
            "commission_rate",
            "SalesCommissionRateID",
            [
                "SalesCommissionRateID",
                "RevenueType",
                "CustomerSegment",
                "EffectiveStartDate",
                "EffectiveEndDate",
                "Status",
            ],
            {"RatePct": 1000},
        ),
        (
            "SalesCommissionAccrual",
            "commission_accrual",
            "SalesCommissionAccrualID",
            [
                "SalesCommissionAccrualID",
                "AccrualDate",
                "SalesInvoiceID",
                "SalesInvoiceLineID",
                "SalesOrderID",
                "CustomerID",
                "SalesRepEmployeeID",
                "SalesCommissionRateID",
                "RevenueType",
                "CustomerSegment",
                "Status",
            ],
            {
                "CommissionBaseAmount": 100,
                "CommissionRatePct": 1000,
                "CommissionAmount": 100,
            },
        ),
        (
            "SalesCommissionAdjustment",
            "commission_adjustment",
            "SalesCommissionAdjustmentID",
            [
                "SalesCommissionAdjustmentID",
                "AdjustmentDate",
                "SalesCommissionAccrualID",
                "CreditMemoID",
                "CreditMemoLineID",
                "SalesInvoiceID",
                "SalesInvoiceLineID",
                "SalesOrderID",
                "CustomerID",
                "SalesRepEmployeeID",
                "Status",
            ],
            {
                "CommissionBaseReductionAmount": 100,
                "CommissionRatePct": 1000,
                "CommissionAdjustmentAmount": 100,
            },
        ),
        (
            "SalesCommissionPayment",
            "commission_payment",
            "SalesCommissionPaymentID",
            [
                "SalesCommissionPaymentID",
                "PaymentDate",
                "SalesRepEmployeeID",
                "PeriodStartDate",
                "PeriodEndDate",
                "PaymentMethod",
                "Status",
                "ClearedDate",
            ],
            {
                "GrossAccrualAmount": 100,
                "AdjustmentAmount": 100,
                "NetPaymentAmount": 100,
            },
        ),
    ]

    datasets = {}

    for table, suffix, key, fields, numerical in specifications:

        expected = []

        for raw in records(source, table):

            row = {
                field: raw[field]
                for field in fields
            }

            for field, scale in numerical.items():

                row[f"{field}_S{scale}"] = scaled(
                    raw[field],
                    scale,
                )

            expected.append(row)

        compare_view(
            development,
            suffix,
            expected,
            [key],
        )

        datasets[suffix] = index(expected, key)

    accruals = datasets["commission_accrual"]
    adjustments = datasets["commission_adjustment"]
    payments = datasets["commission_payment"]

    expected_lines = []

    source_types = Counter()

    for raw in records(source, "SalesCommissionPaymentLine"):

        source_type = raw["SourceDocumentType"]

        document_id = raw["SourceDocumentID"]

        source_types[source_type] += 1

        if source_type == "SalesCommissionAccrual":

            document = accruals.get((document_id,))

            expected_amount = (
                document["CommissionAmount_S100"]
                if document else None
            )

            expected_line = (
                document["SalesInvoiceLineID"]
                if document else None
            )

        elif source_type == "SalesCommissionAdjustment":

            document = adjustments.get((document_id,))

            expected_amount = (
                -document["CommissionAdjustmentAmount_S100"]
                if document else None
            )

            expected_line = (
                document["CreditMemoLineID"]
                if document else None
            )

        else:

            document = None
            expected_amount = None
            expected_line = None

        payment = payments.get(
            (raw["SalesCommissionPaymentID"],)
        )

        expected_lines.append({
            "SalesCommissionPaymentLineID":
                raw["SalesCommissionPaymentLineID"],
            "SalesCommissionPaymentID":
                raw["SalesCommissionPaymentID"],
            "SourceDocumentType": source_type,
            "SourceDocumentID": document_id,
            "SourceLineID": raw["SourceLineID"],
            "SalesRepEmployeeID": raw["SalesRepEmployeeID"],
            "RecordedAmount_S100": scaled(raw["Amount"]),
            "ExpectedSourceAmount_S100": expected_amount,
            "TypedSourceMatchFlag": flag(document is not None),
            "SourceLineAgreementFlag": (
                None if document is None
                else flag(
                    raw["SourceLineID"] is not None
                    and expected_line is not None
                    and raw["SourceLineID"] == expected_line
                )
            ),
            "SourceEmployeeAgreementFlag": (
                None if document is None
                else flag(
                    raw["SalesRepEmployeeID"]
                    == document["SalesRepEmployeeID"]
                )
            ),
            "PaymentEmployeeAgreementFlag": (
                None if payment is None
                else flag(
                    raw["SalesRepEmployeeID"]
                    == payment["SalesRepEmployeeID"]
                )
            ),
        })

    compare_view(
        development,
        "commission_payment_line",
        expected_lines,
        ["SalesCommissionPaymentLineID"],
    )

    equal(
        "Commission source type coverage",
        dict(source_types),
        {
            "SalesCommissionAccrual": 27176,
            "SalesCommissionAdjustment": 619,
        },
    )

    for field in (
        "TypedSourceMatchFlag",
        "SourceLineAgreementFlag",
        "SourceEmployeeAgreementFlag",
        "PaymentEmployeeAgreementFlag",
    ):

        equal(
            f"Commission relationship: {field}",
            sum(r[field] == 1 for r in expected_lines),
            27795,
        )

    equal(
        "Commission source amount exact matches",
        sum(
            r["RecordedAmount_S100"] is not None
            and r["RecordedAmount_S100"]
                == r["ExpectedSourceAmount_S100"]
            for r in expected_lines
        ),
        27795,
    )

    # --------------------------------------------------------
    # COMMISSION RECONCILIATION
    # --------------------------------------------------------

    payment_lines = groups(
        expected_lines,
        "SalesCommissionPaymentID",
    )

    employee_registers = groups(
        registers,
        "EmployeeID",
    )

    expected_reconciliation = []

    for p in payments.values():

        detail = payment_lines.get(
            (p["SalesCommissionPaymentID"],),
            [],
        )

        line_total = sql_sum(
            line["RecordedAmount_S100"]
            for line in detail
        )

        # Stronger independent exception definition:
        # explicitly includes source-line agreement.

        exceptions = sum(
            not (
                line["TypedSourceMatchFlag"] == 1
                and line["SourceLineAgreementFlag"] == 1
                and line["SourceEmployeeAgreementFlag"] == 1
                and line["PaymentEmployeeAgreementFlag"] == 1
                and line["RecordedAmount_S100"] is not None
                and line["RecordedAmount_S100"]
                    == line["ExpectedSourceAmount_S100"]
            )
            for line in detail
        )

        overlap = any(
            r["PeriodStartDate"] <= p["PeriodEndDate"]
            and r["PeriodEndDate"] >= p["PeriodStartDate"]
            for r in employee_registers.get(
                (p["SalesRepEmployeeID"],),
                [],
            )
        )

        expected_reconciliation.append({
            "SalesCommissionPaymentID":
                p["SalesCommissionPaymentID"],
            "SalesRepEmployeeID": p["SalesRepEmployeeID"],
            "PeriodStartDate": p["PeriodStartDate"],
            "PeriodEndDate": p["PeriodEndDate"],
            "GrossAccrualAmount_S100":
                p["GrossAccrualAmount_S100"],
            "AdjustmentAmount_S100":
                p["AdjustmentAmount_S100"],
            "NetPaymentAmount_S100":
                p["NetPaymentAmount_S100"],
            "PaymentLineCount":
                len(detail) if detail else None,
            "PaymentLineAmount_S100": line_total,
            "SourceExceptionCount":
                exceptions if detail else None,
            "HeaderDifference_S100": subtract(
                p["GrossAccrualAmount_S100"],
                p["AdjustmentAmount_S100"],
                p["NetPaymentAmount_S100"],
            ),
            "LineDifference_S100": subtract(
                line_total,
                p["NetPaymentAmount_S100"],
            ),
            "PayrollPeriodOverlapFlag": flag(overlap),
        })

    compare_view(
        development,
        "commission_reconciliation",
        expected_reconciliation,
        ["SalesCommissionPaymentID"],
    )

    for field in (
        "HeaderDifference_S100",
        "LineDifference_S100",
        "SourceExceptionCount",
    ):

        equal(
            f"Commission reconciliation: {field}",
            sum(
                r[field] == 0
                for r in expected_reconciliation
            ),
            196,
        )

    DIAGNOSTICS.append({
        "Diagnostic": "Commission payroll interval overlap",
        "Observed_Count": sum(
            r["PayrollPeriodOverlapFlag"]
            for r in expected_reconciliation
        ),
        "Interpretation":
            "Potential overlap only; duplicate pay not established",
    })

    DIAGNOSTICS.append({
        "Diagnostic": "Commission source-line disagreements",
        "Observed_Count": sum(
            r["SourceLineAgreementFlag"] != 1
            for r in expected_lines
        ),
        "Interpretation":
            "Independent relationship validation",
    })


# ============================================================
# 9. COVERAGE AND GOVERNANCE
# ============================================================

def assess_coverage(connection):

    log("[8/10] Assessing independent column coverage")

    coverage_rows = []

    for item in INVENTORY:

        name = item["View"]

        columns = [
            row["name"]
            for row in connection.execute(
                f"PRAGMA table_info({qi(name)})"
            )
        ]

        for column in columns:

            validated = column in COVERAGE[name]

            coverage_rows.append({
                "View": name,
                "Column": column,
                "Rows": item["Rows"],
                "Independently_Validated": validated,
                "Validation_Stage": (
                    "45C1" if validated else "45C2_PENDING"
                ),
            })

    equal(
        "Column coverage registry",
        len(coverage_rows),
        278,
    )

    expected_full_views = {
        "period",
        "register",
        "register_line",
        "payment",
        "liability_remittance",
        "employee_compensation",
        "gross_net_reconciliation",
        "employer_cost",
        "line_reconciliation",
        "hours_rate_reconciliation",
        "payment_reconciliation",
        "labor_reference_reconciliation",
        "commission_rate",
        "commission_accrual",
        "commission_adjustment",
        "commission_payment",
        "commission_payment_line",
        "commission_reconciliation",
    }

    equal(
        "Independent source view registry",
        set(COVERAGE),
        {"vw_payroll_" + n for n in expected_full_views},
    )

    for row in coverage_rows:

        if row["View"] in COVERAGE:

            check(
                f"Source coverage: {row['View']}.{row['Column']}",
                row["Independently_Validated"],
            )

    return coverage_rows


def build_governance():

    rules = [
        (
            "Currency",
            "UNCONFIRMED",
            "No currency label authorized",
        ),
        (
            "Monetary unit",
            "UNCONFIRMED",
            "Scale is technical representation only",
        ),
        (
            "Monetary certification",
            "PENDING",
            "Complete under Script 46",
        ),
        (
            "Commission percentages",
            "NON_ADDITIVE",
            "Preserve scale 1000",
        ),
        (
            "Recorded pay rates",
            "NON_ADDITIVE",
            "Do not sum employee rates",
        ),
        (
            "Payroll rounding",
            "UNAPPROVED",
            "Recorded amounts remain authoritative source values",
        ),
        (
            "Overtime policy",
            "UNAPPROVED",
            "Hours-rate calculations are diagnostic",
        ),
        (
            "Actual payroll payments",
            "UNCONFIRMED",
            "Actual payment amounts remain NULL",
        ),
        (
            "Payroll completeness",
            "UNCONFIRMED",
            "Missing records are not confirmed missing pay",
        ),
        (
            "Employer cost",
            "TECHNICAL_DERIVATION",
            "Not certified enterprise labor cost",
        ),
        (
            "Historical cost center",
            "RESTRICTED",
            "Preserve register allocation",
        ),
        (
            "Monthly reporting",
            "MULTIPLE_BASES",
            "Never aggregate across reporting bases",
        ),
        (
            "Payroll finance reconciliation",
            "UNCONFIRMED",
            "No approved ledger mapping",
        ),
        (
            "Commission overlap",
            "UNRESOLVED",
            "Do not combine payroll and commission totals",
        ),
        (
            "Workforce hours",
            "SEPARATE_STREAMS",
            "Do not add manufacturing and clock hours",
        ),
        (
            "Commission exception definition",
            "DESIGN_REVIEW_REQUIRED",
            "Include source-line agreement before promotion",
        ),
        (
            "Hours-rate status definition",
            "DESIGN_REVIEW_REQUIRED",
            "Explicit missing-amount handling before promotion",
        ),
        (
            "Compensation privacy",
            "RESTRICTED",
            "No employee-level exports",
        ),
        (
            "OS permissions",
            "UNVERIFIED",
            "Metadata does not enforce access restrictions",
        ),
        (
            "Statutory compliance",
            "UNCERTIFIED",
            "No legal or statutory payroll approval",
        ),
        (
            "Business KPIs",
            "UNCERTIFIED",
            "No business KPI certification",
        ),
        (
            "Production promotion",
            "PROHIBITED",
            "Await independent aggregation validation",
        ),
        (
            "Public release",
            "PROHIBITED",
            "No sensitive data publication",
        ),
    ]

    for subject, status, requirement in rules:

        GOVERNANCE.append({
            "Subject": subject,
            "Status": status,
            "Requirement": requirement,
        })


# ============================================================
# 10. EXECUTION AND REPORTING
# ============================================================

def main():

    global ERROR

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False,
    )

    source = None
    development = None

    coverage_rows = []

    print("=" * 78)
    print("PAYROLL INDEPENDENT SOURCE VALIDATION")
    print("=" * 78)
    print(f"Run ID: {RUN_ID}")
    print("Version: 1.0")
    print("Database access: READ ONLY")
    print("Production promotion: PROHIBITED")
    print("=" * 78)

    try:

        previous = verify_evidence()

        verify_databases(previous)

        source = readonly(PRODUCTION)
        development = readonly(PAYROLL)

        source.execute("BEGIN")
        development.execute("BEGIN")

        validate_structure(source, development)

        registers = reconstruct(source, development)

        validate_commissions(
            source,
            development,
            registers,
        )

        coverage_rows = assess_coverage(development)

        build_governance()

        log("[9/10] Closing read-only database connections")

    except Exception as exc:

        ERROR = f"{type(exc).__name__}: {exc}"

        log(f"EXECUTION ERROR: {ERROR}")

    finally:

        for connection in (source, development):

            if connection is not None:

                try:
                    connection.rollback()
                    connection.close()
                except Exception as exc:

                    if ERROR is None:
                        ERROR = str(exc)

        if len(BEFORE_HASHES) == 8:

            try:
                verify_preservation()
            except Exception as exc:

                if ERROR is None:
                    ERROR = str(exc)

        log("[10/10] Writing validation evidence")

        reports = [
            (
                "951_payroll_independent_evidence.csv",
                EVIDENCE,
            ),
            (
                "952_payroll_independent_inventory.csv",
                INVENTORY,
            ),
            (
                "953_payroll_independent_comparisons.csv",
                COMPARISONS,
            ),
            (
                "954_payroll_independent_column_coverage.csv",
                coverage_rows,
            ),
            (
                "955_payroll_independent_diagnostics.csv",
                DIAGNOSTICS,
            ),
            (
                "956_payroll_independent_governance.csv",
                GOVERNANCE,
            ),
            (
                "957_payroll_independent_preservation.csv",
                PRESERVATION,
            ),
            (
                "958_payroll_independent_controls.csv",
                CONTROLS,
            ),
            (
                "959_payroll_independent_events.csv",
                EVENTS,
            ),
        ]

        try:

            for name, rows in reports:
                write_csv(name, rows)

        except Exception as exc:

            if ERROR is None:
                ERROR = f"Report generation: {exc}"

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    differences = sum(
        row["Differences"]
        for row in COMPARISONS
    )

    comparisons = sum(
        row["Comparisons"]
        for row in COMPARISONS
    )

    validated_columns = sum(
        len(columns)
        for columns in COVERAGE.values()
    )

    preserved = (
        len(PRESERVATION) == 8
        and all(
            row["Unchanged"]
            for row in PRESERVATION
        )
    )

    reports_verified = (
        len(REPORT_HASHES) == 9
        and all(
            sha256(ARCHIVE / name) == digest
            for name, digest in REPORT_HASHES.items()
        )
    )

    ready = (
        ERROR is None
        and failed == 0
        and differences == 0
        and preserved
        and reports_verified
        and len(EVIDENCE) == 10
        and len(INVENTORY) == 26
        and len(COVERAGE) == 18
        and validated_columns == 210
        and comparisons == 5103882
    )

    summary = {
        "Run_ID": RUN_ID,
        "Script": "45C1",
        "Script_Version": "1.0",
        "Previous_Run_ID": PREVIOUS_RUN,
        "Previous_Summary_SHA256": PREVIOUS_SHA256,

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Controls_Assessed": len(CONTROLS),
        "Controls_Passed": len(CONTROLS) - failed,
        "Controls_Failed": failed,

        "Structurally_Validated_Views": len(INVENTORY),
        "Independently_Validated_Source_Views": len(COVERAGE),
        "Total_Payroll_Views": 26,

        "Independently_Validated_Columns":
            validated_columns,

        "Total_Payroll_Columns": 278,

        "Pending_Independent_Columns":
            278 - validated_columns,

        "Independent_Cell_Comparisons": comparisons,
        "Independent_Cell_Differences": differences,

        "Expected_NULL_Comparisons": sum(
            row["Expected_NULLs"]
            for row in COMPARISONS
        ),

        "Actual_NULL_Comparisons": sum(
            row["Actual_NULLs"]
            for row in COMPARISONS
        ),

        "Full_Independent_Column_Coverage": (
            validated_columns == 278
            and differences == 0
        ),

        "Absolute_Floating_Tolerance": ABS_TOL,
        "Relative_Floating_Tolerance": REL_TOL,

        "All_Protected_Databases_Unchanged": preserved,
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
        "Production_Database_Promoted": False,

        "Supporting_Reports_Verified": reports_verified,

        "Independent_Source_Validation_Passed": ready,
        "Ready_For_Script_45C2": ready,
        "Ready_For_Production_Promotion": False,

        "Execution_Error": ERROR,

        "Execution_Time_Seconds": round(
            time.perf_counter() - START,
            2,
        ),

        "Run_Archive": str(ARCHIVE),
        "Report_SHA256": REPORT_HASHES,
    }

    summary_path = (
        ARCHIVE
        / "960_payroll_independent_source_summary.json"
    )

    summary_path.write_text(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print()
    print("=" * 78)
    print("PAYROLL INDEPENDENT SOURCE VALIDATION COMPLETION")
    print("=" * 78)

    for key, value in summary.items():

        if key != "Report_SHA256":

            print(f"{key.replace('_', ' ')}: {value}")

    print()
    print(f"Summary SHA256: {sha256(summary_path)}")

    print("=" * 78)
    print("FINAL SUMMARY JSON")

    print(json.dumps(summary, indent=2))

    print("=" * 78)

    if ready:

        print("INDEPENDENT SOURCE VALIDATION PASSED.")
        print("READY FOR SCRIPT 45C2.")
        print("PRODUCTION PROMOTION NOT AUTHORIZED.")

        return 0

    print("INDEPENDENT SOURCE VALIDATION REQUIRES REVIEW.")
    print("DO NOT PROCEED TO PRODUCTION PROMOTION.")

    return 1


if __name__ == "__main__":
    sys.exit(main())
