
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE: 4.7.2.3.2B
# PURPOSE: Financial SQL View Development
# VERSION: 3.0
# ============================================================

from pathlib import Path
from datetime import datetime
from contextlib import closing
from decimal import Decimal
import sqlite3
import hashlib
import traceback
import pandas as pd


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project"
    r"\Enterprise_Business_Health_Intelligence"
)

SQL_DIR = ROOT / "04_SQL"
DATABASE_DIR = SQL_DIR / "Database"
VALIDATION = SQL_DIR / "Validation"

VIEWS_DIR = (
    SQL_DIR / "Views" / "01_Finance_Accounting"
)

SOURCE_DATABASE = (
    DATABASE_DIR / "enterprise_business_health.db"
)

DEV_DATABASE = (
    DATABASE_DIR / "Development"
    / "enterprise_business_health_dev.db"
)

ACCOUNT_MAPPING = (
    VALIDATION / "64_financial_account_mapping.csv"
)

SETUP_REPORT = (
    VALIDATION
    / "91_financial_development_setup_summary.txt"
)

MANIFEST = (
    ROOT / "02_Data" / "Data_Quality_Reports"
    / "64_processed_dataset_manifest.csv"
)

VIEWS_DIR.mkdir(parents=True, exist_ok=True)
VALIDATION.mkdir(parents=True, exist_ok=True)

EXPECTED_RECORDS = 2270230
EXPECTED_LEDGER_RECORDS = 815921
EXPECTED_LEDGER_MINOR = 73194990831

EXPECTED_SOURCE_HASH = (
    "09830195c350f6175cfa194c5e91b9578"
    "72328d514d6ffcd9781bd9dc02bc988"
)

controls = []
inventory = []
ledger_reconciliation = []
earnings_reconciliation = []
exceptions = []
report = []
sql_views = {}

connection = None
committed = False
overall_passed = False
source_unchanged = False
phase = "Initialisation"


# ============================================================
# 2. SUPPORT FUNCTIONS
# ============================================================

def log(message):

    print(message)
    report.append(str(message))


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):
            digest.update(chunk)

    return digest.hexdigest()


def check(name, expected, actual):

    passed = expected == actual

    controls.append({
        "Validation_Control": name,
        "Expected_Result": str(expected),
        "Actual_Result": str(actual),
        "Passed": passed
    })

    log(
        f"{name}: "
        f"{'PASS' if passed else 'FAIL'}"
    )

    if not passed:

        raise RuntimeError(
            f"{name}: expected {expected}; "
            f"received {actual}"
        )


def qi(value):

    return '"' + str(value).replace(
        '"', '""'
    ) + '"'


def qs(value):

    return "'" + str(value).replace(
        "'", "''"
    ) + "'"


def scalar(sql, parameters=()):

    return connection.execute(
        sql, parameters
    ).fetchone()[0]


def table_counts():

    tables = [
        row[0]
        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
        """)
        if not row[0].lower().startswith(
            ("sqlite_", "audit_")
        )
    ]

    return {
        table: scalar(
            f"SELECT COUNT(*) FROM {qi(table)}"
        )
        for table in tables
    }


def register_view(
    name, filename, grain, definition
):

    sql = (
        f"CREATE VIEW {qi(name)} AS\n"
        f"{definition.strip()};"
    )

    connection.execute(sql)

    sql_views[filename] = sql

    inventory.append({
        "View_Name": name,
        "SQL_File": filename,
        "Analytical_Grain": grain,
        "Record_Count": None,
        "Committed_To_Development": False,
        "Reporting_Status": "Provisional"
    })

    log(f"View created: {name}")


def verify_source():

    if not SOURCE_DATABASE.is_file():

        raise FileNotFoundError(
            SOURCE_DATABASE
        )

    for suffix in ("-wal", "-shm", "-journal"):

        if Path(
            str(SOURCE_DATABASE) + suffix
        ).exists():

            raise RuntimeError(
                "Original database sidecar detected. "
                "Close all database connections."
            )

    return sha256_file(SOURCE_DATABASE)


# ============================================================
# 3. PROTECTED IMPLEMENTATION
# ============================================================

try:

    log("=" * 70)
    log("FINANCIAL SQL VIEW DEVELOPMENT")
    log("VERSION 3.0")
    log("=" * 70)

    log(
        f"Assessment date: "
        f"{datetime.now():%Y-%m-%d %H:%M:%S}"
    )

    phase = "Preimplementation checks"

    for path in [
        SOURCE_DATABASE,
        DEV_DATABASE,
        ACCOUNT_MAPPING,
        SETUP_REPORT,
        MANIFEST
    ]:

        check(
            f"Required file: {path.name}",
            True,
            path.is_file()
        )

    check(
        "Development database path differs",
        True,
        SOURCE_DATABASE.resolve()
        != DEV_DATABASE.resolve()
    )

    check(
        "Database files are physically separate",
        False,
        SOURCE_DATABASE.samefile(DEV_DATABASE)
    )

    check(
        "Development setup previously passed",
        True,
        "Development setup passed: True"
        in SETUP_REPORT.read_text(
            encoding="utf-8"
        )
    )

    source_hash_before = verify_source()

    check(
        "Original certified database checksum",
        EXPECTED_SOURCE_HASH,
        source_hash_before
    )

    for suffix in ("-wal", "-shm", "-journal"):

        check(
            f"Development sidecar absent: {suffix}",
            False,
            Path(
                str(DEV_DATABASE) + suffix
            ).exists()
        )

    check(
        "Development initial checksum",
        EXPECTED_SOURCE_HASH,
        sha256_file(DEV_DATABASE)
    )

    # Open ONLY the development database.
    # mode=rw prevents accidental empty database creation.

    connection = sqlite3.connect(
        DEV_DATABASE.resolve().as_uri() + "?mode=rw",
        uri=True,
        timeout=120,
        isolation_level=None
    )

    connection.execute(
        "PRAGMA busy_timeout = 120000"
    )

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    check(
        "Foreign-key enforcement enabled",
        1,
        scalar("PRAGMA foreign_keys")
    )

    connection.execute("BEGIN IMMEDIATE")

    phase = "Database baseline validation"

    original_counts = table_counts()

    check(
        "Business table count",
        82,
        len(original_counts)
    )

    check(
        "Business record count",
        EXPECTED_RECORDS,
        sum(original_counts.values())
    )

    check(
        "General ledger records",
        EXPECTED_LEDGER_RECORDS,
        original_counts.get("GLEntry", 0)
    )

    manifest = pd.read_csv(MANIFEST)

    check(
        "Manifest table count",
        82,
        len(manifest)
    )

    check(
        "Manifest unique table names",
        82,
        manifest["Table_Name"].nunique()
    )

    expected_counts = {
        row.Table_Name: int(row.Record_Count)
        for row in manifest.itertuples(index=False)
    }

    check(
        "All business table counts match manifest",
        expected_counts,
        original_counts
    )

    check(
        "Existing financial views",
        0,
        scalar("""
            SELECT COUNT(*)
            FROM sqlite_master
            WHERE type = 'view'
            AND substr(name, 1, 7) = 'vw_fin_'
        """)
    )

    check(
        "Initial database integrity",
        [("ok",)],
        connection.execute(
            "PRAGMA integrity_check"
        ).fetchall()
    )

    check(
        "Initial foreign-key violations",
        0,
        len(connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall())
    )


    # ========================================================
    # 4. EXACT MONETARY PRECISION VALIDATION
    # ========================================================

    phase = "Monetary precision validation"

    debit_total = 0
    credit_total = 0
    precision_failures = 0

    debit_expression = (
        "CAST(ROUND(CAST(g.Debit AS REAL)"
        " * 100, 0) AS INTEGER)"
    )

    credit_expression = (
        "CAST(ROUND(CAST(g.Credit AS REAL)"
        " * 100, 0) AS INTEGER)"
    )

    for debit, credit, sql_debit, sql_credit in (
        connection.execute(f"""
            SELECT
                g.Debit,
                g.Credit,
                {debit_expression},
                {credit_expression}
            FROM GLEntry g
        """)
    ):

        exact_debit = Decimal(str(debit)) * 100
        exact_credit = Decimal(str(credit)) * 100

        valid = (
            exact_debit.is_finite()
            and exact_credit.is_finite()
            and exact_debit >= 0
            and exact_credit >= 0
            and exact_debit
                == exact_debit.to_integral_value()
            and exact_credit
                == exact_credit.to_integral_value()
            and exact_debit == sql_debit
            and exact_credit == sql_credit
        )

        if not valid:

            precision_failures += 1

        else:

            debit_total += int(exact_debit)
            credit_total += int(exact_credit)

    check(
        "Monetary conversion failures",
        0,
        precision_failures
    )

    check(
        "Exact debit scaled total",
        EXPECTED_LEDGER_MINOR,
        debit_total
    )

    check(
        "Exact credit scaled total",
        EXPECTED_LEDGER_MINOR,
        credit_total
    )

    check(
        "Signed 64-bit aggregation safety",
        True,
        debit_total + credit_total <= 2**63 - 1
    )


    # ========================================================
    # 5. VIEW 01 - FINANCIAL ACCOUNT MAPPING
    # ========================================================

    phase = "Account mapping view"

    mapping = pd.read_csv(
        ACCOUNT_MAPPING,
        dtype=str,
        keep_default_na=False
    )

    check(
        "Account mapping records",
        104,
        len(mapping)
    )

    check(
        "Unique mapped account identifiers",
        104,
        mapping["AccountID"].nunique()
    )

    check(
        "Blank mapped account identifiers",
        0,
        int(mapping["AccountID"].str.strip().eq("").sum())
    )

    mapping_fields = [
        "AccountID",
        "AccountNumber",
        "AccountName",
        "AccountType",
        "AccountSubType",
        "NormalBalance",
        "Financial_Category",
        "Financial_Statement",
        "Management_Expense_Category"
    ]

    check(
        "Required account mapping fields",
        True,
        set(mapping_fields).issubset(
            mapping.columns
        )
    )

    values_sql = ",\n".join(
        "(" + ", ".join(
            qs(value) for value in row
        ) + ")"
        for row in mapping[
            mapping_fields
        ].itertuples(index=False, name=None)
    )

    register_view(
        "vw_fin_account_mapping",
        "01_account_mapping.sql",
        "One row per account",
        f"""
        WITH mapping(
            AccountID,
            AccountNumber,
            AccountName,
            AccountType,
            AccountSubType,
            NormalBalance,
            FinancialCategory,
            FinancialStatement,
            ManagementExpenseCategory
        ) AS (
            VALUES
            {values_sql}
        )
        SELECT
            a.AccountID,
            a.AccountNumber,
            a.AccountName,
            a.AccountType,
            a.AccountSubType,
            a.NormalBalance,
            a.ParentAccountID,
            a.IsActive,
            m.FinancialCategory,
            m.FinancialStatement,
            m.ManagementExpenseCategory,
            CASE
                WHEN m.AccountID IS NOT NULL
                 AND COALESCE(a.AccountNumber, '')
                     = m.AccountNumber
                 AND COALESCE(a.AccountName, '')
                     = m.AccountName
                 AND COALESCE(a.AccountType, '')
                     = m.AccountType
                 AND COALESCE(a.AccountSubType, '')
                     = m.AccountSubType
                 AND COALESCE(a.NormalBalance, '')
                     = m.NormalBalance
                THEN 1
                ELSE 0
            END AS MappingConsistent
        FROM Account a
        LEFT JOIN mapping m
            ON a.AccountID = m.AccountID
        """
    )


    # ========================================================
    # 6. VIEW 02 - JOURNAL CLASSIFICATION
    # ========================================================

    phase = "Journal classification view"

    register_view(
        "vw_fin_journal_classification",
        "02_journal_classification.sql",
        "One row per journal entry",
        """
        SELECT
            JournalEntryID,
            EntryNumber,
            PostingDate,
            EntryType,
            Description,
            TotalAmount,
            CASE
                WHEN EntryType = 'Opening'
                    THEN 'Opening'
                WHEN EntryType IN (
                    'Year-End Close - P&L to Income Summary',
                    'Year-End Close - Income Summary to Retained Earnings'
                )
                    THEN 'Closing'
                ELSE 'Ordinary'
            END AS JournalClassification
        FROM JournalEntry
        """
    )


    # ========================================================
    # 7. VIEW 03 - INTEGRATED GENERAL LEDGER
    # ========================================================

    phase = "General ledger view"

    cost_centre_columns = [
        row[1]
        for row in connection.execute(
            'PRAGMA table_info("CostCenter")'
        )
    ]

    cost_centre_name = next(
        (
            column for column in [
                "CostCenterName",
                "Name",
                "CostCenterDescription",
                "Description"
            ]
            if column in cost_centre_columns
        ),
        "CostCenterID"
    )

    log(
        f"Cost centre label field: "
        f"{cost_centre_name}"
    )

    if cost_centre_name == "CostCenterID":

        exceptions.append({
            "Phase": phase,
            "Priority": "Review",
            "Issue": (
                "Cost centre ID used as label; "
                "descriptive name requires review."
            )
        })

    register_view(
        "vw_fin_general_ledger",
        "03_general_ledger.sql",
        "One row per general ledger transaction",
        f"""
        SELECT
            g.GLEntryID,
            g.PostingDate,
            g.FiscalYear,
            g.FiscalPeriod,
            g.AccountID,
            a.AccountNumber,
            a.AccountName,
            a.AccountType,
            a.AccountSubType,
            a.NormalBalance,
            a.FinancialCategory,
            a.FinancialStatement,
            a.ManagementExpenseCategory,
            g.CostCenterID,
            CASE
                WHEN g.CostCenterID IS NULL
                    THEN 'Unallocated'
                WHEN c.CostCenterID IS NULL
                    THEN 'Unmatched cost centre'
                ELSE COALESCE(
                    c.{qi(cost_centre_name)},
                    g.CostCenterID
                )
            END AS CostCenterName,
            g.VoucherType,
            g.VoucherNumber,
            g.SourceDocumentType,
            g.SourceDocumentID,
            g.SourceLineID,
            j.JournalEntryID,
            j.EntryType,
            CASE
                WHEN (
                    g.SourceDocumentType = 'JournalEntry'
                    OR g.VoucherType = 'JournalEntry'
                )
                AND j.JournalEntryID IS NULL
                    THEN 'Unmatched Journal'
                ELSE COALESCE(
                    j.JournalClassification,
                    'Ordinary'
                )
            END AS TransactionClassification,
            g.Debit AS OriginalDebit,
            g.Credit AS OriginalCredit,
            {debit_expression} AS DebitMinor,
            {credit_expression} AS CreditMinor,
            g.Description
        FROM GLEntry g
        LEFT JOIN vw_fin_account_mapping a
            ON g.AccountID = a.AccountID
        LEFT JOIN vw_fin_journal_classification j
            ON g.SourceDocumentID = j.JournalEntryID
            AND (
                g.SourceDocumentType = 'JournalEntry'
                OR g.VoucherType = 'JournalEntry'
            )
        LEFT JOIN CostCenter c
            ON g.CostCenterID = c.CostCenterID
        """
    )


    # ========================================================
    # 8. VIEW 04 - ACCOUNT ACTIVITY
    # ========================================================

    phase = "Account activity view"

    register_view(
        "vw_fin_account_activity",
        "04_account_activity.sql",
        "Account and fiscal period",
        """
        SELECT
            FiscalYear,
            FiscalPeriod,
            AccountID,
            AccountNumber,
            AccountName,
            AccountType,
            AccountSubType,
            FinancialCategory,
            COUNT(*) AS LedgerRecordCount,
            SUM(DebitMinor) AS TotalDebitMinor,
            SUM(CreditMinor) AS TotalCreditMinor,
            SUM(DebitMinor - CreditMinor)
                AS NetDebitMovementMinor,
            SUM(
                CASE WHEN TransactionClassification = 'Opening'
                THEN DebitMinor - CreditMinor
                ELSE 0 END
            ) AS OpeningMovementMinor,
            SUM(
                CASE WHEN TransactionClassification = 'Closing'
                THEN DebitMinor - CreditMinor
                ELSE 0 END
            ) AS ClosingMovementMinor,
            SUM(
                CASE WHEN TransactionClassification = 'Ordinary'
                THEN DebitMinor - CreditMinor
                ELSE 0 END
            ) AS OrdinaryMovementMinor
        FROM vw_fin_general_ledger
        GROUP BY
            FiscalYear,
            FiscalPeriod,
            AccountID,
            AccountNumber,
            AccountName,
            AccountType,
            AccountSubType,
            FinancialCategory
        """
    )


    # ========================================================
    # 9. VIEW 05 - MONTHLY TRIAL BALANCE
    # ========================================================

    phase = "Monthly trial balance view"

    register_view(
        "vw_fin_monthly_trial_balance",
        "05_monthly_trial_balance.sql",
        "Fiscal year and period",
        """
        SELECT
            FiscalYear,
            FiscalPeriod,
            COUNT(*) AS LedgerRecordCount,
            SUM(DebitMinor) AS TotalDebitMinor,
            SUM(CreditMinor) AS TotalCreditMinor,
            SUM(DebitMinor - CreditMinor)
                AS BalanceDifferenceMinor,
            CASE
                WHEN SUM(DebitMinor - CreditMinor) = 0
                    THEN 1
                ELSE 0
            END AS PeriodBalanced,
            'Monthly ledger movement' AS BalanceScope
        FROM vw_fin_general_ledger
        GROUP BY FiscalYear, FiscalPeriod
        """
    )


    # ========================================================
    # 10. VIEW 06 - MONTHLY INCOME STATEMENT
    # ========================================================

    phase = "Monthly income statement view"

    register_view(
        "vw_fin_monthly_income_statement",
        "06_monthly_income_statement.sql",
        "Fiscal year and period",
        """
        WITH monthly AS (
            SELECT
                FiscalYear,
                FiscalPeriod,
                MIN(PostingDate) AS FirstPostingDate,
                MAX(PostingDate) AS LastPostingDate,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Gross Operating Revenue'
                    THEN CreditMinor - DebitMinor
                    ELSE 0 END) AS GrossRevenueMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Contra Revenue'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS RevenueDeductionsMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Cost of Goods Sold'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS COGSMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Operating Expenses'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS OperatingExpensesMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Other Income'
                    THEN CreditMinor - DebitMinor
                    ELSE 0 END) AS OtherIncomeMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Other Gains or Losses'
                    THEN CreditMinor - DebitMinor
                    ELSE 0 END) AS OtherGainsLossesMinor,

                SUM(CASE
                    WHEN TransactionClassification = 'Ordinary'
                     AND FinancialCategory = 'Other Expenses'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS OtherExpensesMinor

            FROM vw_fin_general_ledger
            GROUP BY FiscalYear, FiscalPeriod
        ),
        revenue AS (
            SELECT *,
                GrossRevenueMinor - RevenueDeductionsMinor
                    AS NetRevenueMinor
            FROM monthly
        ),
        profit AS (
            SELECT *,
                NetRevenueMinor - COGSMinor
                    AS GrossProfitMinor,
                NetRevenueMinor - COGSMinor
                    - OperatingExpensesMinor
                    AS OperatingProfitMinor
            FROM revenue
        )
        SELECT *,
            CASE WHEN NetRevenueMinor > 0
                THEN 100.0 * GrossProfitMinor / NetRevenueMinor
                ELSE NULL
            END AS GrossProfitMarginPct,
            CASE WHEN NetRevenueMinor > 0
                THEN 100.0 * OperatingProfitMinor / NetRevenueMinor
                ELSE NULL
            END AS OperatingProfitMarginPct,
            OperatingProfitMinor
                + OtherIncomeMinor
                + OtherGainsLossesMinor
                - OtherExpensesMinor
                AS ProfitBeforeTaxMinor,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM profit
        """
    )


    # ========================================================
    # 11. VIEW 07 - ANNUAL INCOME STATEMENT
    # ========================================================

    phase = "Annual income statement view"

    register_view(
        "vw_fin_annual_income_statement",
        "07_annual_income_statement.sql",
        "Fiscal year",
        """
        WITH annual AS (
            SELECT
                FiscalYear,
                COUNT(DISTINCT FiscalPeriod)
                    AS ObservedReportingPeriods,
                MIN(FirstPostingDate)
                    AS FirstPostingDate,
                MAX(LastPostingDate)
                    AS LastPostingDate,
                SUM(GrossRevenueMinor)
                    AS GrossRevenueMinor,
                SUM(RevenueDeductionsMinor)
                    AS RevenueDeductionsMinor,
                SUM(NetRevenueMinor)
                    AS NetRevenueMinor,
                SUM(COGSMinor)
                    AS COGSMinor,
                SUM(GrossProfitMinor)
                    AS GrossProfitMinor,
                SUM(OperatingExpensesMinor)
                    AS OperatingExpensesMinor,
                SUM(OperatingProfitMinor)
                    AS OperatingProfitMinor,
                SUM(OtherIncomeMinor)
                    AS OtherIncomeMinor,
                SUM(OtherGainsLossesMinor)
                    AS OtherGainsLossesMinor,
                SUM(OtherExpensesMinor)
                    AS OtherExpensesMinor,
                SUM(ProfitBeforeTaxMinor)
                    AS ProfitBeforeTaxMinor
            FROM vw_fin_monthly_income_statement
            GROUP BY FiscalYear
        )
        SELECT *,
            CASE WHEN NetRevenueMinor > 0
                THEN 100.0 * GrossProfitMinor / NetRevenueMinor
                ELSE NULL
            END AS GrossProfitMarginPct,
            CASE WHEN NetRevenueMinor > 0
                THEN 100.0 * OperatingProfitMinor / NetRevenueMinor
                ELSE NULL
            END AS OperatingProfitMarginPct,
            CASE
                WHEN ObservedReportingPeriods = 12
                    THEN '12 periods observed'
                ELSE 'Partial year coverage'
            END AS PeriodCoverage,
            'Unconfirmed' AS ReportingCurrency,
            'Provisional' AS ReportingStatus
        FROM annual
        """
    )


    # ========================================================
    # 12. VIEW 08 - COST CENTRE EXPENSES
    # ========================================================

    phase = "Cost centre expense view"

    register_view(
        "vw_fin_cost_centre_expenses",
        "08_cost_centre_expenses.sql",
        "Cost centre and fiscal period",
        """
        WITH expenses AS (
            SELECT
                FiscalYear,
                FiscalPeriod,
                CostCenterID,
                CostCenterName,
                COUNT(*) AS LedgerRecordCount,
                SUM(CASE
                    WHEN FinancialCategory = 'Operating Expenses'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS OperatingExpensesMinor,
                SUM(CASE
                    WHEN FinancialCategory = 'Cost of Goods Sold'
                    THEN DebitMinor - CreditMinor
                    ELSE 0 END) AS COGSMinor
            FROM vw_fin_general_ledger
            WHERE TransactionClassification = 'Ordinary'
            AND FinancialCategory IN (
                'Operating Expenses',
                'Cost of Goods Sold'
            )
            GROUP BY
                FiscalYear,
                FiscalPeriod,
                CostCenterID,
                CostCenterName
        )
        SELECT *,
            OperatingExpensesMinor + COGSMinor
                AS CombinedOperatingCostsMinor
        FROM expenses
        """
    )


    # ========================================================
    # 13. VIEW INVENTORY AND GRAIN VALIDATION
    # ========================================================

    phase = "Financial view inventory validation"

    expected_view_counts = {
        "vw_fin_account_mapping": 104,
        "vw_fin_journal_classification": 851,
        "vw_fin_general_ledger": 815921,
        "vw_fin_account_activity": 2247,
        "vw_fin_monthly_trial_balance": 38,
        "vw_fin_monthly_income_statement": 38,
        "vw_fin_annual_income_statement": 4
    }

    for item in inventory:

        name = item["View_Name"]

        count = scalar(
            f"SELECT COUNT(*) FROM {qi(name)}"
        )

        item["Record_Count"] = count

        if name in expected_view_counts:

            check(
                f"{name} record count",
                expected_view_counts[name],
                count
            )

        else:

            check(
                f"{name} contains records",
                True,
                count > 0
            )

    check(
        "Financial views created",
        8,
        scalar("""
            SELECT COUNT(*)
            FROM sqlite_master
            WHERE type = 'view'
            AND substr(name, 1, 7) = 'vw_fin_'
        """)
    )

    check(
        "Inconsistent account mappings",
        0,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_account_mapping
            WHERE MappingConsistent <> 1
            OR FinancialCategory IS NULL
        """)
    )

    check(
        "Unique ledger identifiers",
        EXPECTED_LEDGER_RECORDS,
        scalar("""
            SELECT COUNT(DISTINCT GLEntryID)
            FROM vw_fin_general_ledger
        """)
    )

    check(
        "Unmapped ledger accounts",
        0,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_general_ledger
            WHERE FinancialCategory IS NULL
        """)
    )

    check(
        "Unmatched journal transactions",
        0,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_general_ledger
            WHERE TransactionClassification
                = 'Unmatched Journal'
        """)
    )

    check(
        "Unmatched cost centre references",
        0,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_general_ledger
            WHERE CostCenterName
                = 'Unmatched cost centre'
        """)
    )

    check(
        "Unallocated ledger transactions",
        115623,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_general_ledger
            WHERE CostCenterID IS NULL
        """)
    )


    # ========================================================
    # 14. JOURNAL VALIDATION
    # ========================================================

    phase = "Journal classification validation"

    for category, expected in [
        ("Opening", 1),
        ("Closing", 6),
        ("Ordinary", 844)
    ]:

        check(
            f"{category} journal count",
            expected,
            scalar("""
                SELECT COUNT(*)
                FROM vw_fin_journal_classification
                WHERE JournalClassification = ?
            """, (category,))
        )

    for category, expected in [
        ("Opening", 18),
        ("Closing", 134)
    ]:

        check(
            f"{category} ledger records",
            expected,
            scalar("""
                SELECT COUNT(*)
                FROM vw_fin_general_ledger
                WHERE TransactionClassification = ?
            """, (category,))
        )

    check(
        "Journal-linked ledger records",
        2821,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_general_ledger
            WHERE JournalEntryID IS NOT NULL
        """)
    )

    check(
        "Distinct linked journal entries",
        851,
        scalar("""
            SELECT COUNT(DISTINCT JournalEntryID)
            FROM vw_fin_general_ledger
        """)
    )

    check(
        "Journal alternative key and date mismatches",
        0,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_general_ledger g
            JOIN JournalEntry j
                ON g.JournalEntryID = j.JournalEntryID
            WHERE g.VoucherNumber IS NOT j.EntryNumber
            OR g.PostingDate IS NOT j.PostingDate
        """)
    )

    check(
        "Unbalanced individual journals",
        0,
        scalar("""
            SELECT COUNT(*)
            FROM (
                SELECT JournalEntryID
                FROM vw_fin_general_ledger
                WHERE JournalEntryID IS NOT NULL
                GROUP BY JournalEntryID
                HAVING SUM(
                    DebitMinor - CreditMinor
                ) <> 0
            )
        """)
    )


    # ========================================================
    # 15. GENERAL LEDGER RECONCILIATION
    # ========================================================

    phase = "General ledger reconciliation"

    for measure, source_value, sql in [

        (
            "Ledger records",
            EXPECTED_LEDGER_RECORDS,
            """
            SELECT COUNT(*)
            FROM vw_fin_general_ledger
            """
        ),

        (
            "Total debit scaled units",
            debit_total,
            """
            SELECT SUM(DebitMinor)
            FROM vw_fin_general_ledger
            """
        ),

        (
            "Total credit scaled units",
            credit_total,
            """
            SELECT SUM(CreditMinor)
            FROM vw_fin_general_ledger
            """
        ),

        (
            "Account activity debit",
            debit_total,
            """
            SELECT SUM(TotalDebitMinor)
            FROM vw_fin_account_activity
            """
        ),

        (
            "Account activity credit",
            credit_total,
            """
            SELECT SUM(TotalCreditMinor)
            FROM vw_fin_account_activity
            """
        ),

        (
            "Monthly trial balance debit",
            debit_total,
            """
            SELECT SUM(TotalDebitMinor)
            FROM vw_fin_monthly_trial_balance
            """
        ),

        (
            "Monthly trial balance credit",
            credit_total,
            """
            SELECT SUM(TotalCreditMinor)
            FROM vw_fin_monthly_trial_balance
            """
        )

    ]:

        view_value = scalar(sql)

        ledger_reconciliation.append({
            "Measure": measure,
            "Source_Value": source_value,
            "View_Value": view_value,
            "Difference": view_value - source_value
        })

        check(
            measure,
            source_value,
            view_value
        )

    check(
        "Unbalanced monthly periods",
        0,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_monthly_trial_balance
            WHERE PeriodBalanced <> 1
        """)
    )

    check(
        "Account movement classification differences",
        0,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_account_activity
            WHERE NetDebitMovementMinor <>
                OpeningMovementMinor
                + ClosingMovementMinor
                + OrdinaryMovementMinor
        """)
    )


    # ========================================================
    # 16. INCOME STATEMENT FORMULA VALIDATION
    # ========================================================

    phase = "Income statement formula validation"

    for view in [
        "vw_fin_monthly_income_statement",
        "vw_fin_annual_income_statement"
    ]:

        check(
            f"{view} formula differences",
            0,
            scalar(f"""
                SELECT COUNT(*)
                FROM {qi(view)}
                WHERE NetRevenueMinor <>
                    GrossRevenueMinor
                    - RevenueDeductionsMinor
                OR GrossProfitMinor <>
                    NetRevenueMinor - COGSMinor
                OR OperatingProfitMinor <>
                    GrossProfitMinor
                    - OperatingExpensesMinor
                OR ProfitBeforeTaxMinor <>
                    OperatingProfitMinor
                    + OtherIncomeMinor
                    + OtherGainsLossesMinor
                    - OtherExpensesMinor
            """)
        )

    monetary_fields = [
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

    for field in monetary_fields:

        monthly_total = scalar(f"""
            SELECT SUM({qi(field)})
            FROM vw_fin_monthly_income_statement
        """)

        annual_total = scalar(f"""
            SELECT SUM({qi(field)})
            FROM vw_fin_annual_income_statement
        """)

        check(
            f"Monthly-to-annual reconciliation: {field}",
            monthly_total,
            annual_total
        )


    # ========================================================
    # 17. COST CENTRE RECONCILIATION
    # ========================================================

    phase = "Cost centre reconciliation"

    check(
        "Cost centre monthly expense differences",
        0,
        scalar("""
            WITH costs AS (
                SELECT
                    FiscalYear,
                    FiscalPeriod,
                    SUM(OperatingExpensesMinor) AS OpEx,
                    SUM(COGSMinor) AS COGS
                FROM vw_fin_cost_centre_expenses
                GROUP BY FiscalYear, FiscalPeriod
            )
            SELECT COUNT(*)
            FROM vw_fin_monthly_income_statement m
            LEFT JOIN costs c
                ON m.FiscalYear = c.FiscalYear
                AND m.FiscalPeriod = c.FiscalPeriod
            WHERE m.OperatingExpensesMinor
                <> COALESCE(c.OpEx, 0)
            OR m.COGSMinor
                <> COALESCE(c.COGS, 0)
        """)
    )


    # ========================================================
    # 18. ANNUAL EARNINGS RECONCILIATION
    # ========================================================

    phase = "Annual earnings reconciliation"

    earnings_rows = connection.execute("""
        WITH transfers AS (
            SELECT
                FiscalYear,
                SUM(CreditMinor - DebitMinor)
                    AS RecordedEarningsTransfer
            FROM vw_fin_general_ledger
            WHERE AccountNumber = '3030'
            AND EntryType =
                'Year-End Close - Income Summary to Retained Earnings'
            GROUP BY FiscalYear
        )
        SELECT
            a.FiscalYear,
            a.ObservedReportingPeriods,
            a.PeriodCoverage,
            a.ProfitBeforeTaxMinor,
            t.RecordedEarningsTransfer
        FROM vw_fin_annual_income_statement a
        LEFT JOIN transfers t
            ON a.FiscalYear = t.FiscalYear
        ORDER BY a.FiscalYear
    """).fetchall()

    for year, periods, coverage, calculated, recorded in (
        earnings_rows
    ):

        difference = (
            calculated - recorded
            if recorded is not None
            else None
        )

        status = (
            "No recorded closing transfer"
            if recorded is None
            else "Matched"
            if difference == 0
            else "Business review required"
        )

        earnings_reconciliation.append({
            "FiscalYear": year,
            "ObservedReportingPeriods": periods,
            "PeriodCoverage": coverage,
            "CalculatedProfitBeforeTaxMinor": calculated,
            "RecordedEarningsTransferMinor": recorded,
            "DifferenceMinor": difference,
            "ReconciliationStatus": status,
            "BusinessDefinitionConfirmed": False
        })

        if difference not in (None, 0):

            exceptions.append({
                "Phase": phase,
                "Priority": "Review",
                "Issue": (
                    f"Fiscal year {year}: calculated "
                    f"profit differs from recorded "
                    f"earnings transfer by "
                    f"{Decimal(difference) / 100}"
                )
            })

    check(
        "Recorded annual earnings transfer groups",
        3,
        sum(
            row["RecordedEarningsTransferMinor"]
            is not None
            for row in earnings_reconciliation
        )
    )

    check(
        "Total recorded earnings transfers",
        1474827422,
        sum(
            row["RecordedEarningsTransferMinor"] or 0
            for row in earnings_reconciliation
        )
    )


    # ========================================================
    # 19. FINAL DATABASE PROTECTION CONTROLS
    # ========================================================

    phase = "Final database protection"

    check(
        "Business table counts preserved",
        original_counts,
        table_counts()
    )

    check(
        "Business records modified by connection",
        0,
        connection.total_changes
    )

    check(
        "Final development database integrity",
        [("ok",)],
        connection.execute(
            "PRAGMA integrity_check"
        ).fetchall()
    )

    check(
        "Final foreign-key violations",
        0,
        len(connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall())
    )

    check(
        "Original database remains unchanged",
        EXPECTED_SOURCE_HASH,
        verify_source()
    )


    # ========================================================
    # 20. EXPORT SQL DEFINITIONS
    # ========================================================

    phase = "SQL definition export"

    for filename, sql in sql_views.items():

        path = VIEWS_DIR / filename

        # Do not silently overwrite different SQL files.

        if path.exists():

            if path.read_text(
                encoding="utf-8"
            ).strip() != sql.strip():

                raise RuntimeError(
                    f"Different SQL definition already "
                    f"exists: {path}"
                )

    for filename, sql in sql_views.items():

        path = VIEWS_DIR / filename

        if not path.exists():

            path.write_text(
                sql + "\n",
                encoding="utf-8"
            )

    check(
        "SQL definitions available",
        8,
        sum(
            (VIEWS_DIR / filename).is_file()
            for filename in sql_views
        )
    )


    # ========================================================
    # 21. COMMIT DEVELOPMENT VIEWS
    # ========================================================

    phase = "Development transaction commit"

    connection.execute("COMMIT")

    committed = True

    for item in inventory:

        item["Committed_To_Development"] = True

    connection.close()
    connection = None

    phase = "Post-commit verification"

    with closing(sqlite3.connect(
        DEV_DATABASE.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=60
    )) as verification:

        actual_views = verification.execute("""
            SELECT COUNT(*)
            FROM sqlite_master
            WHERE type = 'view'
            AND substr(name, 1, 7) = 'vw_fin_'
        """).fetchone()[0]

        check(
            "Persisted financial views",
            8,
            actual_views
        )

    source_unchanged = (
        verify_source() == EXPECTED_SOURCE_HASH
    )

    check(
        "Original database checksum preserved",
        True,
        source_unchanged
    )

    overall_passed = True


except Exception as error:

    exceptions.append({
        "Phase": phase,
        "Priority": "Critical",
        "Issue": str(error)
    })

    log("\nIMPLEMENTATION ERROR")
    log(f"Phase: {phase}")
    log(str(error))
    log(traceback.format_exc())

    if connection is not None:

        if connection.in_transaction:

            connection.execute("ROLLBACK")

            log(
                "Development transaction rolled back."
            )

    log(
        "Original database promotion was not performed."
    )


finally:

    if connection is not None:

        connection.close()

    try:

        source_unchanged = (
            verify_source() == EXPECTED_SOURCE_HASH
        )

    except Exception:

        source_unchanged = False

    if not source_unchanged:

        overall_passed = False


# ============================================================
# 22. EXPORT DEVELOPMENT REPORTS
# ============================================================

reports = [

    (
        "92_financial_view_inventory.csv",
        inventory,
        [
            "View_Name",
            "SQL_File",
            "Analytical_Grain",
            "Record_Count",
            "Committed_To_Development",
            "Reporting_Status"
        ]
    ),

    (
        "93_financial_view_development_controls.csv",
        controls,
        [
            "Validation_Control",
            "Expected_Result",
            "Actual_Result",
            "Passed"
        ]
    ),

    (
        "94_financial_ledger_reconciliation.csv",
        ledger_reconciliation,
        [
            "Measure",
            "Source_Value",
            "View_Value",
            "Difference"
        ]
    ),

    (
        "95_annual_earnings_reconciliation.csv",
        earnings_reconciliation,
        [
            "FiscalYear",
            "ObservedReportingPeriods",
            "PeriodCoverage",
            "CalculatedProfitBeforeTaxMinor",
            "RecordedEarningsTransferMinor",
            "DifferenceMinor",
            "ReconciliationStatus",
            "BusinessDefinitionConfirmed"
        ]
    ),

    (
        "96_financial_view_development_exceptions.csv",
        exceptions,
        [
            "Phase",
            "Priority",
            "Issue"
        ]
    )

]

for filename, records, columns in reports:

    pd.DataFrame(
        records,
        columns=columns
    ).to_csv(
        VALIDATION / filename,
        index=False
    )


# ============================================================
# 23. FINAL DEVELOPMENT SUMMARY
# ============================================================

passed_controls = sum(
    row["Passed"] for row in controls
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

log("\nFINANCIAL VIEW INVENTORY")
log("-" * 65)
log(pd.DataFrame(inventory).to_string(index=False))

log("\nLEDGER RECONCILIATION")
log("-" * 65)
log(
    pd.DataFrame(
        ledger_reconciliation
    ).to_string(index=False)
)

log("\nANNUAL EARNINGS RECONCILIATION")
log("-" * 65)
log(
    pd.DataFrame(
        earnings_reconciliation
    ).to_string(index=False)
)

log("\nEXCEPTIONS")
log("-" * 65)
log(
    pd.DataFrame(
        exceptions
    ).to_string(index=False)
)

log("\n" + "=" * 65)
log("FINAL FINANCIAL VIEW DEVELOPMENT ASSESSMENT")
log("=" * 65)

log(f"Validation controls assessed: {len(controls)}")
log(f"Validation controls passed: {passed_controls}")
log(f"Validation controls failed: {failed_controls}")
log(f"Critical exceptions: {critical_exceptions}")
log(f"Review exceptions: {review_exceptions}")

log(
    f"Financial views committed: "
    f"{len(inventory) if committed else 0}"
)

log(f"Development transaction committed: {committed}")
log(f"Original database unchanged: {source_unchanged}")
log(f"Financial view development passed: {overall_passed}")

log("Production database promotion performed: False")
log("Financial reporting currency confirmed: False")
log("Financial KPIs certified: 0")
log("Financial reporting approved: False")
log("Independent financial validation required: True")

summary_path = (
    VALIDATION
    / "97_financial_view_development_summary.txt"
)

summary_path.write_text(
    "\n".join(report),
    encoding="utf-8"
)

print(f"\nSummary saved: {summary_path}")

if not overall_passed:

    raise SystemExit(1)

print("\nFINANCIAL VIEW DEVELOPMENT COMPLETED")
