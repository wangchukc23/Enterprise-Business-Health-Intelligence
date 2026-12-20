
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
Script 44: Final HR Technical Certification
Version: 1.0

Purpose:
    Consolidate HR technical validation evidence.
    Independently reconcile published analytical datasets.
    Verify database and historical evidence preservation.
    Generate the final HR technical certificate.

Database access: READ ONLY
Public release approval: NOT GRANTED
Business KPI approval: NOT GRANTED
"""

from pathlib import Path
from datetime import datetime
from collections import Counter
from decimal import Decimal, InvalidOperation
from itertools import zip_longest
import csv
import hashlib
import json
import math
import sqlite3
import time


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

SCRIPT = "44"
SCRIPT_VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DB_DIR = ROOT / "04_SQL" / "Database"
DEV_DIR = DB_DIR / "Development"
BACKUP_DIR = DB_DIR / "Backups"

HR_DIR = ROOT / "03_Processed_Data" / "HR"

PREVIOUS_RUN_ID = "20261212_191512_092473"

PREVIOUS_SUMMARY_SHA256 = (
    "22590CF835CBE52EDD27FF2CBC857FA7A24D15FE341811D093439A64640E7B01"
)

NUMERICAL_RUN_ID = "20261212_190321_373128"

NUMERICAL_SUMMARY_SHA256 = (
    "747DCA2FD51553059F8EBB23B72A60ED532CDED5A9A141158CC56DB54AEB8A7E"
)

PROMOTION_RUN_ID = "20261212_181954_291771"

PROMOTION_SUMMARY_SHA256 = (
    "D71DA94C098B234A1B4733D91DAAC7CA13C8A36C07FEB4C0CDE9B27613F13236"
)

INDEPENDENT_RUN_ID = "20261212_181405_218421"

INDEPENDENT_SUMMARY_SHA256 = (
    "D48490710ED88B2EAAD246CDF74A15CECDFC893227DEE775B7443853B6C97061"
)

EXPORT_ARCHIVE = (
    BACKUP_DIR
    / "HR_Analytical_Export_Runs"
    / PREVIOUS_RUN_ID
)

EXPORT_DIR = (
    HR_DIR
    / "Exports"
    / PREVIOUS_RUN_ID
)

NUMERICAL_ARCHIVE = (
    BACKUP_DIR
    / "HR_Numerical_Certification_Runs"
    / NUMERICAL_RUN_ID
)

PROMOTION_ARCHIVE = (
    BACKUP_DIR
    / "HR_Production_Promotion_Runs"
    / PROMOTION_RUN_ID
)

INDEPENDENT_ARCHIVE = (
    BACKUP_DIR
    / "HR_Independent_Aggregation_Validation_Runs"
    / INDEPENDENT_RUN_ID
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

RUN_ARCHIVE = (
    BACKUP_DIR
    / "HR_Final_Certification_Runs"
    / RUN_ID
)

CERTIFICATION_DIR = (
    HR_DIR
    / "Certification"
    / RUN_ID
)

ABS_TOLERANCE = 1e-6
REL_TOLERANCE = 1e-12

EXPECTED_VIEWS = 25
EXPECTED_ROWS = 523219
EXPECTED_COLUMNS = 220
EXPECTED_CELLS = 5836328
EXPECTED_NULLS = 309353

EXPECTED_ENTERPRISE_VIEWS = 122
EXPECTED_ENTERPRISE_ROWS = 3107244
EXPECTED_ENTERPRISE_CELLS = 57508607

EXPECTED_SOURCE_TABLES = 85
EXPECTED_SOURCE_ROWS = 2270350

EXPECTED_EXPORT_FILES = 50
EXPECTED_EXPORT_COMPARISONS = 11672656

EXPECTED_RESTRICTED_DATASETS = 15
EXPECTED_RESTRICTED_ROWS = 522961

EXPECTED_INTERNAL_DATASETS = 10
EXPECTED_INTERNAL_ROWS = 258


# ============================================================
# 2. PROTECTED DATABASE REGISTRY
# ============================================================

DATABASES = {
    "Production": (
        DB_DIR / "enterprise_business_health.db",
        "737345E8B2F1A6685F23FF4D57F574AC5841D01B719162131EBF794A8634E0E1"
    ),

    "Finance Development": (
        DEV_DIR / "enterprise_business_health_dev.db",
        "794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0"
    ),

    "Sales Development": (
        DEV_DIR / "enterprise_business_health_sales_dev.db",
        "A5E569601036852E665055562091165D84D2B1209F49572C193BE2F50CB64264"
    ),

    "Procurement Development": (
        DEV_DIR / "enterprise_business_health_procurement_dev.db",
        "E2D785C29B4205FBAD7D4F8521F68DFDAF3723031C245AD96A0D5181FB350B11"
    ),

    "Manufacturing Development": (
        DEV_DIR / "enterprise_business_health_manufacturing_dev.db",
        "DAEE3DECD67A864EF13D3F6343680FD1EF9B25E8B1C42D21FA3A47D2FB55E2A2"
    ),

    "Inventory Development": (
        DEV_DIR / "enterprise_business_health_inventory_dev.db",
        "7E1C3547B4C6C29EB65BFBE1952024FE76359E3EA86CAACA4F6A1BF33341D998"
    ),

    "HR Development": (
        DEV_DIR / "enterprise_business_health_hr_dev.db",
        "737345E8B2F1A6685F23FF4D57F574AC5841D01B719162131EBF794A8634E0E1"
    )
}

EXPECTED_DATABASE_HASHES = {
    name: details[1]
    for name, details in DATABASES.items()
}


# ============================================================
# 3. CERTIFIED HR ANALYTICAL REGISTRY
# ============================================================

# Structure:
# View name: (expected rows, expected columns, analytical key)

REGISTRY = {

    "vw_hr_employee":
        (120, 12, ("EmployeeID",)),

    "vw_hr_cost_center":
        (10, 4, ("CostCenterID",)),

    "vw_hr_workforce_composition":
        (18, 6, ("CostCenterKey", "EmploymentStatusKey")),

    "vw_hr_employment_events":
        (133, 4, ("EmployeeID", "EventType")),

    "vw_hr_shift_definition":
        (4, 11, ("ShiftDefinitionID",)),

    "vw_hr_shift_assignment":
        (76, 8, ("EmployeeShiftAssignmentID",)),

    "vw_hr_shift_roster":
        (53002, 9, ("EmployeeShiftRosterID",)),

    "vw_hr_monthly_schedule":
        (36, 5, ("YearMonth",)),

    "vw_hr_time_clock":
        (52967, 18, ("TimeClockEntryID",)),

    "vw_hr_time_clock_punch":
        (165137, 11, ("TimeClockPunchID",)),

    "vw_hr_punch_reconciliation":
        (52967, 8, ("TimeClockEntryID",)),

    "vw_hr_attendance_exception":
        (18, 12, ("AttendanceExceptionID",)),

    "vw_hr_monthly_attendance":
        (36, 8, ("YearMonth",)),

    "vw_hr_absence":
        (38, 9, ("EmployeeAbsenceID",)),

    "vw_hr_monthly_absence":
        (28, 7, ("YearMonth",)),

    "vw_hr_overtime_approval":
        (18145, 13, ("OvertimeApprovalID",)),

    "vw_hr_monthly_overtime":
        (36, 5, ("YearMonth",)),

    "vw_hr_manufacturing_labor":
        (68859, 11, ("LaborTimeEntryID",)),

    "vw_hr_service_assignment":
        (561, 6, ("ServiceEngagementAssignmentID",)),

    "vw_hr_service_labor":
        (2872, 9, ("ServiceTimeEntryID",)),

    "vw_hr_labor_reconciliation":
        (55099, 12, ("EmployeeID", "WorkDate")),

    "vw_hr_roster_reconciliation":
        (52967, 9, ("TimeClockEntryID",)),

    "vw_hr_cost_center_performance":
        (10, 6, ("CostCenterKey",)),

    "vw_hr_monthly_performance":
        (68, 14, ("YearMonth",)),

    "vw_hr_data_quality":
        (12, 3, ("DiagnosticCode",))
}


# ============================================================
# 4. VALIDATION STORAGE
# ============================================================

CONTROLS = []
EVIDENCE = []
INVENTORY = []
GRAINS = []
RECONCILIATIONS = []
COLUMN_RESULTS = []
FILE_RESULTS = []
DATABASE_RESULTS = []
GOVERNANCE = []
HISTORICAL_RESULTS = []

BEFORE_HASHES = {}
AFTER_HASHES = {}

PROTECTED_FILES = {}

START_TIME = time.perf_counter()

SENTINEL = object()


# ============================================================
# 5. GENERAL UTILITIES
# ============================================================

def log(message):

    timestamp = datetime.now().strftime("%H:%M:%S")

    print(f"[{timestamp}] {message}", flush=True)


def sha256_file(path):

    digest = hashlib.sha256()

    with Path(path).open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def read_json(path):

    with Path(path).open(
        "r",
        encoding="utf-8-sig"
    ) as file:

        return json.load(file)


def write_json(path, data):

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with path.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
            default=str
        )

        file.write("\n")


def write_csv(path, rows, fields):

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields,
            extrasaction="ignore"
        )

        writer.writeheader()
        writer.writerows(rows)


def read_csv(path):

    with Path(path).open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def quote_identifier(value):

    return '"' + value.replace('"', '""') + '"'


def control(category, description, expected, actual):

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

    return passed


def require(category, description, expected, actual):

    if not control(
        category,
        description,
        expected,
        actual
    ):

        raise RuntimeError(
            f"{category}: {description}; "
            f"expected {expected!r}, "
            f"received {actual!r}"
        )


def protect_file(path, expected_hash, category):

    path = Path(path)

    require(
        category,
        f"File exists: {path.name}",
        True,
        path.is_file()
    )

    actual_hash = sha256_file(path)

    require(
        category,
        f"SHA256: {path.name}",
        expected_hash.upper(),
        actual_hash
    )

    PROTECTED_FILES[path] = actual_hash

    EVIDENCE.append({
        "Category": category,
        "File": str(path),
        "Expected_SHA256": expected_hash.upper(),
        "Actual_SHA256": actual_hash,
        "Status": "PASS"
    })

    return actual_hash


def validate_hash_format(value):

    return (
        isinstance(value, str)
        and len(value) == 64
        and all(
            character in "0123456789ABCDEF"
            for character in value.upper()
        )
    )


# ============================================================
# 6. DATABASE PROTECTION
# ============================================================

def check_sidecars(path, phase):

    for suffix in ("-wal", "-shm", "-journal"):

        require(
            "Database Protection",
            f"{phase}: {path.name}{suffix} absent",
            False,
            Path(str(path) + suffix).exists()
        )


def capture_database_hashes():

    for name, (path, expected) in DATABASES.items():

        require(
            "Database Protection",
            f"{name} exists",
            True,
            path.is_file()
        )

        check_sidecars(path, "Before")

        actual = sha256_file(path)

        BEFORE_HASHES[name] = actual

        require(
            "Database Protection",
            f"{name} original fingerprint",
            expected,
            actual
        )

        log(f"{name}: fingerprint PASS")


def verify_database_preservation():

    for name, (path, expected) in DATABASES.items():

        before = BEFORE_HASHES.get(name)

        after = (
            sha256_file(path)
            if path.is_file()
            else None
        )

        AFTER_HASHES[name] = after

        assessed = before is not None and after is not None

        unchanged = (
            before == after
            if assessed
            else None
        )

        DATABASE_RESULTS.append({
            "Database": name,
            "SHA256_Before": before,
            "SHA256_After": after,
            "Expected_SHA256": expected,
            "Preservation_Assessed": assessed,
            "Unchanged": unchanged
        })

        control(
            "Database Preservation",
            f"{name}: expected final fingerprint",
            expected,
            after
        )

        control(
            "Database Preservation",
            f"{name}: unchanged",
            True,
            unchanged
        )

        for suffix in ("-wal", "-shm", "-journal"):

            control(
                "Database Preservation",
                f"{name}: final {suffix} absent",
                False,
                Path(str(path) + suffix).exists()
            )


def connect_read_only(path):

    uri = Path(path).resolve().as_uri() + "?mode=ro"

    connection = sqlite3.connect(
        uri,
        uri=True,
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA query_only = ON")

    require(
        "Database Protection",
        f"Query-only enabled: {Path(path).name}",
        1,
        connection.execute(
            "PRAGMA query_only"
        ).fetchone()[0]
    )

    return connection


def verify_integrity(connection, name):

    integrity = [
        row[0]
        for row in connection.execute(
            "PRAGMA integrity_check"
        )
    ]

    require(
        "Database Integrity",
        f"{name}: integrity check",
        ["ok"],
        integrity
    )

    foreign_key_violations = sum(
        1 for _ in connection.execute(
            "PRAGMA foreign_key_check"
        )
    )

    require(
        "Database Integrity",
        f"{name}: foreign key violations",
        0,
        foreign_key_violations
    )


# ============================================================
# 7. HISTORICAL CERTIFICATION CHAIN
# ============================================================

def verify_archive(
    archive,
    summary_number,
    expected_hash,
    expected_run,
    expected_script,
    expected_report_count,
    expected_fields
):

    archive = Path(archive)

    candidates = sorted(
        archive.glob(f"{summary_number}_*.json")
    )

    require(
        "Historical Evidence",
        f"Unique summary for Script {expected_script}",
        1,
        len(candidates)
    )

    summary_path = candidates[0]

    protect_file(
        summary_path,
        expected_hash,
        "Historical Evidence"
    )

    summary = read_json(summary_path)

    require(
        "Historical Evidence",
        f"Script {expected_script}: run ID",
        expected_run,
        summary.get("Run_ID")
    )

    require(
        "Historical Evidence",
        f"Script {expected_script}: script identifier",
        expected_script,
        str(summary.get("Script"))
    )

    require(
        "Historical Evidence",
        f"Script {expected_script}: execution error",
        None,
        summary.get("Execution_Error")
    )

    for field, expected in expected_fields.items():

        require(
            "Historical Evidence",
            f"Script {expected_script}: {field}",
            expected,
            summary.get(field)
        )

    manifest = summary.get("Report_SHA256")

    require(
        "Historical Evidence",
        f"Script {expected_script}: manifest exists",
        True,
        isinstance(manifest, dict)
    )

    require(
        "Historical Evidence",
        f"Script {expected_script}: report count",
        expected_report_count,
        len(manifest)
    )

    for filename, fingerprint in manifest.items():

        require(
            "Historical Evidence",
            f"Safe report filename: {filename}",
            filename,
            Path(filename).name
        )

        require(
            "Historical Evidence",
            f"Valid fingerprint: {filename}",
            True,
            validate_hash_format(fingerprint)
        )

        protect_file(
            archive / filename,
            fingerprint,
            "Historical Evidence"
        )

    HISTORICAL_RESULTS.append({
        "Script": expected_script,
        "Run_ID": expected_run,
        "Summary_SHA256": expected_hash,
        "Supporting_Reports": len(manifest),
        "Status": "PASS"
    })

    log(
        f"Script {expected_script}: "
        f"summary and {len(manifest)} reports verified."
    )

    return summary


def verify_historical_chain():

    export_summary = verify_archive(
        EXPORT_ARCHIVE,
        "858",
        PREVIOUS_SUMMARY_SHA256,
        PREVIOUS_RUN_ID,
        "43",
        11,
        {
            "Controls_Assessed": 1466,
            "Controls_Passed": 1466,
            "Controls_Failed": 0,
            "HR_Datasets_Reconciled": 25,
            "HR_Analytical_Rows": EXPECTED_ROWS,
            "HR_Analytical_Columns": EXPECTED_COLUMNS,
            "HR_Analytical_Cells": EXPECTED_CELLS,
            "Analytical_Grains_Validated": 25,
            "Physical_Dataset_Files": 50,
            "CSV_Cell_Differences": 0,
            "JSONL_Cell_Differences": 0,
            "Total_Export_Cell_Comparisons":
                EXPECTED_EXPORT_COMPARISONS,
            "Source_Null_Values": EXPECTED_NULLS,
            "CSV_Null_Values": EXPECTED_NULLS,
            "JSONL_Null_Values": EXPECTED_NULLS,
            "Restricted_Datasets": 15,
            "Internal_Datasets": 10,
            "All_Databases_Unchanged": True,
            "Public_Release_Approved": False,
            "Business_KPIs_Certified": 0,
            "HR_Analytical_Export_Passed": True,
            "Ready_For_Script_44": True
        }
    )

    require(
        "Historical Chain",
        "Script 43 links to successful Script 42",
        NUMERICAL_SUMMARY_SHA256,
        export_summary.get(
            "Previous_Numerical_Certification_Summary_SHA256"
        )
    )

    numerical_summary = verify_archive(
        NUMERICAL_ARCHIVE,
        "846",
        NUMERICAL_SUMMARY_SHA256,
        NUMERICAL_RUN_ID,
        "42",
        10,
        {
            "Controls_Failed": 0,
            "HR_Analytical_Rows": EXPECTED_ROWS,
            "HR_Analytical_Columns": EXPECTED_COLUMNS,
            "HR_Analytical_Cells": EXPECTED_CELLS,
            "Numerical_Fields_Registered": 76,
            "Numerical_Fields_Assessed": 76,
            "Invalid_Numerical_Values": 0,
            "Formula_Differences": 0,
            "Aggregation_Differences": 0,
            "All_Databases_Unchanged": True,
            "Registered_Numerical_Field_Certification_Passed":
                True,
            "Final_Aggregation_Certification_Completed":
                True,
            "HR_Numerical_Aggregation_Certification_Passed":
                True,
            "Ready_For_Script_43": True
        }
    )

    require(
        "Historical Chain",
        "Script 42 links to successful promotion",
        PROMOTION_SUMMARY_SHA256,
        numerical_summary.get(
            "Previous_Promotion_Summary_SHA256"
        )
    )

    require(
        "Historical Chain",
        "Script 42 links to independent validation",
        INDEPENDENT_SUMMARY_SHA256,
        numerical_summary.get(
            "Independent_Validation_Summary_SHA256"
        )
    )

    promotion_summary = verify_archive(
        PROMOTION_ARCHIVE,
        "835",
        PROMOTION_SUMMARY_SHA256,
        PROMOTION_RUN_ID,
        "41D",
        8,
        {
            "Controls_Assessed": 716,
            "Controls_Passed": 716,
            "Controls_Failed": 0,
            "Source_And_Audit_Tables_Preserved": 85,
            "Source_And_Audit_Rows_Preserved": 2270350,
            "HR_Views_Promoted": 25,
            "HR_Analytical_Rows": EXPECTED_ROWS,
            "HR_Analytical_Columns": EXPECTED_COLUMNS,
            "HR_Analytical_Cells": EXPECTED_CELLS,
            "Total_Enterprise_Views": 122,
            "Production_Backup_Created": True,
            "Rollback_Required": False,
            "HR_Production_Promotion_Passed": True,
            "Production_Database_Promoted": True,
            "Ready_For_Script_42": True
        }
    )

    require(
        "Historical Chain",
        "Promotion links to independent validation",
        INDEPENDENT_SUMMARY_SHA256,
        promotion_summary.get(
            "Previous_Validation_Summary_SHA256"
        )
    )

    independent_summary = verify_archive(
        INDEPENDENT_ARCHIVE,
        "821",
        INDEPENDENT_SUMMARY_SHA256,
        INDEPENDENT_RUN_ID,
        "41C2",
        8,
        {
            "Controls_Failed": 0,
            "Combined_Independent_Controls": 1594,
            "Combined_Validated_Views": 25,
            "Combined_Validated_Columns": 220,
            "Combined_Analytical_Rows": EXPECTED_ROWS,
            "Combined_Cell_Comparisons": EXPECTED_CELLS,
            "Combined_Cell_Differences": 0,
            "Full_Independent_View_Coverage": True,
            "Full_Independent_Column_Coverage": True,
            "All_Databases_Unchanged": True,
            "HR_Independent_Validation_Passed": True,
            "Ready_For_Script_41D": True
        }
    )

    protect_file(
        PROMOTION_ARCHIVE
        / "enterprise_business_health_pre_hr.db",
        EXPECTED_DATABASE_HASHES["Inventory Development"],
        "Recovery Backup"
    )

    return {
        "Export": export_summary,
        "Numerical": numerical_summary,
        "Promotion": promotion_summary,
        "Independent": independent_summary
    }


# ============================================================
# 8. ANALYTICAL REGISTRY VALIDATION
# ============================================================

def validate_registry():

    require(
        "Registry",
        "Registered HR views",
        EXPECTED_VIEWS,
        len(REGISTRY)
    )

    require(
        "Registry",
        "Registered rows",
        EXPECTED_ROWS,
        sum(value[0] for value in REGISTRY.values())
    )

    require(
        "Registry",
        "Registered columns",
        EXPECTED_COLUMNS,
        sum(value[1] for value in REGISTRY.values())
    )

    require(
        "Registry",
        "Registered cells",
        EXPECTED_CELLS,
        sum(
            value[0] * value[1]
            for value in REGISTRY.values()
        )
    )


# ============================================================
# 9. ENTERPRISE INVENTORY
# ============================================================

def verify_enterprise_inventory(connection):

    tables = [
        row[0]
        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """)
    ]

    views = [
        row[0]
        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
            ORDER BY name
        """)
    ]

    require(
        "Enterprise Inventory",
        "Source and audit tables",
        EXPECTED_SOURCE_TABLES,
        len(tables)
    )

    require(
        "Enterprise Inventory",
        "Enterprise analytical views",
        EXPECTED_ENTERPRISE_VIEWS,
        len(views)
    )

    hr_views = sorted(
        name for name in views
        if name.startswith("vw_hr_")
    )

    require(
        "Enterprise Inventory",
        "Exact HR view registry",
        sorted(REGISTRY),
        hr_views
    )

    total_source_rows = 0

    for table in tables:

        count = connection.execute(
            f"SELECT COUNT(*) FROM "
            f"{quote_identifier(table)}"
        ).fetchone()[0]

        total_source_rows += count

    require(
        "Enterprise Inventory",
        "Source and audit rows",
        EXPECTED_SOURCE_ROWS,
        total_source_rows
    )

    total_rows = 0
    total_cells = 0

    for view in views:

        identifier = quote_identifier(view)

        cursor = connection.execute(
            f"SELECT * FROM {identifier} LIMIT 0"
        )

        columns = len(cursor.description)

        rows = connection.execute(
            f"SELECT COUNT(*) FROM {identifier}"
        ).fetchone()[0]

        total_rows += rows
        total_cells += rows * columns

    require(
        "Enterprise Inventory",
        "Enterprise analytical rows",
        EXPECTED_ENTERPRISE_ROWS,
        total_rows
    )

    require(
        "Enterprise Inventory",
        "Enterprise analytical cells",
        EXPECTED_ENTERPRISE_CELLS,
        total_cells
    )

    return {
        "Source_And_Audit_Tables": len(tables),
        "Source_And_Audit_Rows": total_source_rows,
        "Total_Enterprise_Views": len(views),
        "Total_Enterprise_Analytical_Rows": total_rows,
        "Total_Enterprise_Analytical_Cells": total_cells
    }


# ============================================================
# 10. EXPORT MANIFEST VERIFICATION
# ============================================================

def normalize_header(value):

    return "".join(
        character.lower()
        for character in str(value)
        if character.isalnum()
    )


def get_manifest_value(row, aliases):

    normalized = {
        normalize_header(key): value
        for key, value in row.items()
    }

    for alias in aliases:

        value = normalized.get(
            normalize_header(alias)
        )

        if value is not None and str(value).strip():

            return str(value).strip()

    return None


def resolve_export_path(recorded_path):

    normalized = recorded_path.replace("\\", "/")

    candidate = Path(recorded_path)

    if candidate.is_absolute():

        resolved = candidate.resolve()

        if resolved.is_relative_to(EXPORT_DIR.resolve()):

            return resolved

    candidate = EXPORT_DIR / normalized

    if (
        candidate.is_file()
        and candidate.resolve().is_relative_to(
            EXPORT_DIR.resolve()
        )
    ):

        return candidate.resolve()

    basename = normalized.split("/")[-1]

    matches = [
        path.resolve()
        for path in EXPORT_DIR.rglob(basename)
        if path.is_file()
        and path.resolve().is_relative_to(
            EXPORT_DIR.resolve()
        )
    ]

    require(
        "Export Manifest",
        f"Unique published file: {basename}",
        1,
        len(matches)
    )

    return matches[0]


def verify_export_manifest():

    manifest_path = (
        EXPORT_ARCHIVE
        / "853_hr_export_file_manifest.csv"
    )

    records = read_csv(manifest_path)

    require(
        "Export Manifest",
        "Manifest contains records",
        True,
        bool(records)
    )

    dataset_files = {}

    for record in records:

        recorded_path = get_manifest_value(
            record,
            (
                "Relative_Path",
                "Relative_File_Path",
                "File_Relative_Path",
                "File_Path",
                "File",
                "Filename",
                "File_Name",
                "Path",
                "Published_Path",
                "Export_Path"
            )
        )

        fingerprint = get_manifest_value(
            record,
            (
                "SHA256",
                "SHA_256",
                "File_SHA256",
                "Actual_SHA256",
                "Expected_SHA256",
                "SHA256_Hash",
                "Fingerprint"
            )
        )

        require(
            "Export Manifest",
            "Manifest path is available",
            True,
            recorded_path is not None
        )

        require(
            "Export Manifest",
            "Manifest fingerprint is valid",
            True,
            validate_hash_format(fingerprint)
        )

        path = resolve_export_path(recorded_path)

        require(
            "Export Manifest",
            f"File is inside export directory: {path.name}",
            True,
            path.is_relative_to(EXPORT_DIR.resolve())
        )

        actual_hash = protect_file(
            path,
            fingerprint,
            "Published Export"
        )

        if path.suffix.lower() not in (".csv", ".jsonl"):

            continue

        view = get_manifest_value(
            record,
            (
                "View",
                "View_Name",
                "Dataset",
                "Dataset_Name",
                "Source_View"
            )
        )

        if view not in REGISTRY:

            matches = [
                name for name in REGISTRY
                if path.stem == name
                or path.stem == name.removeprefix("vw_")
            ]

            if len(matches) != 1:

                # Documentation files are protected,
                # but are not analytical datasets.
                continue

            view = matches[0]

        file_format = path.suffix.lower().lstrip(".")

        key = (view, file_format)

        require(
            "Export Manifest",
            f"Unique dataset-format pair: {key}",
            False,
            key in dataset_files
        )

        dataset_files[key] = path

        FILE_RESULTS.append({
            "View": view,
            "Format": file_format,
            "Relative_Path": str(
                path.relative_to(EXPORT_DIR.resolve())
            ),
            "Bytes": path.stat().st_size,
            "SHA256": actual_hash,
            "Status": "PASS"
        })

    expected_pairs = sorted(
        (view, file_format)
        for view in REGISTRY
        for file_format in ("csv", "jsonl")
    )

    require(
        "Export Manifest",
        "Exact dataset-format coverage",
        expected_pairs,
        sorted(dataset_files)
    )

    require(
        "Export Manifest",
        "Physical analytical dataset files",
        EXPECTED_EXPORT_FILES,
        len(dataset_files)
    )

    return dataset_files


# ============================================================
# 11. NUMERICAL AND TEXT COMPARISON
# ============================================================

def numeric_equal(expected, actual):

    try:

        left = Decimal(str(expected))
        right = Decimal(str(actual))

        if not left.is_finite() or not right.is_finite():

            return False

        if isinstance(expected, int):

            return left == right

        difference = abs(left - right)

        tolerance = max(
            Decimal(str(ABS_TOLERANCE)),
            Decimal(str(REL_TOLERANCE))
            * max(abs(left), abs(right))
        )

        return difference <= tolerance

    except (
        InvalidOperation,
        TypeError,
        ValueError
    ):

        return False


def json_value_equal(expected, actual):

    if expected is None:

        return actual is None

    if isinstance(expected, str):

        return (
            isinstance(actual, str)
            and expected == actual
        )

    if isinstance(expected, (int, float)):

        return (
            isinstance(actual, (int, float))
            and not isinstance(actual, bool)
            and numeric_equal(expected, actual)
        )

    return (
        type(expected) is type(actual)
        and expected == actual
    )


def csv_value_equal(expected, actual):

    if expected is None:

        return actual in (
            "",
            r"\N",
            "__NULL__",
            "<NULL>",
            "NULL"
        )

    if isinstance(expected, str):

        return expected == actual

    if isinstance(expected, (int, float)):

        return numeric_equal(expected, actual)

    return str(expected) == actual


# ============================================================
# 12. EXPORT RECONCILIATION
# ============================================================

def jsonl_records(file):

    for line in file:

        if not line.strip():

            raise RuntimeError(
                "Unexpected blank JSONL record."
            )

        record = json.loads(line)

        if not isinstance(record, dict):

            raise RuntimeError(
                "JSONL record is not an object."
            )

        yield record


def reconcile_dataset(connection, view, dataset_files):

    expected_rows, expected_columns, keys = REGISTRY[view]

    identifier = quote_identifier(view)

    cursor = connection.execute(
        f"SELECT * FROM {identifier} LIMIT 0"
    )

    columns = [
        item[0]
        for item in cursor.description
    ]

    require(
        "Dataset Schema",
        f"{view}: column count",
        expected_columns,
        len(columns)
    )

    for key in keys:

        require(
            "Dataset Schema",
            f"{view}: key exists: {key}",
            True,
            key in columns
        )

    order_by = ", ".join(
        quote_identifier(key)
        for key in keys
    )

    csv_path = dataset_files[(view, "csv")]
    jsonl_path = dataset_files[(view, "jsonl")]

    csv_class = [
        part.lower()
        for part in csv_path.parts
    ]

    json_class = [
        part.lower()
        for part in jsonl_path.parts
    ]

    restricted = "restricted" in csv_class
    internal = "internal" in csv_class

    require(
        "Dataset Governance",
        f"{view}: valid access classification",
        True,
        restricted != internal
    )

    require(
        "Dataset Governance",
        f"{view}: matching access classification",
        restricted,
        "restricted" in json_class
    )

    require(
        "Dataset Governance",
        f"{view}: matching internal classification",
        internal,
        "internal" in json_class
    )

    classification = (
        "Restricted" if restricted else "Internal"
    )

    source_rows = {}

    source_nulls = 0
    null_keys = 0
    duplicate_keys = 0

    for row in connection.execute(
        f"SELECT * FROM {identifier} "
        f"ORDER BY {order_by}"
    ):

        record = dict(row)

        key = tuple(
            record[name] for name in keys
        )

        if any(
            value is None
            or (
                isinstance(value, str)
                and not value.strip()
            )
            for value in key
        ):

            null_keys += 1

        if key in source_rows:

            duplicate_keys += 1

        source_rows[key] = record

        source_nulls += sum(
            value is None
            for value in record.values()
        )

    require(
        "Analytical Grain",
        f"{view}: null key rows",
        0,
        null_keys
    )

    require(
        "Analytical Grain",
        f"{view}: duplicate key rows",
        0,
        duplicate_keys
    )

    require(
        "Dataset Inventory",
        f"{view}: source rows",
        expected_rows,
        len(source_rows)
    )

    column_stats = {
        column: {
            "Source_Nulls": 0,
            "CSV_Nulls": 0,
            "JSONL_Nulls": 0,
            "CSV_Comparisons": 0,
            "JSONL_Comparisons": 0,
            "CSV_Differences": 0,
            "JSONL_Differences": 0
        }
        for column in columns
    }

    csv_seen = set()
    json_seen = set()

    csv_duplicates = 0
    json_duplicates = 0

    csv_unexpected = 0
    json_unexpected = 0

    csv_count = 0
    json_count = 0

    # Build a text representation of the source keys
    # for matching CSV records without changing SQL types.

    csv_key_map = {}

    for key in source_rows:

        text_key = tuple(
            str(value) for value in key
        )

        require_collision = (
            text_key in csv_key_map
            and csv_key_map[text_key] != key
        )

        if require_collision:

            raise RuntimeError(
                f"{view}: CSV key representation collision."
            )

        csv_key_map[text_key] = key

    with csv_path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        require(
            "Export Schema",
            f"{view}: CSV column names and order",
            columns,
            reader.fieldnames
        )

        for record in reader:

            csv_count += 1

            if (
                None in record
                or any(value is None for value in record.values())
            ):

                raise RuntimeError(
                    f"{view}: malformed CSV row."
                )

            text_key = tuple(
                record[name] for name in keys
            )

            key = csv_key_map.get(text_key)

            if key is None:

                csv_unexpected += 1
                continue

            if key in csv_seen:

                csv_duplicates += 1
                continue

            csv_seen.add(key)

            expected_record = source_rows[key]

            for column in columns:

                expected = expected_record[column]
                actual = record[column]

                stats = column_stats[column]

                stats["CSV_Comparisons"] += 1

                matched = csv_value_equal(
                    expected,
                    actual
                )

                if expected is None:

                    stats["Source_Nulls"] += 1

                    if matched:

                        stats["CSV_Nulls"] += 1

                if not matched:

                    stats["CSV_Differences"] += 1

    with jsonl_path.open(
        "r",
        encoding="utf-8-sig"
    ) as file:

        for record in jsonl_records(file):

            json_count += 1

            if set(record) != set(columns):

                raise RuntimeError(
                    f"{view}: JSONL schema mismatch."
                )

            key = tuple(
                record[name] for name in keys
            )

            if key not in source_rows:

                json_unexpected += 1
                continue

            if key in json_seen:

                json_duplicates += 1
                continue

            json_seen.add(key)

            expected_record = source_rows[key]

            for column in columns:

                expected = expected_record[column]
                actual = record[column]

                stats = column_stats[column]

                stats["JSONL_Comparisons"] += 1

                if actual is None:

                    stats["JSONL_Nulls"] += 1

                if not json_value_equal(
                    expected,
                    actual
                ):

                    stats["JSONL_Differences"] += 1

    csv_missing = len(
        set(source_rows) - csv_seen
    )

    json_missing = len(
        set(source_rows) - json_seen
    )

    totals = Counter()

    for column, stats in column_stats.items():

        totals.update(stats)

        for file_format in ("CSV", "JSONL"):

            control(
                "Column Reconciliation",
                f"{view}.{column}: "
                f"{file_format} comparisons",
                expected_rows,
                stats[f"{file_format}_Comparisons"]
            )

            control(
                "Column Reconciliation",
                f"{view}.{column}: "
                f"{file_format} differences",
                0,
                stats[f"{file_format}_Differences"]
            )

            control(
                "Column Reconciliation",
                f"{view}.{column}: "
                f"{file_format} null preservation",
                stats["Source_Nulls"],
                stats[f"{file_format}_Nulls"]
            )

        COLUMN_RESULTS.append({
            "View": view,
            "Column": column,
            **stats,
            "Status": (
                "PASS"
                if (
                    stats["CSV_Differences"] == 0
                    and stats["JSONL_Differences"] == 0
                    and stats["CSV_Comparisons"] == expected_rows
                    and stats["JSONL_Comparisons"] == expected_rows
                    and stats["Source_Nulls"] == stats["CSV_Nulls"]
                    and stats["Source_Nulls"] == stats["JSONL_Nulls"]
                )
                else "FAIL"
            )
        })

    checks = {
        "CSV_Rows": (expected_rows, csv_count),
        "JSONL_Rows": (expected_rows, json_count),
        "CSV_Missing_Rows": (0, csv_missing),
        "JSONL_Missing_Rows": (0, json_missing),
        "CSV_Unexpected_Rows": (0, csv_unexpected),
        "JSONL_Unexpected_Rows": (0, json_unexpected),
        "CSV_Duplicate_Rows": (0, csv_duplicates),
        "JSONL_Duplicate_Rows": (0, json_duplicates),
        "CSV_Comparisons": (
            expected_rows * expected_columns,
            totals["CSV_Comparisons"]
        ),
        "JSONL_Comparisons": (
            expected_rows * expected_columns,
            totals["JSONL_Comparisons"]
        ),
        "CSV_Differences": (
            0,
            totals["CSV_Differences"]
        ),
        "JSONL_Differences": (
            0,
            totals["JSONL_Differences"]
        ),
        "Source_Nulls": (
            source_nulls,
            totals["Source_Nulls"]
        ),
        "CSV_Nulls": (
            source_nulls,
            totals["CSV_Nulls"]
        ),
        "JSONL_Nulls": (
            source_nulls,
            totals["JSONL_Nulls"]
        )
    }

    outcomes = []

    for description, (expected, actual) in checks.items():

        outcomes.append(
            control(
                "Dataset Reconciliation",
                f"{view}: {description}",
                expected,
                actual
            )
        )

    status = (
        "PASS" if all(outcomes) else "FAIL"
    )

    INVENTORY.append({
        "View": view,
        "Rows": expected_rows,
        "Columns": expected_columns,
        "Cells": expected_rows * expected_columns,
        "Analytical_Key": "|".join(keys),
        "Access_Classification": classification,
        "Public_Release_Approved": False,
        "Status": status
    })

    GRAINS.append({
        "View": view,
        "Analytical_Key": "|".join(keys),
        "Rows": len(source_rows),
        "Null_Key_Rows": null_keys,
        "Duplicate_Key_Rows": duplicate_keys,
        "Status": "PASS"
    })

    RECONCILIATIONS.append({
        "View": view,
        "Rows": expected_rows,
        "Columns": expected_columns,
        "Source_Nulls": source_nulls,
        "CSV_Rows": csv_count,
        "JSONL_Rows": json_count,
        "CSV_Comparisons": totals["CSV_Comparisons"],
        "JSONL_Comparisons": totals["JSONL_Comparisons"],
        "CSV_Differences": totals["CSV_Differences"],
        "JSONL_Differences": totals["JSONL_Differences"],
        "CSV_Nulls": totals["CSV_Nulls"],
        "JSONL_Nulls": totals["JSONL_Nulls"],
        "CSV_Missing_Rows": csv_missing,
        "JSONL_Missing_Rows": json_missing,
        "CSV_Unexpected_Rows": csv_unexpected,
        "JSONL_Unexpected_Rows": json_unexpected,
        "CSV_Duplicate_Rows": csv_duplicates,
        "JSONL_Duplicate_Rows": json_duplicates,
        "Status": status
    })

    log(
        f"{view}: {expected_rows:,} rows; "
        f"{expected_rows * expected_columns:,} "
        f"cells per format; {status}"
    )


# ============================================================
# 13. GOVERNANCE AND CERTIFICATION BOUNDARIES
# ============================================================

def document_governance():

    rules = [

        (
            "Technical Scope",
            "Certification applies to the pinned HR analytical snapshot.",
            "ENFORCED"
        ),

        (
            "Database Protection",
            "Production and development databases remain read-only.",
            "ENFORCED"
        ),

        (
            "Historical Evidence",
            "Successful validation evidence must retain its original SHA256.",
            "ENFORCED"
        ),

        (
            "Source Data",
            "No source records may be changed by this certification.",
            "ENFORCED"
        ),

        (
            "SQL Definitions",
            "No analytical SQL definitions may be modified.",
            "ENFORCED"
        ),

        (
            "Analytical Grain",
            "Every HR dataset must preserve its registered analytical key.",
            "ENFORCED"
        ),

        (
            "Missing Values",
            "SQL NULL and numeric zero must not be treated as equivalent.",
            "ENFORCED"
        ),

        (
            "Numerical Precision",
            "Absolute tolerance is 1e-6 and relative tolerance is 1e-12.",
            "ENFORCED"
        ),

        (
            "Monetary Scope",
            "Monetary certification is not applicable to the HR analytical registry.",
            "NOT_APPLICABLE"
        ),

        (
            "Employee Privacy",
            "Employee-level analytical datasets remain restricted.",
            "RESTRICTED"
        ),

        (
            "Access Permissions",
            "Operating-system access permissions have not been independently verified.",
            "PENDING"
        ),

        (
            "Public Release",
            "No HR analytical dataset is approved for public release.",
            "NOT_APPROVED"
        ),

        (
            "GitHub",
            "Restricted and internal HR data must not be published to GitHub.",
            "RESTRICTED"
        ),

        (
            "Management Hierarchy",
            "Recorded manager relationships are not approved as an authoritative hierarchy.",
            "PENDING"
        ),

        (
            "Historical Headcount",
            "Historical workforce completeness has not been confirmed.",
            "PENDING"
        ),

        (
            "Employment Status",
            "Recorded employment status requires business interpretation.",
            "PENDING"
        ),

        (
            "Workforce Hours",
            "Clock, manufacturing and service hours must not be blindly combined.",
            "PENDING"
        ),

        (
            "Turnover",
            "Workforce turnover is not business-certified.",
            "NOT_APPROVED"
        ),

        (
            "Absence Rate",
            "Absence-rate denominator and eligibility require approval.",
            "NOT_APPROVED"
        ),

        (
            "Overtime Rate",
            "Overtime-rate denominator and eligibility require approval.",
            "NOT_APPROVED"
        ),

        (
            "Workforce Utilization",
            "Workforce utilization is not business-certified.",
            "NOT_APPROVED"
        ),

        (
            "Compensation",
            "Payroll and compensation require separate technical assessment.",
            "PENDING"
        ),

        (
            "Currency",
            "Enterprise currency remains unconfirmed.",
            "PENDING"
        ),

        (
            "Business Relationships",
            "Technical matching does not constitute business relationship approval.",
            "NOT_APPROVED"
        ),

        (
            "Foreign Keys",
            "No new physical foreign keys are authorized.",
            "ENFORCED"
        ),

        (
            "Business KPIs",
            "No HR business KPI is approved by technical certification.",
            "NOT_APPROVED"
        ),

        (
            "Semantic Model",
            "Certified datasets may enter controlled semantic-model development.",
            "CONDITIONAL"
        ),

        (
            "Business Approval",
            "Business approval remains a separate governance stage.",
            "PENDING"
        ),

        (
            "Data Refresh",
            "A changed database or export fingerprint requires recertification.",
            "ENFORCED"
        ),

        (
            "Enterprise Integration",
            "Integration must preserve departmental grain and privacy boundaries.",
            "CONDITIONAL"
        )
    ]

    for index, (area, rule, status) in enumerate(
        rules,
        start=1
    ):

        GOVERNANCE.append({
            "Rule_ID": f"HR_CERT_{index:03d}",
            "Area": area,
            "Rule": rule,
            "Status": status,
            "Business_Approval": False
        })


# ============================================================
# 14. CONSOLIDATED VALIDATION
# ============================================================

def consolidate_results():

    totals = {
        "HR_Datasets_Reconciled": sum(
            row["Status"] == "PASS"
            for row in RECONCILIATIONS
        ),

        "HR_Analytical_Rows": sum(
            row["Rows"] for row in INVENTORY
        ),

        "HR_Analytical_Columns": sum(
            row["Columns"] for row in INVENTORY
        ),

        "HR_Analytical_Cells": sum(
            row["Cells"] for row in INVENTORY
        ),

        "Analytical_Grains_Validated": sum(
            row["Status"] == "PASS"
            for row in GRAINS
        ),

        "Null_Analytical_Key_Rows": sum(
            row["Null_Key_Rows"] for row in GRAINS
        ),

        "Duplicate_Analytical_Key_Rows": sum(
            row["Duplicate_Key_Rows"] for row in GRAINS
        ),

        "Physical_Dataset_Files": len(FILE_RESULTS),

        "CSV_Cell_Comparisons": sum(
            row["CSV_Comparisons"]
            for row in RECONCILIATIONS
        ),

        "JSONL_Cell_Comparisons": sum(
            row["JSONL_Comparisons"]
            for row in RECONCILIATIONS
        ),

        "CSV_Cell_Differences": sum(
            row["CSV_Differences"]
            for row in RECONCILIATIONS
        ),

        "JSONL_Cell_Differences": sum(
            row["JSONL_Differences"]
            for row in RECONCILIATIONS
        ),

        "Source_Null_Values": sum(
            row["Source_Nulls"]
            for row in RECONCILIATIONS
        ),

        "CSV_Null_Values": sum(
            row["CSV_Nulls"]
            for row in RECONCILIATIONS
        ),

        "JSONL_Null_Values": sum(
            row["JSONL_Nulls"]
            for row in RECONCILIATIONS
        ),

        "Column_Reconciliations": len(COLUMN_RESULTS),

        "Validated_Columns": sum(
            row["Status"] == "PASS"
            for row in COLUMN_RESULTS
        ),

        "Restricted_Datasets": sum(
            row["Access_Classification"] == "Restricted"
            for row in INVENTORY
        ),

        "Restricted_Analytical_Rows": sum(
            row["Rows"]
            for row in INVENTORY
            if row["Access_Classification"] == "Restricted"
        ),

        "Internal_Datasets": sum(
            row["Access_Classification"] == "Internal"
            for row in INVENTORY
        ),

        "Internal_Analytical_Rows": sum(
            row["Rows"]
            for row in INVENTORY
            if row["Access_Classification"] == "Internal"
        ),

        "Governance_Rules": len(GOVERNANCE)
    }

    totals["Total_Export_Cell_Comparisons"] = (
        totals["CSV_Cell_Comparisons"]
        + totals["JSONL_Cell_Comparisons"]
    )

    expected_totals = {

        "HR_Datasets_Reconciled": 25,
        "HR_Analytical_Rows": EXPECTED_ROWS,
        "HR_Analytical_Columns": EXPECTED_COLUMNS,
        "HR_Analytical_Cells": EXPECTED_CELLS,
        "Analytical_Grains_Validated": 25,
        "Null_Analytical_Key_Rows": 0,
        "Duplicate_Analytical_Key_Rows": 0,
        "Physical_Dataset_Files": 50,
        "CSV_Cell_Comparisons": EXPECTED_CELLS,
        "JSONL_Cell_Comparisons": EXPECTED_CELLS,
        "Total_Export_Cell_Comparisons":
            EXPECTED_EXPORT_COMPARISONS,
        "CSV_Cell_Differences": 0,
        "JSONL_Cell_Differences": 0,
        "Source_Null_Values": EXPECTED_NULLS,
        "CSV_Null_Values": EXPECTED_NULLS,
        "JSONL_Null_Values": EXPECTED_NULLS,
        "Column_Reconciliations": 220,
        "Validated_Columns": 220,
        "Restricted_Datasets": 15,
        "Restricted_Analytical_Rows": 522961,
        "Internal_Datasets": 10,
        "Internal_Analytical_Rows": 258,
        "Governance_Rules": 30
    }

    for field, expected in expected_totals.items():

        control(
            "Consolidated Certification",
            field,
            expected,
            totals[field]
        )

    return totals


# ============================================================
# 15. HISTORICAL AND EXPORT FILE PRESERVATION
# ============================================================

def verify_file_preservation():

    preserved = 0

    for path, expected_hash in PROTECTED_FILES.items():

        actual_hash = (
            sha256_file(path)
            if path.is_file()
            else None
        )

        passed = control(
            "Evidence Preservation",
            f"Unchanged: {path.name}",
            expected_hash,
            actual_hash
        )

        if passed:

            preserved += 1

    return preserved


# ============================================================
# 16. CERTIFICATION REPORT GENERATION
# ============================================================

def generate_reports():

    specifications = [

        (
            "859_hr_final_certification_evidence.csv",
            EVIDENCE,
            [
                "Category", "File",
                "Expected_SHA256",
                "Actual_SHA256", "Status"
            ]
        ),

        (
            "860_hr_final_certified_inventory.csv",
            INVENTORY,
            [
                "View", "Rows", "Columns", "Cells",
                "Analytical_Key",
                "Access_Classification",
                "Public_Release_Approved", "Status"
            ]
        ),

        (
            "861_hr_final_grain_certification.csv",
            GRAINS,
            [
                "View", "Analytical_Key", "Rows",
                "Null_Key_Rows",
                "Duplicate_Key_Rows", "Status"
            ]
        ),

        (
            "862_hr_final_export_reconciliation.csv",
            RECONCILIATIONS,
            [
                "View", "Rows", "Columns",
                "Source_Nulls",
                "CSV_Rows", "JSONL_Rows",
                "CSV_Comparisons",
                "JSONL_Comparisons",
                "CSV_Differences",
                "JSONL_Differences",
                "CSV_Nulls", "JSONL_Nulls",
                "CSV_Missing_Rows",
                "JSONL_Missing_Rows",
                "CSV_Unexpected_Rows",
                "JSONL_Unexpected_Rows",
                "CSV_Duplicate_Rows",
                "JSONL_Duplicate_Rows",
                "Status"
            ]
        ),

        (
            "863_hr_final_column_reconciliation.csv",
            COLUMN_RESULTS,
            [
                "View", "Column",
                "Source_Nulls",
                "CSV_Nulls", "JSONL_Nulls",
                "CSV_Comparisons",
                "JSONL_Comparisons",
                "CSV_Differences",
                "JSONL_Differences",
                "Status"
            ]
        ),

        (
            "864_hr_final_export_file_manifest.csv",
            FILE_RESULTS,
            [
                "View", "Format",
                "Relative_Path",
                "Bytes", "SHA256", "Status"
            ]
        ),

        (
            "865_hr_final_historical_certification.csv",
            HISTORICAL_RESULTS,
            [
                "Script", "Run_ID",
                "Summary_SHA256",
                "Supporting_Reports", "Status"
            ]
        ),

        (
            "866_hr_final_governance.csv",
            GOVERNANCE,
            [
                "Rule_ID", "Area", "Rule",
                "Status", "Business_Approval"
            ]
        ),

        (
            "867_hr_final_database_preservation.csv",
            DATABASE_RESULTS,
            [
                "Database",
                "SHA256_Before",
                "SHA256_After",
                "Expected_SHA256",
                "Preservation_Assessed",
                "Unchanged"
            ]
        ),

        (
            "868_hr_final_validation_controls.csv",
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

    report_hashes = {}

    for filename, rows, fields in specifications:

        path = RUN_ARCHIVE / filename

        write_csv(path, rows, fields)

        report_hashes[filename] = sha256_file(path)

    return report_hashes


# ============================================================
# 17. MAIN EXECUTION
# ============================================================

def main():

    RUN_ARCHIVE.mkdir(
        parents=True,
        exist_ok=False
    )

    print("=" * 75)
    print("HR FINAL TECHNICAL CERTIFICATION")
    print("=" * 75)
    print(f"Run ID: {RUN_ID}")
    print(f"Script version: {SCRIPT_VERSION}")
    print(f"Previous export run: {PREVIOUS_RUN_ID}")
    print("Database access: READ ONLY")
    print("Business KPI approval: NOT GRANTED")
    print("Public release approval: NOT GRANTED")
    print("=" * 75)

    execution_error = None

    historical = {}
    enterprise = {}
    totals = {}

    preserved_files = 0

    completed_all_phases = False

    try:

        log("[1/12] Verifying protected databases")

        capture_database_hashes()

        log("[2/12] Verifying historical certification chain")

        historical = verify_historical_chain()

        log("[3/12] Validating analytical registry")

        validate_registry()

        log("[4/12] Verifying published export fingerprints")

        dataset_files = verify_export_manifest()

        log("[5/12] Verifying database integrity")

        production = connect_read_only(
            DATABASES["Production"][0]
        )

        try:

            verify_integrity(
                production,
                "Production"
            )

            hr_development = connect_read_only(
                DATABASES["HR Development"][0]
            )

            try:

                verify_integrity(
                    hr_development,
                    "HR Development"
                )

            finally:

                hr_development.close()

            log("[6/12] Verifying enterprise inventory")

            enterprise = verify_enterprise_inventory(
                production
            )

            log("[7/12] Reconciling all HR analytical exports")

            for index, view in enumerate(
                REGISTRY,
                start=1
            ):

                log(
                    f"Dataset {index}/{len(REGISTRY)}: "
                    f"{view}"
                )

                reconcile_dataset(
                    production,
                    view,
                    dataset_files
                )

        finally:

            production.close()

        log("[8/12] Documenting governance boundaries")

        document_governance()

        log("[9/12] Consolidating final technical validation")

        totals = consolidate_results()

        log("[10/12] Verifying historical and export preservation")

        preserved_files = verify_file_preservation()

        require(
            "Evidence Preservation",
            "All protected evidence and export files unchanged",
            len(PROTECTED_FILES),
            preserved_files
        )

        completed_all_phases = True

    except Exception as error:

        execution_error = (
            f"{type(error).__name__}: {error}"
        )

        log(
            f"CERTIFICATION ERROR: {execution_error}"
        )

    finally:

        log("[11/12] Verifying final database preservation")

        try:

            verify_database_preservation()

        except Exception as error:

            if execution_error is None:

                execution_error = (
                    f"{type(error).__name__}: {error}"
                )

    all_databases_unchanged = (
        len(BEFORE_HASHES) == len(DATABASES)
        and len(AFTER_HASHES) == len(DATABASES)
        and BEFORE_HASHES == AFTER_HASHES
        and AFTER_HASHES == EXPECTED_DATABASE_HASHES
    )

    controls_passed = sum(
        row["Status"] == "PASS"
        for row in CONTROLS
    )

    controls_failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    passed = (
        execution_error is None
        and completed_all_phases
        and controls_failed == 0
        and all_databases_unchanged
        and totals.get("HR_Datasets_Reconciled") == 25
        and totals.get("Validated_Columns") == 220
        and totals.get("Total_Export_Cell_Comparisons")
            == EXPECTED_EXPORT_COMPARISONS
        and totals.get("CSV_Cell_Differences") == 0
        and totals.get("JSONL_Cell_Differences") == 0
    )

    log("[12/12] Generating final certification reports")

    report_hashes = generate_reports()

    summary = {

        "Run_ID": RUN_ID,

        "Script": SCRIPT,

        "Script_Version": SCRIPT_VERSION,

        "Previous_Export_Run_ID": PREVIOUS_RUN_ID,

        "Previous_Export_Summary_SHA256":
            PREVIOUS_SUMMARY_SHA256,

        "Historical_Certification_Stages_Verified":
            len(HISTORICAL_RESULTS),

        "Historical_Evidence_Files_Verified": sum(
            row["Category"] == "Historical Evidence"
            for row in EVIDENCE
        ),

        "Protected_Evidence_And_Export_Files":
            len(PROTECTED_FILES),

        "Protected_Files_Preserved":
            preserved_files,

        "Controls_Assessed": len(CONTROLS),

        "Controls_Passed": controls_passed,

        "Controls_Failed": controls_failed,

        **totals,

        **enterprise,

        "Historical_Independent_Controls":
            historical.get(
                "Independent", {}
            ).get("Combined_Independent_Controls"),

        "Historical_Independent_Cell_Comparisons":
            historical.get(
                "Independent", {}
            ).get("Combined_Cell_Comparisons"),

        "Numerical_Fields_Certified":
            historical.get(
                "Numerical", {}
            ).get("Numerical_Fields_Assessed"),

        "Registered_Numerical_Field_Certification_Passed":
            historical.get(
                "Numerical", {}
            ).get(
                "Registered_Numerical_Field_Certification_Passed",
                False
            ),

        "Final_Aggregation_Certification_Completed":
            historical.get(
                "Numerical", {}
            ).get(
                "Final_Aggregation_Certification_Completed",
                False
            ),

        "Numeric_Absolute_Tolerance": ABS_TOLERANCE,

        "Numeric_Relative_Tolerance": REL_TOLERANCE,

        "Database_SHA256_Before": BEFORE_HASHES,

        "Database_SHA256_After": AFTER_HASHES,

        "All_Databases_Unchanged":
            all_databases_unchanged,

        "Source_Data_Modifications": 0,

        "SQL_Definitions_Modified": False,

        "New_Foreign_Keys_Created": 0,

        "Employee_Level_Records_Exported_By_This_Script": 0,

        "Employee_Level_Analytical_Exports_Restricted": True,

        "Operating_System_Access_Permissions_Verified": False,

        "Monetary_Certification_Applicable": False,

        "Currency_Confirmed": False,

        "Management_Hierarchy_Approved": False,

        "Historical_Headcount_Completeness_Confirmed": False,

        "Enterprise_Workforce_Hours_Certified": False,

        "Workforce_Turnover_Certified": False,

        "Absence_Rate_Certified": False,

        "Overtime_Rate_Certified": False,

        "Workforce_Utilization_Certified": False,

        "Compensation_Approved": False,

        "Business_KPIs_Certified": 0,

        "Business_Approval_Completed": False,

        "Public_Release_Approved": False,

        "Production_Database_Modified_By_This_Script": False,

        "Final_HR_Technical_Certification_Completed": passed,

        "HR_Final_Technical_Certification_Passed": passed,

        "Ready_For_Enterprise_Integration": passed,

        "Ready_For_Controlled_Semantic_Model_Development":
            passed,

        "Ready_For_Payroll_Source_Assessment": passed,

        "Ready_For_Script_45A": passed,

        "Execution_Error": execution_error,

        "Execution_Time_Seconds": round(
            time.perf_counter() - START_TIME,
            2
        ),

        "Run_Archive": str(RUN_ARCHIVE),

        "Published_Export_Directory": str(EXPORT_DIR),

        "Report_SHA256": report_hashes
    }

    certificate_path = (
        RUN_ARCHIVE
        / "869_hr_final_technical_certificate.json"
    )

    summary_path = (
        RUN_ARCHIVE
        / "870_hr_final_certification_summary.json"
    )

    manifest_path = (
        RUN_ARCHIVE
        / "871_hr_final_certification_manifest.json"
    )

    if passed:

        certificate = {

            "Certificate_ID": f"EBHI-HR-{RUN_ID}",

            "Department": "Human Resources",

            "Project":
                "Enterprise Business Health Intelligence",

            "Certification_Type":
                "Final Technical Certification",

            "Certification_Status": "CERTIFIED",

            "Certification_Date":
                datetime.now().isoformat(),

            "Run_ID": RUN_ID,

            "Production_Database_SHA256":
                AFTER_HASHES["Production"],

            "Export_Run_ID": PREVIOUS_RUN_ID,

            "Export_Summary_SHA256":
                PREVIOUS_SUMMARY_SHA256,

            "Analytical_Views": EXPECTED_VIEWS,

            "Analytical_Rows": EXPECTED_ROWS,

            "Analytical_Columns": EXPECTED_COLUMNS,

            "Analytical_Cells": EXPECTED_CELLS,

            "Physical_Dataset_Files": 50,

            "Export_Cell_Comparisons":
                EXPECTED_EXPORT_COMPARISONS,

            "Export_Cell_Differences": 0,

            "Null_Values_Preserved_Per_Format":
                EXPECTED_NULLS,

            "All_Databases_Unchanged": True,

            "Technical_Certification_Passed": True,

            "Business_Approval_Completed": False,

            "Business_KPIs_Certified": 0,

            "Public_Release_Approved": False,

            "Employee_Level_Data_Restricted": True,

            "Operating_System_Access_Permissions_Verified":
                False,

            "Certification_Boundary":
                "Technical certification of the pinned "
                "analytical snapshot only. No business "
                "KPI, workforce policy, compensation, "
                "or public disclosure approval is granted.",

            "Ready_For_Enterprise_Integration": True,

            "Ready_For_Payroll_Source_Assessment": True
        }

        write_json(
            certificate_path,
            certificate
        )

        summary["Certificate_SHA256"] = sha256_file(
            certificate_path
        )

    write_json(summary_path, summary)

    manifest_files = dict(report_hashes)

    manifest_files[summary_path.name] = sha256_file(
        summary_path
    )

    if passed:

        manifest_files[certificate_path.name] = sha256_file(
            certificate_path
        )

    manifest = {

        "Run_ID": RUN_ID,

        "Script": SCRIPT,

        "Certification_Passed": passed,

        "Production_Database_SHA256":
            AFTER_HASHES.get("Production"),

        "Historical_Certification_Chain":
            HISTORICAL_RESULTS,

        "Certification_Report_SHA256":
            manifest_files,

        "Analytical_Export_Files":
            FILE_RESULTS,

        "Public_Release_Approved": False
    }

    write_json(manifest_path, manifest)

    if passed:

        try:

            CERTIFICATION_DIR.mkdir(
                parents=True,
                exist_ok=False
            )

            # Publish only certification metadata.
            # Do not copy employee-level analytical data.

            for path in (
                certificate_path,
                summary_path,
                manifest_path
            ):

                destination = (
                    CERTIFICATION_DIR / path.name
                )

                destination.write_bytes(
                    path.read_bytes()
                )

                if sha256_file(destination) != sha256_file(path):

                    raise RuntimeError(
                        "Certification publication "
                        "fingerprint mismatch."
                    )

            pointer = {

                "Department": "Human Resources",

                "Run_ID": RUN_ID,

                "Certification_Directory":
                    str(CERTIFICATION_DIR),

                "Certificate_SHA256":
                    sha256_file(certificate_path),

                "Summary_SHA256":
                    sha256_file(summary_path),

                "Manifest_SHA256":
                    sha256_file(manifest_path),

                "Production_Database_SHA256":
                    AFTER_HASHES["Production"],

                "Export_Run_ID": PREVIOUS_RUN_ID,

                "Final_HR_Technical_Certification_Completed":
                    True,

                "Business_Approval_Completed": False,

                "Public_Release_Approved": False
            }

            pointer_path = (
                HR_DIR / "Latest_Certified_Run.json"
            )

            temporary_pointer = (
                HR_DIR
                / f"Latest_Certified_Run_{RUN_ID}.tmp"
            )

            write_json(
                temporary_pointer,
                pointer
            )

            temporary_pointer.replace(pointer_path)

            log(
                "Final technical certificate "
                "published successfully."
            )

        except Exception as error:

            print(
                "PUBLICATION ERROR:",
                type(error).__name__,
                str(error)
            )

            print(
                "Technical validation reports remain "
                "in the run archive. Do not proceed "
                "until publication is resolved."
            )

            return 1

    print()
    print("=" * 75)
    print("HR FINAL TECHNICAL CERTIFICATION COMPLETION")
    print("=" * 75)

    for key, value in summary.items():

        if key not in (
            "Report_SHA256",
            "Database_SHA256_Before",
            "Database_SHA256_After"
        ):

            print(
                f"{key.replace('_', ' ')}: {value}"
            )

    print(
        "Summary SHA256:",
        sha256_file(summary_path)
    )

    print(
        "Manifest SHA256:",
        sha256_file(manifest_path)
    )

    if passed:

        print(
            "Certificate SHA256:",
            sha256_file(certificate_path)
        )

        print(
            "Certification directory:",
            CERTIFICATION_DIR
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

    if passed:

        print(
            "HR FINAL TECHNICAL CERTIFICATION PASSED."
        )

        print(
            "HUMAN RESOURCES TECHNICAL MODULE COMPLETED."
        )

        print(
            "READY FOR SCRIPT 45A."
        )

        return 0

    print(
        "HR FINAL TECHNICAL CERTIFICATION DID NOT PASS."
    )

    print(
        "Review the failed controls before Script 45A."
    )

    return 1


if __name__ == "__main__":

    raise SystemExit(main())
