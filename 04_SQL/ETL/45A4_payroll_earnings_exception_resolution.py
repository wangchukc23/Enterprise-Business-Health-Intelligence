
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
Script 45A4: Payroll Earnings Exception Resolution
Version: 1.0

Purpose:
    Resolve outstanding payroll earnings exceptions.
    Independently reconcile seven accounting formulas.
    Validate commission percentage precision.
    Reconcile payroll liability mappings.
    Verify historical evidence and database preservation.
    Determine controlled SQL development readiness.

Source database modifications: PROHIBITED
Employee compensation exports: PROHIBITED
Business KPI certification: NOT AUTHORIZED
"""

from pathlib import Path
from datetime import datetime
from decimal import Decimal, InvalidOperation, getcontext
from collections import Counter, defaultdict
import sqlite3
import hashlib
import json
import csv
import time
import sys

getcontext().prec = 80

# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

SCRIPT = "45A4"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DB_DIR = ROOT / "04_SQL" / "Database"
DEV_DIR = DB_DIR / "Development"
BACKUP_DIR = DB_DIR / "Backups"

PRODUCTION = DB_DIR / "enterprise_business_health.db"

PREVIOUS_RUN_ID = "20261212_232402_727928"

PREVIOUS_SUMMARY_SHA256 = (
    "393462A8A1D5874B19D795F862CCE206"
    "76B40D3FC72DFCF29A5B1B4C8961A0AC"
)

PREVIOUS_ARCHIVE = (
    BACKUP_DIR
    / "Payroll_Accounting_Reconciliation_Runs"
    / PREVIOUS_RUN_ID
)

PREVIOUS_SUMMARY = (
    PREVIOUS_ARCHIVE
    / "926_payroll_accounting_reconciliation_summary.json"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    BACKUP_DIR
    / "Payroll_Earnings_Exception_Resolution_Runs"
    / RUN_ID
)

DATABASES = {
    "Production": (
        PRODUCTION,
        "737345E8B2F1A6685F23FF4D57F574AC5841D01B719162131EBF794A8634E0E1",
    ),
    "Finance Development": (
        DEV_DIR / "enterprise_business_health_dev.db",
        "794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0",
    ),
    "Sales Development": (
        DEV_DIR / "enterprise_business_health_sales_dev.db",
        "A5E569601036852E665055562091165D84D2B1209F49572C193BE2F50CB64264",
    ),
    "Procurement Development": (
        DEV_DIR / "enterprise_business_health_procurement_dev.db",
        "E2D785C29B4205FBAD7D4F8521F68DFDAF3723031C245AD96A0D5181FB350B11",
    ),
    "Manufacturing Development": (
        DEV_DIR / "enterprise_business_health_manufacturing_dev.db",
        "DAEE3DECD67A864EF13D3F6343680FD1EF9B25E8B1C42D21FA3A47D2FB55E2A2",
    ),
    "Inventory Development": (
        DEV_DIR / "enterprise_business_health_inventory_dev.db",
        "7E1C3547B4C6C29EB65BFBE1952024FE76359E3EA86CAACA4F6A1BF33341D998",
    ),
    "HR Development": (
        DEV_DIR / "enterprise_business_health_hr_dev.db",
        "737345E8B2F1A6685F23FF4D57F574AC5841D01B719162131EBF794A8634E0E1",
    ),
}

EXPECTED_REGISTERS = 8197
EXPECTED_LINES = 127572
EXPECTED_PERIODS = 79
EXPECTED_EXCEPTIONS = 64
EXPECTED_FORMULA_POSITIONS = 57379

ZERO = Decimal("0")

EARNINGS_TYPES = {
    "Regular Earnings",
    "Overtime Earnings",
    "Salary Earnings",
}

DEDUCTION_TYPES = {
    "Benefits Deduction",
    "Employee Tax Withholding",
}

EMPLOYER_TYPES = {
    "Employer Benefits",
    "Employer Payroll Tax",
}

EXPECTED_LINE_TYPES = (
    EARNINGS_TYPES | DEDUCTION_TYPES | EMPLOYER_TYPES
)

HEADER_FIELDS = (
    "GrossPay",
    "EmployeeWithholdings",
    "EmployerPayrollTax",
    "EmployerBenefits",
    "NetPay",
)

FORMULAS = (
    "COMBINED_EARNINGS_TO_GROSS",
    "COMBINED_DEDUCTIONS_TO_WITHHOLDINGS",
    "EMPLOYER_BENEFITS_RECONCILIATION",
    "EMPLOYER_TAX_RECONCILIATION",
    "GROSS_TO_NET",
    "LINE_DERIVED_NET_PAY",
    "LINE_DERIVED_EMPLOYER_COST",
)

# ============================================================
# 2. EXECUTION STATE
# ============================================================

START_TIME = time.perf_counter()

CONTROLS = []
EVENTS = []
EVIDENCE = []
PRESERVATION = []
INVENTORY = []
EXCEPTION_REPORT = []
FORMULA_REPORT = []
RATE_REPORT = []
LIABILITY_REPORT = []
LINE_PROFILE = []
METADATA_REPORT = []
DESIGN_REPORT = []
GOVERNANCE = []

BEFORE_HASHES = {}
AFTER_HASHES = {}
EVIDENCE_HASHES = {}
REPORT_HASHES = {}

METRICS = {
    "Payroll_Registers_Assessed": 0,
    "Payroll_Register_Lines_Assessed": 0,
    "Historical_Earnings_Exceptions_Identified": 0,
    "Historical_Earnings_Exceptions_Resolved": 0,
    "Historical_Earnings_Exceptions_Unresolved": 0,
    "Accounting_Formula_Positions_Assessed": 0,
    "Accounting_Exact_Matches": 0,
    "Accounting_Differences": 0,
    "Accounting_Missing_Inputs": 0,
    "Commission_Percentage_Fields_Validated": 0,
    "Commission_Scale1000_Eligible_Values": 0,
    "Commission_Scale1000_Ineligible_Values": 0,
    "Commission_Scale1000_Conversion_Differences": 0,
    "Liability_Positions_Assessed": 0,
    "Liability_Exact_Matches": 0,
    "Liability_Differences": 0,
    "Liability_Missing_Inputs": 0,
}

EXECUTION_ERROR = None

# ============================================================
# 3. GENERAL UTILITIES
# ============================================================

def log(message):
    timestamp = datetime.now().strftime("%H:%M:%S")

    print(f"[{timestamp}] {message}", flush=True)

    EVENTS.append({
        "Timestamp": timestamp,
        "Event": message,
    })

def control(name, passed, expected=None, actual=None):
    passed = bool(passed)

    CONTROLS.append({
        "Control_ID": len(CONTROLS) + 1,
        "Control": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL",
    })

    return passed

def require(name, passed, expected=None, actual=None):
    if not control(name, passed, expected, actual):
        raise RuntimeError(f"Required control failed: {name}")

def sha256(path):
    digest = hashlib.sha256()

    with path.open("rb") as handle:
        for block in iter(
            lambda: handle.read(1024 * 1024),
            b"",
        ):
            digest.update(block)

    return digest.hexdigest().upper()

def quote_identifier(value):
    return '"' + value.replace('"', '""') + '"'

def decimal_value(value):
    if value is None:
        return None

    if isinstance(value, bool):
        return None

    try:
        text = str(value).strip()

        if not text:
            return None

        result = Decimal(text)

        if not result.is_finite():
            return None

        return result

    except (InvalidOperation, ValueError, TypeError):
        return None

def exact_scaled_integer(value, scale):
    number = decimal_value(value)

    if number is None:
        return None

    scaled = number * Decimal(scale)

    if scaled != scaled.to_integral_value():
        return None

    return int(scaled)

def safe_sum(values):
    values = list(values)

    if not values:
        return None

    if any(value is None for value in values):
        return None

    return sum(values, ZERO)

def safe_add(*values):
    if any(value is None for value in values):
        return None

    return sum(values, ZERO)

def safe_subtract(left, right):
    if left is None or right is None:
        return None

    return left - right

def write_csv(filename, rows, fieldnames=None):
    path = ARCHIVE / filename

    if fieldnames is None:
        fieldnames = list(rows[0]) if rows else ["Status"]

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=fieldnames,
            extrasaction="raise",
        )

        writer.writeheader()
        writer.writerows(rows)

    REPORT_HASHES[filename] = sha256(path)

# ============================================================
# 4. DATABASE PRESERVATION
# ============================================================

def verify_databases_before():
    log("[1/12] Verifying seven protected databases")

    for label, (path, expected_hash) in DATABASES.items():

        require(
            f"{label}: database exists",
            path.is_file(),
            True,
            path.is_file(),
        )

        actual_hash = sha256(path)
        BEFORE_HASHES[label] = actual_hash

        require(
            f"{label}: original fingerprint",
            actual_hash == expected_hash,
            expected_hash,
            actual_hash,
        )

        for suffix in ("-wal", "-journal", "-shm"):
            sidecar = Path(str(path) + suffix)

            require(
                f"{label}: no active {suffix} sidecar",
                not sidecar.exists(),
                False,
                sidecar.exists(),
            )

        log(f"{label}: PASS")

def verify_databases_after():
    log("[11/12] Verifying final database preservation")

    for label, (path, expected_hash) in DATABASES.items():

        actual_hash = sha256(path) if path.is_file() else None
        AFTER_HASHES[label] = actual_hash

        before = BEFORE_HASHES.get(label)

        unchanged = (
            before is not None
            and actual_hash == before
            and actual_hash == expected_hash
        )

        PRESERVATION.append({
            "Database": label,
            "Expected_SHA256": expected_hash,
            "Before_SHA256": before,
            "After_SHA256": actual_hash,
            "Unchanged": unchanged,
        })

        control(
            f"{label}: final database preservation",
            unchanged,
            expected_hash,
            actual_hash,
        )

        for suffix in ("-wal", "-journal", "-shm"):
            control(
                f"{label}: final absence of {suffix}",
                not Path(str(path) + suffix).exists(),
                True,
                not Path(str(path) + suffix).exists(),
            )

# ============================================================
# 5. HISTORICAL EVIDENCE
# ============================================================

def verify_previous_evidence():
    log("[2/12] Verifying Script 45A3 historical evidence")

    require(
        "Previous summary exists",
        PREVIOUS_SUMMARY.is_file(),
        True,
        PREVIOUS_SUMMARY.is_file(),
    )

    actual_hash = sha256(PREVIOUS_SUMMARY)

    require(
        "Previous summary fingerprint",
        actual_hash == PREVIOUS_SUMMARY_SHA256,
        PREVIOUS_SUMMARY_SHA256,
        actual_hash,
    )

    EVIDENCE_HASHES[PREVIOUS_SUMMARY] = actual_hash

    with PREVIOUS_SUMMARY.open(
        "r",
        encoding="utf-8-sig",
    ) as handle:
        summary = json.load(handle)

    expected = {
        "Run_ID": PREVIOUS_RUN_ID,
        "Script": "45A3",
        "Script_Version": "1.0",
        "Controls_Assessed": 8789,
        "Controls_Passed": 8789,
        "Controls_Failed": 0,
        "Monetary_Fields_Assessed": 39,
        "Scale100_Ineligible_Values": 18524,
        "Accounting_Formulas_Assessed": 7,
        "Core_Accounting_Formulas_Exact": False,
        "Proposed_SQL_Views": 26,
        "All_Databases_Unchanged": True,
        "Source_Data_Modifications": 0,
        "Payroll_Accounting_Assessment_Passed": True,
        "Ready_For_Controlled_SQL_Development": False,
        "Execution_Error": None,
    }

    for key, expected_value in expected.items():

        require(
            f"Previous summary: {key}",
            key in summary
            and summary[key] == expected_value,
            expected_value,
            summary.get(key),
        )

    manifest = summary.get("Report_SHA256", {})

    require(
        "Previous supporting report count",
        len(manifest) == 16,
        16,
        len(manifest),
    )

    EVIDENCE.append({
        "File": PREVIOUS_SUMMARY.name,
        "Expected_SHA256": PREVIOUS_SUMMARY_SHA256,
        "Actual_SHA256": actual_hash,
        "Verified": True,
    })

    for filename, expected_hash in manifest.items():

        require(
            "Historical report filename safety",
            Path(filename).name == filename,
            True,
            Path(filename).name == filename,
        )

        path = PREVIOUS_ARCHIVE / filename

        require(
            f"Historical report exists: {filename}",
            path.is_file(),
            True,
            path.is_file(),
        )

        actual_hash = sha256(path)

        require(
            f"Historical fingerprint: {filename}",
            actual_hash == expected_hash.upper(),
            expected_hash.upper(),
            actual_hash,
        )

        EVIDENCE_HASHES[path] = actual_hash

        EVIDENCE.append({
            "File": filename,
            "Expected_SHA256": expected_hash.upper(),
            "Actual_SHA256": actual_hash,
            "Verified": True,
        })

    require(
        "Historical evidence files verified",
        len(EVIDENCE_HASHES) == 17,
        17,
        len(EVIDENCE_HASHES),
    )

    log("All 17 historical evidence files verified")

def verify_evidence_after():

    for path, before_hash in EVIDENCE_HASHES.items():

        actual_hash = sha256(path) if path.is_file() else None

        control(
            f"Historical evidence preserved: {path.name}",
            actual_hash == before_hash,
            before_hash,
            actual_hash,
        )

# ============================================================
# 6. READ-ONLY DATABASE CONNECTION
# ============================================================

def open_database():

    connection = sqlite3.connect(
        PRODUCTION.resolve().as_uri() + "?mode=ro",
        uri=True,
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA query_only = ON")

    require(
        "SQLite query-only mode",
        connection.execute(
            "PRAGMA query_only"
        ).fetchone()[0] == 1,
        1,
        connection.execute(
            "PRAGMA query_only"
        ).fetchone()[0],
    )

    connection.execute("BEGIN")

    return connection

def validate_inventory(connection):

    log("[3/12] Validating enterprise database inventory")

    integrity = [
        row[0]
        for row in connection.execute(
            "PRAGMA integrity_check"
        )
    ]

    require(
        "Production database integrity",
        integrity == ["ok"],
        ["ok"],
        integrity,
    )

    objects = connection.execute("""
        SELECT name, type
        FROM sqlite_master
        WHERE type IN ('table', 'view')
          AND name NOT LIKE 'sqlite_%'
        ORDER BY type, name
    """).fetchall()

    totals = Counter()

    for row in objects:

        name = row["name"]
        object_type = row["type"]

        quoted = quote_identifier(name)

        count = connection.execute(
            f"SELECT COUNT(*) FROM {quoted}"
        ).fetchone()[0]

        columns = len(
            connection.execute(
                f"PRAGMA table_info({quoted})"
            ).fetchall()
        )

        totals[f"{object_type}_objects"] += 1
        totals[f"{object_type}_rows"] += count
        totals[f"{object_type}_cells"] += count * columns

        INVENTORY.append({
            "Object": name,
            "Type": object_type,
            "Rows": count,
            "Columns": columns,
            "Cells": count * columns,
        })

    expected = {
        "table_objects": 85,
        "table_rows": 2270350,
        "view_objects": 122,
        "view_rows": 3107244,
        "view_cells": 57508607,
    }

    for key, value in expected.items():

        require(
            f"Enterprise inventory: {key}",
            totals[key] == value,
            value,
            totals[key],
        )

    log("Enterprise inventory: 85 tables; 122 views")

# ============================================================
# 7. LOAD AND VALIDATE PAYROLL REGISTRIES
# ============================================================

def load_payroll(connection):

    log("[4/12] Loading payroll accounting registries")

    headers = {}

    rows = connection.execute("""
        SELECT
            PayrollRegisterID,
            PayrollPeriodID,
            GrossPay,
            EmployeeWithholdings,
            EmployerPayrollTax,
            EmployerBenefits,
            NetPay,
            Status
        FROM PayrollRegister
    """)

    for row in rows:

        register_id = row["PayrollRegisterID"]

        require(
            "Payroll register key is complete and unique",
            register_id is not None
            and register_id not in headers,
            True,
            register_id is not None
            and register_id not in headers,
        )

        headers[register_id] = {
            "Period": row["PayrollPeriodID"],
            "Status": row["Status"],
            **{
                field: decimal_value(row[field])
                for field in HEADER_FIELDS
            },
        }

    require(
        "Payroll register count",
        len(headers) == EXPECTED_REGISTERS,
        EXPECTED_REGISTERS,
        len(headers),
    )

    lines = defaultdict(lambda: defaultdict(list))

    line_keys = set()
    category_counts = Counter()
    invalid_amounts = Counter()
    orphan_count = 0
    duplicate_count = 0
    invalid_key_count = 0
    line_count = 0

    for row in connection.execute("""
        SELECT
            PayrollRegisterLineID,
            PayrollRegisterID,
            LineType,
            Amount
        FROM PayrollRegisterLine
    """):

        line_count += 1

        line_id = row["PayrollRegisterLineID"]
        register_id = row["PayrollRegisterID"]
        category = row["LineType"]

        if line_id is None:
            invalid_key_count += 1

        if line_id in line_keys:
            duplicate_count += 1

        line_keys.add(line_id)

        category_counts[category] += 1

        amount = decimal_value(row["Amount"])

        if (
            amount is None
            or exact_scaled_integer(row["Amount"], 100) is None
        ):
            invalid_amounts[category] += 1
            amount = None

        if register_id not in headers:
            orphan_count += 1
            continue

        lines[register_id][category].append(amount)

    require(
        "Payroll register line count",
        line_count == EXPECTED_LINES,
        EXPECTED_LINES,
        line_count,
    )

    require(
        "Payroll line keys complete",
        invalid_key_count == 0,
        0,
        invalid_key_count,
    )

    require(
        "Payroll line keys unique",
        duplicate_count == 0,
        0,
        duplicate_count,
    )

    require(
        "Payroll line parent coverage",
        orphan_count == 0,
        0,
        orphan_count,
    )

    require(
        "Payroll line category registry",
        set(category_counts) == EXPECTED_LINE_TYPES,
        sorted(EXPECTED_LINE_TYPES),
        sorted(map(str, category_counts)),
    )

    control(
        "All payroll line amounts valid at Scale100",
        sum(invalid_amounts.values()) == 0,
        0,
        sum(invalid_amounts.values()),
    )

    for category in sorted(EXPECTED_LINE_TYPES):

        LINE_PROFILE.append({
            "Line_Type": category,
            "Source_Rows": category_counts[category],
            "Invalid_Amounts": invalid_amounts[category],
            "Registers_With_Category": sum(
                category in groups
                for groups in lines.values()
            ),
        })

    METRICS["Payroll_Registers_Assessed"] = len(headers)

    METRICS[
        "Payroll_Register_Lines_Assessed"
    ] = line_count

    return headers, lines

# ============================================================
# 8. ACCOUNTING COMPONENT UTILITIES
# ============================================================

def category_total(groups, category):

    return safe_sum(groups.get(category, []))

def combined_total(groups, categories):

    values = [
        value
        for category in categories
        for value in groups.get(category, [])
    ]

    return safe_sum(values)

def get_components(groups):

    earnings = combined_total(
        groups,
        EARNINGS_TYPES,
    )

    employee_tax = category_total(
        groups,
        "Employee Tax Withholding",
    )

    employee_benefits = category_total(
        groups,
        "Benefits Deduction",
    )

    employer_tax = category_total(
        groups,
        "Employer Payroll Tax",
    )

    employer_benefits = category_total(
        groups,
        "Employer Benefits",
    )

    deductions = safe_add(
        employee_tax,
        employee_benefits,
    )

    return {
        "Earnings": earnings,
        "EmployeeTax": employee_tax,
        "EmployeeBenefits": employee_benefits,
        "Deductions": deductions,
        "EmployerTax": employer_tax,
        "EmployerBenefits": employer_benefits,
    }

# ============================================================
# 9. EARNINGS EXCEPTION INVESTIGATION
# ============================================================

def investigate_exceptions(headers, lines):

    log("[5/12] Investigating historical earnings exceptions")

    classifications = Counter()
    exception_ids = set()
    resolved_ids = set()
    components = {}

    for register_id, header in headers.items():

        groups = lines.get(register_id, {})
        values = get_components(groups)

        earnings_count = sum(
            len(groups.get(category, []))
            for category in EARNINGS_TYPES
        )

        earnings_invalid = sum(
            value is None
            for category in EARNINGS_TYPES
            for value in groups.get(category, [])
        )

        if values["Earnings"] is not None:

            components[register_id] = values
            continue

        exception_ids.add(register_id)

        all_headers_valid = all(
            header[field] is not None
            and exact_scaled_integer(header[field], 100)
            is not None
            for field in HEADER_FIELDS
        )

        supporting_categories_complete = all(
            category in groups
            and category_total(groups, category) is not None
            for category in DEDUCTION_TYPES | EMPLOYER_TYPES
        )

        supporting_amounts_reconcile = (
            values["Deductions"]
            == header["EmployeeWithholdings"]
            and values["EmployerTax"]
            == header["EmployerPayrollTax"]
            and values["EmployerBenefits"]
            == header["EmployerBenefits"]
        )

        gross_net_reconciles = (
            all_headers_valid
            and safe_subtract(
                header["GrossPay"],
                header["EmployeeWithholdings"],
            ) == header["NetPay"]
        )

        unknown_categories = (
            set(groups) - EXPECTED_LINE_TYPES
        )

        if earnings_invalid > 0:

            classification = "INVALID_EARNINGS_AMOUNT"

        elif earnings_count != 0:

            classification = "NONCOMPARABLE_EARNINGS_LINES"

        elif not all_headers_valid:

            classification = "INVALID_HEADER_INPUT"

        elif header["GrossPay"] != ZERO:

            classification = "NONZERO_GROSS_WITHOUT_EARNINGS"

        elif unknown_categories:

            classification = "UNRECOGNIZED_LINE_CATEGORY"

        elif not supporting_categories_complete:

            classification = "INCOMPLETE_SUPPORTING_LINES"

        elif not supporting_amounts_reconcile:

            classification = "SUPPORTING_AMOUNT_DIFFERENCE"

        elif not gross_net_reconciles:

            classification = "GROSS_NET_DIFFERENCE"

        else:

            classification = (
                "SUPPORTED_ZERO_EARNINGS_NO_EARNINGS_LINES"
            )

            # Analytical interpretation only.
            # No source values are updated.
            values["Earnings"] = ZERO

            resolved_ids.add(register_id)

        classifications[classification] += 1

        components[register_id] = values

    for classification, count in sorted(
        classifications.items()
    ):

        EXCEPTION_REPORT.append({
            "Classification": classification,
            "Register_Count": count,
            "Analytically_Resolved": (
                classification
                == "SUPPORTED_ZERO_EARNINGS_NO_EARNINGS_LINES"
            ),
            "Source_Records_Modified": 0,
        })

    METRICS[
        "Historical_Earnings_Exceptions_Identified"
    ] = len(exception_ids)

    METRICS[
        "Historical_Earnings_Exceptions_Resolved"
    ] = len(resolved_ids)

    METRICS[
        "Historical_Earnings_Exceptions_Unresolved"
    ] = len(exception_ids - resolved_ids)

    control(
        "Historical exception count reproduced",
        len(exception_ids) == EXPECTED_EXCEPTIONS,
        EXPECTED_EXCEPTIONS,
        len(exception_ids),
    )

    control(
        "All historical exceptions analytically resolved",
        len(resolved_ids) == EXPECTED_EXCEPTIONS
        and len(exception_ids - resolved_ids) == 0,
        EXPECTED_EXCEPTIONS,
        len(resolved_ids),
    )

    log(
        f"Historical exceptions identified: "
        f"{len(exception_ids):,}"
    )

    log(
        f"Supported zero-earnings cases: "
        f"{len(resolved_ids):,}"
    )

    log(
        f"Unresolved cases: "
        f"{len(exception_ids - resolved_ids):,}"
    )

    return components, exception_ids, resolved_ids

# ============================================================
# 10. INDEPENDENT ACCOUNTING RECONCILIATION
# ============================================================

def formula_pairs(header, component):

    earnings = component["Earnings"]
    deductions = component["Deductions"]
    employer_tax = component["EmployerTax"]
    employer_benefits = component["EmployerBenefits"]

    return {
        "COMBINED_EARNINGS_TO_GROSS": (
            earnings,
            header["GrossPay"],
        ),
        "COMBINED_DEDUCTIONS_TO_WITHHOLDINGS": (
            deductions,
            header["EmployeeWithholdings"],
        ),
        "EMPLOYER_BENEFITS_RECONCILIATION": (
            employer_benefits,
            header["EmployerBenefits"],
        ),
        "EMPLOYER_TAX_RECONCILIATION": (
            employer_tax,
            header["EmployerPayrollTax"],
        ),
        "GROSS_TO_NET": (
            safe_subtract(
                header["GrossPay"],
                header["EmployeeWithholdings"],
            ),
            header["NetPay"],
        ),
        "LINE_DERIVED_NET_PAY": (
            safe_subtract(
                earnings,
                deductions,
            ),
            header["NetPay"],
        ),
        "LINE_DERIVED_EMPLOYER_COST": (
            safe_add(
                earnings,
                employer_tax,
                employer_benefits,
            ),
            safe_add(
                header["GrossPay"],
                header["EmployerPayrollTax"],
                header["EmployerBenefits"],
            ),
        ),
    }

def reconcile_accounting(
    headers,
    lines,
    components,
    exception_ids,
):

    log("[6/12] Independently reconciling accounting formulas")

    results = {
        name: Counter()
        for name in FORMULAS
    }

    historical_missing_sets = {
        name: set()
        for name in FORMULAS
    }

    for register_id, header in headers.items():

        original = get_components(
            lines.get(register_id, {})
        )

        original_pairs = formula_pairs(
            header,
            original,
        )

        for name, (expected, actual) in original_pairs.items():

            if expected is None or actual is None:

                historical_missing_sets[name].add(
                    register_id
                )

        corrected_pairs = formula_pairs(
            header,
            components[register_id],
        )

        for name, (expected, actual) in corrected_pairs.items():

            result = results[name]

            result["Assessed"] += 1

            if expected is None or actual is None:

                result["Missing"] += 1

            elif expected == actual:

                result["Exact"] += 1

            else:

                result["Differences"] += 1

    affected = {
        "COMBINED_EARNINGS_TO_GROSS",
        "LINE_DERIVED_NET_PAY",
        "LINE_DERIVED_EMPLOYER_COST",
    }

    for name in FORMULAS:

        expected_set = (
            exception_ids
            if name in affected
            else set()
        )

        actual_set = historical_missing_sets[name]

        control(
            f"Historical exception population: {name}",
            actual_set == expected_set,
            len(expected_set),
            len(actual_set),
        )

        result = results[name]

        FORMULA_REPORT.append({
            "Formula": name,
            "Assessed": result["Assessed"],
            "Historical_Missing": len(actual_set),
            "Exact_Matches": result["Exact"],
            "Differences": result["Differences"],
            "Missing_Inputs": result["Missing"],
            "Full_Exact_Reconciliation": (
                result["Exact"] == EXPECTED_REGISTERS
                and result["Differences"] == 0
                and result["Missing"] == 0
            ),
        })

        control(
            f"Accounting comparison coverage: {name}",
            result["Assessed"] == EXPECTED_REGISTERS,
            EXPECTED_REGISTERS,
            result["Assessed"],
        )

        control(
            f"Exact accounting reconciliation: {name}",
            result["Exact"] == EXPECTED_REGISTERS,
            EXPECTED_REGISTERS,
            result["Exact"],
        )

        control(
            f"No accounting differences: {name}",
            result["Differences"] == 0,
            0,
            result["Differences"],
        )

        control(
            f"No missing accounting inputs: {name}",
            result["Missing"] == 0,
            0,
            result["Missing"],
        )

        log(
            f"{name}: "
            f"{result['Exact']:,}/"
            f"{result['Assessed']:,}"
        )

    METRICS[
        "Accounting_Formula_Positions_Assessed"
    ] = sum(
        result["Assessed"]
        for result in results.values()
    )

    METRICS["Accounting_Exact_Matches"] = sum(
        result["Exact"]
        for result in results.values()
    )

    METRICS["Accounting_Differences"] = sum(
        result["Differences"]
        for result in results.values()
    )

    METRICS["Accounting_Missing_Inputs"] = sum(
        result["Missing"]
        for result in results.values()
    )

    control(
        "Complete accounting comparison population",
        METRICS["Accounting_Formula_Positions_Assessed"]
        == EXPECTED_FORMULA_POSITIONS,
        EXPECTED_FORMULA_POSITIONS,
        METRICS["Accounting_Formula_Positions_Assessed"],
    )

# ============================================================
# 11. COMMISSION PERCENTAGE PRECISION
# ============================================================

def validate_commission_rates(connection):

    log("[7/12] Validating commission percentage precision")

    fields = (
        (
            "SalesCommissionAccrual",
            "CommissionRatePct",
            27933,
            18109,
        ),
        (
            "SalesCommissionAdjustment",
            "CommissionRatePct",
            637,
            415,
        ),
    )

    for table, column, expected_rows, historical_ineligible in fields:

        table_sql = quote_identifier(table)
        column_sql = quote_identifier(column)

        counts = Counter()

        query = f"""
            SELECT
                {column_sql} AS SourceValue,
                CAST(
                    ROUND(
                        CAST({column_sql} AS REAL) * 1000,
                        0
                    ) AS INTEGER
                ) AS SQLiteScaledValue
            FROM {table_sql}
        """

        for row in connection.execute(query):

            counts["Positions"] += 1

            raw = row["SourceValue"]

            if raw is None:

                counts["Nulls"] += 1
                continue

            value = decimal_value(raw)

            if value is None:

                counts["Invalid"] += 1
                continue

            if exact_scaled_integer(raw, 100) is None:

                counts["Scale100_Ineligible"] += 1

            scaled = exact_scaled_integer(raw, 1000)

            if scaled is None:

                counts["Scale1000_Ineligible"] += 1
                continue

            counts["Scale1000_Eligible"] += 1

            if scaled != row["SQLiteScaledValue"]:

                counts["SQLite_Differences"] += 1

            if Decimal(scaled) / Decimal(1000) != value:

                counts["Roundtrip_Differences"] += 1

        passed = (
            counts["Positions"] == expected_rows
            and counts["Scale100_Ineligible"]
            == historical_ineligible
            and counts["Invalid"] == 0
            and counts["Scale1000_Ineligible"] == 0
            and counts["SQLite_Differences"] == 0
            and counts["Roundtrip_Differences"] == 0
        )

        RATE_REPORT.append({
            "Table": table,
            "Column": column,
            "Positions": counts["Positions"],
            "Nulls": counts["Nulls"],
            "Invalid": counts["Invalid"],
            "Scale100_Ineligible": counts["Scale100_Ineligible"],
            "Scale1000_Eligible": counts["Scale1000_Eligible"],
            "Scale1000_Ineligible": counts["Scale1000_Ineligible"],
            "SQLite_Differences": counts["SQLite_Differences"],
            "Roundtrip_Differences": counts["Roundtrip_Differences"],
            "Classification": "NON_ADDITIVE_PERCENTAGE_RATE",
            "Validation_Passed": passed,
        })

        control(
            f"Commission percentage precision: {table}.{column}",
            passed,
            True,
            passed,
        )

        METRICS[
            "Commission_Percentage_Fields_Validated"
        ] += int(passed)

        METRICS[
            "Commission_Scale1000_Eligible_Values"
        ] += counts["Scale1000_Eligible"]

        METRICS[
            "Commission_Scale1000_Ineligible_Values"
        ] += counts["Scale1000_Ineligible"]

        METRICS[
            "Commission_Scale1000_Conversion_Differences"
        ] += (
            counts["SQLite_Differences"]
            + counts["Roundtrip_Differences"]
        )

        METADATA_REPORT.append({
            "Table": table,
            "Column": column,
            "Previous_Classification": "MONETARY_CANDIDATE",
            "Revised_Classification": "PERCENTAGE_RATE",
            "Representation": "SCALE1000_INTEGER",
            "Additive": False,
            "Source_Modified": False,
            "Validated": passed,
        })

        log(
            f"{table}.{column}: "
            f"{counts['Scale1000_Eligible']:,} "
            f"exact Scale1000 values"
        )

# ============================================================
# 12. PAYROLL LIABILITY RECONCILIATION
# ============================================================

def reconcile_liabilities(
    connection,
    headers,
    components,
):

    log("[8/12] Revalidating payroll liability mappings")

    periods = {
        row[0]
        for row in connection.execute("""
            SELECT PayrollPeriodID
            FROM PayrollPeriod
        """)
    }

    control(
        "Payroll period inventory",
        len(periods) == EXPECTED_PERIODS,
        EXPECTED_PERIODS,
        len(periods),
    )

    period_components = defaultdict(
        lambda: defaultdict(list)
    )

    for register_id, header in headers.items():

        period = header["Period"]
        component = components[register_id]

        require(
            "Payroll register period reference",
            period in periods,
            True,
            period in periods,
        )

        period_components[period]["EmployeeTax"].append(
            component["EmployeeTax"]
        )

        period_components[period]["EmployerTax"].append(
            component["EmployerTax"]
        )

        period_components[period]["CombinedBenefits"].append(
            safe_add(
                component["EmployeeBenefits"],
                component["EmployerBenefits"],
            )
        )

    control(
        "Payroll populated period count",
        len(period_components) == 77,
        77,
        len(period_components),
    )

    expected_by_period = {}

    for period, values in period_components.items():

        expected_by_period[period] = {
            name: safe_sum(amounts)
            for name, amounts in values.items()
        }

    observed = defaultdict(
        lambda: defaultdict(list)
    )

    remittance_count = 0
    invalid_period_count = 0

    for row in connection.execute("""
        SELECT
            PayrollPeriodID,
            LiabilityType,
            Amount
        FROM PayrollLiabilityRemittance
    """):

        remittance_count += 1

        period = row["PayrollPeriodID"]

        if period not in periods:
            invalid_period_count += 1

        liability_type = row["LiabilityType"]

        observed[liability_type][period].append(
            decimal_value(row["Amount"])
        )

    control(
        "Liability remittance row count",
        remittance_count == 231,
        231,
        remittance_count,
    )

    control(
        "Liability period references valid",
        invalid_period_count == 0,
        0,
        invalid_period_count,
    )

    control(
        "Observed liability type count",
        len(observed) == 3,
        3,
        len(observed),
    )

    # Evaluate all three candidate mappings independently.
    # Accept a mapping only when it is unique and exact
    # across all 77 populated payroll periods.

    candidate_names = (
        "EmployeeTax",
        "EmployerTax",
        "CombinedBenefits",
    )

    accepted = {}

    for liability_type, period_values in observed.items():

        candidates = []

        for candidate in candidate_names:

            counts = Counter()

            comparison_periods = (
                set(period_values)
                | set(expected_by_period)
            )

            for period in comparison_periods:

                counts["Assessed"] += 1

                expected = expected_by_period.get(
                    period, {}
                ).get(candidate)

                actual = safe_sum(
                    period_values.get(period, [])
                )

                if expected is None or actual is None:

                    counts["Missing"] += 1

                elif expected == actual:

                    counts["Exact"] += 1

                else:

                    counts["Differences"] += 1

            exact = (
                counts["Assessed"] == 77
                and counts["Exact"] == 77
                and counts["Missing"] == 0
                and counts["Differences"] == 0
            )

            if exact:

                candidates.append(candidate)

            LIABILITY_REPORT.append({
                "Liability_Type": liability_type,
                "Candidate_Formula": candidate,
                "Assessed": counts["Assessed"],
                "Exact_Matches": counts["Exact"],
                "Differences": counts["Differences"],
                "Missing_Inputs": counts["Missing"],
                "Full_Exact_Match": exact,
            })

        unique_mapping = len(candidates) == 1

        control(
            f"Unique exact liability mapping: {liability_type}",
            unique_mapping,
            1,
            len(candidates),
        )

        if unique_mapping:

            accepted[liability_type] = candidates[0]

            log(
                f"{liability_type}: "
                f"{candidates[0]} — 77/77 exact"
            )

    mapping_passed = (
        len(accepted) == 3
        and set(accepted.values()) == set(candidate_names)
    )

    control(
        "Complete one-to-one liability mapping",
        mapping_passed,
        True,
        mapping_passed,
    )

    selected_results = [
        row
        for row in LIABILITY_REPORT
        if accepted.get(row["Liability_Type"])
        == row["Candidate_Formula"]
    ]

    METRICS["Liability_Positions_Assessed"] = sum(
        row["Assessed"]
        for row in selected_results
    )

    METRICS["Liability_Exact_Matches"] = sum(
        row["Exact_Matches"]
        for row in selected_results
    )

    METRICS["Liability_Differences"] = sum(
        row["Differences"]
        for row in selected_results
    )

    METRICS["Liability_Missing_Inputs"] = sum(
        row["Missing_Inputs"]
        for row in selected_results
    )

    control(
        "All supported liability positions reconcile",
        mapping_passed
        and METRICS["Liability_Exact_Matches"] == 231,
        231,
        METRICS["Liability_Exact_Matches"],
    )

# ============================================================
# 13. CONTROLLED SQL DESIGN REQUIREMENTS
# ============================================================

def build_design_requirements():

    log("[9/12] Establishing controlled SQL design requirements")

    rules = [
        (
            "D01",
            "Payroll register grain",
            "One row per PayrollRegisterID",
        ),
        (
            "D02",
            "Payroll register line grain",
            "One row per PayrollRegisterLineID",
        ),
        (
            "D03",
            "Payroll period grain",
            "One row per PayrollPeriodID",
        ),
        (
            "D04",
            "Zero earnings",
            "Allow zero only under validated absence conditions",
        ),
        (
            "D05",
            "Missing monetary values",
            "Preserve NULL; prohibit blanket COALESCE",
        ),
        (
            "D06",
            "Core monetary amounts",
            "Use validated Scale100 integer representation",
        ),
        (
            "D07",
            "Commission percentage fields",
            "Use validated Scale1000 integer representation",
        ),
        (
            "D08",
            "Percentage aggregation",
            "Prohibit summation of commission percentage rates",
        ),
        (
            "D09",
            "Recorded payroll amounts",
            "Preserve source amounts as recorded observations",
        ),
        (
            "D10",
            "Payroll rounding",
            "Do not reconstruct authoritative amounts using assumed rounding",
        ),
        (
            "D11",
            "Gross-to-net formula",
            "Gross pay minus employee withholdings",
        ),
        (
            "D12",
            "Employer cost formula",
            "Gross pay plus employer tax plus employer benefits",
        ),
        (
            "D13",
            "Employee tax liability",
            "Use employee tax withholding lines",
        ),
        (
            "D14",
            "Employer tax liability",
            "Use employer payroll tax lines",
        ),
        (
            "D15",
            "Benefits liability",
            "Employee benefits deductions plus employer benefits",
        ),
        (
            "D16",
            "Payment coverage",
            "Distinguish reference presence from payment settlement",
        ),
        (
            "D17",
            "Actual payment amount",
            "Do not infer actual payment from recorded net pay",
        ),
        (
            "D18",
            "Payroll calendar",
            "Retain all 79 periods including unpopulated periods",
        ),
        (
            "D19",
            "Monthly reporting",
            "Distinguish period-end and scheduled-payment months",
        ),
        (
            "D20",
            "Cross-month allocation",
            "Do not assume daily accrual allocation",
        ),
        (
            "D21",
            "Historical cost center",
            "Preserve payroll register cost center",
        ),
        (
            "D22",
            "Workforce relationships",
            "Retain unmatched and disagreement indicators",
        ),
        (
            "D23",
            "Commission compensation",
            "Maintain separate compensation streams",
        ),
        (
            "D24",
            "Finance reconciliation",
            "Do not claim ledger posting reconciliation",
        ),
        (
            "D25",
            "Currency",
            "Do not assign an unverified currency",
        ),
        (
            "D26",
            "Analytical privacy",
            "Restrict employee-level compensation outputs",
        ),
    ]

    for rule_id, area, requirement in rules:

        DESIGN_REPORT.append({
            "Requirement_ID": rule_id,
            "Area": area,
            "Technical_Requirement": requirement,
            "Business_Approved": False,
        })

    control(
        "Controlled design requirements documented",
        len(DESIGN_REPORT) == 26,
        26,
        len(DESIGN_REPORT),
    )

# ============================================================
# 14. GOVERNANCE
# ============================================================

def build_governance():

    log("[10/12] Consolidating governance requirements")

    rules = [
        "Source database modifications prohibited",
        "Historical evidence modification prohibited",
        "Production promotion prohibited",
        "SQL view creation prohibited in this script",
        "New foreign keys prohibited",
        "Employee-level compensation exports prohibited",
        "Direct personal identifier exports prohibited",
        "Aggregate diagnostic reporting only",
        "No blanket monetary NULL replacement",
        "Zero earnings interpretation must be conditional",
        "No assumed currency or monetary unit",
        "Commission rates are non-additive",
        "No unapproved rounding policy",
        "No unapproved overtime policy",
        "No inferred payment settlement",
        "No statutory payroll compliance certification",
        "No payroll-to-ledger reconciliation certification",
        "No combined payroll and commission compensation totals",
        "No automatic historical cost center reassignment",
        "No automatic workforce reference correction",
        "No assumed historical payroll completeness",
        "No business KPI certification",
        "No business approval",
        "No public release approval",
        "Operating system access permissions not certified",
    ]

    for index, rule in enumerate(rules, start=1):

        GOVERNANCE.append({
            "Rule_ID": f"G{index:02d}",
            "Requirement": rule,
            "Required": True,
        })

    control(
        "Governance requirements documented",
        len(GOVERNANCE) == 25,
        25,
        len(GOVERNANCE),
    )

# ============================================================
# 15. REPORT GENERATION
# ============================================================

def generate_reports():

    log("[12/12] Generating final resolution reports")

    reports = [
        (
            "927_payroll_earnings_historical_evidence.csv",
            EVIDENCE,
        ),
        (
            "928_payroll_earnings_enterprise_inventory.csv",
            INVENTORY,
        ),
        (
            "929_payroll_earnings_exception_classification.csv",
            EXCEPTION_REPORT,
        ),
        (
            "930_payroll_earnings_line_profile.csv",
            LINE_PROFILE,
        ),
        (
            "931_payroll_final_accounting_reconciliation.csv",
            FORMULA_REPORT,
        ),
        (
            "932_payroll_commission_percentage_precision.csv",
            RATE_REPORT,
        ),
        (
            "933_payroll_percentage_metadata_corrections.csv",
            METADATA_REPORT,
        ),
        (
            "934_payroll_final_liability_reconciliation.csv",
            LIABILITY_REPORT,
        ),
        (
            "935_payroll_controlled_design_requirements.csv",
            DESIGN_REPORT,
        ),
        (
            "936_payroll_earnings_governance.csv",
            GOVERNANCE,
        ),
        (
            "937_payroll_earnings_database_preservation.csv",
            PRESERVATION,
        ),
        (
            "938_payroll_earnings_validation_controls.csv",
            CONTROLS,
        ),
        (
            "939_payroll_earnings_execution_events.csv",
            EVENTS,
        ),
    ]

    for filename, rows in reports:

        write_csv(filename, rows)

    return len(reports)

def build_summary():

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    passed = sum(
        row["Status"] == "PASS"
        for row in CONTROLS
    )

    databases_unchanged = (
        len(PRESERVATION) == 7
        and all(
            row["Unchanged"]
            for row in PRESERVATION
        )
    )

    evidence_preserved = (
        len(EVIDENCE_HASHES) == 17
        and all(
            path.is_file()
            and sha256(path) == expected_hash
            for path, expected_hash
            in EVIDENCE_HASHES.items()
        )
    )

    accounting_exact = (
        METRICS["Accounting_Formula_Positions_Assessed"]
        == EXPECTED_FORMULA_POSITIONS
        and METRICS["Accounting_Exact_Matches"]
        == EXPECTED_FORMULA_POSITIONS
        and METRICS["Accounting_Differences"] == 0
        and METRICS["Accounting_Missing_Inputs"] == 0
    )

    exceptions_resolved = (
        METRICS["Historical_Earnings_Exceptions_Identified"]
        == EXPECTED_EXCEPTIONS
        and METRICS["Historical_Earnings_Exceptions_Resolved"]
        == EXPECTED_EXCEPTIONS
        and METRICS["Historical_Earnings_Exceptions_Unresolved"]
        == 0
    )

    percentage_validated = (
        METRICS["Commission_Percentage_Fields_Validated"]
        == 2
        and METRICS["Commission_Scale1000_Ineligible_Values"]
        == 0
        and METRICS["Commission_Scale1000_Conversion_Differences"]
        == 0
    )

    liabilities_exact = (
        METRICS["Liability_Positions_Assessed"] == 231
        and METRICS["Liability_Exact_Matches"] == 231
        and METRICS["Liability_Differences"] == 0
        and METRICS["Liability_Missing_Inputs"] == 0
    )

    reports_verified = (
        len(REPORT_HASHES) == 13
        and all(
            (ARCHIVE / name).is_file()
            and sha256(ARCHIVE / name) == expected_hash
            for name, expected_hash
            in REPORT_HASHES.items()
        )
    )

    ready = (
        EXECUTION_ERROR is None
        and failed == 0
        and databases_unchanged
        and evidence_preserved
        and accounting_exact
        and exceptions_resolved
        and percentage_validated
        and liabilities_exact
        and reports_verified
        and len(DESIGN_REPORT) == 26
        and len(GOVERNANCE) == 25
    )

    return {
        "Run_ID": RUN_ID,
        "Script": SCRIPT,
        "Script_Version": VERSION,
        "Previous_Run_ID": PREVIOUS_RUN_ID,
        "Previous_Summary_SHA256": PREVIOUS_SUMMARY_SHA256,

        "Historical_Evidence_Files_Verified": len(
            EVIDENCE_HASHES
        ),
        "Historical_Evidence_Preserved": evidence_preserved,

        **METRICS,

        "Accounting_Formulas_Assessed": len(FORMULA_REPORT),
        "Core_Accounting_Formulas_Exact": accounting_exact,
        "Historical_Exception_Resolution_Completed":
            exceptions_resolved,

        "Commission_Percentage_Precision_Validated":
            percentage_validated,

        "Liability_Mappings_Exactly_Reconciled":
            liabilities_exact,

        "Controlled_Design_Requirements": len(DESIGN_REPORT),
        "Governance_Rules": len(GOVERNANCE),

        "Controls_Assessed": len(CONTROLS),
        "Controls_Passed": passed,
        "Controls_Failed": failed,

        "Database_SHA256_Before": BEFORE_HASHES,
        "Database_SHA256_After": AFTER_HASHES,
        "All_Databases_Unchanged": databases_unchanged,

        "Source_Data_Modifications": 0,
        "SQL_Views_Created": 0,
        "SQL_Definitions_Modified": False,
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

        "Supporting_Reports_Verified": reports_verified,

        "Payroll_Earnings_Exception_Resolution_Passed": ready,
        "Ready_For_Script_45B": ready,
        "Ready_For_Controlled_SQL_Development": ready,
        "Ready_For_Unconditional_SQL_Development": False,

        "Execution_Error": EXECUTION_ERROR,
        "Execution_Time_Seconds": round(
            time.perf_counter() - START_TIME,
            2,
        ),

        "Run_Archive": str(ARCHIVE),
        "Report_SHA256": REPORT_HASHES,
    }

# ============================================================
# 16. MAIN EXECUTION
# ============================================================

def main():

    global EXECUTION_ERROR

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False,
    )

    print("=" * 78)
    print("PAYROLL EARNINGS EXCEPTION RESOLUTION")
    print("=" * 78)
    print(f"Run ID: {RUN_ID}")
    print(f"Script version: {VERSION}")
    print(f"Previous run: {PREVIOUS_RUN_ID}")
    print("Database access: READ ONLY")
    print("Compensation record export: PROHIBITED")
    print("Business approval: NOT GRANTED")
    print("=" * 78)

    connection = None

    try:

        verify_databases_before()

        verify_previous_evidence()

        connection = open_database()

        validate_inventory(connection)

        headers, lines = load_payroll(connection)

        components, exception_ids, resolved_ids = (
            investigate_exceptions(headers, lines)
        )

        reconcile_accounting(
            headers,
            lines,
            components,
            exception_ids,
        )

        validate_commission_rates(connection)

        reconcile_liabilities(
            connection,
            headers,
            components,
        )

        build_design_requirements()

        build_governance()

    except Exception as exc:

        EXECUTION_ERROR = (
            f"{type(exc).__name__}: {exc}"
        )

        log(f"EXECUTION ERROR: {EXECUTION_ERROR}")

    finally:

        if connection is not None:

            try:
                connection.rollback()
                connection.close()

            except Exception as exc:

                if EXECUTION_ERROR is None:

                    EXECUTION_ERROR = (
                        f"Connection close error: {exc}"
                    )

        try:

            verify_evidence_after()

            verify_databases_after()

        except Exception as exc:

            if EXECUTION_ERROR is None:

                EXECUTION_ERROR = (
                    f"Preservation verification error: {exc}"
                )

        try:

            generate_reports()

        except Exception as exc:

            if EXECUTION_ERROR is None:

                EXECUTION_ERROR = (
                    f"Report generation error: {exc}"
                )

    summary = build_summary()

    summary_path = (
        ARCHIVE
        / "940_payroll_earnings_resolution_summary.json"
    )

    with summary_path.open(
        "w",
        encoding="utf-8",
    ) as handle:

        json.dump(
            summary,
            handle,
            indent=2,
            ensure_ascii=False,
        )

    summary_hash = sha256(summary_path)

    print()
    print("=" * 78)
    print("PAYROLL EARNINGS EXCEPTION RESOLUTION COMPLETION")
    print("=" * 78)

    excluded = {
        "Database_SHA256_Before",
        "Database_SHA256_After",
        "Report_SHA256",
    }

    for key, value in summary.items():

        if key not in excluded:

            print(
                f"{key.replace('_', ' ')}: {value}"
            )

    print()
    print("ACCOUNTING FORMULA RESULTS")

    for row in FORMULA_REPORT:

        print(
            f"{row['Formula']} | "
            f"Exact: {row['Exact_Matches']} | "
            f"Assessed: {row['Assessed']} | "
            f"Differences: {row['Differences']} | "
            f"Missing: {row['Missing_Inputs']}"
        )

    print()
    print("EARNINGS EXCEPTION CLASSIFICATION")

    for row in EXCEPTION_REPORT:

        print(
            f"{row['Classification']} | "
            f"Registers: {row['Register_Count']}"
        )

    print()
    print(f"Summary SHA256: {summary_hash}")
    print("=" * 78)

    print("FINAL SUMMARY JSON")

    print(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
        )
    )

    print("=" * 78)

    if summary["Ready_For_Script_45B"]:

        print(
            "PAYROLL EARNINGS EXCEPTION RESOLUTION PASSED."
        )

        print(
            "READY FOR SCRIPT 45B."
        )

        print(
            "CONTROLLED SQL DEVELOPMENT READY."
        )

        print(
            "BUSINESS APPROVAL NOT GRANTED."
        )

        return 0

    print(
        "PAYROLL EARNINGS EXCEPTION RESOLUTION "
        "REQUIRES REVIEW."
    )

    print(
        "SCRIPT 45B NOT YET READY."
    )

    return 1

if __name__ == "__main__":
    sys.exit(main())