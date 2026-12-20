# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 4.7.2.1: Financial Data Assessment
# PURPOSE: Financial semantics and accounting structure review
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
            / "45_analytical_attribute_profile.csv"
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

if not DATABASE.is_file():
    raise FileNotFoundError(DATABASE)

print("=" * 70)
print("FINANCIAL DATA AND ACCOUNTING ASSESSMENT")
print("Stage 4.7.2.1")
print("=" * 70)


# ============================================================
# 2. SUPPORT FUNCTIONS
# ============================================================

def require(condition, message):
    if not condition:
        raise ValueError(message)


def q(value):
    return '"' + str(value).replace('"', '""') + '"'


def decimal_value(value):
    if value is None:
        return None

    result = Decimal(str(value))

    if not result.is_finite():
        raise ValueError("Non-finite monetary value.")

    return result


def save_csv(data, filename):

    if not isinstance(data, pd.DataFrame):
        data = pd.DataFrame(data)

    data.to_csv(
        VALIDATION / filename,
        index=False
    )

    print(f"Saved: {filename}")


# ============================================================
# 3. LOAD ANALYTICAL ATTRIBUTE PROFILE
# ============================================================

profile = pd.read_csv(
    VALIDATION
    / "45_analytical_attribute_profile.csv"
)

require(
    len(profile) == 922,
    "Unexpected attribute profile count."
)

require(
    not profile.duplicated(
        ["Table_Name", "Column_Name"]
    ).any(),
    "Duplicate attribute metadata."
)

FINANCE_TABLES = [
    "Account",
    "Budget",
    "BudgetLine",
    "CashReceipt",
    "CashReceiptApplication",
    "CostCenter",
    "DebtAgreement",
    "DebtScheduleLine",
    "FixedAsset",
    "FixedAssetEvent",
    "GLEntry",
    "JournalEntry"
]

SUPPORTING_TABLES = [
    "SalesInvoice",
    "CreditMemo",
    "PurchaseInvoice",
    "DisbursementPayment",
    "CustomerRefund"
]

ALL_TABLES = (
    FINANCE_TABLES + SUPPORTING_TABLES
)

financial_profile = profile[
    profile["Table_Name"].isin(ALL_TABLES)
].copy()

financial_profile["Source_Scope"] = (
    financial_profile["Table_Name"]
    .apply(
        lambda x:
        "Finance"
        if x in FINANCE_TABLES
        else "Supporting department"
    )
)

financial_profile[
    "Financial_Definition_Approved"
] = False


# ============================================================
# 4. OPEN DATABASE IN READ-ONLY MODE
# ============================================================

connection = sqlite3.connect(
    DATABASE.resolve().as_uri() + "?mode=ro",
    uri=True,
    timeout=60
)

connection.execute("PRAGMA query_only = ON")
connection.execute("BEGIN")


def query(sql):
    return pd.read_sql_query(sql, connection)


try:

    # ========================================================
    # 5. VERIFY FINANCIAL SOURCE SCHEMA
    # ========================================================

    schemas = {}

    for table in ALL_TABLES:

        schema = connection.execute(
            f"PRAGMA main.table_info({q(table)})"
        ).fetchall()

        require(
            len(schema) > 0,
            f"Missing source table: {table}"
        )

        schemas[table] = {
            row[1] for row in schema
        }

        expected = set(
            financial_profile.loc[
                financial_profile["Table_Name"]
                == table,
                "Column_Name"
            ]
        )

        require(
            schemas[table] == expected,
            f"Schema mismatch: {table}"
        )


    # ========================================================
    # 6. CHART OF ACCOUNTS
    # ========================================================

    print("\nAssessing chart of accounts...")

    accounts = query("""
        SELECT
            AccountID,
            AccountNumber,
            AccountName,
            AccountType,
            AccountSubType,
            NormalBalance,
            ParentAccountID,
            IsActive
        FROM Account
        ORDER BY
            AccountType,
            AccountSubType,
            AccountNumber
    """)

    accounts["Proposed_Financial_Category"] = (
        "Pending classification"
    )

    accounts["Classification_Approved"] = False

    account_categories = query("""
        SELECT
            AccountType,
            AccountSubType,
            NormalBalance,
            COUNT(*) AS Account_Count
        FROM Account
        GROUP BY
            AccountType,
            AccountSubType,
            NormalBalance
        ORDER BY
            AccountType,
            AccountSubType,
            NormalBalance
    """)


    # ========================================================
    # 7. FINANCIAL CATEGORY AND STATUS VALUES
    # ========================================================

    print("Assessing financial categories...")

    category_fields = {
        "Account": [
            "AccountType",
            "AccountSubType",
            "NormalBalance",
            "IsActive"
        ],
        "GLEntry": [
            "VoucherType",
            "SourceDocumentType",
            "FiscalYear",
            "FiscalPeriod"
        ],
        "Budget": [
            "FiscalYear",
            "Month"
        ],
        "BudgetLine": [
            "FiscalYear",
            "Month",
            "BudgetCategory",
            "DriverType"
        ],
        "JournalEntry": ["EntryType"],
        "CashReceipt": ["PaymentMethod"],
        "SalesInvoice": ["Status"],
        "PurchaseInvoice": ["Status"],
        "CreditMemo": ["Status"],
        "DisbursementPayment": ["PaymentMethod"],
        "DebtAgreement": ["Status"],
        "DebtScheduleLine": ["Status"],
        "FixedAsset": [
            "AssetCategory",
            "BehaviorGroup",
            "Status"
        ],
        "FixedAssetEvent": [
            "EventType",
            "FinancingType"
        ]
    }

    category_records = []

    for table, columns in category_fields.items():

        for column in columns:

            require(
                column in schemas[table],
                f"Missing field: {table}.{column}"
            )

            rows = connection.execute(
                f"""
                SELECT
                    {q(column)},
                    COUNT(*)
                FROM {q(table)}
                GROUP BY {q(column)}
                ORDER BY COUNT(*) DESC
                """
            ).fetchall()

            for value, count in rows:

                category_records.append({
                    "Table_Name": table,
                    "Column_Name": column,
                    "Observed_Value": value,
                    "Record_Count": count,
                    "Business_Meaning_Confirmed": False
                })


    # ========================================================
    # 8. EXACT GENERAL LEDGER AGGREGATION
    # ========================================================

    print("Assessing general ledger balances...")

    ledger_groups = defaultdict(
        lambda: {
            "debit": Decimal("0"),
            "credit": Decimal("0"),
            "count": 0
        }
    )

    ledger_rows = 0
    negative_debits = 0
    negative_credits = 0
    both_nonzero = 0
    both_zero = 0
    missing_cost_centres = 0

    with localcontext() as ctx:

        ctx.prec = 100

        cursor = connection.execute("""
            SELECT
                AccountID,
                FiscalYear,
                FiscalPeriod,
                Debit,
                Credit,
                CostCenterID
            FROM GLEntry
        """)

        while True:

            batch = cursor.fetchmany(20000)

            if not batch:
                break

            for (
                account,
                year,
                period,
                debit,
                credit,
                cost_centre
            ) in batch:

                debit = decimal_value(debit)
                credit = decimal_value(credit)

                require(
                    debit is not None
                    and credit is not None,
                    "Missing ledger amount."
                )

                ledger_rows += 1

                if debit < 0:
                    negative_debits += 1

                if credit < 0:
                    negative_credits += 1

                if debit != 0 and credit != 0:
                    both_nonzero += 1

                if debit == 0 and credit == 0:
                    both_zero += 1

                if cost_centre is None:
                    missing_cost_centres += 1

                key = (
                    account,
                    year,
                    period
                )

                ledger_groups[key]["debit"] += debit
                ledger_groups[key]["credit"] += credit
                ledger_groups[key]["count"] += 1

        ledger_records = []

        for key, values in ledger_groups.items():

            account, year, period = key

            ledger_records.append({
                "AccountID": account,
                "FiscalYear": year,
                "FiscalPeriod": period,
                "Ledger_Record_Count": values["count"],
                "Total_Debit": str(values["debit"]),
                "Total_Credit": str(values["credit"]),
                "Net_Debit_Movement": str(
                    values["debit"] - values["credit"]
                )
            })

        total_debit = sum(
            (
                v["debit"]
                for v in ledger_groups.values()
            ),
            Decimal("0")
        )

        total_credit = sum(
            (
                v["credit"]
                for v in ledger_groups.values()
            ),
            Decimal("0")
        )

        ledger_difference = (
            total_debit - total_credit
        )

    ledger_df = pd.DataFrame(ledger_records)

    ledger_df = ledger_df.merge(
        accounts[[
            "AccountID",
            "AccountNumber",
            "AccountName",
            "AccountType",
            "AccountSubType",
            "NormalBalance"
        ]],
        on="AccountID",
        how="left",
        validate="many_to_one",
        indicator=True
    )

    require(
        (ledger_df["_merge"] == "both").all(),
        "Unmatched general ledger accounts."
    )

    ledger_df = ledger_df.drop(
        columns="_merge"
    )

    ledger_df = ledger_df.sort_values([
        "FiscalYear",
        "FiscalPeriod",
        "AccountNumber"
    ])


    # ========================================================
    # 9. FISCAL PERIOD RECONCILIATION
    # ========================================================

    print("Assessing fiscal reporting periods...")

    fiscal_periods = query("""
        SELECT
            FiscalYear,
            FiscalPeriod,
            MIN(PostingDate) AS Earliest_Posting_Date,
            MAX(PostingDate) AS Latest_Posting_Date,
            COUNT(*) AS Ledger_Record_Count,
            SUM(
                CASE
                    WHEN CAST(
                        STRFTIME('%Y', PostingDate)
                        AS INTEGER
                    ) <> FiscalYear
                    THEN 1
                    ELSE 0
                END
            ) AS Calendar_Year_Differences,
            SUM(
                CASE
                    WHEN CAST(
                        STRFTIME('%m', PostingDate)
                        AS INTEGER
                    ) <> FiscalPeriod
                    THEN 1
                    ELSE 0
                END
            ) AS Calendar_Month_Differences
        FROM GLEntry
        GROUP BY
            FiscalYear,
            FiscalPeriod
        ORDER BY
            FiscalYear,
            FiscalPeriod
    """)

    # Calendar differences are diagnostic only.
    # Fiscal calendars may legitimately differ.


    # ========================================================
    # 10. BUDGET STRUCTURE RECONCILIATION
    # ========================================================

    print("Comparing budget sources...")

    budget_groups = {}

    budget_controls = []

    for table in ["Budget", "BudgetLine"]:

        groups = defaultdict(
            lambda: Decimal("0")
        )

        row_count = 0

        with localcontext() as ctx:

            ctx.prec = 100

            rows = connection.execute(
                f"""
                SELECT
                    FiscalYear,
                    Month,
                    AccountID,
                    CostCenterID,
                    BudgetAmount
                FROM {q(table)}
                """
            )

            for (
                year,
                month,
                account,
                cost_centre,
                amount
            ) in rows:

                key = (
                    year,
                    month,
                    account,
                    cost_centre
                )

                amount = decimal_value(amount)

                require(
                    amount is not None,
                    "Missing budget amount."
                )

                groups[key] += amount
                row_count += 1

            budget_total = sum(
                groups.values(),
                Decimal("0")
            )

        budget_groups[table] = groups

        budget_controls.append({
            "Table_Name": table,
            "Source_Records": row_count,
            "Distinct_Comparison_Groups": len(groups),
            "Exact_Budget_Total": str(budget_total)
        })

    budget_comparison = []

    all_budget_keys = (
        set(budget_groups["Budget"])
        | set(budget_groups["BudgetLine"])
    )

    with localcontext() as ctx:

        ctx.prec = 100

        for key in sorted(
            all_budget_keys,
            key=str
        ):

            year, month, account, centre = key

            header = budget_groups[
                "Budget"
            ].get(key)

            detail = budget_groups[
                "BudgetLine"
            ].get(key)

            if header is None:
                status = "BudgetLine only"

            elif detail is None:
                status = "Budget only"

            elif header == detail:
                status = "Exact amount match"

            else:
                status = "Different amounts"

            budget_comparison.append({
                "FiscalYear": year,
                "Month": month,
                "AccountID": account,
                "CostCenterID": centre,
                "Budget_Total": (
                    str(header)
                    if header is not None
                    else None
                ),
                "BudgetLine_Total": (
                    str(detail)
                    if detail is not None
                    else None
                ),
                "Difference": (
                    str(header - detail)
                    if header is not None
                    and detail is not None
                    else None
                ),
                "Comparison_Status": status,
                "Combined_Aggregation_Approved": False
            })

    budget_df = pd.DataFrame(
        budget_comparison
    )


    # ========================================================
    # 11. FINANCIAL JOIN COMPATIBILITY
    # ========================================================

    print("Assessing financial join compatibility...")

    join_candidates = [
        ("Account", "AccountID",
         "GLEntry", "AccountID"),

        ("CostCenter", "CostCenterID",
         "GLEntry", "CostCenterID"),

        ("Account", "AccountID",
         "Budget", "AccountID"),

        ("Account", "AccountID",
         "BudgetLine", "AccountID"),

        ("CostCenter", "CostCenterID",
         "Budget", "CostCenterID"),

        ("CostCenter", "CostCenterID",
         "BudgetLine", "CostCenterID"),

        ("SalesInvoice", "SalesInvoiceID",
         "CashReceipt", "SalesInvoiceID"),

        ("SalesInvoice", "SalesInvoiceID",
         "CashReceiptApplication", "SalesInvoiceID"),

        ("CashReceipt", "CashReceiptID",
         "CashReceiptApplication", "CashReceiptID"),

        ("SalesInvoice", "SalesInvoiceID",
         "CreditMemo", "OriginalSalesInvoiceID"),

        ("PurchaseInvoice", "PurchaseInvoiceID",
         "DisbursementPayment", "PurchaseInvoiceID"),

        ("DebtAgreement", "DebtAgreementID",
         "DebtScheduleLine", "DebtAgreementID"),

        ("FixedAsset", "FixedAssetID",
         "FixedAssetEvent", "FixedAssetID")
    ]

    join_results = []

    for parent, pk, child, fk in join_candidates:

        require(
            pk in schemas[parent]
            and fk in schemas[child],
            "Financial join attribute missing."
        )

        parent_rows, distinct_keys, populated_keys = (
            connection.execute(
                f"""
                SELECT
                    COUNT(*),
                    COUNT(DISTINCT {q(pk)}),
                    COUNT({q(pk)})
                FROM {q(parent)}
                """
            ).fetchone()
        )

        child_rows, populated, distinct = (
            connection.execute(
                f"""
                SELECT
                    COUNT(*),
                    COUNT({q(fk)}),
                    COUNT(DISTINCT {q(fk)})
                FROM {q(child)}
                """
            ).fetchone()
        )

        orphans = connection.execute(
            f"""
            SELECT COUNT(*)
            FROM {q(child)} AS c
            WHERE c.{q(fk)} IS NOT NULL
              AND NOT EXISTS (
                  SELECT 1
                  FROM {q(parent)} AS p
                  WHERE p.{q(pk)}
                        = c.{q(fk)} COLLATE BINARY
              )
            """
        ).fetchone()[0]

        parent_unique = (
            parent_rows > 0
            and parent_rows == distinct_keys
            and parent_rows == populated_keys
        )

        declared = any(
            row[2] == parent
            and row[3] == fk
            and row[4] == pk
            for row in connection.execute(
                f"PRAGMA main.foreign_key_list({q(child)})"
            )
        )

        join_results.append({
            "Parent_Table": parent,
            "Parent_Key": pk,
            "Child_Table": child,
            "Foreign_Key": fk,
            "Parent_Key_Unique": parent_unique,
            "Child_Records": child_rows,
            "Child_Populated_Keys": populated,
            "Child_NULL_Keys": child_rows - populated,
            "Child_Distinct_Keys": distinct,
            "Unmatched_Rows": orphans,
            "Match_Rate_Percentage": (
                round(
                    (populated - orphans)
                    / populated * 100,
                    4
                )
                if populated
                else None
            ),
            "Declared_Foreign_Key": declared,
            "Potential_Fanout": populated > distinct,
            "Technical_Compatibility": (
                parent_unique
                and populated > 0
                and orphans == 0
            ),
            "Analytical_Join_Approved": False
        })

    joins_df = pd.DataFrame(join_results)


    # ========================================================
    # 12. DATABASE INTEGRITY
    # ========================================================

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
# 13. VALIDATION AND RECONCILIATION
# ============================================================

require(
    len(accounts) == 104,
    "Unexpected chart of accounts count."
)

require(
    ledger_rows == 815921,
    "Unexpected general ledger record count."
)

require(
    ledger_df["Ledger_Record_Count"].sum()
    == ledger_rows,
    "Ledger aggregation count mismatch."
)

require(
    fiscal_periods["Ledger_Record_Count"].sum()
    == ledger_rows,
    "Fiscal period count mismatch."
)

overall_passed = (
    integrity_passed
    and len(fk_violations) == 0
    and len(accounts) == 104
    and ledger_rows == 815921
)

# A non-zero ledger difference is reported separately.
# It requires investigation before financial KPI approval.


# ============================================================
# 14. EXPORT FINANCIAL ASSESSMENT REPORTS
# ============================================================

save_csv(
    financial_profile,
    "54_financial_attribute_assessment.csv"
)

save_csv(
    accounts,
    "55_account_classification.csv"
)

save_csv(
    account_categories,
    "56_account_category_summary.csv"
)

save_csv(
    category_records,
    "57_financial_category_values.csv"
)

save_csv(
    ledger_df,
    "58_general_ledger_account_period_totals.csv"
)

save_csv(
    fiscal_periods,
    "59_fiscal_period_assessment.csv"
)

save_csv(
    budget_controls,
    "60_budget_source_totals.csv"
)

save_csv(
    budget_df,
    "61_budget_source_reconciliation.csv"
)

save_csv(
    joins_df,
    "62_financial_join_assessment.csv"
)


# ============================================================
# 15. FINAL ASSESSMENT SUMMARY
# ============================================================

category_df = pd.DataFrame(category_records)

budget_status = (
    budget_df["Comparison_Status"]
    .value_counts()
    .to_string()
)

category_summary = account_categories.to_string(
    index=False
)

status_summary = category_df[
    category_df["Column_Name"] == "Status"
][[
    "Table_Name",
    "Observed_Value",
    "Record_Count"
]].to_string(index=False)

summary = f"""
============================================================
FINANCIAL DATA AND ACCOUNTING ASSESSMENT
STAGE 4.7.2.1
============================================================

Assessment date: {datetime.now():%Y-%m-%d %H:%M:%S}

FINANCIAL SOURCE COVERAGE
------------------------------------------------------------
Finance tables assessed: {len(FINANCE_TABLES)}
Supporting tables assessed: {len(SUPPORTING_TABLES)}
Financial source attributes: {len(financial_profile)}

CHART OF ACCOUNTS
------------------------------------------------------------
Total accounts: {len(accounts)}
Account types: {accounts["AccountType"].nunique()}
Account subtypes: {accounts["AccountSubType"].nunique()}
Normal balance categories: {accounts["NormalBalance"].nunique()}
Accounts with ledger activity: {ledger_df["AccountID"].nunique()}

ACCOUNT CATEGORY DETAILS
------------------------------------------------------------
{category_summary}

GENERAL LEDGER ASSESSMENT
------------------------------------------------------------
Ledger records assessed: {ledger_rows:,}
Account-period groups: {len(ledger_df):,}
Exact total debit: {total_debit}
Exact total credit: {total_credit}
Exact debit-credit difference: {ledger_difference}
Ledger totals balanced: {ledger_difference == 0}
Negative debit records: {negative_debits:,}
Negative credit records: {negative_credits:,}
Both debit and credit nonzero: {both_nonzero:,}
Both debit and credit zero: {both_zero:,}
Missing cost centre records: {missing_cost_centres:,}

FISCAL REPORTING COVERAGE
------------------------------------------------------------
Fiscal years: {fiscal_periods["FiscalYear"].nunique()}
Fiscal year-period combinations: {len(fiscal_periods)}
Earliest posting date: {fiscal_periods["Earliest_Posting_Date"].min()}
Latest posting date: {fiscal_periods["Latest_Posting_Date"].max()}
Calendar year differences: {fiscal_periods["Calendar_Year_Differences"].sum()}
Calendar month differences: {fiscal_periods["Calendar_Month_Differences"].sum()}

BUDGET SOURCE RECONCILIATION
------------------------------------------------------------
{pd.DataFrame(budget_controls).to_string(index=False)}

Budget comparison groups: {len(budget_df)}

{budget_status}

Combined budget aggregation approved: False

TRANSACTION STATUS VALUES
------------------------------------------------------------
{status_summary}

FINANCIAL JOIN ASSESSMENT
------------------------------------------------------------
Candidate joins assessed: {len(joins_df)}
Technically compatible joins: {joins_df["Technical_Compatibility"].sum()}
Declared foreign keys: {joins_df["Declared_Foreign_Key"].sum()}
Joins with potential fanout: {joins_df["Potential_Fanout"].sum()}
Analytical joins approved: 0

QUALITY CONTROL
------------------------------------------------------------
Database integrity passed: {integrity_passed}
Foreign-key violations: {len(fk_violations)}
Database modified: False
Business records modified: 0
SQL views created: 0
Financial KPIs validated: 0

FINAL ASSESSMENT
------------------------------------------------------------
Technical financial profiling passed: {overall_passed}
Accounting classification review required: True
Financial formula validation required: True
Currency and opening balance review required: True

============================================================
"""

summary_path = (
    VALIDATION
    / "63_financial_assessment_summary.txt"
)

summary_path.write_text(
    summary,
    encoding="utf-8"
)

print(summary)

print("Financial assessment reports generated.")

if not overall_passed:
    raise SystemExit(1)