
"""
===========================================================================
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
===========================================================================

Script: 43
Title: HR Analytical Dataset Generation and Export
Version: 1.0

Previous Stage:
    Script 42 - HR Numerical and Aggregation Certification

Purpose:
    Generate controlled HR analytical datasets from the certified
    production database and independently reconcile exported values.

Features:
    - Historical evidence verification
    - SHA-256 database protection
    - Read-only SQLite access
    - Analytical inventory verification
    - Analytical grain validation
    - CSV dataset generation
    - Lossless JSONL dataset generation
    - Cell-level export reconciliation
    - Numerical and NULL preservation
    - Restricted employee-level dataset classification
    - Data dictionary generation
    - Export manifest generation
    - Final validation reporting

Dependencies:
    Python standard library only

Database modifications: Prohibited
Source data modifications: Prohibited
Public release: Not authorized

===========================================================================
"""

from pathlib import Path
from datetime import datetime
from collections import Counter
import csv
import hashlib
import json
import math
import os
import re
import sqlite3
import time


# =========================================================================
# 01. PROJECT CONFIGURATION
# =========================================================================

SCRIPT = "43"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_DIR = ROOT / "04_SQL"
DB_DIR = SQL_DIR / "Database"
DEV_DIR = DB_DIR / "Development"
BACKUP_DIR = DB_DIR / "Backups"

PROCESSED_DIR = ROOT / "03_Processed_Data"

HR_DIR = PROCESSED_DIR / "HR"
EXPORT_DIR = HR_DIR / "Exports"

PREVIOUS_RUN_ID = "20261212_190321_373128"

PREVIOUS_ARCHIVE = (
    BACKUP_DIR
    / "HR_Numerical_Certification_Runs"
    / PREVIOUS_RUN_ID
)

PREVIOUS_SUMMARY = (
    PREVIOUS_ARCHIVE
    / "846_hr_numerical_certification_summary.json"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

RUN_ARCHIVE = (
    BACKUP_DIR
    / "HR_Analytical_Export_Runs"
    / RUN_ID
)

STAGING_DIR = RUN_ARCHIVE / "Staging"

PUBLISHED_DIR = EXPORT_DIR / RUN_ID

NULL_TOKEN = "__EBHI_SQL_NULL__"

BATCH_SIZE = 10000

EXPECTED_HR_VIEWS = 25
EXPECTED_HR_ROWS = 523219
EXPECTED_HR_COLUMNS = 220
EXPECTED_HR_CELLS = 5836328

EXPECTED_ENTERPRISE_VIEWS = 122
EXPECTED_SOURCE_TABLES = 85

START_TIME = time.perf_counter()


# =========================================================================
# 02. PROTECTED DATABASE REGISTRY
# =========================================================================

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

PRODUCTION_DB = DATABASES["Production"][0]


# =========================================================================
# 03. HISTORICAL EVIDENCE REGISTRY
# =========================================================================

PREVIOUS_REPORT_HASHES = {
    "836_hr_numerical_evidence.csv":
        "4580C55F67ED1DA4645CC68DF8A591600A23B17CBDF61A772646D694C6DF8727",

    "837_hr_certified_view_inventory.csv":
        "ECEFA3DC9CF5A91AFE202A7A9110EBDD9A20D432B1DA2953138E38849CBE0092",

    "838_hr_analytical_grain_certification.csv":
        "09CCA19BDD0C341B5589128CC25629148EA0933EBE0EA73431D6FC4CD5CAE395",

    "839_hr_numerical_field_profiles.csv":
        "84F330896FE265E70928C769BC30148551E52B7279263331CA6444877D6170D9",

    "840_hr_numerical_formula_certification.csv":
        "9D694BFD70495217186F8AE4EF8EB5589946352AD0C9826E84A1DA74CEEEB795",

    "841_hr_aggregation_certification.csv":
        "5BBCE79A21BDEA85418DF534EAF6ED78654410D62764958643F6BADC9E92FF61",

    "842_hr_workforce_overlap_diagnostics.csv":
        "76F78B1C33FA935C7E12689545CE98C51468985701AE6B48F7BE6C84445362FF",

    "843_hr_numerical_governance.csv":
        "C2A3D0EE9781F22FF55B7D6E0D4FE56030FD8EB1B4563C34D76A9ADD98F99EB9",

    "844_hr_numerical_database_preservation.csv":
        "560CD1F8D93EF25368019040AC62256E3A60A1C36F1138A888D9948D359292C3",

    "845_hr_numerical_validation_controls.csv":
        "0AED55D62B6E134CCFDC612F97B6B1B5C879C15F849F84811FCA0C38267870EF"
}

EXPECTED_PREVIOUS_VALUES = {
    "Run_ID": PREVIOUS_RUN_ID,
    "Script": "42",
    "Script_Version": "1.1",

    "Previous_Promotion_Run_ID":
        "20261212_181954_291771",

    "Previous_Promotion_Summary_SHA256":
        "D71DA94C098B234A1B4733D91DAAC7CA13C8A36C07FEB4C0CDE9B27613F13236",

    "Independent_Validation_Run_ID":
        "20261212_181405_218421",

    "Independent_Validation_Summary_SHA256":
        "D48490710ED88B2EAAD246CDF74A15CECDFC893227DEE775B7443853B6C97061",

    "Historical_Evidence_Files_Verified": 17,
    "Historical_Independent_Controls": 1594,
    "Historical_Independent_Cell_Comparisons": 5836328,

    "Controls_Assessed": 778,
    "Controls_Passed": 778,
    "Controls_Failed": 0,

    "HR_Views_Assessed": 25,
    "HR_Views_Inventory_Validated": 25,
    "HR_Analytical_Rows": 523219,
    "HR_Analytical_Columns": 220,
    "HR_Analytical_Cells": 5836328,

    "Analytical_Grains_Assessed": 25,
    "Analytical_Grains_Validated": 25,
    "Null_Analytical_Key_Rows": 0,
    "Duplicate_Analytical_Key_Rows": 0,

    "Numerical_Fields_Registered": 76,
    "Numerical_Fields_Assessed": 76,
    "Numerical_Positions_Assessed": 1328239,
    "Numerical_Null_Values": 117004,
    "Invalid_Numerical_Values": 0,

    "Formula_Definitions_Assessed": 9,
    "Formula_Comparisons": 451028,
    "Formula_Differences": 0,

    "Aggregation_Datasets_Assessed": 8,
    "Aggregation_Measures_Assessed": 52,
    "Aggregation_Comparisons": 552694,
    "Aggregation_Differences": 0,
    "Aggregation_Measures_Passed": 52,

    "Workforce_Diagnostics": 13,
    "Governance_Rules": 27,
    "Total_Enterprise_Views": 122,

    "Numeric_Absolute_Tolerance": 1e-6,
    "Numeric_Relative_Tolerance": 1e-12,

    "All_Databases_Unchanged": True,
    "Source_Data_Modifications": 0,
    "SQL_Definitions_Modified": False,
    "New_Foreign_Keys_Created": 0,
    "Employee_Level_Personal_Records_Exported": 0,

    "Monetary_Analytical_Fields_Assessed": 0,
    "Monetary_Certification_Applicable": False,

    "Registered_Numerical_Field_Certification_Passed": True,
    "Final_Aggregation_Certification_Completed": True,

    "Business_KPIs_Certified": 0,
    "Business_Approval_Completed": False,
    "Public_Release_Approved": False,

    "HR_Numerical_Aggregation_Certification_Passed": True,
    "Ready_For_Script_43": True,
    "Final_HR_Technical_Certification_Completed": False,
    "Production_Database_Modified_By_This_Script": False,
    "Execution_Error": None
}


# =========================================================================
# 04. CERTIFIED HR VIEW REGISTRY
# =========================================================================

# Format:
# View name:
#     (Expected rows, Expected columns, Analytical key, Access class)

VIEW_REGISTRY = {

    "vw_hr_employee": (
        120, 12,
        ("EmployeeID",),
        "RESTRICTED"
    ),

    "vw_hr_cost_center": (
        10, 4,
        ("CostCenterID",),
        "INTERNAL"
    ),

    "vw_hr_workforce_composition": (
        18, 6,
        ("CostCenterKey", "EmploymentStatusKey"),
        "INTERNAL"
    ),

    "vw_hr_employment_events": (
        133, 4,
        ("EmployeeID", "EventType"),
        "RESTRICTED"
    ),

    "vw_hr_shift_definition": (
        4, 11,
        ("ShiftDefinitionID",),
        "INTERNAL"
    ),

    "vw_hr_shift_assignment": (
        76, 8,
        ("EmployeeShiftAssignmentID",),
        "RESTRICTED"
    ),

    "vw_hr_shift_roster": (
        53002, 9,
        ("EmployeeShiftRosterID",),
        "RESTRICTED"
    ),

    "vw_hr_monthly_schedule": (
        36, 5,
        ("YearMonth",),
        "INTERNAL"
    ),

    "vw_hr_time_clock": (
        52967, 18,
        ("TimeClockEntryID",),
        "RESTRICTED"
    ),

    "vw_hr_time_clock_punch": (
        165137, 11,
        ("TimeClockPunchID",),
        "RESTRICTED"
    ),

    "vw_hr_punch_reconciliation": (
        52967, 8,
        ("TimeClockEntryID",),
        "RESTRICTED"
    ),

    "vw_hr_attendance_exception": (
        18, 12,
        ("AttendanceExceptionID",),
        "RESTRICTED"
    ),

    "vw_hr_monthly_attendance": (
        36, 8,
        ("YearMonth",),
        "INTERNAL"
    ),

    "vw_hr_absence": (
        38, 9,
        ("EmployeeAbsenceID",),
        "RESTRICTED"
    ),

    "vw_hr_monthly_absence": (
        28, 7,
        ("YearMonth",),
        "INTERNAL"
    ),

    "vw_hr_overtime_approval": (
        18145, 13,
        ("OvertimeApprovalID",),
        "RESTRICTED"
    ),

    "vw_hr_monthly_overtime": (
        36, 5,
        ("YearMonth",),
        "INTERNAL"
    ),

    "vw_hr_manufacturing_labor": (
        68859, 11,
        ("LaborTimeEntryID",),
        "RESTRICTED"
    ),

    "vw_hr_service_assignment": (
        561, 6,
        ("ServiceEngagementAssignmentID",),
        "RESTRICTED"
    ),

    "vw_hr_service_labor": (
        2872, 9,
        ("ServiceTimeEntryID",),
        "RESTRICTED"
    ),

    "vw_hr_labor_reconciliation": (
        55099, 12,
        ("EmployeeID", "WorkDate"),
        "RESTRICTED"
    ),

    "vw_hr_roster_reconciliation": (
        52967, 9,
        ("TimeClockEntryID",),
        "RESTRICTED"
    ),

    "vw_hr_cost_center_performance": (
        10, 6,
        ("CostCenterKey",),
        "INTERNAL"
    ),

    "vw_hr_monthly_performance": (
        68, 14,
        ("YearMonth",),
        "INTERNAL"
    ),

    "vw_hr_data_quality": (
        12, 3,
        ("DiagnosticCode",),
        "INTERNAL"
    )
}


# =========================================================================
# 05. EXPORT GOVERNANCE
# =========================================================================

PROHIBITED_COLUMNS = {
    "firstname",
    "lastname",
    "middlename",
    "fullname",
    "employeename",
    "dateofbirth",
    "birthdate",
    "dob",
    "ssn",
    "socialsecuritynumber",
    "passportnumber",
    "nationalid",
    "email",
    "personalemail",
    "workemail",
    "phonenumber",
    "mobilephone",
    "homephone",
    "address",
    "homeaddress",
    "bankaccount",
    "bankaccountnumber",
    "routingnumber",
    "salary",
    "basesalary",
    "hourlyrate",
    "payrate",
    "taxid",
    "emergencycontact",
    "password"
}

GOVERNANCE_RULES = [
    (
        "HR_EXP_001",
        "Database access",
        "All SQLite connections must be read-only."
    ),
    (
        "HR_EXP_002",
        "Source preservation",
        "Source records must not be modified."
    ),
    (
        "HR_EXP_003",
        "Database preservation",
        "All seven protected database fingerprints must remain unchanged."
    ),
    (
        "HR_EXP_004",
        "Historical evidence",
        "Script 42 supporting reports must match pinned SHA-256 values."
    ),
    (
        "HR_EXP_005",
        "Analytical coverage",
        "All 25 certified HR views must be exported."
    ),
    (
        "HR_EXP_006",
        "Analytical grain",
        "Null and duplicate analytical keys are prohibited."
    ),
    (
        "HR_EXP_007",
        "NULL preservation",
        "SQL NULL must remain distinct from zero and empty text."
    ),
    (
        "HR_EXP_008",
        "Numerical preservation",
        "No rounding or numerical imputation is permitted."
    ),
    (
        "HR_EXP_009",
        "Lossless representation",
        "JSONL must preserve supported SQLite value types."
    ),
    (
        "HR_EXP_010",
        "CSV representation",
        "CSV values must match the canonical source serialization."
    ),
    (
        "HR_EXP_011",
        "Privacy",
        "Direct personal identifiers must not be exported."
    ),
    (
        "HR_EXP_012",
        "Employee-level records",
        "Employee-level analytical datasets require restricted handling."
    ),
    (
        "HR_EXP_013",
        "Aggregate disclosure",
        "Aggregate datasets remain subject to disclosure review."
    ),
    (
        "HR_EXP_014",
        "Public release",
        "No exported dataset is approved for public release."
    ),
    (
        "HR_EXP_015",
        "GitHub",
        "Restricted and internal exports must not be committed to GitHub."
    ),
    (
        "HR_EXP_016",
        "Compensation",
        "Compensation and payroll monetary fields are outside this scope."
    ),
    (
        "HR_EXP_017",
        "Workforce hours",
        "Clock, manufacturing and service hours remain separate measures."
    ),
    (
        "HR_EXP_018",
        "Business KPIs",
        "Technical export validation does not certify business KPIs."
    ),
    (
        "HR_EXP_019",
        "Management hierarchy",
        "Management hierarchy remains unapproved."
    ),
    (
        "HR_EXP_020",
        "Historical headcount",
        "Historical workforce completeness remains unconfirmed."
    ),
    (
        "HR_EXP_021",
        "Business approval",
        "Business approval remains outstanding."
    ),
    (
        "HR_EXP_022",
        "Publication",
        "Local export publication requires all technical controls to pass."
    ),
    (
        "HR_EXP_023",
        "Audit evidence",
        "Failed and successful execution evidence must be retained."
    ),
    (
        "HR_EXP_024",
        "Excel safety",
        "CSV text must be imported using explicit column types."
    ),
    (
        "HR_EXP_025",
        "Access controls",
        "Folder classification does not replace operating-system permissions."
    )
]


# =========================================================================
# 06. EXECUTION STATE
# =========================================================================

CONTROLS = []
EVIDENCE = []
INVENTORY = []
GRAIN_RESULTS = []
RECONCILIATION = []
COLUMN_RECONCILIATION = []
DATA_DICTIONARY = []
FILE_MANIFEST = []
PRESERVATION = []
GOVERNANCE = []
EVENTS = []

DATABASE_HASHES_BEFORE = {}
DATABASE_HASHES_AFTER = {}

PREVIOUS_SUMMARY_HASH = None

EXECUTION_ERROR = None
PUBLISHED = False

CONNECTION = None


# =========================================================================
# 07. GENERAL UTILITIES
# =========================================================================

def log(message):

    timestamp = datetime.now().strftime("%H:%M:%S")

    print(f"[{timestamp}] {message}", flush=True)

    EVENTS.append({
        "Timestamp": datetime.now().isoformat(),
        "Event": message
    })


def sha256_file(path):

    digest = hashlib.sha256()

    with Path(path).open("rb") as stream:

        for block in iter(
            lambda: stream.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()


def json_text(value):

    return json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":")
    )


def write_json(path, value):

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with path.open(
        "w",
        encoding="utf-8",
        newline="\n"
    ) as stream:

        json.dump(
            value,
            stream,
            ensure_ascii=False,
            indent=2,
            allow_nan=False
        )

        stream.write("\n")


def write_csv(path, rows, fieldnames):

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as stream:

        writer = csv.DictWriter(
            stream,
            fieldnames=fieldnames,
            extrasaction="raise"
        )

        writer.writeheader()
        writer.writerows(rows)


def quote_identifier(value):

    return '"' + value.replace('"', '""') + '"'


def normalize_column(value):

    return re.sub(
        r"[^a-z0-9]",
        "",
        value.lower()
    )


def display_value(value):

    if isinstance(
        value,
        (dict, list, tuple)
    ):

        return json_text(value)

    return str(value)


def control(
    category,
    description,
    expected,
    actual
):

    passed = (
        type(expected) is type(actual)
        and expected == actual
    )

    CONTROLS.append({
        "Control_ID": len(CONTROLS) + 1,
        "Category": category,
        "Description": description,
        "Expected": display_value(expected),
        "Actual": display_value(actual),
        "Status": "PASS" if passed else "FAIL"
    })

    return passed


def require(
    category,
    description,
    expected,
    actual
):

    passed = control(
        category,
        description,
        expected,
        actual
    )

    if not passed:

        raise RuntimeError(
            f"{category}: {description}: "
            f"expected {expected!r}, "
            f"received {actual!r}"
        )


def failed_controls():

    return sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )


# =========================================================================
# 08. DIRECTORY INITIALIZATION
# =========================================================================

def initialize_directories():

    RUN_ARCHIVE.mkdir(
        parents=True,
        exist_ok=False
    )

    STAGING_DIR.mkdir(
        parents=True,
        exist_ok=False
    )

    for access in (
        "Restricted",
        "Internal"
    ):

        for file_format in (
            "CSV",
            "JSONL"
        ):

            (
                STAGING_DIR
                / access
                / file_format
            ).mkdir(
                parents=True,
                exist_ok=False
            )

    (
        STAGING_DIR
        / "Documentation"
    ).mkdir(
        parents=True,
        exist_ok=False
    )


# =========================================================================
# 09. DATABASE PROTECTION
# =========================================================================

def database_sidecars(path):

    return [
        str(candidate)
        for suffix in (
            "-wal",
            "-shm",
            "-journal"
        )
        if (
            candidate := Path(
                str(path) + suffix
            )
        ).exists()
    ]


def verify_databases_before():

    for name, (
        path,
        expected_hash
    ) in DATABASES.items():

        require(
            "Database protection",
            f"{name}: database exists",
            True,
            path.is_file()
        )

        require(
            "Database protection",
            f"{name}: no database sidecars",
            [],
            database_sidecars(path)
        )

        actual_hash = sha256_file(path)

        DATABASE_HASHES_BEFORE[name] = actual_hash

        require(
            "Database protection",
            f"{name}: initial SHA256",
            expected_hash,
            actual_hash
        )

        log(f"{name}: fingerprint PASS")


def verify_databases_after():

    for name, (
        path,
        expected_hash
    ) in DATABASES.items():

        actual_hash = (
            sha256_file(path)
            if path.is_file()
            else None
        )

        DATABASE_HASHES_AFTER[name] = actual_hash

        initial_hash = DATABASE_HASHES_BEFORE.get(
            name
        )

        unchanged = (
            initial_hash is not None
            and initial_hash == actual_hash
            and actual_hash == expected_hash
        )

        sidecars = database_sidecars(path)

        control(
            "Database preservation",
            f"{name}: unchanged",
            True,
            unchanged
        )

        control(
            "Database preservation",
            f"{name}: no final sidecars",
            [],
            sidecars
        )

        PRESERVATION.append({
            "Database": name,
            "Expected_SHA256": expected_hash,
            "SHA256_Before": initial_hash,
            "SHA256_After": actual_hash,
            "Sidecars_Absent": not sidecars,
            "Unchanged": unchanged
        })


def all_databases_unchanged():

    return (
        len(PRESERVATION) == len(DATABASES)
        and all(
            row["Unchanged"]
            and row["Sidecars_Absent"]
            for row in PRESERVATION
        )
    )


# =========================================================================
# 10. HISTORICAL EVIDENCE VERIFICATION
# =========================================================================

def verify_previous_certification():

    global PREVIOUS_SUMMARY_HASH

    require(
        "Historical evidence",
        "Script 42 summary exists",
        True,
        PREVIOUS_SUMMARY.is_file()
    )

    PREVIOUS_SUMMARY_HASH = sha256_file(
        PREVIOUS_SUMMARY
    )

    with PREVIOUS_SUMMARY.open(
        "r",
        encoding="utf-8-sig"
    ) as stream:

        summary = json.load(stream)

    for field, expected in (
        EXPECTED_PREVIOUS_VALUES.items()
    ):

        require(
            "Historical certification",
            f"Script 42: {field}",
            expected,
            summary.get(field)
        )

    expected_database_hashes = {
        name: expected_hash
        for name, (
            path,
            expected_hash
        ) in DATABASES.items()
    }

    require(
        "Historical certification",
        "Previous database fingerprints before",
        expected_database_hashes,
        summary.get(
            "Database_SHA256_Before"
        )
    )

    require(
        "Historical certification",
        "Previous database fingerprints after",
        expected_database_hashes,
        summary.get(
            "Database_SHA256_After"
        )
    )

    require(
        "Historical evidence",
        "Script 42 report manifest",
        PREVIOUS_REPORT_HASHES,
        summary.get("Report_SHA256")
    )

    for filename, expected_hash in (
        PREVIOUS_REPORT_HASHES.items()
    ):

        path = PREVIOUS_ARCHIVE / filename

        require(
            "Historical evidence",
            f"{filename}: exists",
            True,
            path.is_file()
        )

        actual_hash = sha256_file(path)

        require(
            "Historical evidence",
            f"{filename}: SHA256",
            expected_hash,
            actual_hash
        )

        EVIDENCE.append({
            "File": filename,
            "Expected_SHA256": expected_hash,
            "Actual_SHA256": actual_hash,
            "Verification": "PINNED_SHA256",
            "Status": "PASS"
        })

    EVIDENCE.append({
        "File": PREVIOUS_SUMMARY.name,
        "Expected_SHA256": "",
        "Actual_SHA256": PREVIOUS_SUMMARY_HASH,
        "Verification": (
            "EXPECTED_FIELDS_AND_PINNED_REPORT_MANIFEST"
        ),
        "Status": "PASS"
    })

    log(
        "Script 42 summary and ten supporting "
        "reports verified."
    )


# =========================================================================
# 11. READ-ONLY SQLITE CONNECTION
# =========================================================================

def open_read_only_database(path):

    uri = path.resolve().as_uri() + "?mode=ro"

    connection = sqlite3.connect(
        uri,
        uri=True,
        timeout=30
    )

    connection.execute(
        "PRAGMA query_only = ON"
    )

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    require(
        "SQLite protection",
        "Query-only mode enabled",
        1,
        connection.execute(
            "PRAGMA query_only"
        ).fetchone()[0]
    )

    connection.execute("BEGIN")

    return connection


def verify_database_integrity(connection):

    integrity = connection.execute(
        "PRAGMA integrity_check"
    ).fetchall()

    require(
        "Database integrity",
        "Production integrity check",
        [("ok",)],
        integrity
    )

    foreign_key_errors = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    require(
        "Database integrity",
        "Foreign key violations",
        0,
        len(foreign_key_errors)
    )


# =========================================================================
# 12. ANALYTICAL INVENTORY
# =========================================================================

def verify_registry():

    require(
        "Registry",
        "Registered HR views",
        EXPECTED_HR_VIEWS,
        len(VIEW_REGISTRY)
    )

    require(
        "Registry",
        "Registered analytical rows",
        EXPECTED_HR_ROWS,
        sum(
            item[0]
            for item in VIEW_REGISTRY.values()
        )
    )

    require(
        "Registry",
        "Registered analytical columns",
        EXPECTED_HR_COLUMNS,
        sum(
            item[1]
            for item in VIEW_REGISTRY.values()
        )
    )

    require(
        "Registry",
        "Registered analytical cells",
        EXPECTED_HR_CELLS,
        sum(
            item[0] * item[1]
            for item in VIEW_REGISTRY.values()
        )
    )


def verify_enterprise_inventory(connection):

    views = {
        row[0]
        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
            """
        )
    }

    hr_views = {
        name
        for name in views
        if name.startswith("vw_hr_")
    }

    table_count = connection.execute(
        """
        SELECT COUNT(*)
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        """
    ).fetchone()[0]

    require(
        "Enterprise inventory",
        "Production analytical views",
        EXPECTED_ENTERPRISE_VIEWS,
        len(views)
    )

    require(
        "Enterprise inventory",
        "Production source and audit tables",
        EXPECTED_SOURCE_TABLES,
        table_count
    )

    require(
        "Enterprise inventory",
        "Exact HR view registry",
        sorted(VIEW_REGISTRY),
        sorted(hr_views)
    )


def get_view_columns(connection, view):

    cursor = connection.execute(
        f"SELECT * FROM "
        f"{quote_identifier(view)} LIMIT 0"
    )

    return [
        item[0]
        for item in cursor.description
    ]


def get_declared_types(connection, view):

    rows = connection.execute(
        f"PRAGMA table_info("
        f"{quote_identifier(view)})"
    ).fetchall()

    return {
        row[1]: row[2]
        for row in rows
    }


def verify_view_inventory(
    connection,
    view,
    expected_rows,
    expected_columns,
    keys,
    access
):

    columns = get_view_columns(
        connection,
        view
    )

    row_count = connection.execute(
        f"SELECT COUNT(*) FROM "
        f"{quote_identifier(view)}"
    ).fetchone()[0]

    require(
        "View inventory",
        f"{view}: row count",
        expected_rows,
        row_count
    )

    require(
        "View inventory",
        f"{view}: column count",
        expected_columns,
        len(columns)
    )

    require(
        "View inventory",
        f"{view}: unique column names",
        len(columns),
        len(set(columns))
    )

    require(
        "View inventory",
        f"{view}: analytical key exists",
        True,
        all(
            key in columns
            for key in keys
        )
    )

    prohibited = [
        column
        for column in columns
        if normalize_column(column)
        in PROHIBITED_COLUMNS
    ]

    require(
        "Privacy screening",
        f"{view}: prohibited direct identifiers",
        [],
        prohibited
    )

    employee_identifier_present = any(
        normalize_column(column)
        == "employeeid"
        for column in columns
    )

    require(
        "Privacy screening",
        f"{view}: employee-level classification",
        True,
        (
            not employee_identifier_present
            or access == "RESTRICTED"
        )
    )

    INVENTORY.append({
        "View": view,
        "Rows": row_count,
        "Columns": len(columns),
        "Cells": row_count * len(columns),
        "Analytical_Key": "|".join(keys),
        "Access_Class": access,
        "Public_Release_Approved": False,
        "Status": "PASS"
    })

    return columns


# =========================================================================
# 13. ANALYTICAL GRAIN VALIDATION
# =========================================================================

def verify_analytical_grain(
    connection,
    view,
    keys,
    expected_rows
):

    quoted_view = quote_identifier(view)

    key_sql = ", ".join(
        quote_identifier(key)
        for key in keys
    )

    null_condition = " OR ".join(
        f"{quote_identifier(key)} IS NULL"
        for key in keys
    )

    null_rows = connection.execute(
        f"""
        SELECT COUNT(*)
        FROM {quoted_view}
        WHERE {null_condition}
        """
    ).fetchone()[0]

    duplicate_rows = connection.execute(
        f"""
        SELECT COALESCE(SUM(n - 1), 0)
        FROM (
            SELECT COUNT(*) AS n
            FROM {quoted_view}
            GROUP BY {key_sql}
            HAVING COUNT(*) > 1
        )
        """
    ).fetchone()[0]

    require(
        "Analytical grain",
        f"{view}: null analytical keys",
        0,
        null_rows
    )

    require(
        "Analytical grain",
        f"{view}: duplicate analytical keys",
        0,
        duplicate_rows
    )

    GRAIN_RESULTS.append({
        "View": view,
        "Analytical_Key": "|".join(keys),
        "Rows": expected_rows,
        "Null_Key_Rows": null_rows,
        "Duplicate_Excess_Rows": duplicate_rows,
        "Status": "PASS"
    })


# =========================================================================
# 14. LOSSLESS VALUE SERIALIZATION
# =========================================================================

def validate_source_value(value):

    if value is None:

        return

    if type(value) is float:

        if not math.isfinite(value):

            raise ValueError(
                "Non-finite numerical value detected."
            )

        return

    if type(value) in (int, str):

        if (
            type(value) is str
            and value == NULL_TOKEN
        ):

            raise ValueError(
                "Reserved NULL token collision."
            )

        return

    raise TypeError(
        f"Unsupported SQLite value type: "
        f"{type(value).__name__}"
    )


def csv_value(value):

    validate_source_value(value)

    if value is None:

        return NULL_TOKEN

    if type(value) is float:

        return repr(value)

    return str(value)


def sqlite_type(value):

    if value is None:

        return "NULL"

    if type(value) is int:

        return "INTEGER"

    if type(value) is float:

        return "REAL"

    if type(value) is str:

        return "TEXT"

    return "UNSUPPORTED"


def strict_value_equal(expected, actual):

    if type(expected) is not type(actual):

        return False

    if type(expected) is float:

        return (
            expected.hex()
            == actual.hex()
        )

    return expected == actual


def ordered_query(view, keys):

    order_sql = ", ".join(
        quote_identifier(key)
        for key in keys
    )

    return (
        f"SELECT * FROM "
        f"{quote_identifier(view)} "
        f"ORDER BY {order_sql}"
    )


# =========================================================================
# 15. DATASET EXPORT
# =========================================================================

def export_dataset(
    connection,
    view,
    columns,
    keys,
    access,
    expected_rows
):

    access_folder = (
        "Restricted"
        if access == "RESTRICTED"
        else "Internal"
    )

    dataset_name = view.removeprefix(
        "vw_hr_"
    )

    csv_path = (
        STAGING_DIR
        / access_folder
        / "CSV"
        / f"hr_{dataset_name}.csv"
    )

    jsonl_path = (
        STAGING_DIR
        / access_folder
        / "JSONL"
        / f"hr_{dataset_name}.jsonl"
    )

    cursor = connection.execute(
        ordered_query(view, keys)
    )

    type_profiles = [
        Counter()
        for column in columns
    ]

    null_counts = [
        0
        for column in columns
    ]

    exported_rows = 0

    with (
        csv_path.open(
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as csv_stream,

        jsonl_path.open(
            "w",
            encoding="utf-8",
            newline="\n"
        ) as json_stream
    ):

        writer = csv.writer(
            csv_stream,
            quoting=csv.QUOTE_ALL
        )

        writer.writerow(columns)

        while True:

            batch = cursor.fetchmany(
                BATCH_SIZE
            )

            if not batch:

                break

            for row in batch:

                serialized = []

                for index, value in enumerate(row):

                    validate_source_value(value)

                    type_profiles[index][
                        sqlite_type(value)
                    ] += 1

                    if value is None:

                        null_counts[index] += 1

                    serialized.append(
                        csv_value(value)
                    )

                writer.writerow(serialized)

                json_stream.write(
                    json_text(
                        dict(zip(columns, row))
                    )
                    + "\n"
                )

                exported_rows += 1

    require(
        "Dataset export",
        f"{view}: exported rows",
        expected_rows,
        exported_rows
    )

    declared_types = get_declared_types(
        connection,
        view
    )

    for index, column in enumerate(columns):

        observed_types = type_profiles[index]

        non_null_types = [
            item
            for item in observed_types
            if item != "NULL"
        ]

        DATA_DICTIONARY.append({
            "View": view,
            "Column_Position": index + 1,
            "Column": column,
            "SQLite_Declared_Type": (
                declared_types.get(column, "")
            ),
            "Observed_Storage_Types": (
                "|".join(sorted(observed_types))
            ),
            "Storage_Type_Counts": (
                json_text(dict(observed_types))
            ),
            "Rows": exported_rows,
            "Null_Count": null_counts[index],
            "Non_Null_Count": (
                exported_rows
                - null_counts[index]
            ),
            "Mixed_Non_Null_Types": (
                len(non_null_types) > 1
            ),
            "Analytical_Key": column in keys,
            "Access_Class": access,
            "CSV_Null_Token": NULL_TOKEN,
            "JSONL_Null_Representation": "null",
            "Public_Release_Approved": False
        })

    return (
        csv_path,
        jsonl_path,
        null_counts
    )


# =========================================================================
# 16. INDEPENDENT EXPORT RECONCILIATION
# =========================================================================

def reconcile_dataset(
    connection,
    view,
    columns,
    keys,
    csv_path,
    jsonl_path,
    expected_rows,
    source_null_counts
):

    source_cursor = connection.execute(
        ordered_query(view, keys)
    )

    csv_differences = 0
    jsonl_differences = 0

    csv_comparisons = 0
    jsonl_comparisons = 0

    rows_compared = 0

    csv_null_counts = [
        0 for column in columns
    ]

    jsonl_null_counts = [
        0 for column in columns
    ]

    csv_column_differences = [
        0 for column in columns
    ]

    jsonl_column_differences = [
        0 for column in columns
    ]

    missing_csv_rows = 0
    missing_jsonl_rows = 0

    with (
        csv_path.open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as csv_stream,

        jsonl_path.open(
            "r",
            encoding="utf-8"
        ) as json_stream
    ):

        reader = csv.reader(csv_stream)

        csv_header = next(
            reader,
            None
        )

        require(
            "Export reconciliation",
            f"{view}: CSV column order",
            columns,
            csv_header
        )

        for source_row in source_cursor:

            exported_csv = next(
                reader,
                None
            )

            exported_json_line = (
                json_stream.readline()
            )

            if exported_csv is None:

                missing_csv_rows += 1

            if not exported_json_line:

                missing_jsonl_rows += 1

            if (
                exported_csv is None
                or not exported_json_line
            ):

                continue

            exported_json = json.loads(
                exported_json_line
            )

            if list(exported_json) != columns:

                raise RuntimeError(
                    f"{view}: JSONL schema mismatch."
                )

            if len(exported_csv) != len(columns):

                raise RuntimeError(
                    f"{view}: CSV row width mismatch."
                )

            for index, column in enumerate(columns):

                expected = source_row[index]

                actual_csv = exported_csv[index]

                actual_json = exported_json[column]

                csv_comparisons += 1
                jsonl_comparisons += 1

                if actual_csv == NULL_TOKEN:

                    csv_null_counts[index] += 1

                if actual_json is None:

                    jsonl_null_counts[index] += 1

                if csv_value(expected) != actual_csv:

                    csv_differences += 1

                    csv_column_differences[index] += 1

                if not strict_value_equal(
                    expected,
                    actual_json
                ):

                    jsonl_differences += 1

                    jsonl_column_differences[index] += 1

            rows_compared += 1

        extra_csv_rows = sum(
            1 for row in reader
        )

        extra_jsonl_rows = sum(
            1 for line in json_stream
        )

    expected_cells = (
        expected_rows * len(columns)
    )

    require(
        "Export reconciliation",
        f"{view}: rows compared",
        expected_rows,
        rows_compared
    )

    require(
        "Export reconciliation",
        f"{view}: missing CSV rows",
        0,
        missing_csv_rows
    )

    require(
        "Export reconciliation",
        f"{view}: missing JSONL rows",
        0,
        missing_jsonl_rows
    )

    require(
        "Export reconciliation",
        f"{view}: extra CSV rows",
        0,
        extra_csv_rows
    )

    require(
        "Export reconciliation",
        f"{view}: extra JSONL rows",
        0,
        extra_jsonl_rows
    )

    require(
        "Export reconciliation",
        f"{view}: CSV cell comparisons",
        expected_cells,
        csv_comparisons
    )

    require(
        "Export reconciliation",
        f"{view}: JSONL cell comparisons",
        expected_cells,
        jsonl_comparisons
    )

    require(
        "Export reconciliation",
        f"{view}: CSV differences",
        0,
        csv_differences
    )

    require(
        "Export reconciliation",
        f"{view}: JSONL differences",
        0,
        jsonl_differences
    )

    require(
        "NULL preservation",
        f"{view}: CSV null counts",
        source_null_counts,
        csv_null_counts
    )

    require(
        "NULL preservation",
        f"{view}: JSONL null counts",
        source_null_counts,
        jsonl_null_counts
    )

    for index, column in enumerate(columns):

        require(
            "Column reconciliation",
            f"{view}.{column}: CSV differences",
            0,
            csv_column_differences[index]
        )

        require(
            "Column reconciliation",
            f"{view}.{column}: JSONL differences",
            0,
            jsonl_column_differences[index]
        )

        COLUMN_RECONCILIATION.append({
            "View": view,
            "Column": column,
            "Source_Rows": expected_rows,
            "Source_Nulls": source_null_counts[index],
            "CSV_Nulls": csv_null_counts[index],
            "JSONL_Nulls": jsonl_null_counts[index],
            "CSV_Differences": (
                csv_column_differences[index]
            ),
            "JSONL_Differences": (
                jsonl_column_differences[index]
            ),
            "Status": "PASS"
        })

    RECONCILIATION.append({
        "View": view,
        "Rows_Compared": rows_compared,
        "Columns_Compared": len(columns),
        "CSV_Cell_Comparisons": csv_comparisons,
        "JSONL_Cell_Comparisons": jsonl_comparisons,
        "CSV_Differences": csv_differences,
        "JSONL_Differences": jsonl_differences,
        "Source_Nulls": sum(source_null_counts),
        "CSV_Nulls": sum(csv_null_counts),
        "JSONL_Nulls": sum(jsonl_null_counts),
        "Status": "PASS"
    })

    log(
        f"{view}: "
        f"{expected_rows:,} rows; "
        f"{expected_cells:,} cells per format; "
        "zero differences."
    )


# =========================================================================
# 17. DATASET MANIFEST
# =========================================================================

def register_export_file(
    view,
    path,
    file_format,
    access,
    rows,
    columns
):

    require(
        "Export manifest",
        f"{view}: {file_format} file exists",
        True,
        path.is_file()
    )

    FILE_MANIFEST.append({
        "View": view,
        "Format": file_format,
        "Relative_Path": (
            path.relative_to(
                STAGING_DIR
            ).as_posix()
        ),
        "Rows": rows,
        "Columns": columns,
        "Cells": rows * columns,
        "Bytes": path.stat().st_size,
        "SHA256": sha256_file(path),
        "Access_Class": access,
        "Public_Release_Approved": False
    })


def verify_export_manifest(base_dir):

    for row in FILE_MANIFEST:

        path = (
            base_dir
            / row["Relative_Path"]
        )

        require(
            "Manifest verification",
            f"{row['Relative_Path']}: exists",
            True,
            path.is_file()
        )

        require(
            "Manifest verification",
            f"{row['Relative_Path']}: bytes",
            row["Bytes"],
            path.stat().st_size
        )

        require(
            "Manifest verification",
            f"{row['Relative_Path']}: SHA256",
            row["SHA256"],
            sha256_file(path)
        )


# =========================================================================
# 18. GOVERNANCE DOCUMENTATION
# =========================================================================

def document_governance():

    for rule_id, area, rule in GOVERNANCE_RULES:

        GOVERNANCE.append({
            "Rule_ID": rule_id,
            "Area": area,
            "Rule": rule,
            "Public_Release_Approved": False,
            "Business_Approval_Completed": False
        })

    require(
        "Governance",
        "Documented governance rules",
        25,
        len(GOVERNANCE)
    )


def write_export_readme():

    content = f"""# HR Analytical Dataset Exports

Run ID: {RUN_ID}

Source:
    Certified production SQLite database

Previous certification:
    Script 42, Version 1.1
    Run {PREVIOUS_RUN_ID}

## Data formats

CSV:
    Intended for controlled analytical imports.
    Encoding: UTF-8 with BOM.
    SQL NULL token: {NULL_TOKEN}

JSONL:
    Lossless supported SQLite value representation.
    SQL NULL is represented as JSON null.
    JSON objects preserve the original column order.
    Numeric and text values remain distinct.

## Access classifications

Restricted:
    Employee-level analytical records.
    Local authorized development only.

Internal:
    Aggregate and reference datasets.
    Not approved for public disclosure.

## Import instructions

Import CSV files using Power Query or another controlled
data ingestion tool. Disable automatic type detection
where necessary.

Replace the reserved NULL token with a true null before
applying the column types documented in the data dictionary.

Do not directly open untrusted CSV text as spreadsheet
formulas. Use explicit text types for textual fields.

Use JSONL as the authoritative lossless representation
when a column contains mixed SQLite storage types.

## Governance

Folder names do not enforce access permissions.

Restrict operating-system access to the export and
backup directories.

Do not publish employee-level records or internal
aggregate datasets to GitHub.

Review small aggregate groups for disclosure risks
before any external publication.

Clock, manufacturing and service hours must not be
summed as independent enterprise workforce hours.

Technical validation does not constitute business
KPI certification or business approval.

Public release approved: False
Business approval completed: False
"""

    path = (
        STAGING_DIR
        / "Documentation"
        / "README.md"
    )

    path.write_text(
        content,
        encoding="utf-8"
    )

    return path


# =========================================================================
# 19. CONSOLIDATED EXPORT VALIDATION
# =========================================================================

def validate_consolidated_results():

    require(
        "Consolidated validation",
        "Exported analytical views",
        EXPECTED_HR_VIEWS,
        len(INVENTORY)
    )

    require(
        "Consolidated validation",
        "Exported analytical rows",
        EXPECTED_HR_ROWS,
        sum(
            row["Rows"]
            for row in INVENTORY
        )
    )

    require(
        "Consolidated validation",
        "Exported analytical columns",
        EXPECTED_HR_COLUMNS,
        sum(
            row["Columns"]
            for row in INVENTORY
        )
    )

    require(
        "Consolidated validation",
        "Exported analytical cells",
        EXPECTED_HR_CELLS,
        sum(
            row["Cells"]
            for row in INVENTORY
        )
    )

    require(
        "Consolidated validation",
        "Analytical grains validated",
        EXPECTED_HR_VIEWS,
        len(GRAIN_RESULTS)
    )

    require(
        "Consolidated validation",
        "Null analytical keys",
        0,
        sum(
            row["Null_Key_Rows"]
            for row in GRAIN_RESULTS
        )
    )

    require(
        "Consolidated validation",
        "Duplicate analytical keys",
        0,
        sum(
            row["Duplicate_Excess_Rows"]
            for row in GRAIN_RESULTS
        )
    )

    require(
        "Consolidated validation",
        "Reconciled analytical datasets",
        EXPECTED_HR_VIEWS,
        len(RECONCILIATION)
    )

    require(
        "Consolidated validation",
        "Reconciled analytical columns",
        EXPECTED_HR_COLUMNS,
        len(COLUMN_RECONCILIATION)
    )

    require(
        "Consolidated validation",
        "Data dictionary columns",
        EXPECTED_HR_COLUMNS,
        len(DATA_DICTIONARY)
    )

    require(
        "Consolidated validation",
        "CSV comparisons",
        EXPECTED_HR_CELLS,
        sum(
            row["CSV_Cell_Comparisons"]
            for row in RECONCILIATION
        )
    )

    require(
        "Consolidated validation",
        "JSONL comparisons",
        EXPECTED_HR_CELLS,
        sum(
            row["JSONL_Cell_Comparisons"]
            for row in RECONCILIATION
        )
    )

    require(
        "Consolidated validation",
        "CSV differences",
        0,
        sum(
            row["CSV_Differences"]
            for row in RECONCILIATION
        )
    )

    require(
        "Consolidated validation",
        "JSONL differences",
        0,
        sum(
            row["JSONL_Differences"]
            for row in RECONCILIATION
        )
    )

    require(
        "Consolidated validation",
        "Total physical dataset files",
        EXPECTED_HR_VIEWS * 2,
        len(FILE_MANIFEST)
    )

    require(
        "Consolidated validation",
        "Historical evidence files verified",
        11,
        len(EVIDENCE)
    )

    require(
        "Consolidated validation",
        "Failed controls before publication",
        0,
        failed_controls()
    )


# =========================================================================
# 20. REPORT GENERATION
# =========================================================================

def generate_reports():

    report_specs = [

        (
            "847_hr_export_evidence.csv",
            EVIDENCE,
            [
                "File",
                "Expected_SHA256",
                "Actual_SHA256",
                "Verification",
                "Status"
            ]
        ),

        (
            "848_hr_export_inventory.csv",
            INVENTORY,
            [
                "View",
                "Rows",
                "Columns",
                "Cells",
                "Analytical_Key",
                "Access_Class",
                "Public_Release_Approved",
                "Status"
            ]
        ),

        (
            "849_hr_export_grain_validation.csv",
            GRAIN_RESULTS,
            [
                "View",
                "Analytical_Key",
                "Rows",
                "Null_Key_Rows",
                "Duplicate_Excess_Rows",
                "Status"
            ]
        ),

        (
            "850_hr_export_reconciliation.csv",
            RECONCILIATION,
            [
                "View",
                "Rows_Compared",
                "Columns_Compared",
                "CSV_Cell_Comparisons",
                "JSONL_Cell_Comparisons",
                "CSV_Differences",
                "JSONL_Differences",
                "Source_Nulls",
                "CSV_Nulls",
                "JSONL_Nulls",
                "Status"
            ]
        ),

        (
            "851_hr_export_column_reconciliation.csv",
            COLUMN_RECONCILIATION,
            [
                "View",
                "Column",
                "Source_Rows",
                "Source_Nulls",
                "CSV_Nulls",
                "JSONL_Nulls",
                "CSV_Differences",
                "JSONL_Differences",
                "Status"
            ]
        ),

        (
            "852_hr_export_data_dictionary.csv",
            DATA_DICTIONARY,
            [
                "View",
                "Column_Position",
                "Column",
                "SQLite_Declared_Type",
                "Observed_Storage_Types",
                "Storage_Type_Counts",
                "Rows",
                "Null_Count",
                "Non_Null_Count",
                "Mixed_Non_Null_Types",
                "Analytical_Key",
                "Access_Class",
                "CSV_Null_Token",
                "JSONL_Null_Representation",
                "Public_Release_Approved"
            ]
        ),

        (
            "853_hr_export_file_manifest.csv",
            FILE_MANIFEST,
            [
                "View",
                "Format",
                "Relative_Path",
                "Rows",
                "Columns",
                "Cells",
                "Bytes",
                "SHA256",
                "Access_Class",
                "Public_Release_Approved"
            ]
        ),

        (
            "854_hr_export_governance.csv",
            GOVERNANCE,
            [
                "Rule_ID",
                "Area",
                "Rule",
                "Public_Release_Approved",
                "Business_Approval_Completed"
            ]
        ),

        (
            "855_hr_export_database_preservation.csv",
            PRESERVATION,
            [
                "Database",
                "Expected_SHA256",
                "SHA256_Before",
                "SHA256_After",
                "Sidecars_Absent",
                "Unchanged"
            ]
        ),

        (
            "856_hr_export_validation_controls.csv",
            CONTROLS,
            [
                "Control_ID",
                "Category",
                "Description",
                "Expected",
                "Actual",
                "Status"
            ]
        ),

        (
            "857_hr_export_events.csv",
            EVENTS,
            [
                "Timestamp",
                "Event"
            ]
        )
    ]

    report_hashes = {}

    for filename, rows, fields in report_specs:

        path = RUN_ARCHIVE / filename

        write_csv(
            path,
            rows,
            fields
        )

        report_hashes[filename] = (
            sha256_file(path)
        )

    return report_hashes


# =========================================================================
# 21. CONTROLLED LOCAL PUBLICATION
# =========================================================================

def prepare_publication():

    documentation = (
        STAGING_DIR
        / "Documentation"
    )

    dictionary_path = (
        documentation
        / "hr_data_dictionary.csv"
    )

    dictionary_fields = list(
        DATA_DICTIONARY[0]
    )

    write_csv(
        dictionary_path,
        DATA_DICTIONARY,
        dictionary_fields
    )

    manifest_path = (
        documentation
        / "hr_file_manifest.csv"
    )

    write_csv(
        manifest_path,
        FILE_MANIFEST,
        list(FILE_MANIFEST[0])
    )

    readme_path = write_export_readme()

    documentation_hashes = {
        path.name: sha256_file(path)
        for path in (
            dictionary_path,
            manifest_path,
            readme_path
        )
    }

    export_manifest = {
        "Run_ID": RUN_ID,
        "Script": SCRIPT,
        "Script_Version": VERSION,
        "Previous_Run_ID": PREVIOUS_RUN_ID,
        "Previous_Summary_SHA256": (
            PREVIOUS_SUMMARY_HASH
        ),
        "Analytical_Views": len(INVENTORY),
        "Analytical_Rows": EXPECTED_HR_ROWS,
        "Analytical_Columns": EXPECTED_HR_COLUMNS,
        "Analytical_Cells": EXPECTED_HR_CELLS,
        "Dataset_Files": FILE_MANIFEST,
        "Documentation_SHA256": documentation_hashes,
        "CSV_Null_Token": NULL_TOKEN,
        "Public_Release_Approved": False,
        "Business_Approval_Completed": False,
        "Final_HR_Technical_Certification_Completed": False
    }

    manifest_path = (
        documentation
        / "hr_export_manifest.json"
    )

    write_json(
        manifest_path,
        export_manifest
    )

    documentation_hashes[
        manifest_path.name
    ] = sha256_file(manifest_path)

    return documentation_hashes


def publish_exports(documentation_hashes):

    global PUBLISHED

    require(
        "Publication",
        "All databases unchanged",
        True,
        all_databases_unchanged()
    )

    require(
        "Publication",
        "Zero failed controls",
        0,
        failed_controls()
    )

    EXPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    require(
        "Publication",
        "Publication destination absent",
        False,
        PUBLISHED_DIR.exists()
    )

    # Both locations are within the same project drive.
    # The rename publishes the completed staging directory.

    os.rename(
        STAGING_DIR,
        PUBLISHED_DIR
    )

    try:

        verify_export_manifest(
            PUBLISHED_DIR
        )

        for filename, expected_hash in (
            documentation_hashes.items()
        ):

            path = (
                PUBLISHED_DIR
                / "Documentation"
                / filename
            )

            require(
                "Published documentation",
                f"{filename}: SHA256",
                expected_hash,
                sha256_file(path)
            )

        PUBLISHED = True

    except Exception:

        # Return an unsuccessfully verified publication
        # to its original staging directory.

        if (
            PUBLISHED_DIR.exists()
            and not STAGING_DIR.exists()
        ):

            os.rename(
                PUBLISHED_DIR,
                STAGING_DIR
            )

        raise


# =========================================================================
# 22. FINAL EXECUTION SUMMARY
# =========================================================================

def build_summary(report_hashes):

    passed = (
        EXECUTION_ERROR is None
        and failed_controls() == 0
        and PUBLISHED
        and all_databases_unchanged()
        and len(RECONCILIATION)
        == EXPECTED_HR_VIEWS
    )

    restricted_views = [
        row
        for row in INVENTORY
        if row["Access_Class"] == "RESTRICTED"
    ]

    internal_views = [
        row
        for row in INVENTORY
        if row["Access_Class"] == "INTERNAL"
    ]

    return {

        "Run_ID": RUN_ID,
        "Script": SCRIPT,
        "Script_Version": VERSION,

        "Previous_Numerical_Certification_Run_ID":
            PREVIOUS_RUN_ID,

        "Previous_Numerical_Certification_Summary_SHA256":
            PREVIOUS_SUMMARY_HASH,

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Controls_Assessed":
            len(CONTROLS),

        "Controls_Passed":
            sum(
                row["Status"] == "PASS"
                for row in CONTROLS
            ),

        "Controls_Failed":
            failed_controls(),

        "HR_Views_Inventory_Validated":
            len(INVENTORY),

        "HR_Datasets_Reconciled":
            len(RECONCILIATION),

        "HR_Analytical_Rows":
            sum(
                row["Rows"]
                for row in INVENTORY
            ),

        "HR_Analytical_Columns":
            sum(
                row["Columns"]
                for row in INVENTORY
            ),

        "HR_Analytical_Cells":
            sum(
                row["Cells"]
                for row in INVENTORY
            ),

        "Analytical_Grains_Validated":
            len(GRAIN_RESULTS),

        "Null_Analytical_Key_Rows":
            sum(
                row["Null_Key_Rows"]
                for row in GRAIN_RESULTS
            ),

        "Duplicate_Analytical_Key_Rows":
            sum(
                row["Duplicate_Excess_Rows"]
                for row in GRAIN_RESULTS
            ),

        "CSV_Datasets_Generated":
            sum(
                row["Format"] == "CSV"
                for row in FILE_MANIFEST
            ),

        "JSONL_Datasets_Generated":
            sum(
                row["Format"] == "JSONL"
                for row in FILE_MANIFEST
            ),

        "Physical_Dataset_Files":
            len(FILE_MANIFEST),

        "CSV_Cell_Comparisons":
            sum(
                row["CSV_Cell_Comparisons"]
                for row in RECONCILIATION
            ),

        "JSONL_Cell_Comparisons":
            sum(
                row["JSONL_Cell_Comparisons"]
                for row in RECONCILIATION
            ),

        "Total_Export_Cell_Comparisons":
            sum(
                row["CSV_Cell_Comparisons"]
                + row["JSONL_Cell_Comparisons"]
                for row in RECONCILIATION
            ),

        "CSV_Cell_Differences":
            sum(
                row["CSV_Differences"]
                for row in RECONCILIATION
            ),

        "JSONL_Cell_Differences":
            sum(
                row["JSONL_Differences"]
                for row in RECONCILIATION
            ),

        "Source_Null_Values":
            sum(
                row["Source_Nulls"]
                for row in RECONCILIATION
            ),

        "CSV_Null_Values":
            sum(
                row["CSV_Nulls"]
                for row in RECONCILIATION
            ),

        "JSONL_Null_Values":
            sum(
                row["JSONL_Nulls"]
                for row in RECONCILIATION
            ),

        "Data_Dictionary_Columns":
            len(DATA_DICTIONARY),

        "Column_Reconciliations":
            len(COLUMN_RECONCILIATION),

        "Restricted_Datasets":
            len(restricted_views),

        "Restricted_Analytical_Rows":
            sum(
                row["Rows"]
                for row in restricted_views
            ),

        "Internal_Datasets":
            len(internal_views),

        "Internal_Analytical_Rows":
            sum(
                row["Rows"]
                for row in internal_views
            ),

        "Governance_Rules":
            len(GOVERNANCE),

        "Database_SHA256_Before":
            DATABASE_HASHES_BEFORE,

        "Database_SHA256_After":
            DATABASE_HASHES_AFTER,

        "All_Databases_Unchanged":
            all_databases_unchanged(),

        "Source_Data_Modifications": 0,

        "SQL_Definitions_Modified": False,

        "New_Foreign_Keys_Created": 0,

        "Direct_Identifier_Column_Screening_Passed":
            len(INVENTORY) == EXPECTED_HR_VIEWS,

        "Employee_Level_Analytical_Exports_Restricted":
            all(
                row["Access_Class"] == "RESTRICTED"
                for row in DATA_DICTIONARY
                if normalize_column(row["Column"])
                == "employeeid"
            )
            and len(DATA_DICTIONARY)
            == EXPECTED_HR_COLUMNS,

        "Operating_System_Access_Permissions_Verified":
            False,

        "Monetary_Certification_Applicable": False,

        "Currency_Confirmed": False,

        "Management_Hierarchy_Approved": False,

        "Historical_Headcount_Completeness_Confirmed":
            False,

        "Enterprise_Workforce_Hours_Certified": False,

        "Workforce_Turnover_Certified": False,

        "Absence_Rate_Certified": False,

        "Overtime_Rate_Certified": False,

        "Workforce_Utilization_Certified": False,

        "Compensation_Approved": False,

        "Business_KPIs_Certified": 0,

        "Business_Approval_Completed": False,

        "Public_Release_Approved": False,

        "Local_Export_Publication_Completed":
            PUBLISHED,

        "HR_Analytical_Export_Passed":
            passed,

        "Ready_For_Script_44":
            passed,

        "Final_HR_Technical_Certification_Completed":
            False,

        "Production_Database_Modified_By_This_Script":
            False,

        "Execution_Error":
            EXECUTION_ERROR,

        "Execution_Time_Seconds":
            round(
                time.perf_counter()
                - START_TIME,
                2
            ),

        "Run_Archive":
            str(RUN_ARCHIVE),

        "Published_Export_Directory":
            (
                str(PUBLISHED_DIR)
                if PUBLISHED
                else None
            ),

        "Report_SHA256":
            report_hashes
    }


# =========================================================================
# 23. MAIN EXECUTION
# =========================================================================

def main():

    global CONNECTION
    global EXECUTION_ERROR

    print("=" * 75)
    print("HR ANALYTICAL DATASET GENERATION AND EXPORT")
    print("=" * 75)

    print(f"Run ID: {RUN_ID}")
    print(f"Script version: {VERSION}")
    print(f"Previous certification: {PREVIOUS_RUN_ID}")
    print("Database access: READ ONLY")
    print("Export formats: CSV and JSONL")
    print("Public release approved: False")

    print("=" * 75)

    initialize_directories()

    documentation_hashes = {}

    try:

        log(
            "[1/12] Verifying protected databases"
        )

        verify_databases_before()

        log(
            "[2/12] Verifying historical "
            "certification evidence"
        )

        verify_previous_certification()

        log(
            "[3/12] Validating analytical registry"
        )

        verify_registry()

        log(
            "[4/12] Opening read-only "
            "production database"
        )

        CONNECTION = open_read_only_database(
            PRODUCTION_DB
        )

        log(
            "[5/12] Verifying database integrity"
        )

        verify_database_integrity(
            CONNECTION
        )

        log(
            "[6/12] Verifying enterprise inventory"
        )

        verify_enterprise_inventory(
            CONNECTION
        )

        log(
            "[7/12] Exporting and reconciling "
            "certified HR datasets"
        )

        for index, (
            view,
            specification
        ) in enumerate(
            VIEW_REGISTRY.items(),
            start=1
        ):

            (
                expected_rows,
                expected_columns,
                keys,
                access
            ) = specification

            log(
                f"Dataset {index}/"
                f"{len(VIEW_REGISTRY)}: "
                f"{view}"
            )

            columns = verify_view_inventory(
                CONNECTION,
                view,
                expected_rows,
                expected_columns,
                keys,
                access
            )

            verify_analytical_grain(
                CONNECTION,
                view,
                keys,
                expected_rows
            )

            (
                csv_path,
                jsonl_path,
                null_counts
            ) = export_dataset(
                CONNECTION,
                view,
                columns,
                keys,
                access,
                expected_rows
            )

            reconcile_dataset(
                CONNECTION,
                view,
                columns,
                keys,
                csv_path,
                jsonl_path,
                expected_rows,
                null_counts
            )

            register_export_file(
                view,
                csv_path,
                "CSV",
                access,
                expected_rows,
                expected_columns
            )

            register_export_file(
                view,
                jsonl_path,
                "JSONL",
                access,
                expected_rows,
                expected_columns
            )

        log(
            "[8/12] Documenting export governance"
        )

        document_governance()

        log(
            "[9/12] Consolidating export validation"
        )

        validate_consolidated_results()

        log(
            "[10/12] Verifying staged export files"
        )

        verify_export_manifest(
            STAGING_DIR
        )

        documentation_hashes = (
            prepare_publication()
        )

    except Exception as error:

        EXECUTION_ERROR = (
            f"{type(error).__name__}: {error}"
        )

        log(
            f"EXPORT ERROR: {EXECUTION_ERROR}"
        )

    finally:

        if CONNECTION is not None:

            try:

                CONNECTION.close()

            except Exception as error:

                EXECUTION_ERROR = (
                    EXECUTION_ERROR
                    or f"Connection close error: {error}"
                )

            CONNECTION = None

        log(
            "[11/12] Verifying final "
            "database preservation"
        )

        try:

            verify_databases_after()

        except Exception as error:

            EXECUTION_ERROR = (
                EXECUTION_ERROR
                or (
                    "Database preservation error: "
                    f"{error}"
                )
            )

        if not all_databases_unchanged():

            EXECUTION_ERROR = (
                EXECUTION_ERROR
                or "Database preservation failed."
            )

    log(
        "[12/12] Controlled local publication "
        "and final reporting"
    )

    if (
        EXECUTION_ERROR is None
        and failed_controls() == 0
    ):

        try:

            publish_exports(
                documentation_hashes
            )

            log(
                "Controlled local export "
                "publication completed."
            )

        except Exception as error:

            EXECUTION_ERROR = (
                f"{type(error).__name__}: {error}"
            )

            log(
                f"PUBLICATION ERROR: "
                f"{EXECUTION_ERROR}"
            )

    else:

        log(
            "Publication blocked. "
            "Staging evidence retained."
        )

    report_hashes = generate_reports()

    summary = build_summary(
        report_hashes
    )

    summary_path = (
        RUN_ARCHIVE
        / "858_hr_export_summary.json"
    )

    write_json(
        summary_path,
        summary
    )

    summary_hash = sha256_file(
        summary_path
    )

    if summary["Ready_For_Script_44"]:

        certificate = {
            "Run_ID": RUN_ID,
            "Script": SCRIPT,
            "Script_Version": VERSION,
            "Summary_SHA256": summary_hash,
            "Summary_Path": str(summary_path),
            "Published_Export_Directory":
                str(PUBLISHED_DIR),
            "Export_Manifest_SHA256":
                sha256_file(
                    PUBLISHED_DIR
                    / "Documentation"
                    / "hr_export_manifest.json"
                ),
            "HR_Analytical_Export_Passed": True,
            "Ready_For_Script_44": True,
            "Public_Release_Approved": False,
            "Final_HR_Technical_Certification_Completed":
                False
        }

        write_json(
            RUN_ARCHIVE
            / "859_hr_export_certificate.json",
            certificate
        )

    print()
    print("=" * 75)
    print("HR ANALYTICAL DATASET EXPORT COMPLETION")
    print("=" * 75)

    for key, value in summary.items():

        if key in (
            "Database_SHA256_Before",
            "Database_SHA256_After",
            "Report_SHA256"
        ):

            continue

        print(
            f"{key.replace('_', ' ')}: "
            f"{value}"
        )

    print(
        f"Summary SHA256: {summary_hash}"
    )

    print("=" * 75)

    print()
    print("FINAL SUMMARY JSON")

    print(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False
        )
    )

    print("=" * 75)

    if summary["Ready_For_Script_44"]:

        print(
            "HR ANALYTICAL DATASET EXPORT PASSED."
        )

        print(
            "READY FOR SCRIPT 44."
        )

        return 0

    print(
        "HR ANALYTICAL DATASET EXPORT FAILED."
    )

    print(
        "DO NOT PROCEED TO SCRIPT 44."
    )

    return 1


# =========================================================================
# 24. SCRIPT ENTRY POINT
# =========================================================================

if __name__ == "__main__":

    raise SystemExit(main())
