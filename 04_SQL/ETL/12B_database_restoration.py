# ============================================================
# PROJECT: Enterprise Business Health Intelligence
# STAGE: 4.7.2.3.3 - Database Restoration and Revalidation
# PURPOSE: Safely restore the verified enterprise database
# ============================================================

from pathlib import Path
from datetime import datetime
from contextlib import closing
from decimal import Decimal
import sqlite3
import shutil
import hashlib
import os


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project"
    r"\Enterprise_Business_Health_Intelligence"
)

DATABASE_DIR = ROOT / "04_SQL" / "Database"
BACKUPS = DATABASE_DIR / "Backups"
VALIDATION = ROOT / "04_SQL" / "Validation"

DATABASE = (
    DATABASE_DIR / "enterprise_business_health.db"
)

RECOVERY_SOURCE = (
    BACKUPS
    / "before_financial_views_20261209_190317_708806.db"
)

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

PRESERVED_DATABASE = (
    BACKUPS
    / f"empty_database_preserved_{timestamp}.db"
)

TEMP_DATABASE = (
    DATABASE_DIR
    / f"recovery_staging_{timestamp}.db"
)

EXPECTED_TABLES = 85
EXPECTED_BUSINESS_TABLES = 82
EXPECTED_RECORDS = 2270230
EXPECTED_LEDGER_RECORDS = 815921
EXPECTED_LEDGER_TOTAL = Decimal("731949908.31")

BACKUPS.mkdir(parents=True, exist_ok=True)
VALIDATION.mkdir(parents=True, exist_ok=True)

restoration_completed = False
report = []

print("=" * 70)
print("ENTERPRISE DATABASE RESTORATION")
print("=" * 70)


# ============================================================
# 2. SUPPORT FUNCTIONS
# ============================================================

def log(message):

    print(message)
    report.append(str(message))


def require(condition, message):

    if not condition:
        raise RuntimeError(message)


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(chunk)

    return digest.hexdigest()


def inspect_database(path):

    require(
        path.is_file(),
        f"Database not found: {path}"
    )

    uri = path.resolve().as_uri() + "?mode=ro"

    with closing(
        sqlite3.connect(
            uri,
            uri=True,
            timeout=30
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

        table_counts = {}

        for table in business_tables:

            safe_name = (
                '"' + table.replace('"', '""') + '"'
            )

            table_counts[table] = (
                connection.execute(
                    f"SELECT COUNT(*) FROM {safe_name}"
                ).fetchone()[0]
            )

        integrity = (
            connection.execute(
                "PRAGMA integrity_check"
            ).fetchall() == [("ok",)]
        )

        foreign_key_violations = len(
            connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()
        )

        debit_total = Decimal("0")
        credit_total = Decimal("0")

        if "GLEntry" in tables:

            for debit, credit in connection.execute("""
                SELECT Debit, Credit
                FROM GLEntry
            """):

                debit_total += Decimal(str(debit))
                credit_total += Decimal(str(credit))

        financial_views = [

            row[0]

            for row in connection.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'view'
            """)

            if row[0].lower().startswith("vw_fin_")

        ]

        return {

            "Total_Tables": len(tables),

            "Business_Tables": len(business_tables),

            "Business_Records": sum(
                table_counts.values()
            ),

            "Ledger_Records": table_counts.get(
                "GLEntry", 0
            ),

            "Debit_Total": debit_total,

            "Credit_Total": credit_total,

            "Integrity_Passed": integrity,

            "Foreign_Key_Violations":
                foreign_key_violations,

            "Financial_Views": len(financial_views),

            "Table_Counts": table_counts

        }


def validate_database(result):

    checks = {

        "Total table count":
            result["Total_Tables"]
            == EXPECTED_TABLES,

        "Business table count":
            result["Business_Tables"]
            == EXPECTED_BUSINESS_TABLES,

        "Business record count":
            result["Business_Records"]
            == EXPECTED_RECORDS,

        "General ledger record count":
            result["Ledger_Records"]
            == EXPECTED_LEDGER_RECORDS,

        "Exact debit total":
            result["Debit_Total"]
            == EXPECTED_LEDGER_TOTAL,

        "Exact credit total":
            result["Credit_Total"]
            == EXPECTED_LEDGER_TOTAL,

        "General ledger balanced":
            result["Debit_Total"]
            == result["Credit_Total"],

        "Database integrity":
            result["Integrity_Passed"],

        "Foreign-key integrity":
            result["Foreign_Key_Violations"] == 0,

        "No existing financial views":
            result["Financial_Views"] == 0

    }

    for name, passed in checks.items():

        log(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    require(
        all(checks.values()),
        "Database validation failed."
    )

    return checks


def check_sidecar_files(path):

    for suffix in ("-wal", "-shm", "-journal"):

        sidecar = Path(str(path) + suffix)

        require(
            not sidecar.exists(),
            f"SQLite sidecar file detected: {sidecar}. "
            "Close all database connections before recovery."
        )


# ============================================================
# 3. PROTECTED DATABASE RESTORATION
# ============================================================

try:

    log("\nPHASE 1: VERIFY RECOVERY SOURCE")

    require(
        RECOVERY_SOURCE.is_file(),
        "Verified recovery backup not found."
    )

    require(
        DATABASE.is_file(),
        "Current enterprise database not found."
    )

    check_sidecar_files(RECOVERY_SOURCE)
    check_sidecar_files(DATABASE)

    source_hash_before = sha256_file(
        RECOVERY_SOURCE
    )

    source_result = inspect_database(
        RECOVERY_SOURCE
    )

    validate_database(source_result)

    log(f"Recovery source: {RECOVERY_SOURCE}")

    log(
        f"Recovery source size: "
        f"{RECOVERY_SOURCE.stat().st_size / 1024**2:.2f} MB"
    )


    # ========================================================
    # 4. VERIFY AND PRESERVE CURRENT DATABASE
    # ========================================================

    log("\nPHASE 2: PRESERVE CURRENT DATABASE")

    current_result = inspect_database(DATABASE)

    require(
        current_result["Total_Tables"] == 0,
        "Current database is no longer empty. "
        "Automatic replacement stopped."
    )

    current_hash = sha256_file(DATABASE)

    shutil.copy2(
        DATABASE,
        PRESERVED_DATABASE
    )

    require(
        sha256_file(PRESERVED_DATABASE)
        == current_hash,
        "Preservation copy verification failed."
    )

    log(
        f"Current database preserved: "
        f"{PRESERVED_DATABASE}"
    )


    # ========================================================
    # 5. CREATE AND VALIDATE STAGING DATABASE
    # ========================================================

    log("\nPHASE 3: PREPARE RECOVERY DATABASE")

    shutil.copy2(
        RECOVERY_SOURCE,
        TEMP_DATABASE
    )

    require(
        sha256_file(TEMP_DATABASE)
        == source_hash_before,
        "Recovery staging checksum mismatch."
    )

    staging_result = inspect_database(
        TEMP_DATABASE
    )

    validate_database(staging_result)

    require(
        staging_result["Table_Counts"]
        == source_result["Table_Counts"],
        "Staging table reconciliation failed."
    )

    log("Recovery staging database verified.")


    # ========================================================
    # 6. RESTORE ORIGINAL DATABASE LOCATION
    # ========================================================

    log("\nPHASE 4: RESTORE ENTERPRISE DATABASE")

    check_sidecar_files(DATABASE)
    check_sidecar_files(TEMP_DATABASE)
    check_sidecar_files(RECOVERY_SOURCE)

    require(
        sha256_file(DATABASE) == current_hash,
        "Current database changed during recovery."
    )

    require(
        sha256_file(RECOVERY_SOURCE)
        == source_hash_before,
        "Recovery source changed during recovery."
    )

    os.replace(
        TEMP_DATABASE,
        DATABASE
    )

    log("Database replacement completed.")


    # ========================================================
    # 7. FINAL DATABASE REVALIDATION
    # ========================================================

    log("\nPHASE 5: FINAL DATABASE REVALIDATION")

    restored_result = inspect_database(
        DATABASE
    )

    validate_database(restored_result)

    require(
        restored_result["Table_Counts"]
        == source_result["Table_Counts"],
        "Restored table counts do not match backup."
    )

    require(
        sha256_file(DATABASE)
        == source_hash_before,
        "Restored database checksum mismatch."
    )

    require(
        sha256_file(RECOVERY_SOURCE)
        == source_hash_before,
        "Original recovery backup was modified."
    )

    restoration_completed = True

    log("\nRESTORED DATABASE CHARACTERISTICS")

    for key, value in restored_result.items():

        if key != "Table_Counts":

            log(f"{key}: {value}")

    log(
        f"Restored database size: "
        f"{DATABASE.stat().st_size / 1024**2:.2f} MB"
    )

    log("\nOriginal recovery backup preserved: True")
    log("Previous empty database preserved: True")
    log("Restored database checksum verified: True")
    log("All business table counts reconciled: True")


except Exception as error:

    log("\nRESTORATION ERROR")
    log(str(error))

    log(
        "Recovery stopped. Inspect the report before "
        "attempting another restoration."
    )


# ============================================================
# 8. EXPORT FINAL RESTORATION REPORT
# ============================================================

log("\n" + "=" * 65)
log("FINAL RESTORATION ASSESSMENT")
log("=" * 65)

log(
    f"Database restoration completed: "
    f"{restoration_completed}"
)

log(
    f"Ready for further reconciliation: "
    f"{restoration_completed}"
)

log("Financial views created: False")

summary_path = (
    VALIDATION
    / "88_database_restoration_summary.txt"
)

summary_path.write_text(
    "\n".join(report),
    encoding="utf-8"
)

print(f"\nSummary saved: {summary_path}")

if not restoration_completed:

    raise SystemExit(1)

print("\nDATABASE RESTORATION COMPLETED SUCCESSFULLY")
