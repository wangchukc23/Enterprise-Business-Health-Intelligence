# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 4.7.2.2: Financial Metric Definitions
# PURPOSE: Account classification and formula assessment
# ============================================================

from pathlib import Path
from datetime import datetime
from decimal import Decimal, localcontext
from collections import defaultdict

import sqlite3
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
            / "55_account_classification.csv"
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

VALIDATION = ROOT / "04_SQL" / "Validation"

print("=" * 72)
print("FINANCIAL METRIC DEFINITION AND FORMULA VALIDATION")
print("Stage 4.7.2.2")
print("=" * 72)

# ============================================================
# 2. SUPPORT FUNCTIONS
# ============================================================

def require(condition, message):
    if not condition:
        raise ValueError(message)

def save_csv(data, filename):

    if not isinstance(data, pd.DataFrame):
        data = pd.DataFrame(data)

    data.to_csv(
        VALIDATION / filename,
        index=False
    )

    print(f"Saved: {filename}")

def exact_decimal(value):

    require(
        value is not None,
        "Unexpected missing monetary value."
    )

    result = Decimal(str(value))

    require(
        result.is_finite(),
        "Non-finite monetary value."
    )

    return result

def ratio(numerator, denominator):

    if denominator <= 0:
        return None

    return str(
        (
            numerator / denominator * 100
        ).quantize(Decimal("0.0001"))
    )

# ============================================================
# 3. LOAD CHART OF ACCOUNTS
# ============================================================

accounts = pd.read_csv(
    VALIDATION / "55_account_classification.csv",
    dtype=str,
    keep_default_na=False
)

require(
    len(accounts) == 104,
    "Unexpected chart of accounts count."
)

require(
    accounts["AccountID"].is_unique,
    "Duplicate account identifiers."
)

require(
    accounts["AccountNumber"].is_unique,
    "Duplicate account numbers."
)

# ============================================================
# 4. FINANCIAL CLASSIFICATION RULES
# ============================================================

CATEGORY_MAP = {

    ("Revenue", "Operating Revenue"):
        "Gross Operating Revenue",

    ("Revenue", "Contra Revenue"):
        "Contra Revenue",

    ("Expense", "COGS"):
        "Cost of Goods Sold",

    ("Expense", "Operating Expense"):
        "Operating Expenses",

    ("Revenue", "Other Income"):
        "Other Income",

    ("Revenue", "Other Income or Expense"):
        "Other Gains or Losses",

    ("Expense", "Other Expense"):
        "Other Expenses",

    ("Asset", "Current Asset"):
        "Current Assets",

    ("Asset", "Contra Current Asset"):
        "Contra Current Assets",

    ("Asset", "Fixed Asset"):
        "Gross Fixed Assets",

    ("Asset", "Contra Fixed Asset"):
        "Accumulated Depreciation",

    ("Asset", "Noncurrent Asset"):
        "Other Noncurrent Assets",

    ("Liability", "Current Liability"):
        "Current Liabilities",

    ("Liability", "Long-Term Liability"):
        "Long-Term Liabilities",

    ("Equity", "Equity"):
        "Equity",

    ("Equity", "Contra Equity"):
        "Contra Equity",

    ("Equity", "Closing"):
        "Closing Account"
}

def financial_category(row):

    if row["AccountSubType"] == "Header":
        return "Header Account"

    return CATEGORY_MAP.get(
        (
            row["AccountType"],
            row["AccountSubType"]
        ),
        "Unclassified"
    )

accounts["Financial_Category"] = accounts.apply(
    financial_category,
    axis=1
)

require(
    not (
        accounts["Financial_Category"]
        == "Unclassified"
    ).any(),
    "Unclassified financial accounts detected."
)

# ============================================================
# 5. FINANCIAL STATEMENT CLASSIFICATION
# ============================================================

def statement_type(row):

    category = row["Financial_Category"]

    if category == "Header Account":
        return "Header"

    if category == "Closing Account":
        return "Closing Control"

    if row["AccountType"] in [
        "Revenue", "Expense"
    ]:
        return "Income Statement"

    return "Balance Sheet"

accounts["Financial_Statement"] = accounts.apply(
    statement_type,
    axis=1
)

accounts["Reporting_Sign"] = accounts[
    "AccountType"
].map({
    "Asset": "Debit minus Credit",
    "Expense": "Debit minus Credit",
    "Revenue": "Credit minus Debit",
    "Liability": "Credit minus Debit",
    "Equity": "Credit minus Debit"
})

# ============================================================
# 6. MANAGEMENT EXPENSE CLASSIFICATION
# ============================================================

EXPENSE_GROUPS = {

    "Salaries and Wages": [
        "6010", "6020", "6030", "6040",
        "6050", "6230", "6240", "6250",
        "6260", "6280"
    ],

    "Payroll Taxes and Benefits": ["6060"],

    "Rent and Facilities": ["6070", "6080"],

    "Utilities and Insurance": ["6090", "6100"],

    "Office and Warehouse Supplies": [
        "6110", "6210"
    ],

    "Repairs and Maintenance": ["6120"],

    "Depreciation": ["6130"],

    "IT and Software": ["6140"],

    "Marketing and Promotion": ["6150"],

    "Travel and Entertainment": ["6160"],

    "Bad Debt": ["6170"],

    "Professional Fees": ["6180"],

    "Banking Fees": ["6190"],

    "Administrative Expenses": ["6200"],

    "Research and Development": ["6220"],

    "Factory Overhead": ["6270"],

    "Sales Commissions": ["6290"]
}

expense_map = {
    number: category
    for category, numbers in EXPENSE_GROUPS.items()
    for number in numbers
}

accounts["Management_Expense_Category"] = (
    accounts["AccountNumber"]
    .map(expense_map)
    .fillna("Not applicable")
)

operating_accounts = accounts[
    accounts["Financial_Category"]
    == "Operating Expenses"
]

require(
    len(operating_accounts) == 29,
    "Unexpected operating expense account count."
)

require(
    set(operating_accounts["AccountNumber"])
    == set(expense_map),
    "Operating expense classification mismatch."
)

# ============================================================
# 7. SPECIAL ACCOUNT TREATMENT
# ============================================================

SPECIAL_ACCOUNTS = {

    "8010": "Investigate closing entries",

    "8020": "Investigate suspense and clearing",

    "1090": "Investigate manufacturing clearing",

    "3030": "Validate retained earnings balance",

    "3050": "Prevent double-counting earnings",

    "1010": "Validate opening cash balance",

    "1020": "Reconcile gross receivables",

    "1030": "Deduct doubtful account allowance",

    "2010": "Reconcile outstanding payables",

    "2110": "Reconcile notes payable",

    "2120": "Review lease liability",

    "7020": "Separate disposal gains and losses",

    "7040": "Separate foreign exchange gains and losses"
}

def special_treatment(row):

    if row["Financial_Category"] == "Header Account":
        return "Investigate direct ledger postings"

    return SPECIAL_ACCOUNTS.get(
        row["AccountNumber"],
        "Standard classification review"
    )

accounts["Special_Treatment"] = accounts.apply(
    special_treatment,
    axis=1
)

accounts["Historical_Transactions_Retained"] = True

accounts["Classification_Status"] = (
    "Proposed from chart of accounts"
)

accounts["Classification_Approved"] = False

account_lookup = accounts.set_index(
    "AccountID"
).to_dict("index")

# ============================================================
# 8. OPEN DATABASE IN READ-ONLY MODE
# ============================================================

connection = sqlite3.connect(
    DATABASE.resolve().as_uri() + "?mode=ro",
    uri=True,
    timeout=60
)

connection.execute("PRAGMA query_only = ON")
connection.execute("BEGIN")

monthly_groups = defaultdict(
    lambda: Decimal("0")
)

monthly_controls = defaultdict(
    lambda: {
        "debit": Decimal("0"),
        "credit": Decimal("0"),
        "records": 0
    }
)

account_activity = defaultdict(
    lambda: {
        "debit": Decimal("0"),
        "credit": Decimal("0"),
        "records": 0
    }
)

transaction_types = defaultdict(
    lambda: {
        "debit": Decimal("0"),
        "credit": Decimal("0"),
        "records": 0
    }
)

special_activity = defaultdict(
    lambda: {
        "debit": Decimal("0"),
        "credit": Decimal("0"),
        "records": 0
    }
)

ledger_rows = 0

try:

    # ========================================================
    # 9. RECONCILE ACCOUNT METADATA
    # ========================================================

    database_accounts = pd.read_sql_query(
        """
        SELECT
            AccountID,
            AccountNumber,
            AccountName,
            AccountType,
            AccountSubType,
            NormalBalance
        FROM Account
        """,
        connection
    ).fillna("").astype(str)

    comparison_fields = [
        "AccountID",
        "AccountNumber",
        "AccountName",
        "AccountType",
        "AccountSubType",
        "NormalBalance"
    ]

    expected = accounts[
        comparison_fields
    ].sort_values(
        "AccountID"
    ).reset_index(drop=True)

    actual = database_accounts[
        comparison_fields
    ].sort_values(
        "AccountID"
    ).reset_index(drop=True)

    require(
        expected.equals(actual),
        "Chart of accounts metadata mismatch."
    )

    print("Account metadata reconciled.")

    # ========================================================
    # 10. EXACT GENERAL LEDGER ASSESSMENT
    # ========================================================

    print("Assessing ledger transactions...")

    with localcontext() as ctx:

        ctx.prec = 100

        cursor = connection.execute("""
            SELECT
                AccountID,
                FiscalYear,
                FiscalPeriod,
                Debit,
                Credit,
                VoucherType,
                SourceDocumentType
            FROM GLEntry
        """)

        while True:

            batch = cursor.fetchmany(20000)

            if not batch:
                break

            for (
                account_id,
                year,
                period,
                debit,
                credit,
                voucher_type,
                source_type
            ) in batch:

                account_id = str(account_id)

                require(
                    account_id in account_lookup,
                    "Unmatched ledger account."
                )

                account = account_lookup[
                    account_id
                ]

                debit = exact_decimal(debit)
                credit = exact_decimal(credit)

                category = account[
                    "Financial_Category"
                ]

                account_number = account[
                    "AccountNumber"
                ]

                ledger_rows += 1

                # Account-level activity

                activity = account_activity[
                    account_id
                ]

                activity["debit"] += debit
                activity["credit"] += credit
                activity["records"] += 1

                # Monthly accounting controls

                period_key = (year, period)

                control = monthly_controls[
                    period_key
                ]

                control["debit"] += debit
                control["credit"] += credit
                control["records"] += 1

                # Transaction category diagnostics

                type_key = (
                    voucher_type,
                    source_type,
                    category
                )

                transaction = transaction_types[
                    type_key
                ]

                transaction["debit"] += debit
                transaction["credit"] += credit
                transaction["records"] += 1

                # Investigate special account activity

                if (
                    account_number in SPECIAL_ACCOUNTS
                    or category == "Header Account"
                ):

                    special_key = (
                        account_id,
                        year,
                        period,
                        voucher_type,
                        source_type
                    )

                    special = special_activity[
                        special_key
                    ]

                    special["debit"] += debit
                    special["credit"] += credit
                    special["records"] += 1

                # Preliminary reporting amounts.
                # No closing entries are excluded yet.

                if account["AccountType"] in [
                    "Revenue",
                    "Liability",
                    "Equity"
                ]:

                    signed_amount = credit - debit

                else:

                    signed_amount = debit - credit

                monthly_groups[
                    (year, period, category)
                ] += signed_amount

        # ====================================================
        # 11. ENTERPRISE LEDGER CONTROL
        # ====================================================

        total_debit = sum(
            (
                item["debit"]
                for item in account_activity.values()
            ),
            Decimal("0")
        )

        total_credit = sum(
            (
                item["credit"]
                for item in account_activity.values()
            ),
            Decimal("0")
        )

        ledger_difference = (
            total_debit - total_credit
        )

    # ========================================================
    # 12. JOURNAL ENTRY TYPE ASSESSMENT
    # ========================================================

    journal_types = pd.read_sql_query("""
        SELECT
            EntryType,
            COUNT(*) AS Journal_Record_Count
        FROM JournalEntry
        GROUP BY EntryType
        ORDER BY Journal_Record_Count DESC
    """, connection)

    integrity_passed = (
        connection.execute(
            "PRAGMA integrity_check"
        ).fetchall() == [("ok",)]
    )

    fk_violations = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

finally:

    connection.close()

# ============================================================
# 13. ACCOUNT ACTIVITY RECONCILIATION
# ============================================================

activity_records = []

with localcontext() as ctx:

    ctx.prec = 100

    for account_id, account in account_lookup.items():

        values = account_activity.get(
            account_id,
            {
                "debit": Decimal("0"),
                "credit": Decimal("0"),
                "records": 0
            }
        )

        activity_records.append({

            "AccountID": account_id,

            "AccountNumber":
                account["AccountNumber"],

            "AccountName":
                account["AccountName"],

            "Financial_Category":
                account["Financial_Category"],

            "IsActive":
                account["IsActive"],

            "Ledger_Record_Count":
                values["records"],

            "Exact_Total_Debit":
                str(values["debit"]),

            "Exact_Total_Credit":
                str(values["credit"]),

            "Net_Debit_Movement":
                str(
                    values["debit"]
                    - values["credit"]
                ),

            "Has_Ledger_Activity":
                values["records"] > 0
        })

activity_df = pd.DataFrame(activity_records)

header_activity = activity_df[
    (
        activity_df["Financial_Category"]
        == "Header Account"
    )
    &
    activity_df["Has_Ledger_Activity"]
]

inactive_activity = activity_df[
    (
        activity_df["IsActive"] == "0"
    )
    &
    activity_df["Has_Ledger_Activity"]
]

# ============================================================
# 14. MONTHLY LEDGER BALANCE CONTROLS
# ============================================================

control_records = []

with localcontext() as ctx:

    ctx.prec = 100

    for (year, period), values in sorted(
        monthly_controls.items()
    ):

        difference = (
            values["debit"]
            - values["credit"]
        )

        control_records.append({

            "FiscalYear": year,

            "FiscalPeriod": period,

            "Ledger_Record_Count":
                values["records"],

            "Exact_Total_Debit":
                str(values["debit"]),

            "Exact_Total_Credit":
                str(values["credit"]),

            "Debit_Credit_Difference":
                str(difference),

            "Period_Balanced":
                difference == 0
        })

controls_df = pd.DataFrame(control_records)

# ============================================================
# 15. TRANSACTION TYPE REVIEW
# ============================================================

transaction_records = []

for key, values in transaction_types.items():

    voucher, source, category = key

    transaction_records.append({

        "VoucherType": voucher,

        "SourceDocumentType": source,

        "Financial_Category": category,

        "Ledger_Record_Count":
            values["records"],

        "Exact_Total_Debit":
            str(values["debit"]),

        "Exact_Total_Credit":
            str(values["credit"]),

        "Closing_Treatment_Confirmed": False
    })

transaction_df = pd.DataFrame(
    transaction_records
)

# ============================================================
# 16. SPECIAL ACCOUNT REVIEW
# ============================================================

special_records = []

for key, values in special_activity.items():

    (
        account_id,
        year,
        period,
        voucher,
        source
    ) = key

    account = account_lookup[account_id]

    special_records.append({

        "AccountID": account_id,

        "AccountNumber":
            account["AccountNumber"],

        "AccountName":
            account["AccountName"],

        "FiscalYear": year,

        "FiscalPeriod": period,

        "VoucherType": voucher,

        "SourceDocumentType": source,

        "Ledger_Record_Count":
            values["records"],

        "Exact_Total_Debit":
            str(values["debit"]),

        "Exact_Total_Credit":
            str(values["credit"]),

        "Review_Status": "Pending"
    })

special_df = pd.DataFrame(
    special_records,
    columns=[
        "AccountID",
        "AccountNumber",
        "AccountName",
        "FiscalYear",
        "FiscalPeriod",
        "VoucherType",
        "SourceDocumentType",
        "Ledger_Record_Count",
        "Exact_Total_Debit",
        "Exact_Total_Credit",
        "Review_Status"
    ]
)

# ============================================================
# 17. PRELIMINARY MONTHLY INCOME STATEMENT
# ============================================================

# These are diagnostic ledger movements.
# Closing entries and currency are not yet validated.

income_records = []

with localcontext() as ctx:

    ctx.prec = 100

    for year, period in sorted(
        monthly_controls
    ):

        def amount(category):

            return monthly_groups.get(
                (year, period, category),
                Decimal("0")
            )

        gross_revenue = amount(
            "Gross Operating Revenue"
        )

        contra_revenue = amount(
            "Contra Revenue"
        )

        net_revenue = (
            gross_revenue + contra_revenue
        )

        cogs = amount(
            "Cost of Goods Sold"
        )

        gross_profit = net_revenue - cogs

        operating_expenses = amount(
            "Operating Expenses"
        )

        operating_profit = (
            gross_profit - operating_expenses
        )

        other_income = amount(
            "Other Income"
        )

        other_gains_losses = amount(
            "Other Gains or Losses"
        )

        other_expenses = amount(
            "Other Expenses"
        )

        profit_before_tax = (
            operating_profit
            + other_income
            + other_gains_losses
            - other_expenses
        )

        income_records.append({

            "FiscalYear": year,

            "FiscalPeriod": period,

            "Gross_Operating_Revenue":
                str(gross_revenue),

            "Contra_Revenue_Signed":
                str(contra_revenue),

            "Net_Operating_Revenue":
                str(net_revenue),

            "Cost_of_Goods_Sold":
                str(cogs),

            "Gross_Profit":
                str(gross_profit),

            "Gross_Profit_Margin_Percentage":
                ratio(
                    gross_profit,
                    net_revenue
                ),

            "Operating_Expenses":
                str(operating_expenses),

            "Operating_Profit":
                str(operating_profit),

            "Operating_Profit_Margin_Percentage":
                ratio(
                    operating_profit,
                    net_revenue
                ),

            "Other_Income":
                str(other_income),

            "Other_Gains_or_Losses":
                str(other_gains_losses),

            "Other_Expenses":
                str(other_expenses),

            "Preliminary_Profit_Before_Tax":
                str(profit_before_tax),

            "Closing_Entries_Excluded": False,

            "Currency_Confirmed": False,

            "Financial_KPIs_Validated": False,

            "Reporting_Status":
                "Diagnostic only"
        })

income_df = pd.DataFrame(income_records)

# ============================================================
# 18. FINANCIAL KPI DEFINITION REGISTER
# ============================================================

metric_definitions = [

    (
        "FIN01",
        "Net operating revenue",
        "Operating and contra revenue credits minus debits",
        "Account | GLEntry",
        "Preliminary formula implemented"
    ),

    (
        "FIN02",
        "Cost of goods sold",
        "COGS debits minus credits",
        "Account | GLEntry",
        "Preliminary formula implemented"
    ),

    (
        "FIN03",
        "Gross profit",
        "FIN01 minus FIN02",
        "FIN01 | FIN02",
        "Preliminary formula implemented"
    ),

    (
        "FIN04",
        "Gross profit margin",
        "FIN03 divided by FIN01 multiplied by 100",
        "FIN01 | FIN03",
        "Preliminary formula implemented"
    ),

    (
        "FIN05",
        "Operating expenses",
        "Operating expense debits minus credits",
        "Account | GLEntry",
        "Preliminary formula implemented"
    ),

    (
        "FIN06",
        "Operating profit",
        "FIN03 minus FIN05",
        "FIN03 | FIN05",
        "Preliminary formula implemented"
    ),

    (
        "FIN07",
        "Budget variance",
        "Actual minus comparable budget",
        "Budget | BudgetLine | GLEntry",
        "Blocked - budget source reconciliation"
    ),

    (
        "FIN08",
        "Accounts receivable",
        "Opening receivables plus net debit movement",
        "Account | GLEntry | SalesInvoice",
        "Pending opening balance and allocation review"
    ),

    (
        "FIN09",
        "Accounts payable",
        "Opening payables plus net credit movement",
        "Account | GLEntry | PurchaseInvoice",
        "Pending opening balance and payment review"
    ),

    (
        "FIN10",
        "Cash balance",
        "Opening cash plus net debit movement",
        "Account | GLEntry",
        "Pending opening balance review"
    ),

    (
        "FIN11",
        "Outstanding debt",
        "Remaining principal at reporting date",
        "DebtAgreement | DebtScheduleLine",
        "Pending repayment reconciliation"
    ),

    (
        "FIN12",
        "Current ratio",
        "Current assets divided by current liabilities",
        "Account | GLEntry",
        "Pending balance sheet validation"
    )
]

metrics_df = pd.DataFrame(
    metric_definitions,
    columns=[
        "Metric_ID",
        "Metric_Name",
        "Proposed_Formula",
        "Proposed_Source",
        "Implementation_Status"
    ]
)

metrics_df["Business_Formula_Approved"] = False
metrics_df["Metric_Validated"] = False
metrics_df["SQL_View_Approved"] = False

# ============================================================
# 19. FINAL TECHNICAL CONTROLS
# ============================================================

require(
    ledger_rows == 815921,
    "Unexpected general ledger record count."
)

require(
    activity_df["Ledger_Record_Count"].sum()
    == ledger_rows,
    "Account activity count mismatch."
)

require(
    controls_df["Ledger_Record_Count"].sum()
    == ledger_rows,
    "Monthly ledger count mismatch."
)

require(
    transaction_df["Ledger_Record_Count"].sum()
    == ledger_rows,
    "Transaction category count mismatch."
)

require(
    len(income_df) == 38,
    "Unexpected reporting period count."
)

require(
    len(metrics_df) == 12,
    "Unexpected financial metric count."
)

overall_passed = all([

    len(accounts) == 104,

    len(operating_accounts) == 29,

    ledger_rows == 815921,

    ledger_difference == 0,

    integrity_passed,

    len(fk_violations) == 0
])

# Monthly imbalances and special account activity
# are reported separately for investigation.

# ============================================================
# 20. EXPORT REPORTS
# ============================================================

save_csv(
    accounts,
    "64_financial_account_mapping.csv"
)

save_csv(
    activity_df,
    "65_financial_account_activity.csv"
)

save_csv(
    controls_df,
    "66_monthly_ledger_balance_controls.csv"
)

save_csv(
    transaction_df,
    "67_financial_transaction_type_review.csv"
)

save_csv(
    special_df,
    "68_special_account_activity.csv"
)

save_csv(
    journal_types,
    "69_journal_entry_type_review.csv"
)

save_csv(
    income_df,
    "70_preliminary_monthly_income_statement.csv"
)

save_csv(
    metrics_df,
    "71_financial_metric_definition_register.csv"
)

# ============================================================
# 21. GENERATE FINAL SUMMARY
# ============================================================

category_summary = (
    accounts["Financial_Category"]
    .value_counts()
    .to_string()
)

transaction_summary = (
    transaction_df.groupby(
        ["VoucherType", "SourceDocumentType"],
        dropna=False
    )["Ledger_Record_Count"]
    .sum()
    .reset_index()
    .to_string(index=False)
)

special_summary = activity_df[
    activity_df["AccountNumber"].isin(
        SPECIAL_ACCOUNTS
    )
][[
    "AccountNumber",
    "AccountName",
    "Ledger_Record_Count",
    "Exact_Total_Debit",
    "Exact_Total_Credit"
]].to_string(index=False)

summary = f"""
============================================================
FINANCIAL METRIC DEFINITION AND FORMULA VALIDATION
STAGE 4.7.2.2
============================================================

Assessment date: {datetime.now():%Y-%m-%d %H:%M:%S}

ACCOUNT CLASSIFICATION
------------------------------------------------------------
Total accounts classified: {len(accounts)}
Unclassified accounts: 0
Active accounts: {(accounts["IsActive"] == "1").sum()}
Inactive accounts: {(accounts["IsActive"] == "0").sum()}
Operating expense accounts: {len(operating_accounts)}
Management expense categories: {len(EXPENSE_GROUPS)}
Header accounts with ledger activity: {len(header_activity)}
Inactive accounts with ledger activity: {len(inactive_activity)}
Accounts with ledger activity: {len(account_activity)}

FINANCIAL CATEGORY DISTRIBUTION
------------------------------------------------------------
{category_summary}

GENERAL LEDGER CONTROLS
------------------------------------------------------------
Ledger records assessed: {ledger_rows:,}
Exact total debit: {total_debit}
Exact total credit: {total_credit}
Exact ledger difference: {ledger_difference}
Enterprise ledger balanced: {ledger_difference == 0}
Monthly periods assessed: {len(controls_df)}
Balanced monthly periods: {controls_df["Period_Balanced"].sum()}
Unbalanced monthly periods: {(~controls_df["Period_Balanced"]).sum()}

TRANSACTION TYPE REVIEW
------------------------------------------------------------
{transaction_summary}

JOURNAL ENTRY TYPES
------------------------------------------------------------
{journal_types.to_string(index=False)}

SPECIAL ACCOUNT ACTIVITY
------------------------------------------------------------
{special_summary}

FINANCIAL METRIC DEVELOPMENT
------------------------------------------------------------
Financial metric definitions: {len(metrics_df)}
Preliminary formulas implemented: 6
Monthly diagnostic income statements: {len(income_df)}
Financial KPIs validated: 0
Business formulas approved: 0
Closing entry treatment confirmed: False
Opening balances confirmed: False
Currency confirmed: False
Budget variance approved: False

QUALITY CONTROL
------------------------------------------------------------
Database integrity passed: {integrity_passed}
Foreign-key violations: {len(fk_violations)}
Database modified: False
Business records modified: 0
SQL views created: 0

FINAL ASSESSMENT
------------------------------------------------------------
Technical formula assessment passed: {overall_passed}
Accounting semantics review required: True
Closing entry investigation required: True
Financial reporting approved: False

============================================================
"""

summary_path = (
    VALIDATION
    / "72_financial_metric_definition_summary.txt"
)

summary_path.write_text(
    summary,
    encoding="utf-8"
)

print(summary)

print("Financial metric assessment reports generated.")

if not overall_passed:
    raise SystemExit(1)