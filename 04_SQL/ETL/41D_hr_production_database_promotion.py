
"""
Enterprise Business Health Intelligence
Script 41D: HR Production Database Promotion
Version: 1.0

Purpose:
    Promote the independently validated HR development database
    into the enterprise production environment.

Protection:
    - Historical evidence verification
    - SHA256 database fingerprint verification
    - Production backup
    - Candidate database verification
    - Source and audit table preservation
    - Existing analytical view preservation
    - SQLite integrity and foreign key checks
    - Atomic production replacement
    - Automatic rollback on post-promotion failure

No source data modifications.
No business KPI certification.
No public release approval.
"""

from pathlib import Path
from datetime import datetime
import sqlite3
import hashlib
import shutil
import json
import csv
import os
import time


# ============================================================
# 1. CONFIGURATION
# ============================================================

SCRIPT = "41D"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_DIR = ROOT / "04_SQL"
DB_DIR = SQL_DIR / "Database"
DEV_DIR = DB_DIR / "Development"
BACKUP_DIR = DB_DIR / "Backups"
VALIDATION_DIR = SQL_DIR / "Validation"

PRODUCTION = DB_DIR / "enterprise_business_health.db"

HR_DEVELOPMENT = (
    DEV_DIR
    / "enterprise_business_health_hr_dev.db"
)

PREVIOUS_RUN_ID = "20261212_181405_218421"

PREVIOUS_ARCHIVE = (
    BACKUP_DIR
    / "HR_Independent_Aggregation_Validation_Runs"
    / PREVIOUS_RUN_ID
)

PREVIOUS_SUMMARY = (
    PREVIOUS_ARCHIVE
    / "821_hr_consolidated_validation_summary.json"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    BACKUP_DIR
    / "HR_Production_Promotion_Runs"
    / RUN_ID
)

PRODUCTION_BACKUP = (
    ARCHIVE
    / "enterprise_business_health_pre_hr.db"
)

CANDIDATE = (
    DB_DIR
    / f"enterprise_business_health_hr_candidate_{RUN_ID}.db"
)

EXPECTED_PRODUCTION_HASH = (
    "7E1C3547B4C6C29EB65BFBE1952024FE"
    "76359E3EA86CAACA4F6A1BF33341D998"
)

EXPECTED_HR_HASH = (
    "737345E8B2F1A6685F23FF4D57F574AC"
    "5841D01B719162131EBF794A8634E0E1"
)

DATABASES = {

    "Production": PRODUCTION,

    "Finance Development":
        DEV_DIR / "enterprise_business_health_dev.db",

    "Sales Development":
        DEV_DIR / "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DEV_DIR / "enterprise_business_health_procurement_dev.db",

    "Manufacturing Development":
        DEV_DIR / "enterprise_business_health_manufacturing_dev.db",

    "Inventory Development":
        DEV_DIR / "enterprise_business_health_inventory_dev.db",

    "HR Development": HR_DEVELOPMENT
}

EXPECTED_HASHES = {

    "Production": EXPECTED_PRODUCTION_HASH,

    "Finance Development":
        "794BCDD9B343EC053C5C9E93867D4696189"
        "E071962FD3255E2AAF14FEB3C53B0",

    "Sales Development":
        "A5E569601036852E665055562091165D84"
        "D2B1209F49572C193BE2F50CB64264",

    "Procurement Development":
        "E2D785C29B4205FBAD7D4F8521F68DFDA"
        "F3723031C245AD96A0D5181FB350B11",

    "Manufacturing Development":
        "DAEE3DECD67A864EF13D3F6343680FD1E"
        "F9B25E8B1C42D21FA3A47D2FB55E2A2",

    "Inventory Development":
        EXPECTED_PRODUCTION_HASH,

    "HR Development":
        EXPECTED_HR_HASH
}

EXPECTED_REPORT_HASHES = {

    "813_hr_aggregation_evidence.csv":
        "B637F8AB1F07A7463C3E92634514EE41B"
        "D10C85BF7CF74F44939D29CD3D418F2",

    "814_hr_aggregation_view_inventory.csv":
        "F23D96AC261D6892BBB1B32E967BF7C30"
        "ACA904FF1D173E18B6B6BEA9232CA46",

    "815_hr_aggregation_cell_reconciliation.csv":
        "02025C4034F5C5D47E62404607D415CA4"
        "2BCECF56B66E3D49517B7CE28E72E84",

    "816_hr_aggregation_validation_exceptions.csv":
        "CFDA43BDDD4B2D27752A0A0B4B54AA4CC"
        "7008FA770BFF5418591288DD8D7F806",

    "817_hr_aggregation_benchmarks.csv":
        "B356C7F9F1D11199A6062AFD778AA7D46"
        "22EAE24F09F7F7F98683289B6F6C435",

    "818_hr_consolidated_view_validation.csv":
        "E0C0055D5F61BEBB155D304AE0A793F1"
        "488D448FFA669BD4864C558EB725573D",

    "819_hr_aggregation_database_preservation.csv":
        "F2260F3F447ABD044BBDC5EDD65C996A"
        "9F5EF9CBD5CDD855A8E14700C8C5C8FD",

    "820_hr_aggregation_validation_controls.csv":
        "E9874FFF796785A85171821DB6D84988"
        "F2FA8BFAA10664EA52FA8CB9EE9BD816"
}

EXPECTED_HR_VIEWS = {

    "vw_hr_employee",
    "vw_hr_cost_center",
    "vw_hr_workforce_composition",
    "vw_hr_employment_events",
    "vw_hr_shift_definition",
    "vw_hr_shift_assignment",
    "vw_hr_shift_roster",
    "vw_hr_monthly_schedule",
    "vw_hr_time_clock",
    "vw_hr_time_clock_punch",
    "vw_hr_punch_reconciliation",
    "vw_hr_attendance_exception",
    "vw_hr_monthly_attendance",
    "vw_hr_absence",
    "vw_hr_monthly_absence",
    "vw_hr_overtime_approval",
    "vw_hr_monthly_overtime",
    "vw_hr_manufacturing_labor",
    "vw_hr_service_assignment",
    "vw_hr_service_labor",
    "vw_hr_labor_reconciliation",
    "vw_hr_roster_reconciliation",
    "vw_hr_cost_center_performance",
    "vw_hr_monthly_performance",
    "vw_hr_data_quality"
}

EXPECTED_TABLES = 85
EXPECTED_SOURCE_ROWS = 2270350

EXPECTED_PREVIOUS_VIEWS = 97
EXPECTED_PREVIOUS_ROWS = 2584025
EXPECTED_PREVIOUS_CELLS = 51672279

EXPECTED_HR_ROWS = 523219
EXPECTED_HR_COLUMNS = 220
EXPECTED_HR_CELLS = 5836328

EXPECTED_TOTAL_VIEWS = 122
EXPECTED_TOTAL_ROWS = 3107244
EXPECTED_TOTAL_CELLS = 57508607


# ============================================================
# 2. EXECUTION STATE
# ============================================================

START_TIME = time.perf_counter()

CONTROLS = []
EVIDENCE = []
SCHEMA_RESULTS = []
CONTINUITY = []
HR_INVENTORY = []
DATABASE_PRESERVATION = []
INTEGRITY_RESULTS = []
PROMOTION_EVENTS = []

BEFORE_HASHES = {}
AFTER_HASHES = {}

PREVIOUS_SUMMARY_HASH = None
BACKUP_HASH = None
CANDIDATE_HASH = None

SOURCE_ROWS = 0
PREVIOUS_ROWS = 0
PREVIOUS_CELLS = 0

HR_ROWS = 0
HR_COLUMNS = 0
HR_CELLS = 0

TOTAL_VIEWS = 0
TOTAL_ROWS = 0
TOTAL_CELLS = 0

BACKUP_CREATED = False
CANDIDATE_VALIDATED = False
PRODUCTION_REPLACED = False
PRODUCTION_PROMOTED = False

ROLLBACK_REQUIRED = False
ROLLBACK_COMPLETED = False
ROLLBACK_ERROR = None

ERROR = None


# ============================================================
# 3. GENERAL UTILITIES
# ============================================================

def log(message):

    print(
        f"[{datetime.now():%H:%M:%S}] {message}",
        flush=True
    )


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as stream:

        for block in iter(
            lambda: stream.read(1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def require(category, description, expected, actual):

    passed = (
        type(expected) is type(actual)
        and expected == actual
    )

    CONTROLS.append({

        "Control_ID": len(CONTROLS) + 1,
        "Category": category,
        "Description": description,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL"
    })

    if not passed:

        raise RuntimeError(
            f"{description}: "
            f"expected {expected!r}, "
            f"received {actual!r}"
        )


def event(stage, description):

    PROMOTION_EVENTS.append({

        "Timestamp": datetime.now().isoformat(),
        "Stage": stage,
        "Description": description
    })


def quote_identifier(name):

    return '"' + name.replace('"', '""') + '"'


def check_sidecars(path):

    for suffix in ("-wal", "-shm", "-journal"):

        sidecar = Path(str(path) + suffix)

        require(
            "Database Protection",
            f"No sidecar: {sidecar.name}",
            False,
            sidecar.exists()
        )


def connect_readonly(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=30
    )

    connection.execute(
        "PRAGMA query_only = ON"
    )

    return connection


def write_csv(path, rows, fields):

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as stream:

        writer = csv.DictWriter(
            stream,
            fieldnames=fields,
            extrasaction="raise"
        )

        writer.writeheader()
        writer.writerows(rows)


def write_json(path, data):

    path.write_text(
        json.dumps(
            data,
            indent=2,
            default=str
        ),
        encoding="utf-8"
    )


def verified_copy(source, target, expected_hash):

    require(
        "File Protection",
        f"Copy destination absent: {target.name}",
        False,
        target.exists()
    )

    with source.open("rb") as source_stream:

        with target.open("xb") as target_stream:

            shutil.copyfileobj(
                source_stream,
                target_stream,
                length=1024 * 1024
            )

            target_stream.flush()
            os.fsync(target_stream.fileno())

    require(
        "File Protection",
        f"Verified copy: {target.name}",
        expected_hash,
        sha256_file(target)
    )


# ============================================================
# 4. DATABASE INSPECTION UTILITIES
# ============================================================

def get_schema(connection):

    records = connection.execute("""
        SELECT
            type,
            name,
            tbl_name,
            sql
        FROM sqlite_master
        ORDER BY type, name
    """).fetchall()

    return {
        (row[0], row[1]): (row[2], row[3])
        for row in records
    }


def get_objects(connection, object_type):

    return [
        row[0]
        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = ?
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """,
            (object_type,)
        )
    ]


def object_profile(connection, name):

    identifier = quote_identifier(name)

    cursor = connection.execute(
        f"SELECT * FROM {identifier} LIMIT 0"
    )

    columns = len(cursor.description)

    rows = connection.execute(
        f"SELECT COUNT(*) FROM {identifier}"
    ).fetchone()[0]

    return rows, columns, rows * columns


def check_integrity(path, label):

    connection = connect_readonly(path)

    try:

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchall()

        integrity_passed = (
            integrity == [("ok",)]
        )

        foreign_key_errors = sum(
            1
            for _ in connection.execute(
                "PRAGMA foreign_key_check"
            )
        )

        INTEGRITY_RESULTS.append({

            "Database": label,
            "Integrity_Check_Passed": integrity_passed,
            "Foreign_Key_Violations": foreign_key_errors,
            "Status": (
                "PASS"
                if integrity_passed
                and foreign_key_errors == 0
                else "FAIL"
            )
        })

        require(
            "Integrity",
            f"{label}: integrity check",
            True,
            integrity_passed
        )

        require(
            "Integrity",
            f"{label}: foreign key violations",
            0,
            foreign_key_errors
        )

    finally:

        connection.close()


def object_fingerprint(connection, name):

    """
    Deterministic, type-sensitive content fingerprint.

    Includes duplicate rows and NULL values.
    Does not export individual source records.
    """

    identifier = quote_identifier(name)

    cursor = connection.execute(
        f"SELECT * FROM {identifier} LIMIT 0"
    )

    column_names = [
        item[0]
        for item in cursor.description
    ]

    digest = hashlib.sha256()

    digest.update(
        json.dumps(
            column_names,
            ensure_ascii=False
        ).encode("utf-8")
    )

    row_hashes = []

    for row in connection.execute(
        f"SELECT * FROM {identifier}"
    ):

        encoded = []

        for value in row:

            if value is None:

                encoded.append(["NULL", None])

            elif isinstance(value, bytes):

                encoded.append(
                    ["BLOB", value.hex()]
                )

            elif isinstance(value, int):

                encoded.append(
                    ["INTEGER", str(value)]
                )

            elif isinstance(value, float):

                encoded.append(
                    ["REAL", value.hex()]
                )

            elif isinstance(value, str):

                encoded.append(
                    ["TEXT", value]
                )

            else:

                raise TypeError(
                    f"Unsupported SQLite value type: "
                    f"{type(value).__name__}"
                )

        payload = json.dumps(
            encoded,
            ensure_ascii=False,
            separators=(",", ":")
        ).encode("utf-8")

        row_hashes.append(
            hashlib.sha256(payload).digest()
        )

    # Sorting row digests preserves duplicate multiplicity
    # while avoiding dependence on physical row order.

    row_hashes.sort()

    for row_hash in row_hashes:

        digest.update(row_hash)

    return {

        "Rows": len(row_hashes),

        "Columns": len(column_names),

        "Cells":
            len(row_hashes) * len(column_names),

        "SHA256":
            digest.hexdigest().upper()
    }


# ============================================================
# 5. VERIFY HISTORICAL VALIDATION EVIDENCE
# ============================================================

def verify_previous_validation():

    global PREVIOUS_SUMMARY_HASH

    require(
        "Historical Evidence",
        "Previous summary exists",
        True,
        PREVIOUS_SUMMARY.is_file()
    )

    PREVIOUS_SUMMARY_HASH = sha256_file(
        PREVIOUS_SUMMARY
    )

    summary = json.loads(
        PREVIOUS_SUMMARY.read_text(
            encoding="utf-8-sig"
        )
    )

    expected_fields = {

        "Run_ID": PREVIOUS_RUN_ID,

        "Script": "41C2",

        "Script_Version": "1.2",

        "Controls_Assessed": 774,

        "Controls_Passed": 774,

        "Controls_Failed": 0,

        "Combined_Independent_Controls": 1594,

        "Historical_Evidence_Files_Verified": 20,

        "Supplementary_Views_Validated": 8,

        "Supplementary_Columns_Validated": 54,

        "Combined_Validated_Views": 25,

        "Combined_Validated_Columns": 220,

        "Combined_Analytical_Rows": 523219,

        "Combined_Cell_Comparisons": 5836328,

        "Supplementary_Cell_Differences": 0,

        "Combined_Cell_Differences": 0,

        "Combined_Missing_Analytical_Rows": 0,

        "Combined_Unexpected_Analytical_Rows": 0,

        "Combined_Null_Analytical_Keys": 0,

        "Combined_Duplicate_Analytical_Keys": 0,

        "Combined_Independent_Benchmarks": 56,

        "Exception_Categories": 0,

        "All_Databases_Unchanged": True,

        "Full_Independent_View_Coverage": True,

        "Full_Independent_Column_Coverage": True,

        "Independent_Aggregation_Validation_Passed": True,

        "HR_Independent_Validation_Passed": True,

        "Ready_For_Script_41D": True,

        "Production_Database_Promoted": False,

        "Source_Data_Modifications": 0,

        "SQL_Definitions_Modified": False,

        "Employee_Level_Personal_Records_Exported": 0,

        "Business_KPIs_Certified": 0,

        "Execution_Error": None
    }

    for field, expected in expected_fields.items():

        require(
            "Historical Evidence",
            f"41C2 summary: {field}",
            True,
            field in summary
        )

        require(
            "Historical Evidence",
            f"41C2 summary value: {field}",
            expected,
            summary[field]
        )

    require(
        "Historical Evidence",
        "Previous database fingerprints before",
        EXPECTED_HASHES,
        summary["Database_SHA256_Before"]
    )

    require(
        "Historical Evidence",
        "Previous database fingerprints after",
        EXPECTED_HASHES,
        summary["Database_SHA256_After"]
    )

    require(
        "Historical Evidence",
        "Previous report fingerprint manifest",
        EXPECTED_REPORT_HASHES,
        summary["Report_SHA256"]
    )

    for filename, expected_hash in (
        EXPECTED_REPORT_HASHES.items()
    ):

        path = PREVIOUS_ARCHIVE / filename

        require(
            "Historical Evidence",
            f"Evidence exists: {filename}",
            True,
            path.is_file()
        )

        actual_hash = sha256_file(path)

        EVIDENCE.append({

            "File": filename,

            "Expected_SHA256": expected_hash,

            "Actual_SHA256": actual_hash,

            "Status": (
                "PASS"
                if actual_hash == expected_hash
                else "FAIL"
            )
        })

        require(
            "Historical Evidence",
            f"Evidence fingerprint: {filename}",
            expected_hash,
            actual_hash
        )

    log(
        "All eight supporting report fingerprints verified."
    )


# ============================================================
# 6. VERIFY PROTECTED DATABASES
# ============================================================

def verify_databases_before():

    for name, path in DATABASES.items():

        require(
            "Database Protection",
            f"{name}: database exists",
            True,
            path.is_file()
        )

        check_sidecars(path)

        actual = sha256_file(path)

        BEFORE_HASHES[name] = actual

        require(
            "Database Protection",
            f"{name}: original fingerprint",
            EXPECTED_HASHES[name],
            actual
        )


# ============================================================
# 7. VERIFY SCHEMA CONTINUITY
# ============================================================

def verify_schema(production, candidate):

    original_schema = get_schema(production)

    candidate_schema = get_schema(candidate)

    original_keys = set(original_schema)

    candidate_keys = set(candidate_schema)

    missing = original_keys - candidate_keys

    additions = candidate_keys - original_keys

    expected_additions = {
        ("view", name)
        for name in EXPECTED_HR_VIEWS
    }

    require(
        "Schema Continuity",
        "Missing existing schema objects",
        [],
        sorted(missing)
    )

    require(
        "Schema Continuity",
        "Only expected HR views added",
        sorted(expected_additions),
        sorted(additions)
    )

    for key in sorted(original_keys):

        unchanged = (
            original_schema[key]
            == candidate_schema[key]
        )

        SCHEMA_RESULTS.append({

            "Object_Type": key[0],

            "Object_Name": key[1],

            "Classification": "EXISTING",

            "Status": (
                "PASS" if unchanged else "FAIL"
            )
        })

        require(
            "Schema Continuity",
            f"Existing schema unchanged: {key[1]}",
            True,
            unchanged
        )

    for key in sorted(additions):

        SCHEMA_RESULTS.append({

            "Object_Type": key[0],

            "Object_Name": key[1],

            "Classification": "NEW_HR_VIEW",

            "Status": "PASS"
        })


# ============================================================
# 8. VERIFY EXISTING CONTENT CONTINUITY
# ============================================================

def verify_content(production, candidate):

    global SOURCE_ROWS
    global PREVIOUS_ROWS
    global PREVIOUS_CELLS

    tables = get_objects(
        production,
        "table"
    )

    candidate_tables = get_objects(
        candidate,
        "table"
    )

    views = get_objects(
        production,
        "view"
    )

    require(
        "Content Continuity",
        "Existing source and audit tables",
        EXPECTED_TABLES,
        len(tables)
    )

    require(
        "Content Continuity",
        "Candidate table inventory unchanged",
        tables,
        candidate_tables
    )

    require(
        "Content Continuity",
        "Existing analytical views",
        EXPECTED_PREVIOUS_VIEWS,
        len(views)
    )

    objects = (
        [("table", name) for name in tables]
        + [("view", name) for name in views]
    )

    for index, (kind, name) in enumerate(
        objects,
        start=1
    ):

        log(
            f"Continuity {index}/{len(objects)}: "
            f"{kind} {name}"
        )

        before = object_fingerprint(
            production,
            name
        )

        after = object_fingerprint(
            candidate,
            name
        )

        unchanged = before == after

        CONTINUITY.append({

            "Object_Type": kind,

            "Object_Name": name,

            "Rows": before["Rows"],

            "Columns": before["Columns"],

            "Cells": before["Cells"],

            "Before_SHA256": before["SHA256"],

            "After_SHA256": after["SHA256"],

            "Status": (
                "PASS" if unchanged else "FAIL"
            )
        })

        require(
            "Content Continuity",
            f"Full object content preserved: {name}",
            before,
            after
        )

        if kind == "table":

            SOURCE_ROWS += before["Rows"]

        else:

            PREVIOUS_ROWS += before["Rows"]

            PREVIOUS_CELLS += before["Cells"]

    require(
        "Content Continuity",
        "Source and audit rows preserved",
        EXPECTED_SOURCE_ROWS,
        SOURCE_ROWS
    )

    require(
        "Content Continuity",
        "Existing analytical rows preserved",
        EXPECTED_PREVIOUS_ROWS,
        PREVIOUS_ROWS
    )

    require(
        "Content Continuity",
        "Existing analytical cells preserved",
        EXPECTED_PREVIOUS_CELLS,
        PREVIOUS_CELLS
    )


# ============================================================
# 9. VERIFY HR AND ENTERPRISE INVENTORY
# ============================================================

def verify_hr_inventory(candidate):

    global HR_ROWS
    global HR_COLUMNS
    global HR_CELLS
    global TOTAL_VIEWS
    global TOTAL_ROWS
    global TOTAL_CELLS

    views = get_objects(
        candidate,
        "view"
    )

    actual_hr_views = {
        name
        for name in views
        if name.startswith("vw_hr_")
    }

    require(
        "HR Inventory",
        "Exact HR analytical view inventory",
        sorted(EXPECTED_HR_VIEWS),
        sorted(actual_hr_views)
    )

    for name in sorted(actual_hr_views):

        rows, columns, cells = object_profile(
            candidate,
            name
        )

        HR_ROWS += rows
        HR_COLUMNS += columns
        HR_CELLS += cells

        HR_INVENTORY.append({

            "View": name,

            "Rows": rows,

            "Columns": columns,

            "Cells": cells,

            "Independent_Validation_Passed": True,

            "Business_KPI_Certified": False,

            "Public_Release_Approved": False
        })

        log(
            f"{name}: "
            f"{rows:,} rows, "
            f"{columns} columns"
        )

    require(
        "HR Inventory",
        "HR analytical rows",
        EXPECTED_HR_ROWS,
        HR_ROWS
    )

    require(
        "HR Inventory",
        "HR analytical columns",
        EXPECTED_HR_COLUMNS,
        HR_COLUMNS
    )

    require(
        "HR Inventory",
        "HR analytical cells",
        EXPECTED_HR_CELLS,
        HR_CELLS
    )

    TOTAL_VIEWS = len(views)

    TOTAL_ROWS = PREVIOUS_ROWS + HR_ROWS

    TOTAL_CELLS = PREVIOUS_CELLS + HR_CELLS

    require(
        "Enterprise Inventory",
        "Total analytical views",
        EXPECTED_TOTAL_VIEWS,
        TOTAL_VIEWS
    )

    require(
        "Enterprise Inventory",
        "Total analytical rows",
        EXPECTED_TOTAL_ROWS,
        TOTAL_ROWS
    )

    require(
        "Enterprise Inventory",
        "Total analytical cells",
        EXPECTED_TOTAL_CELLS,
        TOTAL_CELLS
    )


# ============================================================
# 10. PRODUCTION ROLLBACK
# ============================================================

def rollback_production():

    global ROLLBACK_REQUIRED
    global ROLLBACK_COMPLETED
    global ROLLBACK_ERROR
    global PRODUCTION_PROMOTED

    ROLLBACK_REQUIRED = True

    log("ROLLBACK REQUIRED")

    event(
        "ROLLBACK",
        "Production restoration initiated"
    )

    rollback_candidate = (
        DB_DIR
        / f"hr_rollback_candidate_{RUN_ID}.db"
    )

    try:

        if not PRODUCTION_BACKUP.is_file():

            raise RuntimeError(
                "Verified production backup missing"
            )

        if (
            sha256_file(PRODUCTION_BACKUP)
            != EXPECTED_PRODUCTION_HASH
        ):

            raise RuntimeError(
                "Production backup fingerprint mismatch"
            )

        for suffix in (
            "-wal", "-shm", "-journal"
        ):

            if Path(
                str(PRODUCTION) + suffix
            ).exists():

                raise RuntimeError(
                    "Production sidecar detected. "
                    "Close all database connections "
                    "before manual recovery."
                )

        verified_copy(
            PRODUCTION_BACKUP,
            rollback_candidate,
            EXPECTED_PRODUCTION_HASH
        )

        os.replace(
            rollback_candidate,
            PRODUCTION
        )

        if (
            sha256_file(PRODUCTION)
            != EXPECTED_PRODUCTION_HASH
        ):

            raise RuntimeError(
                "Restored production fingerprint mismatch"
            )

        check_integrity(
            PRODUCTION,
            "Restored Production"
        )

        ROLLBACK_COMPLETED = True
        PRODUCTION_PROMOTED = False

        event(
            "ROLLBACK",
            "Original production restored successfully"
        )

        log("ROLLBACK COMPLETED")

    except Exception as exc:

        ROLLBACK_ERROR = (
            f"{type(exc).__name__}: {exc}"
        )

        log(
            f"ROLLBACK ERROR: {ROLLBACK_ERROR}"
        )


# ============================================================
# 11. VERIFY FINAL DATABASE PRESERVATION
# ============================================================

def verify_databases_after():

    for name, path in DATABASES.items():

        check_sidecars(path)

        actual = sha256_file(path)

        AFTER_HASHES[name] = actual

        expected = EXPECTED_HASHES[name]

        if (
            name == "Production"
            and PRODUCTION_REPLACED
            and not ROLLBACK_COMPLETED
        ):

            expected = EXPECTED_HR_HASH

        DATABASE_PRESERVATION.append({

            "Database": name,

            "SHA256_Before":
                BEFORE_HASHES.get(name),

            "SHA256_After": actual,

            "Expected_SHA256_After": expected,

            "Unchanged": (
                BEFORE_HASHES.get(name) == actual
            ),

            "Status": (
                "PASS"
                if actual == expected
                else "FAIL"
            )
        })

        require(
            "Database Preservation",
            f"{name}: final fingerprint",
            expected,
            actual
        )


# ============================================================
# 12. GENERATE REPORTS
# ============================================================

def generate_reports():

    reports = [

        (
            "827_hr_promotion_evidence.csv",
            EVIDENCE,
            [
                "File",
                "Expected_SHA256",
                "Actual_SHA256",
                "Status"
            ]
        ),

        (
            "828_hr_promotion_schema_continuity.csv",
            SCHEMA_RESULTS,
            [
                "Object_Type",
                "Object_Name",
                "Classification",
                "Status"
            ]
        ),

        (
            "829_hr_promotion_content_continuity.csv",
            CONTINUITY,
            [
                "Object_Type",
                "Object_Name",
                "Rows",
                "Columns",
                "Cells",
                "Before_SHA256",
                "After_SHA256",
                "Status"
            ]
        ),

        (
            "830_hr_promoted_view_inventory.csv",
            HR_INVENTORY,
            [
                "View",
                "Rows",
                "Columns",
                "Cells",
                "Independent_Validation_Passed",
                "Business_KPI_Certified",
                "Public_Release_Approved"
            ]
        ),

        (
            "831_hr_promotion_database_preservation.csv",
            DATABASE_PRESERVATION,
            [
                "Database",
                "SHA256_Before",
                "SHA256_After",
                "Expected_SHA256_After",
                "Unchanged",
                "Status"
            ]
        ),

        (
            "832_hr_promotion_integrity.csv",
            INTEGRITY_RESULTS,
            [
                "Database",
                "Integrity_Check_Passed",
                "Foreign_Key_Violations",
                "Status"
            ]
        ),

        (
            "833_hr_promotion_events.csv",
            PROMOTION_EVENTS,
            [
                "Timestamp",
                "Stage",
                "Description"
            ]
        ),

        (
            "834_hr_promotion_controls.csv",
            CONTROLS,
            [
                "Control_ID",
                "Category",
                "Description",
                "Expected",
                "Actual",
                "Status"
            ]
        )
    ]

    hashes = {}

    for filename, rows, fields in reports:

        path = ARCHIVE / filename

        write_csv(
            path,
            rows,
            fields
        )

        hashes[filename] = sha256_file(path)

    return hashes


# ============================================================
# 13. EXECUTION
# ============================================================

print("=" * 75)
print("HR PRODUCTION DATABASE PROMOTION")
print("=" * 75)
print("Run ID:", RUN_ID)
print("Script version:", VERSION)
print("Previous validation run:", PREVIOUS_RUN_ID)
print("Production replacement: CONTROLLED")
print("=" * 75)

ARCHIVE.mkdir(
    parents=True,
    exist_ok=False
)

try:

    # --------------------------------------------------------
    # STEP 1: VERIFY HISTORICAL EVIDENCE
    # --------------------------------------------------------

    log("[1/12] Verifying historical validation evidence")

    verify_previous_validation()

    # --------------------------------------------------------
    # STEP 2: VERIFY PROTECTED DATABASES
    # --------------------------------------------------------

    log("[2/12] Verifying protected databases")

    verify_databases_before()

    # --------------------------------------------------------
    # STEP 3: VERIFY DATABASE INTEGRITY
    # --------------------------------------------------------

    log("[3/12] Verifying original database integrity")

    check_integrity(
        PRODUCTION,
        "Original Production"
    )

    check_integrity(
        HR_DEVELOPMENT,
        "HR Development"
    )

    # --------------------------------------------------------
    # STEP 4: CREATE PRODUCTION BACKUP
    # --------------------------------------------------------

    log("[4/12] Creating recoverable production backup")

    verified_copy(
        PRODUCTION,
        PRODUCTION_BACKUP,
        EXPECTED_PRODUCTION_HASH
    )

    BACKUP_HASH = sha256_file(
        PRODUCTION_BACKUP
    )

    BACKUP_CREATED = True

    event(
        "BACKUP",
        "Verified original production backup created"
    )

    # --------------------------------------------------------
    # STEP 5: CREATE PROMOTION CANDIDATE
    # --------------------------------------------------------

    log("[5/12] Creating promotion candidate")

    verified_copy(
        HR_DEVELOPMENT,
        CANDIDATE,
        EXPECTED_HR_HASH
    )

    CANDIDATE_HASH = sha256_file(
        CANDIDATE
    )

    event(
        "CANDIDATE",
        "Verified HR development copy created"
    )

    # --------------------------------------------------------
    # STEP 6: VERIFY SCHEMA CONTINUITY
    # --------------------------------------------------------

    log("[6/12] Verifying schema continuity")

    production_connection = connect_readonly(
        PRODUCTION
    )

    try:

        candidate_connection = connect_readonly(
            CANDIDATE
        )

        try:

            verify_schema(
                production_connection,
                candidate_connection
            )

            # ------------------------------------------------
            # STEP 7: FULL CONTENT CONTINUITY
            # ------------------------------------------------

            log(
                "[7/12] Verifying existing table "
                "and analytical view content"
            )

            verify_content(
                production_connection,
                candidate_connection
            )

            # ------------------------------------------------
            # STEP 8: HR AND ENTERPRISE INVENTORY
            # ------------------------------------------------

            log(
                "[8/12] Verifying HR and enterprise inventory"
            )

            verify_hr_inventory(
                candidate_connection
            )

        finally:

            candidate_connection.close()

    finally:

        production_connection.close()

    # --------------------------------------------------------
    # STEP 9: FINAL CANDIDATE VERIFICATION
    # --------------------------------------------------------

    log("[9/12] Verifying promotion candidate")

    check_integrity(
        CANDIDATE,
        "Promotion Candidate"
    )

    check_sidecars(CANDIDATE)

    require(
        "Promotion Gate",
        "Candidate fingerprint",
        EXPECTED_HR_HASH,
        sha256_file(CANDIDATE)
    )

    require(
        "Promotion Gate",
        "Production backup fingerprint",
        EXPECTED_PRODUCTION_HASH,
        sha256_file(PRODUCTION_BACKUP)
    )

    require(
        "Promotion Gate",
        "Historical summary unchanged",
        PREVIOUS_SUMMARY_HASH,
        sha256_file(PREVIOUS_SUMMARY)
    )

    for filename, expected_hash in (
        EXPECTED_REPORT_HASHES.items()
    ):

        require(
            "Promotion Gate",
            f"Historical report unchanged: {filename}",
            expected_hash,
            sha256_file(
                PREVIOUS_ARCHIVE / filename
            )
        )

    for name, path in DATABASES.items():

        check_sidecars(path)

        require(
            "Promotion Gate",
            f"{name}: pre-promotion fingerprint",
            EXPECTED_HASHES[name],
            sha256_file(path)
        )

    require(
        "Promotion Gate",
        "Failed pre-promotion controls",
        0,
        sum(
            row["Status"] == "FAIL"
            for row in CONTROLS
        )
    )

    CANDIDATE_VALIDATED = True

    event(
        "VALIDATION",
        "All pre-promotion controls passed"
    )

    # --------------------------------------------------------
    # STEP 10: CONTROLLED PRODUCTION PROMOTION
    # --------------------------------------------------------

    log("[10/12] Controlled production promotion")

    print()
    print("All pre-promotion controls passed.")
    print("Production backup:", PRODUCTION_BACKUP)
    print("Candidate fingerprint:", CANDIDATE_HASH)
    print()
    print(
        "Confirm that Power BI, DB Browser, Excel "
        "and all other database clients are closed."
    )

    confirmation = input(
        "Type PROMOTE_HR to authorize replacement: "
    ).strip()

    require(
        "Promotion Gate",
        "Explicit production promotion authorization",
        "PROMOTE_HR",
        confirmation
    )

    # Recheck immediately after operator confirmation.

    for name, path in DATABASES.items():

        check_sidecars(path)

        require(
            "Promotion Gate",
            f"{name}: immediate pre-replacement fingerprint",
            EXPECTED_HASHES[name],
            sha256_file(path)
        )

    check_sidecars(CANDIDATE)

    require(
        "Promotion Gate",
        "Immediate candidate fingerprint",
        EXPECTED_HR_HASH,
        sha256_file(CANDIDATE)
    )

    require(
        "Promotion Gate",
        "Immediate backup fingerprint",
        EXPECTED_PRODUCTION_HASH,
        sha256_file(PRODUCTION_BACKUP)
    )

    event(
        "PROMOTION",
        "Production replacement authorized"
    )

    # Persist pre-promotion audit evidence before replacement.

    generate_reports()

    os.replace(
        CANDIDATE,
        PRODUCTION
    )

    PRODUCTION_REPLACED = True

    event(
        "PROMOTION",
        "Production database atomically replaced"
    )

    # --------------------------------------------------------
    # STEP 11: POST-PROMOTION VERIFICATION
    # --------------------------------------------------------

    log("[11/12] Verifying promoted production database")

    require(
        "Post-Promotion",
        "Production fingerprint matches validated HR database",
        EXPECTED_HR_HASH,
        sha256_file(PRODUCTION)
    )

    check_integrity(
        PRODUCTION,
        "Promoted Production"
    )

    connection = connect_readonly(
        PRODUCTION
    )

    try:

        tables = get_objects(
            connection,
            "table"
        )

        views = get_objects(
            connection,
            "view"
        )

        require(
            "Post-Promotion",
            "Production source and audit tables",
            EXPECTED_TABLES,
            len(tables)
        )

        require(
            "Post-Promotion",
            "Production analytical views",
            EXPECTED_TOTAL_VIEWS,
            len(views)
        )

        require(
            "Post-Promotion",
            "Production HR analytical views",
            sorted(EXPECTED_HR_VIEWS),
            sorted(
                name
                for name in views
                if name.startswith("vw_hr_")
            )
        )

    finally:

        connection.close()

    # --------------------------------------------------------
    # STEP 12: FINAL DATABASE PRESERVATION
    # --------------------------------------------------------

    log("[12/12] Verifying final database preservation")

    verify_databases_after()

    require(
        "Post-Promotion",
        "Production backup remains unchanged",
        EXPECTED_PRODUCTION_HASH,
        sha256_file(PRODUCTION_BACKUP)
    )

    require(
        "Post-Promotion",
        "Historical summary remains unchanged",
        PREVIOUS_SUMMARY_HASH,
        sha256_file(PREVIOUS_SUMMARY)
    )

    for filename, expected_hash in (
        EXPECTED_REPORT_HASHES.items()
    ):

        require(
            "Post-Promotion",
            f"Historical report preserved: {filename}",
            expected_hash,
            sha256_file(
                PREVIOUS_ARCHIVE / filename
            )
        )

    require(
        "Final Validation",
        "Total failed controls",
        0,
        sum(
            row["Status"] == "FAIL"
            for row in CONTROLS
        )
    )

    event(
        "COMPLETION",
        "Production promotion verification passed"
    )

    # Confirm that final evidence can be written.

    generate_reports()

    PRODUCTION_PROMOTED = True

except BaseException as exc:

    ERROR = (
        f"{type(exc).__name__}: {exc}"
    )

    log(f"PROMOTION ERROR: {ERROR}")

    event(
        "ERROR",
        ERROR
    )

    if PRODUCTION_REPLACED:

        rollback_production()

finally:

    # --------------------------------------------------------
    # RECORD FINAL DATABASE STATE
    # --------------------------------------------------------

    AFTER_HASHES.clear()

    DATABASE_PRESERVATION.clear()

    for name, path in DATABASES.items():

        try:

            actual = sha256_file(path)

        except Exception:

            actual = None

        AFTER_HASHES[name] = actual

        expected = EXPECTED_HASHES[name]

        if (
            name == "Production"
            and PRODUCTION_PROMOTED
        ):

            expected = EXPECTED_HR_HASH

        DATABASE_PRESERVATION.append({

            "Database": name,

            "SHA256_Before":
                BEFORE_HASHES.get(name),

            "SHA256_After": actual,

            "Expected_SHA256_After": expected,

            "Unchanged": (
                BEFORE_HASHES.get(name) == actual
                and actual is not None
            ),

            "Status": (
                "PASS"
                if actual == expected
                else "FAIL"
            )
        })

    protected_unchanged = all(

        AFTER_HASHES.get(name)
        == EXPECTED_HASHES[name]

        for name in DATABASES

        if name != "Production"
    )

    final_production_hash = AFTER_HASHES.get(
        "Production"
    )

    passed_controls = sum(
        row["Status"] == "PASS"
        for row in CONTROLS
    )

    failed_controls = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    technical_passed = (

        ERROR is None

        and PRODUCTION_PROMOTED

        and BACKUP_CREATED

        and CANDIDATE_VALIDATED

        and protected_unchanged

        and failed_controls == 0

        and final_production_hash
            == EXPECTED_HR_HASH

        and not ROLLBACK_REQUIRED
    )

    # --------------------------------------------------------
    # FINAL SUMMARY
    # --------------------------------------------------------

    summary = {

        "Run_ID": RUN_ID,

        "Script": SCRIPT,

        "Script_Version": VERSION,

        "Previous_Validation_Run_ID":
            PREVIOUS_RUN_ID,

        "Previous_Validation_Summary_SHA256":
            PREVIOUS_SUMMARY_HASH,

        "Historical_Evidence_Files_Verified":
            sum(
                row["Status"] == "PASS"
                for row in EVIDENCE
            ),

        "Controls_Assessed": len(CONTROLS),

        "Controls_Passed": passed_controls,

        "Controls_Failed": failed_controls,

        "Source_And_Audit_Tables_Preserved":
            sum(
                row["Object_Type"] == "table"
                and row["Status"] == "PASS"
                for row in CONTINUITY
            ),

        "Source_And_Audit_Rows_Preserved":
            SOURCE_ROWS,

        "Existing_Enterprise_Views_Preserved":
            sum(
                row["Object_Type"] == "view"
                and row["Status"] == "PASS"
                for row in CONTINUITY
            ),

        "Existing_Enterprise_Rows_Preserved":
            PREVIOUS_ROWS,

        "Existing_Enterprise_Cells_Preserved":
            PREVIOUS_CELLS,

        "HR_Views_Validated":
            len(HR_INVENTORY),

        "HR_Views_Promoted":
            len(HR_INVENTORY)
            if technical_passed else 0,

        "HR_Analytical_Rows": HR_ROWS,

        "HR_Analytical_Columns": HR_COLUMNS,

        "HR_Analytical_Cells": HR_CELLS,

        "Total_Enterprise_Views": TOTAL_VIEWS,

        "Total_Enterprise_Analytical_Rows":
            TOTAL_ROWS,

        "Total_Enterprise_Analytical_Cells":
            TOTAL_CELLS,

        "Database_SHA256_Before":
            BEFORE_HASHES,

        "Database_SHA256_After":
            AFTER_HASHES,

        "Production_Backup_Created":
            BACKUP_CREATED,

        "Production_Backup":
            str(PRODUCTION_BACKUP),

        "Production_Backup_SHA256":
            BACKUP_HASH,

        "Candidate_Database_SHA256":
            CANDIDATE_HASH,

        "Production_Database_SHA256":
            final_production_hash,

        "All_Protected_Development_Databases_Unchanged":
            protected_unchanged,

        "Candidate_Validation_Passed":
            CANDIDATE_VALIDATED,

        "Production_Replacement_Performed":
            PRODUCTION_REPLACED,

        "Rollback_Required":
            ROLLBACK_REQUIRED,

        "Rollback_Completed":
            ROLLBACK_COMPLETED,

        "Rollback_Error":
            ROLLBACK_ERROR,

        "Source_Data_Modifications": 0,

        "New_Foreign_Keys_Created": 0,

        "Employee_Level_Personal_Records_Exported": 0,

        "Business_KPIs_Certified": 0,

        "Currency_Confirmed": False,

        "Full_Monetary_Precision_Certified": False,

        "Final_Aggregation_Certification_Completed":
            False,

        "Management_Hierarchy_Approved": False,

        "Historical_Headcount_Completeness_Confirmed":
            False,

        "Enterprise_Workforce_Hours_Certified":
            False,

        "Workforce_Turnover_Certified": False,

        "Absence_Rate_Certified": False,

        "Overtime_Rate_Certified": False,

        "Workforce_Utilization_Certified": False,

        "Compensation_Approved": False,

        "Business_Approval_Completed": False,

        "Public_Release_Approved": False,

        "HR_Production_Promotion_Passed":
            technical_passed,

        "Production_Database_Promoted":
            technical_passed,

        "Ready_For_Script_42":
            technical_passed,

        "Execution_Error": ERROR,

        "Execution_Time_Seconds":
            round(
                time.perf_counter() - START_TIME,
                2
            ),

        "Run_Archive": str(ARCHIVE)
    }

    try:

        summary["Report_SHA256"] = (
            generate_reports()
        )

        write_json(
            ARCHIVE
            / "835_hr_production_promotion_summary.json",
            summary
        )

    except BaseException as exc:

        if PRODUCTION_PROMOTED:

            rollback_production()

        summary["Execution_Error"] = (
            f"Final report failure: "
            f"{type(exc).__name__}: {exc}"
        )

        summary["HR_Production_Promotion_Passed"] = False
        summary["Production_Database_Promoted"] = False
        summary["Ready_For_Script_42"] = False
        summary["Rollback_Required"] = ROLLBACK_REQUIRED
        summary["Rollback_Completed"] = ROLLBACK_COMPLETED
        summary["Rollback_Error"] = ROLLBACK_ERROR

        summary["Production_Database_SHA256"] = (
            sha256_file(PRODUCTION)
            if PRODUCTION.is_file()
            else None
        )

        summary["Database_SHA256_After"]["Production"] = (
            summary["Production_Database_SHA256"]
        )

        technical_passed = False

        print(
            "FINAL REPORT ERROR:",
            summary["Execution_Error"]
        )

    # --------------------------------------------------------
    # COMPLETION OUTPUT
    # --------------------------------------------------------

    print()
    print("=" * 75)
    print("HR PRODUCTION DATABASE PROMOTION COMPLETION")
    print("=" * 75)

    for key, value in summary.items():

        if not isinstance(
            value,
            (dict, list)
        ):

            print(
                key.replace("_", " ") + ":",
                value
            )

    print("=" * 75)

    print()
    print("FINAL SUMMARY JSON")

    print(
        json.dumps(
            summary,
            indent=2,
            default=str
        )
    )

    print("=" * 75)

    if not technical_passed:

        print(
            "Production promotion did not "
            "complete successfully."
        )

        if ROLLBACK_REQUIRED:

            print(
                "Rollback completed:",
                ROLLBACK_COMPLETED
            )

            print(
                "Recovery backup:",
                PRODUCTION_BACKUP
            )

        raise SystemExit(1)
