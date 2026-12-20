
"""
Enterprise Business Health Intelligence
Script 42: HR Numerical and Aggregation Certification
Version: 1.0

Objectives:
    1. Verify historical promotion and validation evidence.
    2. Protect all seven enterprise databases.
    3. Validate HR analytical inventory.
    4. Profile numerical values and NULL handling.
    5. Independently reconcile recorded HR aggregations.
    6. Assess cross-department workforce overlap.
    7. Document governance restrictions.
    8. Determine readiness for Script 43.

Database access: READ ONLY
Source data modifications: PROHIBITED
Business KPI certification: OUT OF SCOPE
Employee-level personal record exports: PROHIBITED
"""

from pathlib import Path
from datetime import datetime
from decimal import Decimal, InvalidOperation
from collections import defaultdict
import sqlite3
import hashlib
import math
import json
import csv
import time


# ============================================================
# 1. CONFIGURATION
# ============================================================

SCRIPT = "42"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_DIR = ROOT / "04_SQL"
DB_DIR = SQL_DIR / "Database"
DEV_DIR = DB_DIR / "Development"
BACKUP_DIR = DB_DIR / "Backups"
VALIDATION_DIR = SQL_DIR / "Validation"

PRODUCTION = (
    DB_DIR / "enterprise_business_health.db"
)

HR_DEVELOPMENT = (
    DEV_DIR / "enterprise_business_health_hr_dev.db"
)

PREVIOUS_RUN_ID = "20261212_181954_291771"

PREVIOUS_ARCHIVE = (
    BACKUP_DIR
    / "HR_Production_Promotion_Runs"
    / PREVIOUS_RUN_ID
)

PREVIOUS_SUMMARY = (
    PREVIOUS_ARCHIVE
    / "835_hr_production_promotion_summary.json"
)

INDEPENDENT_RUN_ID = "20261212_181405_218421"

INDEPENDENT_ARCHIVE = (
    BACKUP_DIR
    / "HR_Independent_Aggregation_Validation_Runs"
    / INDEPENDENT_RUN_ID
)

INDEPENDENT_SUMMARY = (
    INDEPENDENT_ARCHIVE
    / "821_hr_consolidated_validation_summary.json"
)

EXPECTED_INDEPENDENT_SUMMARY_HASH = (
    "D48490710ED88B2EAAD246CDF74A15CE"
    "CDFC893227DEE775B7443853B6C97061"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    BACKUP_DIR
    / "HR_Numerical_Certification_Runs"
    / RUN_ID
)

ABS_TOL = 1e-6
REL_TOL = 1e-12

EXPECTED_HR_HASH = (
    "737345E8B2F1A6685F23FF4D57F574AC"
    "5841D01B719162131EBF794A8634E0E1"
)

EXPECTED_PRE_HR_HASH = (
    "7E1C3547B4C6C29EB65BFBE1952024FE"
    "76359E3EA86CAACA4F6A1BF33341D998"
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
    "Production": EXPECTED_HR_HASH,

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
        EXPECTED_PRE_HR_HASH,

    "HR Development":
        EXPECTED_HR_HASH
}

PROMOTION_REPORT_HASHES = {

    "827_hr_promotion_evidence.csv":
        "CE2281C525D4CABD1C6D7DF206D06CBB"
        "71BBD4C6AB5C35A771B773A25E542C13",

    "828_hr_promotion_schema_continuity.csv":
        "3BCB73CED1A2A1CDA7F38DD41605917B"
        "E6F11EB7C2C8AEB744EAA093118940BA",

    "829_hr_promotion_content_continuity.csv":
        "4F9E3AEB9B55F44C70133EF37AF9E1A48"
        "CF61AB7FD776FDFB4D3E45A1A809FB8",

    "830_hr_promoted_view_inventory.csv":
        "0A5A27ADC14AE3F530A8626D4FF2EAEFD"
        "5B9B499B19989457B2469BDBF3ACA2D",

    "831_hr_promotion_database_preservation.csv":
        "1FC18790451E58CF56397A9FFC8404B4E"
        "A89B97FE0F2BBAC2540380F748D4B94",

    "832_hr_promotion_integrity.csv":
        "2EE969674F65B10AE3460B937A60EA1A"
        "A50D9410EAF5E70B9AFE54CBCE48CB",

    "833_hr_promotion_events.csv":
        "215E07CB30671B2E31B37CE65B59F648B"
        "DA2FA322FC4CF08C7A529D7E3A12E4A",

    "834_hr_promotion_controls.csv":
        "23202E94EBBC3BBA565DDE5E08DF079E"
        "7258F23694F6ECA77CFF6A391D1D4170"
}

# Expected rows, columns and analytical grain.

VIEW_SPECIFICATIONS = {

    "vw_hr_employee":
        (120, 12, ("EmployeeID",)),

    "vw_hr_cost_center":
        (10, 4, ("CostCenterID",)),

    "vw_hr_workforce_composition":
        (
            18, 6,
            ("CostCenterKey", "EmploymentStatusKey")
        ),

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
# 2. NUMERICAL FIELD REGISTRY
# ============================================================

NUMERIC_FIELDS = {

    "vw_hr_employee": [
        "StandardHoursPerWeek"
    ],

    "vw_hr_shift_definition": [
        "StandardBreakMinutes"
    ],

    "vw_hr_shift_roster": [
        "ScheduledHours"
    ],

    "vw_hr_time_clock": [
        "BreakMinutes",
        "RegularHours",
        "OvertimeHours",
        "RecordedTotalHours"
    ],

    "vw_hr_attendance_exception": [
        "MinutesVariance"
    ],

    "vw_hr_absence": [
        "HoursAbsent"
    ],

    "vw_hr_overtime_approval": [
        "RequestedHours",
        "ApprovedHours"
    ],

    "vw_hr_manufacturing_labor": [
        "RegularHours",
        "OvertimeHours",
        "RecordedAllocatedHours"
    ],

    "vw_hr_service_assignment": [
        "AssignedHours"
    ],

    "vw_hr_service_labor": [
        "BillableHours",
        "NonBillableHours",
        "RecordedServiceHours"
    ],

    "vw_hr_labor_reconciliation": [
        "ClockRecords",
        "ClockHours",
        "ManufacturingRecords",
        "ManufacturingHours",
        "ServiceRecords",
        "ServiceHours",
        "ClockManufacturingDifference"
    ],

    "vw_hr_roster_reconciliation": [
        "ScheduledHours",
        "RecordedTotalHours",
        "RecordedScheduleHoursDifference"
    ],

    "vw_hr_workforce_composition": [
        "RecordedEmployeeCount",
        "RecordedActiveCount",
        "RecordedInactiveCount",
        "UnknownActiveStatusCount"
    ],

    "vw_hr_monthly_schedule": [
        "RosterRecords",
        "DistinctScheduledEmployees",
        "RecordedScheduledHours",
        "MissingScheduledHoursRecords"
    ],

    "vw_hr_punch_reconciliation": [
        "PunchCount",
        "DistinctSequenceCount",
        "MissingSequenceCount",
        "OddPunchCountFlag",
        "NoPunchRecordsFlag"
    ],

    "vw_hr_monthly_attendance": [
        "ClockRecords",
        "DistinctRecordedEmployees",
        "RecordedRegularHours",
        "RecordedOvertimeHours",
        "RecordedTotalHours",
        "IncompleteClockRecords",
        "MissingTotalHoursRecords"
    ],

    "vw_hr_monthly_absence": [
        "AbsenceRecords",
        "RecordedAbsenceHours",
        "RecordedPaidAbsenceHours",
        "RecordedUnpaidAbsenceHours",
        "UnknownPaymentStatusHours",
        "MissingAbsenceHoursRecords"
    ],

    "vw_hr_monthly_overtime": [
        "ApprovalRecords",
        "RecordedRequestedHours",
        "RecordedApprovedHours",
        "RecordedClockOvertimeHours"
    ],

    "vw_hr_cost_center_performance": [
        "RecordedEmployeeCount",
        "RecordedActiveCount",
        "RecordedInactiveCount",
        "UnmatchedCostCenterRecords"
    ],

    "vw_hr_monthly_performance": [
        "RecordedScheduledHours",
        "RecordedRegularHours",
        "RecordedOvertimeHours",
        "RecordedTotalHours",
        "RecordedAbsenceHours",
        "RecordedRequestedHours",
        "RecordedApprovedHours",
        "ManufacturingAllocatedHours",
        "ServiceBillableHours",
        "ServiceNonBillableHours",
        "RecordedHireEvents",
        "RecordedTerminationEvents",
        "IncompleteClockRecords"
    ],

    "vw_hr_data_quality": [
        "AffectedRecords"
    ]
}


# ============================================================
# 3. EXECUTION STATE
# ============================================================

START_TIME = time.perf_counter()

CONTROLS = []
EVIDENCE = []
INVENTORY = []
GRAIN_RESULTS = []
NUMERIC_RESULTS = []
FORMULA_RESULTS = []
AGGREGATION_RESULTS = []
WORKFORCE_RESULTS = []
GOVERNANCE = []
PRESERVATION = []

BEFORE_HASHES = {}
AFTER_HASHES = {}

HISTORICAL_HASHES = {}

ERROR = None

CONNECTION = None

PREVIOUS_SUMMARY_HASH = None

NUMERIC_POSITIONS = 0
NUMERIC_NULLS = 0
NUMERIC_INVALID = 0

FORMULA_COMPARISONS = 0
FORMULA_DIFFERENCES = 0

AGGREGATION_COMPARISONS = 0
AGGREGATION_DIFFERENCES = 0

HR_ROWS = 0
HR_COLUMNS = 0
HR_CELLS = 0

TOTAL_ENTERPRISE_VIEWS = 0

ARCHIVE.mkdir(
    parents=True,
    exist_ok=False
)


# ============================================================
# 4. GENERAL UTILITIES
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


def quote_identifier(name):

    return '"' + name.replace('"', '""') + '"'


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

        "Expected": expected,

        "Actual": actual,

        "Status": "PASS" if passed else "FAIL"
    })

    return passed


def require(
    category,
    description,
    expected,
    actual
):

    if not control(
        category,
        description,
        expected,
        actual
    ):

        raise RuntimeError(
            f"{description}: "
            f"expected {expected!r}, "
            f"received {actual!r}"
        )


def decimal_value(value):

    if value is None:

        return None

    if isinstance(value, bool):

        raise ValueError(
            "Boolean is not a numerical measure"
        )

    if isinstance(value, str):

        value = value.strip()

        if not value:

            raise ValueError(
                "Blank numerical value"
            )

    try:

        result = Decimal(str(value))

    except (
        InvalidOperation,
        ValueError,
        TypeError
    ) as exc:

        raise ValueError(
            "Invalid numerical value"
        ) from exc

    if not result.is_finite():

        raise ValueError(
            "Non-finite numerical value"
        )

    return result


def nullable_sum(values):

    total = Decimal("0")
    count = 0

    for value in values:

        if value is not None:

            total += decimal_value(value)
            count += 1

    return total if count else None


def nullable_add(left, right):

    if left is None or right is None:

        return None

    return (
        decimal_value(left)
        + decimal_value(right)
    )


def nullable_subtract(left, right):

    if left is None or right is None:

        return None

    return (
        decimal_value(left)
        - decimal_value(right)
    )


def numeric_equal(expected, actual):

    if expected is None or actual is None:

        return expected is None and actual is None

    try:

        left = decimal_value(expected)
        right = decimal_value(actual)

        tolerance = max(
            Decimal(str(ABS_TOL)),
            Decimal(str(REL_TOL))
            * max(abs(left), abs(right))
        )

        return abs(left - right) <= tolerance

    except ValueError:

        return False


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


def write_json(path, payload):

    path.write_text(

        json.dumps(
            payload,
            indent=2,
            default=str
        ),

        encoding="utf-8"
    )


def check_sidecars(path, phase):

    for suffix in (
        "-wal",
        "-shm",
        "-journal"
    ):

        sidecar = Path(
            str(path) + suffix
        )

        require(
            "Database Protection",
            f"{phase}: no sidecar {sidecar.name}",
            False,
            sidecar.exists()
        )


def connect_readonly(path):

    connection = sqlite3.connect(

        path.resolve().as_uri() + "?mode=ro",

        uri=True,

        timeout=30
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA query_only = ON"
    )

    return connection


def fetch_rows(view, columns=None):

    identifier = quote_identifier(view)

    if columns is None:

        selection = "*"

    else:

        selection = ", ".join(
            quote_identifier(column)
            for column in columns
        )

    return [
        dict(row)
        for row in CONNECTION.execute(
            f"SELECT {selection} FROM {identifier}"
        )
    ]


def scalar(sql, parameters=()):

    return CONNECTION.execute(
        sql,
        parameters
    ).fetchone()[0]


def view_columns(view):

    cursor = CONNECTION.execute(
        f"SELECT * FROM "
        f"{quote_identifier(view)} LIMIT 0"
    )

    return [
        item[0]
        for item in cursor.description
    ]


def group_rows(rows, key_function):

    groups = defaultdict(list)

    for row in rows:

        groups[key_function(row)].append(row)

    return groups


def month_key(value):

    if value is None:

        return "__UNKNOWN__"

    text = str(value).strip()

    if not text:

        return "__UNKNOWN__"

    try:

        parsed = datetime.fromisoformat(
            text.replace("Z", "+00:00")
        )

        # SQLite strftime normalizes timezone offsets to UTC.
        if parsed.tzinfo is not None:

            from datetime import timezone

            parsed = parsed.astimezone(
                timezone.utc
            )

        return parsed.strftime("%Y-%m")

    except ValueError:

        raise RuntimeError(
            "Unsupported nonblank temporal value"
        )


def normalized_key(value):

    if value is None:

        return "__MISSING__"

    return str(value)


def status_key(value):

    if value is None:

        return "__MISSING__"

    value = str(value).strip()

    return value or "__MISSING__"


def active_status(value):

    if value in (1, "1"):

        return 1

    if value in (0, "0"):

        return 0

    return None


def distinct_nonnull(rows, column):

    return len({

        row[column]

        for row in rows

        if row[column] is not None
    })


# ============================================================
# 5. HISTORICAL EVIDENCE VERIFICATION
# ============================================================

def verify_evidence(
    archive,
    filename,
    expected_hash,
    source
):

    path = archive / filename

    require(
        "Historical Evidence",
        f"Evidence exists: {filename}",
        True,
        path.is_file()
    )

    actual_hash = sha256_file(path)

    EVIDENCE.append({

        "Source": source,

        "File": filename,

        "Expected_SHA256": expected_hash,

        "Actual_SHA256": actual_hash,

        "Status": (
            "PASS"
            if expected_hash == actual_hash
            else "FAIL"
        )
    })

    require(
        "Historical Evidence",
        f"Evidence fingerprint: {filename}",
        expected_hash,
        actual_hash
    )

    HISTORICAL_HASHES[path] = actual_hash


def verify_previous_promotion():

    global PREVIOUS_SUMMARY_HASH

    require(
        "Historical Evidence",
        "Promotion summary exists",
        True,
        PREVIOUS_SUMMARY.is_file()
    )

    PREVIOUS_SUMMARY_HASH = sha256_file(
        PREVIOUS_SUMMARY
    )

    HISTORICAL_HASHES[
        PREVIOUS_SUMMARY
    ] = PREVIOUS_SUMMARY_HASH

    summary = json.loads(
        PREVIOUS_SUMMARY.read_text(
            encoding="utf-8-sig"
        )
    )

    expected = {

        "Run_ID": PREVIOUS_RUN_ID,

        "Script": "41D",

        "Script_Version": "1.0",

        "Previous_Validation_Run_ID":
            INDEPENDENT_RUN_ID,

        "Previous_Validation_Summary_SHA256":
            EXPECTED_INDEPENDENT_SUMMARY_HASH,

        "Historical_Evidence_Files_Verified": 8,

        "Controls_Assessed": 716,

        "Controls_Passed": 716,

        "Controls_Failed": 0,

        "Source_And_Audit_Tables_Preserved": 85,

        "Source_And_Audit_Rows_Preserved": 2270350,

        "Existing_Enterprise_Views_Preserved": 97,

        "Existing_Enterprise_Rows_Preserved": 2584025,

        "Existing_Enterprise_Cells_Preserved": 51672279,

        "HR_Views_Validated": 25,

        "HR_Views_Promoted": 25,

        "HR_Analytical_Rows": 523219,

        "HR_Analytical_Columns": 220,

        "HR_Analytical_Cells": 5836328,

        "Total_Enterprise_Views": 122,

        "Total_Enterprise_Analytical_Rows": 3107244,

        "Total_Enterprise_Analytical_Cells": 57508607,

        "Production_Backup_Created": True,

        "Production_Backup_SHA256":
            EXPECTED_PRE_HR_HASH,

        "Production_Database_SHA256":
            EXPECTED_HR_HASH,

        "Candidate_Database_SHA256":
            EXPECTED_HR_HASH,

        "All_Protected_Development_Databases_Unchanged":
            True,

        "Candidate_Validation_Passed": True,

        "Production_Replacement_Performed": True,

        "Rollback_Required": False,

        "Source_Data_Modifications": 0,

        "New_Foreign_Keys_Created": 0,

        "Employee_Level_Personal_Records_Exported": 0,

        "Business_KPIs_Certified": 0,

        "HR_Production_Promotion_Passed": True,

        "Production_Database_Promoted": True,

        "Ready_For_Script_42": True,

        "Execution_Error": None
    }

    for field, value in expected.items():

        require(
            "Historical Evidence",
            f"Promotion field exists: {field}",
            True,
            field in summary
        )

        require(
            "Historical Evidence",
            f"Promotion summary: {field}",
            value,
            summary[field]
        )

    require(
        "Historical Evidence",
        "Promotion database fingerprints",
        EXPECTED_HASHES,
        summary["Database_SHA256_After"]
    )

    require(
        "Historical Evidence",
        "Promotion report manifest",
        PROMOTION_REPORT_HASHES,
        summary["Report_SHA256"]
    )

    for filename, expected_hash in (
        PROMOTION_REPORT_HASHES.items()
    ):

        verify_evidence(
            PREVIOUS_ARCHIVE,
            filename,
            expected_hash,
            "41D"
        )

    backup = (
        PREVIOUS_ARCHIVE
        / "enterprise_business_health_pre_hr.db"
    )

    require(
        "Historical Evidence",
        "Original production recovery backup exists",
        True,
        backup.is_file()
    )

    require(
        "Historical Evidence",
        "Original production recovery backup fingerprint",
        EXPECTED_PRE_HR_HASH,
        sha256_file(backup)
    )

    HISTORICAL_HASHES[
        backup
    ] = EXPECTED_PRE_HR_HASH

    log(
        "All eight production promotion reports verified."
    )


def verify_independent_validation():

    verify_evidence(

        INDEPENDENT_ARCHIVE,

        INDEPENDENT_SUMMARY.name,

        EXPECTED_INDEPENDENT_SUMMARY_HASH,

        "41C2 Summary"
    )

    summary = json.loads(
        INDEPENDENT_SUMMARY.read_text(
            encoding="utf-8-sig"
        )
    )

    expected = {

        "Run_ID": INDEPENDENT_RUN_ID,

        "Script": "41C2",

        "Script_Version": "1.2",

        "Controls_Assessed": 774,

        "Controls_Passed": 774,

        "Controls_Failed": 0,

        "Combined_Independent_Controls": 1594,

        "Combined_Validated_Views": 25,

        "Combined_Validated_Columns": 220,

        "Combined_Analytical_Rows": 523219,

        "Combined_Cell_Comparisons": 5836328,

        "Combined_Cell_Differences": 0,

        "Supplementary_Cell_Differences": 0,

        "Combined_Independent_Benchmarks": 56,

        "Exception_Categories": 0,

        "All_Databases_Unchanged": True,

        "Full_Independent_View_Coverage": True,

        "Full_Independent_Column_Coverage": True,

        "HR_Independent_Validation_Passed": True,

        "Ready_For_Script_41D": True,

        "Execution_Error": None
    }

    for field, value in expected.items():

        require(
            "Historical Evidence",
            f"Independent summary field: {field}",
            True,
            field in summary
        )

        require(
            "Historical Evidence",
            f"Independent summary value: {field}",
            value,
            summary[field]
        )

    report_hashes = summary["Report_SHA256"]

    expected_names = {

        "813_hr_aggregation_evidence.csv",

        "814_hr_aggregation_view_inventory.csv",

        "815_hr_aggregation_cell_reconciliation.csv",

        "816_hr_aggregation_validation_exceptions.csv",

        "817_hr_aggregation_benchmarks.csv",

        "818_hr_consolidated_view_validation.csv",

        "819_hr_aggregation_database_preservation.csv",

        "820_hr_aggregation_validation_controls.csv"
    }

    require(
        "Historical Evidence",
        "Independent report inventory",
        sorted(expected_names),
        sorted(report_hashes)
    )

    for filename, expected_hash in (
        report_hashes.items()
    ):

        verify_evidence(
            INDEPENDENT_ARCHIVE,
            filename,
            expected_hash,
            "41C2"
        )

    log(
        "Independent validation summary and "
        "eight supporting reports verified."
    )


# ============================================================
# 6. DATABASE PROTECTION
# ============================================================

def verify_databases_before():

    for name, path in DATABASES.items():

        require(
            "Database Protection",
            f"{name}: exists",
            True,
            path.is_file()
        )

        check_sidecars(
            path,
            "Before"
        )

        actual = sha256_file(path)

        BEFORE_HASHES[name] = actual

        require(
            "Database Protection",
            f"{name}: expected fingerprint",
            EXPECTED_HASHES[name],
            actual
        )

        log(
            f"{name}: fingerprint PASS"
        )


def verify_integrity():

    for label, path in (

        ("Production", PRODUCTION),

        ("HR Development", HR_DEVELOPMENT)
    ):

        connection = connect_readonly(path)

        try:

            integrity = [
                tuple(row)
                for row in connection.execute(
                    "PRAGMA integrity_check"
                )
            ]

            foreign_keys = sum(
                1
                for _ in connection.execute(
                    "PRAGMA foreign_key_check"
                )
            )

            require(
                "Integrity",
                f"{label}: integrity check",
                [("ok",)],
                integrity
            )

            require(
                "Integrity",
                f"{label}: foreign key violations",
                0,
                foreign_keys
            )

        finally:

            connection.close()


def verify_databases_after():

    for name, path in DATABASES.items():

        try:

            actual = sha256_file(path)

            sidecars = sum(

                Path(
                    str(path) + suffix
                ).exists()

                for suffix in (
                    "-wal",
                    "-shm",
                    "-journal"
                )
            )

        except Exception:

            actual = None
            sidecars = -1

        AFTER_HASHES[name] = actual

        unchanged = (

            actual is not None

            and actual == EXPECTED_HASHES[name]

            and actual == BEFORE_HASHES.get(name)
        )

        PRESERVATION.append({

            "Database": name,

            "SHA256_Before":
                BEFORE_HASHES.get(name),

            "SHA256_After": actual,

            "Sidecars": sidecars,

            "Unchanged": unchanged,

            "Status": (
                "PASS"
                if unchanged and sidecars == 0
                else "FAIL"
            )
        })

        control(
            "Database Preservation",
            f"{name}: unchanged",
            True,
            unchanged
        )

        control(
            "Database Preservation",
            f"{name}: final sidecar count",
            0,
            sidecars
        )

    for path, expected_hash in (
        HISTORICAL_HASHES.items()
    ):

        actual = (
            sha256_file(path)
            if path.is_file()
            else None
        )

        control(
            "Historical Preservation",
            f"Historical file unchanged: {path.name}",
            expected_hash,
            actual
        )


# ============================================================
# 7. HR INVENTORY AND ANALYTICAL GRAIN
# ============================================================

def validate_inventory():

    global HR_ROWS
    global HR_COLUMNS
    global HR_CELLS
    global TOTAL_ENTERPRISE_VIEWS

    tables = scalar("""
        SELECT COUNT(*)
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
    """)

    views = [

        row[0]

        for row in CONNECTION.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
            ORDER BY name
        """)
    ]

    TOTAL_ENTERPRISE_VIEWS = len(views)

    require(
        "Enterprise Inventory",
        "Source and audit tables",
        85,
        tables
    )

    require(
        "Enterprise Inventory",
        "Total analytical views",
        122,
        TOTAL_ENTERPRISE_VIEWS
    )

    hr_views = sorted(

        view

        for view in views

        if view.startswith("vw_hr_")
    )

    require(
        "HR Inventory",
        "Exact HR view inventory",
        sorted(VIEW_SPECIFICATIONS),
        hr_views
    )

    for view in hr_views:

        expected_rows, expected_columns, keys = (
            VIEW_SPECIFICATIONS[view]
        )

        identifier = quote_identifier(view)

        columns = view_columns(view)

        rows = scalar(
            f"SELECT COUNT(*) FROM {identifier}"
        )

        cells = rows * len(columns)

        rows_passed = control(
            "HR Inventory",
            f"{view}: rows",
            expected_rows,
            rows
        )

        columns_passed = control(
            "HR Inventory",
            f"{view}: columns",
            expected_columns,
            len(columns)
        )

        HR_ROWS += rows
        HR_COLUMNS += len(columns)
        HR_CELLS += cells

        INVENTORY.append({

            "View": view,

            "Rows": rows,

            "Columns": len(columns),

            "Cells": cells,

            "Expected_Rows": expected_rows,

            "Expected_Columns": expected_columns,

            "Status": (
                "PASS"
                if rows_passed and columns_passed
                else "FAIL"
            )
        })

        for key in keys:

            require(
                "Analytical Grain",
                f"{view}: key exists {key}",
                True,
                key in columns
            )

        null_condition = " OR ".join(

            f"{quote_identifier(key)} IS NULL"

            for key in keys
        )

        key_expression = ", ".join(
            quote_identifier(key)
            for key in keys
        )

        null_keys = scalar(
            f"""
            SELECT COUNT(*)
            FROM {identifier}
            WHERE {null_condition}
            """
        )

        duplicate_rows = scalar(
            f"""
            SELECT COALESCE(SUM(n - 1), 0)
            FROM (
                SELECT COUNT(*) AS n
                FROM {identifier}
                GROUP BY {key_expression}
                HAVING COUNT(*) > 1
            )
            """
        )

        control(
            "Analytical Grain",
            f"{view}: null analytical keys",
            0,
            null_keys
        )

        control(
            "Analytical Grain",
            f"{view}: duplicate excess rows",
            0,
            duplicate_rows
        )

        GRAIN_RESULTS.append({

            "View": view,

            "Analytical_Key": "|".join(keys),

            "Rows": rows,

            "Null_Key_Rows": null_keys,

            "Duplicate_Excess_Rows": duplicate_rows,

            "Status": (
                "PASS"
                if null_keys == 0
                and duplicate_rows == 0
                else "FAIL"
            )
        })

        log(
            f"{view}: "
            f"{rows:,} rows, "
            f"{len(columns)} columns"
        )

    require(
        "HR Inventory",
        "Combined HR rows",
        523219,
        HR_ROWS
    )

    require(
        "HR Inventory",
        "Combined HR columns",
        220,
        HR_COLUMNS
    )

    require(
        "HR Inventory",
        "Combined HR cells",
        5836328,
        HR_CELLS
    )


# ============================================================
# 8. NUMERICAL PRECISION PROFILING
# ============================================================

def profile_numeric_fields():

    global NUMERIC_POSITIONS
    global NUMERIC_NULLS
    global NUMERIC_INVALID

    for view, fields in NUMERIC_FIELDS.items():

        columns = view_columns(view)

        for field in fields:

            require(
                "Numerical Registry",
                f"{view}.{field}: exists",
                True,
                field in columns
            )

            identifier = quote_identifier(view)

            column = quote_identifier(field)

            total = 0
            nulls = 0
            invalid = 0
            negatives = 0
            zeros = 0
            text_values = 0
            fractional = 0

            minimum = None
            maximum = None

            decimal_total = Decimal("0")

            for row in CONNECTION.execute(
                f"SELECT {column} FROM {identifier}"
            ):

                value = row[0]

                total += 1

                if value is None:

                    nulls += 1
                    continue

                if isinstance(value, str):

                    text_values += 1

                try:

                    number = decimal_value(value)

                except ValueError:

                    invalid += 1
                    continue

                decimal_total += number

                negatives += number < 0

                zeros += number == 0

                fractional += (
                    number
                    != number.to_integral_value()
                )

                minimum = (

                    number

                    if minimum is None

                    else min(minimum, number)
                )

                maximum = (

                    number

                    if maximum is None

                    else max(maximum, number)
                )

            NUMERIC_POSITIONS += total
            NUMERIC_NULLS += nulls
            NUMERIC_INVALID += invalid

            control(
                "Numerical Precision",
                f"{view}.{field}: invalid values",
                0,
                invalid
            )

            expected_rows = (
                VIEW_SPECIFICATIONS[view][0]
            )

            control(
                "Numerical Precision",
                f"{view}.{field}: positions assessed",
                expected_rows,
                total
            )

            NUMERIC_RESULTS.append({

                "View": view,

                "Column": field,

                "Positions": total,

                "Null_Values": nulls,

                "Invalid_Values": invalid,

                "Negative_Values": negatives,

                "Zero_Values": zeros,

                "Text_Encoded_Values": text_values,

                "Fractional_Values": fractional,

                "Minimum": minimum,

                "Maximum": maximum,

                "Decimal_Sum": (
                    decimal_total
                    if total - nulls - invalid > 0
                    else None
                ),

                "Status": (
                    "PASS"
                    if invalid == 0
                    else "FAIL"
                )
            })

        log(
            f"Numerical profiling: "
            f"{view}, {len(fields)} fields"
        )


# ============================================================
# 9. ROW-LEVEL NUMERICAL FORMULA CERTIFICATION
# ============================================================

def validate_formula(
    view,
    target,
    inputs,
    calculation
):

    global FORMULA_COMPARISONS
    global FORMULA_DIFFERENCES

    columns = list(
        dict.fromkeys(
            list(inputs) + [target]
        )
    )

    rows = fetch_rows(
        view,
        columns
    )

    comparisons = 0
    differences = 0
    expected_nulls = 0
    actual_nulls = 0

    maximum_difference = Decimal("0")

    for row in rows:

        expected = calculation(row)

        actual = row[target]

        comparisons += 1

        expected_nulls += expected is None
        actual_nulls += actual is None

        if not numeric_equal(
            expected,
            actual
        ):

            differences += 1

        if (
            expected is not None
            and actual is not None
        ):

            difference = abs(

                decimal_value(expected)

                - decimal_value(actual)
            )

            maximum_difference = max(
                maximum_difference,
                difference
            )

    FORMULA_COMPARISONS += comparisons
    FORMULA_DIFFERENCES += differences

    control(
        "Numerical Formula",
        f"{view}.{target}: differences",
        0,
        differences
    )

    control(
        "Numerical Formula",
        f"{view}.{target}: null handling",
        expected_nulls,
        actual_nulls
    )

    FORMULA_RESULTS.append({

        "View": view,

        "Formula": target,

        "Comparisons": comparisons,

        "Differences": differences,

        "Expected_Nulls": expected_nulls,

        "Actual_Nulls": actual_nulls,

        "Maximum_Absolute_Difference":
            maximum_difference,

        "Status": (
            "PASS"
            if differences == 0
            else "FAIL"
        )
    })


def validate_row_formulas():

    validate_formula(

        "vw_hr_time_clock",

        "RecordedTotalHours",

        ["RegularHours", "OvertimeHours"],

        lambda row: nullable_add(

            row["RegularHours"],

            row["OvertimeHours"]
        )
    )

    validate_formula(

        "vw_hr_manufacturing_labor",

        "RecordedAllocatedHours",

        ["RegularHours", "OvertimeHours"],

        lambda row: nullable_add(

            row["RegularHours"],

            row["OvertimeHours"]
        )
    )

    validate_formula(

        "vw_hr_service_labor",

        "RecordedServiceHours",

        ["BillableHours", "NonBillableHours"],

        lambda row: nullable_add(

            row["BillableHours"],

            row["NonBillableHours"]
        )
    )

    validate_formula(

        "vw_hr_labor_reconciliation",

        "ClockManufacturingDifference",

        ["ClockHours", "ManufacturingHours"],

        lambda row: nullable_subtract(

            row["ClockHours"],

            row["ManufacturingHours"]
        )
    )

    validate_formula(

        "vw_hr_punch_reconciliation",

        "OddPunchCountFlag",

        ["PunchCount"],

        lambda row: int(
            row["PunchCount"] % 2 != 0
        )
    )

    validate_formula(

        "vw_hr_punch_reconciliation",

        "NoPunchRecordsFlag",

        ["PunchCount"],

        lambda row: int(
            row["PunchCount"] == 0
        )
    )

    for flag, count in (

        ("HasClockRecords", "ClockRecords"),

        (
            "HasManufacturingRecords",
            "ManufacturingRecords"
        ),

        ("HasServiceRecords", "ServiceRecords")
    ):

        validate_formula(

            "vw_hr_labor_reconciliation",

            flag,

            [count],

            lambda row, field=count: int(
                (row[field] or 0) > 0
            )
        )

    log(
        f"Formula comparisons: "
        f"{FORMULA_COMPARISONS:,}; "
        f"differences: {FORMULA_DIFFERENCES:,}"
    )


# ============================================================
# 10. AGGREGATION COMPARISON ENGINE
# ============================================================

def compare_aggregation(
    view,
    expected,
    key_fields,
    measure_fields
):

    global AGGREGATION_COMPARISONS
    global AGGREGATION_DIFFERENCES

    actual_rows = fetch_rows(
        view,
        list(key_fields) + list(measure_fields)
    )

    actual = {}

    duplicates = 0

    for row in actual_rows:

        key = tuple(
            row[field]
            for field in key_fields
        )

        if key in actual:

            duplicates += 1

        actual[key] = row

    missing = set(expected) - set(actual)

    unexpected = set(actual) - set(expected)

    control(
        "Aggregation Grain",
        f"{view}: missing groups",
        0,
        len(missing)
    )

    control(
        "Aggregation Grain",
        f"{view}: unexpected groups",
        0,
        len(unexpected)
    )

    control(
        "Aggregation Grain",
        f"{view}: duplicate groups",
        0,
        duplicates
    )

    common_keys = (
        set(expected) & set(actual)
    )

    for field in measure_fields:

        comparisons = 0
        differences = 0

        expected_nulls = 0
        actual_nulls = 0

        maximum_difference = Decimal("0")

        for key in common_keys:

            expected_value = expected[key][field]

            actual_value = actual[key][field]

            comparisons += 1

            expected_nulls += (
                expected_value is None
            )

            actual_nulls += (
                actual_value is None
            )

            if not numeric_equal(

                expected_value,

                actual_value
            ):

                differences += 1

            if (

                expected_value is not None

                and actual_value is not None
            ):

                maximum_difference = max(

                    maximum_difference,

                    abs(

                        decimal_value(expected_value)

                        - decimal_value(actual_value)
                    )
                )

        AGGREGATION_COMPARISONS += comparisons

        AGGREGATION_DIFFERENCES += differences

        control(
            "Aggregation Certification",
            f"{view}.{field}: differences",
            0,
            differences
        )

        control(
            "Aggregation Certification",
            f"{view}.{field}: null handling",
            expected_nulls,
            actual_nulls
        )

        AGGREGATION_RESULTS.append({

            "View": view,

            "Measure": field,

            "Expected_Groups": len(expected),

            "Actual_Groups": len(actual),

            "Comparisons": comparisons,

            "Differences": differences,

            "Missing_Groups": len(missing),

            "Unexpected_Groups": len(unexpected),

            "Duplicate_Groups": duplicates,

            "Expected_Nulls": expected_nulls,

            "Actual_Nulls": actual_nulls,

            "Maximum_Absolute_Difference":
                maximum_difference,

            "Status": (

                "PASS"

                if differences == 0

                and not missing

                and not unexpected

                and duplicates == 0

                else "FAIL"
            )
        })

    log(
        f"{view}: "
        f"{len(expected):,} expected groups; "
        f"{len(measure_fields)} measures"
    )


# ============================================================
# 11. WORKFORCE COMPOSITION CERTIFICATION
# ============================================================

def validate_workforce_composition():

    employees = fetch_rows(

        "vw_hr_employee",

        [
            "EmployeeID",
            "CostCenterID",
            "EmploymentStatus",
            "IsActive"
        ]
    )

    groups = group_rows(

        employees,

        lambda row: (

            normalized_key(
                row["CostCenterID"]
            ),

            status_key(
                row["EmploymentStatus"]
            )
        )
    )

    expected = {}

    for key, rows in groups.items():

        active = sum(

            active_status(
                row["IsActive"]
            ) == 1

            for row in rows
        )

        inactive = sum(

            active_status(
                row["IsActive"]
            ) == 0

            for row in rows
        )

        unknown = len(rows) - active - inactive

        expected[key] = {

            "RecordedEmployeeCount":
                len(rows),

            "RecordedActiveCount":
                active,

            "RecordedInactiveCount":
                inactive,

            "UnknownActiveStatusCount":
                unknown
        }

    compare_aggregation(

        "vw_hr_workforce_composition",

        expected,

        (
            "CostCenterKey",
            "EmploymentStatusKey"
        ),

        (
            "RecordedEmployeeCount",
            "RecordedActiveCount",
            "RecordedInactiveCount",
            "UnknownActiveStatusCount"
        )
    )

    control(
        "Workforce Certification",
        "Recorded employee population",
        120,
        len(employees)
    )

    cost_centers = {

        row["CostCenterID"]

        for row in fetch_rows(
            "vw_hr_cost_center",
            ["CostCenterID"]
        )
    }

    center_groups = group_rows(

        employees,

        lambda row: (
            normalized_key(
                row["CostCenterID"]
            ),
        )
    )

    center_expected = {}

    for key, rows in center_groups.items():

        center_expected[key] = {

            "RecordedEmployeeCount":
                len(rows),

            "RecordedActiveCount":
                sum(
                    active_status(
                        row["IsActive"]
                    ) == 1
                    for row in rows
                ),

            "RecordedInactiveCount":
                sum(
                    active_status(
                        row["IsActive"]
                    ) == 0
                    for row in rows
                ),

            "UnmatchedCostCenterRecords":
                sum(
                    row["CostCenterID"]
                    not in cost_centers
                    for row in rows
                )
        }

    compare_aggregation(

        "vw_hr_cost_center_performance",

        center_expected,

        ("CostCenterKey",),

        (
            "RecordedEmployeeCount",
            "RecordedActiveCount",
            "RecordedInactiveCount",
            "UnmatchedCostCenterRecords"
        )
    )


# ============================================================
# 12. MONTHLY SCHEDULING CERTIFICATION
# ============================================================

def validate_monthly_schedule():

    rows = fetch_rows(

        "vw_hr_shift_roster",

        [
            "RosterDate",
            "EmployeeID",
            "ScheduledHours"
        ]
    )

    groups = group_rows(

        rows,

        lambda row: (
            month_key(
                row["RosterDate"]
            ),
        )
    )

    expected = {}

    for key, group in groups.items():

        expected[key] = {

            "RosterRecords":
                len(group),

            "DistinctScheduledEmployees":
                distinct_nonnull(
                    group,
                    "EmployeeID"
                ),

            "RecordedScheduledHours":
                nullable_sum(
                    row["ScheduledHours"]
                    for row in group
                ),

            "MissingScheduledHoursRecords":
                sum(
                    row["ScheduledHours"] is None
                    for row in group
                )
        }

    compare_aggregation(

        "vw_hr_monthly_schedule",

        expected,

        ("YearMonth",),

        (
            "RosterRecords",
            "DistinctScheduledEmployees",
            "RecordedScheduledHours",
            "MissingScheduledHoursRecords"
        )
    )

    return expected


# ============================================================
# 13. MONTHLY ATTENDANCE CERTIFICATION
# ============================================================

def validate_monthly_attendance():

    rows = fetch_rows(

        "vw_hr_time_clock",

        [
            "WorkDate",
            "EmployeeID",
            "RegularHours",
            "OvertimeHours",
            "RecordedTotalHours",
            "IncompleteClockFlag"
        ]
    )

    groups = group_rows(

        rows,

        lambda row: (
            month_key(
                row["WorkDate"]
            ),
        )
    )

    expected = {}

    for key, group in groups.items():

        expected[key] = {

            "ClockRecords":
                len(group),

            "DistinctRecordedEmployees":
                distinct_nonnull(
                    group,
                    "EmployeeID"
                ),

            "RecordedRegularHours":
                nullable_sum(
                    row["RegularHours"]
                    for row in group
                ),

            "RecordedOvertimeHours":
                nullable_sum(
                    row["OvertimeHours"]
                    for row in group
                ),

            "RecordedTotalHours":
                nullable_sum(
                    row["RecordedTotalHours"]
                    for row in group
                ),

            "IncompleteClockRecords":
                sum(
                    int(row["IncompleteClockFlag"])
                    for row in group
                ),

            "MissingTotalHoursRecords":
                sum(
                    row["RecordedTotalHours"] is None
                    for row in group
                )
        }

    compare_aggregation(

        "vw_hr_monthly_attendance",

        expected,

        ("YearMonth",),

        (
            "ClockRecords",
            "DistinctRecordedEmployees",
            "RecordedRegularHours",
            "RecordedOvertimeHours",
            "RecordedTotalHours",
            "IncompleteClockRecords",
            "MissingTotalHoursRecords"
        )
    )

    return expected


# ============================================================
# 14. MONTHLY ABSENCE CERTIFICATION
# ============================================================

def validate_monthly_absence():

    rows = fetch_rows(

        "vw_hr_absence",

        [
            "AbsenceDate",
            "HoursAbsent",
            "IsPaid"
        ]
    )

    groups = group_rows(

        rows,

        lambda row: (
            month_key(
                row["AbsenceDate"]
            ),
        )
    )

    expected = {}

    for key, group in groups.items():

        expected[key] = {

            "AbsenceRecords":
                len(group),

            "RecordedAbsenceHours":
                nullable_sum(
                    row["HoursAbsent"]
                    for row in group
                ),

            "RecordedPaidAbsenceHours":
                nullable_sum(

                    row["HoursAbsent"]

                    if row["IsPaid"] in (1, "1")

                    else 0

                    for row in group
                ),

            "RecordedUnpaidAbsenceHours":
                nullable_sum(

                    row["HoursAbsent"]

                    if row["IsPaid"] in (0, "0")

                    else 0

                    for row in group
                ),

            "UnknownPaymentStatusHours":
                nullable_sum(

                    row["HoursAbsent"]

                    if row["IsPaid"]
                    not in (0, 1, "0", "1")

                    else 0

                    for row in group
                ),

            "MissingAbsenceHoursRecords":
                sum(
                    row["HoursAbsent"] is None
                    for row in group
                )
        }

    compare_aggregation(

        "vw_hr_monthly_absence",

        expected,

        ("YearMonth",),

        (
            "AbsenceRecords",
            "RecordedAbsenceHours",
            "RecordedPaidAbsenceHours",
            "RecordedUnpaidAbsenceHours",
            "UnknownPaymentStatusHours",
            "MissingAbsenceHoursRecords"
        )
    )

    paid = [

        row["HoursAbsent"]

        for row in rows

        if row["IsPaid"] in (1, "1")
    ]

    unpaid = [

        row["HoursAbsent"]

        for row in rows

        if row["IsPaid"] in (0, "0")
    ]

    unknown = [

        row["HoursAbsent"]

        for row in rows

        if row["IsPaid"]
        not in (0, 1, "0", "1")
    ]

    control(
        "Absence Benchmark",
        "Recorded absence records",
        38,
        len(rows)
    )

    control(
        "Absence Benchmark",
        "Paid absence records",
        26,
        len(paid)
    )

    control(
        "Absence Benchmark",
        "Unpaid absence records",
        12,
        len(unpaid)
    )

    control(
        "Absence Benchmark",
        "Unknown payment status records",
        0,
        len(unknown)
    )

    for label, expected_value, actual in (

        (
            "Total recorded absence hours",
            Decimal("306.71"),
            nullable_sum(
                row["HoursAbsent"]
                for row in rows
            )
        ),

        (
            "Paid absence hours",
            Decimal("210.71"),
            nullable_sum(paid)
        ),

        (
            "Unpaid absence hours",
            Decimal("96.00"),
            nullable_sum(unpaid)
        )
    ):

        control(
            "Absence Benchmark",
            label,
            True,
            numeric_equal(
                expected_value,
                actual
            )
        )

    return expected


# ============================================================
# 15. MONTHLY OVERTIME CERTIFICATION
# ============================================================

def validate_monthly_overtime():

    approvals = fetch_rows(

        "vw_hr_overtime_approval",

        [
            "WorkDate",
            "RequestedHours",
            "ApprovedHours"
        ]
    )

    clocks = fetch_rows(

        "vw_hr_time_clock",

        [
            "WorkDate",
            "OvertimeHours"
        ]
    )

    approval_groups = group_rows(

        approvals,

        lambda row: (
            month_key(
                row["WorkDate"]
            ),
        )
    )

    clock_groups = group_rows(

        clocks,

        lambda row: (
            month_key(
                row["WorkDate"]
            ),
        )
    )

    months = (
        set(approval_groups)
        | set(clock_groups)
    )

    expected = {}

    for key in months:

        approval_rows = (
            approval_groups.get(key, [])
        )

        clock_rows = (
            clock_groups.get(key, [])
        )

        expected[key] = {

            "ApprovalRecords":
                len(approval_rows),

            "RecordedRequestedHours":
                nullable_sum(
                    row["RequestedHours"]
                    for row in approval_rows
                ),

            "RecordedApprovedHours":
                nullable_sum(
                    row["ApprovedHours"]
                    for row in approval_rows
                ),

            "RecordedClockOvertimeHours":
                nullable_sum(
                    row["OvertimeHours"]
                    for row in clock_rows
                )
        }

    # Preserve SQL LEFT JOIN semantics for months
    # without any approval group.

    for key in months:

        if key not in approval_groups:

            expected[key]["ApprovalRecords"] = None

    compare_aggregation(

        "vw_hr_monthly_overtime",

        expected,

        ("YearMonth",),

        (
            "ApprovalRecords",
            "RecordedRequestedHours",
            "RecordedApprovedHours",
            "RecordedClockOvertimeHours"
        )
    )

    return expected


# ============================================================
# 16. CROSS-DEPARTMENT LABOR RECONCILIATION
# ============================================================

def employee_day_key(row):

    return (
        row["EmployeeID"],
        row["WorkDate"]
    )


def eligible_employee_day(row):

    return (

        row["EmployeeID"] is not None

        and row["WorkDate"] is not None

        and str(row["WorkDate"]).strip() != ""
    )


def validate_cross_department_labor():

    clock_rows = fetch_rows(

        "vw_hr_time_clock",

        [
            "EmployeeID",
            "WorkDate",
            "RecordedTotalHours"
        ]
    )

    manufacturing_rows = fetch_rows(

        "vw_hr_manufacturing_labor",

        [
            "EmployeeID",
            "WorkDate",
            "RecordedAllocatedHours"
        ]
    )

    service_rows = fetch_rows(

        "vw_hr_service_labor",

        [
            "EmployeeID",
            "WorkDate",
            "RecordedServiceHours"
        ]
    )

    clocks = group_rows(

        (
            row
            for row in clock_rows
            if eligible_employee_day(row)
        ),

        employee_day_key
    )

    manufacturing = group_rows(

        (
            row
            for row in manufacturing_rows
            if eligible_employee_day(row)
        ),

        employee_day_key
    )

    services = group_rows(

        (
            row
            for row in service_rows
            if eligible_employee_day(row)
        ),

        employee_day_key
    )

    clock_keys = set(clocks)

    manufacturing_keys = set(manufacturing)

    service_keys = set(services)

    all_keys = (

        clock_keys

        | manufacturing_keys

        | service_keys
    )

    expected = {}

    manufacturing_exceeds_clock = 0

    for key in all_keys:

        clock_group = clocks.get(key, [])

        manufacturing_group = (
            manufacturing.get(key, [])
        )

        service_group = services.get(key, [])

        clock_hours = nullable_sum(

            row["RecordedTotalHours"]

            for row in clock_group
        )

        manufacturing_hours = nullable_sum(

            row["RecordedAllocatedHours"]

            for row in manufacturing_group
        )

        service_hours = nullable_sum(

            row["RecordedServiceHours"]

            for row in service_group
        )

        difference = nullable_subtract(

            clock_hours,

            manufacturing_hours
        )

        if difference is not None:

            if difference < Decimal(str(-ABS_TOL)):

                manufacturing_exceeds_clock += 1

        expected[key] = {

            "ClockRecords":
                len(clock_group),

            "ClockHours":
                clock_hours,

            "ManufacturingRecords":
                len(manufacturing_group),

            "ManufacturingHours":
                manufacturing_hours,

            "ServiceRecords":
                len(service_group),

            "ServiceHours":
                service_hours,

            "HasClockRecords":
                int(bool(clock_group)),

            "HasManufacturingRecords":
                int(bool(manufacturing_group)),

            "HasServiceRecords":
                int(bool(service_group)),

            "ClockManufacturingDifference":
                difference
        }

    # Determine the actual view's missing-group count
    # convention from its SQL definition. The approved
    # 41C2 evidence remains the authoritative cell-level
    # reconciliation of this definition.

    actual_counts = fetch_rows(

        "vw_hr_labor_reconciliation",

        [
            "EmployeeID",
            "WorkDate",
            "ClockRecords",
            "ManufacturingRecords",
            "ServiceRecords"
        ]
    )

    # Absent group counts may be NULL or zero depending
    # on the approved LEFT JOIN / COALESCE definition.
    # Assess them explicitly without treating arbitrary
    # nonzero values as valid.

    missing_count_conventions = {}

    for field, source_keys in (

        ("ClockRecords", clock_keys),

        ("ManufacturingRecords", manufacturing_keys),

        ("ServiceRecords", service_keys)
    ):

        missing_values = {

            row[field]

            for row in actual_counts

            if employee_day_key(row)
            not in source_keys
        }

        valid = missing_values.issubset(
            {None, 0}
        )

        control(
            "Labor Reconciliation",
            f"{field}: absent-group values valid",
            True,
            valid
        )

        control(
            "Labor Reconciliation",
            f"{field}: consistent absent-group convention",
            True,
            len(missing_values) <= 1
        )

        missing_count_conventions[field] = (

            next(iter(missing_values))

            if len(missing_values) == 1

            else 0
        )

    for key, values in expected.items():

        for field, source_keys in (

            ("ClockRecords", clock_keys),

            (
                "ManufacturingRecords",
                manufacturing_keys
            ),

            ("ServiceRecords", service_keys)
        ):

            if key not in source_keys:

                values[field] = (
                    missing_count_conventions[field]
                )

    compare_aggregation(

        "vw_hr_labor_reconciliation",

        expected,

        ("EmployeeID", "WorkDate"),

        (
            "ClockRecords",
            "ClockHours",
            "ManufacturingRecords",
            "ManufacturingHours",
            "ServiceRecords",
            "ServiceHours",
            "HasClockRecords",
            "HasManufacturingRecords",
            "HasServiceRecords",
            "ClockManufacturingDifference"
        )
    )

    metrics = {

        "Clock_Employee_Days":
            len(clock_keys),

        "Manufacturing_Employee_Days":
            len(manufacturing_keys),

        "Service_Employee_Days":
            len(service_keys),

        "Clock_Manufacturing_Overlap":
            len(
                clock_keys
                & manufacturing_keys
            ),

        "Manufacturing_Without_Clock":
            len(
                manufacturing_keys
                - clock_keys
            ),

        "Service_Without_Clock":
            len(
                service_keys
                - clock_keys
            ),

        "Clock_Service_Overlap":
            len(
                clock_keys
                & service_keys
            ),

        "Manufacturing_Service_Overlap":
            len(
                manufacturing_keys
                & service_keys
            ),

        "Manufacturing_Exceeds_Clock":
            manufacturing_exceeds_clock,

        "Combined_Employee_Day_Union":
            len(all_keys),

        "Excluded_Clock_Records":
            sum(
                not eligible_employee_day(row)
                for row in clock_rows
            ),

        "Excluded_Manufacturing_Records":
            sum(
                not eligible_employee_day(row)
                for row in manufacturing_rows
            ),

        "Excluded_Service_Records":
            sum(
                not eligible_employee_day(row)
                for row in service_rows
            )
    }

    historical_benchmarks = {

        "Clock_Employee_Days": 52961,

        "Manufacturing_Employee_Days": 52964,

        "Service_Employee_Days": 2135,

        "Clock_Manufacturing_Overlap": 52961,

        "Manufacturing_Without_Clock": 3,

        "Service_Without_Clock": 2135,

        "Manufacturing_Exceeds_Clock": 0,

        "Combined_Employee_Day_Union": 55099
    }

    for name, value in metrics.items():

        expected_value = (
            historical_benchmarks.get(name)
        )

        if expected_value is not None:

            passed = control(
                "Workforce Benchmark",
                name,
                expected_value,
                value
            )

            status = (
                "PASS" if passed else "FAIL"
            )

        else:

            status = "DIAGNOSTIC"

        WORKFORCE_RESULTS.append({

            "Metric": name,

            "Expected": expected_value,

            "Actual": value,

            "Status": status,

            "Business_Approval": False
        })

    log(
        f"Combined employee-day population: "
        f"{len(all_keys):,}"
    )

    log(
        "Clock, manufacturing and service hours "
        "remain separate analytical measures."
    )


# ============================================================
# 17. CONSOLIDATED MONTHLY PERFORMANCE
# ============================================================

def validate_monthly_performance(
    schedule,
    attendance,
    absence,
    overtime
):

    manufacturing_rows = fetch_rows(

        "vw_hr_manufacturing_labor",

        [
            "WorkDate",
            "RecordedAllocatedHours"
        ]
    )

    service_rows = fetch_rows(

        "vw_hr_service_labor",

        [
            "WorkDate",
            "BillableHours",
            "NonBillableHours"
        ]
    )

    events = fetch_rows(

        "vw_hr_employment_events",

        [
            "EventDate",
            "EventType"
        ]
    )

    manufacturing_groups = group_rows(

        manufacturing_rows,

        lambda row: (
            month_key(row["WorkDate"]),
        )
    )

    service_groups = group_rows(

        service_rows,

        lambda row: (
            month_key(row["WorkDate"]),
        )
    )

    event_groups = group_rows(

        events,

        lambda row: (
            month_key(row["EventDate"]),
        )
    )

    months = (

        set(schedule)

        | set(attendance)

        | set(absence)

        | set(overtime)

        | set(manufacturing_groups)

        | set(service_groups)

        | set(event_groups)
    )

    expected = {}

    for key in months:

        schedule_values = (
            schedule.get(key, {})
        )

        attendance_values = (
            attendance.get(key, {})
        )

        absence_values = (
            absence.get(key, {})
        )

        overtime_values = (
            overtime.get(key, {})
        )

        manufacturing_group = (
            manufacturing_groups.get(key, [])
        )

        service_group = (
            service_groups.get(key, [])
        )

        event_group = (
            event_groups.get(key, [])
        )

        expected[key] = {

            "RecordedScheduledHours":
                schedule_values.get(
                    "RecordedScheduledHours"
                ),

            "RecordedRegularHours":
                attendance_values.get(
                    "RecordedRegularHours"
                ),

            "RecordedOvertimeHours":
                attendance_values.get(
                    "RecordedOvertimeHours"
                ),

            "RecordedTotalHours":
                attendance_values.get(
                    "RecordedTotalHours"
                ),

            "RecordedAbsenceHours":
                absence_values.get(
                    "RecordedAbsenceHours"
                ),

            "RecordedRequestedHours":
                overtime_values.get(
                    "RecordedRequestedHours"
                ),

            "RecordedApprovedHours":
                overtime_values.get(
                    "RecordedApprovedHours"
                ),

            "ManufacturingAllocatedHours":
                nullable_sum(
                    row["RecordedAllocatedHours"]
                    for row in manufacturing_group
                ),

            "ServiceBillableHours":
                nullable_sum(
                    row["BillableHours"]
                    for row in service_group
                ),

            "ServiceNonBillableHours":
                nullable_sum(
                    row["NonBillableHours"]
                    for row in service_group
                ),

            "RecordedHireEvents":
                sum(
                    row["EventType"] == "Hire"
                    for row in event_group
                )
                if event_group
                else None,

            "RecordedTerminationEvents":
                sum(
                    row["EventType"] == "Termination"
                    for row in event_group
                )
                if event_group
                else None,

            "IncompleteClockRecords":
                attendance_values.get(
                    "IncompleteClockRecords"
                )
        }

    compare_aggregation(

        "vw_hr_monthly_performance",

        expected,

        ("YearMonth",),

        tuple(
            NUMERIC_FIELDS[
                "vw_hr_monthly_performance"
            ]
        )
    )

    hire_events = sum(

        row["EventType"] == "Hire"

        for row in events
    )

    termination_events = sum(

        row["EventType"] == "Termination"

        for row in events
    )

    control(
        "Employment Benchmark",
        "Recorded hire events",
        120,
        hire_events
    )

    control(
        "Employment Benchmark",
        "Recorded termination events",
        13,
        termination_events
    )


# ============================================================
# 18. GOVERNANCE AND BUSINESS LIMITATIONS
# ============================================================

def document_governance():

    rules = [

        (
            "Database Protection",
            "All enterprise databases remain read-only.",
            "TECHNICAL_CONTROL"
        ),

        (
            "Employee Privacy",
            "Employee-level records must not be "
            "published in public portfolio outputs.",
            "RESTRICTED"
        ),

        (
            "Workforce Composition",
            "Recorded employee population is not "
            "automatically historical headcount.",
            "BUSINESS_REVIEW_REQUIRED"
        ),

        (
            "Management Hierarchy",
            "Unresolved manager references prohibit "
            "approved organizational hierarchy analysis.",
            "BUSINESS_REVIEW_REQUIRED"
        ),

        (
            "Employment Events",
            "Recorded hires and terminations do not "
            "independently establish turnover rates.",
            "BUSINESS_REVIEW_REQUIRED"
        ),

        (
            "Attendance",
            "Recorded clock hours do not automatically "
            "represent approved payable hours.",
            "BUSINESS_REVIEW_REQUIRED"
        ),

        (
            "Scheduling",
            "Recorded scheduled hours are not "
            "automatically approved capacity.",
            "BUSINESS_REVIEW_REQUIRED"
        ),

        (
            "Absence",
            "Paid and unpaid absence classifications "
            "follow recorded source indicators.",
            "TECHNICAL_DEFINITION"
        ),

        (
            "Absence Rate",
            "A valid workforce exposure denominator "
            "requires business approval.",
            "BUSINESS_REVIEW_REQUIRED"
        ),

        (
            "Overtime",
            "Requested, approved and clock overtime "
            "must remain separate measures.",
            "TECHNICAL_DEFINITION"
        ),

        (
            "Overtime Rate",
            "An approved denominator and overtime "
            "policy are required.",
            "BUSINESS_REVIEW_REQUIRED"
        ),

        (
            "Manufacturing Labor",
            "Allocated manufacturing hours may "
            "overlap recorded clock hours.",
            "NON_ADDITIVE"
        ),

        (
            "Service Labor",
            "Service billable and nonbillable hours "
            "must remain separately identifiable.",
            "TECHNICAL_DEFINITION"
        ),

        (
            "Enterprise Workforce Hours",
            "Clock, manufacturing and service hours "
            "must not be added as independent totals.",
            "NON_ADDITIVE"
        ),

        (
            "Utilization",
            "Recorded allocations do not independently "
            "establish approved workforce utilization.",
            "BUSINESS_REVIEW_REQUIRED"
        ),

        (
            "Cost Centers",
            "Current employee cost center assignments "
            "do not establish historical assignments.",
            "BUSINESS_REVIEW_REQUIRED"
        ),

        (
            "Numerical Precision",
            "Decimal reconciliation uses absolute "
            "tolerance 1e-6 and relative tolerance 1e-12.",
            "TECHNICAL_DEFINITION"
        ),

        (
            "Missing Values",
            "Missing numerical values are not "
            "automatically converted to zero.",
            "TECHNICAL_DEFINITION"
        ),

        (
            "Negative Values",
            "Negative values are profiled and not "
            "automatically deleted or corrected.",
            "DIAGNOSTIC"
        ),

        (
            "Distinct Employees",
            "Monthly distinct employee counts "
            "must not be summed into annual headcount.",
            "NON_ADDITIVE"
        ),

        (
            "Monetary Precision",
            "HR views exclude compensation measures; "
            "monetary certification is not applicable.",
            "OUT_OF_SCOPE"
        ),

        (
            "Currency",
            "No currency certification is performed.",
            "OUT_OF_SCOPE"
        ),

        (
            "Payroll",
            "Payroll compensation and liabilities "
            "require separate departmental validation.",
            "OUT_OF_SCOPE"
        ),

        (
            "Data Quality",
            "Known source anomalies remain documented "
            "without modifying source records.",
            "DIAGNOSTIC"
        ),

        (
            "Public Release",
            "Technical certification does not "
            "authorize public release.",
            "RESTRICTED"
        ),

        (
            "Business Approval",
            "No business KPI is certified by "
            "this technical validation script.",
            "BUSINESS_REVIEW_REQUIRED"
        ),

        (
            "Export Readiness",
            "Script 43 must enforce dataset-level "
            "privacy and export restrictions.",
            "TECHNICAL_CONTROL"
        )
    ]

    for index, (area, rule, status) in enumerate(
        rules,
        start=1
    ):

        GOVERNANCE.append({

            "Rule_ID": f"HR_NUM_{index:03d}",

            "Area": area,

            "Rule": rule,

            "Status": status,

            "Business_Approval": False
        })

    control(
        "Governance",
        "Governance rules documented",
        27,
        len(GOVERNANCE)
    )


# ============================================================
# 19. REPORT GENERATION
# ============================================================

def generate_reports():

    specifications = [

        (
            "836_hr_numerical_evidence.csv",
            EVIDENCE,
            [
                "Source",
                "File",
                "Expected_SHA256",
                "Actual_SHA256",
                "Status"
            ]
        ),

        (
            "837_hr_certified_view_inventory.csv",
            INVENTORY,
            [
                "View",
                "Rows",
                "Columns",
                "Cells",
                "Expected_Rows",
                "Expected_Columns",
                "Status"
            ]
        ),

        (
            "838_hr_analytical_grain_certification.csv",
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
            "839_hr_numerical_field_profiles.csv",
            NUMERIC_RESULTS,
            [
                "View",
                "Column",
                "Positions",
                "Null_Values",
                "Invalid_Values",
                "Negative_Values",
                "Zero_Values",
                "Text_Encoded_Values",
                "Fractional_Values",
                "Minimum",
                "Maximum",
                "Decimal_Sum",
                "Status"
            ]
        ),

        (
            "840_hr_numerical_formula_certification.csv",
            FORMULA_RESULTS,
            [
                "View",
                "Formula",
                "Comparisons",
                "Differences",
                "Expected_Nulls",
                "Actual_Nulls",
                "Maximum_Absolute_Difference",
                "Status"
            ]
        ),

        (
            "841_hr_aggregation_certification.csv",
            AGGREGATION_RESULTS,
            [
                "View",
                "Measure",
                "Expected_Groups",
                "Actual_Groups",
                "Comparisons",
                "Differences",
                "Missing_Groups",
                "Unexpected_Groups",
                "Duplicate_Groups",
                "Expected_Nulls",
                "Actual_Nulls",
                "Maximum_Absolute_Difference",
                "Status"
            ]
        ),

        (
            "842_hr_workforce_overlap_diagnostics.csv",
            WORKFORCE_RESULTS,
            [
                "Metric",
                "Expected",
                "Actual",
                "Status",
                "Business_Approval"
            ]
        ),

        (
            "843_hr_numerical_governance.csv",
            GOVERNANCE,
            [
                "Rule_ID",
                "Area",
                "Rule",
                "Status",
                "Business_Approval"
            ]
        ),

        (
            "844_hr_numerical_database_preservation.csv",
            PRESERVATION,
            [
                "Database",
                "SHA256_Before",
                "SHA256_After",
                "Sidecars",
                "Unchanged",
                "Status"
            ]
        ),

        (
            "845_hr_numerical_validation_controls.csv",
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

    for filename, rows, fields in specifications:

        path = ARCHIVE / filename

        write_csv(
            path,
            rows,
            fields
        )

        hashes[filename] = sha256_file(path)

    return hashes


# ============================================================
# 20. MAIN EXECUTION
# ============================================================

print("=" * 75)

print(
    "HR NUMERICAL AND AGGREGATION CERTIFICATION"
)

print("=" * 75)

print("Run ID:", RUN_ID)

print("Script version:", VERSION)

print("Previous promotion run:", PREVIOUS_RUN_ID)

print("Database access: READ ONLY")

print("Absolute tolerance:", ABS_TOL)

print("Relative tolerance:", REL_TOL)

print("=" * 75)

try:

    # --------------------------------------------------------
    # PHASE 1: HISTORICAL EVIDENCE
    # --------------------------------------------------------

    log(
        "[1/13] Verifying historical promotion evidence"
    )

    verify_previous_promotion()

    verify_independent_validation()

    # --------------------------------------------------------
    # PHASE 2: DATABASE PROTECTION
    # --------------------------------------------------------

    log(
        "[2/13] Verifying protected databases"
    )

    verify_databases_before()

    # --------------------------------------------------------
    # PHASE 3: INTEGRITY
    # --------------------------------------------------------

    log(
        "[3/13] Verifying database integrity"
    )

    verify_integrity()

    CONNECTION = connect_readonly(
        PRODUCTION
    )

    require(
        "Database Protection",
        "SQLite query-only mode",
        1,
        scalar("PRAGMA query_only")
    )

    # --------------------------------------------------------
    # PHASE 4: INVENTORY AND GRAIN
    # --------------------------------------------------------

    log(
        "[4/13] Certifying HR inventory "
        "and analytical grains"
    )

    validate_inventory()

    # --------------------------------------------------------
    # PHASE 5: NUMERICAL PROFILING
    # --------------------------------------------------------

    log(
        "[5/13] Profiling numerical precision"
    )

    profile_numeric_fields()

    # --------------------------------------------------------
    # PHASE 6: NUMERICAL FORMULAS
    # --------------------------------------------------------

    log(
        "[6/13] Independently validating "
        "row-level numerical formulas"
    )

    validate_row_formulas()

    # --------------------------------------------------------
    # PHASE 7: WORKFORCE
    # --------------------------------------------------------

    log(
        "[7/13] Certifying workforce "
        "and cost-center composition"
    )

    validate_workforce_composition()

    # --------------------------------------------------------
    # PHASE 8: SCHEDULING
    # --------------------------------------------------------

    log(
        "[8/13] Certifying monthly scheduling"
    )

    schedule = validate_monthly_schedule()

    # --------------------------------------------------------
    # PHASE 9: ATTENDANCE
    # --------------------------------------------------------

    log(
        "[9/13] Certifying monthly attendance"
    )

    attendance = validate_monthly_attendance()

    # --------------------------------------------------------
    # PHASE 10: ABSENCE AND OVERTIME
    # --------------------------------------------------------

    log(
        "[10/13] Certifying absence and overtime"
    )

    absence = validate_monthly_absence()

    overtime = validate_monthly_overtime()

    # --------------------------------------------------------
    # PHASE 11: CROSS-DEPARTMENT LABOR
    # --------------------------------------------------------

    log(
        "[11/13] Certifying cross-department "
        "labor reconciliation"
    )

    validate_cross_department_labor()

    # --------------------------------------------------------
    # PHASE 12: CONSOLIDATED PERFORMANCE
    # --------------------------------------------------------

    log(
        "[12/13] Certifying consolidated "
        "monthly performance"
    )

    validate_monthly_performance(

        schedule,

        attendance,

        absence,

        overtime
    )

    # --------------------------------------------------------
    # PHASE 13: GOVERNANCE
    # --------------------------------------------------------

    log(
        "[13/13] Documenting governance "
        "and certification boundaries"
    )

    document_governance()

except BaseException as exc:

    ERROR = (
        f"{type(exc).__name__}: {exc}"
    )

    log(
        f"CERTIFICATION ERROR: {ERROR}"
    )

finally:

    if CONNECTION is not None:

        CONNECTION.close()

        CONNECTION = None

    try:

        verify_databases_after()

    except BaseException as exc:

        preservation_error = (
            f"{type(exc).__name__}: {exc}"
        )

        ERROR = (

            preservation_error

            if ERROR is None

            else ERROR + " | " + preservation_error
        )

    # --------------------------------------------------------
    # FINAL CERTIFICATION GATES
    # --------------------------------------------------------

    expected_numeric_fields = sum(

        len(fields)

        for fields in NUMERIC_FIELDS.values()
    )

    expected_numeric_positions = sum(

        VIEW_SPECIFICATIONS[view][0]
        * len(fields)

        for view, fields in NUMERIC_FIELDS.items()
    )

    expected_formula_comparisons = (

        52967

        + 68859

        + 2872

        + 55099

        + 2 * 52967

        + 3 * 55099
    )

    expected_aggregation_comparisons = (

        18 * 4

        + 10 * 4

        + 36 * 4

        + 36 * 7

        + 28 * 6

        + 36 * 4

        + 55099 * 10

        + 68 * 13
    )

    control(
        "Final Certification",
        "Historical evidence files verified",
        17,
        sum(
            row["Status"] == "PASS"
            for row in EVIDENCE
        )
    )

    control(
        "Final Certification",
        "HR analytical views assessed",
        25,
        len(INVENTORY)
    )

    control(
        "Final Certification",
        "HR analytical grains assessed",
        25,
        len(GRAIN_RESULTS)
    )

    control(
        "Final Certification",
        "Registered numerical fields assessed",
        expected_numeric_fields,
        len(NUMERIC_RESULTS)
    )

    control(
        "Final Certification",
        "Registered numerical positions assessed",
        expected_numeric_positions,
        NUMERIC_POSITIONS
    )

    control(
        "Final Certification",
        "Invalid numerical values",
        0,
        NUMERIC_INVALID
    )

    control(
        "Final Certification",
        "Formula definitions assessed",
        9,
        len(FORMULA_RESULTS)
    )

    control(
        "Final Certification",
        "Formula comparisons completed",
        expected_formula_comparisons,
        FORMULA_COMPARISONS
    )

    control(
        "Final Certification",
        "Formula differences",
        0,
        FORMULA_DIFFERENCES
    )

    control(
        "Final Certification",
        "Aggregation comparisons completed",
        expected_aggregation_comparisons,
        AGGREGATION_COMPARISONS
    )

    control(
        "Final Certification",
        "Aggregation differences",
        0,
        AGGREGATION_DIFFERENCES
    )

    control(
        "Final Certification",
        "Aggregation datasets assessed",
        8,
        len({
            row["View"]
            for row in AGGREGATION_RESULTS
        })
    )

    control(
        "Final Certification",
        "Governance rules documented",
        27,
        len(GOVERNANCE)
    )

    all_databases_unchanged = (

        len(PRESERVATION) == 7

        and all(

            row["Status"] == "PASS"

            for row in PRESERVATION
        )
    )

    control(
        "Final Certification",
        "All seven databases unchanged",
        True,
        all_databases_unchanged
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

        and failed_controls == 0

        and all_databases_unchanged

        and HR_ROWS == 523219

        and HR_COLUMNS == 220

        and HR_CELLS == 5836328

        and TOTAL_ENTERPRISE_VIEWS == 122
    )

    # --------------------------------------------------------
    # FINAL SUMMARY
    # --------------------------------------------------------

    summary = {

        "Run_ID": RUN_ID,

        "Script": SCRIPT,

        "Script_Version": VERSION,

        "Previous_Promotion_Run_ID":
            PREVIOUS_RUN_ID,

        "Previous_Promotion_Summary_SHA256":
            PREVIOUS_SUMMARY_HASH,

        "Independent_Validation_Run_ID":
            INDEPENDENT_RUN_ID,

        "Independent_Validation_Summary_SHA256":
            EXPECTED_INDEPENDENT_SUMMARY_HASH,

        "Historical_Evidence_Files_Verified":
            sum(
                row["Status"] == "PASS"
                for row in EVIDENCE
            ),

        "Historical_Independent_Controls":
            1594,

        "Historical_Independent_Cell_Comparisons":
            5836328,

        "Controls_Assessed":
            len(CONTROLS),

        "Controls_Passed":
            passed_controls,

        "Controls_Failed":
            failed_controls,

        "HR_Views_Assessed":
            len(INVENTORY),

        "HR_Views_Inventory_Validated":
            sum(
                row["Status"] == "PASS"
                for row in INVENTORY
            ),

        "HR_Analytical_Rows":
            HR_ROWS,

        "HR_Analytical_Columns":
            HR_COLUMNS,

        "HR_Analytical_Cells":
            HR_CELLS,

        "Analytical_Grains_Assessed":
            len(GRAIN_RESULTS),

        "Analytical_Grains_Validated":
            sum(
                row["Status"] == "PASS"
                for row in GRAIN_RESULTS
            ),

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

        "Numerical_Fields_Registered":
            expected_numeric_fields,

        "Numerical_Fields_Assessed":
            len(NUMERIC_RESULTS),

        "Numerical_Positions_Assessed":
            NUMERIC_POSITIONS,

        "Numerical_Null_Values":
            NUMERIC_NULLS,

        "Invalid_Numerical_Values":
            NUMERIC_INVALID,

        "Formula_Definitions_Assessed":
            len(FORMULA_RESULTS),

        "Formula_Comparisons":
            FORMULA_COMPARISONS,

        "Formula_Differences":
            FORMULA_DIFFERENCES,

        "Aggregation_Datasets_Assessed":
            len({
                row["View"]
                for row in AGGREGATION_RESULTS
            }),

        "Aggregation_Measures_Assessed":
            len(AGGREGATION_RESULTS),

        "Aggregation_Comparisons":
            AGGREGATION_COMPARISONS,

        "Aggregation_Differences":
            AGGREGATION_DIFFERENCES,

        "Aggregation_Measures_Passed":
            sum(
                row["Status"] == "PASS"
                for row in AGGREGATION_RESULTS
            ),

        "Workforce_Diagnostics":
            len(WORKFORCE_RESULTS),

        "Governance_Rules":
            len(GOVERNANCE),

        "Total_Enterprise_Views":
            TOTAL_ENTERPRISE_VIEWS,

        "Numeric_Absolute_Tolerance":
            ABS_TOL,

        "Numeric_Relative_Tolerance":
            REL_TOL,

        "Database_SHA256_Before":
            BEFORE_HASHES,

        "Database_SHA256_After":
            AFTER_HASHES,

        "All_Databases_Unchanged":
            all_databases_unchanged,

        "Source_Data_Modifications":
            0,

        "SQL_Definitions_Modified":
            False,

        "New_Foreign_Keys_Created":
            0,

        "Employee_Level_Personal_Records_Exported":
            0,

        "Monetary_Analytical_Fields_Assessed":
            0,

        "Full_Monetary_Precision_Certified":
            False,

        "Monetary_Certification_Applicable":
            False,

        "Currency_Confirmed":
            False,

        "Registered_Numerical_Field_Certification_Passed":
            technical_passed,

        "Final_Aggregation_Certification_Completed":
            technical_passed,

        "Management_Hierarchy_Approved":
            False,

        "Historical_Headcount_Completeness_Confirmed":
            False,

        "Enterprise_Workforce_Hours_Certified":
            False,

        "Workforce_Turnover_Certified":
            False,

        "Absence_Rate_Certified":
            False,

        "Overtime_Rate_Certified":
            False,

        "Workforce_Utilization_Certified":
            False,

        "Compensation_Approved":
            False,

        "Business_KPIs_Certified":
            0,

        "Business_Approval_Completed":
            False,

        "Public_Release_Approved":
            False,

        "HR_Numerical_Aggregation_Certification_Passed":
            technical_passed,

        "Ready_For_Script_43":
            technical_passed,

        "Final_HR_Technical_Certification_Completed":
            False,

        "Production_Database_Modified_By_This_Script":
            False,

        "Execution_Error":
            ERROR,

        "Execution_Time_Seconds":
            round(
                time.perf_counter() - START_TIME,
                2
            ),

        "Run_Archive":
            str(ARCHIVE)
    }

    try:

        summary["Report_SHA256"] = (
            generate_reports()
        )

        write_json(

            ARCHIVE
            / "846_hr_numerical_certification_summary.json",

            summary
        )

    except BaseException as exc:

        technical_passed = False

        summary["Execution_Error"] = (
            f"Report generation failed: "
            f"{type(exc).__name__}: {exc}"
        )

        summary[
            "HR_Numerical_Aggregation_Certification_Passed"
        ] = False

        summary[
            "Registered_Numerical_Field_Certification_Passed"
        ] = False

        summary[
            "Final_Aggregation_Certification_Completed"
        ] = False

        summary[
            "Ready_For_Script_43"
        ] = False

        log(
            summary["Execution_Error"]
        )

    # --------------------------------------------------------
    # CONSOLE COMPLETION REPORT
    # --------------------------------------------------------

    print()

    print("=" * 75)

    print(
        "HR NUMERICAL AND AGGREGATION "
        "CERTIFICATION COMPLETION"
    )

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
            "HR numerical certification "
            "did not pass all required controls."
        )

        print(
            "Review the failed controls and "
            "certification reports before Script 43."
        )

        raise SystemExit(1)

    print(
        "HR NUMERICAL AND AGGREGATION "
        "CERTIFICATION PASSED."
    )

    print(
        "READY FOR SCRIPT 43."
    )
