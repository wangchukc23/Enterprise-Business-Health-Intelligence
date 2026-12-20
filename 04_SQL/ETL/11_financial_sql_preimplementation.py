
# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 4.7.2.3.1
# PURPOSE: Financial SQL preimplementation validation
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
            / "54_financial_attribute_assessment.csv"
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

INT64_MAX = 2**63 - 1
SCALE = 100

EXPECTED_LEDGER_ROWS = 815921
EXPECTED_JOURNALS = 851
EXPECTED_TOTAL = Decimal("731949908.31")

CLOSING_TYPES = {
    "Year-End Close - P&L to Income Summary",
    "Year-End Close - Income Summary to Retained Earnings"
}

print("=" * 72)
print("FINANCIAL SQL PREIMPLEMENTATION VALIDATION")
print("Stage 4.7.2.3.1")
print("=" * 72)


# ============================================================
# 2. SUPPORT FUNCTIONS
# ============================================================

def require(condition, message):

    if not condition:
        raise ValueError(message)


def q(value):

    return '"' + str(value).replace('"', '""') + '"'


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
        "Missing monetary value."
    )

    result = Decimal(str(value))

    require(
        result.is_finite(),
        "Non-finite monetary value."
    )

    return result


def scaled_integer(value):

    amount = exact_decimal(value)

    scaled = amount * SCALE

    require(
        scaled == scaled.to_integral_value(),
        f"Unsupported monetary precision: {value}"
    )

    integer = int(scaled)

    require(
        abs(integer) <= INT64_MAX,
        "Integer storage range exceeded."
    )

    return integer


def monetary_text(value):

    return format(
        Decimal(value) / SCALE,
        ".2f"
    )


# ============================================================
# 3. OPEN READ-ONLY DATABASE
# ============================================================

require(
    DATABASE.is_file(),
    "SQLite database not found."
)

connection = sqlite3.connect(
    DATABASE.resolve().as_uri() + "?mode=ro",
    uri=True,
    timeout=60
)

connection.execute("PRAGMA query_only = ON")
connection.execute("BEGIN")

try:

    # ========================================================
    # 4. SOURCE SCHEMA VALIDATION
    # ========================================================

    required_fields = {

        "GLEntry": {
            "GLEntryID",
            "AccountID",
            "PostingDate",
            "Debit",
            "Credit",
            "VoucherType",
            "VoucherNumber",
            "SourceDocumentType",
            "SourceDocumentID",
            "FiscalYear",
            "FiscalPeriod",
            "CostCenterID"
        },

        "JournalEntry": {
            "JournalEntryID",
            "EntryNumber",
            "PostingDate",
            "EntryType",
            "TotalAmount"
        },

        "Account": {
            "AccountID",
            "AccountNumber",
            "AccountType",
            "AccountSubType",
            "NormalBalance"
        }
    }

    for table, fields in required_fields.items():

        actual_fields = {
            row[1]
            for row in connection.execute(
                f"PRAGMA main.table_info({q(table)})"
            )
        }

        require(
            fields.issubset(actual_fields),
            f"Missing required fields in {table}"
        )

    print("Source schema validated.")


    # ========================================================
    # 5. JOURNAL SOURCE DATA
    # ========================================================

    journals = pd.read_sql_query(
        """
        SELECT
            JournalEntryID,
            EntryNumber,
            PostingDate,
            EntryType,
            TotalAmount
        FROM JournalEntry
        """,
        connection
    )

    require(
        len(journals) == EXPECTED_JOURNALS,
        "Unexpected journal record count."
    )

    for field in [
        "JournalEntryID",
        "EntryNumber"
    ]:

        require(
            journals[field].notna().all(),
            f"Missing journal key: {field}"
        )

        require(
            journals[field].is_unique,
            f"Duplicate journal key: {field}"
        )

    journal_rows = pd.read_sql_query(
        """
        SELECT
            GLEntryID,
            AccountID,
            PostingDate,
            Debit,
            Credit,
            VoucherType,
            VoucherNumber,
            SourceDocumentType,
            SourceDocumentID,
            FiscalYear,
            FiscalPeriod
        FROM GLEntry
        WHERE SourceDocumentType = 'JournalEntry'
           OR VoucherType = 'JournalEntry'
        """,
        connection
    )

    require(
        journal_rows["GLEntryID"].is_unique,
        "Duplicate ledger identifiers."
    )

    print(
        "Journal-related ledger records:",
        len(journal_rows)
    )


    # ========================================================
    # 6. CANDIDATE JOURNAL JOIN VALIDATION
    # ========================================================

    candidate_joins = [
        (
            "A",
            "SourceDocumentID",
            "JournalEntryID"
        ),
        (
            "B",
            "VoucherNumber",
            "EntryNumber"
        )
    ]

    join_results = []
    joined_candidates = {}

    for candidate, child_key, parent_key in candidate_joins:

        merged = journal_rows.merge(

            journals,

            left_on=child_key,

            right_on=parent_key,

            how="left",

            validate="many_to_one",

            suffixes=("_GL", "_Journal"),

            indicator=True
        )

        matched = merged["_merge"] == "both"

        date_matches = (
            merged["PostingDate_GL"]
            == merged["PostingDate_Journal"]
        ) & matched

        matched_rows = int(matched.sum())

        unmatched_rows = (
            len(journal_rows) - matched_rows
        )

        date_mismatches = (
            matched_rows - int(date_matches.sum())
        )

        matched_journals = (
            merged.loc[
                matched,
                "JournalEntryID"
            ].nunique()
        )

        join_results.append({

            "Candidate": candidate,

            "Ledger_Key": child_key,

            "Journal_Key": parent_key,

            "Ledger_Records": len(journal_rows),

            "Matched_Records": matched_rows,

            "Unmatched_Records": unmatched_rows,

            "Matched_Journals": matched_journals,

            "Unmatched_Journals":
                len(journals) - matched_journals,

            "Posting_Date_Mismatches":
                date_mismatches,

            "Match_Rate_Percentage": (
                matched_rows / len(journal_rows) * 100
                if len(journal_rows)
                else 0
            ),

            "Row_Count_Preserved":
                len(merged) == len(journal_rows),

            "Technical_Join_Passed": (
                len(journal_rows) > 0
                and unmatched_rows == 0
                and date_mismatches == 0
                and matched_journals == len(journals)
            )
        })

        joined_candidates[candidate] = merged

    joins_df = pd.DataFrame(join_results)


    # ========================================================
    # 7. COMPARE CANDIDATE JOIN RESULTS
    # ========================================================

    a = joined_candidates["A"].set_index(
        "GLEntryID"
    )["JournalEntryID"]

    b = joined_candidates["B"].set_index(
        "GLEntryID"
    )["JournalEntryID"]

    comparison = pd.concat(
        [a.rename("Candidate_A"),
         b.rename("Candidate_B")],
        axis=1
    )

    both_matched = (
        comparison["Candidate_A"].notna()
        & comparison["Candidate_B"].notna()
    )

    conflicting_matches = int(
        (
            both_matched
            & (
                comparison["Candidate_A"]
                != comparison["Candidate_B"]
            )
        ).sum()
    )

    passing_candidates = joins_df.loc[
        joins_df["Technical_Join_Passed"],
        "Candidate"
    ].tolist()

    selected_candidate = None

    if conflicting_matches == 0:

        if "A" in passing_candidates:
            selected_candidate = "A"

        elif "B" in passing_candidates:
            selected_candidate = "B"

    joins_df["Selected_For_Further_Review"] = (
        joins_df["Candidate"] == selected_candidate
    )

    print(
        "Selected technical candidate:",
        selected_candidate
    )


    # ========================================================
    # 8. EXACT MONETARY PRECISION ASSESSMENT
    # ========================================================

    precision = {

        "Debit": {
            "records": 0,
            "total": Decimal("0"),
            "scaled_total": 0,
            "absolute_scaled_total": 0,
            "maximum_scaled_value": 0,
            "roundtrip_failures": 0
        },

        "Credit": {
            "records": 0,
            "total": Decimal("0"),
            "scaled_total": 0,
            "absolute_scaled_total": 0,
            "maximum_scaled_value": 0,
            "roundtrip_failures": 0
        }
    }

    ledger_rows = 0
    sqlite_conversion_failures = 0

    with localcontext() as ctx:

        ctx.prec = 100

        cursor = connection.execute(
            """
            SELECT
                Debit,
                Credit,

                CAST(
                    ROUND(
                        CAST(Debit AS REAL) * 100,
                        0
                    ) AS INTEGER
                ),

                CAST(
                    ROUND(
                        CAST(Credit AS REAL) * 100,
                        0
                    ) AS INTEGER
                )

            FROM GLEntry
            """
        )

        while True:

            batch = cursor.fetchmany(20000)

            if not batch:
                break

            for debit, credit, sql_debit, sql_credit in batch:

                ledger_rows += 1

                for field, raw, sql_value in [

                    ("Debit", debit, sql_debit),

                    ("Credit", credit, sql_credit)

                ]:

                    amount = exact_decimal(raw)
                    scaled = scaled_integer(raw)

                    require(
                        amount >= 0,
                        f"Negative {field} value."
                    )

                    values = precision[field]

                    values["records"] += 1
                    values["total"] += amount
                    values["scaled_total"] += scaled

                    values[
                        "absolute_scaled_total"
                    ] += abs(scaled)

                    values["maximum_scaled_value"] = max(
                        values["maximum_scaled_value"],
                        abs(scaled)
                    )

                    if Decimal(scaled) / SCALE != amount:

                        values[
                            "roundtrip_failures"
                        ] += 1

                    if sql_value != scaled:

                        sqlite_conversion_failures += 1

    precision_records = []

    for field, values in precision.items():

        precision_records.append({

            "Column_Name": field,

            "Records_Assessed":
                values["records"],

            "Exact_Decimal_Total":
                str(values["total"]),

            "Scale_Factor": SCALE,

            "Scaled_Integer_Total":
                values["scaled_total"],

            "Reconstructed_Total":
                monetary_text(
                    values["scaled_total"]
                ),

            "Maximum_Scaled_Value":
                values["maximum_scaled_value"],

            "Absolute_Scaled_Total":
                values["absolute_scaled_total"],

            "Roundtrip_Failures":
                values["roundtrip_failures"],

            "Integer_Aggregation_Safe": (
                values["absolute_scaled_total"]
                <= INT64_MAX
            )
        })

    precision_df = pd.DataFrame(
        precision_records
    )

    combined_absolute_total = sum(
        values["absolute_scaled_total"]
        for values in precision.values()
    )

    combined_integer_safe = (
        combined_absolute_total <= INT64_MAX
    )


    # ========================================================
    # 9. JOURNAL CLASSIFICATION AND BALANCING
    # ========================================================

    journal_controls = []
    classification_records = []
    treatment_records = []

    if selected_candidate is not None:

        selected = joined_candidates[
            selected_candidate
        ].copy()

        def journal_classification(entry_type):

            if entry_type == "Opening":
                return "Opening"

            if entry_type in CLOSING_TYPES:
                return "Closing"

            return "Ordinary"

        selected["Journal_Classification"] = (
            selected["EntryType"]
            .apply(journal_classification)
        )

        for journal_id, group in selected.groupby(
            "JournalEntryID"
        ):

            debit_total = sum(
                scaled_integer(value)
                for value in group["Debit"]
            )

            credit_total = sum(
                scaled_integer(value)
                for value in group["Credit"]
            )

            entry_type = group[
                "EntryType"
            ].iloc[0]

            classification = group[
                "Journal_Classification"
            ].iloc[0]

            journal_controls.append({

                "JournalEntryID": journal_id,

                "EntryType": entry_type,

                "Journal_Classification":
                    classification,

                "Ledger_Record_Count":
                    len(group),

                "Debit_Total":
                    monetary_text(debit_total),

                "Credit_Total":
                    monetary_text(credit_total),

                "Debit_Credit_Difference":
                    monetary_text(
                        debit_total - credit_total
                    ),

                "Journal_Balanced":
                    debit_total == credit_total
            })

        controls_df = pd.DataFrame(
            journal_controls
        )

        for category, group in selected.groupby(
            "Journal_Classification"
        ):

            classification_records.append({

                "Journal_Classification":
                    category,

                "Journal_Count":
                    group["JournalEntryID"].nunique(),

                "Ledger_Record_Count":
                    len(group),

                "Exact_Debit_Total":
                    monetary_text(
                        sum(
                            scaled_integer(v)
                            for v in group["Debit"]
                        )
                    ),

                "Exact_Credit_Total":
                    monetary_text(
                        sum(
                            scaled_integer(v)
                            for v in group["Credit"]
                        )
                    )
            })

        # Inspect accounts affected by opening and closing.

        account_data = pd.read_sql_query(
            """
            SELECT
                AccountID,
                AccountNumber,
                AccountName,
                AccountType,
                AccountSubType
            FROM Account
            """,
            connection
        )

        special = selected[
            selected["Journal_Classification"].isin(
                ["Opening", "Closing"]
            )
        ].merge(

            account_data,

            on="AccountID",

            how="left",

            validate="many_to_one",

            indicator="Account_Match"
        )

        require(
            (
                special["Account_Match"] == "both"
            ).all(),
            "Unmatched special journal account."
        )

        for keys, group in special.groupby([

            "JournalEntryID",
            "EntryType",
            "Journal_Classification",
            "AccountNumber",
            "AccountName",
            "AccountType",
            "AccountSubType"

        ], dropna=False):

            (
                journal_id,
                entry_type,
                classification,
                account_number,
                account_name,
                account_type,
                account_subtype
            ) = keys

            treatment_records.append({

                "JournalEntryID": journal_id,

                "EntryType": entry_type,

                "Journal_Classification":
                    classification,

                "AccountNumber": account_number,

                "AccountName": account_name,

                "AccountType": account_type,

                "AccountSubType": account_subtype,

                "Ledger_Record_Count":
                    len(group),

                "Exact_Debit_Total":
                    monetary_text(
                        sum(
                            scaled_integer(v)
                            for v in group["Debit"]
                        )
                    ),

                "Exact_Credit_Total":
                    monetary_text(
                        sum(
                            scaled_integer(v)
                            for v in group["Credit"]
                        )
                    ),

                "Proposed_PnL_Treatment":
                    "Exclude from period earnings",

                "Business_Treatment_Approved":
                    False
            })

    else:

        controls_df = pd.DataFrame(
            columns=[
                "JournalEntryID",
                "EntryType",
                "Journal_Classification",
                "Ledger_Record_Count",
                "Debit_Total",
                "Credit_Total",
                "Debit_Credit_Difference",
                "Journal_Balanced"
            ]
        )

    classification_df = pd.DataFrame(
        classification_records,
        columns=[
            "Journal_Classification",
            "Journal_Count",
            "Ledger_Record_Count",
            "Exact_Debit_Total",
            "Exact_Credit_Total"
        ]
    )

    treatment_df = pd.DataFrame(
        treatment_records,
        columns=[
            "JournalEntryID",
            "EntryType",
            "Journal_Classification",
            "AccountNumber",
            "AccountName",
            "AccountType",
            "AccountSubType",
            "Ledger_Record_Count",
            "Exact_Debit_Total",
            "Exact_Credit_Total",
            "Proposed_PnL_Treatment",
            "Business_Treatment_Approved"
        ]
    )


    # ========================================================
    # 10. CURRENCY FIELD DISCOVERY
    # ========================================================

    profile = pd.read_csv(
        VALIDATION
        / "54_financial_attribute_assessment.csv"
    )

    currency_fields = profile[
        profile["Column_Name"].str.contains(
            r"currency|exchange.?rate|fx.?rate",
            case=False,
            regex=True,
            na=False
        )
    ].copy()

    currency_records = []

    for _, row in currency_fields.iterrows():

        table = row["Table_Name"]
        column = row["Column_Name"]

        results = connection.execute(
            f"""
            SELECT
                {q(column)},
                COUNT(*)
            FROM {q(table)}
            GROUP BY {q(column)}
            ORDER BY COUNT(*) DESC
            """
        ).fetchall()

        for value, count in results:

            currency_records.append({

                "Table_Name": table,

                "Column_Name": column,

                "Observed_Value": value,

                "Record_Count": count,

                "Reporting_Currency_Confirmed":
                    False
            })

    currency_df = pd.DataFrame(
        currency_records,
        columns=[
            "Table_Name",
            "Column_Name",
            "Observed_Value",
            "Record_Count",
            "Reporting_Currency_Confirmed"
        ]
    )


    # ========================================================
    # 11. DATABASE INTEGRITY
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
# 12. FINAL VALIDATION CONTROLS
# ============================================================

debit_total = precision["Debit"]["total"]
credit_total = precision["Credit"]["total"]

scaled_debit = precision["Debit"]["scaled_total"]
scaled_credit = precision["Credit"]["scaled_total"]

roundtrip_failures = sum(
    values["roundtrip_failures"]
    for values in precision.values()
)

balanced_journals = int(
    controls_df["Journal_Balanced"].sum()
)

unbalanced_journals = (
    len(controls_df) - balanced_journals
)

opening_count = journals[
    journals["EntryType"] == "Opening"
].shape[0]

closing_count = journals[
    journals["EntryType"].isin(CLOSING_TYPES)
].shape[0]

precision_passed = all([

    ledger_rows == EXPECTED_LEDGER_ROWS,

    debit_total == EXPECTED_TOTAL,

    credit_total == EXPECTED_TOTAL,

    scaled_debit == scaled_credit,

    roundtrip_failures == 0,

    sqlite_conversion_failures == 0,

    combined_integer_safe
])

journal_passed = all([

    selected_candidate is not None,

    conflicting_matches == 0,

    len(controls_df) == EXPECTED_JOURNALS,

    unbalanced_journals == 0,

    opening_count == 1,

    closing_count == 6
])

overall_passed = all([

    precision_passed,

    journal_passed,

    integrity_passed,

    len(fk_violations) == 0
])


# ============================================================
# 13. EXPORT VALIDATION REPORTS
# ============================================================

save_csv(
    joins_df,
    "73_financial_journal_join_validation.csv"
)

save_csv(
    precision_df,
    "74_financial_integer_precision_validation.csv"
)

save_csv(
    controls_df,
    "75_individual_journal_balance_controls.csv"
)

save_csv(
    classification_df,
    "76_journal_classification_summary.csv"
)

save_csv(
    treatment_df,
    "77_opening_closing_account_review.csv"
)

save_csv(
    currency_df,
    "78_financial_currency_assessment.csv"
)


# ============================================================
# 14. FINAL ASSESSMENT SUMMARY
# ============================================================

summary = f"""
============================================================
FINANCIAL SQL PREIMPLEMENTATION VALIDATION
STAGE 4.7.2.3.1
============================================================

Assessment date: {datetime.now():%Y-%m-%d %H:%M:%S}

SOURCE COVERAGE
------------------------------------------------------------
General ledger records assessed: {ledger_rows:,}
Journal records assessed: {len(journals)}
Journal-related ledger records: {len(journal_rows):,}

JOURNAL JOIN VALIDATION
------------------------------------------------------------
{joins_df.to_string(index=False)}

Conflicting candidate matches: {conflicting_matches}
Selected technical candidate: {selected_candidate}
Journal join technical assessment passed: {journal_passed}

MONETARY PRECISION
------------------------------------------------------------
Exact total debit: {debit_total}
Exact total credit: {credit_total}
Scaled integer debit: {scaled_debit}
Scaled integer credit: {scaled_credit}
Scaled integer difference: {scaled_debit - scaled_credit}
Roundtrip failures: {roundtrip_failures}
SQLite conversion failures: {sqlite_conversion_failures}
Combined absolute integer total: {combined_absolute_total}
Integer aggregation safe: {combined_integer_safe}
Monetary precision passed: {precision_passed}

INDIVIDUAL JOURNAL CONTROLS
------------------------------------------------------------
Journals assessed: {len(controls_df)}
Balanced journals: {balanced_journals}
Unbalanced journals: {unbalanced_journals}
Opening journals: {opening_count}
Closing journals: {closing_count}

JOURNAL CLASSIFICATION
------------------------------------------------------------
{classification_df.to_string(index=False)}

OPENING AND CLOSING ACCOUNT REVIEW
------------------------------------------------------------
{treatment_df.to_string(index=False)}

CURRENCY ASSESSMENT
------------------------------------------------------------
Potential currency fields: {len(currency_fields)}
Currency value groups: {len(currency_df)}
Reporting currency confirmed: False

QUALITY CONTROL
------------------------------------------------------------
Database integrity passed: {integrity_passed}
Foreign-key violations: {len(fk_violations)}
Database modified: False
Business records modified: 0
SQL views created: 0

FINAL ASSESSMENT
------------------------------------------------------------
Technical preimplementation passed: {overall_passed}
Journal business treatment approved: False
Financial KPIs certified: 0
Financial reporting approved: False
Budget variance approved: False

============================================================
"""

summary_path = (
    VALIDATION
    / "79_financial_sql_preimplementation_summary.txt"
)

summary_path.write_text(
    summary,
    encoding="utf-8"
)

print(summary)

print("Financial preimplementation reports generated.")

if not overall_passed:

    print(
        "Technical exceptions require investigation "
        "before SQL view implementation."
    )

    raise SystemExit(1)
