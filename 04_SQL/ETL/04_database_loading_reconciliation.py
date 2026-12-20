# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE 4.3.1: Database Loading Reconciliation
# PURPOSE: Independently verify existing SQLite records
# ============================================================

from pathlib import Path
from datetime import datetime
import sqlite3
import pandas as pd

# ============================================================
# 1. PROJECT PATHS
# ============================================================

candidates = [
    Path.cwd(),
    *Path(__file__).resolve().parents,
    Path(r"D:\Academic\Project\Enterprise_Business_Health_Intelligence")
]

ROOT = next(
    (
        p for p in candidates
        if (
            p / "02_Data"
            / "Data_Quality_Reports"
            / "64_processed_dataset_manifest.csv"
        ).is_file()
    ),
    None
)

if ROOT is None:
    raise FileNotFoundError("Project root could not be located.")

DATABASE_PATH = (
    ROOT / "04_SQL" / "Database"
    / "enterprise_business_health.db"
)

MANIFEST_PATH = (
    ROOT / "02_Data" / "Data_Quality_Reports"
    / "64_processed_dataset_manifest.csv"
)

OUTPUT_DIR = ROOT / "04_SQL" / "Validation"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

if not DATABASE_PATH.is_file():
    raise FileNotFoundError(DATABASE_PATH)

print("=" * 65)
print("ENTERPRISE DATABASE LOADING RECONCILIATION")
print("=" * 65)

print(f"Project root: {ROOT}")
print(f"Database: {DATABASE_PATH}")

# ============================================================
# 2. LOAD EXPECTED DATASET INVENTORY
# ============================================================

manifest = pd.read_csv(
    MANIFEST_PATH,
    dtype={"Table_Name": str, "Primary_Key": str}
)

assert len(manifest) == 82
assert manifest["Table_Name"].is_unique
assert manifest["Record_Count"].sum() == 2270230
assert manifest["Column_Count"].sum() == 922

expected_tables = set(manifest["Table_Name"])

audit_tables = {
    "audit_project_metadata",
    "audit_data_loading",
    "audit_database_validation"
}

# Safely quote SQLite identifiers

def quote_identifier(value):
    return '"' + str(value).replace('"', '""') + '"'

# ============================================================
# 3. CONNECT IN READ-ONLY MODE
# ============================================================

connection = sqlite3.connect(
    DATABASE_PATH.resolve().as_uri() + "?mode=ro",
    uri=True,
    timeout=60
)

results = []
foreign_key_count = 0

try:

    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("BEGIN")

    actual_tables = {
        row[0]
        for row in connection.execute("""
            SELECT name
            FROM main.sqlite_master
            WHERE type = 'table'
              AND name NOT GLOB 'sqlite_*'
        """)
    }

    missing_tables = expected_tables - actual_tables

    unexpected_tables = (
        actual_tables - expected_tables - audit_tables
    )

    missing_audit_tables = audit_tables - actual_tables

    # ========================================================
    # 4. RECONCILE ALL 82 BUSINESS TABLES
    # ========================================================

    for position, row in enumerate(
        manifest.itertuples(index=False), start=1
    ):

        table = row.Table_Name
        expected_rows = int(row.Record_Count)
        expected_columns = int(row.Column_Count)
        primary_key = row.Primary_Key

        exists = table in actual_tables

        actual_rows = None
        actual_columns = None
        actual_nulls = None
        primary_key_valid = False

        expected_nulls = int(row.Missing_Cells)

        if exists:

            quoted_table = quote_identifier(table)
            quoted_key = quote_identifier(primary_key)

            schema = connection.execute(
                f"PRAGMA table_info({quoted_table})"
            ).fetchall()

            actual_columns = len(schema)

            columns = [column[1] for column in schema]

            actual_rows = connection.execute(
                f"SELECT COUNT(*) FROM {quoted_table}"
            ).fetchone()[0]

            # Count database NULL cells

            null_expression = " + ".join(
                f"COUNT(*) - COUNT({quote_identifier(col)})"
                for col in columns
            )

            actual_nulls = connection.execute(
                f"SELECT {null_expression} FROM {quoted_table}"
            ).fetchone()[0]

            # Verify declared primary key and stored values

            declared_keys = [
                column[1]
                for column in schema
                if column[5] > 0
            ]

            if primary_key in columns:

                distinct_keys, missing_keys = connection.execute(
                    f"""
                    SELECT
                        COUNT(DISTINCT {quoted_key}),
                        COUNT(*) - COUNT({quoted_key})
                    FROM {quoted_table}
                    """
                ).fetchone()

                primary_key_valid = (
                    declared_keys == [primary_key]
                    and distinct_keys == actual_rows
                    and missing_keys == 0
                )

            foreign_key_count += len(
                connection.execute(
                    f"PRAGMA foreign_key_list({quoted_table})"
                ).fetchall()
            )

        passed = (
            exists
            and actual_rows == expected_rows
            and actual_columns == expected_columns
            and actual_nulls == expected_nulls
            and primary_key_valid
        )

        results.append({
            "Table_Name": table,
            "Table_Exists": exists,
            "Expected_Records": expected_rows,
            "Actual_Records": actual_rows,
            "Record_Difference": (
                actual_rows - expected_rows
                if actual_rows is not None else None
            ),
            "Expected_Columns": expected_columns,
            "Actual_Columns": actual_columns,
            "Expected_Missing_Cells": expected_nulls,
            "Actual_NULL_Cells": actual_nulls,
            "Primary_Key_Valid": primary_key_valid,
            "Reconciliation_Passed": passed
        })

        print(
            f"[{position:02d}/82] {table:<35} "
            f"{'PASSED' if passed else 'FAILED'}"
        )

    # ========================================================
    # 5. DATABASE INTEGRITY
    # ========================================================

    integrity_results = connection.execute(
        "PRAGMA integrity_check"
    ).fetchall()

    integrity_passed = integrity_results == [("ok",)]

    foreign_key_violations = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    audit_record_count = (
        connection.execute(
            "SELECT COUNT(*) FROM audit_data_loading"
        ).fetchone()[0]
        if "audit_data_loading" in actual_tables
        else None
    )

finally:
    connection.close()

# ============================================================
# 6. CONSOLIDATE VALIDATION RESULTS
# ============================================================

reconciliation = pd.DataFrame(results)

total_records = int(
    reconciliation["Actual_Records"].sum()
)

total_columns = int(
    reconciliation["Actual_Columns"].sum()
)

total_nulls = int(
    reconciliation["Actual_NULL_Cells"].sum()
)

passed_tables = int(
    reconciliation["Reconciliation_Passed"].sum()
)

failed_tables = len(reconciliation) - passed_tables

valid_primary_keys = int(
    reconciliation["Primary_Key_Valid"].sum()
)

overall_passed = all([
    len(actual_tables) == 85,
    not missing_tables,
    not unexpected_tables,
    not missing_audit_tables,
    passed_tables == 82,
    total_records == 2270230,
    total_columns == 922,
    total_nulls == 1050272,
    valid_primary_keys == 82,
    foreign_key_count == 98,
    integrity_passed,
    len(foreign_key_violations) == 0
])

# ============================================================
# 7. EXPORT RECONCILIATION REPORTS
# ============================================================

reconciliation.to_csv(
    OUTPUT_DIR / "18_existing_database_reconciliation.csv",
    index=False
)

reconciliation[
    ~reconciliation["Reconciliation_Passed"]
].to_csv(
    OUTPUT_DIR / "19_database_reconciliation_exceptions.csv",
    index=False
)

pd.DataFrame(
    foreign_key_violations,
    columns=[
        "Child_Table",
        "Row_ID",
        "Parent_Table",
        "Foreign_Key_ID"
    ]
).to_csv(
    OUTPUT_DIR / "20_database_foreign_key_violations.csv",
    index=False
)

# ============================================================
# 8. GENERATE FINAL SUMMARY
# ============================================================

database_size = DATABASE_PATH.stat().st_size / (1024 ** 2)

summary = f"""
============================================================
ENTERPRISE DATABASE LOADING RECONCILIATION
============================================================

Assessment date: {datetime.now():%Y-%m-%d %H:%M:%S}

DATABASE ENVIRONMENT
------------------------------------------------------------
Database: {DATABASE_PATH.name}
Database size (MB): {database_size:.2f}
Total database tables: {len(actual_tables)}
Expected business tables: 82
Existing business tables: {len(expected_tables & actual_tables)}
Missing business tables: {len(missing_tables)}
Unexpected tables: {len(unexpected_tables)}
Missing audit tables: {len(missing_audit_tables)}

RECORD RECONCILIATION
------------------------------------------------------------
Expected records: 2,270,230
Actual records: {total_records:,}
Record difference: {total_records - 2270230:,}

Expected columns: 922
Actual columns: {total_columns:,}

Expected missing cells: 1,050,272
Actual database NULL cells: {total_nulls:,}

RELATIONAL VALIDATION
------------------------------------------------------------
Valid primary keys: {valid_primary_keys}
Expected foreign-key constraints: 98
Actual foreign-key constraints: {foreign_key_count}
Foreign-key violations: {len(foreign_key_violations)}
Database integrity passed: {integrity_passed}

TABLE RECONCILIATION
------------------------------------------------------------
Tables assessed: {len(reconciliation)}
Tables passed: {passed_tables}
Tables failed: {failed_tables}

AUDIT STATUS
------------------------------------------------------------
Existing loading audit records: {audit_record_count}
Database modified: False
Business records inserted: 0
Business records deleted: 0

FINAL ASSESSMENT
------------------------------------------------------------
Overall reconciliation passed: {overall_passed}

============================================================
"""

summary_path = (
    OUTPUT_DIR / "21_database_loading_reconciliation_summary.txt"
)

summary_path.write_text(summary, encoding="utf-8")

print(summary)

print("Reports saved successfully.")
print(f"Output directory: {OUTPUT_DIR}")

if not overall_passed:
    raise SystemExit(1)