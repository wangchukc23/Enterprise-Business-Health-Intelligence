
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
===============================================================
Script: 45C3_payroll_sql_design_review_and_remediation.py
Version: 1.0

Purpose:
    Controlled payroll SQL design review, remediation,
    synthetic testing and full snapshot regression.

Original databases:
    Protected and unchanged.

Production promotion:
    Prohibited.

Dependencies:
    Python standard library.
===============================================================
"""

from pathlib import Path
from datetime import datetime
from itertools import zip_longest
import csv
import hashlib
import json
import math
import re
import shutil
import sqlite3
import time


# =============================================================
# 1. CONFIGURATION
# =============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DB = ROOT / "04_SQL" / "Database"
DEV = DB / "Development"
BACKUPS = DB / "Backups"

PRODUCTION = DB / "enterprise_business_health.db"

PAYROLL = DEV / "enterprise_business_health_payroll_dev.db"

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    BACKUPS
    / "Payroll_SQL_Design_Review_Runs"
    / RUN_ID
)

CANDIDATE = (
    ARCHIVE
    / "enterprise_business_health_payroll_remediated.db"
)

PREVIOUS_RUN = "20261213_060527_031250"

PREVIOUS_ARCHIVE = (
    BACKUPS
    / "Payroll_Independent_Aggregation_Validation_Runs"
    / PREVIOUS_RUN
)

SOURCE_RUN = "20261213_055554_176507"

SOURCE_ARCHIVE = (
    BACKUPS
    / "Payroll_Independent_Source_Validation_Runs"
    / SOURCE_RUN
)

DEVELOPMENT_ARCHIVE = (
    BACKUPS
    / "Payroll_SQL_Development_Runs"
    / "20261213_052601_926870"
)

ACCOUNTING_ARCHIVE = (
    BACKUPS
    / "Payroll_Accounting_Reconciliation_Runs"
    / "20261212_232402_727928"
)

PREVIOUS_SHA256 = (
    "81D7A2875ACECBE50DCFFC1397B521416"
    "5B54ADA191B91083E67085A8EEA3813"
)

SOURCE_SHA256 = (
    "0519228BBB9AE2A9550F72F4474F7CED"
    "23BC980DAD9DCE6279B5EFF50E5AE4CD"
)

DEVELOPMENT_SHA256 = (
    "8A418BED0D0C48C81B27137496B6C44"
    "D34B4939549ACF3A70B4D7CDA5739A8A5"
)

ACCOUNTING_SHA256 = (
    "393462A8A1D5874B19D795F862CCE206"
    "76B40D3FC72DFCF29A5B1B4C8961A0AC"
)

SQL_SHA256 = (
    "E1F15AB713E51388142359923175C807"
    "81C173BAB85E4565C13DCD56E0A09F65"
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

CONTROLS = []
EVENTS = []
EVIDENCE = []
DESIGN = []
TESTS = []
REGRESSION = []
OVERLAP = []
PRESERVATION = []
GOVERNANCE = []
SOURCE_REGRESSION = []

BEFORE = {}
EVIDENCE_BEFORE = {}


# =============================================================
# 2. GENERAL UTILITIES
# =============================================================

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
        raise RuntimeError(
            f"Control failed: {name}"
        )

    return passed


def test(name, expected, actual):
    passed = control(
        f"Synthetic test: {name}",
        expected,
        actual,
        fatal=False,
    )

    TESTS.append({
        "Test": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL",
    })


def read_csv(path):
    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as handle:
        return list(csv.DictReader(handle))


def write_csv(path, rows):
    if not rows:
        path.write_text(
            "No_Records\n",
            encoding="utf-8-sig",
        )
        return

    fields = list(rows[0])

    for row in rows:
        for field in row:
            if field not in fields:
                fields.append(field)

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=fields,
        )

        writer.writeheader()
        writer.writerows(rows)


def identifier(name):
    return '"' + name.replace('"', '""') + '"'


def readonly(path):
    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True,
    )

    connection.execute("PRAGMA query_only = ON")

    return connection


def authenticate(path, expected):
    actual = sha256(path)

    control(
        f"Evidence SHA256: {path.name}",
        expected,
        actual,
    )

    EVIDENCE_BEFORE[path] = actual

    EVIDENCE.append({
        "File": path.name,
        "Expected_SHA256": expected,
        "Actual_SHA256": actual,
        "Verified": True,
    })


def authenticate_run(folder, filename, expected):
    path = folder / filename

    authenticate(path, expected)

    summary = json.loads(
        path.read_text(encoding="utf-8-sig")
    )

    for filename, fingerprint in (
        summary["Report_SHA256"].items()
    ):
        control(
            "Safe historical filename",
            filename,
            Path(filename).name,
        )

        authenticate(
            folder / filename,
            fingerprint,
        )

    return summary


def scalar(connection, sql):
    return connection.execute(sql).fetchone()[0]


def replace_once(text, old, new, description):
    control(
        f"SQL replacement occurrence: {description}",
        1,
        text.count(old),
    )

    return text.replace(old, new, 1)


def normalized_sql(sql):
    return sql.strip().rstrip(";").strip()


# =============================================================
# 3. HISTORICAL EVIDENCE
# =============================================================

def verify_history():
    previous = authenticate_run(
        PREVIOUS_ARCHIVE,
        "971_payroll_independent_aggregation_summary.json",
        PREVIOUS_SHA256,
    )

    source = authenticate_run(
        SOURCE_ARCHIVE,
        "960_payroll_independent_source_summary.json",
        SOURCE_SHA256,
    )

    development = authenticate_run(
        DEVELOPMENT_ARCHIVE,
        "950_payroll_sql_development_summary.json",
        DEVELOPMENT_SHA256,
    )

    accounting = authenticate_run(
        ACCOUNTING_ARCHIVE,
        "926_payroll_accounting_reconciliation_summary.json",
        ACCOUNTING_SHA256,
    )

    required = {
        "Run_ID": PREVIOUS_RUN,
        "Controls_Assessed": 465,
        "Controls_Passed": 465,
        "Controls_Failed": 0,
        "Combined_Independent_Views": 26,
        "Combined_Independent_Columns": 278,
        "Combined_Independent_Cell_Comparisons": 5237139,
        "Supplementary_Cell_Differences": 0,
        "Aggregation_Benchmarks_Passed": 35,
        "Full_Independent_Column_Coverage": True,
        "All_Protected_Databases_Unchanged": True,
        "Independent_Aggregation_Validation_Passed": True,
        "Ready_For_SQL_Design_Review": True,
        "Production_Database_Promoted": False,
        "Execution_Error": None,
    }

    for field, expected in required.items():
        control(
            f"45C2 prerequisite: {field}",
            expected,
            previous.get(field),
        )

    control(
        "45C1 independent validation passed",
        True,
        source["Independent_Source_Validation_Passed"],
    )

    control(
        "45B SQL development passed",
        True,
        development["Payroll_SQL_Development_Passed"],
    )

    control(
        "45A3 failed controls",
        0,
        accounting["Controls_Failed"],
    )

    control(
        "45A3 historical accounting evidence preserved",
        None,
        accounting["Execution_Error"],
    )

    return previous


# =============================================================
# 4. DATABASE PROTECTION
# =============================================================

def protect_databases():
    historical = read_csv(
        PREVIOUS_ARCHIVE
        / "968_payroll_aggregation_preservation.csv"
    )

    expected = {
        row["Database"]: row["After_SHA256"]
        for row in historical
    }

    control(
        "Protected database registry",
        set(DATABASES),
        set(expected),
    )

    for name, path in DATABASES.items():
        control(
            f"Database exists: {name}",
            True,
            path.is_file(),
        )

        for suffix in ("-wal", "-journal"):
            control(
                f"No active sidecar: {name} {suffix}",
                False,
                Path(str(path) + suffix).exists(),
            )

        actual = sha256(path)

        BEFORE[name] = actual

        control(
            f"Registered fingerprint: {name}",
            expected[name],
            actual,
        )


# =============================================================
# 5. EXACT SQL DEFINITION REGISTRY
# =============================================================

def load_definitions(connection):
    path = (
        DEVELOPMENT_ARCHIVE
        / "949_payroll_sql_definitions.sql"
    )

    control(
        "Registered SQL artifact fingerprint",
        SQL_SHA256,
        sha256(path),
    )

    text = path.read_text(encoding="utf-8-sig")

    matches = list(
        re.finditer(
            r'CREATE VIEW "(vw_payroll_[a-z_]+)" AS',
            text,
        )
    )

    definitions = {}

    for index, match in enumerate(matches):
        end = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(text)
        )

        definitions[match.group(1)] = normalized_sql(
            text[match.start():end]
        )

    control(
        "Registered payroll SQL definitions",
        26,
        len(definitions),
    )

    actual = dict(
        connection.execute("""
            SELECT name, sql
            FROM sqlite_master
            WHERE type = 'view'
              AND name LIKE 'vw_payroll_%'
        """)
    )

    control(
        "Existing payroll view registry",
        set(definitions),
        set(actual),
    )

    for name, sql in definitions.items():
        control(
            f"Existing definition agreement: {name}",
            normalized_sql(sql),
            normalized_sql(actual[name]),
        )

    return definitions


# =============================================================
# 6. STRICT MONETARY AGGREGATION
# =============================================================

def strict_sum(expression):
    expression = expression.strip()

    return (
        "CASE WHEN COUNT(*) = COUNT("
        + expression
        + ") THEN SUM("
        + expression
        + ") ELSE NULL END"
    )


def replace_monetary_sums(sql):
    """
    Replace ordinary SUM expressions only in explicitly
    selected monetary aggregate views.

    All existing output aliases are retained.
    """

    pattern = re.compile(
        r"SUM\(\s*"
        r"((?:r\.)?[A-Za-z_][A-Za-z0-9_]*_S100"
        r"(?:\s*\+\s*"
        r"(?:r\.)?[A-Za-z_][A-Za-z0-9_]*_S100)*)"
        r"\s*\)",
        flags=re.MULTILINE,
    )

    updated, count = pattern.subn(
        lambda match: strict_sum(match.group(1)),
        sql,
    )

    return updated, count


# =============================================================
# 7. CONTROLLED SQL REMEDIATION
# =============================================================

def remediate_definitions(original):
    updated = dict(original)

    # DR01: Commission source-line agreement.

    name = "vw_payroll_commission_reconciliation"

    updated[name] = replace_once(
        updated[name],
        "WHEN TypedSourceMatchFlag = 1",
        (
            "WHEN TypedSourceMatchFlag = 1\n"
            "                     "
            "AND SourceLineAgreementFlag = 1"
        ),
        "Commission source-line agreement",
    )

    DESIGN.append({
        "Review_ID": "DR01",
        "View": name,
        "Treatment":
            "Source-line agreement added to exception logic",
        "Modified": True,
    })

    # DR02: Missing recorded amount.

    name = "vw_payroll_hours_rate_reconciliation"

    updated[name] = replace_once(
        updated[name],
        "OR RecordedRate_S100 IS NULL",
        (
            "OR RecordedRate_S100 IS NULL\n"
            "                  "
            "OR RecordedAmount_S100 IS NULL"
        ),
        "Hours-rate missing recorded amount",
    )

    DESIGN.append({
        "Review_ID": "DR02",
        "View": name,
        "Treatment":
            "Missing recorded amount classified as missing input",
        "Modified": True,
    })

    # DR03: Bidirectional liability reconciliation.

    name = "vw_payroll_liability_reconciliation"

    updated[name] = (
        updated[name]
        + """

        UNION ALL

        SELECT
            s.PayrollPeriodID,
            s.LiabilityType,
            NULL AS ExpectedAmount_S100,
            s.RecordedRemittance_S100,
            s.RemittanceRecordCount,
            NULL AS Difference_S100
        FROM vw_payroll_liability_summary s
        WHERE NOT EXISTS (
            SELECT 1
            FROM expected e
            WHERE e.PayrollPeriodID = s.PayrollPeriodID
              AND e.LiabilityType = s.LiabilityType
        )
        """
    )

    DESIGN.append({
        "Review_ID": "DR03",
        "View": name,
        "Treatment":
            "Unexpected remittance keys retained",
        "Modified": True,
    })

    # DR04: Strict monetary aggregation.

    aggregate_views = {
        "vw_payroll_line_type_summary": 1,
        "vw_payroll_period_summary": 6,
        "vw_payroll_cost_center_summary": 6,
        "vw_payroll_monthly_summary": 6,
        "vw_payroll_liability_summary": 1,
        "vw_payroll_liability_reconciliation": 3,
        "vw_payroll_commission_reconciliation": 1,
    }

    for name, expected_count in aggregate_views.items():
        updated[name], count = replace_monetary_sums(
            updated[name]
        )

        control(
            f"Strict monetary expressions: {name}",
            expected_count,
            count,
        )

        DESIGN.append({
            "Review_ID": "DR04",
            "View": name,
            "Treatment":
                "Incomplete monetary totals return NULL",
            "Modified": True,
            "Expressions_Modified": count,
        })

    # DR07: Category-specific missing line amounts.

    name = "vw_payroll_line_reconciliation"

    categories = {
        "Benefits Deduction": "EmployeeBenefits_S100",
        "Employee Tax Withholding": "EmployeeTax_S100",
        "Employer Benefits": "LineEmployerBenefits_S100",
        "Employer Payroll Tax": "LineEmployerTax_S100",
    }

    for category, alias in categories.items():
        pattern = re.compile(
            r"SUM\(CASE WHEN LineType =\s*'"
            + re.escape(category)
            + r"'\s*THEN RecordedAmount_S100 END\)"
            + r"\s*AS "
            + alias
        )

        replacement = f"""
            CASE
                WHEN SUM(
                    CASE WHEN LineType = '{category}'
                          AND RecordedAmount_S100 IS NULL
                         THEN 1 ELSE 0 END
                ) = 0
                THEN SUM(
                    CASE WHEN LineType = '{category}'
                         THEN RecordedAmount_S100 END
                )
                ELSE NULL
            END AS {alias}
        """

        updated[name], count = pattern.subn(
            lambda match: replacement,
            updated[name],
        )

        control(
            f"Strict line category: {category}",
            1,
            count,
        )

    DESIGN.append({
        "Review_ID": "DR07",
        "View": name,
        "Treatment":
            "Partial deduction and contribution totals suppressed",
        "Modified": True,
        "Expressions_Modified": 4,
    })

    changed = {
        name
        for name in original
        if normalized_sql(original[name])
        != normalized_sql(updated[name])
    }

    expected_changed = {
        "vw_payroll_commission_reconciliation",
        "vw_payroll_hours_rate_reconciliation",
        "vw_payroll_liability_reconciliation",
        "vw_payroll_line_type_summary",
        "vw_payroll_period_summary",
        "vw_payroll_cost_center_summary",
        "vw_payroll_monthly_summary",
        "vw_payroll_liability_summary",
        "vw_payroll_line_reconciliation",
    }

    control(
        "Controlled modified view registry",
        expected_changed,
        changed,
    )

    control(
        "Unmodified payroll definitions",
        17,
        len(original) - len(changed),
    )

    return updated, changed


# =============================================================
# 8. SQL FIXTURE UTILITIES
# =============================================================

def fixture(definitions, target, statements):
    """
    Execute the actual remediated view definition against
    isolated in-memory dependency fixtures.
    """

    connection = sqlite3.connect(":memory:")

    try:
        connection.executescript(statements)

        connection.execute(definitions[target])

        return connection

    except Exception:
        connection.close()
        raise


# =============================================================
# 9. SYNTHETIC HOURS-RATE TESTS
# =============================================================

def test_hours_rate(definitions):
    connection = fixture(
        definitions,
        "vw_payroll_hours_rate_reconciliation",
        """
        CREATE TABLE vw_payroll_register_line (
            PayrollRegisterLineID INTEGER,
            PayrollRegisterID INTEGER,
            LineType TEXT,
            RecordedHours REAL,
            RecordedRate_S100 INTEGER,
            RecordedAmount_S100 INTEGER
        );

        INSERT INTO vw_payroll_register_line VALUES
            (1,1,'Regular Earnings',8,1000,8000),
            (2,1,'Regular Earnings',NULL,1000,8000),
            (3,1,'Regular Earnings',8,NULL,8000),
            (4,1,'Regular Earnings',8,1000,NULL),
            (5,1,'Overtime Earnings',2,1500,3000),
            (6,1,'Regular Earnings',0,1000,0),
            (7,1,'Salary Earnings',NULL,NULL,5000);
        """,
    )

    try:
        rows = connection.execute("""
            SELECT
                PayrollRegisterLineID,
                DiagnosticStatus,
                DiagnosticDifference_S100
            FROM vw_payroll_hours_rate_reconciliation
            ORDER BY PayrollRegisterLineID
        """).fetchall()

        expected = [
            (1, "DIAGNOSTIC_ONLY", 0),
            (2, "MISSING_INPUT", None),
            (3, "MISSING_INPUT", None),
            (4, "MISSING_INPUT", None),
            (5, "DIAGNOSTIC_ONLY", 0),
            (6, "DIAGNOSTIC_ONLY", 0),
        ]

        test(
            "Hours-rate complete, missing and zero inputs",
            expected,
            rows,
        )

        test(
            "Salary lines excluded from hours-rate diagnostic",
            6,
            len(rows),
        )

    finally:
        connection.close()


# =============================================================
# 10. SYNTHETIC COMMISSION TESTS
# =============================================================

def test_commission(definitions):
    connection = fixture(
        definitions,
        "vw_payroll_commission_reconciliation",
        """
        CREATE TABLE vw_payroll_commission_payment_line (
            SalesCommissionPaymentID INTEGER,
            RecordedAmount_S100 INTEGER,
            ExpectedSourceAmount_S100 INTEGER,
            TypedSourceMatchFlag INTEGER,
            SourceLineAgreementFlag INTEGER,
            SourceEmployeeAgreementFlag INTEGER,
            PaymentEmployeeAgreementFlag INTEGER
        );

        CREATE TABLE vw_payroll_commission_payment (
            SalesCommissionPaymentID INTEGER,
            SalesRepEmployeeID INTEGER,
            PeriodStartDate TEXT,
            PeriodEndDate TEXT,
            GrossAccrualAmount_S100 INTEGER,
            AdjustmentAmount_S100 INTEGER,
            NetPaymentAmount_S100 INTEGER
        );

        CREATE TABLE vw_payroll_register (
            EmployeeID INTEGER,
            PeriodStartDate TEXT,
            PeriodEndDate TEXT
        );

        INSERT INTO vw_payroll_commission_payment VALUES
            (1,1,'2026-01-01','2026-01-31',1000,0,1000),
            (2,1,'2026-01-01','2026-01-31',1000,0,1000),
            (3,2,'2026-01-01','2026-01-31',1000,0,1000),
            (4,1,'2026-01-01','2026-01-31',1000,0,1000);

        INSERT INTO vw_payroll_register VALUES
            (1,'2026-01-15','2026-01-28');

        INSERT INTO vw_payroll_commission_payment_line VALUES
            (1,1000,1000,1,1,1,1),
            (2,1000,1000,1,0,1,1),
            (3,1000,1000,1,NULL,1,1),
            (4,1000,1000,1,1,1,1),
            (4,NULL,0,1,1,1,1);
        """,
    )

    try:
        rows = connection.execute("""
            SELECT
                SalesCommissionPaymentID,
                SourceExceptionCount,
                PaymentLineAmount_S100,
                PayrollPeriodOverlapFlag
            FROM vw_payroll_commission_reconciliation
            ORDER BY SalesCommissionPaymentID
        """).fetchall()

        test(
            "Commission source-line and missing amount controls",
            [
                (1, 0, 1000, 1),
                (2, 1, 1000, 1),
                (3, 1, 1000, 0),
                (4, 1, None, 1),
            ],
            rows,
        )

        test(
            "Commission employee-specific overlap",
            3,
            sum(row[3] for row in rows),
        )

    finally:
        connection.close()


# =============================================================
# 11. SYNTHETIC LIABILITY TESTS
# =============================================================

def test_liability(definitions):
    connection = sqlite3.connect(":memory:")

    try:
        connection.executescript("""
            CREATE TABLE vw_payroll_line_reconciliation (
                PayrollPeriodID INTEGER,
                EmployeeTax_S100 INTEGER,
                LineEmployerTax_S100 INTEGER,
                EmployeeBenefits_S100 INTEGER,
                LineEmployerBenefits_S100 INTEGER
            );

            CREATE TABLE vw_payroll_liability_remittance (
                PayrollPeriodID INTEGER,
                LiabilityType TEXT,
                RecordedRemittance_S100 INTEGER
            );

            INSERT INTO vw_payroll_line_reconciliation VALUES
                (1,100,200,30,40),
                (2,100,200,30,40),
                (2,NULL,200,30,40);

            INSERT INTO vw_payroll_liability_remittance VALUES
                (1,'Employee Tax Withholding',100),
                (1,'Employer Payroll Tax',200),
                (3,'Unexpected Liability',500),
                (2,'Employee Tax Withholding',100),
                (2,'Employee Tax Withholding',NULL);
        """)

        connection.execute(
            definitions["vw_payroll_liability_summary"]
        )

        connection.execute(
            definitions["vw_payroll_liability_reconciliation"]
        )

        unexpected = connection.execute("""
            SELECT
                ExpectedAmount_S100,
                RecordedRemittance_S100,
                RemittanceRecordCount,
                Difference_S100
            FROM vw_payroll_liability_reconciliation
            WHERE PayrollPeriodID = 3
        """).fetchone()

        test(
            "Unexpected remittance retained",
            (None, 500, 1, None),
            unexpected,
        )

        missing = connection.execute("""
            SELECT
                ExpectedAmount_S100,
                RecordedRemittance_S100,
                Difference_S100
            FROM vw_payroll_liability_reconciliation
            WHERE PayrollPeriodID = 1
              AND LiabilityType =
                  'Benefits and Other Deductions'
        """).fetchone()

        test(
            "Expected liability without remittance retained",
            (70, None, None),
            missing,
        )

        partial = connection.execute("""
            SELECT
                ExpectedAmount_S100,
                RecordedRemittance_S100,
                Difference_S100
            FROM vw_payroll_liability_reconciliation
            WHERE PayrollPeriodID = 2
              AND LiabilityType =
                  'Employee Tax Withholding'
        """).fetchone()

        test(
            "Incomplete liability totals suppressed",
            (None, None, None),
            partial,
        )

        test(
            "Complete liability reconciliation",
            0,
            scalar(connection, """
                SELECT Difference_S100
                FROM vw_payroll_liability_reconciliation
                WHERE PayrollPeriodID = 1
                  AND LiabilityType =
                      'Employee Tax Withholding'
            """),
        )

        test(
            "Bidirectional liability key coverage",
            7,
            scalar(connection, """
                SELECT COUNT(*)
                FROM vw_payroll_liability_reconciliation
            """),
        )

    finally:
        connection.close()


# =============================================================
# 12. SYNTHETIC MONETARY AGGREGATION TESTS
# =============================================================

def test_register_aggregations(definitions):
    connection = sqlite3.connect(":memory:")

    try:
        connection.executescript("""
            CREATE TABLE vw_payroll_period (
                PayrollPeriodID INTEGER,
                PeriodStartDate TEXT,
                PeriodEndDate TEXT,
                ScheduledPayDate TEXT,
                PeriodStatus TEXT
            );

            CREATE TABLE vw_payroll_register (
                PayrollRegisterID INTEGER,
                PayrollPeriodID INTEGER,
                EmployeeID INTEGER,
                HistoricalCostCenterID INTEGER,
                StartMonth TEXT,
                EndMonth TEXT,
                ScheduledPayMonth TEXT,
                GrossPay_S100 INTEGER,
                EmployeeWithholdings_S100 INTEGER,
                NetPay_S100 INTEGER,
                EmployerPayrollTax_S100 INTEGER,
                EmployerBenefits_S100 INTEGER
            );

            CREATE TABLE CostCenter (
                CostCenterID INTEGER,
                CostCenterName TEXT
            );

            INSERT INTO CostCenter VALUES
                (1,'Synthetic Center');

            INSERT INTO vw_payroll_period VALUES
                (1,'2026-01-01','2026-01-14',
                   '2026-02-01','Closed'),
                (2,'2026-03-01','2026-03-14',
                   '2026-03-20','Open'),
                (3,'2026-04-01','2026-04-14',
                   '2026-04-20','Closed');

            INSERT INTO vw_payroll_register VALUES
                (1,1,1,1,'2026-01','2026-01',
                    '2026-02',1000,100,900,50,25),

                (2,1,2,1,'2026-01','2026-01',
                    '2026-02',NULL,100,900,50,25),

                (3,3,1,1,'2026-04','2026-04',
                    '2026-04',0,0,0,0,0);
        """)

        for name in (
            "vw_payroll_period_summary",
            "vw_payroll_cost_center_summary",
            "vw_payroll_monthly_summary",
        ):
            connection.execute(definitions[name])

        period = connection.execute("""
            SELECT
                GrossPay_S100,
                EmployeeWithholdings_S100,
                DerivedEmployerCost_S100
            FROM vw_payroll_period_summary
            WHERE PayrollPeriodID = 1
        """).fetchone()

        test(
            "Period incomplete monetary inputs",
            (None, 200, None),
            period,
        )

        empty = connection.execute("""
            SELECT
                RegisterCount,
                GrossPay_S100,
                DerivedEmployerCost_S100
            FROM vw_payroll_period_summary
            WHERE PayrollPeriodID = 2
        """).fetchone()

        test(
            "Empty period preserves NULL",
            (0, None, None),
            empty,
        )

        zero = connection.execute("""
            SELECT
                GrossPay_S100,
                DerivedEmployerCost_S100
            FROM vw_payroll_period_summary
            WHERE PayrollPeriodID = 3
        """).fetchone()

        test(
            "Complete genuine zero preserved",
            (0, 0),
            zero,
        )

        test(
            "Cost center incomplete monetary input",
            None,
            scalar(connection, """
                SELECT GrossPay_S100
                FROM vw_payroll_cost_center_summary
                WHERE PayrollPeriodID = 1
            """),
        )

        for basis in (
            "PERIOD_START",
            "PERIOD_END",
            "SCHEDULED_PAY_DATE",
        ):
            test(
                f"Monthly register coverage: {basis}",
                3,
                scalar(connection, f"""
                    SELECT SUM(RegisterCount)
                    FROM vw_payroll_monthly_summary
                    WHERE ReportingBasis = '{basis}'
                """),
            )

        test(
            "Monthly incomplete gross suppressed",
            None,
            scalar(connection, """
                SELECT GrossPay_S100
                FROM vw_payroll_monthly_summary
                WHERE ReportingBasis = 'PERIOD_START'
                  AND ReportingMonth = '2026-01'
            """),
        )

    finally:
        connection.close()


# =============================================================
# 13. SYNTHETIC LINE RECONCILIATION
# =============================================================

def test_line_reconciliation(definitions):
    connection = sqlite3.connect(":memory:")

    try:
        connection.executescript("""
            CREATE TABLE vw_payroll_register (
                PayrollRegisterID INTEGER,
                PayrollPeriodID INTEGER,
                GrossPay_S100 INTEGER,
                EmployeeWithholdings_S100 INTEGER,
                EmployerPayrollTax_S100 INTEGER,
                EmployerBenefits_S100 INTEGER,
                NetPay_S100 INTEGER
            );

            CREATE TABLE vw_payroll_register_line (
                PayrollRegisterID INTEGER,
                LineType TEXT,
                RecordedAmount_S100 INTEGER
            );

            INSERT INTO vw_payroll_register VALUES
                (1,1,0,0,0,0,0),
                (2,1,1000,100,50,25,900),
                (3,1,0,0,0,0,0);

            INSERT INTO vw_payroll_register_line VALUES
                (1,'Benefits Deduction',0),
                (1,'Employee Tax Withholding',0),
                (1,'Employer Benefits',0),
                (1,'Employer Payroll Tax',0),

                (2,'Regular Earnings',1000),
                (2,'Benefits Deduction',50),
                (2,'Benefits Deduction',NULL),
                (2,'Employee Tax Withholding',50),
                (2,'Employer Benefits',25),
                (2,'Employer Payroll Tax',50);
        """)

        connection.execute(
            definitions["vw_payroll_line_reconciliation"]
        )

        connection.execute(
            definitions["vw_payroll_line_type_summary"]
        )

        test(
            "Supported zero earnings preserved",
            (1, 0),
            connection.execute("""
                SELECT
                    SupportedZeroEarningsFlag,
                    AnalyticalEarnings_S100
                FROM vw_payroll_line_reconciliation
                WHERE PayrollRegisterID = 1
            """).fetchone(),
        )

        test(
            "Partial deduction amount suppressed",
            (None, None, None),
            connection.execute("""
                SELECT
                    EmployeeBenefits_S100,
                    LineDeductions_S100,
                    DeductionDifference_S100
                FROM vw_payroll_line_reconciliation
                WHERE PayrollRegisterID = 2
            """).fetchone(),
        )

        test(
            "No source lines not treated as supported zero",
            (0, None),
            connection.execute("""
                SELECT
                    SupportedZeroEarningsFlag,
                    AnalyticalEarnings_S100
                FROM vw_payroll_line_reconciliation
                WHERE PayrollRegisterID = 3
            """).fetchone(),
        )

        test(
            "Line summary partial amount suppressed",
            (3, 2, None),
            connection.execute("""
                SELECT
                    LineCount,
                    ValidAmountCount,
                    RecordedAmount_S100
                FROM vw_payroll_line_type_summary
                WHERE LineType = 'Benefits Deduction'
            """).fetchone(),
        )

    finally:
        connection.close()


def run_synthetic_tests(definitions):
    test_hours_rate(definitions)
    test_commission(definitions)
    test_liability(definitions)
    test_register_aggregations(definitions)
    test_line_reconciliation(definitions)

    control(
        "Synthetic test registry",
        21,
        len(TESTS),
    )

    control(
        "Synthetic test failures",
        0,
        sum(
            row["Status"] != "PASS"
            for row in TESTS
        ),
    )


# =============================================================
# 14. COMMISSION OVERLAP INVESTIGATION
# =============================================================

def investigate_overlap(connection):
    historical = read_csv(
        ACCOUNTING_ARCHIVE
        / "918_payroll_commission_source_reconciliation.csv"
    )

    historical_row = next(
        row for row in historical
        if row["Formula"]
        == "COMMISSION_PAYROLL_TEMPORAL_OVERLAP"
    )

    historical_count = int(
        historical_row["PayrollEmployeePeriodOverlap"]
    )

    control(
        "Historical commission overlap count",
        190,
        historical_count,
    )

    conditions = {
        "CALENDAR_INTERVAL_OVERLAP": """
            r.PeriodStartDate <= p.PeriodEndDate
            AND r.PeriodEndDate >= p.PeriodStartDate
        """,

        "EMPLOYEE_INTERVAL_OVERLAP": """
            r.EmployeeID = p.SalesRepEmployeeID
            AND r.PeriodStartDate <= p.PeriodEndDate
            AND r.PeriodEndDate >= p.PeriodStartDate
        """,

        "EMPLOYEE_PERIOD_CONTAINED": """
            r.EmployeeID = p.SalesRepEmployeeID
            AND r.PeriodStartDate >= p.PeriodStartDate
            AND r.PeriodEndDate <= p.PeriodEndDate
        """,

        "EMPLOYEE_PAYMENT_DATE_WITHIN_PERIOD": """
            r.EmployeeID = p.SalesRepEmployeeID
            AND p.PaymentDate >= r.PeriodStartDate
            AND p.PaymentDate <= r.PeriodEndDate
        """,

        "EMPLOYEE_SCHEDULED_PAY_DATE_WITHIN_INTERVAL": """
            r.EmployeeID = p.SalesRepEmployeeID
            AND r.ScheduledPayDate >= p.PeriodStartDate
            AND r.ScheduledPayDate <= p.PeriodEndDate
        """,

        "EMPLOYEE_EXACT_INTERVAL": """
            r.EmployeeID = p.SalesRepEmployeeID
            AND r.PeriodStartDate = p.PeriodStartDate
            AND r.PeriodEndDate = p.PeriodEndDate
        """,
    }

    total = scalar(connection, """
        SELECT COUNT(*)
        FROM vw_payroll_commission_payment
    """)

    OVERLAP.append({
        "Definition": "HISTORICAL_45A3_REPORTED",
        "Total_Payments": total,
        "Overlap_Count": historical_count,
        "Without_Overlap": total - historical_count,
        "Matches_Historical_Count": True,
        "Historical_Logic_Confirmed": False,
    })

    for name, condition in conditions.items():
        count = scalar(connection, f"""
            SELECT COUNT(*)
            FROM vw_payroll_commission_payment p
            WHERE EXISTS (
                SELECT 1
                FROM vw_payroll_register r
                WHERE {condition}
            )
        """)

        OVERLAP.append({
            "Definition": name,
            "Total_Payments": total,
            "Overlap_Count": count,
            "Without_Overlap": total - count,
            "Matches_Historical_Count":
                count == historical_count,
            "Historical_Logic_Confirmed": False,
        })

        if name == "EMPLOYEE_INTERVAL_OVERLAP":
            control(
                "Implemented employee interval overlap",
                196,
                count,
            )

    # Matching a historical count does not establish that
    # the historical script used the same relationship.

    DESIGN.append({
        "Review_ID": "DR05",
        "View": "vw_payroll_commission_reconciliation",
        "Treatment":
            "Alternative overlap definitions assessed; "
            "historical algorithm remains unconfirmed",
        "Modified": False,
    })


# =============================================================
# 15. CONTROLLED REMEDIATION DATABASE
# =============================================================

def create_candidate(original, updated, changed):
    control(
        "Candidate database does not already exist",
        False,
        CANDIDATE.exists(),
    )

    shutil.copy2(PAYROLL, CANDIDATE)

    control(
        "Candidate initial fingerprint",
        BEFORE["Payroll Development"],
        sha256(CANDIDATE),
    )

    connection = sqlite3.connect(CANDIDATE)

    try:
        connection.execute("PRAGMA foreign_keys = ON")

        connection.execute("BEGIN IMMEDIATE")

        # Drop only the registered modified views.
        for name in reversed(list(original)):
            if name in changed:
                connection.execute(
                    "DROP VIEW " + identifier(name)
                )

        # Recreate in original dependency order.
        for name in original:
            if name in changed:
                connection.execute(updated[name])

        actual = dict(
            connection.execute("""
                SELECT name, sql
                FROM sqlite_master
                WHERE type = 'view'
                  AND name LIKE 'vw_payroll_%'
            """)
        )

        control(
            "Candidate payroll view registry",
            set(updated),
            set(actual),
        )

        for name in updated:
            control(
                f"Candidate definition: {name}",
                normalized_sql(updated[name]),
                normalized_sql(actual[name]),
            )

        control(
            "Candidate integrity check",
            [("ok",)],
            connection.execute(
                "PRAGMA integrity_check"
            ).fetchall(),
        )

        control(
            "Candidate foreign key violations",
            0,
            len(connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()),
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =============================================================
# 16. COMPLETE SNAPSHOT REGRESSION
# =============================================================

def values_equal(first, second):
    if first is None or second is None:
        return first is None and second is None

    if type(first) is not type(second):
        return False

    if isinstance(first, float):
        return math.isclose(
            first,
            second,
            abs_tol=ABS_TOL,
            rel_tol=REL_TOL,
        )

    return first == second


def compare_payroll_views(original, candidate):
    inventory = read_csv(
        DEVELOPMENT_ARCHIVE
        / "943_payroll_development_view_inventory.csv"
    )

    grains = {
        row["View"]: row["Grain"].split("|")
        for row in read_csv(
            DEVELOPMENT_ARCHIVE
            / "944_payroll_development_grains.csv"
        )
    }

    for item in inventory:
        name = item["View"]

        keys = grains[name]

        order = ", ".join(
            identifier(key)
            for key in keys
        )

        sql = (
            "SELECT * FROM "
            + identifier(name)
            + " ORDER BY "
            + order
        )

        old_cursor = original.execute(sql)
        new_cursor = candidate.execute(sql)

        old_columns = [
            field[0]
            for field in old_cursor.description
        ]

        new_columns = [
            field[0]
            for field in new_cursor.description
        ]

        control(
            f"Regression schema: {name}",
            old_columns,
            new_columns,
        )

        key_positions = [
            old_columns.index(key)
            for key in keys
        ]

        rows = 0
        cells = 0
        differences = 0
        old_nulls = 0
        new_nulls = 0
        null_keys = 0
        duplicate_keys = 0

        seen = set()

        for first, second in zip_longest(
            old_cursor,
            new_cursor,
        ):
            if first is None or second is None:
                raise RuntimeError(
                    f"Regression row count mismatch: {name}"
                )

            old_key = tuple(
                first[index]
                for index in key_positions
            )

            new_key = tuple(
                second[index]
                for index in key_positions
            )

            if old_key != new_key:
                raise RuntimeError(
                    f"Regression key mismatch: {name}"
                )

            null_keys += int(
                any(value is None for value in new_key)
            )

            duplicate_keys += int(new_key in seen)

            seen.add(new_key)

            rows += 1

            for old_value, new_value in zip(first, second):
                cells += 1

                old_nulls += int(old_value is None)
                new_nulls += int(new_value is None)

                differences += int(
                    not values_equal(old_value, new_value)
                )

        control(
            f"Regression rows: {name}",
            int(item["Rows"]),
            rows,
        )

        control(
            f"Regression columns: {name}",
            int(item["Columns"]),
            len(new_columns),
        )

        control(
            f"Regression cells: {name}",
            int(item["Cells"]),
            cells,
        )

        control(
            f"Regression differences: {name}",
            0,
            differences,
            fatal=False,
        )

        control(
            f"Regression NULL preservation: {name}",
            old_nulls,
            new_nulls,
            fatal=False,
        )

        control(
            f"Regression NULL keys: {name}",
            0,
            null_keys,
        )

        control(
            f"Regression duplicate keys: {name}",
            0,
            duplicate_keys,
        )

        REGRESSION.append({
            "View": name,
            "Rows": rows,
            "Columns": len(new_columns),
            "Cell_Comparisons": cells,
            "Differences": differences,
            "Original_NULLs": old_nulls,
            "Candidate_NULLs": new_nulls,
            "Null_Keys": null_keys,
            "Duplicate_Keys": duplicate_keys,
        })

        log(
            f"{name}: {rows:,} rows; "
            f"{cells:,} cells; "
            f"{differences} differences"
        )

    control(
        "Regression views",
        26,
        len(REGRESSION),
    )

    control(
        "Regression analytical columns",
        278,
        sum(
            row["Columns"]
            for row in REGRESSION
        ),
    )

    control(
        "Regression analytical cells",
        5237139,
        sum(
            row["Cell_Comparisons"]
            for row in REGRESSION
        ),
    )

    control(
        "Regression total differences",
        0,
        sum(
            row["Differences"]
            for row in REGRESSION
        ),
    )

    control(
        "Regression NULL total",
        467537,
        sum(
            row["Candidate_NULLs"]
            for row in REGRESSION
        ),
    )


# =============================================================
# 17. SOURCE TABLE PRESERVATION
# =============================================================

def verify_source_tables(original, candidate):
    original_schema = original.execute("""
        SELECT type, name, tbl_name, sql
        FROM sqlite_master
        WHERE type IN ('table', 'index', 'trigger')
        ORDER BY type, name
    """).fetchall()

    candidate_schema = candidate.execute("""
        SELECT type, name, tbl_name, sql
        FROM sqlite_master
        WHERE type IN ('table', 'index', 'trigger')
        ORDER BY type, name
    """).fetchall()

    control(
        "Table, index and trigger definitions preserved",
        original_schema,
        candidate_schema,
    )

    tables = [
        row[0]
        for row in original.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """)
    ]

    control(
        "Protected source and audit tables",
        85,
        len(tables),
    )

    for name in tables:
        quoted = identifier(name)

        # Compare complete typed row multisets through
        # deterministic SQL ordering.

        info = original.execute(
            f"PRAGMA table_info({quoted})"
        ).fetchall()

        columns = [
            identifier(row[1])
            for row in info
        ]

        order = ", ".join(columns)

        sql = (
            f"SELECT * FROM {quoted} "
            f"ORDER BY {order}"
        )

        rows = 0
        differences = 0

        for first, second in zip_longest(
            original.execute(sql),
            candidate.execute(sql),
        ):
            rows += 1

            if first is None or second is None:
                differences += 1
                continue

            if len(first) != len(second):
                differences += 1
                continue

            if any(
                type(a) is not type(b) or a != b
                for a, b in zip(first, second)
            ):
                differences += 1

        SOURCE_REGRESSION.append({
            "Table": name,
            "Rows_Compared": rows,
            "Row_Differences": differences,
        })

        control(
            f"Source table preservation: {name}",
            0,
            differences,
        )

    control(
        "Source and audit record comparisons",
        2270350,
        sum(
            row["Rows_Compared"]
            for row in SOURCE_REGRESSION
        ),
    )


# =============================================================
# 18. NON-PAYROLL VIEW PRESERVATION
# =============================================================

def verify_non_payroll_views(original, candidate):
    sql = """
        SELECT name, sql
        FROM sqlite_master
        WHERE type = 'view'
          AND name NOT LIKE 'vw_payroll_%'
        ORDER BY name
    """

    old = original.execute(sql).fetchall()
    new = candidate.execute(sql).fetchall()

    control(
        "Existing non-payroll view count",
        122,
        len(old),
    )

    control(
        "Non-payroll SQL definitions preserved",
        old,
        new,
    )

    control(
        "Candidate enterprise view count",
        148,
        scalar(candidate, """
            SELECT COUNT(*)
            FROM sqlite_master
            WHERE type = 'view'
        """),
    )


# =============================================================
# 19. GOVERNANCE
# =============================================================

def register_governance():
    rules = {
        "Source-line exception design corrected": True,
        "Hours-rate missing amount design corrected": True,
        "Bidirectional liability coverage implemented": True,
        "Strict monetary aggregation implemented": True,
        "Monthly reporting bases remain separate": True,
        "Distinct employee counts remain non-additive": True,
        "Workforce hours streams remain separate": True,
        "Historical commission algorithm confirmed": False,
        "Commission payroll overlap resolved": False,
        "Actual duplicate compensation confirmed": False,
        "Currency confirmed": False,
        "Monetary unit confirmed": False,
        "Full monetary precision certified": False,
        "Final aggregation certified": False,
        "Payroll rounding policy approved": False,
        "Overtime policy approved": False,
        "Actual payment amount certified": False,
        "Payroll to finance reconciled": False,
        "Historical payroll completeness confirmed": False,
        "Monthly accounting basis approved": False,
        "Statutory payroll compliance certified": False,
        "Operating system permissions verified": False,
        "Restricted compensation publication approved": False,
        "Business approval completed": False,
        "Public release approved": False,
        "Production promotion authorized": False,
    }

    for name, value in rules.items():
        GOVERNANCE.append({
            "Governance_Rule": name,
            "Status": value,
        })


# =============================================================
# 20. FINAL PRESERVATION
# =============================================================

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
        control(
            f"Final evidence preservation: {path.name}",
            before,
            sha256(path) if path.is_file() else None,
            fatal=False,
        )


# =============================================================
# 21. EXECUTION CONTROLLER
# =============================================================

def main():
    started = time.perf_counter()

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False,
    )

    original_connection = None
    candidate_connection = None

    error = None
    changed = set()
    candidate_created = False

    print("=" * 78)
    print("PAYROLL SQL DESIGN REVIEW AND REMEDIATION")
    print("=" * 78)
    print(f"Run ID: {RUN_ID}")
    print("Version: 1.0")
    print("Production promotion: PROHIBITED")
    print("=" * 78)

    try:
        log("[1/11] Authenticating historical evidence")

        verify_history()

        log("[2/11] Protecting eight existing databases")

        protect_databases()

        original_connection = readonly(PAYROLL)

        log("[3/11] Reviewing exact existing SQL definitions")

        original = load_definitions(
            original_connection
        )

        log("[4/11] Preparing controlled SQL remediation")

        updated, changed = remediate_definitions(
            original
        )

        original_path = (
            ARCHIVE
            / "972_payroll_original_sql_definitions.sql"
        )

        original_path.write_text(
            "\n\n".join(
                sql + ";"
                for sql in original.values()
            ),
            encoding="utf-8",
        )

        updated_path = (
            ARCHIVE
            / "973_payroll_remediated_sql_definitions.sql"
        )

        updated_path.write_text(
            "\n\n".join(
                sql + ";"
                for sql in updated.values()
            ),
            encoding="utf-8",
        )

        log("[5/11] Running isolated synthetic SQL tests")

        run_synthetic_tests(updated)

        log("[6/11] Investigating commission overlap definitions")

        investigate_overlap(original_connection)

        log("[7/11] Creating separate remediation database")

        create_candidate(
            original,
            updated,
            changed,
        )

        candidate_created = True

        candidate_connection = readonly(CANDIDATE)

        log("[8/11] Regression-testing all payroll views")

        compare_payroll_views(
            original_connection,
            candidate_connection,
        )

        log("[9/11] Verifying source tables and enterprise views")

        verify_source_tables(
            original_connection,
            candidate_connection,
        )

        verify_non_payroll_views(
            original_connection,
            candidate_connection,
        )

        log("[10/11] Registering governance limitations")

        register_governance()

        control(
            "All design and regression controls passed",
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
        if original_connection is not None:
            original_connection.close()

        if candidate_connection is not None:
            candidate_connection.close()

        log("Verifying original database and evidence preservation")

        try:
            verify_preservation()

        except Exception as exc:
            if error is None:
                error = (
                    f"{type(exc).__name__}: {exc}"
                )

    log("[11/11] Writing design review evidence")

    failed = sum(
        row["Status"] != "PASS"
        for row in CONTROLS
    )

    passed_controls = sum(
        row["Status"] == "PASS"
        for row in CONTROLS
    )

    synthetic_passed = sum(
        row["Status"] == "PASS"
        for row in TESTS
    )

    regression_cells = sum(
        row["Cell_Comparisons"]
        for row in REGRESSION
    )

    regression_differences = sum(
        row["Differences"]
        for row in REGRESSION
    )

    preserved = (
        len(PRESERVATION) == 8
        and all(
            row["Unchanged"]
            for row in PRESERVATION
        )
    )

    source_differences = sum(
        row["Row_Differences"]
        for row in SOURCE_REGRESSION
    )

    passed = (
        error is None
        and failed == 0
        and candidate_created
        and preserved
        and len(changed) == 9
        and len(TESTS) == 21
        and synthetic_passed == 21
        and len(REGRESSION) == 26
        and regression_cells == 5237139
        and regression_differences == 0
        and len(SOURCE_REGRESSION) == 85
        and source_differences == 0
    )

    reports = {
        "974_payroll_design_evidence.csv":
            EVIDENCE,

        "975_payroll_design_remediation.csv":
            DESIGN,

        "976_payroll_synthetic_tests.csv":
            TESTS,

        "977_payroll_snapshot_regression.csv":
            REGRESSION,

        "978_payroll_commission_overlap_review.csv":
            OVERLAP,

        "979_payroll_source_preservation.csv":
            SOURCE_REGRESSION,

        "980_payroll_design_governance.csv":
            GOVERNANCE,

        "981_payroll_design_database_preservation.csv":
            PRESERVATION,

        "982_payroll_design_controls.csv":
            CONTROLS,

        "983_payroll_design_events.csv":
            EVENTS,
    }

    report_hashes = {}

    for filename, rows in reports.items():
        path = ARCHIVE / filename

        write_csv(path, rows)

        report_hashes[filename] = sha256(path)

    for filename in (
        "972_payroll_original_sql_definitions.sql",
        "973_payroll_remediated_sql_definitions.sql",
    ):
        path = ARCHIVE / filename

        if path.is_file():
            report_hashes[filename] = sha256(path)

    reports_verified = all(
        sha256(ARCHIVE / filename) == expected
        for filename, expected in report_hashes.items()
    )

    passed = passed and reports_verified

    summary = {
        "Run_ID": RUN_ID,
        "Script": "45C3",
        "Script_Version": "1.0",

        "Previous_Run_ID": PREVIOUS_RUN,
        "Previous_Summary_SHA256": PREVIOUS_SHA256,

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Controls_Assessed": len(CONTROLS),
        "Controls_Passed": passed_controls,
        "Controls_Failed": failed,

        "Original_Payroll_Views": 26,
        "SQL_Definitions_Modified": len(changed),

        "SQL_Definitions_Unmodified":
            26 - len(changed),

        "Synthetic_Tests_Assessed": len(TESTS),
        "Synthetic_Tests_Passed": synthetic_passed,

        "Synthetic_Tests_Failed":
            len(TESTS) - synthetic_passed,

        "Regression_Views": len(REGRESSION),

        "Regression_Columns": sum(
            row["Columns"]
            for row in REGRESSION
        ),

        "Regression_Rows": sum(
            row["Rows"]
            for row in REGRESSION
        ),

        "Regression_Cell_Comparisons":
            regression_cells,

        "Regression_Cell_Differences":
            regression_differences,

        "Regression_Original_NULLs": sum(
            row["Original_NULLs"]
            for row in REGRESSION
        ),

        "Regression_Candidate_NULLs": sum(
            row["Candidate_NULLs"]
            for row in REGRESSION
        ),

        "Source_Tables_Compared":
            len(SOURCE_REGRESSION),

        "Source_Rows_Compared": sum(
            row["Rows_Compared"]
            for row in SOURCE_REGRESSION
        ),

        "Source_Row_Differences":
            source_differences,

        "Commission_Overlap_Definitions_Assessed":
            max(0, len(OVERLAP) - 1),

        "Historical_Commission_Overlap_Count": 190,

        "Historical_Commission_Algorithm_Confirmed":
            False,

        "Commission_Payroll_Overlap_Resolved":
            False,

        "All_Protected_Databases_Unchanged":
            preserved,

        "Remediation_Database_Created":
            candidate_created,

        "Remediation_Database_Path":
            str(CANDIDATE),

        "Remediation_Database_SHA256": (
            sha256(CANDIDATE)
            if CANDIDATE.is_file()
            else None
        ),

        "Remediation_Candidate_Accepted":
            passed,

        "Source_Data_Modifications": 0,
        "Original_SQL_Definition_Modifications": 0,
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
        "Historical_Payroll_Completeness_Confirmed": False,
        "Monthly_Accounting_Basis_Approved": False,
        "Statutory_Payroll_Compliance_Certified": False,
        "Operating_System_Permissions_Verified": False,

        "Business_KPIs_Certified": 0,
        "Business_Approval_Completed": False,
        "Public_Release_Approved": False,

        "Supporting_Reports_Verified":
            reports_verified,

        "SQL_Design_Remediation_Passed":
            passed,

        "Ready_For_Design_Acceptance_Review":
            passed,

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
        / "984_payroll_sql_design_review_summary.json"
    )

    summary_path.write_text(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("\n" + "=" * 78)
    print("PAYROLL SQL DESIGN REVIEW COMPLETION")
    print("=" * 78)

    for key, value in summary.items():
        if key == "Report_SHA256":
            continue

        print(
            f"{key.replace('_', ' ')}: {value}"
        )

    print(
        "\nSummary SHA256: "
        + sha256(summary_path)
    )

    print("=" * 78)
    print("FINAL SUMMARY JSON")
    print(json.dumps(summary, indent=2))
    print("=" * 78)

    if passed:
        print("SQL DESIGN REMEDIATION PASSED.")
        print("SYNTHETIC AND SNAPSHOT REGRESSION PASSED.")
        print("CANDIDATE READY FOR DESIGN ACCEPTANCE REVIEW.")
        print("PRODUCTION PROMOTION NOT AUTHORIZED.")
    else:
        print("SQL DESIGN REMEDIATION REQUIRES REVIEW.")
        print("DO NOT USE THE REMEDIATION CANDIDATE.")
        print("PRODUCTION PROMOTION NOT AUTHORIZED.")

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
