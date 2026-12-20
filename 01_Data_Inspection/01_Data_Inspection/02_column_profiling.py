
import pandas as pd
from pathlib import Path

# ==========================================================
# 1. PROJECT PATHS
# ==========================================================

BASE_DIR = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

RAW_DIR = BASE_DIR / "02_Data" / "Raw"
OUTPUT_DIR = BASE_DIR / "02_Data" / "Reference"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ==========================================================
# 2. STORAGE FOR RESULTS
# ==========================================================

column_profiles = []
key_candidates = []

# ==========================================================
# 3. INSPECT EACH CSV FILE
# ==========================================================

csv_files = sorted(RAW_DIR.glob("*.csv"))

print("=" * 65)
print("DETAILED COLUMN PROFILING")
print("=" * 65)

for index, file_path in enumerate(csv_files, start=1):

    print(
        f"\nProcessing {index}/{len(csv_files)}: "
        f"{file_path.name}"
    )

    try:
        try:
            df = pd.read_csv(file_path, encoding="utf-8-sig")
        except UnicodeDecodeError:
            df = pd.read_csv(file_path, encoding="cp1252")

        table_name = file_path.stem

        for column in df.columns:

            series = df[column]

            missing_count = int(series.isna().sum())
            total_records = len(df)

            missing_percentage = (
                missing_count / total_records * 100
                if total_records > 0 else 0
            )

            unique_count = int(series.nunique(dropna=True))

            data_type = str(series.dtype)

            sample_values = (
                series.dropna()
                .astype(str)
                .unique()[:5]
            )

            # Potential primary key
            is_candidate_key = (
                total_records > 0
                and missing_count == 0
                and unique_count == total_records
            )

            column_profiles.append({
                "Table_Name": table_name,
                "Column_Name": column,
                "Data_Type": data_type,
                "Total_Records": total_records,
                "Missing_Count": missing_count,
                "Missing_Percentage": round(
                    missing_percentage, 2
                ),
                "Unique_Values": unique_count,
                "Potential_Primary_Key": is_candidate_key,
                "Sample_Values": " | ".join(sample_values)
            })

            if is_candidate_key:
                key_candidates.append({
                    "Table_Name": table_name,
                    "Column_Name": column,
                    "Record_Count": total_records,
                    "Unique_Count": unique_count
                })

    except Exception as error:
        print(f"ERROR: {file_path.name}: {error}")

# ==========================================================
# 4. CREATE DATAFRAMES
# ==========================================================

profile_df = pd.DataFrame(column_profiles)
keys_df = pd.DataFrame(key_candidates)

# ==========================================================
# 5. EXPORT RESULTS
# ==========================================================

profile_path = OUTPUT_DIR / "column_profile.csv"
keys_path = OUTPUT_DIR / "potential_primary_keys.csv"

profile_df.to_csv(profile_path, index=False)
keys_df.to_csv(keys_path, index=False)

# ==========================================================
# 6. SUMMARY
# ==========================================================

print("\n" + "=" * 65)
print("COLUMN PROFILING COMPLETED")
print("=" * 65)

print(f"Tables inspected: {len(csv_files)}")
print(f"Columns profiled: {len(profile_df)}")
print(f"Potential primary keys: {len(keys_df)}")

print("\nPotential primary keys:")

if not keys_df.empty:
    print(keys_df.to_string(index=False))
else:
    print("No candidate keys identified.")

print("\nFiles saved:")
print(profile_path)
print(keys_path)

print("\nInspection completed successfully.")
