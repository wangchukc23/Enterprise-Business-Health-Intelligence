"""
Enterprise Business Health Intelligence
Script 41B1: Existing HR Development Database Diagnostic
Version: 1.0

Read-only diagnostic.
No database modifications, deletions or replacements.
"""

from pathlib import Path
from datetime import datetime
import sqlite3
import hashlib
import json


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DB_DIR = ROOT / "04_SQL" / "Database"

PRODUCTION = (
    DB_DIR / "enterprise_business_health.db"
)

HR_DEVELOPMENT = (
    DB_DIR / "Development"
    / "enterprise_business_health_hr_dev.db"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    DB_DIR / "Backups"
    / "HR_Existing_Database_Diagnostic_Runs"
    / RUN_ID
)

ARCHIVE.mkdir(parents=True, exist_ok=False)


# ============================================================
# 2. FILE FINGERPRINT
# ============================================================

def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as stream:

        for block in iter(
            lambda: stream.read(1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


# ============================================================
# 3. READ-ONLY DATABASE INSPECTION
# ============================================================

def inspect_database(path):

    if not path.is_file():
        raise FileNotFoundError(path)

    for suffix in ("-wal", "-shm", "-journal"):

        if Path(str(path) + suffix).exists():

            raise RuntimeError(
                f"Active database sidecar detected: "
                f"{path}{suffix}"
            )

    before = sha256_file(path)

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True
    )

    try:

        connection.execute(
            "PRAGMA query_only = ON"
        )

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchall()

        objects = connection.execute("""
            SELECT type, name, sql
            FROM sqlite_master
            WHERE name NOT LIKE 'sqlite_%'
            ORDER BY type, name
        """).fetchall()

        tables = [
            name
            for kind, name, sql in objects
            if kind == "table"
        ]

        views = [
            name
            for kind, name, sql in objects
            if kind == "view"
        ]

        hr_views = [
            name
            for name in views
            if name.startswith("vw_hr_")
        ]

        schema = {
            f"{kind}:{name}": sql
            for kind, name, sql in objects
        }

        result = {
            "Path": str(path),

            "File_Size_Bytes":
                path.stat().st_size,

            "SHA256_Before": before,

            "Integrity_Check_Passed":
                integrity == [("ok",)],

            "Table_Count": len(tables),

            "View_Count": len(views),

            "HR_View_Count": len(hr_views),

            "HR_View_Names": hr_views,

            "Schema": schema
        }

    finally:

        connection.close()

    after = sha256_file(path)

    result["SHA256_After"] = after

    result["Database_Unchanged"] = (
        before == after
    )

    return result


# ============================================================
# 4. MAIN DIAGNOSTIC
# ============================================================

def main():

    print("=" * 75)
    print("HR EXISTING DATABASE DIAGNOSTIC")
    print("=" * 75)
    print(f"Run ID: {RUN_ID}")

    print("\nInspecting production database...")

    production = inspect_database(
        PRODUCTION
    )

    print("Inspecting existing HR development database...")

    development = inspect_database(
        HR_DEVELOPMENT
    )

    identical = (
        production["SHA256_Before"]
        == development["SHA256_Before"]
    )

    production_schema = production["Schema"]
    development_schema = development["Schema"]

    added_objects = sorted(
        set(development_schema)
        - set(production_schema)
    )

    missing_objects = sorted(
        set(production_schema)
        - set(development_schema)
    )

    changed_objects = sorted(
        key
        for key in (
            set(production_schema)
            & set(development_schema)
        )
        if production_schema[key]
        != development_schema[key]
    )

    if not development["Integrity_Check_Passed"]:

        classification = (
            "DATABASE_INTEGRITY_REVIEW_REQUIRED"
        )

    elif identical:

        classification = (
            "EXACT_PRODUCTION_DATABASE_COPY"
        )

    elif development["HR_View_Count"] == 25:

        classification = (
            "EXISTING_25_VIEW_HR_DEVELOPMENT"
        )

    elif development["HR_View_Count"] > 0:

        classification = (
            "EXISTING_HR_ANALYTICAL_DEVELOPMENT"
        )

    else:

        classification = (
            "NONIDENTICAL_DATABASE_WITHOUT_HR_VIEWS"
        )

    summary = {
        "Run_ID": RUN_ID,

        "Script": "41B1",

        "Script_Version": "1.0",

        "Production_SHA256":
            production["SHA256_Before"],

        "Existing_HR_Database_SHA256":
            development["SHA256_Before"],

        "Production_Tables":
            production["Table_Count"],

        "Production_Views":
            production["View_Count"],

        "Existing_HR_Database_Tables":
            development["Table_Count"],

        "Existing_HR_Database_Views":
            development["View_Count"],

        "Existing_HR_Analytical_Views":
            development["HR_View_Count"],

        "Existing_HR_View_Names":
            development["HR_View_Names"],

        "Exact_Production_Copy":
            identical,

        "Production_Integrity_Passed":
            production["Integrity_Check_Passed"],

        "HR_Development_Integrity_Passed":
            development["Integrity_Check_Passed"],

        "Added_Schema_Objects":
            added_objects,

        "Missing_Schema_Objects":
            missing_objects,

        "Changed_Schema_Objects":
            changed_objects,

        "Classification":
            classification,

        "Production_Database_Unchanged":
            production["Database_Unchanged"],

        "HR_Development_Database_Unchanged":
            development["Database_Unchanged"],

        "Database_Modifications": 0,

        "Databases_Deleted": 0,

        "Databases_Replaced": 0,

        "Employee_Records_Exported": 0,

        "Run_Archive": str(ARCHIVE)
    }

    output = (
        ARCHIVE
        / "hr_existing_database_diagnostic.json"
    )

    output.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8"
    )

    print()
    print("=" * 75)
    print("HR DATABASE DIAGNOSTIC COMPLETION")
    print("=" * 75)

    print(
        json.dumps(summary, indent=2)
    )

    print(f"\nReport saved: {output}")

    print("=" * 75)


if __name__ == "__main__":
    main()