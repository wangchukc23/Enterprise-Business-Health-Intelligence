
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE: 4.7.2.3.2B
# PURPOSE: Financial SQL View Development
# VERSION: 4.0
# ============================================================

from pathlib import Path
from datetime import datetime
from contextlib import closing
from decimal import Decimal
import sqlite3
import hashlib
import traceback
import os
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

VIEWS_DIR = SQL_DIR / "Views" / "01_Finance_Accounting"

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
    VALIDATION / "91_financial_development_setup_summary.txt"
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

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

LOG_PATH = VALIDATION / "98_financial_view_execution.log"

controls = []
inventory = []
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

    print(message, flush=True)

    report.append(str(message))

    with LOG_PATH.open("a", encoding="utf-8") as stream:

        stream.write(f"[{RUN_ID}] {message}\n")
        stream.flush()
        os.fsync(stream.fileno())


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
    log("VERSION 4.0")
    log("=" * 70)

    log(f"Run ID: {RUN_ID}")

    log(
        f"Assessment date: "
        f"{datetime.now():%Y-%m-%d %H:%M:%S}"
    )

    log(f"Original database: {SOURCE_DATABASE}")
    log(f"Development database: {DEV_DATABASE}")

    log(
        "Implementation scope: structural view creation "
        "and persistence verification."
    )

    # --------------------------------------------------------
    # PREIMPLEMENTATION CHECKS
    # --------------------------------------------------------

    phase = "Preimplementation checks"

    log(f"\nPHASE: {phase}")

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

    # --------------------------------------------------------
    # DATABASE BASELINE VALIDATION
    # --------------------------------------------------------

    phase = "Database baseline validation"

    log(f"\nPHASE: {phase}")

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

    log(f"\nPHASE: {phase}")

    debit_total = 0
    credit_total = 0
    precision_failures = 0
    processed_records = 0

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

        processed_records += 1

        if processed_records % 100000 == 0:

            log(
                f"Monetary records validated: "
                f"{processed_records:,}"
            )

    check(
        "Monetary records assessed",
        EXPECTED_LEDGER_RECORDS,
        processed_records
    )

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

    log(f"\nPHASE: {phase}")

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

    log(f"\nPHASE: {phase}")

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

    log(f"\nPHASE: {phase}")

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

    log(f"\nPHASE: {phase}")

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

    log(f"\nPHASE: {phase}")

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

    log(f"\nPHASE: {phase}")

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

    log(f"\nPHASE: {phase}")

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

    log(f"\nPHASE: {phase}")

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
    # 13. LIGHTWEIGHT STRUCTURAL VALIDATION
    # ========================================================

    phase = "Lightweight view structure validation"

    log(f"\nPHASE: {phase}")

    expected_names = {
        item["View_Name"]
        for item in inventory
    }

    check(
        "Expected financial view count",
        8,
        len(expected_names)
    )

    actual_names = {
        row[0]
        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
            AND substr(name, 1, 7) = 'vw_fin_'
        """)
    }

    check(
        "Financial view names match",
        sorted(expected_names),
        sorted(actual_names)
    )

    for item in inventory:

        name = item["View_Name"]

        log(f"Preparing structural query: {name}")

        # Compile the SQL without executing full ledger scans.

        connection.execute(
            f"EXPLAIN SELECT * FROM {qi(name)} LIMIT 0"
        ).fetchall()

        columns = connection.execute(
            f"SELECT * FROM {qi(name)} LIMIT 0"
        ).description

        check(
            f"{name} exposes columns",
            True,
            bool(columns)
        )

        item["Record_Count"] = None

        item["Reporting_Status"] = (
            "Provisional - detailed validation pending"
        )

    check(
        "Account mapping count",
        104,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_account_mapping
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
        "Journal classification count",
        851,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_journal_classification
        """)
    )

    log(
        "Detailed ledger, period, earnings and cost centre "
        "reconciliation deferred to 12E."
    )


    # ========================================================
    # 14. FINAL DATABASE PROTECTION CONTROLS
    # ========================================================

    phase = "Final database protection"

    log(f"\nPHASE: {phase}")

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
    # 15. EXPORT SQL DEFINITIONS
    # ========================================================

    phase = "SQL definition export"

    log(f"\nPHASE: {phase}")

    for filename, sql in sql_views.items():

        path = VIEWS_DIR / filename

        # Do not silently overwrite different SQL definitions.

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

        log(f"SQL definition available: {filename}")

    check(
        "SQL definitions available",
        8,
        sum(
            (VIEWS_DIR / filename).is_file()
            for filename in sql_views
        )
    )


    # ========================================================
    # 16. COMMIT DEVELOPMENT VIEWS
    # ========================================================

    phase = "Development transaction commit"

    log(f"\nPHASE: {phase}")

    log(
        "Committing structural view development transaction."
    )

    connection.execute("COMMIT")

    committed = True

    log(
        "Development transaction committed successfully."
    )

    for item in inventory:

        item["Committed_To_Development"] = True

    connection.close()

    connection = None


    # ========================================================
    # 17. POST-COMMIT VERIFICATION
    # ========================================================

    phase = "Post-commit verification"

    log(f"\nPHASE: {phase}")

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


# ============================================================
# 18. ERROR HANDLING
# ============================================================

except (Exception, KeyboardInterrupt) as error:

    exceptions.append({
        "Phase": phase,
        "Priority": "Critical",
        "Issue": str(error) or type(error).__name__
    })

    log("\nIMPLEMENTATION ERROR")

    log(f"Phase: {phase}")

    log(str(error) or type(error).__name__)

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
# 19. EXPORT DEVELOPMENT REPORTS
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

    log(f"Validation report saved: {filename}")


# ============================================================
# 20. FINAL DEVELOPMENT SUMMARY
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

log(
    pd.DataFrame(
        inventory
    ).to_string(index=False)
)

log(
    "Detailed ledger and annual earnings reconciliation: "
    "Deferred to 12E"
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

log("View record counts: Deferred to independent validation")

log(
    "Development certification scope: "
    "Structural creation and persistence only"
)

log(
    f"Completion date: "
    f"{datetime.now():%Y-%m-%d %H:%M:%S}"
)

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
