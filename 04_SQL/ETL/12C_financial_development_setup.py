# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE: 4.7.2.3.2A
# PURPOSE: Protected Financial Development Database Setup
# VERSION: 3.0
# ============================================================

from pathlib import Path
from datetime import datetime
from contextlib import closing
from decimal import Decimal
import sqlite3
import hashlib
import shutil
import pandas as pd


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project"
    r"\Enterprise_Business_Health_Intelligence"
)

DATABASE_DIR = ROOT / "04_SQL" / "Database"

SOURCE_DATABASE = (
    DATABASE_DIR / "enterprise_business_health.db"
)

DEVELOPMENT_DIR = DATABASE_DIR / "Development"

DEVELOPMENT_DATABASE = (
    DEVELOPMENT_DIR
    / "enterprise_business_health_dev.db"
)

VALIDATION = ROOT / "04_SQL" / "Validation"

MANIFEST = (
    ROOT / "02_Data"
    / "Data_Quality_Reports"
    / "64_processed_dataset_manifest.csv"
)

DEVELOPMENT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

VALIDATION.mkdir(
    parents=True,
    exist_ok=True
)

EXPECTED_TABLES = 85
EXPECTED_BUSINESS_TABLES = 82
EXPECTED_RECORDS = 2270230
EXPECTED_COLUMNS = 922
EXPECTED_LEDGER_RECORDS = 815921
EXPECTED_FOREIGN_KEYS = 98

EXPECTED_LEDGER_TOTAL = Decimal(
    "731949908.31"
)

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

STAGING_DATABASE = (
    DEVELOPMENT_DIR
    / f"development_staging_{timestamp}.db"
)

controls = []
report = []
table_reconciliation = []

overall_passed = False
source_hash_before = None
source_hash_after = None
source_unchanged = False


# ============================================================
# 2. SUPPORT FUNCTIONS
# ============================================================

def log(message):

    print(message)
    report.append(str(message))


def check(name, expected, actual):

    passed = expected == actual

    controls.append({

        "Validation_Control": name,
        "Expected_Result": str(expected),
        "Actual_Result": str(actual),
        "Passed": passed

    })

    log(
        f"{name}: "
        f"{'PASS' if passed else 'FAIL'}"
    )

    if not passed:

        raise RuntimeError(
            f"{name} failed. "
            f"Expected: {expected}; "
            f"Actual: {actual}"
        )


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(chunk)

    return digest.hexdigest()


def quote_identifier(name):

    return '"' + name.replace('"', '""') + '"'


def check_sidecar_files(path):

    for suffix in (
        "-wal",
        "-shm",
        "-journal"
    ):

        sidecar = Path(str(path) + suffix)

        if sidecar.exists():

            raise RuntimeError(
                f"SQLite sidecar file detected: "
                f"{sidecar}. "
                "Close all database connections."
            )


# ============================================================
# 3. DATABASE INSPECTION FUNCTION
# ============================================================

def inspect_database(path):

    if not path.is_file():

        raise FileNotFoundError(path)

    uri = path.resolve().as_uri() + "?mode=ro"

    with closing(
        sqlite3.connect(
            uri,
            uri=True,
            timeout=60
        )
    ) as connection:

        connection.execute(
            "PRAGMA query_only = ON"
        )

        connection.execute("BEGIN")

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

        table_details = {}

        total_columns = 0
        total_foreign_keys = 0
        valid_primary_keys = 0

        for table in business_tables:

            safe_table = quote_identifier(table)

            record_count = connection.execute(
                f"SELECT COUNT(*) FROM {safe_table}"
            ).fetchone()[0]

            columns = connection.execute(
                f"PRAGMA table_info({safe_table})"
            ).fetchall()

            foreign_keys = connection.execute(
                f"PRAGMA foreign_key_list({safe_table})"
            ).fetchall()

            primary_keys = [

                column[1]

                for column in columns

                if column[5] > 0

            ]

            if len(primary_keys) == 1:

                key = quote_identifier(
                    primary_keys[0]
                )

                total, populated, distinct = (
                    connection.execute(f"""
                        SELECT
                            COUNT(*),
                            COUNT({key}),
                            COUNT(DISTINCT {key})
                        FROM {safe_table}
                    """).fetchone()
                )

                blank_keys = connection.execute(f"""
                    SELECT COUNT(*)
                    FROM {safe_table}
                    WHERE TRIM(
                        CAST({key} AS TEXT)
                    ) = ''
                """).fetchone()[0]

                if (
                    total == populated == distinct
                    and blank_keys == 0
                ):

                    valid_primary_keys += 1

            foreign_key_count = len({

                row[0] for row in foreign_keys

            })

            table_details[table] = {

                "Records": record_count,
                "Columns": len(columns),
                "Foreign_Keys": foreign_key_count

            }

            total_columns += len(columns)

            total_foreign_keys += foreign_key_count

        debit_total = Decimal("0")
        credit_total = Decimal("0")

        ledger_records = 0

        if "GLEntry" in tables:

            for debit, credit in connection.execute("""
                SELECT Debit, Credit
                FROM GLEntry
            """):

                debit_total += Decimal(str(debit))
                credit_total += Decimal(str(credit))

                ledger_records += 1

        financial_views = [

            row[0]

            for row in connection.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'view'
            """)

            if row[0].lower().startswith("vw_fin_")

        ]

        integrity_passed = (

            connection.execute(
                "PRAGMA integrity_check"
            ).fetchall() == [("ok",)]

        )

        foreign_key_violations = len(

            connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()

        )

        return {

            "Total_Tables": len(tables),

            "Business_Tables": len(
                business_tables
            ),

            "Business_Records": sum(

                item["Records"]

                for item in table_details.values()

            ),

            "Business_Columns": total_columns,

            "Valid_Primary_Keys":
                valid_primary_keys,

            "Foreign_Keys":
                total_foreign_keys,

            "Ledger_Records": ledger_records,

            "Debit_Total": debit_total,

            "Credit_Total": credit_total,

            "Financial_Views": len(
                financial_views
            ),

            "Integrity_Passed":
                integrity_passed,

            "Foreign_Key_Violations":
                foreign_key_violations,

            "Table_Details": table_details

        }


# ============================================================
# 4. DATABASE VALIDATION FUNCTION
# ============================================================

def validate_database(result, prefix):

    expectations = {

        "Total_Tables": EXPECTED_TABLES,

        "Business_Tables":
            EXPECTED_BUSINESS_TABLES,

        "Business_Records": EXPECTED_RECORDS,

        "Business_Columns": EXPECTED_COLUMNS,

        "Valid_Primary_Keys": 82,

        "Foreign_Keys": EXPECTED_FOREIGN_KEYS,

        "Ledger_Records":
            EXPECTED_LEDGER_RECORDS,

        "Debit_Total": EXPECTED_LEDGER_TOTAL,

        "Credit_Total": EXPECTED_LEDGER_TOTAL,

        "Financial_Views": 0,

        "Integrity_Passed": True,

        "Foreign_Key_Violations": 0

    }

    for field, expected in expectations.items():

        check(
            f"{prefix} - {field}",
            expected,
            result[field]
        )


# ============================================================
# 5. PROTECTED DEVELOPMENT SETUP
# ============================================================

try:

    log("=" * 70)
    log("FINANCIAL DEVELOPMENT DATABASE SETUP")
    log("VERSION 3.0")
    log("=" * 70)

    log(
        f"Assessment date: "
        f"{datetime.now():%Y-%m-%d %H:%M:%S}"
    )

    log(f"Source database: {SOURCE_DATABASE}")
    log(
        f"Development database: "
        f"{DEVELOPMENT_DATABASE}"
    )

    # --------------------------------------------------------
    # PHASE 1: PREIMPLEMENTATION CHECKS
    # --------------------------------------------------------

    log("\nPHASE 1: PREIMPLEMENTATION CHECKS")

    check(
        "Source database exists",
        True,
        SOURCE_DATABASE.is_file()
    )

    check(
        "Certified dataset manifest exists",
        True,
        MANIFEST.is_file()
    )

    check(
        "Source and development paths differ",
        True,
        SOURCE_DATABASE.resolve()
        != DEVELOPMENT_DATABASE.resolve()
    )

    check(
        "Development database already exists",
        False,
        DEVELOPMENT_DATABASE.exists()
    )

    check_sidecar_files(SOURCE_DATABASE)
    check_sidecar_files(DEVELOPMENT_DATABASE)

    source_hash_before = sha256_file(
        SOURCE_DATABASE
    )

    log(
        f"Original source SHA-256: "
        f"{source_hash_before}"
    )

    manifest = pd.read_csv(
        MANIFEST,
        dtype={"Table_Name": str}
    )

    check(
        "Certified manifest table count",
        82,
        len(manifest)
    )

    check(
        "Certified manifest unique tables",
        82,
        manifest["Table_Name"].nunique()
    )

    # --------------------------------------------------------
    # PHASE 2: CERTIFIED SOURCE VALIDATION
    # --------------------------------------------------------

    log("\nPHASE 2: SOURCE DATABASE VALIDATION")

    source_result = inspect_database(
        SOURCE_DATABASE
    )

    validate_database(
        source_result,
        "Source"
    )

    expected_tables = set(
        manifest["Table_Name"]
    )

    actual_tables = set(
        source_result["Table_Details"]
    )

    check(
        "Certified business table names match",
        True,
        expected_tables == actual_tables
    )

    for row in manifest.itertuples(index=False):

        actual = source_result[
            "Table_Details"
        ][row.Table_Name]

        passed = (

            int(row.Record_Count)
            == actual["Records"]

            and int(row.Column_Count)
            == actual["Columns"]

        )

        table_reconciliation.append({

            "Table_Name": row.Table_Name,

            "Expected_Records":
                int(row.Record_Count),

            "Source_Records":
                actual["Records"],

            "Expected_Columns":
                int(row.Column_Count),

            "Source_Columns":
                actual["Columns"],

            "Development_Records": None,

            "Development_Columns": None,

            "Source_Validation_Passed":
                passed,

            "Development_Validation_Passed":
                False

        })

    check(
        "All source tables match certified manifest",
        True,
        all(
            row["Source_Validation_Passed"]
            for row in table_reconciliation
        )
    )

    # --------------------------------------------------------
    # PHASE 3: CREATE ISOLATED DATABASE COPY
    # --------------------------------------------------------

    log("\nPHASE 3: CREATE DEVELOPMENT COPY")

    check_sidecar_files(SOURCE_DATABASE)

    shutil.copy2(
        SOURCE_DATABASE,
        STAGING_DATABASE
    )

    check(
        "Staging database checksum",
        source_hash_before,
        sha256_file(STAGING_DATABASE)
    )

    check(
        "Source unchanged during copying",
        source_hash_before,
        sha256_file(SOURCE_DATABASE)
    )

    # --------------------------------------------------------
    # PHASE 4: VALIDATE DEVELOPMENT DATABASE
    # --------------------------------------------------------

    log("\nPHASE 4: DEVELOPMENT VALIDATION")

    development_result = inspect_database(
        STAGING_DATABASE
    )

    validate_database(
        development_result,
        "Development"
    )

    check(
        "Source and development table details match",
        True,
        source_result["Table_Details"]
        == development_result["Table_Details"]
    )

    for row in table_reconciliation:

        actual = development_result[
            "Table_Details"
        ][row["Table_Name"]]

        row["Development_Records"] = (
            actual["Records"]
        )

        row["Development_Columns"] = (
            actual["Columns"]
        )

        row["Development_Validation_Passed"] = (

            row["Expected_Records"]
            == actual["Records"]

            and row["Expected_Columns"]
            == actual["Columns"]

        )

    check(
        "All development tables reconciled",
        True,
        all(
            row["Development_Validation_Passed"]
            for row in table_reconciliation
        )
    )

    check_sidecar_files(STAGING_DATABASE)
    check_sidecar_files(SOURCE_DATABASE)

    check(
        "Final staging checksum",
        source_hash_before,
        sha256_file(STAGING_DATABASE)
    )

    check(
        "Development destination remains unused",
        False,
        DEVELOPMENT_DATABASE.exists()
    )

    # Windows rename will fail if destination exists.

    STAGING_DATABASE.rename(
        DEVELOPMENT_DATABASE
    )

    check(
        "Development database created",
        True,
        DEVELOPMENT_DATABASE.is_file()
    )

    check(
        "Final development checksum",
        source_hash_before,
        sha256_file(DEVELOPMENT_DATABASE)
    )

    # --------------------------------------------------------
    # PHASE 5: VERIFY ORIGINAL DATABASE PROTECTION
    # --------------------------------------------------------

    log("\nPHASE 5: SOURCE DATABASE PROTECTION")

    source_hash_after = sha256_file(
        SOURCE_DATABASE
    )

    source_unchanged = (
        source_hash_before == source_hash_after
    )

    check(
        "Original source database unchanged",
        True,
        source_unchanged
    )

    overall_passed = True

    log("\nDEVELOPMENT DATABASE CHARACTERISTICS")

    for key, value in development_result.items():

        if key != "Table_Details":

            log(f"{key}: {value}")

    log(
        f"Development database size: "
        f"{DEVELOPMENT_DATABASE.stat().st_size / 1024**2:.2f} MB"
    )

except Exception as error:

    log("\nIMPLEMENTATION ERROR")
    log(str(error))

    log(
        "Development setup stopped. "
        "No automatic database replacement "
        "or deletion will be performed."
    )

finally:

    if (
        source_hash_before is not None
        and SOURCE_DATABASE.is_file()
    ):

        try:

            source_hash_after = sha256_file(
                SOURCE_DATABASE
            )

            source_unchanged = (

                source_hash_before
                == source_hash_after

            )

        except Exception as error:

            source_unchanged = False

            log(
                f"Final checksum error: {error}"
            )

    if not source_unchanged:

        overall_passed = False


# ============================================================
# 6. EXPORT VALIDATION REPORTS
# ============================================================

controls_df = pd.DataFrame(

    controls,

    columns=[

        "Validation_Control",
        "Expected_Result",
        "Actual_Result",
        "Passed"

    ]

)

controls_df.to_csv(

    VALIDATION
    / "89_financial_development_controls.csv",

    index=False

)

reconciliation_df = pd.DataFrame(

    table_reconciliation,

    columns=[

        "Table_Name",
        "Expected_Records",
        "Source_Records",
        "Expected_Columns",
        "Source_Columns",
        "Development_Records",
        "Development_Columns",
        "Source_Validation_Passed",
        "Development_Validation_Passed"

    ]

)

reconciliation_df.to_csv(

    VALIDATION
    / "90_development_table_reconciliation.csv",

    index=False

)

passed_controls = sum(

    bool(row["Passed"])

    for row in controls

)

failed_controls = (
    len(controls) - passed_controls
)

log("\n" + "=" * 70)
log("FINAL DEVELOPMENT SETUP ASSESSMENT")
log("=" * 70)

log(
    f"Validation controls assessed: "
    f"{len(controls)}"
)

log(
    f"Validation controls passed: "
    f"{passed_controls}"
)

log(
    f"Validation controls failed: "
    f"{failed_controls}"
)

log(
    f"Original database unchanged: "
    f"{source_unchanged}"
)

log(
    f"Source SHA-256 before: "
    f"{source_hash_before}"
)

log(
    f"Source SHA-256 after: "
    f"{source_hash_after}"
)

log(
    f"Development database available: "
    f"{DEVELOPMENT_DATABASE.is_file()}"
)

log(
    f"Development setup passed: "
    f"{overall_passed}"
)

log(
    f"Ready for financial view creation: "
    f"{overall_passed}"
)

log("Financial views created: 0")
log("Production database promotion performed: False")

summary_path = (

    VALIDATION
    / "91_financial_development_setup_summary.txt"

)

summary_path.write_text(

    "\n".join(report),

    encoding="utf-8"

)

print(f"\nSummary saved: {summary_path}")

if not overall_passed:

    raise SystemExit(1)

print("\nDEVELOPMENT SETUP COMPLETED SUCCESSFULLY")