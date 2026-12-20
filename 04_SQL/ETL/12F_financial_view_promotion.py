"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
============================================================
Stage 4.7.2.3.2D
Controlled Production Database Promotion

Script: 12F_financial_view_promotion.py
Version: 1.0

Purpose:
    Promote the independently validated financial development
    database into the main enterprise database.

Safeguards:
    - Stage 12D and 12E certification verification
    - Certified database checksum verification
    - SQLite sidecar protection
    - Verified production backup
    - Separate promotion staging database
    - Explicit user confirmation
    - Controlled atomic file replacement
    - Post-promotion integrity validation
    - Conditional automatic rollback
    - Persistent execution logging

Certification scope:
    Technical database promotion only.

Financial reporting approval is not granted by this script.
============================================================
"""

import csv
import hashlib
import os
import re
import shutil
import sqlite3
import traceback

from datetime import datetime
from decimal import Decimal, getcontext
from pathlib import Path


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

getcontext().prec = 100

ROOT = Path(
    r"D:\Academic\Project"
    r"\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"

DATABASE_DIR = SQL_ROOT / "Database"

VALIDATION = SQL_ROOT / "Validation"

BACKUP_DIR = DATABASE_DIR / "Backups"

DEVELOPMENT_DIR = DATABASE_DIR / "Development"

PRODUCTION_DATABASE = (
    DATABASE_DIR
    / "enterprise_business_health.db"
)

DEVELOPMENT_DATABASE = (
    DEVELOPMENT_DIR
    / "enterprise_business_health_dev.db"
)

MANIFEST = (
    ROOT
    / "02_Data"
    / "Data_Quality_Reports"
    / "64_processed_dataset_manifest.csv"
)

DEVELOPMENT_SUMMARY = (
    VALIDATION
    / "97_financial_view_development_summary.txt"
)

INDEPENDENT_SUMMARY = (
    VALIDATION
    / "110_financial_view_validation_summary.txt"
)

INDEPENDENT_VIEW_REPORT = (
    VALIDATION
    / "99_financial_view_record_validation.csv"
)

INDEPENDENT_CONTROL_REPORT = (
    VALIDATION
    / "108_financial_view_validation_controls.csv"
)

PRESERVATION_REPORT = (
    VALIDATION
    / "107_business_data_preservation.csv"
)

EXPECTED_ORIGINAL_HASH = (
    "09830195C350F6175CFA194C5E91B9578"
    "72328D514D6FFCD9781BD9DC02BC988"
)

EXPECTED_BUSINESS_TABLES = 82
EXPECTED_TOTAL_TABLES = 85
EXPECTED_BUSINESS_RECORDS = 2270230
EXPECTED_BUSINESS_COLUMNS = 922

EXPECTED_PRIMARY_KEYS = 82
EXPECTED_FOREIGN_KEYS = 98

EXPECTED_LEDGER_RECORDS = 815921

EXPECTED_LEDGER_DEBIT = Decimal(
    "731949908.31"
)

EXPECTED_LEDGER_CREDIT = Decimal(
    "731949908.31"
)

EXPECTED_DEVELOPMENT_CONTROLS = 53
EXPECTED_INDEPENDENT_CONTROLS = 104

EXPECTED_VIEWS = [
    "vw_fin_account_mapping",
    "vw_fin_journal_classification",
    "vw_fin_general_ledger",
    "vw_fin_account_activity",
    "vw_fin_monthly_trial_balance",
    "vw_fin_monthly_income_statement",
    "vw_fin_annual_income_statement",
    "vw_fin_cost_centre_expenses"
]

EXPECTED_VIEW_COUNTS = {
    "vw_fin_account_mapping": 104,
    "vw_fin_journal_classification": 851,
    "vw_fin_general_ledger": 815921,
    "vw_fin_account_activity": 2247,
    "vw_fin_monthly_trial_balance": 38,
    "vw_fin_monthly_income_statement": 38,
    "vw_fin_annual_income_statement": 4,
    "vw_fin_cost_centre_expenses": 396
}

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

BACKUP_DATABASE = (
    BACKUP_DIR
    / f"before_financial_promotion_{RUN_ID}.db"
)

STAGING_DATABASE = (
    DATABASE_DIR
    / f"financial_promotion_staging_{RUN_ID}.db"
)

ROLLBACK_STAGING = (
    DATABASE_DIR
    / f"financial_rollback_staging_{RUN_ID}.db"
)

FAILED_PROMOTION_DATABASE = (
    BACKUP_DIR
    / f"failed_financial_promotion_{RUN_ID}.db"
)

LOCK_PATH = (
    DATABASE_DIR
    / ".financial_promotion.lock"
)

CONTROLS_PATH = (
    VALIDATION
    / "112_financial_promotion_controls.csv"
)

VIEWS_PATH = (
    VALIDATION
    / "113_financial_promotion_view_inventory.csv"
)

RECONCILIATION_PATH = (
    VALIDATION
    / "114_financial_promotion_data_reconciliation.csv"
)

EXCEPTIONS_PATH = (
    VALIDATION
    / "115_financial_promotion_exceptions.csv"
)

SUMMARY_PATH = (
    VALIDATION
    / "116_financial_promotion_summary.txt"
)

LOG_PATH = (
    VALIDATION
    / "117_financial_promotion_execution.log"
)

VALIDATION.mkdir(
    parents=True,
    exist_ok=True
)

BACKUP_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# 2. EXECUTION STATE
# ============================================================

controls = []
exceptions = []
view_inventory = []
reconciliation = []

phase = "Initialisation"

lock_acquired = False

production_hash_before = None
production_hash_after = None

development_hash_before = None
development_hash_after = None

certified_development_hash = None

backup_hash = None
staging_hash = None

backup_verified = False
staging_verified = False

replacement_performed = False

rollback_attempted = False
rollback_completed = False

promotion_completed = False

user_cancelled = False

original_profile = None
development_profile = None
staging_profile = None
production_profile = None

manifest_lookup = {}

validated_view_counts = {}

promotion_status = "NOT STARTED"


# ============================================================
# 3. SUPPORT FUNCTIONS
# ============================================================

def log(message):

    line = (
        f"[{datetime.now():%Y-%m-%d %H:%M:%S}] "
        f"{message}"
    )

    print(
        line,
        flush=True
    )

    with LOG_PATH.open(
        "a",
        encoding="utf-8"
    ) as file:

        file.write(line + "\n")

        file.flush()

        os.fsync(
            file.fileno()
        )


def issue(priority, message):

    exceptions.append({
        "Run_ID": RUN_ID,
        "Phase": phase,
        "Priority": priority,
        "Issue": str(message)
    })

    log(
        f"{priority.upper()}: {message}"
    )


def check(name, expected, actual, fatal=True):

    passed = expected == actual

    controls.append({
        "Run_ID": RUN_ID,
        "Phase": phase,
        "Validation_Control": name,
        "Expected_Result": str(expected),
        "Actual_Result": str(actual),
        "Passed": passed
    })

    if passed:

        log(
            f"PASS: {name}"
        )

    else:

        message = (
            f"{name}: expected {expected}; "
            f"received {actual}"
        )

        issue(
            "Critical",
            message
        )

        if fatal:

            raise RuntimeError(
                message
            )

    return passed


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        while True:

            block = file.read(
                8 * 1024 * 1024
            )

            if not block:

                break

            digest.update(block)

    return digest.hexdigest().upper()


def qi(identifier):

    return (
        '"'
        + str(identifier).replace('"', '""')
        + '"'
    )


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(
            csv.DictReader(file)
        )


def parse_bool(value):

    return (
        str(value).strip().lower()
        == "true"
    )


def summary_value(text, label):

    pattern = (
        r"^"
        + re.escape(label)
        + r":\s*(.*?)\s*$"
    )

    matches = re.findall(
        pattern,
        text,
        flags=re.MULTILINE
    )

    if not matches:

        raise RuntimeError(
            f"Required certification field missing: {label}"
        )

    unique_values = set(
        matches
    )

    if len(unique_values) != 1:

        raise RuntimeError(
            f"Conflicting certification values: {label}"
        )

    return matches[-1]


def sidecars(path):

    return [
        str(Path(str(path) + suffix))
        for suffix in (
            "-journal",
            "-wal",
            "-shm"
        )
        if Path(
            str(path) + suffix
        ).exists()
    ]


def require_no_sidecars(path, label):

    check(
        f"{label}: SQLite sidecars absent",
        [],
        sidecars(path)
    )


def acquire_lock():

    global lock_acquired

    descriptor = os.open(
        LOCK_PATH,
        os.O_CREAT
        | os.O_EXCL
        | os.O_WRONLY
    )

    lock_acquired = True

    try:

        content = (
            f"Run ID: {RUN_ID}\n"
            f"Process ID: {os.getpid()}\n"
            f"Started: {datetime.now()}\n"
        )

        os.write(
            descriptor,
            content.encode("utf-8")
        )

        os.fsync(
            descriptor
        )

    finally:

        os.close(
            descriptor
        )

    log(
        "Promotion execution lock acquired."
    )


def release_lock():

    global lock_acquired

    if lock_acquired:

        if LOCK_PATH.exists():

            LOCK_PATH.unlink()

        lock_acquired = False

        log(
            "Promotion execution lock released."
        )


def copy_verified(source, destination, expected_hash):

    if destination.exists():

        raise FileExistsError(
            f"Destination already exists: {destination}"
        )

    log(
        f"Copying database: {destination.name}"
    )

    source_hash = sha256_file(
        source
    )

    if source_hash != expected_hash:

        raise RuntimeError(
            f"Source checksum mismatch: {source}"
        )

    with source.open("rb") as source_file:

        with destination.open("xb") as target_file:

            shutil.copyfileobj(
                source_file,
                target_file,
                length=8 * 1024 * 1024
            )

            target_file.flush()

            os.fsync(
                target_file.fileno()
            )

    destination_hash = sha256_file(
        destination
    )

    if destination_hash != expected_hash:

        raise RuntimeError(
            f"Copied database checksum mismatch: {destination}"
        )

    if sha256_file(source) != expected_hash:

        raise RuntimeError(
            f"Source changed during copying: {source}"
        )

    return destination_hash


def connect_read_only(path):

    connection = sqlite3.connect(
        path.resolve().as_uri()
        + "?mode=ro",
        uri=True,
        timeout=120
    )

    connection.execute(
        "PRAGMA query_only = ON"
    )

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    connection.execute(
        "PRAGMA busy_timeout = 120000"
    )

    connection.execute(
        "PRAGMA temp_store = FILE"
    )

    connection.execute(
        "PRAGMA cache_size = -32768"
    )

    return connection


def scalar(connection, query):

    row = connection.execute(
        query
    ).fetchone()

    return row[0] if row else None


# ============================================================
# 4. DATABASE PROFILING
# ============================================================

def inspect_database(path, label):

    log(
        f"Inspecting database: {label}"
    )

    require_no_sidecars(
        path,
        label
    )

    connection = connect_read_only(
        path
    )

    try:

        connection.execute("BEGIN")

        integrity = [
            row[0]
            for row in connection.execute(
                "PRAGMA integrity_check"
            )
        ]

        foreign_key_violations = sum(
            1
            for _ in connection.execute(
                "PRAGMA foreign_key_check"
            )
        )

        tables = {
            row[0]
            for row in connection.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                  AND name NOT LIKE 'sqlite_%'
            """)
        }

        views = {
            row[0]: row[1]
            for row in connection.execute("""
                SELECT name, sql
                FROM sqlite_master
                WHERE type = 'view'
                ORDER BY name
            """)
        }

        schema = [
            tuple(row)
            for row in connection.execute("""
                SELECT type, name, tbl_name, sql
                FROM sqlite_master
                WHERE type IN (
                    'table',
                    'index',
                    'trigger'
                )
                ORDER BY type, name
            """)
        ]

        table_details = {}

        business_records = 0
        business_columns = 0

        primary_keys = 0
        foreign_keys = 0

        for table in sorted(
            manifest_lookup
        ):

            if table not in tables:

                raise RuntimeError(
                    f"{label}: missing business table {table}"
                )

            record_count = scalar(
                connection,
                f"SELECT COUNT(*) FROM {qi(table)}"
            )

            table_info = list(
                connection.execute(
                    f"PRAGMA table_info({qi(table)})"
                )
            )

            primary_key_columns = [
                row[1]
                for row in table_info
                if row[5] > 0
            ]

            fk_rows = list(
                connection.execute(
                    f"PRAGMA foreign_key_list({qi(table)})"
                )
            )

            fk_count = len({
                row[0]
                for row in fk_rows
            })

            column_count = len(
                table_info
            )

            business_records += record_count

            business_columns += column_count

            primary_keys += int(
                bool(primary_key_columns)
            )

            foreign_keys += fk_count

            table_details[table] = {
                "Records": record_count,
                "Columns": column_count,
                "Primary_Key_Columns":
                    primary_key_columns,
                "Foreign_Keys": fk_count
            }

        ledger_records = 0

        debit_total = Decimal("0")

        credit_total = Decimal("0")

        for debit, credit in connection.execute("""
            SELECT Debit, Credit
            FROM GLEntry
        """):

            debit_value = Decimal(
                str(debit)
            )

            credit_value = Decimal(
                str(credit)
            )

            if (
                not debit_value.is_finite()
                or not credit_value.is_finite()
            ):

                raise ValueError(
                    "Non-finite general ledger amount."
                )

            debit_total += debit_value

            credit_total += credit_value

            ledger_records += 1

        profile = {
            "Label": label,
            "Integrity": integrity,
            "Foreign_Key_Violations":
                foreign_key_violations,
            "Tables": tables,
            "Views": views,
            "Schema": schema,
            "Table_Details": table_details,
            "Business_Table_Count":
                len(table_details),
            "Total_Table_Count":
                len(tables),
            "Business_Records":
                business_records,
            "Business_Columns":
                business_columns,
            "Primary_Keys":
                primary_keys,
            "Foreign_Keys":
                foreign_keys,
            "Ledger_Records":
                ledger_records,
            "Ledger_Debit":
                debit_total,
            "Ledger_Credit":
                credit_total,
            "Data_Changes":
                connection.total_changes
        }

        log(
            f"{label}: "
            f"{business_records:,} business records; "
            f"{len(views)} views."
        )

        return profile

    finally:

        connection.rollback()

        connection.close()


# ============================================================
# 5. DATABASE PROFILE VALIDATION
# ============================================================

def validate_profile(
    profile,
    label,
    expected_views
):

    check(
        f"{label}: database integrity",
        ["ok"],
        profile["Integrity"]
    )

    check(
        f"{label}: foreign-key violations",
        0,
        profile["Foreign_Key_Violations"]
    )

    check(
        f"{label}: total tables",
        EXPECTED_TOTAL_TABLES,
        profile["Total_Table_Count"]
    )

    check(
        f"{label}: business tables",
        EXPECTED_BUSINESS_TABLES,
        profile["Business_Table_Count"]
    )

    check(
        f"{label}: business records",
        EXPECTED_BUSINESS_RECORDS,
        profile["Business_Records"]
    )

    check(
        f"{label}: business columns",
        EXPECTED_BUSINESS_COLUMNS,
        profile["Business_Columns"]
    )

    check(
        f"{label}: primary keys",
        EXPECTED_PRIMARY_KEYS,
        profile["Primary_Keys"]
    )

    check(
        f"{label}: foreign keys",
        EXPECTED_FOREIGN_KEYS,
        profile["Foreign_Keys"]
    )

    check(
        f"{label}: general ledger records",
        EXPECTED_LEDGER_RECORDS,
        profile["Ledger_Records"]
    )

    check(
        f"{label}: exact debit total",
        EXPECTED_LEDGER_DEBIT,
        profile["Ledger_Debit"]
    )

    check(
        f"{label}: exact credit total",
        EXPECTED_LEDGER_CREDIT,
        profile["Ledger_Credit"]
    )

    check(
        f"{label}: ledger balance",
        Decimal("0"),
        (
            profile["Ledger_Debit"]
            - profile["Ledger_Credit"]
        )
    )

    check(
        f"{label}: expected view inventory",
        sorted(expected_views),
        sorted(profile["Views"])
    )

    check(
        f"{label}: database changes during inspection",
        0,
        profile["Data_Changes"]
    )

    manifest_mismatches = []

    for table, expected in manifest_lookup.items():

        actual = profile["Table_Details"].get(
            table
        )

        if actual is None:

            manifest_mismatches.append(
                table
            )

            continue

        if (
            actual["Records"]
            != int(expected["Record_Count"])
            or actual["Columns"]
            != int(expected["Column_Count"])
            or actual["Primary_Key_Columns"]
            != [expected["Primary_Key"]]
        ):

            manifest_mismatches.append(
                table
            )

    check(
        f"{label}: manifest reconciliation mismatches",
        [],
        manifest_mismatches
    )


def compare_profiles(
    first,
    second,
    label,
    compare_views=False
):

    fields = [
        "Tables",
        "Schema",
        "Table_Details",
        "Business_Records",
        "Business_Columns",
        "Primary_Keys",
        "Foreign_Keys",
        "Ledger_Records",
        "Ledger_Debit",
        "Ledger_Credit"
    ]

    if compare_views:

        fields.append(
            "Views"
        )

    for field in fields:

        check(
            f"{label}: {field} preserved",
            True,
            first[field] == second[field]
        )


# ============================================================
# 6. REPORT EXPORT
# ============================================================

def write_csv(path, records, default_columns):

    fields = list(
        default_columns
    )

    for record in records:

        for field in record:

            if field not in fields:

                fields.append(field)

    temporary_path = path.with_suffix(
        path.suffix + ".tmp"
    )

    with temporary_path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields
        )

        writer.writeheader()

        writer.writerows(
            records
        )

        file.flush()

        os.fsync(
            file.fileno()
        )

    os.replace(
        temporary_path,
        path
    )


# ============================================================
# 7. CONTROLLED ROLLBACK
# ============================================================

def rollback_production():

    global rollback_attempted
    global rollback_completed
    global phase

    rollback_attempted = True

    phase = "Automatic rollback"

    log(
        "Beginning controlled rollback."
    )

    if not backup_verified:

        raise RuntimeError(
            "Rollback blocked: backup not certified."
        )

    if not BACKUP_DATABASE.is_file():

        raise FileNotFoundError(
            "Certified production backup unavailable."
        )

    if sha256_file(
        BACKUP_DATABASE
    ) != EXPECTED_ORIGINAL_HASH:

        raise RuntimeError(
            "Rollback blocked: backup checksum mismatch."
        )

    if sidecars(
        PRODUCTION_DATABASE
    ):

        raise RuntimeError(
            "Rollback blocked: production SQLite sidecars "
            "detected. Close database applications and "
            "perform supervised recovery."
        )

    if PRODUCTION_DATABASE.exists():

        current_hash = sha256_file(
            PRODUCTION_DATABASE
        )

        if current_hash != certified_development_hash:

            raise RuntimeError(
                "Rollback blocked: production database "
                "changed after replacement. Manual "
                "recovery is required to avoid overwriting "
                "unexpected data."
            )

        copy_verified(
            PRODUCTION_DATABASE,
            FAILED_PROMOTION_DATABASE,
            current_hash
        )

    copy_verified(
        BACKUP_DATABASE,
        ROLLBACK_STAGING,
        EXPECTED_ORIGINAL_HASH
    )

    if sidecars(
        PRODUCTION_DATABASE
    ):

        raise RuntimeError(
            "Production sidecar appeared during rollback."
        )

    if PRODUCTION_DATABASE.exists():

        if sha256_file(
            PRODUCTION_DATABASE
        ) != certified_development_hash:

            raise RuntimeError(
                "Production changed before rollback."
            )

    os.replace(
        ROLLBACK_STAGING,
        PRODUCTION_DATABASE
    )

    restored_hash = sha256_file(
        PRODUCTION_DATABASE
    )

    check(
        "Rollback restored certified original checksum",
        EXPECTED_ORIGINAL_HASH,
        restored_hash
    )

    restored_profile = inspect_database(
        PRODUCTION_DATABASE,
        "Restored production"
    )

    validate_profile(
        restored_profile,
        "Restored production",
        []
    )

    rollback_completed = True

    log(
        "Controlled rollback completed successfully."
    )


# ============================================================
# 8. MAIN PROMOTION EXECUTION
# ============================================================

try:

    log("=" * 70)

    log(
        "CONTROLLED FINANCIAL DATABASE PROMOTION"
    )

    log(
        f"Run ID: {RUN_ID}"
    )

    log("=" * 70)


    # ========================================================
    # 9. EXECUTION LOCK AND REQUIRED FILES
    # ========================================================

    phase = "Execution lock and prerequisites"

    acquire_lock()

    SUMMARY_PATH.write_text(
        f"Run ID: {RUN_ID}\n"
        "Promotion status: IN PROGRESS - NOT CERTIFIED\n"
        f"Execution log: {LOG_PATH}\n"
        f"Planned backup: {BACKUP_DATABASE}\n"
        f"Planned staging: {STAGING_DATABASE}\n",
        encoding="utf-8"
    )

    for path in [
        PRODUCTION_DATABASE,
        DEVELOPMENT_DATABASE,
        MANIFEST,
        DEVELOPMENT_SUMMARY,
        INDEPENDENT_SUMMARY,
        INDEPENDENT_VIEW_REPORT,
        INDEPENDENT_CONTROL_REPORT,
        PRESERVATION_REPORT
    ]:

        check(
            f"Required file: {path.name}",
            True,
            path.is_file()
        )

    check(
        "Production and development are separate files",
        False,
        PRODUCTION_DATABASE.samefile(
            DEVELOPMENT_DATABASE
        )
    )

    require_no_sidecars(
        PRODUCTION_DATABASE,
        "Production"
    )

    require_no_sidecars(
        DEVELOPMENT_DATABASE,
        "Development"
    )


    # ========================================================
    # 10. STAGE 12D CERTIFICATION
    # ========================================================

    phase = "Stage 12D certification verification"

    development_text = (
        DEVELOPMENT_SUMMARY.read_text(
            encoding="utf-8-sig"
        )
    )

    development_requirements = {
        "Validation controls assessed":
            str(EXPECTED_DEVELOPMENT_CONTROLS),

        "Validation controls passed":
            str(EXPECTED_DEVELOPMENT_CONTROLS),

        "Validation controls failed":
            "0",

        "Critical exceptions":
            "0",

        "Financial views committed":
            "8",

        "Development transaction committed":
            "True",

        "Original database unchanged":
            "True",

        "Financial view development passed":
            "True",

        "Production database promotion performed":
            "False"
    }

    for field, expected in development_requirements.items():

        check(
            f"Stage 12D: {field}",
            expected,
            summary_value(
                development_text,
                field
            )
        )


    # ========================================================
    # 11. STAGE 12E CERTIFICATION
    # ========================================================

    phase = "Stage 12E certification verification"

    independent_text = (
        INDEPENDENT_SUMMARY.read_text(
            encoding="utf-8-sig"
        )
    )

    independent_requirements = {
        "Validation controls assessed":
            str(EXPECTED_INDEPENDENT_CONTROLS),

        "Validation controls passed":
            str(EXPECTED_INDEPENDENT_CONTROLS),

        "Validation controls failed":
            "0",

        "Critical exceptions":
            "0",

        "Financial views independently validated":
            "8",

        "Account-period groups assessed":
            "2247",

        "Monthly reporting groups assessed":
            "38",

        "Annual reporting groups assessed":
            "4",

        "Cost centre reporting groups assessed":
            "396",

        "Original database unchanged":
            "True",

        "Development database unchanged":
            "True",

        "Validation execution completed":
            "True",

        "Independent financial validation passed":
            "True",

        "Eligible for controlled promotion review":
            "True",

        "Production database promotion performed":
            "False"
    }

    for field, expected in independent_requirements.items():

        check(
            f"Stage 12E: {field}",
            expected,
            summary_value(
                independent_text,
                field
            )
        )

    certified_source_before = summary_value(
        independent_text,
        "Original checksum before"
    ).upper()

    certified_source_after = summary_value(
        independent_text,
        "Original checksum after"
    ).upper()

    certified_dev_before = summary_value(
        independent_text,
        "Development checksum before"
    ).upper()

    certified_dev_after = summary_value(
        independent_text,
        "Development checksum after"
    ).upper()

    check(
        "Certified original checksum before validation",
        EXPECTED_ORIGINAL_HASH,
        certified_source_before
    )

    check(
        "Certified original checksum after validation",
        EXPECTED_ORIGINAL_HASH,
        certified_source_after
    )

    check(
        "Development certification checksum consistency",
        certified_dev_before,
        certified_dev_after
    )

    check(
        "Development checksum format valid",
        True,
        bool(
            re.fullmatch(
                r"[A-F0-9]{64}",
                certified_dev_after
            )
        )
    )

    certified_development_hash = (
        certified_dev_after
    )


    # ========================================================
    # 12. INDEPENDENT CONTROL REPORT VERIFICATION
    # ========================================================

    phase = "Independent control report verification"

    independent_controls = read_csv(
        INDEPENDENT_CONTROL_REPORT
    )

    check(
        "Independent control report record count",
        EXPECTED_INDEPENDENT_CONTROLS,
        len(independent_controls)
    )

    check(
        "Independent control report passed controls",
        EXPECTED_INDEPENDENT_CONTROLS,
        sum(
            parse_bool(row["Passed"])
            for row in independent_controls
        )
    )

    check(
        "Independent control report failed controls",
        0,
        sum(
            not parse_bool(row["Passed"])
            for row in independent_controls
        )
    )


    # ========================================================
    # 13. INDEPENDENT VIEW REPORT VERIFICATION
    # ========================================================

    phase = "Independent view report verification"

    independent_views = read_csv(
        INDEPENDENT_VIEW_REPORT
    )

    check(
        "Independent view report record count",
        8,
        len(independent_views)
    )

    check(
        "Independent view report inventory",
        sorted(EXPECTED_VIEWS),
        sorted(
            row["View_Name"]
            for row in independent_views
        )
    )

    for row in independent_views:

        view_name = row["View_Name"]

        expected_count = EXPECTED_VIEW_COUNTS[
            view_name
        ]

        actual_count = int(
            row["Actual_Record_Count"]
        )

        check(
            f"{view_name}: certified record count",
            expected_count,
            actual_count
        )

        check(
            f"{view_name}: independent validation passed",
            True,
            parse_bool(
                row["Validation_Passed"]
            )
        )

        check(
            f"{view_name}: certified mismatches",
            0,
            int(row["Mismatch_Count"])
        )

        check(
            f"{view_name}: certified count difference",
            0,
            int(row["Record_Count_Difference"])
        )

        validated_view_counts[
            view_name
        ] = actual_count


    # ========================================================
    # 14. BUSINESS DATA PRESERVATION CERTIFICATION
    # ========================================================

    phase = "Business preservation certification"

    manifest_rows = read_csv(
        MANIFEST
    )

    manifest_lookup = {
        row["Table_Name"]: row
        for row in manifest_rows
    }

    check(
        "Manifest records",
        EXPECTED_BUSINESS_TABLES,
        len(manifest_rows)
    )

    check(
        "Manifest unique business tables",
        EXPECTED_BUSINESS_TABLES,
        len(manifest_lookup)
    )

    preservation_rows = read_csv(
        PRESERVATION_REPORT
    )

    check(
        "Certified preservation report table count",
        EXPECTED_TOTAL_TABLES,
        len(preservation_rows)
    )

    check(
        "Certified unique preserved tables",
        EXPECTED_TOTAL_TABLES,
        len({
            row["Table_Name"]
            for row in preservation_rows
        })
    )

    check(
        "Certified table preservation controls",
        EXPECTED_TOTAL_TABLES,
        sum(
            parse_bool(
                row["Validation_Passed"]
            )
            for row in preservation_rows
        )
    )

    check(
        "Certified business row mismatches",
        0,
        sum(
            int(row["Row_Mismatches"])
            for row in preservation_rows
        )
    )

    business_preservation = [
        row
        for row in preservation_rows
        if parse_bool(
            row["Business_Table"]
        )
    ]

    check(
        "Certified business table preservation count",
        EXPECTED_BUSINESS_TABLES,
        len(business_preservation)
    )

    check(
        "Certified business table inventory",
        sorted(manifest_lookup),
        sorted(
            row["Table_Name"]
            for row in business_preservation
        )
    )

    check(
        "Certified original business records",
        EXPECTED_BUSINESS_RECORDS,
        sum(
            int(row["Original_Records"])
            for row in business_preservation
        )
    )

    check(
        "Certified development business records",
        EXPECTED_BUSINESS_RECORDS,
        sum(
            int(row["Development_Records"])
            for row in business_preservation
        )
    )


    # ========================================================
    # 15. CURRENT DATABASE CHECKSUM VERIFICATION
    # ========================================================

    phase = "Current database checksum verification"

    production_hash_before = sha256_file(
        PRODUCTION_DATABASE
    )

    development_hash_before = sha256_file(
        DEVELOPMENT_DATABASE
    )

    check(
        "Current production checksum",
        EXPECTED_ORIGINAL_HASH,
        production_hash_before
    )

    check(
        "Current development checksum",
        certified_development_hash,
        development_hash_before
    )

    check(
        "Development database differs from original",
        True,
        (
            development_hash_before
            != production_hash_before
        )
    )


    # ========================================================
    # 16. AVAILABLE DISK SPACE
    # ========================================================

    phase = "Disk capacity verification"

    original_size = (
        PRODUCTION_DATABASE.stat().st_size
    )

    development_size = (
        DEVELOPMENT_DATABASE.stat().st_size
    )

    required_space = (
        2 * original_size
        + 2 * development_size
        + 256 * 1024 * 1024
    )

    available_space = shutil.disk_usage(
        DATABASE_DIR
    ).free

    log(
        f"Available disk space: "
        f"{available_space / 1024**3:.2f} GB"
    )

    log(
        f"Required safety allowance: "
        f"{required_space / 1024**3:.2f} GB"
    )

    check(
        "Sufficient disk space for promotion and rollback",
        True,
        available_space >= required_space
    )


    # ========================================================
    # 17. ORIGINAL DATABASE ASSESSMENT
    # ========================================================

    phase = "Original production database assessment"

    original_profile = inspect_database(
        PRODUCTION_DATABASE,
        "Original production"
    )

    validate_profile(
        original_profile,
        "Original production",
        []
    )


    # ========================================================
    # 18. DEVELOPMENT DATABASE ASSESSMENT
    # ========================================================

    phase = "Development database assessment"

    development_profile = inspect_database(
        DEVELOPMENT_DATABASE,
        "Validated development"
    )

    validate_profile(
        development_profile,
        "Validated development",
        EXPECTED_VIEWS
    )

    compare_profiles(
        original_profile,
        development_profile,
        "Original-to-development reconciliation",
        compare_views=False
    )

    check(
        "Development checksum after inspection",
        certified_development_hash,
        sha256_file(
            DEVELOPMENT_DATABASE
        )
    )

    check(
        "Original checksum after inspection",
        EXPECTED_ORIGINAL_HASH,
        sha256_file(
            PRODUCTION_DATABASE
        )
    )


    # ========================================================
    # 19. CREATE VERIFIED PRODUCTION BACKUP
    # ========================================================

    phase = "Certified production backup"

    require_no_sidecars(
        PRODUCTION_DATABASE,
        "Production before backup"
    )

    backup_hash = copy_verified(
        PRODUCTION_DATABASE,
        BACKUP_DATABASE,
        EXPECTED_ORIGINAL_HASH
    )

    check(
        "Production backup checksum",
        EXPECTED_ORIGINAL_HASH,
        backup_hash
    )

    backup_profile = inspect_database(
        BACKUP_DATABASE,
        "Certified backup"
    )

    validate_profile(
        backup_profile,
        "Certified backup",
        []
    )

    compare_profiles(
        original_profile,
        backup_profile,
        "Original-to-backup reconciliation",
        compare_views=True
    )

    check(
        "Backup checksum after inspection",
        EXPECTED_ORIGINAL_HASH,
        sha256_file(
            BACKUP_DATABASE
        )
    )

    backup_verified = True

    log(
        f"Certified production backup saved: "
        f"{BACKUP_DATABASE}"
    )


    # ========================================================
    # 20. CREATE PROMOTION STAGING DATABASE
    # ========================================================

    phase = "Promotion staging preparation"

    require_no_sidecars(
        DEVELOPMENT_DATABASE,
        "Development before staging"
    )

    staging_hash = copy_verified(
        DEVELOPMENT_DATABASE,
        STAGING_DATABASE,
        certified_development_hash
    )

    check(
        "Promotion staging checksum",
        certified_development_hash,
        staging_hash
    )

    staging_profile = inspect_database(
        STAGING_DATABASE,
        "Promotion staging"
    )

    validate_profile(
        staging_profile,
        "Promotion staging",
        EXPECTED_VIEWS
    )

    compare_profiles(
        development_profile,
        staging_profile,
        "Development-to-staging reconciliation",
        compare_views=True
    )

    check(
        "Staging checksum after inspection",
        certified_development_hash,
        sha256_file(
            STAGING_DATABASE
        )
    )

    staging_verified = True


    # ========================================================
    # 21. USER AUTHORISATION
    # ========================================================

    phase = "Explicit promotion authorisation"

    print(
        "\n" + "=" * 70
    )

    print(
        "PRODUCTION DATABASE PROMOTION READY"
    )

    print("=" * 70)

    print(
        f"Production database:\n"
        f"{PRODUCTION_DATABASE}"
    )

    print(
        f"\nVerified backup:\n"
        f"{BACKUP_DATABASE}"
    )

    print(
        f"\nValidated staging database:\n"
        f"{STAGING_DATABASE}"
    )

    print(
        "\nBusiness tables: 82"
    )

    print(
        "Business records: 2,270,230"
    )

    print(
        "Financial views: 8"
    )

    print(
        "Independent validation controls: 104/104"
    )

    print(
        "\nThe original production database file will "
        "now be replaced by the validated staging copy."
    )

    print(
        "The original database is preserved in the "
        "verified backup."
    )

    print(
        "\nConfirm that DB Browser for SQLite and all "
        "other database applications are closed."
    )

    confirmation = input(
        "\nType PROMOTE to authorise replacement: "
    ).strip()

    if confirmation != "PROMOTE":

        user_cancelled = True

        promotion_status = (
            "CANCELLED BY USER"
        )

        log(
            "Promotion cancelled. Production database "
            "has not been replaced."
        )

    else:

        check(
            "Explicit user authorisation",
            "PROMOTE",
            confirmation
        )


        # ====================================================
        # 22. FINAL PRE-REPLACEMENT SAFETY CHECKS
        # ====================================================

        phase = "Final pre-replacement checks"

        check(
            "Verified backup available",
            True,
            backup_verified
        )

        check(
            "Verified staging available",
            True,
            staging_verified
        )

        for path, label in [
            (
                PRODUCTION_DATABASE,
                "Production"
            ),
            (
                DEVELOPMENT_DATABASE,
                "Development"
            ),
            (
                BACKUP_DATABASE,
                "Backup"
            ),
            (
                STAGING_DATABASE,
                "Staging"
            )
        ]:

            require_no_sidecars(
                path,
                label
            )

        check(
            "Final original production checksum",
            EXPECTED_ORIGINAL_HASH,
            sha256_file(
                PRODUCTION_DATABASE
            )
        )

        check(
            "Final development checksum",
            certified_development_hash,
            sha256_file(
                DEVELOPMENT_DATABASE
            )
        )

        check(
            "Final backup checksum",
            EXPECTED_ORIGINAL_HASH,
            sha256_file(
                BACKUP_DATABASE
            )
        )

        check(
            "Final staging checksum",
            certified_development_hash,
            sha256_file(
                STAGING_DATABASE
            )
        )


        # ====================================================
        # 23. CONTROLLED PRODUCTION REPLACEMENT
        # ====================================================

        phase = "Controlled production replacement"

        log(
            "Beginning atomic production file replacement."
        )

        log(
            f"Recovery backup: {BACKUP_DATABASE}"
        )

        log(
            f"Expected promoted checksum: "
            f"{certified_development_hash}"
        )

        os.replace(
            STAGING_DATABASE,
            PRODUCTION_DATABASE
        )

        replacement_performed = True

        log(
            "Production database file replaced."
        )


        # ====================================================
        # 24. POST-PROMOTION DATABASE VERIFICATION
        # ====================================================

        phase = "Post-promotion database verification"

        production_hash_after = sha256_file(
            PRODUCTION_DATABASE
        )

        check(
            "Promoted production checksum",
            certified_development_hash,
            production_hash_after
        )

        production_profile = inspect_database(
            PRODUCTION_DATABASE,
            "Promoted production"
        )

        validate_profile(
            production_profile,
            "Promoted production",
            EXPECTED_VIEWS
        )

        compare_profiles(
            original_profile,
            production_profile,
            "Original-to-promoted reconciliation",
            compare_views=False
        )

        compare_profiles(
            development_profile,
            production_profile,
            "Development-to-promoted reconciliation",
            compare_views=True
        )


        # ====================================================
        # 25. FINANCIAL VIEW INVENTORY
        # ====================================================

        phase = "Promoted financial view verification"

        for view_name in EXPECTED_VIEWS:

            original_definition = (
                development_profile["Views"][
                    view_name
                ]
            )

            promoted_definition = (
                production_profile["Views"][
                    view_name
                ]
            )

            definition_preserved = (
                original_definition
                == promoted_definition
            )

            check(
                f"{view_name}: SQL definition preserved",
                True,
                definition_preserved
            )

            view_inventory.append({
                "Run_ID": RUN_ID,

                "View_Name":
                    view_name,

                "Independently_Validated_Record_Count":
                    validated_view_counts[view_name],

                "Present_In_Production":
                    True,

                "SQL_Definition_Preserved":
                    definition_preserved,

                "Certified_Database_Checksum_Matched":
                    (
                        production_hash_after
                        == certified_development_hash
                    ),

                "Record_Count_Validation_Basis":
                    "Stage 12E and exact database checksum",

                "Technical_Promotion_Passed":
                    definition_preserved,

                "Financial_Reporting_Approved":
                    False
            })


        # ====================================================
        # 26. TABLE RECONCILIATION REPORT
        # ====================================================

        phase = "Final business table reconciliation"

        for table in sorted(
            manifest_lookup
        ):

            original = (
                original_profile["Table_Details"][
                    table
                ]
            )

            development = (
                development_profile["Table_Details"][
                    table
                ]
            )

            promoted = (
                production_profile["Table_Details"][
                    table
                ]
            )

            passed = (
                original
                == development
                == promoted
            )

            reconciliation.append({
                "Run_ID": RUN_ID,

                "Table_Name":
                    table,

                "Expected_Records":
                    int(
                        manifest_lookup[table][
                            "Record_Count"
                        ]
                    ),

                "Original_Records":
                    original["Records"],

                "Development_Records":
                    development["Records"],

                "Promoted_Records":
                    promoted["Records"],

                "Record_Count_Difference":
                    (
                        promoted["Records"]
                        - original["Records"]
                    ),

                "Original_Columns":
                    original["Columns"],

                "Promoted_Columns":
                    promoted["Columns"],

                "Primary_Key_Preserved":
                    (
                        original["Primary_Key_Columns"]
                        == promoted["Primary_Key_Columns"]
                    ),

                "Foreign_Key_Count_Preserved":
                    (
                        original["Foreign_Keys"]
                        == promoted["Foreign_Keys"]
                    ),

                "Independent_Cell_Preservation_Basis":
                    "Stage 12E certified database",

                "Validation_Passed":
                    passed
            })

        check(
            "Promoted business table reconciliation count",
            EXPECTED_BUSINESS_TABLES,
            len(reconciliation)
        )

        check(
            "Promoted business tables passing reconciliation",
            EXPECTED_BUSINESS_TABLES,
            sum(
                row["Validation_Passed"]
                for row in reconciliation
            )
        )

        check(
            "Promoted business record differences",
            0,
            sum(
                abs(
                    row["Record_Count_Difference"]
                )
                for row in reconciliation
            )
        )


        # ====================================================
        # 27. FINAL DATABASE PROTECTION CONTROLS
        # ====================================================

        phase = "Final database protection"

        require_no_sidecars(
            PRODUCTION_DATABASE,
            "Promoted production"
        )

        require_no_sidecars(
            DEVELOPMENT_DATABASE,
            "Preserved development"
        )

        require_no_sidecars(
            BACKUP_DATABASE,
            "Preserved original backup"
        )

        production_hash_after = sha256_file(
            PRODUCTION_DATABASE
        )

        development_hash_after = sha256_file(
            DEVELOPMENT_DATABASE
        )

        check(
            "Final promoted production checksum",
            certified_development_hash,
            production_hash_after
        )

        check(
            "Development database unchanged",
            development_hash_before,
            development_hash_after
        )

        check(
            "Original production backup preserved",
            EXPECTED_ORIGINAL_HASH,
            sha256_file(
                BACKUP_DATABASE
            )
        )

        check(
            "Promotion staging consumed by replacement",
            False,
            STAGING_DATABASE.exists()
        )

        check(
            "All financial views promoted",
            8,
            len(view_inventory)
        )


        # ====================================================
        # 28. BUSINESS REVIEW LIMITATIONS
        # ====================================================

        phase = "Business review limitations"

        issue(
            "Review",
            "Financial reporting currency remains unconfirmed."
        )

        issue(
            "Review",
            "Financial account categories and management "
            "expense classifications remain provisional."
        )

        issue(
            "Review",
            "Budget and BudgetLine reconciliation remains "
            "unresolved."
        )

        issue(
            "Review",
            "Observed fiscal periods do not independently "
            "establish complete fiscal years."
        )

        issue(
            "Review",
            "Calculated profit before tax remains subject "
            "to accounting definition approval."
        )

        issue(
            "Review",
            "Monthly trial balance represents monthly "
            "ledger movements, not cumulative closing balances."
        )

        issue(
            "Review",
            "JournalEntry.TotalAmount accounting definition "
            "remains subject to reconciliation."
        )

        promotion_completed = True

        promotion_status = (
            "PASSED - CONTROLLED TECHNICAL PROMOTION"
        )

        log(
            "Controlled financial database promotion passed."
        )


# ============================================================
# 29. ERROR HANDLING AND CONDITIONAL ROLLBACK
# ============================================================

except BaseException as error:

    promotion_completed = False

    promotion_status = (
        "FAILED - PROMOTION NOT CERTIFIED"
    )

    issue(
        "Critical",
        f"{type(error).__name__}: {error}"
    )

    log(
        traceback.format_exc()
    )

    # Detect a replacement that may have completed just
    # before an interruption updated the execution flag.

    if (
        not replacement_performed
        and backup_verified
        and staging_verified
        and certified_development_hash
        and PRODUCTION_DATABASE.exists()
        and not STAGING_DATABASE.exists()
    ):

        try:

            if sha256_file(
                PRODUCTION_DATABASE
            ) == certified_development_hash:

                replacement_performed = True

        except Exception as detection_error:

            issue(
                "Critical",
                "Replacement state could not be verified: "
                f"{detection_error}"
            )

    if replacement_performed:

        try:

            rollback_production()

            promotion_status = (
                "FAILED - ORIGINAL DATABASE RESTORED"
            )

        except BaseException as rollback_error:

            rollback_completed = False

            promotion_status = (
                "FAILED - MANUAL RECOVERY REQUIRED"
            )

            issue(
                "Critical",
                f"Rollback failure: {rollback_error}"
            )

            log(
                traceback.format_exc()
            )

    else:

        log(
            "No confirmed production replacement. "
            "Automatic rollback not initiated."
        )


# ============================================================
# 30. FINAL FILE STATE VERIFICATION
# ============================================================

finally:

    phase = "Final file state verification"

    try:

        if PRODUCTION_DATABASE.is_file():

            production_hash_after = sha256_file(
                PRODUCTION_DATABASE
            )

        if DEVELOPMENT_DATABASE.is_file():

            development_hash_after = sha256_file(
                DEVELOPMENT_DATABASE
            )

        if promotion_completed:

            check(
                "Final certified promoted database state",
                certified_development_hash,
                production_hash_after
            )

        elif rollback_completed:

            check(
                "Final restored original database state",
                EXPECTED_ORIGINAL_HASH,
                production_hash_after
            )

        elif (
            production_hash_before is not None
            and not replacement_performed
        ):

            check(
                "Original production unchanged",
                production_hash_before,
                production_hash_after
            )

    except BaseException as final_error:

        promotion_completed = False

        promotion_status = (
            "FAILED - FINAL DATABASE STATE NOT CERTIFIED"
        )

        issue(
            "Critical",
            f"Final file verification error: {final_error}"
        )


# ============================================================
# 31. FINAL PROMOTION ASSESSMENT
# ============================================================

passed_controls = sum(
    row["Passed"]
    for row in controls
)

failed_controls = (
    len(controls)
    - passed_controls
)

critical_exceptions = sum(
    row["Priority"] == "Critical"
    for row in exceptions
)

review_exceptions = sum(
    row["Priority"] == "Review"
    for row in exceptions
)

development_unchanged = (
    development_hash_before is not None
    and development_hash_before
    == development_hash_after
)

original_backup_preserved = False

if backup_verified and BACKUP_DATABASE.is_file():

    try:

        original_backup_preserved = (
            sha256_file(
                BACKUP_DATABASE
            )
            == EXPECTED_ORIGINAL_HASH
        )

    except OSError:

        original_backup_preserved = False

promotion_passed = (
    promotion_completed
    and replacement_performed
    and backup_verified
    and staging_verified
    and not rollback_attempted
    and not user_cancelled
    and failed_controls == 0
    and critical_exceptions == 0
    and len(view_inventory) == 8
    and len(reconciliation) == 82
    and development_unchanged
    and original_backup_preserved
    and production_hash_after
    == certified_development_hash
)

validation_success_rate = (
    100 * passed_controls / len(controls)
    if controls else 0
)


# ============================================================
# 32. GENERATE PROMOTION AUDIT REPORTS
# ============================================================

phase = "Promotion audit report generation"

try:

    write_csv(
        CONTROLS_PATH,
        controls,
        [
            "Run_ID",
            "Phase",
            "Validation_Control",
            "Expected_Result",
            "Actual_Result",
            "Passed"
        ]
    )

    write_csv(
        VIEWS_PATH,
        view_inventory,
        [
            "Run_ID",
            "View_Name",
            "Independently_Validated_Record_Count",
            "Present_In_Production",
            "SQL_Definition_Preserved",
            "Certified_Database_Checksum_Matched",
            "Technical_Promotion_Passed"
        ]
    )

    write_csv(
        RECONCILIATION_PATH,
        reconciliation,
        [
            "Run_ID",
            "Table_Name",
            "Expected_Records",
            "Original_Records",
            "Development_Records",
            "Promoted_Records",
            "Record_Count_Difference",
            "Validation_Passed"
        ]
    )

    write_csv(
        EXCEPTIONS_PATH,
        exceptions,
        [
            "Run_ID",
            "Phase",
            "Priority",
            "Issue"
        ]
    )


    # ========================================================
    # 33. FINAL EXECUTIVE SUMMARY
    # ========================================================

    summary = [
        "=" * 70,

        "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",

        "CONTROLLED FINANCIAL DATABASE PROMOTION",

        "STAGE 4.7.2.3.2D",

        "=" * 70,

        f"Run ID: {RUN_ID}",

        "",

        "DATABASE LOCATIONS",

        "-" * 70,

        f"Production database: {PRODUCTION_DATABASE}",

        f"Development database: {DEVELOPMENT_DATABASE}",

        f"Original database backup: {BACKUP_DATABASE}",

        f"Promotion staging database: {STAGING_DATABASE}",

        f"Failed promotion preservation path: "
        f"{FAILED_PROMOTION_DATABASE}",

        "",

        "DATABASE CHECKSUMS",

        "-" * 70,

        f"Original production checksum: "
        f"{production_hash_before}",

        f"Certified development checksum: "
        f"{certified_development_hash}",

        f"Development checksum before: "
        f"{development_hash_before}",

        f"Development checksum after: "
        f"{development_hash_after}",

        f"Original backup checksum: {backup_hash}",

        f"Promotion staging checksum: {staging_hash}",

        f"Final production checksum: "
        f"{production_hash_after}",

        "",

        "DATABASE PROTECTION",

        "-" * 70,

        f"Original backup verified: {backup_verified}",

        f"Original backup preserved: "
        f"{original_backup_preserved}",

        f"Development database unchanged: "
        f"{development_unchanged}",

        f"Staging database verified: {staging_verified}",

        f"Production replacement performed: "
        f"{replacement_performed}",

        f"Rollback attempted: {rollback_attempted}",

        f"Rollback completed: {rollback_completed}",

        f"User cancelled promotion: {user_cancelled}",

        "",

        "PROMOTED DATABASE PROFILE",

        "-" * 70
    ]

    if production_profile is not None:

        summary.extend([
            f"Business tables: "
            f"{production_profile['Business_Table_Count']}",

            f"Total tables: "
            f"{production_profile['Total_Table_Count']}",

            f"Business records: "
            f"{production_profile['Business_Records']:,}",

            f"Business columns: "
            f"{production_profile['Business_Columns']}",

            f"Primary keys: "
            f"{production_profile['Primary_Keys']}",

            f"Foreign keys: "
            f"{production_profile['Foreign_Keys']}",

            f"Foreign-key violations: "
            f"{production_profile['Foreign_Key_Violations']}",

            f"General ledger records: "
            f"{production_profile['Ledger_Records']:,}",

            f"Exact ledger debit: "
            f"{production_profile['Ledger_Debit']:.2f}",

            f"Exact ledger credit: "
            f"{production_profile['Ledger_Credit']:.2f}",

            f"Ledger balance difference: "
            f"{production_profile['Ledger_Debit'] - production_profile['Ledger_Credit']:.2f}",

            f"Database integrity: "
            f"{production_profile['Integrity']}"
        ])

    else:

        summary.append(
            "Promoted database profile not completed."
        )

    summary.extend([
        "",

        "FINANCIAL VIEW INVENTORY",

        "-" * 70
    ])

    for row in view_inventory:

        summary.append(
            f"{row['View_Name']}: "
            f"{row['Independently_Validated_Record_Count']:,} "
            f"certified records"
        )

    if not view_inventory:

        summary.append(
            "No financial views certified as promoted."
        )

    summary.extend([
        "",

        "VALIDATION EXCEPTIONS",

        "-" * 70
    ])

    for exception in exceptions:

        summary.append(
            f"[{exception['Priority']}] "
            f"{exception['Phase']}: "
            f"{exception['Issue']}"
        )

    if not exceptions:

        summary.append(
            "No exceptions recorded."
        )

    summary.extend([
        "",

        "=" * 70,

        "FINAL CONTROLLED PROMOTION ASSESSMENT",

        "=" * 70,

        f"Validation controls assessed: "
        f"{len(controls)}",

        f"Validation controls passed: "
        f"{passed_controls}",

        f"Validation controls failed: "
        f"{failed_controls}",

        f"Validation success rate: "
        f"{validation_success_rate:.2f}%",

        f"Critical exceptions: "
        f"{critical_exceptions}",

        f"Review exceptions: "
        f"{review_exceptions}",

        f"Financial views promoted: "
        f"{8 if promotion_passed else 0}",

        f"Business tables reconciled: "
        f"{len(reconciliation)}",

        f"Original backup preserved: "
        f"{original_backup_preserved}",

        f"Development database unchanged: "
        f"{development_unchanged}",

        f"Production replacement performed: "
        f"{replacement_performed}",

        f"Rollback attempted: "
        f"{rollback_attempted}",

        f"Rollback completed: "
        f"{rollback_completed}",

        f"Controlled promotion passed: "
        f"{promotion_passed}",

        f"Production database promotion performed: "
        f"{promotion_passed}",

        f"Promotion status: "
        f"{promotion_status}",

        "Financial reporting currency confirmed: False",

        "Financial KPIs certified: 0",

        "Financial reporting approved: False",

        "Certification scope: Controlled technical "
        "database promotion",

        f"Completion date: "
        f"{datetime.now():%Y-%m-%d %H:%M:%S}"
    ])

    summary_text = "\n".join(
        summary
    )

    temporary_summary = SUMMARY_PATH.with_suffix(
        ".txt.tmp"
    )

    with temporary_summary.open(
        "w",
        encoding="utf-8"
    ) as file:

        file.write(
            summary_text
        )

        file.flush()

        os.fsync(
            file.fileno()
        )

    os.replace(
        temporary_summary,
        SUMMARY_PATH
    )

    print(
        "\n" + summary_text,
        flush=True
    )

    log(
        f"Summary saved: {SUMMARY_PATH}"
    )

    log(
        f"Controlled promotion passed: "
        f"{promotion_passed}"
    )

except BaseException as report_error:

    promotion_passed = False

    print(
        "\nAUDIT REPORT GENERATION FAILED",
        flush=True
    )

    print(
        str(report_error),
        flush=True
    )

    print(
        f"Production replacement performed: "
        f"{replacement_performed}",
        flush=True
    )

    print(
        f"Recovery backup: {BACKUP_DATABASE}",
        flush=True
    )

    print(
        "Do not rerun the promotion script until "
        "the actual database state has been verified.",
        flush=True
    )

finally:

    if lock_acquired:

        try:

            release_lock()

        except Exception as lock_error:

            print(
                f"Execution lock release failed: "
                f"{lock_error}",
                flush=True
            )

            promotion_passed = False


# ============================================================
# 34. EXECUTION EXIT STATUS
# ============================================================

if user_cancelled:

    raise SystemExit(0)

if not promotion_passed:

    raise SystemExit(1)

raise SystemExit(0)