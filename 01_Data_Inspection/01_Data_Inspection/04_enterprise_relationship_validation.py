
from pathlib import Path
from collections import defaultdict
import pandas as pd
import gc

# =====================================================
# 1. PROJECT CONFIGURATION
# =====================================================

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "02_Data" / "Raw"
OUTPUT = ROOT / "02_Data" / "Reference"

OUTPUT.mkdir(parents=True, exist_ok=True)

# Tables whose primary-key column does not follow
# the usual TableNameID naming convention.
PK_OVERRIDES = {
    "PromotionProgram": "PromotionID",
    "PurchaseRequisition": "RequisitionID",
    "PurchaseOrderLine": "POLineID",
    "PurchaseInvoiceLine": "PILineID",
    "DisbursementPayment": "DisbursementID",
    "BillOfMaterial": "BOMID",
    "BillOfMaterialLine": "BOMLineID"
}

# =====================================================
# 2. DISCOVER TABLES AND PRIMARY-KEY COLUMNS
# =====================================================

files = {
    f.stem: f for f in RAW.glob("*.csv")
}

if not files:
    raise FileNotFoundError(f"No CSV files found in {RAW}")

table_headers = {}

for table, path in files.items():
    headers = pd.read_csv(path, nrows=0).columns.tolist()
    table_headers[table] = headers

primary_keys = {}

for table, headers in table_headers.items():
    expected_key = PK_OVERRIDES.get(
        table, f"{table}ID"
    )

    if expected_key in headers:
        primary_keys[table] = expected_key

print(f"Tables discovered: {len(files)}")
print(f"Expected primary-key columns found: {len(primary_keys)}")

# =====================================================
# 3. VALIDATE PRIMARY KEYS
# =====================================================

key_results = []
parent_values = {}

for table, key in primary_keys.items():

    df = pd.read_csv(
        files[table],
        usecols=[key],
        dtype="string",
        keep_default_na=False
    )

    values = df[key].str.strip()
    nonblank = values[values.ne("")]

    null_count = len(values) - len(nonblank)
    unique_count = nonblank.nunique()
    duplicate_count = len(nonblank) - unique_count

    valid_pk = (
        null_count == 0 and duplicate_count == 0
    )

    key_results.append({
        "Table": table,
        "Primary_Key_Candidate": key,
        "Record_Count": len(values),
        "Null_Count": null_count,
        "Unique_Count": unique_count,
        "Duplicate_Count": duplicate_count,
        "Valid_PK_Candidate": valid_pk
    })

    if valid_pk:
        parent_values[key] = {
            "table": table,
            "values": set(nonblank.tolist())
        }

    print(f"Validated primary key: {table}")

    del df
    gc.collect()

key_df = pd.DataFrame(key_results)

key_df.to_csv(
    OUTPUT / "07_canonical_key_validation.csv",
    index=False
)

# =====================================================
# 4. VALIDATE FOREIGN-KEY CANDIDATES
# =====================================================

relationship_results = []

# Build lookup by parent key column name.
parent_lookup = defaultdict(list)

for key, info in parent_values.items():
    parent_lookup[key].append(info)

for child_table, headers in table_headers.items():

    # Only inspect columns that could reference
    # a validated parent key.
    candidate_columns = [
        col for col in headers
        if col in parent_lookup
        and col != primary_keys.get(child_table)
    ]

    if not candidate_columns:
        continue

    df = pd.read_csv(
        files[child_table],
        usecols=candidate_columns,
        dtype="string",
        keep_default_na=False
    )

    for column in candidate_columns:

        child_values = df[column].str.strip()
        child_values = child_values[child_values.ne("")]

        if len(child_values) == 0:
            continue

        for parent in parent_lookup[column]:

            parent_table = parent["table"]

            if parent_table == child_table:
                continue

            parent_set = parent["values"]

            matched = child_values.isin(parent_set).sum()
            unmatched = len(child_values) - matched

            match_rate = matched / len(child_values) * 100

            distinct_child_values = child_values.nunique()

            if match_rate == 100:
                assessment = "Fully matched candidate"
            elif match_rate >= 99.5:
                assessment = "Near complete - review"
            else:
                assessment = "Partial - investigate"

            if distinct_child_values == len(child_values):
                cardinality = "Potential one-to-one"
            else:
                cardinality = "Potential one-to-many"

            relationship_results.append({
                "Parent_Table": parent_table,
                "Parent_Key": column,
                "Child_Table": child_table,
                "Foreign_Key_Candidate": column,
                "Child_Nonblank_Count": len(child_values),
                "Child_Distinct_Count": distinct_child_values,
                "Matched_Rows": int(matched),
                "Unmatched_Rows": int(unmatched),
                "Match_Rate_Percentage": round(match_rate, 2),
                "Potential_Cardinality": cardinality,
                "Assessment": assessment
            })

    print(f"Checked foreign keys: {child_table}")

    del df
    gc.collect()

relationship_df = pd.DataFrame(relationship_results)

if not relationship_df.empty:
    relationship_df = relationship_df.sort_values(
        ["Assessment", "Match_Rate_Percentage"],
        ascending=[True, False]
    )

relationship_df.to_csv(
    OUTPUT / "08_verified_relationship_candidates.csv",
    index=False
)

# =====================================================
# 5. GENERATE SUMMARY
# =====================================================

valid_pk_count = (
    int(key_df["Valid_PK_Candidate"].sum())
    if not key_df.empty else 0
)

fully_matched = 0
near_complete = 0
partial = 0

if not relationship_df.empty:
    fully_matched = int(
        (relationship_df["Assessment"] ==
         "Fully matched candidate").sum()
    )

    near_complete = int(
        (relationship_df["Assessment"] ==
         "Near complete - review").sum()
    )

    partial = int(
        (relationship_df["Assessment"] ==
         "Partial - investigate").sum()
    )

summary = f"""
ENTERPRISE DATA MODEL VALIDATION
================================

Tables discovered: {len(files)}

Expected primary keys found: {len(primary_keys)}

Valid primary-key candidates: {valid_pk_count}

Foreign-key relationship candidates:
{len(relationship_df)}

Fully matched candidates: {fully_matched}
Near-complete candidates: {near_complete}
Partial matches requiring investigation: {partial}

OUTPUT FILES
------------
07_canonical_key_validation.csv
08_verified_relationship_candidates.csv

IMPORTANT
---------
These are data-based relationship candidates.

A 100% match rate does not independently prove
a business relationship. Table definitions,
business processes and cardinality must also
be reviewed before finalizing the database model.
"""

(OUTPUT / "09_data_model_validation_summary.txt").write_text(
    summary,
    encoding="utf-8"
)

print(summary)
print("Enterprise relationship validation completed.")
