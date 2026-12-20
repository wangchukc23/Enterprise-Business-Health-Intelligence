
# ===========================================================================
# ENTERPRISE BUSINESS HEALTH INTELLIGENCE
# SCRIPT 34A - MANUFACTURING CERTIFICATION PREFLIGHT
# ===========================================================================
# Purpose:
#   Establish the production baseline and extract manufacturing
#   calculation definitions for precision and aggregation certification.
#
# Database access: READ ONLY
# Source data modifications: NONE
# ===========================================================================

import csv
import json
import hashlib
import sqlite3
import traceback

from pathlib import Path
from datetime import datetime
from time import perf_counter

# ===========================================================================
# 1. CONFIGURATION
# ===========================================================================

SCRIPT_VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_DIR = ROOT / "04_SQL"
DATABASE_DIR = SQL_DIR / "Database"
DEVELOPMENT = DATABASE_DIR / "Development"
VALIDATION = SQL_DIR / "Validation"

PREVIOUS_RUN = "20261211_212409_543372"

PREVIOUS_CERTIFICATE = (
    VALIDATION
    / f"{PREVIOUS_RUN}_618_manufacturing_promotion_certificate.json"
)

PRODUCTION = (
    DATABASE_DIR / "enterprise_business_health.db"
)

DATABASES = {
    "Production": PRODUCTION,

    "Finance Development":
        DEVELOPMENT / "enterprise_business_health_dev.db",

    "Sales Development":
        DEVELOPMENT / "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DEVELOPMENT / "enterprise_business_health_procurement_dev.db",

    "Manufacturing Development":
        DEVELOPMENT / "enterprise_business_health_manufacturing_dev.db"
}

EXPECTED_PRODUCTION_HASH = (
    "DAEE3DECD67A864EF13D3F6343680FD1EF"
    "9B25E8B1C42D21FA3A47D2FB55E2A2"
)

EXPECTED_VIEWS = 72
EXPECTED_MANUFACTURING_VIEWS = 24
EXPECTED_MANUFACTURING_ROWS = 444252
EXPECTED_MANUFACTURING_COLUMNS = 273
EXPECTED_MANUFACTURING_CELLS = 5401444

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    DATABASE_DIR
    / "Backups"
    / "Manufacturing_Certification_Preflight_Runs"
    / RUN_ID
)

START = perf_counter()

CONTROLS = []
VIEW_INVENTORY = []
COLUMN_INVENTORY = []
NUMERIC_PROFILE = []
SOURCE_SCHEMA = []
SQL_DEFINITIONS = []

HASHES_BEFORE = {}
HASHES_AFTER = {}

METRICS = {
    "Historical_Evidence_Files_Verified": 0,
    "Enterprise_Views": 0,
    "Manufacturing_Views": 0,
    "Manufacturing_Rows": 0,
    "Manufacturing_Columns": 0,
    "Manufacturing_Cells": 0,
    "Numeric_Columns_Profiled": 0,
    "Source_Tables_Inspected": 0
}

# ===========================================================================
# 2. UTILITY FUNCTIONS
# ===========================================================================

def sha256(path):

    with path.open("rb") as handle:
        return hashlib.file_digest(
            handle, "sha256"
        ).hexdigest().upper()

def quote_identifier(name):

    return '"' + name.replace('"', '""') + '"'

def require(name, expected, actual):

    passed = expected == actual

    CONTROLS.append({
        "Control": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL"
    })

    if not passed:
        raise RuntimeError(
            f"{name}: expected {expected}; actual {actual}"
        )

def write_csv(filename, records):

    path = ARCHIVE / filename

    if not records:
        path.write_text("", encoding="utf-8")
        return path

    fields = list(dict.fromkeys(
        key
        for record in records
        for key in record
    ))

    with path.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(records)

    return path

def connect_read_only(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True
    )

    connection.execute("PRAGMA query_only = ON")

    return connection

def database_hashes():

    return {
        name: sha256(path)
        for name, path in DATABASES.items()
    }

def verify_no_sidecars():

    for name, path in DATABASES.items():

        for suffix in ("-wal", "-journal"):

            sidecar = Path(str(path) + suffix)

            require(
                f"{name}: no active {suffix} file",
                False,
                sidecar.exists()
            )

# ===========================================================================
# 3. VERIFY CERTIFICATION CONTINUITY
# ===========================================================================

def verify_previous_certificate():

    require(
        "Previous promotion certificate exists",
        True,
        PREVIOUS_CERTIFICATE.is_file()
    )

    certificate = json.loads(
        PREVIOUS_CERTIFICATE.read_text(
            encoding="utf-8-sig"
        )
    )

    requirements = {
        "Run_ID": PREVIOUS_RUN,
        "Script": "33D",
        "Technical_Validation_Passed": True,
        "Validation_Controls_Assessed": 2544,
        "Validation_Controls_Passed": 2544,
        "Validation_Controls_Failed": 0,
        "Critical_Exceptions": 0,
        "Production_Promoted": True,
        "Post_Promotion_Validation_Passed": True,
        "All_Development_Databases_Unchanged": True,
        "Source_Data_Modifications": 0,
        "New_Foreign_Keys_Created": 0,
        "Manufacturing_SQL_Views_Promoted": 24,
        "Ready_For_Script_34": True,
        "Production_Database_SHA256":
            EXPECTED_PRODUCTION_HASH
    }

    for field, expected in requirements.items():

        require(
            f"Previous certificate: {field}",
            expected,
            certificate.get(field)
        )

    report_hashes = certificate.get(
        "Validation_Report_SHA256", {}
    )

    require(
        "Previous report manifest available",
        True,
        bool(report_hashes)
    )

    for filename, expected_hash in report_hashes.items():

        report = VALIDATION / f"{PREVIOUS_RUN}_{filename}"

        require(
            f"Previous evidence exists: {filename}",
            True,
            report.is_file()
        )

        require(
            f"Previous evidence hash: {filename}",
            expected_hash.upper(),
            sha256(report)
        )

        METRICS["Historical_Evidence_Files_Verified"] += 1

    certified_hashes = certificate.get(
        "Database_SHA256_After", {}
    )

    for name in DATABASES:

        require(
            f"Certified database continuity: {name}",
            certified_hashes.get(name),
            HASHES_BEFORE[name]
        )

    return certificate

# ===========================================================================
# 4. INSPECT MANUFACTURING VIEWS
# ===========================================================================

def inspect_manufacturing_views(connection):

    all_views = connection.execute("""
        SELECT name, sql
        FROM sqlite_schema
        WHERE type = 'view'
        ORDER BY name
    """).fetchall()

    manufacturing_views = [
        (name, sql)
        for name, sql in all_views
        if name.startswith("vw_mfg_")
    ]

    METRICS["Enterprise_Views"] = len(all_views)
    METRICS["Manufacturing_Views"] = len(
        manufacturing_views
    )

    require(
        "Enterprise analytical views",
        EXPECTED_VIEWS,
        len(all_views)
    )

    require(
        "Manufacturing analytical views",
        EXPECTED_MANUFACTURING_VIEWS,
        len(manufacturing_views)
    )

    for index, (name, sql) in enumerate(
        manufacturing_views, start=1
    ):

        identifier = quote_identifier(name)

        row_count = connection.execute(
            f"SELECT COUNT(*) FROM {identifier}"
        ).fetchone()[0]

        columns = connection.execute(
            f"PRAGMA table_info({identifier})"
        ).fetchall()

        column_count = len(columns)
        cell_count = row_count * column_count

        METRICS["Manufacturing_Rows"] += row_count
        METRICS["Manufacturing_Columns"] += column_count
        METRICS["Manufacturing_Cells"] += cell_count

        VIEW_INVENTORY.append({
            "View_Name": name,
            "Rows": row_count,
            "Columns": column_count,
            "Cells": cell_count,
            "SQL_SHA256": hashlib.sha256(
                sql.encode("utf-8")
            ).hexdigest().upper()
        })

        SQL_DEFINITIONS.append(
            f"-- VIEW: {name}\n{sql.rstrip(';')};\n"
        )

        print(
            f"  [{index}/24] {name}: "
            f"{row_count:,} rows, "
            f"{column_count} columns"
        )

        for column in columns:

            cid, column_name, declared_type, notnull, default, pk = column

            COLUMN_INVENTORY.append({
                "View_Name": name,
                "Column_Position": cid,
                "Column_Name": column_name,
                "Declared_Type": declared_type,
                "Not_Null": notnull,
                "Default_Value": default,
                "Primary_Key": pk
            })

    require(
        "Manufacturing analytical rows",
        EXPECTED_MANUFACTURING_ROWS,
        METRICS["Manufacturing_Rows"]
    )

    require(
        "Manufacturing analytical columns",
        EXPECTED_MANUFACTURING_COLUMNS,
        METRICS["Manufacturing_Columns"]
    )

    require(
        "Manufacturing analytical cells",
        EXPECTED_MANUFACTURING_CELLS,
        METRICS["Manufacturing_Cells"]
    )

# ===========================================================================
# 5. PROFILE NUMERIC COLUMNS
# ===========================================================================

def profile_numeric_columns(connection):

    for index, view in enumerate(
        VIEW_INVENTORY, start=1
    ):

        name = view["View_Name"]
        identifier = quote_identifier(name)

        print(f"  [{index}/24] Profiling {name}")

        columns = [
            record["Column_Name"]
            for record in COLUMN_INVENTORY
            if record["View_Name"] == name
        ]

        for column in columns:

            field = quote_identifier(column)

            query = f"""
                SELECT
                    COUNT(*),

                    COUNT({field}),

                    SUM(
                        CASE WHEN typeof({field})
                            IN ('integer', 'real')
                        THEN 1 ELSE 0 END
                    ),

                    SUM(
                        CASE WHEN typeof({field}) = 'text'
                        THEN 1 ELSE 0 END
                    ),

                    MIN(
                        CASE WHEN typeof({field})
                            IN ('integer', 'real')
                        THEN {field} END
                    ),

                    MAX(
                        CASE WHEN typeof({field})
                            IN ('integer', 'real')
                        THEN {field} END
                    ),

                    TOTAL(
                        CASE WHEN typeof({field})
                            IN ('integer', 'real')
                        THEN {field} END
                    ),

                    SUM(
                        CASE WHEN typeof({field})
                            IN ('integer', 'real')
                            AND {field} < 0
                        THEN 1 ELSE 0 END
                    ),

                    SUM(
                        CASE WHEN typeof({field})
                            IN ('integer', 'real')
                            AND {field} = 0
                        THEN 1 ELSE 0 END
                    )

                FROM {identifier}
            """

            result = connection.execute(
                query
            ).fetchone()

            (
                rows,
                non_null,
                numeric,
                text_values,
                minimum,
                maximum,
                total,
                negative,
                zero
            ) = result

            numeric = numeric or 0

            if numeric == 0:
                continue

            NUMERIC_PROFILE.append({
                "View_Name": name,
                "Column_Name": column,
                "Rows": rows,
                "Non_Null_Values": non_null,
                "Null_Values": rows - non_null,
                "Numeric_Values": numeric,
                "Text_Values": text_values or 0,
                "Other_Non_Numeric_Values":
                    non_null - numeric - (text_values or 0),
                "Minimum": minimum,
                "Maximum": maximum,
                "Diagnostic_SQL_Total": total,
                "Negative_Values": negative or 0,
                "Zero_Values": zero or 0,
                "Certification_Status": "NOT_CERTIFIED"
            })

            METRICS["Numeric_Columns_Profiled"] += 1

    require(
        "Numeric profiles generated",
        True,
        bool(NUMERIC_PROFILE)
    )

# ===========================================================================
# 6. EXTRACT SOURCE TABLE SCHEMA
# ===========================================================================

def inspect_source_schema(connection):

    tables = connection.execute("""
        SELECT name, sql
        FROM sqlite_schema
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        ORDER BY name
    """).fetchall()

    require(
        "Enterprise source and audit tables",
        85,
        len(tables)
    )

    for name, sql in tables:

        identifier = quote_identifier(name)

        columns = connection.execute(
            f"PRAGMA table_info({identifier})"
        ).fetchall()

        METRICS["Source_Tables_Inspected"] += 1

        for column in columns:

            cid, column_name, declared_type, notnull, default, pk = column

            SOURCE_SCHEMA.append({
                "Table_Name": name,
                "Column_Position": cid,
                "Column_Name": column_name,
                "Declared_Type": declared_type,
                "Not_Null": notnull,
                "Default_Value": default,
                "Primary_Key": pk
            })

        SQL_DEFINITIONS.append(
            f"-- SOURCE TABLE: {name}\n"
            f"{(sql or '').rstrip(';')};\n"
        )

# ===========================================================================
# 7. GENERATE AUDIT REPORTS
# ===========================================================================

def publish_reports(error):

    failed = sum(
        record["Status"] == "FAIL"
        for record in CONTROLS
    )

    databases_unchanged = (
        len(HASHES_BEFORE) == len(DATABASES)
        and HASHES_BEFORE == HASHES_AFTER
    )

    technical_pass = (
        error is None
        and failed == 0
        and databases_unchanged
    )

    files = [
        write_csv(
            "619_manufacturing_view_inventory.csv",
            VIEW_INVENTORY
        ),

        write_csv(
            "620_manufacturing_column_inventory.csv",
            COLUMN_INVENTORY
        ),

        write_csv(
            "621_manufacturing_numeric_profile.csv",
            NUMERIC_PROFILE
        ),

        write_csv(
            "622_manufacturing_source_schema.csv",
            SOURCE_SCHEMA
        ),

        write_csv(
            "624_manufacturing_preflight_controls.csv",
            CONTROLS
        )
    ]

    sql_path = (
        ARCHIVE / "623_manufacturing_sql_definitions.sql"
    )

    sql_path.write_text(
        "\n\n".join(SQL_DEFINITIONS),
        encoding="utf-8"
    )

    files.append(sql_path)

    summary = {
        "Run_ID": RUN_ID,
        "Script": "34A",
        "Script_Version": SCRIPT_VERSION,
        "Previous_Promotion_Run_ID": PREVIOUS_RUN,
        "Database_Access": "READ ONLY",

        **METRICS,

        "Validation_Controls_Assessed": len(CONTROLS),
        "Validation_Controls_Passed": len(CONTROLS) - failed,
        "Validation_Controls_Failed": failed,

        "Database_SHA256_Before": HASHES_BEFORE,
        "Database_SHA256_After": HASHES_AFTER,

        "All_Databases_Unchanged": databases_unchanged,
        "Source_Data_Modifications": 0,
        "Business_KPIs_Certified": 0,

        "Monetary_Precision_Certified": False,
        "Aggregation_Certified": False,
        "Currency_Confirmed": False,
        "Business_Approval_Completed": False,

        "Preflight_Validation_Passed": technical_pass,
        "Ready_For_Script_34B": technical_pass,
        "Ready_For_Script_35": False,

        "Execution_Error": error,
        "Execution_Time_Seconds":
            round(perf_counter() - START, 2),

        "Run_Archive": str(ARCHIVE),

        "Report_SHA256": {
            path.name: sha256(path)
            for path in files
        }
    }

    summary_path = (
        ARCHIVE / "625_manufacturing_preflight_summary.json"
    )

    summary_path.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8"
    )

    files.append(summary_path)

    if technical_pass:

        for path in files:

            destination = (
                VALIDATION / f"{RUN_ID}_{path.name}"
            )

            with destination.open("xb") as handle:
                handle.write(path.read_bytes())

            if sha256(destination) != sha256(path):
                raise RuntimeError(
                    f"Report publication mismatch: {destination}"
                )

    print("\n" + "=" * 75)
    print("MANUFACTURING CERTIFICATION PREFLIGHT")
    print("=" * 75)

    for key, value in summary.items():

        if isinstance(value, dict):
            continue

        print(f"{key}: {value}")

    print("=" * 75)

    if technical_pass:

        print("\nSCRIPT 34A COMPLETED SUCCESSFULLY.")
        print("Ready for Script 34B.")

    else:

        print("\nSCRIPT 34A FAILED.")
        print("Do not proceed to Script 34B.")

    return technical_pass

# ===========================================================================
# 8. MAIN EXECUTION
# ===========================================================================

def main():

    global HASHES_BEFORE
    global HASHES_AFTER

    ARCHIVE.mkdir(parents=True, exist_ok=False)
    VALIDATION.mkdir(parents=True, exist_ok=True)

    error = None

    print("=" * 75)
    print("ENTERPRISE BUSINESS HEALTH INTELLIGENCE")
    print("SCRIPT 34A - MANUFACTURING CERTIFICATION PREFLIGHT")
    print("=" * 75)
    print(f"Run ID: {RUN_ID}")
    print(f"Production: {PRODUCTION}")
    print("Database access: READ ONLY")
    print(f"Archive: {ARCHIVE}")

    try:

        print("\n[1/7] Verifying database integrity")

        for name, path in DATABASES.items():

            require(
                f"Database exists: {name}",
                True,
                path.is_file()
            )

        verify_no_sidecars()

        HASHES_BEFORE = database_hashes()

        require(
            "Production SHA256",
            EXPECTED_PRODUCTION_HASH,
            HASHES_BEFORE["Production"]
        )

        print("\n[2/7] Verifying promotion certificate")

        verify_previous_certificate()

        print("\n[3/7] Inspecting manufacturing views")

        connection = connect_read_only(PRODUCTION)

        try:

            connection.execute("BEGIN")

            require(
                "SQLite integrity check",
                [("ok",)],
                connection.execute(
                    "PRAGMA integrity_check"
                ).fetchall()
            )

            inspect_manufacturing_views(connection)

            print("\n[4/7] Profiling numeric columns")

            profile_numeric_columns(connection)

            print("\n[5/7] Extracting source schemas")

            inspect_source_schema(connection)

            connection.rollback()

        finally:

            connection.close()

        print("\n[6/7] Verifying database preservation")

        verify_no_sidecars()

        HASHES_AFTER = database_hashes()

        for name in DATABASES:

            require(
                f"Database unchanged: {name}",
                HASHES_BEFORE[name],
                HASHES_AFTER[name]
            )

    except Exception as exc:

        error = f"{type(exc).__name__}: {exc}"

        traceback.print_exc()

        try:
            HASHES_AFTER = database_hashes()
        except Exception:
            pass

    print("\n[7/7] Generating preflight reports")

    passed = publish_reports(error)

    if not passed:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
    