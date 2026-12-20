
# ============================================================
# PROJECT: 360-Degree Enterprise Business Health Assessment
# STAGE 2: DATASET INSPECTION AND MASTER INVENTORY
# ============================================================

from pathlib import Path
import pandas as pd

# ------------------------------------------------------------
# 1. DEFINE PROJECT DIRECTORIES
# ------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DATA_DIR = PROJECT_ROOT / "02_Data" / "Raw"

OUTPUT_DIR = PROJECT_ROOT / "02_Data" / "Reference"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------
# 2. FIND ALL CSV FILES
# ------------------------------------------------------------

csv_files = sorted(RAW_DATA_DIR.glob("*.csv"))

print("=" * 65)
print("CHARLES RIVER HOME FURNISHINGS")
print("DATASET INSPECTION")
print("=" * 65)

print(f"\nCSV files found: {len(csv_files)}")

if not csv_files:
    raise FileNotFoundError(
        f"No CSV files found in: {RAW_DATA_DIR}"
    )

# ------------------------------------------------------------
# 3. INITIALIZE INVENTORY
# ------------------------------------------------------------

inventory_records = []
column_records = []
error_records = []

# ------------------------------------------------------------
# 4. INSPECT EACH CSV FILE
# ------------------------------------------------------------

for number, file_path in enumerate(csv_files, start=1):

    print(
        f"\nInspecting {number}/{len(csv_files)}: "
        f"{file_path.name}"
    )

    try:

        # Read a sample to identify columns and data types
        encoding = "utf-8-sig"

        try:
            sample = pd.read_csv(
                file_path,
                nrows=1000,
                encoding=encoding,
                low_memory=False
            )

        except UnicodeDecodeError:

            encoding = "latin-1"

            sample = pd.read_csv(
                file_path,
                nrows=1000,
                encoding=encoding,
                low_memory=False
            )

        columns = list(sample.columns)

        sample_dtypes = {
            col: str(sample[col].dtype)
            for col in columns
        }

        # Initialize counters
        total_rows = 0
        duplicate_rows_within_chunks = 0

        missing_counts = {
            col: 0 for col in columns
        }

        # Process large files in manageable chunks
        for chunk in pd.read_csv(
            file_path,
            chunksize=100000,
            encoding=encoding,
            low_memory=False
        ):

            total_rows += len(chunk)

            missing = chunk.isna().sum()

            for col in columns:
                missing_counts[col] += int(missing[col])

            # Counts duplicates within each chunk only.
            # Duplicates spanning different chunks are not counted.
            duplicate_rows_within_chunks += int(
                chunk.duplicated().sum()
            )

        # ----------------------------------------------------
        # 5. FILE-LEVEL INVENTORY
        # ----------------------------------------------------

        total_missing = sum(missing_counts.values())

        candidate_ids = [
            col for col in columns
            if col.lower().endswith("id")
        ]

        inventory_records.append({

            "Table_Name": file_path.stem,

            "File_Name": file_path.name,

            "Record_Count": total_rows,

            "Column_Count": len(columns),

            "Missing_Cells": total_missing,

            "Missing_Percentage": round(
                total_missing / (total_rows * len(columns)) * 100,
                2
            ) if total_rows and columns else 0,

            "Columns_With_Missing_Values": sum(
                value > 0 for value in missing_counts.values()
            ),

            "Duplicate_Rows_Within_Chunks":
                duplicate_rows_within_chunks,

            "Potential_ID_Columns": ", ".join(candidate_ids),

            "File_Size_MB": round(
                file_path.stat().st_size / (1024 * 1024),
                2
            )

        })

        # ----------------------------------------------------
        # 6. COLUMN-LEVEL INVENTORY
        # ----------------------------------------------------

        for col in columns:

            missing_count = missing_counts[col]

            sample_values = (
                sample[col]
                .dropna()
                .astype(str)
                .head(3)
                .tolist()
            )

            column_records.append({

                "Table_Name": file_path.stem,

                "Column_Name": col,

                "Data_Type_Sample": sample_dtypes[col],

                "Missing_Count": missing_count,

                "Missing_Percentage": round(
                    missing_count / total_rows * 100,
                    2
                ) if total_rows else 0,

                "Potential_ID_Column":
                    col.lower().endswith("id"),

                "Sample_Values": " | ".join(sample_values)

            })

        print(
            f"Records: {total_rows:,} | "
            f"Columns: {len(columns)} | "
            f"Missing cells: {total_missing:,}"
        )

    except Exception as error:

        print(f"ERROR: {error}")

        error_records.append({

            "File_Name": file_path.name,

            "Error": str(error)

        })

# ------------------------------------------------------------
# 7. CREATE OUTPUT DATAFRAMES
# ------------------------------------------------------------

inventory_df = pd.DataFrame(inventory_records)

column_df = pd.DataFrame(column_records)

errors_df = pd.DataFrame(error_records)

# ------------------------------------------------------------
# 8. EXPORT RESULTS
# ------------------------------------------------------------

inventory_df.to_csv(
    OUTPUT_DIR / "01_dataset_inventory.csv",
    index=False
)

column_df.to_csv(
    OUTPUT_DIR / "02_column_profile.csv",
    index=False
)

errors_df.to_csv(
    OUTPUT_DIR / "03_inspection_errors.csv",
    index=False
)

# ------------------------------------------------------------
# 9. DISPLAY FINAL SUMMARY
# ------------------------------------------------------------

print("\n" + "=" * 65)
print("DATASET INSPECTION COMPLETED")
print("=" * 65)

print(
    f"\nTotal CSV files inspected: "
    f"{len(inventory_df)}"
)

print(
    f"Total records: "
    f"{inventory_df['Record_Count'].sum():,}"
)

print(
    f"Total columns across all tables: "
    f"{inventory_df['Column_Count'].sum():,}"
)

print(
    f"Total missing cells: "
    f"{inventory_df['Missing_Cells'].sum():,}"
)

print(
    f"Files with errors: "
    f"{len(errors_df)}"
)

print("\nLargest tables:")

if not inventory_df.empty:

    print(
        inventory_df.nlargest(
            10,
            "Record_Count"
        )[
            ["File_Name", "Record_Count", "Column_Count"]
        ].to_string(index=False)
    )

print("\nOutput files saved in:")

print(OUTPUT_DIR)

print("\nInspection finished successfully.")
