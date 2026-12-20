
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE: 4.7.2.3.2 - Financial SQL View Creation
# VERSION: 2.0 - Database Lock Recovery and Validation
# ============================================================

from pathlib import Path
from datetime import datetime
from decimal import Decimal
from contextlib import closing
import sqlite3
import traceback
import pandas as pd


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

candidates = [
    Path.cwd(),
    *Path(__file__).resolve().parents,
    Path(
        r"D:\Academic\Project"
        r"\Enterprise_Business_Health_Intelligence"
    )
]

ROOT = next(
    (
        p for p in candidates
        if (
            p / "04_SQL" / "Validation"
            / "79_financial_sql_preimplementation_summary.txt"
        ).is_file()
    ),
    None
)

if ROOT is None:
    raise FileNotFoundError(
        "Project root could not be located."
    )

DATABASE = (
    ROOT / "04_SQL" / "Database"
    / "enterprise_business_health.db"
)

BACKUPS = DATABASE.parent / "Backups"

VALIDATION = ROOT / "04_SQL" / "Validation"

VIEWS = (
    ROOT / "04_SQL" / "Views"
    / "01_Finance_Accounting"
)

BACKUPS.mkdir(parents=True, exist_ok=True)
VALIDATION.mkdir(parents=True, exist_ok=True)
VIEWS.mkdir(parents=True, exist_ok=True)

EXPECTED_TABLES = 82
EXPECTED_BUSINESS_ROWS = 2270230
EXPECTED_LEDGER_ROWS = 815921
EXPECTED_LEDGER_TOTAL = 73194990831
EXPECTED_ACCOUNTS = 104
EXPECTED_JOURNALS = 851

LOCK_TIMEOUT_SECONDS = 120

print("=" * 72)
print("ENTERPRISE BUSINESS HEALTH INTELLIGENCE")
print("FINANCIAL SQL VIEW CREATION")
print("Stage 4.7.2.3.2 - Revised Implementation")
print("=" * 72)

print(f"Project root: {ROOT}")
print(f"Database: {DATABASE}")


# ============================================================
# 2. SUPPORT FUNCTIONS
# ============================================================

def require(condition, message):

    if not condition:
        raise ValueError(message)


def quote_identifier(value):

    return '"' + str(value).replace('"', '""') + '"'


def sql_literal(value):

    return "'" + str(value).replace("'", "''") + "'"


def money(value):

    if value is None:
        return ""

    return format(
        Decimal(int(value)) / Decimal(100),
        ".2f"
    )


def save_csv(data, filename):

    if not isinstance(data, pd.DataFrame):
        data = pd.DataFrame(data)

    data.to_csv(
        VALIDATION / filename,
        index=False
    )

    print(f"Saved: {filename}")


def configure_connection(connection):

    connection.execute(
        "PRAGMA busy_timeout = 120000"
    )

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )


# ============================================================
# 3. VALIDATION REGISTRIES
# ============================================================

tests = []
exceptions = []
inventory = []
ledger_reconciliation = []
earnings_reconciliation = []

source_rows_before = {}
source_rows_after = {}

committed = False
backup_path = None
backup_verified = False

connection = None
current_phase = "Initial configuration"


def check(name, expected, actual, blocking=True):

    passed = bool(expected == actual)

    tests.append({
        "Validation_Test": name,
        "Expected_Result": expected,
        "Actual_Result": actual,
        "Passed": passed,
        "Blocking_Control": blocking
    })

    if not passed:

        exceptions.append({
            "Implementation_Phase": current_phase,
            "Validation_Test": name,
            "Expected_Result": expected,
            "Actual_Result": actual,
            "Priority":
                "Critical" if blocking else "Review"
        })

    status = "PASS" if passed else "FAIL"

    print(f"{status}: {name}")

    if not passed:

        print(f"    Expected: {expected}")
        print(f"    Actual:   {actual}")

    return passed


def enforce_blocking_controls():

    failed = [
        t for t in tests
        if t["Blocking_Control"]
        and not t["Passed"]
    ]

    require(
        not failed,
        f"{len(failed)} blocking validation controls failed."
    )


def scalar(query, parameters=()):

    return connection.execute(
        query,
        parameters
    ).fetchone()[0]


# ============================================================
# 4. VIEW REGISTRY
# ============================================================

view_names = [
    "vw_fin_account_mapping",
    "vw_fin_journal_classification",
    "vw_fin_general_ledger",
    "vw_fin_account_activity",
    "vw_fin_monthly_trial_balance",
    "vw_fin_monthly_income_statement",
    "vw_fin_annual_income_statement",
    "vw_fin_cost_centre_expenses"
]

view_grains = [
    "Account",
    "Journal",
    "Ledger record",
    "Account and fiscal period",
    "Fiscal period movement",
    "Fiscal period",
    "Fiscal year",
    "Cost centre and fiscal period"
]

sql_views = {}


# ============================================================
# 5. PROTECTED IMPLEMENTATION
# ============================================================

try:

    # ========================================================
    # 5.1 PREIMPLEMENTATION CHECKS
    # ========================================================

    current_phase = "Preimplementation checks"

    print("\nPHASE 1: PREIMPLEMENTATION CHECKS")

    require(
        DATABASE.is_file(),
        f"Database does not exist: {DATABASE}"
    )

    previous_summary_path = (
        VALIDATION
        / "79_financial_sql_preimplementation_summary.txt"
    )

    previous_summary = previous_summary_path.read_text(
        encoding="utf-8"
    )

    require(
        "Technical preimplementation passed: True"
        in previous_summary,
        "Previous technical validation has not passed."
    )

    mapping_path = (
        VALIDATION
        / "64_financial_account_mapping.csv"
    )

    require(
        mapping_path.is_file(),
        "Financial account mapping file not found."
    )

    mapping = pd.read_csv(
        mapping_path,
        dtype=str,
        keep_default_na=False
    )

    required_columns = [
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

    require(
        set(required_columns).issubset(mapping.columns),
        "Required account mapping columns are missing."
    )

    check(
        "Financial account mapping records",
        EXPECTED_ACCOUNTS,
        len(mapping)
    )

    check(
        "Unique account mapping identifiers",
        True,
        bool(mapping["AccountID"].is_unique)
    )

    check(
        "Blank account mapping identifiers",
        0,
        int(
            mapping["AccountID"]
            .str.strip()
            .eq("")
            .sum()
        )
    )

    enforce_blocking_controls()


    # ========================================================
    # 5.2 DATABASE CONNECTION AND LOCK TEST
    # ========================================================

    current_phase = "Database connection and lock test"

    print("\nPHASE 2: DATABASE CONNECTION")

    # mode=rw prevents SQLite from creating an empty database.

    database_uri = (
        DATABASE.resolve().as_uri() + "?mode=rw"
    )

    connection = sqlite3.connect(
        database_uri,
        uri=True,
        timeout=LOCK_TIMEOUT_SECONDS,
        isolation_level=None
    )

    configure_connection(connection)

    print("Database connected successfully.")

    print("Testing database write availability...")

    try:

        connection.execute("BEGIN IMMEDIATE")
        connection.execute("ROLLBACK")

    except sqlite3.OperationalError as error:

        if connection.in_transaction:
            connection.execute("ROLLBACK")

        raise RuntimeError(
            "Unable to obtain database write access. "
            "Close DB Browser for SQLite and other "
            f"database connections. Original error: {error}"
        ) from error

    check(
        "Database write lock test",
        True,
        True
    )

    print("Database write availability confirmed.")

    check(
        "Foreign-key enforcement enabled",
        1,
        scalar("PRAGMA foreign_keys")
    )

    existing_objects = connection.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type IN ('table', 'view')
    """).fetchall()

    existing_names = {
        row[0].casefold()
        for row in existing_objects
    }

    existing_target_views = [
        name for name in view_names
        if name.casefold() in existing_names
    ]

    require(
        not existing_target_views,
        "Target database objects already exist: "
        + ", ".join(existing_target_views)
        + ". Existing objects will not be overwritten."
    )

    enforce_blocking_controls()


    # ========================================================
    # 5.3 DATABASE BACKUP
    # ========================================================

    current_phase = "Database backup"

    print("\nPHASE 3: DATABASE BACKUP")

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    backup_path = (
        BACKUPS
        / f"before_financial_views_{timestamp}.db"
    )

    # closing() explicitly closes the backup connection.
    # A standard sqlite3 context manager alone does not
    # guarantee that the connection is closed.

    with closing(
        sqlite3.connect(
            backup_path,
            timeout=LOCK_TIMEOUT_SECONDS
        )
    ) as backup_connection:

        backup_connection.execute(
            "PRAGMA busy_timeout = 120000"
        )

        connection.backup(
            backup_connection,
            pages=1000,
            sleep=0.25
        )

        backup_integrity = (
            backup_connection.execute(
                "PRAGMA integrity_check"
            ).fetchall()
        )

        backup_verified = (
            backup_integrity == [("ok",)]
        )

    check(
        "Database backup integrity",
        True,
        backup_verified
    )

    enforce_blocking_controls()

    print(f"Backup created: {backup_path}")


    # ========================================================
    # 5.4 START PROTECTED TRANSACTION
    # ========================================================

    current_phase = "Protected transaction initialization"

    print("\nPHASE 4: PROTECTED TRANSACTION")

    connection.execute("BEGIN IMMEDIATE")

    print("Protected transaction started.")

    source_tables = [

        row[0]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
              AND name NOT LIKE 'audit_%'
            ORDER BY name
        """)

    ]

    for table in source_tables:

        source_rows_before[table] = scalar(
            f"SELECT COUNT(*) "
            f"FROM {quote_identifier(table)}"
        )

    check(
        "Original business table count",
        EXPECTED_TABLES,
        len(source_tables)
    )

    check(
        "Original business record count",
        EXPECTED_BUSINESS_ROWS,
        sum(source_rows_before.values())
    )

    check(
        "Database integrity before implementation",
        True,
        connection.execute(
            "PRAGMA integrity_check"
        ).fetchall() == [("ok",)]
    )

    check(
        "Existing foreign-key violations",
        0,
        len(
            connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()
        )
    )

    enforce_blocking_controls()


    # ========================================================
    # 5.5 REQUIRED DATABASE ATTRIBUTE VALIDATION
    # ========================================================

    current_phase = "Required attribute validation"

    print("\nPHASE 5: DATABASE ATTRIBUTE VALIDATION")

    required_schema = {

        "Account": [
            "AccountID",
            "AccountNumber",
            "AccountName",
            "AccountType",
            "AccountSubType",
            "NormalBalance",
            "ParentAccountID",
            "IsActive"
        ],

        "JournalEntry": [
            "JournalEntryID",
            "EntryNumber",
            "PostingDate",
            "EntryType",
            "Description",
            "TotalAmount"
        ],

        "GLEntry": [
            "GLEntryID",
            "PostingDate",
            "FiscalYear",
            "FiscalPeriod",
            "AccountID",
            "CostCenterID",
            "VoucherType",
            "VoucherNumber",
            "SourceDocumentType",
            "SourceDocumentID",
            "SourceLineID",
            "Debit",
            "Credit",
            "Description"
        ],

        "CostCenter": [
            "CostCenterID"
        ]
    }

    for table, columns in required_schema.items():

        actual_columns = {

            row[1]

            for row in connection.execute(
                f"PRAGMA table_info("
                f"{quote_identifier(table)})"
            )

        }

        missing_columns = sorted(
            set(columns) - actual_columns
        )

        check(
            f"Required attributes: {table}",
            "",
            ", ".join(missing_columns)
        )

    enforce_blocking_controls()

    # Identify the cost-centre description column
    # without assuming an unverified attribute name.

    cost_center_columns = {

        row[1].casefold(): row[1]

        for row in connection.execute(
            'PRAGMA table_info("CostCenter")'
        )

    }

    cost_center_name_column = next(

        (
            cost_center_columns[name.casefold()]

            for name in [
                "CostCenterName",
                "Name",
                "CostCenterDescription",
                "Description"
            ]

            if name.casefold() in cost_center_columns
        ),

        None

    )

    if cost_center_name_column is None:

        cost_center_name_expression = (
            "CAST(c.CostCenterID AS TEXT)"
        )

        print(
            "Cost-centre name column not identified. "
            "Using the cost-centre identifier as its label."
        )

        exceptions.append({
            "Implementation_Phase": current_phase,
            "Validation_Test": "Cost-centre display label",
            "Expected_Result": "Named cost centre",
            "Actual_Result":
                "Identifier used as display label",
            "Priority": "Review"
        })

    else:

        cost_center_name_expression = (
            "c."
            + quote_identifier(cost_center_name_column)
        )

        print(
            "Cost-centre name attribute: "
            + cost_center_name_column
        )


    # ========================================================
    # 5.6 MONETARY PRECISION REVALIDATION
    # ========================================================

    current_phase = "Monetary precision revalidation"

    print("\nPHASE 6: MONETARY PRECISION VALIDATION")

    conversion_errors = 0
    debit_total = 0
    credit_total = 0
    absolute_total = 0
    assessed_rows = 0

    cursor = connection.execute("""
        SELECT
            Debit,
            Credit,

            CAST(
                ROUND(CAST(Debit AS REAL) * 100, 0)
                AS INTEGER
            ),

            CAST(
                ROUND(CAST(Credit AS REAL) * 100, 0)
                AS INTEGER
            )

        FROM GLEntry
    """)

    for debit, credit, sql_debit, sql_credit in cursor:

        assessed_rows += 1

        for raw, converted in [
            (debit, sql_debit),
            (credit, sql_credit)
        ]:

            try:

                value = Decimal(str(raw)) * 100

                if (
                    not value.is_finite()
                    or value < 0
                    or value != value.to_integral_value()
                    or value != converted
                ):

                    conversion_errors += 1

            except Exception:

                conversion_errors += 1

        if sql_debit is not None:
            debit_total += sql_debit
            absolute_total += abs(sql_debit)

        if sql_credit is not None:
            credit_total += sql_credit
            absolute_total += abs(sql_credit)

        if assessed_rows % 200000 == 0:

            print(
                f"Ledger records assessed: "
                f"{assessed_rows:,}"
            )

    check(
        "Source ledger records",
        EXPECTED_LEDGER_ROWS,
        assessed_rows
    )

    check(
        "Monetary conversion errors",
        0,
        conversion_errors
    )

    check(
        "Integer aggregation safety",
        True,
        absolute_total <= 2**63 - 1
    )

    check(
        "Source debit total",
        EXPECTED_LEDGER_TOTAL,
        debit_total
    )

    check(
        "Source credit total",
        EXPECTED_LEDGER_TOTAL,
        credit_total
    )

    check(
        "General ledger accounting balance",
        debit_total,
        credit_total
    )

    enforce_blocking_controls()


    # ========================================================
    # 6. GENERATE FINANCIAL SQL VIEWS
    # ========================================================

    current_phase = "SQL view generation"

    print("\nPHASE 7: GENERATING SQL VIEWS")

    mapping_values = []

    for _, row in mapping.iterrows():

        values = [
            row["AccountID"],
            row["AccountNumber"],
            row["AccountName"],
            row["AccountType"],
            row["AccountSubType"],
            row["NormalBalance"],
            row["Financial_Category"],
            row["Financial_Statement"],
            row["Management_Expense_Category"]
        ]

        mapping_values.append(
            "("
            + ", ".join(
                sql_literal(value)
                for value in values
            )
            + ")"
        )

    mapping_sql = ",\n".join(mapping_values)


    # ========================================================
    # VIEW 01: FINANCIAL ACCOUNT MAPPING
    # ========================================================

    sql_views["01_account_mapping.sql"] = f"""
CREATE VIEW vw_fin_account_mapping AS

WITH FinancialMapping (
    AccountID,
    ExpectedAccountNumber,
    ExpectedAccountName,
    ExpectedAccountType,
    ExpectedAccountSubType,
    ExpectedNormalBalance,
    FinancialCategory,
    FinancialStatement,
    ManagementExpenseCategory
) AS (

    VALUES
    {mapping_sql}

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
        WHEN a.AccountNumber = m.ExpectedAccountNumber
         AND a.AccountName = m.ExpectedAccountName
         AND a.AccountType = m.ExpectedAccountType
         AND a.AccountSubType = m.ExpectedAccountSubType
         AND a.NormalBalance = m.ExpectedNormalBalance
        THEN 1
        ELSE 0
    END AS MappingConsistent

FROM Account AS a

LEFT JOIN FinancialMapping AS m
    ON a.AccountID = m.AccountID;
"""


    # ========================================================
    # VIEW 02: JOURNAL CLASSIFICATION
    # ========================================================

    sql_views["02_journal_classification.sql"] = """
CREATE VIEW vw_fin_journal_classification AS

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

FROM JournalEntry;
"""


    # ========================================================
    # VIEW 03: ENRICHED GENERAL LEDGER
    # ========================================================

    sql_views["03_general_ledger.sql"] = f"""
CREATE VIEW vw_fin_general_ledger AS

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
            {cost_center_name_expression},
            CAST(c.CostCenterID AS TEXT)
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

    CAST(
        ROUND(CAST(g.Debit AS REAL) * 100, 0)
        AS INTEGER
    ) AS DebitMinor,

    CAST(
        ROUND(CAST(g.Credit AS REAL) * 100, 0)
        AS INTEGER
    ) AS CreditMinor,

    g.Description

FROM GLEntry AS g

LEFT JOIN vw_fin_account_mapping AS a
    ON g.AccountID = a.AccountID

LEFT JOIN vw_fin_journal_classification AS j
    ON g.SourceDocumentID = j.JournalEntryID

    AND (
        g.SourceDocumentType = 'JournalEntry'
        OR g.VoucherType = 'JournalEntry'
    )

LEFT JOIN CostCenter AS c
    ON g.CostCenterID = c.CostCenterID;
"""


    # ========================================================
    # VIEW 04: FINANCIAL ACCOUNT ACTIVITY
    # ========================================================

    sql_views["04_account_activity.sql"] = """
CREATE VIEW vw_fin_account_activity AS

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

    SUM(
        DebitMinor - CreditMinor
    ) AS NetDebitMovementMinor,

    SUM(
        CASE
            WHEN TransactionClassification = 'Opening'
            THEN DebitMinor - CreditMinor
            ELSE 0
        END
    ) AS OpeningMovementMinor,

    SUM(
        CASE
            WHEN TransactionClassification = 'Closing'
            THEN DebitMinor - CreditMinor
            ELSE 0
        END
    ) AS ClosingMovementMinor,

    SUM(
        CASE
            WHEN TransactionClassification = 'Ordinary'
            THEN DebitMinor - CreditMinor
            ELSE 0
        END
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
    FinancialCategory;
"""


    # ========================================================
    # VIEW 05: MONTHLY TRIAL BALANCE
    # ========================================================

    sql_views["05_monthly_trial_balance.sql"] = """
CREATE VIEW vw_fin_monthly_trial_balance AS

SELECT
    FiscalYear,
    FiscalPeriod,

    SUM(LedgerRecordCount) AS LedgerRecordCount,

    SUM(TotalDebitMinor) AS TotalDebitMinor,
    SUM(TotalCreditMinor) AS TotalCreditMinor,

    SUM(
        TotalDebitMinor - TotalCreditMinor
    ) AS BalanceDifferenceMinor,

    CASE
        WHEN SUM(TotalDebitMinor)
           = SUM(TotalCreditMinor)
        THEN 1
        ELSE 0
    END AS PeriodBalanced,

    'Monthly ledger movement'
        AS BalanceScope

FROM vw_fin_account_activity

GROUP BY
    FiscalYear,
    FiscalPeriod;
"""


    # ========================================================
    # VIEW 06: MONTHLY INCOME STATEMENT
    # ========================================================

    sql_views["06_monthly_income_statement.sql"] = """
CREATE VIEW vw_fin_monthly_income_statement AS

WITH MonthlyAmounts AS (

    SELECT
        FiscalYear,
        FiscalPeriod,

        SUM(
            CASE
                WHEN TransactionClassification = 'Ordinary'
                 AND FinancialCategory = 'Gross Operating Revenue'
                THEN CreditMinor - DebitMinor
                ELSE 0
            END
        ) AS GrossRevenueMinor,

        SUM(
            CASE
                WHEN TransactionClassification = 'Ordinary'
                 AND FinancialCategory = 'Contra Revenue'
                THEN DebitMinor - CreditMinor
                ELSE 0
            END
        ) AS RevenueDeductionsMinor,

        SUM(
            CASE
                WHEN TransactionClassification = 'Ordinary'
                 AND FinancialCategory = 'Cost of Goods Sold'
                THEN DebitMinor - CreditMinor
                ELSE 0
            END
        ) AS COGSMinor,

        SUM(
            CASE
                WHEN TransactionClassification = 'Ordinary'
                 AND FinancialCategory = 'Operating Expenses'
                THEN DebitMinor - CreditMinor
                ELSE 0
            END
        ) AS OperatingExpensesMinor,

        SUM(
            CASE
                WHEN TransactionClassification = 'Ordinary'
                 AND FinancialCategory = 'Other Income'
                THEN CreditMinor - DebitMinor
                ELSE 0
            END
        ) AS OtherIncomeMinor,

        SUM(
            CASE
                WHEN TransactionClassification = 'Ordinary'
                 AND FinancialCategory = 'Other Gains or Losses'
                THEN CreditMinor - DebitMinor
                ELSE 0
            END
        ) AS OtherGainsLossesMinor,

        SUM(
            CASE
                WHEN TransactionClassification = 'Ordinary'
                 AND FinancialCategory = 'Other Expenses'
                THEN DebitMinor - CreditMinor
                ELSE 0
            END
        ) AS OtherExpensesMinor,

        MIN(PostingDate) AS FirstPostingDate,
        MAX(PostingDate) AS LastPostingDate

    FROM vw_fin_general_ledger

    GROUP BY
        FiscalYear,
        FiscalPeriod

),

Profitability AS (

    SELECT
        *,

        GrossRevenueMinor
        - RevenueDeductionsMinor
        AS NetRevenueMinor,

        GrossRevenueMinor
        - RevenueDeductionsMinor
        - COGSMinor
        AS GrossProfitMinor,

        GrossRevenueMinor
        - RevenueDeductionsMinor
        - COGSMinor
        - OperatingExpensesMinor
        AS OperatingProfitMinor

    FROM MonthlyAmounts

)

SELECT
    *,

    CASE
        WHEN NetRevenueMinor > 0

        THEN 100.0 * GrossProfitMinor
             / NetRevenueMinor

        ELSE NULL
    END AS GrossProfitMarginPct,

    CASE
        WHEN NetRevenueMinor > 0

        THEN 100.0 * OperatingProfitMinor
             / NetRevenueMinor

        ELSE NULL
    END AS OperatingProfitMarginPct,

    OperatingProfitMinor
    + OtherIncomeMinor
    + OtherGainsLossesMinor
    - OtherExpensesMinor
    AS ProfitBeforeTaxMinor,

    'Unconfirmed' AS ReportingCurrency,

    'Provisional' AS ReportingStatus

FROM Profitability;
"""


    # ========================================================
    # VIEW 07: ANNUAL INCOME STATEMENT
    # ========================================================

    sql_views["07_annual_income_statement.sql"] = """
CREATE VIEW vw_fin_annual_income_statement AS

SELECT
    FiscalYear,

    COUNT(*) AS ObservedReportingPeriods,

    MIN(FirstPostingDate) AS FirstPostingDate,
    MAX(LastPostingDate) AS LastPostingDate,

    SUM(GrossRevenueMinor) AS GrossRevenueMinor,

    SUM(RevenueDeductionsMinor)
        AS RevenueDeductionsMinor,

    SUM(NetRevenueMinor) AS NetRevenueMinor,

    SUM(COGSMinor) AS COGSMinor,

    SUM(GrossProfitMinor) AS GrossProfitMinor,

    SUM(OperatingExpensesMinor)
        AS OperatingExpensesMinor,

    SUM(OperatingProfitMinor)
        AS OperatingProfitMinor,

    SUM(OtherIncomeMinor) AS OtherIncomeMinor,

    SUM(OtherGainsLossesMinor)
        AS OtherGainsLossesMinor,

    SUM(OtherExpensesMinor) AS OtherExpensesMinor,

    SUM(ProfitBeforeTaxMinor)
        AS ProfitBeforeTaxMinor,

    CASE
        WHEN SUM(NetRevenueMinor) > 0

        THEN 100.0 * SUM(GrossProfitMinor)
             / SUM(NetRevenueMinor)

        ELSE NULL
    END AS GrossProfitMarginPct,

    CASE
        WHEN SUM(NetRevenueMinor) > 0

        THEN 100.0 * SUM(OperatingProfitMinor)
             / SUM(NetRevenueMinor)

        ELSE NULL
    END AS OperatingProfitMarginPct,

    CASE
        WHEN COUNT(*) = 12
        THEN '12 periods observed'
        ELSE 'Partial year coverage'
    END AS PeriodCoverage,

    'Unconfirmed' AS ReportingCurrency,

    'Provisional' AS ReportingStatus

FROM vw_fin_monthly_income_statement

GROUP BY FiscalYear;
"""


    # ========================================================
    # VIEW 08: COST CENTRE EXPENSES
    # ========================================================

    sql_views["08_cost_centre_expenses.sql"] = """
CREATE VIEW vw_fin_cost_centre_expenses AS

SELECT
    FiscalYear,
    FiscalPeriod,

    CostCenterID,
    CostCenterName,

    COUNT(*) AS LedgerRecordCount,

    SUM(
        CASE
            WHEN FinancialCategory = 'Operating Expenses'
            THEN DebitMinor - CreditMinor
            ELSE 0
        END
    ) AS OperatingExpensesMinor,

    SUM(
        CASE
            WHEN FinancialCategory = 'Cost of Goods Sold'
            THEN DebitMinor - CreditMinor
            ELSE 0
        END
    ) AS COGSMinor,

    SUM(
        DebitMinor - CreditMinor
    ) AS CombinedOperatingCostsMinor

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
    CostCenterName;
"""


    # ========================================================
    # 7. CREATE SQL VIEWS
    # ========================================================

    current_phase = "Financial SQL view creation"

    print("\nPHASE 8: CREATING FINANCIAL VIEWS")

    for filename, statement in sql_views.items():

        connection.execute(statement)

        print(f"Created: {filename}")

    for name, grain, filename in zip(
        view_names,
        view_grains,
        sql_views.keys()
    ):

        record_count = scalar(
            f"SELECT COUNT(*) "
            f"FROM {quote_identifier(name)}"
        )

        inventory.append({
            "View_Name": name,
            "SQL_File": filename,
            "Analytical_Grain": grain,
            "Record_Count": record_count,
            "Reporting_Status": "Provisional"
        })

        print(
            f"{name}: {record_count:,} records"
        )


    # ========================================================
    # 8. ACCOUNT AND JOURNAL VALIDATION
    # ========================================================

    current_phase = "Account and journal validation"

    print("\nPHASE 9: ACCOUNT AND JOURNAL VALIDATION")

    check(
        "Financial account mapping count",
        EXPECTED_ACCOUNTS,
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
        EXPECTED_JOURNALS,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_journal_classification
        """)
    )

    check(
        "Unique journal entry numbers",
        EXPECTED_JOURNALS,
        scalar("""
            SELECT COUNT(DISTINCT EntryNumber)
            FROM JournalEntry
        """)
    )

    check(
        "Opening journal count",
        1,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_journal_classification
            WHERE JournalClassification = 'Opening'
        """)
    )

    check(
        "Closing journal count",
        6,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_journal_classification
            WHERE JournalClassification = 'Closing'
        """)
    )

    check(
        "Ordinary journal count",
        844,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_journal_classification
            WHERE JournalClassification = 'Ordinary'
        """)
    )

    enforce_blocking_controls()


    # ========================================================
    # 9. GENERAL LEDGER VALIDATION
    # ========================================================

    current_phase = "General ledger validation"

    print("\nPHASE 10: GENERAL LEDGER VALIDATION")

    ledger = connection.execute("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT GLEntryID),
            SUM(DebitMinor),
            SUM(CreditMinor),

            SUM(
                CASE
                    WHEN TransactionClassification = 'Opening'
                    THEN 1 ELSE 0
                END
            ),

            SUM(
                CASE
                    WHEN TransactionClassification = 'Closing'
                    THEN 1 ELSE 0
                END
            ),

            SUM(
                CASE
                    WHEN TransactionClassification = 'Unmatched Journal'
                    THEN 1 ELSE 0
                END
            ),

            SUM(
                CASE
                    WHEN FinancialCategory IS NULL
                    THEN 1 ELSE 0
                END
            )

        FROM vw_fin_general_ledger
    """).fetchone()

    (
        ledger_count,
        distinct_ledger_count,
        view_debit,
        view_credit,
        opening_records,
        closing_records,
        unmatched_journals,
        unmapped_accounts
    ) = ledger

    check(
        "Enriched ledger record count",
        EXPECTED_LEDGER_ROWS,
        ledger_count
    )

    check(
        "Duplicate ledger identifiers",
        0,
        ledger_count - distinct_ledger_count
    )

    check(
        "Enriched ledger debit total",
        debit_total,
        view_debit
    )

    check(
        "Enriched ledger credit total",
        credit_total,
        view_credit
    )

    check(
        "Opening ledger records",
        18,
        opening_records
    )

    check(
        "Closing ledger records",
        134,
        closing_records
    )

    check(
        "Unmatched journal records",
        0,
        unmatched_journals
    )

    check(
        "Unmapped ledger accounts",
        0,
        unmapped_accounts
    )

    check(
        "Unmatched cost-centre records",
        0,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_general_ledger

            WHERE CostCenterName =
                'Unmatched cost centre'
        """)
    )

    check(
        "Unallocated cost-centre records preserved",
        115623,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_general_ledger
            WHERE CostCenterID IS NULL
        """)
    )

    ledger_reconciliation = [

        {
            "Measure": "Ledger records",
            "Source_Value": EXPECTED_LEDGER_ROWS,
            "View_Value": ledger_count,
            "Difference":
                ledger_count - EXPECTED_LEDGER_ROWS
        },

        {
            "Measure": "Debit scaled integer",
            "Source_Value": debit_total,
            "View_Value": view_debit,
            "Difference": view_debit - debit_total
        },

        {
            "Measure": "Credit scaled integer",
            "Source_Value": credit_total,
            "View_Value": view_credit,
            "Difference": view_credit - credit_total
        },

        {
            "Measure": "Debit monetary amount",
            "Source_Value": money(debit_total),
            "View_Value": money(view_debit),
            "Difference":
                money(view_debit - debit_total)
        },

        {
            "Measure": "Credit monetary amount",
            "Source_Value": money(credit_total),
            "View_Value": money(view_credit),
            "Difference":
                money(view_credit - credit_total)
        }

    ]

    enforce_blocking_controls()


    # ========================================================
    # 10. INDEPENDENT JOURNAL RELATIONSHIP VALIDATION
    # ========================================================

    current_phase = "Journal relationship validation"

    print("\nPHASE 11: JOURNAL RELATIONSHIP VALIDATION")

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
        "Journal records represented in ledger",
        EXPECTED_JOURNALS,
        scalar("""
            SELECT COUNT(DISTINCT JournalEntryID)
            FROM vw_fin_general_ledger
        """)
    )

    check(
        "Journal relationship discrepancies",
        0,
        scalar("""
            SELECT COUNT(*)

            FROM vw_fin_general_ledger AS g

            LEFT JOIN JournalEntry AS j
                ON g.VoucherNumber = j.EntryNumber

            WHERE (
                g.SourceDocumentType = 'JournalEntry'
                OR g.VoucherType = 'JournalEntry'
            )

            AND (
                j.JournalEntryID IS NULL
                OR g.JournalEntryID IS NULL
                OR j.JournalEntryID <> g.JournalEntryID
                OR j.PostingDate IS NOT g.PostingDate
            )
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

                HAVING SUM(DebitMinor)
                    <> SUM(CreditMinor)

            )
        """)
    )

    enforce_blocking_controls()


    # ========================================================
    # 11. ACCOUNT ACTIVITY AND MONTHLY BALANCE
    # ========================================================

    current_phase = "Account activity and trial balance"

    print("\nPHASE 12: ACCOUNT ACTIVITY VALIDATION")

    check(
        "Account-period activity groups",
        2247,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_account_activity
        """)
    )

    check(
        "Account activity ledger records",
        EXPECTED_LEDGER_ROWS,
        scalar("""
            SELECT SUM(LedgerRecordCount)
            FROM vw_fin_account_activity
        """)
    )

    check(
        "Account activity debit reconciliation",
        debit_total,
        scalar("""
            SELECT SUM(TotalDebitMinor)
            FROM vw_fin_account_activity
        """)
    )

    check(
        "Account activity credit reconciliation",
        credit_total,
        scalar("""
            SELECT SUM(TotalCreditMinor)
            FROM vw_fin_account_activity
        """)
    )

    check(
        "Account movement classification reconciliation",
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

    check(
        "Monthly trial balance periods",
        38,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_monthly_trial_balance
        """)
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

    enforce_blocking_controls()


    # ========================================================
    # 12. INCOME STATEMENT VALIDATION
    # ========================================================

    current_phase = "Income statement validation"

    print("\nPHASE 13: INCOME STATEMENT VALIDATION")

    check(
        "Monthly income statement periods",
        38,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_monthly_income_statement
        """)
    )

    check(
        "Annual income statement periods",
        4,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_annual_income_statement
        """)
    )

    check(
        "Monthly profitability formula exceptions",
        0,
        scalar("""
            SELECT COUNT(*)
            FROM vw_fin_monthly_income_statement

            WHERE NetRevenueMinor <>
                GrossRevenueMinor - RevenueDeductionsMinor

            OR GrossProfitMinor <>
                NetRevenueMinor - COGSMinor

            OR OperatingProfitMinor <>
                GrossProfitMinor - OperatingExpensesMinor

            OR ProfitBeforeTaxMinor <>
                OperatingProfitMinor
                + OtherIncomeMinor
                + OtherGainsLossesMinor
                - OtherExpensesMinor
        """)
    )

    financial_columns = [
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

    monthly_totals = connection.execute(

        "SELECT "
        + ", ".join(
            f"SUM({quote_identifier(column)})"
            for column in financial_columns
        )
        + " FROM vw_fin_monthly_income_statement"

    ).fetchone()

    annual_totals = connection.execute(

        "SELECT "
        + ", ".join(
            f"SUM({quote_identifier(column)})"
            for column in financial_columns
        )
        + " FROM vw_fin_annual_income_statement"

    ).fetchone()

    for column, monthly_value, annual_value in zip(
        financial_columns,
        monthly_totals,
        annual_totals
    ):

        check(
            f"Monthly-to-annual reconciliation: {column}",
            monthly_value,
            annual_value
        )

    enforce_blocking_controls()


    # ========================================================
    # 13. COST CENTRE VALIDATION
    # ========================================================

    current_phase = "Cost-centre validation"

    print("\nPHASE 14: COST-CENTRE VALIDATION")

    monthly_costs = connection.execute("""
        SELECT
            FiscalYear,
            FiscalPeriod,
            OperatingExpensesMinor,
            COGSMinor

        FROM vw_fin_monthly_income_statement

        ORDER BY FiscalYear, FiscalPeriod
    """).fetchall()

    cost_centre_totals = {

        (year, period): (expenses, cogs)

        for year, period, expenses, cogs
        in connection.execute("""
            SELECT
                FiscalYear,
                FiscalPeriod,
                SUM(OperatingExpensesMinor),
                SUM(COGSMinor)

            FROM vw_fin_cost_centre_expenses

            GROUP BY FiscalYear, FiscalPeriod
        """)

    }

    cost_reconciliation_errors = 0

    for year, period, expenses, cogs in monthly_costs:

        actual = cost_centre_totals.get(
            (year, period),
            (0, 0)
        )

        if actual != (expenses, cogs):

            cost_reconciliation_errors += 1

    check(
        "Cost-centre monthly reconciliation exceptions",
        0,
        cost_reconciliation_errors
    )

    check(
        "Combined operating cost formula exceptions",
        0,
        scalar("""
            SELECT COUNT(*)

            FROM vw_fin_cost_centre_expenses

            WHERE CombinedOperatingCostsMinor <>

                OperatingExpensesMinor + COGSMinor
        """)
    )

    enforce_blocking_controls()


    # ========================================================
    # 14. ANNUAL EARNINGS RECONCILIATION
    # ========================================================

    current_phase = "Annual earnings reconciliation"

    print("\nPHASE 15: ANNUAL EARNINGS RECONCILIATION")

    annual = pd.read_sql_query("""
        SELECT *
        FROM vw_fin_annual_income_statement
        ORDER BY FiscalYear
    """, connection)

    closing_entries = pd.read_sql_query("""
        SELECT
            FiscalYear,

            COUNT(DISTINCT JournalEntryID)
                AS ClosingJournalCount,

            SUM(
                CreditMinor - DebitMinor
            ) AS RecordedEarningsMinor

        FROM vw_fin_general_ledger

        WHERE EntryType =
            'Year-End Close - Income Summary to Retained Earnings'

        AND AccountNumber = '3030'

        GROUP BY FiscalYear
    """, connection)

    check(
        "Historical earnings transfer journals",
        3,
        int(
            closing_entries[
                "ClosingJournalCount"
            ].sum()
        )
    )

    check(
        "Historical retained earnings transfers",
        1474827422,
        int(
            closing_entries[
                "RecordedEarningsMinor"
            ].sum()
        )
    )

    closing_lookup = closing_entries.set_index(
        "FiscalYear"
    ).to_dict("index")

    for _, row in annual.iterrows():

        year = int(row["FiscalYear"])

        calculated = int(
            row["ProfitBeforeTaxMinor"]
        )

        reference = closing_lookup.get(year)

        if reference is None:

            recorded = None
            difference = None
            status = "No closing benchmark"

        else:

            recorded = int(
                reference["RecordedEarningsMinor"]
            )

            difference = calculated - recorded

            status = (
                "Exact match"
                if difference == 0
                else "Investigation required"
            )

            # Closing transfers are a provisional
            # comparison benchmark, not certified profit.

            check(
                f"Annual earnings reconciliation {year}",
                recorded,
                calculated,
                blocking=False
            )

        earnings_reconciliation.append({

            "FiscalYear": year,

            "ObservedReportingPeriods":
                int(row["ObservedReportingPeriods"]),

            "PeriodCoverage":
                row["PeriodCoverage"],

            "CalculatedProfitBeforeTax":
                money(calculated),

            "RecordedEarningsTransfer":
                money(recorded),

            "Difference":
                money(difference),

            "ReconciliationStatus":
                status,

            "BusinessDefinitionConfirmed":
                False

        })

    enforce_blocking_controls()


    # ========================================================
    # 15. ORIGINAL DATABASE PROTECTION
    # ========================================================

    current_phase = "Original database protection"

    print("\nPHASE 16: DATABASE PROTECTION VALIDATION")

    for table in source_tables:

        source_rows_after[table] = scalar(
            f"SELECT COUNT(*) "
            f"FROM {quote_identifier(table)}"
        )

    check(
        "Original business table counts preserved",
        True,
        source_rows_before == source_rows_after
    )

    check(
        "Original business record count preserved",
        EXPECTED_BUSINESS_ROWS,
        sum(source_rows_after.values())
    )

    check(
        "Connection-level data modification count",
        0,
        connection.total_changes
    )

    check(
        "Database integrity after view creation",
        True,
        connection.execute(
            "PRAGMA integrity_check"
        ).fetchall() == [("ok",)]
    )

    check(
        "Foreign-key violations after view creation",
        0,
        len(
            connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()
        )
    )

    actual_view_names = {

        row[0]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
        """)

    }

    check(
        "All eight financial views created",
        True,
        set(view_names).issubset(actual_view_names)
    )

    check(
        "Financial view inventory count",
        8,
        len(inventory)
    )

    enforce_blocking_controls()


    # ========================================================
    # 16. TRANSACTION COMMIT
    # ========================================================

    current_phase = "Transaction commit"

    print("\nPHASE 17: COMMITTING FINANCIAL VIEWS")

    connection.execute("COMMIT")

    committed = True

    print("Financial views committed successfully.")


    # ========================================================
    # 17. EXPORT SQL SOURCE FILES
    # ========================================================

    current_phase = "SQL source file export"

    print("\nPHASE 18: EXPORTING SQL SOURCE FILES")

    for filename, statement in sql_views.items():

        sql_path = VIEWS / filename

        sql_path.write_text(
            statement.strip() + "\n",
            encoding="utf-8"
        )

        print(f"Saved: {sql_path.name}")

    check(
        "SQL source files exported",
        8,
        sum(
            (VIEWS / filename).is_file()
            for filename in sql_views
        )
    )


# ============================================================
# 18. EXCEPTION HANDLING AND ROLLBACK
# ============================================================

except Exception as error:

    if (
        connection is not None
        and connection.in_transaction
    ):

        connection.execute("ROLLBACK")

        print("\nDatabase transaction rolled back.")

    exceptions.append({

        "Implementation_Phase": current_phase,

        "Validation_Test":
            "Implementation exception",

        "Expected_Result":
            "Successful implementation",

        "Actual_Result":
            str(error),

        "Priority":
            "Critical"

    })

    print("\n" + "=" * 72)
    print("IMPLEMENTATION ERROR")
    print("=" * 72)

    print(f"Failure phase: {current_phase}")
    print(f"Error type: {type(error).__name__}")
    print(f"Error message: {error}")

    if "locked" in str(error).lower():

        print(
            "\nDATABASE LOCK RECOVERY:"
            "\n1. Close DB Browser for SQLite."
            "\n2. Close other SQLite connections."
            "\n3. Stop relevant running database scripts."
            "\n4. Do not delete database journal files."
            "\n5. Rerun this script after releasing the lock."
        )

    if committed:

        print(
            "\nThe database transaction was already committed."
            "\nThe subsequent failure did not roll back "
            "the committed views."
        )

    print("\nTechnical traceback:")

    traceback.print_exc()


finally:

    if connection is not None:

        connection.close()

        print("\nDatabase connection closed.")


# ============================================================
# 19. PREPARE VALIDATION REPORTS
# ============================================================

inventory_df = pd.DataFrame(
    inventory,
    columns=[
        "View_Name",
        "SQL_File",
        "Analytical_Grain",
        "Record_Count",
        "Reporting_Status"
    ]
)

inventory_df["Committed_To_Database"] = committed

tests_df = pd.DataFrame(
    tests,
    columns=[
        "Validation_Test",
        "Expected_Result",
        "Actual_Result",
        "Passed",
        "Blocking_Control"
    ]
)

exceptions_df = pd.DataFrame(
    exceptions,
    columns=[
        "Implementation_Phase",
        "Validation_Test",
        "Expected_Result",
        "Actual_Result",
        "Priority"
    ]
)

ledger_df = pd.DataFrame(
    ledger_reconciliation,
    columns=[
        "Measure",
        "Source_Value",
        "View_Value",
        "Difference"
    ]
)

earnings_df = pd.DataFrame(
    earnings_reconciliation,
    columns=[
        "FiscalYear",
        "ObservedReportingPeriods",
        "PeriodCoverage",
        "CalculatedProfitBeforeTax",
        "RecordedEarningsTransfer",
        "Difference",
        "ReconciliationStatus",
        "BusinessDefinitionConfirmed"
    ]
)


# ============================================================
# 20. EXPORT VALIDATION FILES
# ============================================================

print("\nPHASE 19: EXPORTING VALIDATION REPORTS")

save_csv(
    inventory_df,
    "80_financial_view_inventory.csv"
)

save_csv(
    tests_df,
    "81_financial_view_validation.csv"
)

save_csv(
    ledger_df,
    "82_financial_ledger_reconciliation.csv"
)

save_csv(
    earnings_df,
    "83_annual_earnings_reconciliation.csv"
)

save_csv(
    exceptions_df,
    "84_financial_view_exceptions.csv"
)


# ============================================================
# 21. FINAL QUALITY CONTROL
# ============================================================

passed_tests = int(
    tests_df["Passed"].sum()
)

failed_tests = len(tests_df) - passed_tests

critical_exceptions = int(
    (
        exceptions_df["Priority"] == "Critical"
    ).sum()
)

review_exceptions = int(
    (
        exceptions_df["Priority"] == "Review"
    ).sum()
)

technical_passed = (
    committed
    and len(inventory) == 8
    and critical_exceptions == 0
)

source_counts_preserved = (
    bool(source_rows_before)
    and source_rows_before == source_rows_after
)

exception_details = (

    exceptions_df.to_string(index=False)

    if not exceptions_df.empty

    else "No implementation exceptions recorded."

)


# ============================================================
# 22. FINAL IMPLEMENTATION SUMMARY
# ============================================================

summary = f"""
============================================================
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
FINANCIAL SQL VIEW CREATION
STAGE 4.7.2.3.2
============================================================

Assessment date: {datetime.now():%Y-%m-%d %H:%M:%S}
Implementation version: 2.0

PROJECT CONFIGURATION
------------------------------------------------------------
Project root: {ROOT}
Database: {DATABASE}
Connection timeout: {LOCK_TIMEOUT_SECONDS} seconds

DATABASE PROTECTION
------------------------------------------------------------
Database backup: {backup_path}
Backup integrity verified: {backup_verified}
Business tables assessed: {len(source_rows_before)}
Business records before: {sum(source_rows_before.values()):,}
Business records after: {sum(source_rows_after.values()):,}
Business table counts preserved: {source_counts_preserved}
Transaction committed: {committed}

FINANCIAL VIEW INVENTORY
------------------------------------------------------------
{inventory_df.to_string(index=False)}

LEDGER RECONCILIATION
------------------------------------------------------------
{ledger_df.to_string(index=False)}

ANNUAL EARNINGS RECONCILIATION
------------------------------------------------------------
{earnings_df.to_string(index=False)}

VALIDATION RESULTS
------------------------------------------------------------
{tests_df.to_string(index=False)}

QUALITY CONTROL
------------------------------------------------------------
Validation controls assessed: {len(tests_df)}
Validation controls passed: {passed_tests}
Validation controls failed: {failed_tests}
Critical exceptions: {critical_exceptions}
Review exceptions: {review_exceptions}

EXCEPTION DETAILS
------------------------------------------------------------
{exception_details}

FINAL ASSESSMENT
------------------------------------------------------------
Financial views committed: {len(inventory) if committed else 0}
Technical view implementation passed: {technical_passed}
Financial reporting currency confirmed: False
Financial KPIs certified: 0
Budget variance approved: False
Financial reporting approved: False
Further precision and aggregation validation required: True

IMPLEMENTATION NOTES
------------------------------------------------------------
1. Financial views are provisional analytical objects.
2. Original business tables are not intentionally modified.
3. Monetary amounts use validated scaled integers.
4. Opening and closing journals remain in the full ledger.
5. Opening and closing journals are excluded from period profit.
6. Monthly trial balance represents ledger movements.
7. Annual earnings differences require business review.
8. Partial-year results require comparable-period analysis.
9. Currency and tax treatment remain unconfirmed.
10. Independent financial formula validation remains pending.

============================================================
"""

summary_path = (
    VALIDATION
    / "85_financial_view_creation_summary.txt"
)

summary_path.write_text(
    summary,
    encoding="utf-8"
)

print(summary)

print(f"Summary saved: {summary_path}")

if not technical_passed:

    print(
        "\nIMPLEMENTATION REQUIRES REVIEW."
        "\nReview the exception details before proceeding."
    )

    raise SystemExit(1)

print("=" * 72)
print("FINANCIAL SQL VIEW IMPLEMENTATION COMPLETED")
print("=" * 72)
