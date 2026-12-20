# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE: Database Recovery and Revalidation
# PURPOSE: Identify the complete enterprise SQLite database
# ============================================================

from pathlib import Path
from contextlib import closing
import sqlite3
import pandas as pd

ROOT = Path(
    r"D:\Academic\Project"
    r"\Enterprise_Business_Health_Intelligence"
)

OUTPUT = ROOT / "04_SQL" / "Validation"
OUTPUT.mkdir(parents=True, exist_ok=True)

EXPECTED_BUSINESS_TABLES = 82
EXPECTED_BUSINESS_RECORDS = 2270230
EXPECTED_LEDGER_RECORDS = 815921

database_files = sorted({
    path
    for extension in ("*.db", "*.sqlite", "*.sqlite3")
    for path in ROOT.rglob(extension)
    if path.is_file()
})

results = []

print("=" * 65)
print("ENTERPRISE DATABASE RECOVERY INSPECTION")
print("=" * 65)

print(f"Database files discovered: {len(database_files)}")

for database in database_files:

    print(f"\nInspecting: {database.name}")

    result = {
        "Database_Name": database.name,
        "Database_Path": str(database),
        "Size_MB": round(
            database.stat().st_size / (1024 ** 2), 2
        ),
        "Total_Tables": 0,
        "Business_Tables": 0,
        "Business_Records": 0,
        "Ledger_Records": 0,
        "Financial_Views": 0,
        "Integrity_Passed": False,
        "Foreign_Key_Violations": None,
        "Recovery_Candidate": False,
        "Error": ""
    }

    try:

        uri = database.resolve().as_uri() + "?mode=ro"

        with closing(
            sqlite3.connect(
                uri,
                uri=True,
                timeout=30
            )
        ) as connection:

            connection.execute("PRAGMA query_only = ON")

            tables = [
                row[0]
                for row in connection.execute("""
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table'
                    ORDER BY name
                """)
            ]

            business_tables = [
                table for table in tables
                if not table.lower().startswith(
                    ("sqlite_", "audit_")
                )
            ]

            result["Total_Tables"] = len(tables)

            result["Business_Tables"] = len(
                business_tables
            )

            total_records = 0

            for table in business_tables:

                safe_name = '"' + table.replace(
                    '"', '""'
                ) + '"'

                count = connection.execute(
                    f"SELECT COUNT(*) FROM {safe_name}"
                ).fetchone()[0]

                total_records += count

            result["Business_Records"] = total_records

            if "GLEntry" in tables:

                result["Ledger_Records"] = (
                    connection.execute("""
                        SELECT COUNT(*)
                        FROM GLEntry
                    """).fetchone()[0]
                )

            result["Financial_Views"] = (
                connection.execute("""
                    SELECT COUNT(*)
                    FROM sqlite_master
                    WHERE type = 'view'
                    AND substr(name, 1, 7) = 'vw_fin_'
                """).fetchone()[0]
            )

            result["Integrity_Passed"] = (
                connection.execute(
                    "PRAGMA integrity_check"
                ).fetchall() == [("ok",)]
            )

            result["Foreign_Key_Violations"] = len(
                connection.execute(
                    "PRAGMA foreign_key_check"
                ).fetchall()
            )

            result["Recovery_Candidate"] = (
                result["Business_Tables"]
                == EXPECTED_BUSINESS_TABLES

                and result["Business_Records"]
                == EXPECTED_BUSINESS_RECORDS

                and result["Ledger_Records"]
                == EXPECTED_LEDGER_RECORDS

                and result["Integrity_Passed"]

                and result["Foreign_Key_Violations"] == 0
            )

    except Exception as error:

        result["Error"] = str(error)

    results.append(result)

    print(f"Size: {result['Size_MB']} MB")

    print(
        f"Business tables: "
        f"{result['Business_Tables']}"
    )

    print(
        f"Business records: "
        f"{result['Business_Records']:,}"
    )

    print(
        f"Ledger records: "
        f"{result['Ledger_Records']:,}"
    )

    print(
        f"Recovery candidate: "
        f"{result['Recovery_Candidate']}"
    )

    if result["Error"]:
        print(f"Error: {result['Error']}")


# ============================================================
# EXPORT RECOVERY INSPECTION RESULTS
# ============================================================

columns = [
    "Database_Name",
    "Database_Path",
    "Size_MB",
    "Total_Tables",
    "Business_Tables",
    "Business_Records",
    "Ledger_Records",
    "Financial_Views",
    "Integrity_Passed",
    "Foreign_Key_Violations",
    "Recovery_Candidate",
    "Error"
]

results_df = pd.DataFrame(
    results,
    columns=columns
)

results_df.to_csv(
    OUTPUT / "86_database_recovery_inspection.csv",
    index=False
)

valid_candidates = results_df[
    results_df["Recovery_Candidate"] == True
]

summary = f"""
============================================================
ENTERPRISE DATABASE RECOVERY INSPECTION
============================================================

Database files inspected: {len(results_df)}
Recovery candidates identified: {len(valid_candidates)}

DATABASE INSPECTION RESULTS
------------------------------------------------------------
{results_df.to_string(index=False)}

RECOVERY CANDIDATES
------------------------------------------------------------
{valid_candidates.to_string(index=False)}

FINAL ASSESSMENT
------------------------------------------------------------
Valid recovery candidate available: {not valid_candidates.empty}
Database files modified: False
Database files deleted: False
Database restoration performed: False

============================================================
"""

summary_path = (
    OUTPUT / "87_database_recovery_summary.txt"
)

summary_path.write_text(
    summary,
    encoding="utf-8"
)

print(summary)

print(f"Summary saved: {summary_path}")