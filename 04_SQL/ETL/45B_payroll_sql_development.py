
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
Script 45B: Controlled Payroll SQL Development
Version: 1.0

Production modifications: PROHIBITED
Source data modifications: PROHIBITED
Compensation exports: PROHIBITED
Business approval: NOT GRANTED
"""

from pathlib import Path
from datetime import datetime
from decimal import Decimal, getcontext
from collections import Counter
import sqlite3
import hashlib
import shutil
import json
import csv
import time
import sys

getcontext().prec = 80

# ============================================================
# 1. CONFIGURATION
# ============================================================

SCRIPT = "45B"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DB_DIR = ROOT / "04_SQL" / "Database"
DEV_DIR = DB_DIR / "Development"
BACKUP_DIR = DB_DIR / "Backups"

PRODUCTION = DB_DIR / "enterprise_business_health.db"

DEVELOPMENT = (
    DEV_DIR / "enterprise_business_health_payroll_dev.db"
)

PREVIOUS_RUN = "20261212_233733_847621"

PREVIOUS_SHA256 = (
    "85226B92C36A70208382AC3BBE248F46F"
    "4701CDB490F26039461AF3D2FA791BF"
)

PREVIOUS_ARCHIVE = (
    BACKUP_DIR
    / "Payroll_Earnings_Exception_Resolution_Runs"
    / PREVIOUS_RUN
)

PREVIOUS_SUMMARY = (
    PREVIOUS_ARCHIVE
    / "940_payroll_earnings_resolution_summary.json"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    BACKUP_DIR
    / "Payroll_SQL_Development_Runs"
    / RUN_ID
)

STAGING = (
    DEV_DIR
    / f"enterprise_business_health_payroll_{RUN_ID}.staging.db"
)

INT64_MAX = 9223372036854775807

DATABASES = {
    "Production": PRODUCTION,
    "Finance Development":
        DEV_DIR / "enterprise_business_health_dev.db",
    "Sales Development":
        DEV_DIR / "enterprise_business_health_sales_dev.db",
    "Procurement Development":
        DEV_DIR / "enterprise_business_health_procurement_dev.db",
    "Manufacturing Development":
        DEV_DIR / "enterprise_business_health_manufacturing_dev.db",
    "Inventory Development":
        DEV_DIR / "enterprise_business_health_inventory_dev.db",
    "HR Development":
        DEV_DIR / "enterprise_business_health_hr_dev.db",
}

EXPECTED_TABLES = 85
EXPECTED_RECORDS = 2270350
EXPECTED_EXISTING_VIEWS = 122
EXPECTED_NEW_VIEWS = 26
EXPECTED_TOTAL_VIEWS = 148

START = time.perf_counter()

CONTROLS = []
EVENTS = []
EVIDENCE = []
PRECISION = []
PRESERVATION = []
INVENTORY = []
DESIGN = []
GRAINS = []
REPORT_HASHES = {}

BEFORE_HASHES = {}
EVIDENCE_HASHES = {}

ERROR = None
COMMITTED = False
PUBLISHED = False

VIEWS = {}

# ============================================================
# 2. UTILITIES
# ============================================================

def log(message):

    timestamp = datetime.now().strftime("%H:%M:%S")

    print(f"[{timestamp}] {message}", flush=True)

    EVENTS.append({
        "Timestamp": timestamp,
        "Event": message,
    })

def check(name, condition, expected=None, actual=None):

    passed = bool(condition)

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

    check(
        name,
        actual == expected,
        expected,
        actual,
    )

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

    connection.execute("PRAGMA query_only = ON")

    return connection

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

def no_sidecars(path):

    return all(
        not Path(str(path) + suffix).exists()
        for suffix in ("-wal", "-shm", "-journal")
    )

def scaled(column, scale=100):

    return (
        f"CAST(ROUND(CAST({column} AS REAL)"
        f" * {scale}, 0) AS INTEGER)"
    )

def add_view(suffix, sql, grain, description):

    name = "vw_payroll_" + suffix

    if name in VIEWS:
        raise RuntimeError("Duplicate view definition")

    VIEWS[name] = {
        "SQL": sql.strip(),
        "Grain": tuple(grain),
        "Description": description,
    }

# ============================================================
# 3. HISTORICAL EVIDENCE
# ============================================================

def verify_evidence():

    log("[1/12] Verifying historical evidence")

    equal(
        "Previous summary fingerprint",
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
        "Script": "45A4",
        "Controls_Passed": 16608,
        "Controls_Failed": 0,
        "Historical_Earnings_Exceptions_Resolved": 64,
        "Accounting_Exact_Matches": 57379,
        "Accounting_Differences": 0,
        "Accounting_Missing_Inputs": 0,
        "Commission_Scale1000_Eligible_Values": 28570,
        "Liability_Exact_Matches": 231,
        "All_Databases_Unchanged": True,
        "Ready_For_Controlled_SQL_Development": True,
        "Ready_For_Unconditional_SQL_Development": False,
        "Execution_Error": None,
    }

    for key, value in required.items():

        equal(
            f"Historical summary: {key}",
            summary.get(key),
            value,
        )

    EVIDENCE_HASHES[PREVIOUS_SUMMARY] = PREVIOUS_SHA256

    manifest = summary["Report_SHA256"]

    equal("Historical supporting reports", len(manifest), 13)

    equal(
        "Historical report numbering",
        sorted(int(name.split("_")[0]) for name in manifest),
        list(range(927, 940)),
    )

    for name, expected in manifest.items():

        equal(
            "Safe historical filename",
            Path(name).name,
            name,
        )

        path = PREVIOUS_ARCHIVE / name

        actual = sha256(path)

        equal(
            f"Historical report: {name}",
            actual,
            expected,
        )

        EVIDENCE_HASHES[path] = actual

    for path, digest in EVIDENCE_HASHES.items():

        EVIDENCE.append({
            "File": path.name,
            "SHA256": digest,
            "Verified": True,
        })

    equal("Historical evidence files", len(EVIDENCE), 14)

    return summary

# ============================================================
# 4. PROTECTED DATABASES
# ============================================================

def verify_databases(summary):

    log("[2/12] Verifying protected databases")

    expected = summary["Database_SHA256_After"]

    equal(
        "Protected database registry",
        set(DATABASES),
        set(expected),
    )

    for label, path in DATABASES.items():

        check(
            f"{label}: database exists",
            path.is_file(),
        )

        check(
            f"{label}: no active sidecars",
            no_sidecars(path),
        )

        digest = sha256(path)

        equal(
            f"{label}: SHA256",
            digest,
            expected[label],
        )

        BEFORE_HASHES[label] = digest

    check(
        "Payroll development destination does not exist",
        not DEVELOPMENT.exists(),
    )

    check(
        "Staging destination does not exist",
        not STAGING.exists(),
    )

def verify_preservation():

    log("Verifying protected database preservation")

    for label, path in DATABASES.items():

        actual = sha256(path)

        before = BEFORE_HASHES.get(label)

        unchanged = actual == before

        PRESERVATION.append({
            "Database": label,
            "Before_SHA256": before,
            "After_SHA256": actual,
            "Unchanged": unchanged,
        })

        equal(
            f"{label}: final fingerprint",
            actual,
            before,
        )

        check(
            f"{label}: final sidecar check",
            no_sidecars(path),
        )

    for path, expected in EVIDENCE_HASHES.items():

        equal(
            f"Preserved evidence: {path.name}",
            sha256(path),
            expected,
        )

# ============================================================
# 5. SOURCE INVENTORY AND CONTENT FINGERPRINTS
# ============================================================

def schema_registry(connection):

    return {
        (row[0], row[1]): (row[2], row[3])
        for row in connection.execute("""
            SELECT type, name, tbl_name, sql
            FROM sqlite_master
            WHERE name NOT LIKE 'sqlite_%'
            ORDER BY type, name
        """)
    }

def content_fingerprint(connection, name):

    """
    Order-independent row multiset fingerprint.

    Uses two commutative accumulators of SHA256 row
    hashes and includes the row count.
    """

    modulus = 1 << 256

    total = 0
    squared = 0
    count = 0

    cursor = connection.execute(
        f"SELECT * FROM {qi(name)}"
    )

    columns = tuple(
        item[0] for item in cursor.description
    )

    for row in cursor:

        payload = repr(tuple(row)).encode("utf-8")

        number = int.from_bytes(
            hashlib.sha256(payload).digest(),
            "big",
        )

        total = (total + number) % modulus

        squared = (
            squared + number * number
        ) % modulus

        count += 1

    return (
        count,
        columns,
        f"{total:064x}",
        f"{squared:064x}",
    )

def baseline_inventory(connection):

    log("[3/12] Capturing source inventory and fingerprints")

    equal(
        "Production integrity",
        scalar(connection, "PRAGMA integrity_check"),
        "ok",
    )

    equal(
        "Production foreign key violations",
        len(connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()),
        0,
    )

    registry = schema_registry(connection)

    tables = [
        name for kind, name in registry
        if kind == "table"
    ]

    views = [
        name for kind, name in registry
        if kind == "view"
    ]

    equal("Source tables", len(tables), 85)
    equal("Existing views", len(views), 122)

    fingerprints = {}

    for name in tables + views:

        fingerprints[name] = content_fingerprint(
            connection,
            name,
        )

    equal(
        "Source record count",
        sum(fingerprints[n][0] for n in tables),
        2270350,
    )

    equal(
        "Existing analytical rows",
        sum(fingerprints[n][0] for n in views),
        3107244,
    )

    equal(
        "Existing analytical cells",
        sum(
            fingerprints[n][0]
            * len(fingerprints[n][1])
            for n in views
        ),
        57508607,
    )

    return registry, fingerprints

# ============================================================
# 6. EXACT NUMERICAL PREFLIGHT
# ============================================================

def validate_numeric_fields(connection):

    log("[4/12] Validating numerical precision and bounds")

    fields = {
        "PayrollRegister": {
            "GrossPay": 100,
            "EmployeeWithholdings": 100,
            "EmployerPayrollTax": 100,
            "EmployerBenefits": 100,
            "NetPay": 100,
        },
        "PayrollRegisterLine": {
            "Amount": 100,
            "Rate": 100,
        },
        "PayrollLiabilityRemittance": {
            "Amount": 100,
        },
        "SalesCommissionRate": {
            "RatePct": 1000,
        },
        "SalesCommissionAccrual": {
            "CommissionBaseAmount": 100,
            "CommissionRatePct": 1000,
            "CommissionAmount": 100,
        },
        "SalesCommissionAdjustment": {
            "CommissionBaseReductionAmount": 100,
            "CommissionRatePct": 1000,
            "CommissionAdjustmentAmount": 100,
        },
        "SalesCommissionPayment": {
            "GrossAccrualAmount": 100,
            "AdjustmentAmount": 100,
            "NetPaymentAmount": 100,
        },
        "SalesCommissionPaymentLine": {
            "Amount": 100,
        },
    }

    combined_bound = 0

    for table, columns in fields.items():

        for column, scale in columns.items():

            counts = Counter()
            absolute_sum = 0

            expression = scaled(qi(column), scale)

            sql = f"""
                SELECT {qi(column)}, {expression}
                FROM {qi(table)}
            """

            for raw, converted in connection.execute(sql):

                counts["Positions"] += 1

                if raw is None:

                    counts["Nulls"] += 1

                    if converted is not None:
                        counts["Differences"] += 1

                    continue

                try:

                    number = Decimal(str(raw))

                    value = number * Decimal(scale)

                    valid = (
                        number.is_finite()
                        and value == value.to_integral_value()
                        and abs(value) <= INT64_MAX
                    )

                    if not valid:
                        counts["Invalid"] += 1
                        continue

                    integer = int(value)

                    absolute_sum += abs(integer)

                    if integer != converted:
                        counts["Differences"] += 1

                    if (
                        Decimal(integer) / Decimal(scale)
                        != number
                    ):
                        counts["Differences"] += 1

                    counts["Exact"] += 1

                except Exception:

                    counts["Invalid"] += 1

            equal(
                f"{table}.{column}: invalid values",
                counts["Invalid"],
                0,
            )

            equal(
                f"{table}.{column}: conversion differences",
                counts["Differences"],
                0,
            )

            check(
                f"{table}.{column}: integer sum bound",
                absolute_sum <= INT64_MAX,
            )

            if scale == 100:
                combined_bound += absolute_sum

            PRECISION.append({
                "Table": table,
                "Column": column,
                "Scale": scale,
                "Positions": counts["Positions"],
                "Nulls": counts["Nulls"],
                "Exact_Conversions": counts["Exact"],
                "Invalid": counts["Invalid"],
                "Differences": counts["Differences"],
                "Absolute_Integer_Sum": absolute_sum,
                "Additive": (
                    scale == 100
                    and column != "Rate"
                ),
            })

    # Conservative bound for the additive and subtractive
    # expressions used by the new views.
    # Does not certify arbitrary downstream expressions.

    check(
        "Combined monetary expression safety",
        combined_bound * 16 <= INT64_MAX,
        INT64_MAX,
        combined_bound * 16,
    )

    equal(
        "Payroll liability period/type grain violations",
        scalar(connection, """
            SELECT COUNT(*)
            FROM (
                SELECT PayrollPeriodID, LiabilityType
                FROM PayrollLiabilityRemittance
                GROUP BY PayrollPeriodID, LiabilityType
                HAVING COUNT(*) <> 1
            )
        """),
        0,
    )

    equal(
        "Payroll employee/period grain violations",
        scalar(connection, """
            SELECT COUNT(*)
            FROM (
                SELECT EmployeeID, PayrollPeriodID
                FROM PayrollRegister
                GROUP BY EmployeeID, PayrollPeriodID
                HAVING COUNT(*) <> 1
            )
        """),
        0,
    )

# ============================================================
# 7. PAYROLL SQL VIEW DEFINITIONS
# ============================================================

def build_views():

    log("[5/12] Building 26 payroll SQL definitions")

    # --------------------------------------------------------
    # VIEW 01: PAYROLL PERIOD
    # --------------------------------------------------------

    add_view(
        "period",
        """
        SELECT
            PayrollPeriodID,
            PeriodNumber,
            PeriodStartDate,
            PeriodEndDate,
            PayDate AS ScheduledPayDate,
            FiscalYear,
            FiscalPeriod,
            Status AS PeriodStatus,
            SUBSTR(PeriodStartDate, 1, 7) AS StartMonth,
            SUBSTR(PeriodEndDate, 1, 7) AS EndMonth,
            SUBSTR(PayDate, 1, 7) AS ScheduledPayMonth,
            CAST(
                JULIANDAY(PeriodEndDate)
                - JULIANDAY(PeriodStartDate) + 1
                AS INTEGER
            ) AS CalendarDays,
            CASE
                WHEN SUBSTR(PeriodStartDate, 1, 7)
                   <> SUBSTR(PeriodEndDate, 1, 7)
                THEN 1 ELSE 0
            END AS CrossMonthFlag
        FROM PayrollPeriod
        """,
        ["PayrollPeriodID"],
        "Payroll calendar and alternative reporting dates",
    )

    # --------------------------------------------------------
    # VIEW 02: PAYROLL REGISTER
    # --------------------------------------------------------

    add_view(
        "register",
        f"""
        SELECT
            r.PayrollRegisterID,
            r.PayrollPeriodID,
            r.EmployeeID,
            r.CostCenterID AS HistoricalCostCenterID,
            r.Status AS RegisterStatus,
            p.PeriodStartDate,
            p.PeriodEndDate,
            p.ScheduledPayDate,
            p.StartMonth,
            p.EndMonth,
            p.ScheduledPayMonth,
            {scaled("r.GrossPay")} AS GrossPay_S100,
            {scaled("r.EmployeeWithholdings")}
                AS EmployeeWithholdings_S100,
            {scaled("r.EmployerPayrollTax")}
                AS EmployerPayrollTax_S100,
            {scaled("r.EmployerBenefits")}
                AS EmployerBenefits_S100,
            {scaled("r.NetPay")} AS NetPay_S100
        FROM PayrollRegister r
        LEFT JOIN vw_payroll_period p
          ON p.PayrollPeriodID = r.PayrollPeriodID
        """,
        ["PayrollRegisterID"],
        "Recorded payroll register amounts",
    )

    # --------------------------------------------------------
    # VIEW 03: PAYROLL REGISTER LINE
    # --------------------------------------------------------

    add_view(
        "register_line",
        f"""
        SELECT
            l.PayrollRegisterLineID,
            l.PayrollRegisterID,
            r.PayrollPeriodID,
            r.EmployeeID,
            r.HistoricalCostCenterID,
            l.LineNumber,
            l.LineType,
            CAST(l.Hours AS REAL) AS RecordedHours,
            {scaled("l.Rate")} AS RecordedRate_S100,
            {scaled("l.Amount")} AS RecordedAmount_S100,
            l.WorkOrderID,
            l.LaborTimeEntryID
        FROM PayrollRegisterLine l
        LEFT JOIN vw_payroll_register r
          ON r.PayrollRegisterID = l.PayrollRegisterID
        """,
        ["PayrollRegisterLineID"],
        "Recorded payroll earnings and deduction lines",
    )

    # --------------------------------------------------------
    # VIEW 04: PAYROLL PAYMENT
    # --------------------------------------------------------

    add_view(
        "payment",
        """
        SELECT
            p.PayrollPaymentID,
            p.PayrollRegisterID,
            r.PayrollPeriodID,
            r.EmployeeID,
            p.PaymentDate AS RecordedPaymentDate,
            p.PaymentMethod,
            p.ClearedDate,
            CASE
                WHEN p.ReferenceNumber IS NOT NULL
                 AND TRIM(p.ReferenceNumber) <> ''
                THEN 1 ELSE 0
            END AS ReferencePresentFlag,
            CASE
                WHEN p.ClearedDate IS NOT NULL
                THEN 1 ELSE 0
            END AS ClearanceDatePresentFlag,
            CAST(NULL AS INTEGER)
                AS ActualPaymentAmount_S100
        FROM PayrollPayment p
        LEFT JOIN vw_payroll_register r
          ON r.PayrollRegisterID = p.PayrollRegisterID
        """,
        ["PayrollPaymentID"],
        "Payment records without inferred payment amounts",
    )

    # --------------------------------------------------------
    # VIEW 05: LIABILITY REMITTANCE
    # --------------------------------------------------------

    add_view(
        "liability_remittance",
        f"""
        SELECT
            PayrollLiabilityRemittanceID,
            PayrollPeriodID,
            LiabilityType,
            RemittanceDate,
            ClearedDate,
            {scaled("Amount")} AS RecordedRemittance_S100,
            CASE
                WHEN ReferenceNumber IS NOT NULL
                 AND TRIM(ReferenceNumber) <> ''
                THEN 1 ELSE 0
            END AS ReferencePresentFlag
        FROM PayrollLiabilityRemittance
        """,
        ["PayrollLiabilityRemittanceID"],
        "Recorded liability remittances",
    )

    # --------------------------------------------------------
    # VIEW 06: EMPLOYEE COMPENSATION
    # --------------------------------------------------------

    add_view(
        "employee_compensation",
        """
        SELECT
            r.PayrollRegisterID,
            r.EmployeeID,
            r.PayrollPeriodID,
            r.HistoricalCostCenterID,
            e.CostCenterID AS CurrentCostCenterID,
            e.PayClass AS CurrentPayClass,
            e.EmploymentStatus AS CurrentEmploymentStatus,
            r.GrossPay_S100,
            r.EmployeeWithholdings_S100,
            r.EmployerPayrollTax_S100,
            r.EmployerBenefits_S100,
            r.NetPay_S100,
            CASE
                WHEN e.EmployeeID IS NULL THEN NULL
                WHEN r.HistoricalCostCenterID
                     = e.CostCenterID THEN 1
                ELSE 0
            END AS CostCenterAgreementFlag
        FROM vw_payroll_register r
        LEFT JOIN Employee e
          ON e.EmployeeID = r.EmployeeID
        """,
        ["PayrollRegisterID"],
        "Restricted employee-period compensation",
    )

    # --------------------------------------------------------
    # VIEW 07: GROSS NET RECONCILIATION
    # --------------------------------------------------------

    add_view(
        "gross_net_reconciliation",
        """
        SELECT
            PayrollRegisterID,
            PayrollPeriodID,
            GrossPay_S100,
            EmployeeWithholdings_S100,
            NetPay_S100,
            GrossPay_S100 - EmployeeWithholdings_S100
                AS CalculatedNetPay_S100,
            GrossPay_S100 - EmployeeWithholdings_S100
                - NetPay_S100 AS Difference_S100,
            CASE
                WHEN GrossPay_S100 IS NULL
                  OR EmployeeWithholdings_S100 IS NULL
                  OR NetPay_S100 IS NULL
                THEN 'MISSING_INPUT'
                WHEN GrossPay_S100
                     - EmployeeWithholdings_S100
                     = NetPay_S100
                THEN 'EXACT'
                ELSE 'DIFFERENCE'
            END AS ReconciliationStatus
        FROM vw_payroll_register
        """,
        ["PayrollRegisterID"],
        "Recorded gross-to-net accounting reconciliation",
    )

    # --------------------------------------------------------
    # VIEW 08: EMPLOYER COST
    # --------------------------------------------------------

    add_view(
        "employer_cost",
        """
        SELECT
            PayrollRegisterID,
            PayrollPeriodID,
            EmployeeID,
            HistoricalCostCenterID,
            GrossPay_S100,
            EmployerPayrollTax_S100,
            EmployerBenefits_S100,
            GrossPay_S100
                + EmployerPayrollTax_S100
                + EmployerBenefits_S100
                AS DerivedEmployerCost_S100
        FROM vw_payroll_register
        """,
        ["PayrollRegisterID"],
        "Derived employer payroll cost; not certified labor cost",
    )

    # --------------------------------------------------------
    # VIEW 09: LINE RECONCILIATION
    # --------------------------------------------------------

    add_view(
        "line_reconciliation",
        """
        WITH grouped AS (
            SELECT
                PayrollRegisterID,

                COUNT(*) AS TotalLines,

                SUM(CASE WHEN LineType IN (
                    'Regular Earnings',
                    'Overtime Earnings',
                    'Salary Earnings'
                ) THEN 1 ELSE 0 END) AS EarningsLines,

                SUM(CASE WHEN LineType IN (
                    'Regular Earnings',
                    'Overtime Earnings',
                    'Salary Earnings'
                ) THEN RecordedAmount_S100 END)
                    AS ObservedEarnings_S100,

                SUM(CASE WHEN LineType IN (
                    'Regular Earnings',
                    'Overtime Earnings',
                    'Salary Earnings'
                ) AND RecordedAmount_S100 IS NULL
                THEN 1 ELSE 0 END) AS InvalidEarningsLines,

                SUM(CASE WHEN LineType =
                    'Benefits Deduction'
                    THEN RecordedAmount_S100 END)
                    AS EmployeeBenefits_S100,

                SUM(CASE WHEN LineType =
                    'Employee Tax Withholding'
                    THEN RecordedAmount_S100 END)
                    AS EmployeeTax_S100,

                SUM(CASE WHEN LineType =
                    'Employer Benefits'
                    THEN RecordedAmount_S100 END)
                    AS LineEmployerBenefits_S100,

                SUM(CASE WHEN LineType =
                    'Employer Payroll Tax'
                    THEN RecordedAmount_S100 END)
                    AS LineEmployerTax_S100,

                SUM(CASE WHEN RecordedAmount_S100 IS NULL
                    THEN 1 ELSE 0 END)
                    AS InvalidAmountLines,

                SUM(CASE WHEN LineType NOT IN (
                    'Regular Earnings',
                    'Overtime Earnings',
                    'Salary Earnings',
                    'Benefits Deduction',
                    'Employee Tax Withholding',
                    'Employer Benefits',
                    'Employer Payroll Tax'
                ) OR LineType IS NULL
                    THEN 1 ELSE 0 END)
                    AS UnknownCategoryLines

            FROM vw_payroll_register_line
            GROUP BY PayrollRegisterID
        ),
        prepared AS (
            SELECT
                r.PayrollRegisterID,
                r.PayrollPeriodID,
                r.GrossPay_S100,
                r.EmployeeWithholdings_S100,
                r.EmployerPayrollTax_S100,
                r.EmployerBenefits_S100,
                r.NetPay_S100,

                g.TotalLines,
                g.EarningsLines,
                g.ObservedEarnings_S100,
                g.EmployeeBenefits_S100,
                g.EmployeeTax_S100,
                g.LineEmployerBenefits_S100,
                g.LineEmployerTax_S100,

                g.EmployeeBenefits_S100
                    + g.EmployeeTax_S100
                    AS LineDeductions_S100,

                CASE
                    WHEN g.EarningsLines = 0
                     AND g.InvalidAmountLines = 0
                     AND g.UnknownCategoryLines = 0
                     AND r.GrossPay_S100 = 0
                     AND g.EmployeeBenefits_S100 IS NOT NULL
                     AND g.EmployeeTax_S100 IS NOT NULL
                     AND g.LineEmployerBenefits_S100
                         = r.EmployerBenefits_S100
                     AND g.LineEmployerTax_S100
                         = r.EmployerPayrollTax_S100
                     AND g.EmployeeBenefits_S100
                         + g.EmployeeTax_S100
                         = r.EmployeeWithholdings_S100
                     AND r.GrossPay_S100
                         - r.EmployeeWithholdings_S100
                         = r.NetPay_S100
                    THEN 1 ELSE 0
                END AS SupportedZeroEarningsFlag,

                g.InvalidEarningsLines,
                g.InvalidAmountLines

            FROM vw_payroll_register r
            LEFT JOIN grouped g
              ON g.PayrollRegisterID = r.PayrollRegisterID
        ),
        resolved AS (
            SELECT
                *,
                CASE
                    WHEN SupportedZeroEarningsFlag = 1
                    THEN 0
                    WHEN InvalidEarningsLines = 0
                    THEN ObservedEarnings_S100
                    ELSE NULL
                END AS AnalyticalEarnings_S100
            FROM prepared
        )
        SELECT
            *,
            AnalyticalEarnings_S100
                - GrossPay_S100
                AS GrossDifference_S100,

            LineDeductions_S100
                - EmployeeWithholdings_S100
                AS DeductionDifference_S100,

            LineEmployerBenefits_S100
                - EmployerBenefits_S100
                AS EmployerBenefitsDifference_S100,

            LineEmployerTax_S100
                - EmployerPayrollTax_S100
                AS EmployerTaxDifference_S100,

            AnalyticalEarnings_S100
                - LineDeductions_S100
                - NetPay_S100
                AS LineNetDifference_S100,

            AnalyticalEarnings_S100
                + LineEmployerTax_S100
                + LineEmployerBenefits_S100
                - GrossPay_S100
                - EmployerPayrollTax_S100
                - EmployerBenefits_S100
                AS EmployerCostDifference_S100

        FROM resolved
        """,
        ["PayrollRegisterID"],
        "Conditional earnings resolution and line accounting",
    )

    # --------------------------------------------------------
    # VIEW 10: LINE TYPE SUMMARY
    # --------------------------------------------------------

    add_view(
        "line_type_summary",
        """
        SELECT
            PayrollPeriodID,
            LineType,
            COUNT(*) AS LineCount,
            COUNT(DISTINCT PayrollRegisterID)
                AS RegisterCount,
            COUNT(RecordedAmount_S100)
                AS ValidAmountCount,
            SUM(RecordedAmount_S100)
                AS RecordedAmount_S100
        FROM vw_payroll_register_line
        GROUP BY PayrollPeriodID, LineType
        """,
        ["PayrollPeriodID", "LineType"],
        "Period-level recorded payroll line amounts",
    )

    # --------------------------------------------------------
    # VIEW 11: HOURS RATE RECONCILIATION
    # --------------------------------------------------------

    add_view(
        "hours_rate_reconciliation",
        """
        SELECT
            PayrollRegisterLineID,
            PayrollRegisterID,
            LineType,
            RecordedHours,
            RecordedRate_S100,
            RecordedAmount_S100,
            RecordedHours * RecordedRate_S100
                AS UnroundedHoursRate_S100,
            RecordedHours * RecordedRate_S100
                - RecordedAmount_S100
                AS DiagnosticDifference_S100,
            CASE
                WHEN RecordedHours IS NULL
                  OR RecordedRate_S100 IS NULL
                THEN 'MISSING_INPUT'
                ELSE 'DIAGNOSTIC_ONLY'
            END AS DiagnosticStatus
        FROM vw_payroll_register_line
        WHERE LineType IN (
            'Regular Earnings',
            'Overtime Earnings'
        )
        """,
        ["PayrollRegisterLineID"],
        "Hours-rate diagnostics; not authoritative earnings",
    )

    # --------------------------------------------------------
    # VIEW 12: PAYMENT RECONCILIATION
    # --------------------------------------------------------

    add_view(
        "payment_reconciliation",
        """
        WITH payments AS (
            SELECT
                PayrollRegisterID,
                COUNT(*) AS PaymentRecordCount,
                SUM(ReferencePresentFlag)
                    AS ReferencePresentCount,
                SUM(ClearanceDatePresentFlag)
                    AS ClearanceDatePresentCount
            FROM vw_payroll_payment
            GROUP BY PayrollRegisterID
        )
        SELECT
            r.PayrollRegisterID,
            r.PayrollPeriodID,
            r.RegisterStatus,
            r.NetPay_S100 AS RecordedNetPay_S100,
            COALESCE(p.PaymentRecordCount, 0)
                AS PaymentRecordCount,
            COALESCE(p.ReferencePresentCount, 0)
                AS ReferencePresentCount,
            COALESCE(p.ClearanceDatePresentCount, 0)
                AS ClearanceDatePresentCount,
            CASE
                WHEN p.PayrollRegisterID IS NULL
                THEN 'NO_PAYMENT_RECORD'
                ELSE 'PAYMENT_RECORD_PRESENT'
            END AS PaymentCoverageStatus,
            CAST(NULL AS INTEGER)
                AS ActualPaymentAmount_S100
        FROM vw_payroll_register r
        LEFT JOIN payments p
          ON p.PayrollRegisterID = r.PayrollRegisterID
        """,
        ["PayrollRegisterID"],
        "Payment record coverage, not settlement certification",
    )

    # --------------------------------------------------------
    # VIEW 13: PERIOD SUMMARY
    # --------------------------------------------------------

    add_view(
        "period_summary",
        """
        SELECT
            p.PayrollPeriodID,
            p.PeriodStartDate,
            p.PeriodEndDate,
            p.ScheduledPayDate,
            p.PeriodStatus,
            COUNT(r.PayrollRegisterID) AS RegisterCount,
            COUNT(DISTINCT r.EmployeeID)
                AS RecordedEmployeeCount,
            SUM(r.GrossPay_S100) AS GrossPay_S100,
            SUM(r.EmployeeWithholdings_S100)
                AS EmployeeWithholdings_S100,
            SUM(r.NetPay_S100) AS NetPay_S100,
            SUM(r.EmployerPayrollTax_S100)
                AS EmployerPayrollTax_S100,
            SUM(r.EmployerBenefits_S100)
                AS EmployerBenefits_S100,
            SUM(
                r.GrossPay_S100
                + r.EmployerPayrollTax_S100
                + r.EmployerBenefits_S100
            ) AS DerivedEmployerCost_S100,
            CASE
                WHEN COUNT(r.PayrollRegisterID) = 0
                THEN 'NO_REGISTER_RECORDS'
                ELSE 'REGISTER_RECORDS_PRESENT'
            END AS CoverageStatus
        FROM vw_payroll_period p
        LEFT JOIN vw_payroll_register r
          ON r.PayrollPeriodID = p.PayrollPeriodID
        GROUP BY
            p.PayrollPeriodID,
            p.PeriodStartDate,
            p.PeriodEndDate,
            p.ScheduledPayDate,
            p.PeriodStatus
        """,
        ["PayrollPeriodID"],
        "All payroll periods including unpopulated periods",
    )

    # --------------------------------------------------------
    # VIEW 14: COST CENTER SUMMARY
    # --------------------------------------------------------

    add_view(
        "cost_center_summary",
        """
        SELECT
            r.PayrollPeriodID,
            r.HistoricalCostCenterID,
            c.CostCenterName,
            COUNT(*) AS RegisterCount,
            COUNT(DISTINCT r.EmployeeID)
                AS RecordedEmployeeCount,
            SUM(r.GrossPay_S100) AS GrossPay_S100,
            SUM(r.NetPay_S100) AS NetPay_S100,
            SUM(r.EmployeeWithholdings_S100)
                AS EmployeeWithholdings_S100,
            SUM(r.EmployerPayrollTax_S100)
                AS EmployerPayrollTax_S100,
            SUM(r.EmployerBenefits_S100)
                AS EmployerBenefits_S100,
            SUM(
                r.GrossPay_S100
                + r.EmployerPayrollTax_S100
                + r.EmployerBenefits_S100
            ) AS DerivedEmployerCost_S100
        FROM vw_payroll_register r
        LEFT JOIN CostCenter c
          ON c.CostCenterID = r.HistoricalCostCenterID
        GROUP BY
            r.PayrollPeriodID,
            r.HistoricalCostCenterID,
            c.CostCenterName
        """,
        ["PayrollPeriodID", "HistoricalCostCenterID"],
        "Historical register cost center reporting",
    )

    # --------------------------------------------------------
    # VIEW 15: MONTHLY SUMMARY
    # --------------------------------------------------------

    add_view(
        "monthly_summary",
        """
        WITH bases AS (
            SELECT
                'PERIOD_START' AS ReportingBasis,
                StartMonth AS ReportingMonth,
                *
            FROM vw_payroll_register

            UNION ALL

            SELECT
                'PERIOD_END',
                EndMonth,
                *
            FROM vw_payroll_register

            UNION ALL

            SELECT
                'SCHEDULED_PAY_DATE',
                ScheduledPayMonth,
                *
            FROM vw_payroll_register
        )
        SELECT
            ReportingBasis,
            ReportingMonth,
            COUNT(*) AS RegisterCount,
            COUNT(DISTINCT EmployeeID)
                AS RecordedEmployeeCount,
            SUM(GrossPay_S100) AS GrossPay_S100,
            SUM(NetPay_S100) AS NetPay_S100,
            SUM(EmployeeWithholdings_S100)
                AS EmployeeWithholdings_S100,
            SUM(EmployerPayrollTax_S100)
                AS EmployerPayrollTax_S100,
            SUM(EmployerBenefits_S100)
                AS EmployerBenefits_S100,
            SUM(
                GrossPay_S100
                + EmployerPayrollTax_S100
                + EmployerBenefits_S100
            ) AS DerivedEmployerCost_S100
        FROM bases
        GROUP BY ReportingBasis, ReportingMonth
        """,
        ["ReportingBasis", "ReportingMonth"],
        "Alternative monthly reporting bases; never sum across bases",
    )

    # --------------------------------------------------------
    # VIEW 16: LIABILITY SUMMARY
    # --------------------------------------------------------

    add_view(
        "liability_summary",
        """
        SELECT
            PayrollPeriodID,
            LiabilityType,
            COUNT(*) AS RemittanceRecordCount,
            SUM(RecordedRemittance_S100)
                AS RecordedRemittance_S100
        FROM vw_payroll_liability_remittance
        GROUP BY PayrollPeriodID, LiabilityType
        """,
        ["PayrollPeriodID", "LiabilityType"],
        "Period/type remittance summary",
    )

    # --------------------------------------------------------
    # VIEW 17: LIABILITY RECONCILIATION
    # --------------------------------------------------------

    add_view(
        "liability_reconciliation",
        """
        WITH components AS (
            SELECT
                PayrollPeriodID,
                SUM(EmployeeTax_S100)
                    AS EmployeeTax_S100,
                SUM(LineEmployerTax_S100)
                    AS EmployerTax_S100,
                SUM(
                    EmployeeBenefits_S100
                    + LineEmployerBenefits_S100
                ) AS CombinedBenefits_S100
            FROM vw_payroll_line_reconciliation
            GROUP BY PayrollPeriodID
        ),
        expected AS (
            SELECT
                PayrollPeriodID,
                'Employee Tax Withholding' AS LiabilityType,
                EmployeeTax_S100 AS ExpectedAmount_S100
            FROM components

            UNION ALL

            SELECT
                PayrollPeriodID,
                'Employer Payroll Tax',
                EmployerTax_S100
            FROM components

            UNION ALL

            SELECT
                PayrollPeriodID,
                'Benefits and Other Deductions',
                CombinedBenefits_S100
            FROM components
        )
        SELECT
            e.PayrollPeriodID,
            e.LiabilityType,
            e.ExpectedAmount_S100,
            s.RecordedRemittance_S100,
            s.RemittanceRecordCount,
            e.ExpectedAmount_S100
                - s.RecordedRemittance_S100
                AS Difference_S100
        FROM expected e
        LEFT JOIN vw_payroll_liability_summary s
          ON s.PayrollPeriodID = e.PayrollPeriodID
         AND s.LiabilityType = e.LiabilityType
        """,
        ["PayrollPeriodID", "LiabilityType"],
        "Technically supported liability mappings",
    )

    # --------------------------------------------------------
    # VIEW 18: WORKFORCE RECONCILIATION
    # --------------------------------------------------------

    add_view(
        "workforce_reconciliation",
        """
        WITH manufacturing AS (
            SELECT
                EmployeeID,
                PayrollPeriodID,
                COUNT(*) AS LaborRecords,
                SUM(CAST(RegularHours AS REAL))
                    AS ManufacturingRegularHours,
                SUM(CAST(OvertimeHours AS REAL))
                    AS ManufacturingOvertimeHours
            FROM LaborTimeEntry
            GROUP BY EmployeeID, PayrollPeriodID
        ),
        clock AS (
            SELECT
                EmployeeID,
                PayrollPeriodID,
                COUNT(*) AS ClockRecords,
                SUM(CAST(RegularHours AS REAL))
                    AS ClockRegularHours,
                SUM(CAST(OvertimeHours AS REAL))
                    AS ClockOvertimeHours
            FROM TimeClockEntry
            GROUP BY EmployeeID, PayrollPeriodID
        ),
        overtime AS (
            SELECT
                EmployeeID,
                PayrollPeriodID,
                COUNT(*) AS OvertimeApprovalRecords,
                SUM(CAST(ApprovedHours AS REAL))
                    AS RecordedApprovedHours
            FROM OvertimeApproval
            GROUP BY EmployeeID, PayrollPeriodID
        ),
        absence AS (
            SELECT
                EmployeeID,
                PayrollPeriodID,
                COUNT(*) AS AbsenceRecords,
                SUM(CAST(HoursAbsent AS REAL))
                    AS RecordedAbsenceHours
            FROM EmployeeAbsence
            GROUP BY EmployeeID, PayrollPeriodID
        ),
        keys AS (
            SELECT EmployeeID, PayrollPeriodID
            FROM PayrollRegister

            UNION

            SELECT EmployeeID, PayrollPeriodID
            FROM manufacturing

            UNION

            SELECT EmployeeID, PayrollPeriodID
            FROM clock

            UNION

            SELECT EmployeeID, PayrollPeriodID
            FROM overtime

            UNION

            SELECT EmployeeID, PayrollPeriodID
            FROM absence
        )
        SELECT
            k.EmployeeID,
            k.PayrollPeriodID,
            r.PayrollRegisterID,
            m.LaborRecords,
            m.ManufacturingRegularHours,
            m.ManufacturingOvertimeHours,
            c.ClockRecords,
            c.ClockRegularHours,
            c.ClockOvertimeHours,
            o.OvertimeApprovalRecords,
            o.RecordedApprovedHours,
            a.AbsenceRecords,
            a.RecordedAbsenceHours,
            CASE
                WHEN r.PayrollRegisterID IS NULL
                THEN 0 ELSE 1
            END AS PayrollRegisterPresentFlag
        FROM keys k
        LEFT JOIN PayrollRegister r
          ON r.EmployeeID = k.EmployeeID
         AND r.PayrollPeriodID = k.PayrollPeriodID
        LEFT JOIN manufacturing m
          ON m.EmployeeID = k.EmployeeID
         AND m.PayrollPeriodID = k.PayrollPeriodID
        LEFT JOIN clock c
          ON c.EmployeeID = k.EmployeeID
         AND c.PayrollPeriodID = k.PayrollPeriodID
        LEFT JOIN overtime o
          ON o.EmployeeID = k.EmployeeID
         AND o.PayrollPeriodID = k.PayrollPeriodID
        LEFT JOIN absence a
          ON a.EmployeeID = k.EmployeeID
         AND a.PayrollPeriodID = k.PayrollPeriodID
        """,
        ["EmployeeID", "PayrollPeriodID"],
        "Separate workforce streams without hours double counting",
    )

    # --------------------------------------------------------
    # VIEW 19: LABOR REFERENCE RECONCILIATION
    # --------------------------------------------------------

    add_view(
        "labor_reference_reconciliation",
        """
        SELECT
            p.PayrollRegisterLineID,
            p.PayrollRegisterID,
            p.EmployeeID,
            p.PayrollPeriodID,
            p.LaborTimeEntryID,
            p.WorkOrderID,
            CASE
                WHEN p.LaborTimeEntryID IS NULL
                THEN 'NO_REFERENCE'
                WHEN l.LaborTimeEntryID IS NULL
                THEN 'UNMATCHED_REFERENCE'
                ELSE 'MATCHED_REFERENCE'
            END AS ReferenceStatus,
            CASE
                WHEN l.LaborTimeEntryID IS NULL THEN NULL
                WHEN p.EmployeeID = l.EmployeeID THEN 1
                ELSE 0
            END AS EmployeeAgreementFlag,
            CASE
                WHEN l.LaborTimeEntryID IS NULL THEN NULL
                WHEN p.PayrollPeriodID = l.PayrollPeriodID
                THEN 1 ELSE 0
            END AS PeriodAgreementFlag,
            CASE
                WHEN l.LaborTimeEntryID IS NULL
                  OR p.WorkOrderID IS NULL
                  OR l.WorkOrderID IS NULL
                THEN NULL
                WHEN p.WorkOrderID = l.WorkOrderID
                THEN 1 ELSE 0
            END AS WorkOrderAgreementFlag
        FROM vw_payroll_register_line p
        LEFT JOIN LaborTimeEntry l
          ON l.LaborTimeEntryID = p.LaborTimeEntryID
        """,
        ["PayrollRegisterLineID"],
        "Labor references and disagreement indicators",
    )

    # --------------------------------------------------------
    # VIEW 20: COMMISSION RATE
    # --------------------------------------------------------

    add_view(
        "commission_rate",
        f"""
        SELECT
            SalesCommissionRateID,
            RevenueType,
            CustomerSegment,
            {scaled("RatePct", 1000)} AS RatePct_S1000,
            EffectiveStartDate,
            EffectiveEndDate,
            Status
        FROM SalesCommissionRate
        """,
        ["SalesCommissionRateID"],
        "Non-additive commission rate registry",
    )

    # --------------------------------------------------------
    # VIEW 21: COMMISSION ACCRUAL
    # --------------------------------------------------------

    add_view(
        "commission_accrual",
        f"""
        SELECT
            SalesCommissionAccrualID,
            AccrualDate,
            SalesInvoiceID,
            SalesInvoiceLineID,
            SalesOrderID,
            CustomerID,
            SalesRepEmployeeID,
            SalesCommissionRateID,
            RevenueType,
            CustomerSegment,
            {scaled("CommissionBaseAmount")}
                AS CommissionBaseAmount_S100,
            {scaled("CommissionRatePct", 1000)}
                AS CommissionRatePct_S1000,
            {scaled("CommissionAmount")}
                AS CommissionAmount_S100,
            Status
        FROM SalesCommissionAccrual
        """,
        ["SalesCommissionAccrualID"],
        "Recorded commission accrual stream",
    )

    # --------------------------------------------------------
    # VIEW 22: COMMISSION ADJUSTMENT
    # --------------------------------------------------------

    add_view(
        "commission_adjustment",
        f"""
        SELECT
            SalesCommissionAdjustmentID,
            AdjustmentDate,
            SalesCommissionAccrualID,
            CreditMemoID,
            CreditMemoLineID,
            SalesInvoiceID,
            SalesInvoiceLineID,
            SalesOrderID,
            CustomerID,
            SalesRepEmployeeID,
            {scaled("CommissionBaseReductionAmount")}
                AS CommissionBaseReductionAmount_S100,
            {scaled("CommissionRatePct", 1000)}
                AS CommissionRatePct_S1000,
            {scaled("CommissionAdjustmentAmount")}
                AS CommissionAdjustmentAmount_S100,
            Status
        FROM SalesCommissionAdjustment
        """,
        ["SalesCommissionAdjustmentID"],
        "Recorded commission adjustment stream",
    )

    # --------------------------------------------------------
    # VIEW 23: COMMISSION PAYMENT
    # --------------------------------------------------------

    add_view(
        "commission_payment",
        f"""
        SELECT
            SalesCommissionPaymentID,
            PaymentDate,
            SalesRepEmployeeID,
            PeriodStartDate,
            PeriodEndDate,
            {scaled("GrossAccrualAmount")}
                AS GrossAccrualAmount_S100,
            {scaled("AdjustmentAmount")}
                AS AdjustmentAmount_S100,
            {scaled("NetPaymentAmount")}
                AS NetPaymentAmount_S100,
            PaymentMethod,
            Status,
            ClearedDate
        FROM SalesCommissionPayment
        """,
        ["SalesCommissionPaymentID"],
        "Recorded commission payment headers",
    )

    # --------------------------------------------------------
    # VIEW 24: COMMISSION PAYMENT LINE
    # --------------------------------------------------------

    add_view(
        "commission_payment_line",
        f"""
        SELECT
            l.SalesCommissionPaymentLineID,
            l.SalesCommissionPaymentID,
            l.SourceDocumentType,
            l.SourceDocumentID,
            l.SourceLineID,
            l.SalesRepEmployeeID,
            {scaled("l.Amount")} AS RecordedAmount_S100,

            CASE
                WHEN l.SourceDocumentType =
                    'SalesCommissionAccrual'
                THEN a.CommissionAmount_S100

                WHEN l.SourceDocumentType =
                    'SalesCommissionAdjustment'
                THEN -j.CommissionAdjustmentAmount_S100

                ELSE NULL
            END AS ExpectedSourceAmount_S100,

            CASE
                WHEN l.SourceDocumentType =
                    'SalesCommissionAccrual'
                 AND a.SalesCommissionAccrualID IS NOT NULL
                THEN 1

                WHEN l.SourceDocumentType =
                    'SalesCommissionAdjustment'
                 AND j.SalesCommissionAdjustmentID IS NOT NULL
                THEN 1

                ELSE 0
            END AS TypedSourceMatchFlag,

            CASE
                WHEN l.SourceDocumentType =
                    'SalesCommissionAccrual'
                THEN CASE
                    WHEN a.SalesCommissionAccrualID IS NULL
                    THEN NULL
                    WHEN l.SourceLineID = a.SalesInvoiceLineID
                    THEN 1 ELSE 0 END

                WHEN l.SourceDocumentType =
                    'SalesCommissionAdjustment'
                THEN CASE
                    WHEN j.SalesCommissionAdjustmentID IS NULL
                    THEN NULL
                    WHEN l.SourceLineID = j.CreditMemoLineID
                    THEN 1 ELSE 0 END

                ELSE NULL
            END AS SourceLineAgreementFlag,

            CASE
                WHEN l.SourceDocumentType =
                    'SalesCommissionAccrual'
                THEN CASE
                    WHEN a.SalesCommissionAccrualID IS NULL
                    THEN NULL
                    WHEN l.SalesRepEmployeeID
                         = a.SalesRepEmployeeID
                    THEN 1 ELSE 0 END

                WHEN l.SourceDocumentType =
                    'SalesCommissionAdjustment'
                THEN CASE
                    WHEN j.SalesCommissionAdjustmentID IS NULL
                    THEN NULL
                    WHEN l.SalesRepEmployeeID
                         = j.SalesRepEmployeeID
                    THEN 1 ELSE 0 END

                ELSE NULL
            END AS SourceEmployeeAgreementFlag,

            CASE
                WHEN p.SalesCommissionPaymentID IS NULL
                THEN NULL
                WHEN l.SalesRepEmployeeID
                     = p.SalesRepEmployeeID
                THEN 1 ELSE 0
            END AS PaymentEmployeeAgreementFlag

        FROM SalesCommissionPaymentLine l

        LEFT JOIN vw_payroll_commission_payment p
          ON p.SalesCommissionPaymentID
             = l.SalesCommissionPaymentID

        LEFT JOIN vw_payroll_commission_accrual a
          ON l.SourceDocumentType =
             'SalesCommissionAccrual'
         AND a.SalesCommissionAccrualID =
             l.SourceDocumentID

        LEFT JOIN vw_payroll_commission_adjustment j
          ON l.SourceDocumentType =
             'SalesCommissionAdjustment'
         AND j.SalesCommissionAdjustmentID =
             l.SourceDocumentID
        """,
        ["SalesCommissionPaymentLineID"],
        "Type-discriminated commission source reconciliation",
    )

    # --------------------------------------------------------
    # VIEW 25: COMMISSION RECONCILIATION
    # --------------------------------------------------------

    add_view(
        "commission_reconciliation",
        """
        WITH lines AS (
            SELECT
                SalesCommissionPaymentID,
                COUNT(*) AS PaymentLineCount,
                SUM(RecordedAmount_S100)
                    AS PaymentLineAmount_S100,
                SUM(CASE
                    WHEN TypedSourceMatchFlag = 1
                     AND SourceEmployeeAgreementFlag = 1
                     AND PaymentEmployeeAgreementFlag = 1
                     AND RecordedAmount_S100
                         = ExpectedSourceAmount_S100
                    THEN 0 ELSE 1
                END) AS SourceExceptionCount
            FROM vw_payroll_commission_payment_line
            GROUP BY SalesCommissionPaymentID
        )
        SELECT
            p.SalesCommissionPaymentID,
            p.SalesRepEmployeeID,
            p.PeriodStartDate,
            p.PeriodEndDate,
            p.GrossAccrualAmount_S100,
            p.AdjustmentAmount_S100,
            p.NetPaymentAmount_S100,
            l.PaymentLineCount,
            l.PaymentLineAmount_S100,
            l.SourceExceptionCount,

            p.GrossAccrualAmount_S100
                - p.AdjustmentAmount_S100
                - p.NetPaymentAmount_S100
                AS HeaderDifference_S100,

            l.PaymentLineAmount_S100
                - p.NetPaymentAmount_S100
                AS LineDifference_S100,

            CASE WHEN EXISTS (
                SELECT 1
                FROM vw_payroll_register r
                WHERE r.EmployeeID = p.SalesRepEmployeeID
                  AND r.PeriodStartDate <= p.PeriodEndDate
                  AND r.PeriodEndDate >= p.PeriodStartDate
            ) THEN 1 ELSE 0
            END AS PayrollPeriodOverlapFlag

        FROM vw_payroll_commission_payment p
        LEFT JOIN lines l
          ON l.SalesCommissionPaymentID
             = p.SalesCommissionPaymentID
        """,
        ["SalesCommissionPaymentID"],
        "Commission accounting and potential payroll overlap",
    )

    # --------------------------------------------------------
    # VIEW 26: DATA QUALITY
    # --------------------------------------------------------

    add_view(
        "data_quality",
        """
        SELECT
            'PAYROLL_REGISTER_COUNT' AS Diagnostic,
            COUNT(*) AS ObservedCount
        FROM vw_payroll_register

        UNION ALL

        SELECT
            'PAYROLL_LINE_COUNT',
            COUNT(*)
        FROM vw_payroll_register_line

        UNION ALL

        SELECT
            'SUPPORTED_ZERO_EARNINGS',
            COUNT(*)
        FROM vw_payroll_line_reconciliation
        WHERE SupportedZeroEarningsFlag = 1

        UNION ALL

        SELECT
            'MISSING_PAYMENT_RECORD',
            COUNT(*)
        FROM vw_payroll_payment_reconciliation
        WHERE PaymentRecordCount = 0

        UNION ALL

        SELECT
            'PERIOD_WITHOUT_REGISTERS',
            COUNT(*)
        FROM vw_payroll_period_summary
        WHERE RegisterCount = 0

        UNION ALL

        SELECT
            'LABOR_EMPLOYEE_DISAGREEMENT',
            COUNT(*)
        FROM vw_payroll_labor_reference_reconciliation
        WHERE EmployeeAgreementFlag = 0

        UNION ALL

        SELECT
            'HISTORICAL_COST_CENTER_DISAGREEMENT',
            COUNT(*)
        FROM vw_payroll_employee_compensation
        WHERE CostCenterAgreementFlag = 0

        UNION ALL

        SELECT
            'COMMISSION_PAYROLL_PERIOD_OVERLAP',
            COUNT(*)
        FROM vw_payroll_commission_reconciliation
        WHERE PayrollPeriodOverlapFlag = 1

        UNION ALL

        SELECT
            'COMMISSION_WITHOUT_PAYROLL_PERIOD_OVERLAP',
            COUNT(*)
        FROM vw_payroll_commission_reconciliation
        WHERE PayrollPeriodOverlapFlag = 0

        UNION ALL

        SELECT
            'UNRESOLVED_EARNINGS',
            COUNT(*)
        FROM vw_payroll_line_reconciliation
        WHERE AnalyticalEarnings_S100 IS NULL

        UNION ALL

        SELECT
            'GROSS_NET_RECONCILIATION_EXCEPTION',
            COUNT(*)
        FROM vw_payroll_gross_net_reconciliation
        WHERE ReconciliationStatus <> 'EXACT'
        """,
        ["Diagnostic"],
        "Aggregate technical diagnostics",
    )

    equal("Payroll SQL definitions", len(VIEWS), 26)

# ============================================================
# 8. CREATE CONTROLLED DEVELOPMENT COPY
# ============================================================

def create_staging():

    log("[6/12] Creating controlled development copy")

    DEV_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    shutil.copy2(PRODUCTION, STAGING)

    equal(
        "Staging copy fingerprint",
        sha256(STAGING),
        BEFORE_HASHES["Production"],
    )

    connection = sqlite3.connect(STAGING)

    connection.execute("PRAGMA foreign_keys = ON")

    equal(
        "Development foreign keys enabled",
        scalar(connection, "PRAGMA foreign_keys"),
        1,
    )

    connection.execute("PRAGMA journal_mode = DELETE")

    connection.execute("BEGIN IMMEDIATE")

    return connection

# ============================================================
# 9. SQL CREATION
# ============================================================

def create_views(connection):

    log("[7/12] Creating payroll SQL views")

    for name, definition in VIEWS.items():

        connection.execute(
            f"CREATE VIEW {qi(name)} AS "
            + definition["SQL"]
        )

        # Force SQLite to resolve source columns and
        # dependent views immediately.
        connection.execute(
            f"SELECT * FROM {qi(name)} LIMIT 0"
        )

        DESIGN.append({
            "View": name,
            "Grain": "|".join(definition["Grain"]),
            "Description": definition["Description"],
            "Access_Classification":
                "RESTRICTED_PENDING_ACCESS_REVIEW",
            "Business_Approved": False,
            "Public_Release_Approved": False,
        })

        log(f"Created: {name}")

    equal("Created payroll views", len(DESIGN), 26)

# ============================================================
# 10. VIEW INVENTORY AND GRAIN VALIDATION
# ============================================================

def validate_view_grains(connection):

    log("[8/12] Validating payroll view grains")

    expected_counts = {
        "period": 79,
        "register": 8197,
        "register_line": 127572,
        "payment": 8194,
        "liability_remittance": 231,
        "employee_compensation": 8197,
        "gross_net_reconciliation": 8197,
        "employer_cost": 8197,
        "line_reconciliation": 8197,
        "hours_rate_reconciliation": 92124,
        "payment_reconciliation": 8197,
        "period_summary": 79,
        "monthly_summary": 107,
        "liability_summary": 231,
        "liability_reconciliation": 231,
        "labor_reference_reconciliation": 127572,
        "commission_rate": 8,
        "commission_accrual": 27933,
        "commission_adjustment": 637,
        "commission_payment": 196,
        "commission_payment_line": 27795,
        "commission_reconciliation": 196,
        "data_quality": 11,
    }

    for name, definition in VIEWS.items():

        quoted = qi(name)

        count = scalar(
            connection,
            f"SELECT COUNT(*) FROM {quoted}",
        )

        columns = connection.execute(
            f"PRAGMA table_info({quoted})"
        ).fetchall()

        grain = definition["Grain"]

        group_columns = ", ".join(
            qi(column) for column in grain
        )

        null_condition = " OR ".join(
            f"{qi(column)} IS NULL"
            for column in grain
        )

        nulls = scalar(
            connection,
            f"""
            SELECT COUNT(*)
            FROM {quoted}
            WHERE {null_condition}
            """,
        )

        duplicates = scalar(
            connection,
            f"""
            SELECT COUNT(*)
            FROM (
                SELECT {group_columns}
                FROM {quoted}
                GROUP BY {group_columns}
                HAVING COUNT(*) > 1
            )
            """,
        )

        equal(f"{name}: null grain keys", nulls, 0)
        equal(f"{name}: duplicate grains", duplicates, 0)

        suffix = name.removeprefix("vw_payroll_")

        if suffix in expected_counts:

            equal(
                f"{name}: expected rows",
                count,
                expected_counts[suffix],
            )

        GRAINS.append({
            "View": name,
            "Grain": "|".join(grain),
            "Rows": count,
            "Null_Grain_Keys": nulls,
            "Duplicate_Grains": duplicates,
        })

        INVENTORY.append({
            "View": name,
            "Rows": count,
            "Columns": len(columns),
            "Cells": count * len(columns),
        })

        log(f"{name}: {count:,} rows; grain PASS")

# ============================================================
# 11. ACCOUNTING AND DIAGNOSTIC VALIDATION
# ============================================================

def validate_accounting(connection):

    log("[9/12] Validating payroll accounting")

    difference_fields = (
        "GrossDifference_S100",
        "DeductionDifference_S100",
        "EmployerBenefitsDifference_S100",
        "EmployerTaxDifference_S100",
        "LineNetDifference_S100",
        "EmployerCostDifference_S100",
    )

    for field in difference_fields:

        equal(
            f"Accounting: {field}",
            scalar(connection, f"""
                SELECT COUNT(*)
                FROM vw_payroll_line_reconciliation
                WHERE {qi(field)} IS NULL
                   OR {qi(field)} <> 0
            """),
            0,
        )

    equal(
        "Gross-to-net exceptions",
        scalar(connection, """
            SELECT COUNT(*)
            FROM vw_payroll_gross_net_reconciliation
            WHERE ReconciliationStatus <> 'EXACT'
        """),
        0,
    )

    equal(
        "Supported zero earnings",
        scalar(connection, """
            SELECT COUNT(*)
            FROM vw_payroll_line_reconciliation
            WHERE SupportedZeroEarningsFlag = 1
        """),
        64,
    )

    equal(
        "Unsupported missing earnings",
        scalar(connection, """
            SELECT COUNT(*)
            FROM vw_payroll_line_reconciliation
            WHERE AnalyticalEarnings_S100 IS NULL
        """),
        0,
    )

    equal(
        "Liability reconciliation exceptions",
        scalar(connection, """
            SELECT COUNT(*)
            FROM vw_payroll_liability_reconciliation
            WHERE Difference_S100 IS NULL
               OR Difference_S100 <> 0
               OR RemittanceRecordCount <> 1
        """),
        0,
    )

    equal(
        "Commission typed source exceptions",
        scalar(connection, """
            SELECT COUNT(*)
            FROM vw_payroll_commission_payment_line
            WHERE TypedSourceMatchFlag <> 1
               OR SourceEmployeeAgreementFlag IS NOT 1
               OR PaymentEmployeeAgreementFlag IS NOT 1
               OR ExpectedSourceAmount_S100 IS NULL
               OR RecordedAmount_S100 IS NULL
               OR ExpectedSourceAmount_S100
                  <> RecordedAmount_S100
        """),
        0,
    )

    equal(
        "Commission header and line differences",
        scalar(connection, """
            SELECT COUNT(*)
            FROM vw_payroll_commission_reconciliation
            WHERE HeaderDifference_S100 IS NULL
               OR HeaderDifference_S100 <> 0
               OR LineDifference_S100 IS NULL
               OR LineDifference_S100 <> 0
               OR SourceExceptionCount IS NULL
               OR SourceExceptionCount <> 0
        """),
        0,
    )

    diagnostics = dict(
        connection.execute("""
            SELECT Diagnostic, ObservedCount
            FROM vw_payroll_data_quality
        """)
    )

    expected_diagnostics = {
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

    for name, expected in expected_diagnostics.items():

        equal(
            f"Historical diagnostic: {name}",
            diagnostics.get(name),
            expected,
        )

    # Compare commission overlap definitions explicitly.
    # Date-interval overlap is not evidence of duplicate pay.

    equal(
        "Commission overlap classification coverage",
        diagnostics[
            "COMMISSION_PAYROLL_PERIOD_OVERLAP"
        ] + diagnostics[
            "COMMISSION_WITHOUT_PAYROLL_PERIOD_OVERLAP"
        ],
        196,
    )

    # Validate all three reporting bases separately.

    base_counts = dict(
        connection.execute("""
            SELECT ReportingBasis, SUM(RegisterCount)
            FROM vw_payroll_monthly_summary
            GROUP BY ReportingBasis
        """)
    )

    equal(
        "Monthly reporting population",
        base_counts,
        {
            "PERIOD_START": 8197,
            "PERIOD_END": 8197,
            "SCHEDULED_PAY_DATE": 8197,
        },
    )

    # Reconcile additive register amounts against summaries.

    monetary_fields = (
        "GrossPay_S100",
        "NetPay_S100",
        "EmployeeWithholdings_S100",
        "EmployerPayrollTax_S100",
        "EmployerBenefits_S100",
    )

    for field in monetary_fields:

        expected = scalar(connection, f"""
            SELECT SUM({qi(field)})
            FROM vw_payroll_register
        """)

        for suffix in ("period_summary", "cost_center_summary"):

            actual = scalar(connection, f"""
                SELECT SUM({qi(field)})
                FROM {qi("vw_payroll_" + suffix)}
            """)

            equal(
                f"{suffix}: {field} reconciliation",
                actual,
                expected,
            )

        for basis in (
            "PERIOD_START",
            "PERIOD_END",
            "SCHEDULED_PAY_DATE",
        ):

            actual = connection.execute(
                f"""
                SELECT SUM({qi(field)})
                FROM vw_payroll_monthly_summary
                WHERE ReportingBasis = ?
                """,
                (basis,),
            ).fetchone()[0]

            equal(
                f"{basis}: {field} reconciliation",
                actual,
                expected,
            )

# ============================================================
# 12. PRESERVE EXISTING DATABASE OBJECTS
# ============================================================

def validate_existing_objects(
    connection,
    baseline_schema,
    baseline_fingerprints,
):

    log("[10/12] Verifying existing objects and contents")

    current = schema_registry(connection)

    added = set(current) - set(baseline_schema)

    equal(
        "New schema objects",
        added,
        {("view", name) for name in VIEWS},
    )

    for key, definition in baseline_schema.items():

        equal(
            f"Preserved schema object: {key[1]}",
            current.get(key),
            definition,
        )

    for name, expected in baseline_fingerprints.items():

        actual = content_fingerprint(
            connection,
            name,
        )

        equal(
            f"Preserved source/view contents: {name}",
            actual,
            expected,
        )

    equal(
        "Final source table count",
        sum(kind == "table" for kind, _ in current),
        85,
    )

    equal(
        "Final analytical view count",
        sum(kind == "view" for kind, _ in current),
        148,
    )

    equal(
        "Development integrity",
        scalar(connection, "PRAGMA integrity_check"),
        "ok",
    )

    equal(
        "Development foreign key violations",
        len(connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()),
        0,
    )

# ============================================================
# 13. REPORT GENERATION
# ============================================================

def generate_reports():

    log("[12/12] Generating development evidence")

    reports = [
        (
            "941_payroll_development_evidence.csv",
            EVIDENCE,
        ),
        (
            "942_payroll_development_precision.csv",
            PRECISION,
        ),
        (
            "943_payroll_development_view_inventory.csv",
            INVENTORY,
        ),
        (
            "944_payroll_development_grains.csv",
            GRAINS,
        ),
        (
            "945_payroll_development_design.csv",
            DESIGN,
        ),
        (
            "946_payroll_development_preservation.csv",
            PRESERVATION,
        ),
        (
            "947_payroll_development_controls.csv",
            CONTROLS,
        ),
        (
            "948_payroll_development_events.csv",
            EVENTS,
        ),
    ]

    for name, rows in reports:

        write_csv(name, rows)

    sql_path = (
        ARCHIVE / "949_payroll_sql_definitions.sql"
    )

    with sql_path.open("w", encoding="utf-8") as handle:

        handle.write(
            "-- Controlled payroll analytical definitions\n"
            "-- All views restricted pending access review\n\n"
        )

        for name, definition in VIEWS.items():

            handle.write(
                f"CREATE VIEW {qi(name)} AS\n"
                f"{definition['SQL']};\n\n"
            )

    REPORT_HASHES[sql_path.name] = sha256(sql_path)

# ============================================================
# 14. EXECUTION
# ============================================================

def main():

    global ERROR
    global COMMITTED
    global PUBLISHED

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False,
    )

    source = None
    development = None

    print("=" * 78)
    print("CONTROLLED PAYROLL SQL DEVELOPMENT")
    print("=" * 78)
    print(f"Run ID: {RUN_ID}")
    print(f"Version: {VERSION}")
    print("Production modifications: PROHIBITED")
    print("Business approval: NOT GRANTED")
    print("=" * 78)

    try:

        previous = verify_evidence()

        verify_databases(previous)

        source = readonly(PRODUCTION)

        source.execute("BEGIN")

        baseline_schema, baseline_fingerprints = (
            baseline_inventory(source)
        )

        validate_numeric_fields(source)

        build_views()

        development = create_staging()

        create_views(development)

        validate_view_grains(development)

        validate_accounting(development)

        validate_existing_objects(
            development,
            baseline_schema,
            baseline_fingerprints,
        )

        log("[11/12] Committing validated development transaction")

        development.commit()

        COMMITTED = True

        development.close()
        development = None

        source.rollback()
        source.close()
        source = None

        check(
            "Staging database has no active sidecars",
            no_sidecars(STAGING),
        )

        # Verify the committed database independently
        # through a fresh read-only connection.

        committed_connection = readonly(STAGING)

        try:

            equal(
                "Committed analytical view count",
                scalar(committed_connection, """
                    SELECT COUNT(*)
                    FROM sqlite_master
                    WHERE type = 'view'
                """),
                148,
            )

            equal(
                "Committed database integrity",
                scalar(
                    committed_connection,
                    "PRAGMA integrity_check",
                ),
                "ok",
            )

        finally:

            committed_connection.close()

        verify_preservation()

        check(
            "Development destination remains available",
            not DEVELOPMENT.exists(),
        )

        # Publish only the development database.
        # No production promotion is performed.

        STAGING.rename(DEVELOPMENT)

        PUBLISHED = True

    except Exception as exc:

        ERROR = f"{type(exc).__name__}: {exc}"

        log(f"EXECUTION ERROR: {ERROR}")

    finally:

        if development is not None:

            try:
                development.rollback()
                development.close()
            except Exception:
                pass

        if source is not None:

            try:
                source.rollback()
                source.close()
            except Exception:
                pass

        if BEFORE_HASHES and not PRESERVATION:

            try:
                verify_preservation()
            except Exception as exc:

                if ERROR is None:
                    ERROR = str(exc)

        # Retain unsuccessful staging databases for review.
        # Do not overwrite or automatically delete evidence.

        try:

            generate_reports()

        except Exception as exc:

            if ERROR is None:
                ERROR = f"Report generation: {exc}"

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    preserved = (
        len(PRESERVATION) == 7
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
        and COMMITTED
        and PUBLISHED
        and preserved
        and reports_verified
        and len(EVIDENCE) == 14
        and len(INVENTORY) == 26
        and len(GRAINS) == 26
        and DEVELOPMENT.is_file()
    )

    summary = {
        "Run_ID": RUN_ID,
        "Script": SCRIPT,
        "Script_Version": VERSION,
        "Previous_Run_ID": PREVIOUS_RUN,
        "Previous_Summary_SHA256": PREVIOUS_SHA256,

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Controls_Assessed": len(CONTROLS),
        "Controls_Passed": len(CONTROLS) - failed,
        "Controls_Failed": failed,

        "Numerical_Fields_Assessed": len(PRECISION),
        "Payroll_Views_Defined": len(VIEWS),
        "Payroll_Views_Validated": len(INVENTORY),
        "Payroll_Grains_Validated": len(GRAINS),

        "Payroll_Analytical_Rows": sum(
            row["Rows"] for row in INVENTORY
        ),

        "Payroll_Analytical_Columns": sum(
            row["Columns"] for row in INVENTORY
        ),

        "Payroll_Analytical_Cells": sum(
            row["Cells"] for row in INVENTORY
        ),

        "Development_Transaction_Committed": COMMITTED,
        "Development_Database_Published": PUBLISHED,

        "Development_Database_SHA256": (
            sha256(DEVELOPMENT)
            if PUBLISHED else None
        ),

        "Development_Database": (
            str(DEVELOPMENT)
            if PUBLISHED else None
        ),

        "Unpublished_Staging_Database": (
            str(STAGING)
            if STAGING.exists() else None
        ),

        "All_Protected_Databases_Unchanged": preserved,

        "Source_Data_Modifications": 0,
        "New_Foreign_Keys_Created": 0,
        "Employee_Compensation_Records_Exported": 0,
        "Employee_Personal_Records_Exported": 0,

        "Currency_Confirmed": False,
        "Monetary_Unit_Confirmed": False,
        "Full_Monetary_Precision_Certified": False,
        "Payroll_Rounding_Policy_Approved": False,
        "Overtime_Policy_Approved": False,
        "Actual_Payment_Amount_Certified": False,
        "Payroll_To_Finance_Reconciled": False,
        "Commission_Payroll_Overlap_Resolved": False,
        "Historical_Payroll_Completeness_Confirmed": False,
        "Monthly_Accounting_Basis_Approved": False,
        "Statutory_Payroll_Compliance_Certified": False,
        "Operating_System_Permissions_Verified": False,
        "Business_KPIs_Certified": 0,
        "Business_Approval_Completed": False,
        "Public_Release_Approved": False,
        "Production_Database_Promoted": False,

        "Supporting_Reports_Verified": reports_verified,

        "Payroll_SQL_Development_Passed": ready,
        "Ready_For_Script_45C1": ready,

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
        / "950_payroll_sql_development_summary.json"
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
    print("PAYROLL SQL DEVELOPMENT COMPLETION")
    print("=" * 78)

    for key, value in summary.items():

        if key != "Report_SHA256":

            print(
                f"{key.replace('_', ' ')}: {value}"
            )

    print()
    print("PAYROLL VIEW INVENTORY")

    for row in INVENTORY:

        print(
            f"{row['View']} | "
            f"Rows: {row['Rows']:,} | "
            f"Columns: {row['Columns']} | "
            f"Cells: {row['Cells']:,}"
        )

    print()
    print(f"Summary SHA256: {sha256(summary_path)}")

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

    if ready:

        print("PAYROLL SQL DEVELOPMENT PASSED.")
        print("READY FOR SCRIPT 45C1.")
        print("PRODUCTION PROMOTION NOT PERFORMED.")

        return 0

    print("PAYROLL SQL DEVELOPMENT REQUIRES REVIEW.")
    print("DO NOT PROCEED TO SCRIPT 45C1.")

    return 1

if __name__ == "__main__":
    sys.exit(main())