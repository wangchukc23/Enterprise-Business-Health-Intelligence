
from pathlib import Path
import pandas as pd
import gc

# ---------------------------------------------------------
# 1. PROJECT PATHS
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "02_Data" / "Raw"
OUTPUT_DIR = PROJECT_ROOT / "02_Data" / "Reference"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

KEY_REPORT = OUTPUT_DIR / "04_key_validation.csv"
RELATIONSHIP_REPORT = OUTPUT_DIR / "05_relationship_candidates.csv"
SUMMARY_REPORT = OUTPUT_DIR / "06_relationship_summary.txt"

# ---------------------------------------------------------
# 2. FIND CSV FILES AND ID COLUMNS
# ---------------------------------------------------------

csv_files = sorted(RAW_DIR.glob("*.csv"))

if not csv_files:
    raise FileNotFoundError(
        f"No CSV files found in: {RAW_DIR}"
    )

table_columns = {}

print(f"Found {len(csv_files)} CSV files.")
print("Inspecting ID columns...\n")

for file_path in csv_files:
    try:
        headers = pd.read_csv(file_path, nrows=0).columns.tolist()

        # Identify columns whose names end in ID
        id_columns = [
            col for col in headers
            if col.strip().upper().endswith("ID")
        ]

        table_columns[file_path.stem] = {
            "path": file_path,
            "id_columns": id_columns
        }

    except Exception as error:
        print(f"Could not inspect {file_path.name}: {error}")

# ---------------------------------------------------------
# 3. VALIDATE POTENTIAL PRIMARY KEYS
# ---------------------------------------------------------

key_validation = []
parent_key_values = {}

print("Validating potential primary keys...\n")

for table_name, details in table_columns.items():

    file_path = details["path"]
    id_columns = details["id_columns"]

    if not id_columns:
        continue

    try:
        df = pd.read_csv(
            file_path,
            usecols=id_columns,
            dtype="string",
            low_memory=False
        )

        for column in id_columns:

            values = df[column].str.strip()
            values = values[values.notna() & values.ne("")]

            total_non_null = len(values)
            unique_count = values.nunique()
            duplicate_count = total_non_null - unique_count

            is_unique = (
                total_non_null > 0
                and duplicate_count == 0
            )

            key_validation.append({
                "Table_Name": table_name,
                "Column_Name": column,
                "Non_Null_Count": total_non_null,
                "Unique_Count": unique_count,
                "Duplicate_Count": duplicate_count,
                "Uniqueness_Percentage": (
                    round(unique_count / total_non_null * 100, 2)
                    if total_non_null else 0
                ),
                "Potential_Primary_Key": is_unique
            })

            # Keep unique values for possible parent keys
            if is_unique:
                parent_key_values.setdefault(column, []).append({
                    "table": table_name,
                    "values": set(values.tolist())
                })

        print(f"Validated: {table_name}")

        del df
        gc.collect()

    except Exception as error:
        print(f"Error validating {table_name}: {error}")

# Save key validation report
key_df = pd.DataFrame(key_validation)
key_df.to_csv(KEY_REPORT, index=False)

# ---------------------------------------------------------
# 4. DISCOVER AND VALIDATE RELATIONSHIPS
# ---------------------------------------------------------

relationship_results = []

print("\nChecking possible foreign-key relationships...\n")

for child_table, details in table_columns.items():

    file_path = details["path"]
    id_columns = details["id_columns"]

    if not id_columns:
        continue

    try:
        df = pd.read_csv(
            file_path,
            usecols=id_columns,
            dtype="string",
            low_memory=False
        )

        for column in id_columns:

            # A possible parent must have the same column name
            possible_parents = parent_key_values.get(column, [])

            if not possible_parents:
                continue

            child_values = df[column].str.strip()
            child_values = child_values[
                child_values.notna() & child_values.ne("")
            ]

            if len(child_values) == 0:
                continue

            child_unique_count = child_values.nunique()

            for parent in possible_parents:

                parent_table = parent["table"]
                parent_values = parent["values"]

                # Do not compare a table with itself
                if child_table == parent_table:
                    continue

                matched_values = child_values.isin(
                    parent_values
                ).sum()

                unmatched_values = len(child_values) - matched_values

                match_rate = (
                    matched_values / len(child_values) * 100
                )

                if match_rate >= 99.5:
                    assessment = "Strong candidate"
                elif match_rate >= 95:
                    assessment = "Review"
                else:
                    assessment = "Weak candidate"

                relationship_results.append({
                    "Parent_Table": parent_table,
                    "Parent_Key": column,
                    "Child_Table": child_table,
                    "Foreign_Key_Candidate": column,
                    "Child_Non_Null_Count": len(child_values),
                    "Child_Unique_Count": child_unique_count,
                    "Matched_Values": matched_values,
                    "Unmatched_Values": unmatched_values,
                    "Match_Rate_Percentage": round(match_rate, 2),
                    "Assessment": assessment
                })

        print(f"Checked: {child_table}")

        del df
        gc.collect()

    except Exception as error:
        print(f"Error checking {child_table}: {error}")

# ---------------------------------------------------------
# 5. SAVE RELATIONSHIP REPORT
# ---------------------------------------------------------

relationship_df = pd.DataFrame(relationship_results)

if not relationship_df.empty:
    relationship_df = relationship_df.sort_values(
        by="Match_Rate_Percentage",
        ascending=False
    )

relationship_df.to_csv(
    RELATIONSHIP_REPORT,
    index=False
)

# ---------------------------------------------------------
# 6. CREATE SUMMARY
# ---------------------------------------------------------

strong_count = 0
review_count = 0
weak_count = 0

if not relationship_df.empty:
    strong_count = (
        relationship_df["Assessment"] == "Strong candidate"
    ).sum()

    review_count = (
        relationship_df["Assessment"] == "Review"
    ).sum()

    weak_count = (
        relationship_df["Assessment"] == "Weak candidate"
    ).sum()

summary = f"""
STAGE 2.3: TABLE RELATIONSHIP DISCOVERY
=======================================

CSV tables inspected: {len(csv_files)}

ID columns evaluated: {len(key_df)}

Potential unique key columns:
{int(key_df["Potential_Primary_Key"].sum()) if not key_df.empty else 0}

Relationship candidates identified:
{len(relationship_df)}

Strong candidates (99.5% or higher match):
{strong_count}

Review candidates (95% to below 99.5%):
{review_count}

Weak candidates (below 95%):
{weak_count}

OUTPUT FILES
------------
04_key_validation.csv
05_relationship_candidates.csv
06_relationship_summary.txt

IMPORTANT
---------
These results identify candidate keys and relationships.
They do not automatically establish the official database
schema or prove that a relationship is valid for every
business process.

Review the results before creating SQL foreign keys or
Power BI relationships.
"""

SUMMARY_REPORT.write_text(summary, encoding="utf-8")

print("\n" + summary)

print("Stage 2.3 completed.")
print(f"Key report: {KEY_REPORT}")
print(f"Relationship report: {RELATIONSHIP_REPORT}")
print(f"Summary: {SUMMARY_REPORT}")
