
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
================================================================
Script: 45D_database_journal_recovery_assessment.py
Version: 1.0

Purpose:
    Controlled assessment of the retained SQLite rollback journal.

Protection:
    Preserve original production database.
    Preserve original rollback journal.
    Create verified recovery evidence.
    Perform SQLite operations on an isolated copy only.
    Prohibit production promotion.
================================================================
"""

from pathlib import Path
from datetime import datetime
import hashlib
import shutil
import sqlite3
import json
import time

# ==============================================================
# 1. CONFIGURATION
# ==============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DB_DIR = ROOT / "04_SQL" / "Database"

PRODUCTION = (
    DB_DIR / "enterprise_business_health.db"
)

JOURNAL = Path(str(PRODUCTION) + "-journal")

EXPECTED_DB_SHA256 = (
    "737345E8B2F1A6685F23FF4D57F574AC"
    "5841D01B719162131EBF794A8634E0E1"
)

EXPECTED_JOURNAL_SHA256 = (
    "47FC0A00F1C73D9886DFCBA171C7DDE62"
    "18E7EC9F1D92B8DC5A2CFBBB794B812"
)

EXPECTED_JOURNAL_SIZE = 16928

EXPECTED_TABLES = 85
EXPECTED_VIEWS = 122
EXPECTED_SOURCE_ROWS = 2270350

PREVIOUS_RUN_ID = "20261213_074528_641321"

PREVIOUS_SUMMARY_SHA256 = (
    "73CE0E1611A0C527ECAB3377D4BD324686"
    "AFFF89D16CD9026EB9C92EDB8FDAAD"
)

PREVIOUS_SUMMARY = (
    DB_DIR
    / "Backups"
    / "Payroll_Sidecar_Diagnostic_Runs"
    / PREVIOUS_RUN_ID
    / "payroll_sidecar_diagnostic_summary.json"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    DB_DIR
    / "Backups"
    / "Payroll_Journal_Recovery_Assessment_Runs"
    / RUN_ID
)

EVIDENCE = ARCHIVE / "Original_Evidence"
WORKING = ARCHIVE / "Isolated_Working_Copy"

CONTROLS = []
EVENTS = []

START = time.perf_counter()

# ==============================================================
# 2. VALIDATION UTILITIES
# ==============================================================

def log(message):

    timestamp = datetime.now().strftime("%H:%M:%S")

    EVENTS.append({
        "Time": timestamp,
        "Message": message,
    })

    print(f"[{timestamp}] {message}")

def check(name, expected, actual):

    passed = expected == actual

    CONTROLS.append({
        "Control": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL",
    })

    print(
        f"{'PASS' if passed else 'FAIL'}: {name}"
    )

    if not passed:

        raise RuntimeError(
            f"Control failed: {name}; "
            f"Expected={expected}; Actual={actual}"
        )

def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as handle:

        for block in iter(
            lambda: handle.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()

def fingerprint(path):

    if not path.is_file():
        return None

    return sha256(path)

def quote_identifier(value):

    return '"' + value.replace('"', '""') + '"'

def sidecars(path):

    return [
        suffix
        for suffix in ("-journal", "-wal", "-shm")
        if Path(str(path) + suffix).exists()
    ]

def verified_copy(source, destination):

    before = sha256(source)

    if destination.exists():

        raise FileExistsError(destination)

    shutil.copy2(source, destination)

    check(
        f"Verified copy: {destination.name}",
        before,
        sha256(destination),
    )

    check(
        f"Original preserved: {source.name}",
        before,
        sha256(source),
    )

def write_json(path, data):

    with path.open(
        "x",
        encoding="utf-8"
    ) as handle:

        json.dump(
            data,
            handle,
            indent=2,
            ensure_ascii=False,
        )

# ==============================================================
# 3. INITIALIZATION
# ==============================================================

ARCHIVE.mkdir(
    parents=True,
    exist_ok=False,
)

EVIDENCE.mkdir()
WORKING.mkdir()

evidence_db = EVIDENCE / PRODUCTION.name
evidence_journal = EVIDENCE / JOURNAL.name

working_db = WORKING / PRODUCTION.name
working_journal = WORKING / JOURNAL.name

connection = None
execution_error = None

production_before = None
journal_before = None

integrity_result = None
journal_mode_before = None
journal_mode_after = None

working_hash_before = None
working_hash_after = None

table_count = 0
view_count = 0
source_rows = 0

exclusive_transaction_test = False
evidence_verified = False
isolated_assessment_passed = False

table_inventory = []

print("=" * 76)
print("PAYROLL DATABASE JOURNAL RECOVERY ASSESSMENT")
print("=" * 76)
print(f"Run ID: {RUN_ID}")
print("Version: 1.0")
print("Production modifications: PROHIBITED")
print("Original journal deletion: PROHIBITED")
print("Production promotion: PROHIBITED")
print("=" * 76)

# ==============================================================
# 4. CONTROLLED ASSESSMENT
# ==============================================================

try:

    # ----------------------------------------------------------
    # STEP 1: AUTHENTICATE PREVIOUS DIAGNOSTIC
    # ----------------------------------------------------------

    log("[1/8] Authenticating previous diagnostic")

    check(
        "Previous diagnostic exists",
        True,
        PREVIOUS_SUMMARY.is_file(),
    )

    check(
        "Previous diagnostic fingerprint",
        PREVIOUS_SUMMARY_SHA256,
        sha256(PREVIOUS_SUMMARY),
    )

    previous = json.loads(
        PREVIOUS_SUMMARY.read_text(
            encoding="utf-8"
        )
    )

    check(
        "Previous diagnostic run ID",
        PREVIOUS_RUN_ID,
        previous["Run_ID"],
    )

    check(
        "Previous production baseline matched",
        True,
        previous["Production_Baseline_Matches"],
    )

    check(
        "Previous diagnostic preserved production",
        True,
        previous["Production_Unchanged"],
    )

    check(
        "Previous diagnostic did not attempt recovery",
        False,
        previous["Recovery_Attempted"],
    )

    # ----------------------------------------------------------
    # STEP 2: PROTECT ORIGINAL FILES
    # ----------------------------------------------------------

    log("[2/8] Authenticating production and journal")

    check(
        "Production database exists",
        True,
        PRODUCTION.is_file(),
    )

    check(
        "Original journal exists",
        True,
        JOURNAL.is_file(),
    )

    production_before = sha256(PRODUCTION)
    journal_before = sha256(JOURNAL)

    check(
        "Production database baseline",
        EXPECTED_DB_SHA256,
        production_before,
    )

    check(
        "Original journal fingerprint",
        EXPECTED_JOURNAL_SHA256,
        journal_before,
    )

    check(
        "Original journal size",
        EXPECTED_JOURNAL_SIZE,
        JOURNAL.stat().st_size,
    )

    check(
        "Only expected rollback journal present",
        ["-journal"],
        sidecars(PRODUCTION),
    )

    with JOURNAL.open("rb") as handle:

        journal_header = handle.read(28)

    check(
        "Journal signature bytes are zero",
        bytes(8).hex(),
        journal_header[:8].hex(),
    )

    # ----------------------------------------------------------
    # STEP 3: CREATE VERIFIED EVIDENCE COPIES
    # ----------------------------------------------------------

    log("[3/8] Creating protected evidence copies")

    verified_copy(
        PRODUCTION,
        evidence_db,
    )

    verified_copy(
        JOURNAL,
        evidence_journal,
    )

    check(
        "Production stable during evidence collection",
        production_before,
        sha256(PRODUCTION),
    )

    check(
        "Journal stable during evidence collection",
        journal_before,
        sha256(JOURNAL),
    )

    check(
        "Production sidecar inventory unchanged",
        ["-journal"],
        sidecars(PRODUCTION),
    )

    evidence_verified = True

    # ----------------------------------------------------------
    # STEP 4: PREPARE ISOLATED WORKING COPY
    # ----------------------------------------------------------

    log("[4/8] Preparing isolated recovery environment")

    verified_copy(
        evidence_db,
        working_db,
    )

    verified_copy(
        evidence_journal,
        working_journal,
    )

    working_hash_before = sha256(working_db)

    check(
        "Working database matches accepted baseline",
        EXPECTED_DB_SHA256,
        working_hash_before,
    )

    check(
        "Working journal matches original",
        EXPECTED_JOURNAL_SHA256,
        sha256(working_journal),
    )

    check(
        "Working database is not production database",
        True,
        working_db.resolve()
        != PRODUCTION.resolve(),
    )

    # ----------------------------------------------------------
    # STEP 5: SQLITE RECOVERY ASSESSMENT
    # ----------------------------------------------------------

    log("[5/8] Opening isolated SQLite database")

    connection = sqlite3.connect(
        working_db.resolve().as_uri() + "?mode=rw",
        uri=True,
        timeout=5,
        isolation_level=None,
    )

    connection.execute(
        "PRAGMA busy_timeout = 5000"
    )

    journal_mode_before = connection.execute(
        "PRAGMA journal_mode"
    ).fetchone()[0]

    print(
        f"Initial journal mode: {journal_mode_before}"
    )

    # SQLite determines whether recovery is necessary.
    # This operation applies only to the isolated copy.

    integrity_result = [
        row[0]
        for row in connection.execute(
            "PRAGMA integrity_check"
        )
    ]

    check(
        "Isolated SQLite integrity check",
        ["ok"],
        integrity_result,
    )

    # Request standard DELETE journal mode.
    # No source records or SQL definitions are changed.

    journal_mode_after = connection.execute(
        "PRAGMA journal_mode = DELETE"
    ).fetchone()[0]

    check(
        "Isolated journal mode",
        "delete",
        journal_mode_after.lower(),
    )

    # Test exclusive transaction access on the copy.
    # No INSERT, UPDATE, DELETE or DDL is executed.

    connection.execute("BEGIN EXCLUSIVE")

    try:

        connection.execute(
            "SELECT COUNT(*) FROM sqlite_master"
        ).fetchone()

        exclusive_transaction_test = True

    finally:

        connection.execute("ROLLBACK")

    check(
        "Isolated exclusive transaction test",
        True,
        exclusive_transaction_test,
    )

    # ----------------------------------------------------------
    # STEP 6: VERIFY DATABASE CONTENT
    # ----------------------------------------------------------

    log("[6/8] Verifying isolated database inventory")

    connection.execute(
        "PRAGMA query_only = ON"
    )

    tables = [
        row[0]
        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        )
    ]

    views = [
        row[0]
        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
            ORDER BY name
            """
        )
    ]

    table_count = len(tables)
    view_count = len(views)

    check(
        "Source and audit table count",
        EXPECTED_TABLES,
        table_count,
    )

    check(
        "Existing enterprise view count",
        EXPECTED_VIEWS,
        view_count,
    )

    for table in tables:

        count = connection.execute(
            f"SELECT COUNT(*) FROM "
            f"{quote_identifier(table)}"
        ).fetchone()[0]

        source_rows += count

        table_inventory.append({
            "Table": table,
            "Rows": count,
        })

    check(
        "Total source and audit records",
        EXPECTED_SOURCE_ROWS,
        source_rows,
    )

    final_integrity = [
        row[0]
        for row in connection.execute(
            "PRAGMA integrity_check"
        )
    ]

    check(
        "Final isolated integrity check",
        ["ok"],
        final_integrity,
    )

    connection.close()
    connection = None

    # ----------------------------------------------------------
    # STEP 7: VERIFY ISOLATED DATABASE PRESERVATION
    # ----------------------------------------------------------

    log("[7/8] Verifying isolated database fingerprint")

    working_hash_after = sha256(working_db)

    check(
        "Isolated database byte-for-byte preservation",
        EXPECTED_DB_SHA256,
        working_hash_after,
    )

    print(
        "Remaining isolated sidecars:",
        sidecars(working_db),
    )

    check(
        "No isolated WAL or SHM files",
        [],
        [
            item
            for item in sidecars(working_db)
            if item in ("-wal", "-shm")
        ],
    )

    # A retained journal is recorded rather than deleted.
    # Its presence does not invalidate the integrity result.

    isolated_assessment_passed = True

except Exception as error:

    execution_error = (
        f"{type(error).__name__}: {error}"
    )

    log(f"EXECUTION ERROR: {execution_error}")

finally:

    if connection is not None:

        try:

            if connection.in_transaction:
                connection.rollback()

        finally:

            connection.close()

# ==============================================================
# 5. FINAL ORIGINAL FILE PRESERVATION
# ==============================================================

log("[8/8] Verifying original database and journal")

production_after = fingerprint(PRODUCTION)
journal_after = fingerprint(JOURNAL)

production_preserved = (
    production_before is not None
    and production_before == production_after
    and production_after == EXPECTED_DB_SHA256
)

journal_preserved = (
    journal_before is not None
    and journal_before == journal_after
    and journal_after == EXPECTED_JOURNAL_SHA256
)

evidence_db_preserved = (
    fingerprint(evidence_db)
    == EXPECTED_DB_SHA256
)

evidence_journal_preserved = (
    fingerprint(evidence_journal)
    == EXPECTED_JOURNAL_SHA256
)

original_sidecars_preserved = (
    sidecars(PRODUCTION) == ["-journal"]
)

final_checks = [
    (
        "Original production database preserved",
        production_preserved,
    ),
    (
        "Original journal preserved",
        journal_preserved,
    ),
    (
        "Evidence database preserved",
        evidence_db_preserved,
    ),
    (
        "Evidence journal preserved",
        evidence_journal_preserved,
    ),
    (
        "Original sidecar inventory preserved",
        original_sidecars_preserved,
    ),
]

for name, result in final_checks:

    CONTROLS.append({
        "Control": name,
        "Expected": True,
        "Actual": result,
        "Status": "PASS" if result else "FAIL",
    })

    print(
        f"{'PASS' if result else 'FAIL'}: {name}"
    )

# ==============================================================
# 6. FINAL ACCEPTANCE ASSESSMENT
# ==============================================================

controls_passed = sum(
    row["Status"] == "PASS"
    for row in CONTROLS
)

controls_failed = (
    len(CONTROLS) - controls_passed
)

assessment_passed = (
    execution_error is None
    and controls_failed == 0
    and evidence_verified
    and isolated_assessment_passed
    and production_preserved
    and journal_preserved
    and evidence_db_preserved
    and evidence_journal_preserved
    and original_sidecars_preserved
)

summary = {
    "Run_ID": RUN_ID,
    "Script": "45D_Journal_Recovery_Assessment",
    "Script_Version": "1.0",
    "Previous_Run_ID": PREVIOUS_RUN_ID,
    "Previous_Summary_SHA256":
        PREVIOUS_SUMMARY_SHA256,
    "Controls_Assessed": len(CONTROLS),
    "Controls_Passed": controls_passed,
    "Controls_Failed": controls_failed,
    "SQLite_Version": sqlite3.sqlite_version,
    "Original_Production_Before_SHA256":
        production_before,
    "Original_Production_After_SHA256":
        production_after,
    "Original_Journal_Before_SHA256":
        journal_before,
    "Original_Journal_After_SHA256":
        journal_after,
    "Original_Production_Preserved":
        production_preserved,
    "Original_Journal_Preserved":
        journal_preserved,
    "Evidence_Copies_Verified":
        evidence_verified,
    "Evidence_Database_Preserved":
        evidence_db_preserved,
    "Evidence_Journal_Preserved":
        evidence_journal_preserved,
    "Original_Sidecar_Inventory_Preserved":
        original_sidecars_preserved,
    "Isolated_Database_Before_SHA256":
        working_hash_before,
    "Isolated_Database_After_SHA256":
        working_hash_after,
    "Isolated_Database_Matches_Baseline":
        working_hash_after == EXPECTED_DB_SHA256,
    "Isolated_Integrity_Check":
        integrity_result,
    "Isolated_Initial_Journal_Mode":
        journal_mode_before,
    "Isolated_Final_Journal_Mode":
        journal_mode_after,
    "Isolated_Exclusive_Transaction_Test":
        exclusive_transaction_test,
    "Isolated_Remaining_Sidecars":
        sidecars(working_db),
    "Isolated_Sidecar_Free":
        not sidecars(working_db),
    "Source_And_Audit_Tables": table_count,
    "Source_And_Audit_Records": source_rows,
    "Existing_Enterprise_Views": view_count,
    "Original_Production_Connections_Opened": 0,
    "Production_Modifications_By_Script": 0,
    "Original_Journal_Deletions_By_Script": 0,
    "Source_Data_Modifications_By_Script": 0,
    "SQL_Definition_Modifications_By_Script": 0,
    "Employee_Records_Exported": 0,
    "Production_Concurrent_Writers_Ruled_Out":
        False,
    "Operating_System_Permissions_Verified":
        False,
    "Original_Journal_Removal_Authorized":
        False,
    "Production_Recovery_Attempted":
        False,
    "Journal_Recovery_Assessment_Passed":
        assessment_passed,
    "Ready_For_Controlled_Journal_Review":
        assessment_passed,
    "Ready_For_45D_Retry": False,
    "Production_Database_Promoted": False,
    "Ready_For_Script_46": False,
    "Execution_Error": execution_error,
    "Execution_Time_Seconds": round(
        time.perf_counter() - START,
        2,
    ),
    "Run_Archive": str(ARCHIVE),
}

# ==============================================================
# 7. WRITE VALIDATION EVIDENCE
# ==============================================================

reports = {
    "journal_recovery_controls.json": CONTROLS,
    "journal_recovery_events.json": EVENTS,
    "journal_recovery_table_inventory.json":
        table_inventory,
}

report_hashes = {}

for filename, content in reports.items():

    path = ARCHIVE / filename

    write_json(path, content)

    report_hashes[filename] = sha256(path)

summary["Report_SHA256"] = report_hashes

summary_path = (
    ARCHIVE
    / "journal_recovery_assessment_summary.json"
)

write_json(
    summary_path,
    summary,
)

# ==============================================================
# 8. COMPLETION SUMMARY
# ==============================================================

print()
print("=" * 76)
print("DATABASE JOURNAL RECOVERY ASSESSMENT COMPLETION")
print("=" * 76)

for key, value in summary.items():

    if key != "Report_SHA256":
        print(f"{key}: {value}")

print()
print(
    f"Summary SHA256: {sha256(summary_path)}"
)

print("=" * 76)
print("FINAL SUMMARY JSON")

print(
    json.dumps(
        summary,
        indent=2,
        ensure_ascii=False,
    )
)

print("=" * 76)

if assessment_passed:

    print("ISOLATED RECOVERY ASSESSMENT PASSED.")
    print("ORIGINAL DATABASE AND JOURNAL PRESERVED.")
    print("READY FOR CONTROLLED JOURNAL REVIEW.")

else:

    print("RECOVERY ASSESSMENT REQUIRES REVIEW.")

print("PRODUCTION PROMOTION NOT AUTHORIZED.")
print("DO NOT PROCEED TO SCRIPT 46.")
print("=" * 76)