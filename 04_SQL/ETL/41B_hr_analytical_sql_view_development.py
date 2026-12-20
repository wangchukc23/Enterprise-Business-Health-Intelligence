"""
Enterprise Business Health Intelligence
Script 41B: HR Analytical SQL View Development
Version: 1.0

Production database: READ ONLY
Development database: Isolated candidate
Business KPI certification: Not authorized
"""

from pathlib import Path
from datetime import datetime
from collections import Counter
import sqlite3
import hashlib
import shutil
import json
import csv
import time
import sys
import os


# ============================================================
# 1. CONFIGURATION
# ============================================================

VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DB_DIR = ROOT / "04_SQL" / "Database"
DEV_DIR = DB_DIR / "Development"
VALIDATION_DIR = ROOT / "04_SQL" / "Validation"

PREVIOUS_RUN = "20261212_142942_764950"

PREVIOUS_ARCHIVE = (
    DB_DIR / "Backups"
    / "HR_Supplementary_Validation_Runs"
    / PREVIOUS_RUN
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    DB_DIR / "Backups"
    / "HR_SQL_Development_Runs"
    / RUN_ID
)

ARCHIVE.mkdir(parents=True, exist_ok=False)
DEV_DIR.mkdir(parents=True, exist_ok=True)
VALIDATION_DIR.mkdir(parents=True, exist_ok=True)

PRODUCTION = DB_DIR / "enterprise_business_health.db"

DEVELOPMENT = (
    DEV_DIR / "enterprise_business_health_hr_dev.db"
)

CANDIDATE = ARCHIVE / "hr_development_candidate.db"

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
        DEV_DIR / "enterprise_business_health_inventory_dev.db"
}

EXPECTED_SOURCE_TABLES = 85
EXPECTED_SOURCE_ROWS = 2270350

EXPECTED_EXISTING_VIEWS = 97
EXPECTED_EXISTING_VIEW_ROWS = 2584025
EXPECTED_EXISTING_VIEW_CELLS = 51672279

EXPECTED_HR_VIEWS = 25
EXPECTED_TOTAL_VIEWS = 122

START = time.perf_counter()

CONTROLS = []
EVIDENCE = []
INVENTORY = []
GRAINS = []
PRESERVATION = []
CONTINUITY = []
DEPENDENCIES = []
BENCHMARKS = []
GOVERNANCE = []

BEFORE = {}
AFTER = {}

PREVIOUS = {}
CONNECTION = None

ERROR = None
COMMITTED = False
PUBLISHED = False

CANDIDATE_HASH = None
DEVELOPMENT_HASH = None


# ============================================================
# 2. COMMON UTILITIES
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
            lambda: stream.read(1024 * 1024), b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def q(identifier):
    return '"' + identifier.replace('"', '""') + '"'


def control(category, description, expected, actual):

    passed = expected == actual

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
        category, description, expected, actual
    ):
        raise RuntimeError(
            f"{description}: expected {expected!r}, "
            f"received {actual!r}"
        )


def write_csv(name, rows):

    path = ARCHIVE / name

    with path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as stream:

        if not rows:
            stream.write("No_Records\n")
            return

        fields = list(dict.fromkeys(
            key for row in rows for key in row
        ))

        writer = csv.DictWriter(
            stream,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(rows)


def readonly_connection(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True
    )

    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def scalar(connection, sql, parameters=()):

    return connection.execute(
        sql, parameters
    ).fetchone()[0]


def count_rows(connection, table):

    return scalar(
        connection,
        f"SELECT COUNT(*) FROM {q(table)}"
    )


def columns(connection, table):

    return [
        row[1]
        for row in connection.execute(
            f"PRAGMA table_info({q(table)})"
        )
    ]


def database_fingerprints():

    result = {}

    for label, path in DATABASES.items():

        require(
            "Database protection",
            f"{label} exists",
            True,
            path.is_file()
        )

        for suffix in ("-wal", "-journal", "-shm"):

            require(
                "Database protection",
                f"{label}: no {suffix} sidecar",
                False,
                Path(str(path) + suffix).exists()
            )

        result[label] = sha256_file(path)

    return result


# ============================================================
# 3. HISTORICAL EVIDENCE
# ============================================================

def verify_previous_evidence():

    global PREVIOUS

    summary_path = (
        PREVIOUS_ARCHIVE
        / "792_hr_supplementary_summary.json"
    )

    PREVIOUS = json.loads(
        summary_path.read_text(
            encoding="utf-8-sig"
        )
    )

    expected = {
        "Run_ID": PREVIOUS_RUN,
        "Script": "41A2",
        "Script_Version": "1.0",
        "Controls_Assessed": 817,
        "Controls_Passed": 817,
        "Controls_Failed": 0,
        "Historical_Evidence_Files_Verified": 16,
        "Temporal_Fields_Assessed": 59,
        "Unparseable_Temporal_Values": 0,
        "Relationship_Candidates_Assessed": 193,
        "Relationships_With_Exact_Unmatched": 18,
        "Candidate_Keys_Assessed": 74,
        "Technically_Unique_Keys": 70,
        "Numeric_Fields_Assessed": 23,
        "Invalid_Numeric_Values": 0,
        "Workforce_Diagnostics": 60,
        "All_Databases_Unchanged": True,
        "HR_Supplementary_Validation_Passed": True,
        "Ready_For_Script_41B_Design_Review": True,
        "Production_Database_Promoted": False,
        "Execution_Error": None
    }

    for key, value in expected.items():

        require(
            "Historical evidence",
            key,
            value,
            PREVIOUS.get(key)
        )

    expected_hashes = {
        "783_hr_supplementary_evidence.csv":
            "7B53588E57BC3FE01B0F189D2F29D28815DCD7D15BD4D0ACB8F856ADC1AE461B",

        "784_hr_temporal_format_validation.csv":
            "2ADF6F8BB4D20E81DE1EDB703B74A1B798F506815D1A01AAEFF638026CD97FB2",

        "785_hr_relationship_reconciliation.csv":
            "8608A6C51E84EE515A133A51413F15B20EFF4CCCEA08640B53D2C07CD2BC9AA1",

        "786_hr_analytical_grain_validation.csv":
            "0F2FE6CF45E6BDA545611B8E1F7C7B9613B70527D1A962BBB692BC83C858446E",

        "787_hr_numeric_monetary_validation.csv":
            "AECF4BC13E10C6B6E7D75B6A3DA0781CAC3A91BF7BC541385CF650019CEE3EBA",

        "788_hr_workforce_reconciliation.csv":
            "0E591170E80B591006504438CB16435935521376070947111A0C8017701921CD",

        "789_hr_analytical_design_feasibility.csv":
            "2CFA18BCE1540C652D68A22BD16EAFC69B0547DA83ECCC4EA635B8B181D2AF8F",

        "790_hr_database_preservation.csv":
            "A143A8A69C29B2A7FBE77B76256A21FC233AB5498992E520FB5AF18B209742D3",

        "791_hr_supplementary_controls.csv":
            "A686041469147BF6BFD53E5B615F4412DE962BA69F9998A38236A5FE3DA7803D"
    }

    require(
        "Historical evidence",
        "Summary report fingerprints",
        expected_hashes,
        PREVIOUS["Report_SHA256"]
    )

    for name, expected_hash in expected_hashes.items():

        actual = sha256_file(
            PREVIOUS_ARCHIVE / name
        )

        require(
            "Historical evidence",
            name,
            expected_hash,
            actual
        )

        EVIDENCE.append({
            "File": name,
            "Expected_SHA256": expected_hash,
            "Actual_SHA256": actual,
            "Status": "PASS"
        })

    with (
        PREVIOUS_ARCHIVE
        / "791_hr_supplementary_controls.csv"
    ).open(
        "r", encoding="utf-8-sig", newline=""
    ) as stream:

        prior_controls = list(
            csv.DictReader(stream)
        )

    require(
        "Historical evidence",
        "Previous control count",
        817,
        len(prior_controls)
    )

    require(
        "Historical evidence",
        "Previous nonpassing controls",
        0,
        sum(
            row["Status"] != "PASS"
            for row in prior_controls
        )
    )


# ============================================================
# 4. DATABASE OBJECT FINGERPRINTING
# ============================================================

def object_fingerprint(connection, name):

    field_names = columns(connection, name)

    digest = hashlib.sha256()

    digest.update(
        json.dumps(
            field_names,
            ensure_ascii=False
        ).encode("utf-8")
    )

    order_by = ", ".join(
        q(column) for column in field_names
    )

    cursor = connection.execute(
        f"SELECT * FROM {q(name)} "
        f"ORDER BY {order_by}"
    )

    rows = 0

    for row in cursor:

        payload = json.dumps(
            row,
            ensure_ascii=False,
            separators=(",", ":"),
            default=str
        ).encode("utf-8")

        digest.update(
            len(payload).to_bytes(8, "big")
        )

        digest.update(payload)
        rows += 1

    return {
        "Rows": rows,
        "Columns": len(field_names),
        "Cells": rows * len(field_names),
        "Content_SHA256":
            digest.hexdigest().upper()
    }


def schema_inventory(connection):

    return {
        (kind, name): sql
        for kind, name, sql in connection.execute("""
            SELECT type, name, sql
            FROM sqlite_master
            WHERE name NOT LIKE 'sqlite_%'
        """)
    }


def baseline_inventory(connection):

    objects = schema_inventory(connection)

    tables = sorted(
        name for kind, name in objects
        if kind == "table"
    )

    views = sorted(
        name for kind, name in objects
        if kind == "view"
    )

    require(
        "Baseline",
        "Source and audit tables",
        EXPECTED_SOURCE_TABLES,
        len(tables)
    )

    require(
        "Baseline",
        "Existing analytical views",
        EXPECTED_EXISTING_VIEWS,
        len(views)
    )

    results = {}

    for name in tables + views:

        results[name] = object_fingerprint(
            connection, name
        )

        log(
            f"Baseline: {name}: "
            f"{results[name]['Rows']:,} rows"
        )

    require(
        "Baseline",
        "Source and audit rows",
        EXPECTED_SOURCE_ROWS,
        sum(
            results[name]["Rows"]
            for name in tables
        )
    )

    require(
        "Baseline",
        "Existing analytical rows",
        EXPECTED_EXISTING_VIEW_ROWS,
        sum(
            results[name]["Rows"]
            for name in views
        )
    )

    require(
        "Baseline",
        "Existing analytical cells",
        EXPECTED_EXISTING_VIEW_CELLS,
        sum(
            results[name]["Cells"]
            for name in views
        )
    )

    return objects, results


# ============================================================
# 5. HR ANALYTICAL VIEW DEFINITIONS
# ============================================================

VIEWS = {}


def register(name, grain, sql, source=None):

    VIEWS[name] = {
        "Grain": grain,
        "SQL": sql.strip(),
        "Source": source
    }


# ------------------------------------------------------------
# VIEW 01: EMPLOYEE MASTER
# Restricted technical layer.
# No names, addresses, email or individual compensation.
# ------------------------------------------------------------

register(
    "vw_hr_employee",
    ["EmployeeID"],
    """
    SELECT
        EmployeeID,
        CostCenterID,
        JobFamily,
        JobLevel,
        WorkLocation,
        HireDate,
        TerminationDate,
        EmploymentStatus,
        IsActive,
        PayClass,
        OvertimeEligible,
        CAST(
            NULLIF(TRIM(StandardHoursPerWeek), '')
            AS REAL
        ) AS StandardHoursPerWeek
    FROM Employee
    """,
    "Employee"
)


# ------------------------------------------------------------
# VIEW 02: COST CENTER
# ------------------------------------------------------------

register(
    "vw_hr_cost_center",
    ["CostCenterID"],
    """
    SELECT
        CostCenterID,
        CostCenterName,
        ParentCostCenterID,
        IsActive
    FROM CostCenter
    """,
    "CostCenter"
)


# ------------------------------------------------------------
# VIEW 03: WORKFORCE COMPOSITION
# Current recorded population, not historical headcount.
# ------------------------------------------------------------

register(
    "vw_hr_workforce_composition",
    ["CostCenterKey", "EmploymentStatusKey"],
    """
    SELECT
        COALESCE(
            CAST(CostCenterID AS TEXT),
            '__MISSING__'
        ) AS CostCenterKey,

        COALESCE(
            NULLIF(TRIM(EmploymentStatus), ''),
            '__MISSING__'
        ) AS EmploymentStatusKey,

        COUNT(*) AS RecordedEmployeeCount,

        SUM(
            CASE WHEN IsActive = 1
            THEN 1 ELSE 0 END
        ) AS RecordedActiveCount,

        SUM(
            CASE WHEN IsActive = 0
            THEN 1 ELSE 0 END
        ) AS RecordedInactiveCount,

        SUM(
            CASE
                WHEN IsActive IS NULL
                  OR IsActive NOT IN (0, 1)
                THEN 1 ELSE 0
            END
        ) AS UnknownActiveStatusCount

    FROM vw_hr_employee

    GROUP BY
        CostCenterKey,
        EmploymentStatusKey
    """
)


# ------------------------------------------------------------
# VIEW 04: EMPLOYMENT EVENTS
# ------------------------------------------------------------

register(
    "vw_hr_employment_events",
    ["EmployeeID", "EventType"],
    """
    SELECT
        EmployeeID,
        'Hire' AS EventType,
        HireDate AS EventDate,
        CostCenterID AS CurrentCostCenterID
    FROM vw_hr_employee
    WHERE NULLIF(TRIM(HireDate), '') IS NOT NULL

    UNION ALL

    SELECT
        EmployeeID,
        'Termination' AS EventType,
        TerminationDate AS EventDate,
        CostCenterID AS CurrentCostCenterID
    FROM vw_hr_employee
    WHERE NULLIF(TRIM(TerminationDate), '') IS NOT NULL
    """
)


# ------------------------------------------------------------
# VIEW 05: SHIFT DEFINITION
# ------------------------------------------------------------

register(
    "vw_hr_shift_definition",
    ["ShiftDefinitionID"],
    """
    SELECT
        ShiftDefinitionID,
        ShiftCode,
        ShiftName,
        Department,
        WorkCenterID AS RecordedWorkCenterID,
        StartTime,
        EndTime,
        StandardBreakMinutes,
        ShiftType,
        IsOvernight,
        IsActive
    FROM ShiftDefinition
    """,
    "ShiftDefinition"
)


# ------------------------------------------------------------
# VIEW 06: SHIFT ASSIGNMENT
# ------------------------------------------------------------

register(
    "vw_hr_shift_assignment",
    ["EmployeeShiftAssignmentID"],
    """
    SELECT
        EmployeeShiftAssignmentID,
        EmployeeID,
        ShiftDefinitionID,
        EffectiveStartDate,
        EffectiveEndDate,
        WorkCenterID AS RecordedWorkCenterID,
        IsPrimary,

        CASE
            WHEN NULLIF(
                TRIM(EffectiveEndDate), ''
            ) IS NULL
            THEN 1 ELSE 0
        END AS IsOpenEnded

    FROM EmployeeShiftAssignment
    """,
    "EmployeeShiftAssignment"
)


# ------------------------------------------------------------
# VIEW 07: SHIFT ROSTER
# ------------------------------------------------------------

register(
    "vw_hr_shift_roster",
    ["EmployeeShiftRosterID"],
    """
    SELECT
        EmployeeShiftRosterID,
        EmployeeID,
        RosterDate,
        ShiftDefinitionID,
        WorkCenterID AS RecordedWorkCenterID,
        ScheduledStartTime,
        ScheduledEndTime,

        CAST(
            NULLIF(TRIM(ScheduledHours), '')
            AS REAL
        ) AS ScheduledHours,

        RosterStatus

    FROM EmployeeShiftRoster
    """,
    "EmployeeShiftRoster"
)


# ------------------------------------------------------------
# VIEW 08: MONTHLY SCHEDULE
# ------------------------------------------------------------

register(
    "vw_hr_monthly_schedule",
    ["YearMonth"],
    """
    SELECT
        COALESCE(
            strftime('%Y-%m', RosterDate),
            '__UNKNOWN__'
        ) AS YearMonth,

        COUNT(*) AS RosterRecords,

        COUNT(
            DISTINCT EmployeeID
        ) AS DistinctScheduledEmployees,

        SUM(ScheduledHours) AS RecordedScheduledHours,

        COUNT(*) - COUNT(
            ScheduledHours
        ) AS MissingScheduledHoursRecords

    FROM vw_hr_shift_roster
    GROUP BY YearMonth
    """
)


# ------------------------------------------------------------
# VIEW 09: TIME CLOCK
# ------------------------------------------------------------

register(
    "vw_hr_time_clock",
    ["TimeClockEntryID"],
    """
    SELECT
        TimeClockEntryID,
        EmployeeID,
        PayrollPeriodID,
        WorkDate,
        ShiftDefinitionID,
        EmployeeShiftRosterID,

        OvertimeApprovalID AS RecordedOvertimeApprovalID,

        WorkCenterID AS RecordedWorkCenterID,
        WorkOrderID AS RecordedWorkOrderID,

        WorkOrderOperationID
            AS RecordedWorkOrderOperationID,

        ClockInTime,
        ClockOutTime,
        BreakMinutes,

        CAST(
            NULLIF(TRIM(RegularHours), '')
            AS REAL
        ) AS RegularHours,

        CAST(
            NULLIF(TRIM(OvertimeHours), '')
            AS REAL
        ) AS OvertimeHours,

        CASE
            WHEN NULLIF(TRIM(RegularHours), '') IS NULL
              OR NULLIF(TRIM(OvertimeHours), '') IS NULL
            THEN NULL

            ELSE
                CAST(RegularHours AS REAL)
                + CAST(OvertimeHours AS REAL)

        END AS RecordedTotalHours,

        ClockStatus,

        CASE
            WHEN NULLIF(TRIM(ClockInTime), '') IS NULL
              OR NULLIF(TRIM(ClockOutTime), '') IS NULL
            THEN 1 ELSE 0
        END AS IncompleteClockFlag

    FROM TimeClockEntry
    """,
    "TimeClockEntry"
)


# ------------------------------------------------------------
# VIEW 10: TIME CLOCK PUNCH
# Restricted technical detail.
# ------------------------------------------------------------

register(
    "vw_hr_time_clock_punch",
    ["TimeClockPunchID"],
    """
    SELECT
        TimeClockPunchID,
        EmployeeID,
        PayrollPeriodID,
        WorkDate,
        EmployeeShiftRosterID,
        TimeClockEntryID,
        WorkCenterID AS RecordedWorkCenterID,
        PunchTimestamp,
        PunchType,
        PunchSource,
        SequenceNumber

    FROM TimeClockPunch
    """,
    "TimeClockPunch"
)


# ------------------------------------------------------------
# VIEW 11: PUNCH RECONCILIATION
# ------------------------------------------------------------

register(
    "vw_hr_punch_reconciliation",
    ["TimeClockEntryID"],
    """
    WITH punch_summary AS (

        SELECT
            TimeClockEntryID,
            COUNT(*) AS PunchCount,

            COUNT(
                DISTINCT SequenceNumber
            ) AS DistinctSequenceCount,

            COUNT(*) - COUNT(
                SequenceNumber
            ) AS MissingSequenceCount

        FROM vw_hr_time_clock_punch

        WHERE TimeClockEntryID IS NOT NULL

        GROUP BY TimeClockEntryID
    )

    SELECT
        c.TimeClockEntryID,
        c.EmployeeID,
        c.WorkDate,

        COALESCE(
            p.PunchCount, 0
        ) AS PunchCount,

        COALESCE(
            p.DistinctSequenceCount, 0
        ) AS DistinctSequenceCount,

        COALESCE(
            p.MissingSequenceCount, 0
        ) AS MissingSequenceCount,

        CASE
            WHEN COALESCE(p.PunchCount, 0) % 2 = 1
            THEN 1 ELSE 0
        END AS OddPunchCountFlag,

        CASE
            WHEN p.TimeClockEntryID IS NULL
            THEN 1 ELSE 0
        END AS NoPunchRecordsFlag

    FROM vw_hr_time_clock c

    LEFT JOIN punch_summary p
        ON c.TimeClockEntryID = p.TimeClockEntryID
    """
)


# ------------------------------------------------------------
# VIEW 12: ATTENDANCE EXCEPTION
# ------------------------------------------------------------

register(
    "vw_hr_attendance_exception",
    ["AttendanceExceptionID"],
    """
    SELECT
        AttendanceExceptionID,
        EmployeeID,
        PayrollPeriodID,
        WorkDate,
        ShiftDefinitionID,
        EmployeeShiftRosterID,
        TimeClockEntryID,
        ExceptionType,
        Severity,

        CAST(
            NULLIF(TRIM(MinutesVariance), '')
            AS REAL
        ) AS MinutesVariance,

        Status,
        ReviewedDate

    FROM AttendanceException
    """,
    "AttendanceException"
)


# ------------------------------------------------------------
# VIEW 13: MONTHLY ATTENDANCE
# ------------------------------------------------------------

register(
    "vw_hr_monthly_attendance",
    ["YearMonth"],
    """
    SELECT
        COALESCE(
            strftime('%Y-%m', WorkDate),
            '__UNKNOWN__'
        ) AS YearMonth,

        COUNT(*) AS ClockRecords,

        COUNT(
            DISTINCT EmployeeID
        ) AS DistinctRecordedEmployees,

        SUM(RegularHours) AS RecordedRegularHours,
        SUM(OvertimeHours) AS RecordedOvertimeHours,
        SUM(RecordedTotalHours) AS RecordedTotalHours,

        SUM(
            IncompleteClockFlag
        ) AS IncompleteClockRecords,

        COUNT(*) - COUNT(
            RecordedTotalHours
        ) AS MissingTotalHoursRecords

    FROM vw_hr_time_clock

    GROUP BY YearMonth
    """
)


# ------------------------------------------------------------
# VIEW 14: ABSENCE
# ------------------------------------------------------------

register(
    "vw_hr_absence",
    ["EmployeeAbsenceID"],
    """
    SELECT
        EmployeeAbsenceID,
        EmployeeID,
        PayrollPeriodID,
        AbsenceDate,
        EmployeeShiftRosterID,
        AbsenceType,

        CAST(
            NULLIF(TRIM(HoursAbsent), '')
            AS REAL
        ) AS HoursAbsent,

        IsPaid,
        ApprovedDate

    FROM EmployeeAbsence
    """,
    "EmployeeAbsence"
)


# ------------------------------------------------------------
# VIEW 15: MONTHLY ABSENCE
# ------------------------------------------------------------

register(
    "vw_hr_monthly_absence",
    ["YearMonth"],
    """
    SELECT
        COALESCE(
            strftime('%Y-%m', AbsenceDate),
            '__UNKNOWN__'
        ) AS YearMonth,

        COUNT(*) AS AbsenceRecords,

        SUM(HoursAbsent) AS RecordedAbsenceHours,

        SUM(
            CASE WHEN IsPaid = 1
            THEN HoursAbsent ELSE 0 END
        ) AS RecordedPaidAbsenceHours,

        SUM(
            CASE WHEN IsPaid = 0
            THEN HoursAbsent ELSE 0 END
        ) AS RecordedUnpaidAbsenceHours,

        SUM(
            CASE
                WHEN IsPaid IS NULL
                  OR IsPaid NOT IN (0, 1)
                THEN HoursAbsent ELSE 0
            END
        ) AS UnknownPaymentStatusHours,

        COUNT(*) - COUNT(
            HoursAbsent
        ) AS MissingAbsenceHoursRecords

    FROM vw_hr_absence

    GROUP BY YearMonth
    """
)


# ------------------------------------------------------------
# VIEW 16: OVERTIME APPROVAL
# ------------------------------------------------------------

register(
    "vw_hr_overtime_approval",
    ["OvertimeApprovalID"],
    """
    SELECT
        OvertimeApprovalID,
        EmployeeID,
        PayrollPeriodID,
        WorkDate,
        EmployeeShiftRosterID,
        WorkCenterID AS RecordedWorkCenterID,
        WorkOrderID AS RecordedWorkOrderID,

        WorkOrderOperationID
            AS RecordedWorkOrderOperationID,

        CAST(
            NULLIF(TRIM(RequestedHours), '')
            AS REAL
        ) AS RequestedHours,

        CAST(
            NULLIF(TRIM(ApprovedHours), '')
            AS REAL
        ) AS ApprovedHours,

        ReasonCode,
        ApprovedDate,
        Status

    FROM OvertimeApproval
    """,
    "OvertimeApproval"
)


# ------------------------------------------------------------
# VIEW 17: MONTHLY OVERTIME
# Separate measures; no direct approval-to-clock join.
# ------------------------------------------------------------

register(
    "vw_hr_monthly_overtime",
    ["YearMonth"],
    """
    WITH approvals AS (

        SELECT
            COALESCE(
                strftime('%Y-%m', WorkDate),
                '__UNKNOWN__'
            ) AS YearMonth,

            COUNT(*) AS ApprovalRecords,

            SUM(RequestedHours)
                AS RecordedRequestedHours,

            SUM(ApprovedHours)
                AS RecordedApprovedHours

        FROM vw_hr_overtime_approval

        GROUP BY YearMonth
    ),

    clock AS (

        SELECT
            COALESCE(
                strftime('%Y-%m', WorkDate),
                '__UNKNOWN__'
            ) AS YearMonth,

            SUM(OvertimeHours)
                AS RecordedClockOvertimeHours

        FROM vw_hr_time_clock

        GROUP BY YearMonth
    ),

    months AS (

        SELECT YearMonth FROM approvals

        UNION

        SELECT YearMonth FROM clock
    )

    SELECT
        m.YearMonth,
        a.ApprovalRecords,
        a.RecordedRequestedHours,
        a.RecordedApprovedHours,
        c.RecordedClockOvertimeHours

    FROM months m

    LEFT JOIN approvals a
        ON m.YearMonth = a.YearMonth

    LEFT JOIN clock c
        ON m.YearMonth = c.YearMonth
    """
)


# ------------------------------------------------------------
# VIEW 18: MANUFACTURING LABOR
# Monetary and unresolved attribution fields restricted.
# ------------------------------------------------------------

register(
    "vw_hr_manufacturing_labor",
    ["LaborTimeEntryID"],
    """
    SELECT
        LaborTimeEntryID,
        PayrollPeriodID,
        EmployeeID,
        WorkOrderID AS RecordedWorkOrderID,

        WorkOrderOperationID
            AS RecordedWorkOrderOperationID,

        TimeClockEntryID,
        WorkDate,
        LaborType,

        CAST(
            NULLIF(TRIM(RegularHours), '')
            AS REAL
        ) AS RegularHours,

        CAST(
            NULLIF(TRIM(OvertimeHours), '')
            AS REAL
        ) AS OvertimeHours,

        CASE
            WHEN NULLIF(TRIM(RegularHours), '') IS NULL
              OR NULLIF(TRIM(OvertimeHours), '') IS NULL
            THEN NULL

            ELSE
                CAST(RegularHours AS REAL)
                + CAST(OvertimeHours AS REAL)

        END AS RecordedAllocatedHours

    FROM LaborTimeEntry
    """,
    "LaborTimeEntry"
)


# ------------------------------------------------------------
# VIEW 19: SERVICE ASSIGNMENT
# ------------------------------------------------------------

register(
    "vw_hr_service_assignment",
    ["ServiceEngagementAssignmentID"],
    """
    SELECT
        ServiceEngagementAssignmentID,
        ServiceEngagementID,
        EmployeeID,
        AssignedRole,

        CAST(
            NULLIF(TRIM(AssignedHours), '')
            AS REAL
        ) AS AssignedHours,

        Status

    FROM ServiceEngagementAssignment
    """,
    "ServiceEngagementAssignment"
)


# ------------------------------------------------------------
# VIEW 20: SERVICE LABOR
# ------------------------------------------------------------

register(
    "vw_hr_service_labor",
    ["ServiceTimeEntryID"],
    """
    SELECT
        ServiceTimeEntryID,
        ServiceEngagementID,
        ServiceEngagementAssignmentID,
        EmployeeID,
        WorkDate,

        CAST(
            NULLIF(TRIM(BillableHours), '')
            AS REAL
        ) AS BillableHours,

        CAST(
            NULLIF(TRIM(NonBillableHours), '')
            AS REAL
        ) AS NonBillableHours,

        CASE
            WHEN NULLIF(TRIM(BillableHours), '') IS NULL
              OR NULLIF(TRIM(NonBillableHours), '') IS NULL
            THEN NULL

            ELSE
                CAST(BillableHours AS REAL)
                + CAST(NonBillableHours AS REAL)

        END AS RecordedServiceHours,

        BillingStatus

    FROM ServiceTimeEntry
    """,
    "ServiceTimeEntry"
)


# ------------------------------------------------------------
# VIEW 21: LABOR RECONCILIATION
# Employee-day grain; no additive enterprise hours.
# ------------------------------------------------------------

register(
    "vw_hr_labor_reconciliation",
    ["EmployeeID", "WorkDate"],
    """
    WITH clock AS (

        SELECT
            EmployeeID,
            WorkDate,
            COUNT(*) AS ClockRecords,
            SUM(RecordedTotalHours) AS ClockHours

        FROM vw_hr_time_clock

        WHERE EmployeeID IS NOT NULL
          AND NULLIF(TRIM(WorkDate), '') IS NOT NULL

        GROUP BY EmployeeID, WorkDate
    ),

    manufacturing AS (

        SELECT
            EmployeeID,
            WorkDate,
            COUNT(*) AS ManufacturingRecords,

            SUM(RecordedAllocatedHours)
                AS ManufacturingHours

        FROM vw_hr_manufacturing_labor

        WHERE EmployeeID IS NOT NULL
          AND NULLIF(TRIM(WorkDate), '') IS NOT NULL

        GROUP BY EmployeeID, WorkDate
    ),

    service AS (

        SELECT
            EmployeeID,
            WorkDate,
            COUNT(*) AS ServiceRecords,

            SUM(RecordedServiceHours)
                AS ServiceHours

        FROM vw_hr_service_labor

        WHERE EmployeeID IS NOT NULL
          AND NULLIF(TRIM(WorkDate), '') IS NOT NULL

        GROUP BY EmployeeID, WorkDate
    ),

    employee_days AS (

        SELECT EmployeeID, WorkDate FROM clock

        UNION

        SELECT EmployeeID, WorkDate FROM manufacturing

        UNION

        SELECT EmployeeID, WorkDate FROM service
    )

    SELECT
        d.EmployeeID,
        d.WorkDate,

        c.ClockRecords,
        c.ClockHours,

        m.ManufacturingRecords,
        m.ManufacturingHours,

        s.ServiceRecords,
        s.ServiceHours,

        CASE
            WHEN c.EmployeeID IS NOT NULL
            THEN 1 ELSE 0
        END AS HasClockRecords,

        CASE
            WHEN m.EmployeeID IS NOT NULL
            THEN 1 ELSE 0
        END AS HasManufacturingRecords,

        CASE
            WHEN s.EmployeeID IS NOT NULL
            THEN 1 ELSE 0
        END AS HasServiceRecords,

        CASE
            WHEN c.ClockHours IS NOT NULL
             AND m.ManufacturingHours IS NOT NULL

            THEN c.ClockHours - m.ManufacturingHours

            ELSE NULL
        END AS ClockManufacturingDifference

    FROM employee_days d

    LEFT JOIN clock c
        ON d.EmployeeID = c.EmployeeID
       AND d.WorkDate = c.WorkDate

    LEFT JOIN manufacturing m
        ON d.EmployeeID = m.EmployeeID
       AND d.WorkDate = m.WorkDate

    LEFT JOIN service s
        ON d.EmployeeID = s.EmployeeID
       AND d.WorkDate = s.WorkDate
    """
)


# ------------------------------------------------------------
# VIEW 22: ROSTER RECONCILIATION
# Exact identifier matching with separate consistency flags.
# ------------------------------------------------------------

register(
    "vw_hr_roster_reconciliation",
    ["TimeClockEntryID"],
    """
    SELECT
        c.TimeClockEntryID,
        c.EmployeeID,
        c.WorkDate,
        c.EmployeeShiftRosterID,

        r.RosterDate,
        r.ScheduledHours,
        c.RecordedTotalHours,

        CASE
            WHEN c.EmployeeShiftRosterID IS NULL
              OR TRIM(c.EmployeeShiftRosterID) = ''
            THEN 'MISSING_REFERENCE'

            WHEN r.EmployeeShiftRosterID IS NULL
            THEN 'UNMATCHED_REFERENCE'

            WHEN c.EmployeeID IS NOT r.EmployeeID
            THEN 'EMPLOYEE_MISMATCH'

            WHEN c.WorkDate IS NOT r.RosterDate
            THEN 'DATE_MISMATCH'

            WHEN c.ShiftDefinitionID
                 IS NOT r.ShiftDefinitionID
            THEN 'SHIFT_MISMATCH'

            ELSE 'EXACT_CONSISTENT_MATCH'

        END AS ReconciliationStatus,

        CASE
            WHEN r.EmployeeShiftRosterID IS NOT NULL
             AND c.EmployeeID = r.EmployeeID
             AND c.WorkDate = r.RosterDate
             AND c.ShiftDefinitionID = r.ShiftDefinitionID

            THEN c.RecordedTotalHours - r.ScheduledHours

            ELSE NULL

        END AS RecordedScheduleHoursDifference

    FROM vw_hr_time_clock c

    LEFT JOIN vw_hr_shift_roster r

        ON c.EmployeeShiftRosterID
           = r.EmployeeShiftRosterID
    """
)


# ------------------------------------------------------------
# VIEW 23: COST CENTER PERFORMANCE
# Current workforce composition only.
# No historical cost center attribution.
# ------------------------------------------------------------

register(
    "vw_hr_cost_center_performance",
    ["CostCenterKey"],
    """
    SELECT
        COALESCE(
            CAST(e.CostCenterID AS TEXT),
            '__MISSING__'
        ) AS CostCenterKey,

        MAX(c.CostCenterName) AS CostCenterName,

        COUNT(*) AS RecordedEmployeeCount,

        SUM(
            CASE WHEN e.IsActive = 1
            THEN 1 ELSE 0 END
        ) AS RecordedActiveCount,

        SUM(
            CASE WHEN e.IsActive = 0
            THEN 1 ELSE 0 END
        ) AS RecordedInactiveCount,

        SUM(
            CASE WHEN c.CostCenterID IS NULL
            THEN 1 ELSE 0 END
        ) AS UnmatchedCostCenterRecords

    FROM vw_hr_employee e

    LEFT JOIN vw_hr_cost_center c
        ON e.CostCenterID = c.CostCenterID

    GROUP BY CostCenterKey
    """
)


# ------------------------------------------------------------
# VIEW 24: MONTHLY WORKFORCE PERFORMANCE
# Separate workforce measures.
# ------------------------------------------------------------

register(
    "vw_hr_monthly_performance",
    ["YearMonth"],
    """
    WITH manufacturing AS (

        SELECT
            COALESCE(
                strftime('%Y-%m', WorkDate),
                '__UNKNOWN__'
            ) AS YearMonth,

            SUM(RecordedAllocatedHours)
                AS ManufacturingAllocatedHours

        FROM vw_hr_manufacturing_labor

        GROUP BY YearMonth
    ),

    service AS (

        SELECT
            COALESCE(
                strftime('%Y-%m', WorkDate),
                '__UNKNOWN__'
            ) AS YearMonth,

            SUM(BillableHours)
                AS ServiceBillableHours,

            SUM(NonBillableHours)
                AS ServiceNonBillableHours

        FROM vw_hr_service_labor

        GROUP BY YearMonth
    ),

    events AS (

        SELECT
            COALESCE(
                strftime('%Y-%m', EventDate),
                '__UNKNOWN__'
            ) AS YearMonth,

            SUM(
                CASE WHEN EventType = 'Hire'
                THEN 1 ELSE 0 END
            ) AS RecordedHireEvents,

            SUM(
                CASE WHEN EventType = 'Termination'
                THEN 1 ELSE 0 END
            ) AS RecordedTerminationEvents

        FROM vw_hr_employment_events

        GROUP BY YearMonth
    ),

    months AS (

        SELECT YearMonth FROM vw_hr_monthly_schedule

        UNION
        SELECT YearMonth FROM vw_hr_monthly_attendance

        UNION
        SELECT YearMonth FROM vw_hr_monthly_absence

        UNION
        SELECT YearMonth FROM vw_hr_monthly_overtime

        UNION
        SELECT YearMonth FROM manufacturing

        UNION
        SELECT YearMonth FROM service

        UNION
        SELECT YearMonth FROM events
    )

    SELECT
        m.YearMonth,

        s.RecordedScheduledHours,

        a.RecordedRegularHours,
        a.RecordedOvertimeHours,
        a.RecordedTotalHours,

        b.RecordedAbsenceHours,

        o.RecordedRequestedHours,
        o.RecordedApprovedHours,

        f.ManufacturingAllocatedHours,

        v.ServiceBillableHours,
        v.ServiceNonBillableHours,

        e.RecordedHireEvents,
        e.RecordedTerminationEvents,

        a.IncompleteClockRecords

    FROM months m

    LEFT JOIN vw_hr_monthly_schedule s
        ON m.YearMonth = s.YearMonth

    LEFT JOIN vw_hr_monthly_attendance a
        ON m.YearMonth = a.YearMonth

    LEFT JOIN vw_hr_monthly_absence b
        ON m.YearMonth = b.YearMonth

    LEFT JOIN vw_hr_monthly_overtime o
        ON m.YearMonth = o.YearMonth

    LEFT JOIN manufacturing f
        ON m.YearMonth = f.YearMonth

    LEFT JOIN service v
        ON m.YearMonth = v.YearMonth

    LEFT JOIN events e
        ON m.YearMonth = e.YearMonth
    """
)


# ------------------------------------------------------------
# VIEW 25: HR DATA QUALITY
# ------------------------------------------------------------

register(
    "vw_hr_data_quality",
    ["DiagnosticCode"],
    """
    SELECT
        'HR_DQ_001' AS DiagnosticCode,
        'Incomplete clock records' AS Diagnostic,
        COUNT(*) AS AffectedRecords

    FROM vw_hr_time_clock
    WHERE IncompleteClockFlag = 1

    UNION ALL

    SELECT
        'HR_DQ_002',
        'Clock records with odd punch counts',
        COUNT(*)

    FROM vw_hr_punch_reconciliation
    WHERE OddPunchCountFlag = 1

    UNION ALL

    SELECT
        'HR_DQ_003',
        'Clock records without punches',
        COUNT(*)

    FROM vw_hr_punch_reconciliation
    WHERE NoPunchRecordsFlag = 1

    UNION ALL

    SELECT
        'HR_DQ_004',
        'Missing roster references',
        COUNT(*)

    FROM vw_hr_roster_reconciliation
    WHERE ReconciliationStatus = 'MISSING_REFERENCE'

    UNION ALL

    SELECT
        'HR_DQ_005',
        'Unmatched roster references',
        COUNT(*)

    FROM vw_hr_roster_reconciliation
    WHERE ReconciliationStatus = 'UNMATCHED_REFERENCE'

    UNION ALL

    SELECT
        'HR_DQ_006',
        'Roster employee mismatches',
        COUNT(*)

    FROM vw_hr_roster_reconciliation
    WHERE ReconciliationStatus = 'EMPLOYEE_MISMATCH'

    UNION ALL

    SELECT
        'HR_DQ_007',
        'Roster date mismatches',
        COUNT(*)

    FROM vw_hr_roster_reconciliation
    WHERE ReconciliationStatus = 'DATE_MISMATCH'

    UNION ALL

    SELECT
        'HR_DQ_008',
        'Roster shift mismatches',
        COUNT(*)

    FROM vw_hr_roster_reconciliation
    WHERE ReconciliationStatus = 'SHIFT_MISMATCH'

    UNION ALL

    SELECT
        'HR_DQ_009',
        'Manufacturing employee-days without clock records',
        COUNT(*)

    FROM vw_hr_labor_reconciliation
    WHERE HasManufacturingRecords = 1
      AND HasClockRecords = 0

    UNION ALL

    SELECT
        'HR_DQ_010',
        'Service employee-days without clock records',
        COUNT(*)

    FROM vw_hr_labor_reconciliation
    WHERE HasServiceRecords = 1
      AND HasClockRecords = 0

    UNION ALL

    SELECT
        'HR_DQ_011',
        'Employee manager references unresolved',
        COUNT(*)

    FROM Employee e

    WHERE NULLIF(TRIM(e.ManagerID), '') IS NOT NULL

      AND NOT EXISTS (

          SELECT 1
          FROM Employee m
          WHERE m.EmployeeID = e.ManagerID
      )

    UNION ALL

    SELECT
        'HR_DQ_012',
        'Positive overtime without exact approval reference',
        COUNT(*)

    FROM vw_hr_time_clock c

    WHERE c.OvertimeHours > 0

      AND NOT EXISTS (

          SELECT 1
          FROM OvertimeApproval a

          WHERE a.OvertimeApprovalID
                = c.RecordedOvertimeApprovalID
      )
    """
)


# ============================================================
# 6. SQL IMPLEMENTATION
# ============================================================

def create_views(connection):

    require(
        "SQL implementation",
        "Registered HR views",
        EXPECTED_HR_VIEWS,
        len(VIEWS)
    )

    for name, definition in VIEWS.items():

        exists = scalar(
            connection,
            """
            SELECT COUNT(*)
            FROM sqlite_master
            WHERE name = ?
            """,
            (name,)
        )

        require(
            "SQL implementation",
            f"{name}: existing object conflict",
            0,
            exists
        )

        connection.execute(
            f"CREATE VIEW {q(name)} AS\n"
            + definition["SQL"]
        )

        connection.execute(
            f"SELECT * FROM {q(name)} LIMIT 0"
        )

        log(f"Created {name}")


# ============================================================
# 7. VIEW INVENTORY AND GRAIN VALIDATION
# ============================================================

RESTRICTED_COLUMNS = {
    "employeename",
    "firstname",
    "lastname",
    "email",
    "address",
    "city",
    "state",
    "employeenumber",
    "managerid",
    "terminationreason",
    "basehourlyrate",
    "baseannualsalary",
    "maxapprovalamount",
    "hourlyrateused",
    "extendedlaborcost",
    "costrateused",
    "extendedcost"
}


def validate_views(connection):

    for name, definition in VIEWS.items():

        field_names = columns(
            connection, name
        )

        grain = definition["Grain"]

        for field in grain:

            require(
                "Analytical grain",
                f"{name}.{field}: key exists",
                True,
                field in field_names
            )

        row_count = count_rows(
            connection, name
        )

        null_condition = " OR ".join(
            f"{q(field)} IS NULL "
            f"OR TRIM(CAST({q(field)} AS TEXT)) = ''"
            for field in grain
        )

        null_keys = scalar(
            connection,
            f"""
            SELECT COUNT(*)
            FROM {q(name)}
            WHERE {null_condition}
            """
        )

        key_sql = ", ".join(
            q(field) for field in grain
        )

        duplicate_excess = scalar(
            connection,
            f"""
            SELECT COALESCE(SUM(n - 1), 0)
            FROM (
                SELECT COUNT(*) AS n
                FROM {q(name)}
                GROUP BY {key_sql}
                HAVING COUNT(*) > 1
            )
            """
        )

        require(
            "Analytical grain",
            f"{name}: null or blank keys",
            0,
            null_keys
        )

        require(
            "Analytical grain",
            f"{name}: duplicate excess rows",
            0,
            duplicate_excess
        )

        restricted = sorted(
            set(
                field.lower()
                for field in field_names
            ) & RESTRICTED_COLUMNS
        )

        require(
            "Privacy",
            f"{name}: restricted direct fields",
            [],
            restricted
        )

        source = definition["Source"]

        if source is not None:

            require(
                "Source coverage",
                f"{name}: source row preservation",
                count_rows(connection, source),
                row_count
            )

        GRAINS.append({
            "View": name,
            "Analytical_Key": "|".join(grain),
            "Rows": row_count,
            "Null_Key_Rows": null_keys,
            "Duplicate_Excess_Rows": duplicate_excess,
            "Status": "PASS"
        })

        INVENTORY.append({
            "View": name,
            "Rows": row_count,
            "Columns": len(field_names),
            "Cells": row_count * len(field_names),
            "Analytical_Key": "|".join(grain),
            "Source_Table": source,
            "Employee_Level_Restricted":
                "EmployeeID" in field_names,
            "Public_Release_Approved": False,
            "Business_KPI_Certified": False
        })

        log(
            f"Validated {name}: "
            f"{row_count:,} rows, "
            f"{len(field_names)} columns"
        )


# ============================================================
# 8. SOURCE AND AGGREGATION BENCHMARKS
# ============================================================

def benchmark(
    connection,
    description,
    expected,
    sql,
    tolerance=0
):

    actual = scalar(connection, sql)

    if tolerance:

        passed = (
            actual is not None
            and abs(actual - expected) <= tolerance
        )

    else:
        passed = actual == expected

    BENCHMARKS.append({
        "Benchmark": description,
        "Expected": expected,
        "Actual": actual,
        "Tolerance": tolerance,
        "Status": "PASS" if passed else "FAIL"
    })

    require(
        "Benchmark",
        description,
        True,
        passed
    )


def validate_benchmarks(connection):

    expected_counts = {
        "vw_hr_employee": 120,
        "vw_hr_cost_center": 10,
        "vw_hr_shift_definition": 4,
        "vw_hr_shift_assignment": 76,
        "vw_hr_shift_roster": 53002,
        "vw_hr_time_clock": 52967,
        "vw_hr_time_clock_punch": 165137,
        "vw_hr_punch_reconciliation": 52967,
        "vw_hr_attendance_exception": 18,
        "vw_hr_absence": 38,
        "vw_hr_overtime_approval": 18145,
        "vw_hr_manufacturing_labor": 68859,
        "vw_hr_service_assignment": 561,
        "vw_hr_service_labor": 2872,
        "vw_hr_roster_reconciliation": 52967,
        "vw_hr_data_quality": 12
    }

    for name, expected in expected_counts.items():

        benchmark(
            connection,
            f"{name}: expected rows",
            expected,
            f"SELECT COUNT(*) FROM {q(name)}"
        )

    benchmark(
        connection,
        "Recorded workforce composition",
        120,
        """
        SELECT SUM(RecordedEmployeeCount)
        FROM vw_hr_workforce_composition
        """
    )

    benchmark(
        connection,
        "Cost center workforce coverage",
        120,
        """
        SELECT SUM(RecordedEmployeeCount)
        FROM vw_hr_cost_center_performance
        """
    )

    benchmark(
        connection,
        "Incomplete clock records",
        3,
        """
        SELECT SUM(IncompleteClockFlag)
        FROM vw_hr_time_clock
        """
    )

    benchmark(
        connection,
        "Clock employee-day groups",
        52961,
        """
        SELECT COUNT(*)
        FROM vw_hr_labor_reconciliation
        WHERE HasClockRecords = 1
        """
    )

    benchmark(
        connection,
        "Manufacturing employee-day groups",
        52964,
        """
        SELECT COUNT(*)
        FROM vw_hr_labor_reconciliation
        WHERE HasManufacturingRecords = 1
        """
    )

    benchmark(
        connection,
        "Service employee-day groups",
        2135,
        """
        SELECT COUNT(*)
        FROM vw_hr_labor_reconciliation
        WHERE HasServiceRecords = 1
        """
    )

    benchmark(
        connection,
        "Clock-manufacturing overlap",
        52961,
        """
        SELECT COUNT(*)
        FROM vw_hr_labor_reconciliation
        WHERE HasClockRecords = 1
          AND HasManufacturingRecords = 1
        """
    )

    benchmark(
        connection,
        "Manufacturing groups without clock records",
        3,
        """
        SELECT COUNT(*)
        FROM vw_hr_labor_reconciliation
        WHERE HasManufacturingRecords = 1
          AND HasClockRecords = 0
        """
    )

    benchmark(
        connection,
        "Service groups without clock records",
        2135,
        """
        SELECT COUNT(*)
        FROM vw_hr_labor_reconciliation
        WHERE HasServiceRecords = 1
          AND HasClockRecords = 0
        """
    )

    benchmark(
        connection,
        "Positive overtime without exact approval reference",
        23268,
        """
        SELECT AffectedRecords
        FROM vw_hr_data_quality
        WHERE DiagnosticCode = 'HR_DQ_012'
        """
    )

    benchmark(
        connection,
        "Unresolved employee manager references",
        119,
        """
        SELECT AffectedRecords
        FROM vw_hr_data_quality
        WHERE DiagnosticCode = 'HR_DQ_011'
        """
    )

    # Provisional floating-point aggregation checks.
    # Final independent numerical certification is deferred.

    aggregation_pairs = [
        (
            "Monthly scheduled hours",
            "vw_hr_shift_roster",
            "ScheduledHours",
            "vw_hr_monthly_schedule",
            "RecordedScheduledHours"
        ),
        (
            "Monthly regular hours",
            "vw_hr_time_clock",
            "RegularHours",
            "vw_hr_monthly_attendance",
            "RecordedRegularHours"
        ),
        (
            "Monthly overtime hours",
            "vw_hr_time_clock",
            "OvertimeHours",
            "vw_hr_monthly_attendance",
            "RecordedOvertimeHours"
        ),
        (
            "Monthly total recorded hours",
            "vw_hr_time_clock",
            "RecordedTotalHours",
            "vw_hr_monthly_attendance",
            "RecordedTotalHours"
        ),
        (
            "Monthly absence hours",
            "vw_hr_absence",
            "HoursAbsent",
            "vw_hr_monthly_absence",
            "RecordedAbsenceHours"
        ),
        (
            "Monthly requested overtime",
            "vw_hr_overtime_approval",
            "RequestedHours",
            "vw_hr_monthly_overtime",
            "RecordedRequestedHours"
        ),
        (
            "Monthly approved overtime",
            "vw_hr_overtime_approval",
            "ApprovedHours",
            "vw_hr_monthly_overtime",
            "RecordedApprovedHours"
        ),
        (
            "Monthly manufacturing labor",
            "vw_hr_manufacturing_labor",
            "RecordedAllocatedHours",
            "vw_hr_monthly_performance",
            "ManufacturingAllocatedHours"
        ),
        (
            "Monthly service billable hours",
            "vw_hr_service_labor",
            "BillableHours",
            "vw_hr_monthly_performance",
            "ServiceBillableHours"
        ),
        (
            "Monthly service nonbillable hours",
            "vw_hr_service_labor",
            "NonBillableHours",
            "vw_hr_monthly_performance",
            "ServiceNonBillableHours"
        )
    ]

    for label, source, field, target, target_field in (
        aggregation_pairs
    ):

        expected = scalar(
            connection,
            f"""
            SELECT SUM({q(field)})
            FROM {q(source)}
            """
        )

        if expected is None:

            benchmark(
                connection,
                label,
                None,
                f"""
                SELECT SUM({q(target_field)})
                FROM {q(target)}
                """
            )

        else:

            benchmark(
                connection,
                label,
                expected,
                f"""
                SELECT SUM({q(target_field)})
                FROM {q(target)}
                """,
                tolerance=0.000001
            )


# ============================================================
# 9. ENTERPRISE CONTINUITY VALIDATION
# ============================================================

def validate_continuity(
    connection,
    original_schema,
    original_inventory
):

    current_schema = schema_inventory(
        connection
    )

    for key, expected_sql in original_schema.items():

        require(
            "Schema continuity",
            f"{key[0]}: {key[1]}",
            expected_sql,
            current_schema.get(key)
        )

    additions = set(
        current_schema
    ) - set(original_schema)

    require(
        "Schema continuity",
        "Only authorized HR views added",
        sorted(
            ("view", name)
            for name in VIEWS
        ),
        sorted(additions)
    )

    for name, expected in original_inventory.items():

        actual = object_fingerprint(
            connection, name
        )

        require(
            "Content continuity",
            f"{name}: complete content fingerprint",
            expected,
            actual
        )

        CONTINUITY.append({
            "Object": name,
            "Rows": actual["Rows"],
            "Columns": actual["Columns"],
            "Cells": actual["Cells"],
            "Before_SHA256":
                expected["Content_SHA256"],
            "After_SHA256":
                actual["Content_SHA256"],
            "Status": "PASS"
        })

        log(f"Preserved {name}")

    total_views = scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM sqlite_master
        WHERE type = 'view'
        """
    )

    require(
        "Enterprise continuity",
        "Total analytical views",
        EXPECTED_TOTAL_VIEWS,
        total_views
    )

    require(
        "Enterprise continuity",
        "Database integrity",
        "ok",
        scalar(
            connection,
            "PRAGMA integrity_check"
        )
    )

    require(
        "Enterprise continuity",
        "Foreign key violations",
        0,
        len(
            connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()
        )
    )


# ============================================================
# 10. DEPENDENCY DOCUMENTATION
# ============================================================

def document_dependencies(connection):

    known_objects = {
        row[0]
        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type IN ('table', 'view')
        """)
    }

    import re

    for name, definition in VIEWS.items():

        candidates = set(
            re.findall(
                r"\b(?:FROM|JOIN)\s+"
                r"([A-Za-z_][A-Za-z0-9_]*)",
                definition["SQL"],
                flags=re.IGNORECASE
            )
        )

        for dependency in sorted(
            candidates & known_objects
        ):

            DEPENDENCIES.append({
                "View": name,
                "Dependency": dependency,
                "Dependency_Exists": True,
                "Business_Relationship_Approved": False
            })

        require(
            "Dependency validation",
            f"{name}: executable definition",
            True,
            connection.execute(
                f"SELECT * FROM {q(name)} LIMIT 0"
            ).description is not None
        )


# ============================================================
# 11. HR GOVERNANCE
# ============================================================

def document_governance():

    rules = [
        (
            "HRG01",
            "Employee identifiers",
            "Restricted technical use only."
        ),
        (
            "HRG02",
            "Direct personal identifiers",
            "Excluded from HR analytical views."
        ),
        (
            "HRG03",
            "Public portfolio exports",
            "Require separate disclosure and privacy review."
        ),
        (
            "HRG04",
            "Individual compensation",
            "Excluded from this analytical layer."
        ),
        (
            "HRG05",
            "Monetary precision",
            "Deferred to appropriate monetary validation."
        ),
        (
            "HRG06",
            "Currency",
            "Not confirmed."
        ),
        (
            "HRG07",
            "Employee hierarchy",
            "Unresolved references; no span-of-control KPI."
        ),
        (
            "HRG08",
            "Cost center hierarchy",
            "Recorded reference only."
        ),
        (
            "HRG09",
            "Historical headcount",
            "Completeness not confirmed."
        ),
        (
            "HRG10",
            "Employment status",
            "Source labels preserved without remapping."
        ),
        (
            "HRG11",
            "Employment events",
            "Recorded events are not turnover rates."
        ),
        (
            "HRG12",
            "Historical cost center",
            "Current assignment must not be treated as historical."
        ),
        (
            "HRG13",
            "Shift roster",
            "Recorded schedule, not certified capacity."
        ),
        (
            "HRG14",
            "Time clock",
            "Recorded hours, not independently verified duration."
        ),
        (
            "HRG15",
            "Punch pairing",
            "Sequence and count diagnostics only."
        ),
        (
            "HRG16",
            "Overtime",
            "Requested, approved and recorded hours remain separate."
        ),
        (
            "HRG17",
            "Unmatched overtime approval",
            "Does not establish unauthorized overtime."
        ),
        (
            "HRG18",
            "Absence",
            "Recorded hours only; no approved absence rate."
        ),
        (
            "HRG19",
            "Manufacturing labor",
            "Allocation hours must not be added to clock hours."
        ),
        (
            "HRG20",
            "Service labor",
            "Separate source-specific hours."
        ),
        (
            "HRG21",
            "Enterprise total workforce hours",
            "Not certified; cross-source overlap unresolved."
        ),
        (
            "HRG22",
            "Work center references",
            "Unresolved identifiers retained without forced joins."
        ),
        (
            "HRG23",
            "Work order operation references",
            "Unresolved identifiers retained without forced joins."
        ),
        (
            "HRG24",
            "Analytical grain",
            "Original primary keys retained for detail views."
        ),
        (
            "HRG25",
            "Missing values",
            "Preserved; missing measures not universally replaced by zero."
        ),
        (
            "HRG26",
            "Individual productivity",
            "Not approved."
        ),
        (
            "HRG27",
            "Workforce utilization",
            "Not approved."
        ),
        (
            "HRG28",
            "Retention and turnover",
            "Not approved."
        ),
        (
            "HRG29",
            "Attendance reconciliation",
            "Exact reference and consistency checks only."
        ),
        (
            "HRG30",
            "Small group reporting",
            "Public release requires disclosure risk review."
        ),
        (
            "HRG31",
            "Business KPI certification",
            "No business KPI approved by this script."
        ),
        (
            "HRG32",
            "Production promotion",
            "Requires subsequent independent validation."
        )
    ]

    for identifier, area, rule in rules:

        GOVERNANCE.append({
            "Rule_ID": identifier,
            "Area": area,
            "Rule": rule,
            "Status": "TECHNICAL_RESTRICTION",
            "Business_Approval": False
        })


# ============================================================
# 12. SQL AND REPORT GENERATION
# ============================================================

def generate_reports():

    sql_path = (
        ARCHIVE
        / "793_hr_analytical_sql_definitions.sql"
    )

    with sql_path.open(
        "w", encoding="utf-8"
    ) as stream:

        stream.write(
            "-- HR analytical SQL definitions\n"
            f"-- Run ID: {RUN_ID}\n"
            f"-- Script version: {VERSION}\n\n"
        )

        for name, definition in VIEWS.items():

            stream.write(
                f"-- Analytical grain: "
                f"{' | '.join(definition['Grain'])}\n"
            )

            stream.write(
                f"CREATE VIEW {q(name)} AS\n"
                + definition["SQL"]
                + ";\n\n"
            )

    reports = {
        "794_hr_development_evidence.csv":
            EVIDENCE,

        "795_hr_analytical_view_inventory.csv":
            INVENTORY,

        "796_hr_analytical_grain_validation.csv":
            GRAINS,

        "797_hr_enterprise_continuity.csv":
            CONTINUITY,

        "798_hr_dependency_catalog.csv":
            DEPENDENCIES,

        "799_hr_development_benchmarks.csv":
            BENCHMARKS,

        "800_hr_development_governance.csv":
            GOVERNANCE,

        "801_hr_database_preservation.csv":
            PRESERVATION,

        "802_hr_development_controls.csv":
            CONTROLS
    }

    for name, rows in reports.items():
        write_csv(name, rows)

    report_names = [
        sql_path.name,
        *reports.keys()
    ]

    hashes = {
        name: sha256_file(ARCHIVE / name)
        for name in report_names
    }

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    unchanged = (
        len(BEFORE) == len(DATABASES)
        and BEFORE == AFTER
    )

    passed = (
        ERROR is None
        and failed == 0
        and unchanged
        and COMMITTED
        and PUBLISHED
        and len(INVENTORY) == EXPECTED_HR_VIEWS
    )

    new_rows = sum(
        row["Rows"] for row in INVENTORY
    )

    new_columns = sum(
        row["Columns"] for row in INVENTORY
    )

    new_cells = sum(
        row["Cells"] for row in INVENTORY
    )

    summary = {
        "Run_ID": RUN_ID,
        "Script": "41B",
        "Script_Version": VERSION,

        "Previous_Run_ID": PREVIOUS_RUN,

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Controls_Assessed": len(CONTROLS),

        "Controls_Passed":
            len(CONTROLS) - failed,

        "Controls_Failed": failed,

        "Source_And_Audit_Tables_Preserved":
            EXPECTED_SOURCE_TABLES
            if len(CONTINUITY) == 182 else None,

        "Source_And_Audit_Rows_Preserved":
            EXPECTED_SOURCE_ROWS
            if len(CONTINUITY) == 182 else None,

        "Existing_Enterprise_Views_Preserved":
            EXPECTED_EXISTING_VIEWS
            if len(CONTINUITY) == 182 else None,

        "Existing_Enterprise_Rows_Preserved":
            EXPECTED_EXISTING_VIEW_ROWS
            if len(CONTINUITY) == 182 else None,

        "Existing_Enterprise_Cells_Preserved":
            EXPECTED_EXISTING_VIEW_CELLS
            if len(CONTINUITY) == 182 else None,

        "HR_Views_Validated": len(INVENTORY),

        "HR_Analytical_Rows": new_rows,

        "HR_Analytical_Columns": new_columns,

        "HR_Analytical_Cells": new_cells,

        "Analytical_Grains_Validated": len(GRAINS),

        "Null_Analytical_Key_Rows":
            sum(
                row["Null_Key_Rows"]
                for row in GRAINS
            ),

        "Duplicate_Analytical_Key_Rows":
            sum(
                row["Duplicate_Excess_Rows"]
                for row in GRAINS
            ),

        "Dependencies_Documented":
            len(DEPENDENCIES),

        "Benchmarks_Assessed":
            len(BENCHMARKS),

        "Benchmarks_Passed":
            sum(
                row["Status"] == "PASS"
                for row in BENCHMARKS
            ),

        "Governance_Rules":
            len(GOVERNANCE),

        "Total_Enterprise_Views":
            EXPECTED_TOTAL_VIEWS
            if passed else None,

        "Total_Enterprise_Analytical_Rows":
            EXPECTED_EXISTING_VIEW_ROWS + new_rows
            if passed else None,

        "Total_Enterprise_Analytical_Cells":
            EXPECTED_EXISTING_VIEW_CELLS + new_cells
            if passed else None,

        "Database_SHA256_Before": BEFORE,
        "Database_SHA256_After": AFTER,

        "All_Protected_Databases_Unchanged":
            unchanged,

        "Candidate_Database_SHA256":
            CANDIDATE_HASH,

        "HR_Development_Database_SHA256":
            DEVELOPMENT_HASH,

        "Development_Transaction_Committed":
            COMMITTED,

        "Development_Database_Published":
            PUBLISHED,

        "Source_Data_Modifications": 0,

        "New_Foreign_Keys_Created": 0,

        "Relationships_Approved": 0,

        "Employee_Level_Personal_Records_Exported": 0,

        "Public_Release_Approved": False,

        "Business_KPIs_Certified": 0,

        "Currency_Confirmed": False,

        "Full_Monetary_Precision_Certified": False,

        "Final_Aggregation_Certification_Completed":
            False,

        "Management_Hierarchy_Approved": False,

        "Historical_Headcount_Completeness_Confirmed":
            False,

        "Workforce_Turnover_Certified": False,

        "Absence_Rate_Certified": False,

        "Overtime_Rate_Certified": False,

        "Workforce_Utilization_Certified": False,

        "Compensation_Approved": False,

        "Business_Approval_Completed": False,

        "HR_SQL_Development_Passed": passed,

        "Ready_For_Script_41C1": passed,

        "Ready_For_Production_Promotion": False,

        "Production_Database_Promoted": False,

        "Execution_Error": ERROR,

        "Execution_Time_Seconds":
            round(time.perf_counter() - START, 2),

        "Development_Database": str(DEVELOPMENT),

        "Run_Archive": str(ARCHIVE),

        "Report_SHA256": hashes
    }

    summary_path = (
        ARCHIVE
        / "803_hr_development_summary.json"
    )

    summary_path.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8"
    )

    if passed:

        for name in [
            *report_names,
            summary_path.name
        ]:

            destination = (
                VALIDATION_DIR
                / f"{RUN_ID}_{name}"
            )

            shutil.copy2(
                ARCHIVE / name,
                destination
            )

    return summary


# ============================================================
# 13. MAIN EXECUTION
# ============================================================

def main():

    global BEFORE, AFTER
    global CONNECTION, ERROR
    global COMMITTED, PUBLISHED
    global CANDIDATE_HASH, DEVELOPMENT_HASH

    print("=" * 75)
    print("HR ANALYTICAL SQL VIEW DEVELOPMENT")
    print("=" * 75)
    print(f"Run ID: {RUN_ID}")
    print(f"Script version: {VERSION}")
    print(f"Previous run: {PREVIOUS_RUN}")
    print("Production database: PROTECTED")
    print("=" * 75)

    try:

        log("[1/12] Verifying protected databases")

        BEFORE = database_fingerprints()

        log("[2/12] Verifying supplementary evidence")

        verify_previous_evidence()

        require(
            "Database protection",
            "Protected databases match previous run",
            PREVIOUS["Database_SHA256_After"],
            BEFORE
        )

        require(
            "Development isolation",
            "HR development database does not already exist",
            False,
            DEVELOPMENT.exists()
        )

        log("[3/12] Fingerprinting enterprise baseline")

        production_connection = readonly_connection(
            PRODUCTION
        )

        try:

            original_schema, original_inventory = (
                baseline_inventory(
                    production_connection
                )
            )

        finally:
            production_connection.close()

        log("[4/12] Creating isolated candidate database")

        shutil.copy2(
            PRODUCTION,
            CANDIDATE
        )

        require(
            "Development isolation",
            "Candidate initial fingerprint",
            BEFORE["Production"],
            sha256_file(CANDIDATE)
        )

        CONNECTION = sqlite3.connect(
            CANDIDATE
        )

        CONNECTION.execute(
            "PRAGMA foreign_keys = ON"
        )

        CONNECTION.execute(
            "PRAGMA journal_mode = DELETE"
        )

        CONNECTION.execute(
            "BEGIN IMMEDIATE"
        )

        log("[5/12] Implementing 25 HR analytical views")

        create_views(CONNECTION)

        log("[6/12] Validating view grains and privacy")

        validate_views(CONNECTION)

        log("[7/12] Executing source and aggregation benchmarks")

        validate_benchmarks(CONNECTION)

        log("[8/12] Documenting dependencies and governance")

        document_dependencies(CONNECTION)
        document_governance()

        log("[9/12] Verifying complete enterprise continuity")

        validate_continuity(
            CONNECTION,
            original_schema,
            original_inventory
        )

        require(
            "Development validation",
            "Failed controls before commit",
            0,
            sum(
                row["Status"] == "FAIL"
                for row in CONTROLS
            )
        )

        log("[10/12] Committing validated candidate")

        CONNECTION.commit()

        COMMITTED = True

        CONNECTION.close()
        CONNECTION = None

        CANDIDATE_HASH = sha256_file(
            CANDIDATE
        )

        log("[11/12] Verifying protected database preservation")

        AFTER = database_fingerprints()

        require(
            "Database preservation",
            "All six protected databases unchanged",
            BEFORE,
            AFTER
        )

        log("[12/12] Publishing isolated HR development database")

        temporary = (
            DEV_DIR
            / f".hr_publish_{RUN_ID}.tmp"
        )

        try:

            shutil.copy2(
                CANDIDATE,
                temporary
            )

            require(
                "Development publication",
                "Temporary publication fingerprint",
                CANDIDATE_HASH,
                sha256_file(temporary)
            )

            # On Windows, os.rename does not overwrite
            # an existing destination.

            os.rename(
                temporary,
                DEVELOPMENT
            )

            DEVELOPMENT_HASH = sha256_file(
                DEVELOPMENT
            )

            require(
                "Development publication",
                "Published development fingerprint",
                CANDIDATE_HASH,
                DEVELOPMENT_HASH
            )

            PUBLISHED = True

        finally:

            if temporary.exists():
                temporary.unlink()

    except Exception as exc:

        ERROR = (
            f"{type(exc).__name__}: {exc}"
        )

        log(f"DEVELOPMENT ERROR: {ERROR}")

        if CONNECTION is not None:

            if CONNECTION.in_transaction:
                CONNECTION.rollback()

            CONNECTION.close()
            CONNECTION = None

    finally:

        if CONNECTION is not None:

            CONNECTION.close()
            CONNECTION = None

        try:

            AFTER = database_fingerprints()

            for label in DATABASES:

                before = BEFORE.get(label)
                after = AFTER.get(label)

                unchanged = (
                    before is not None
                    and before == after
                )

                control(
                    "Final database preservation",
                    label,
                    True,
                    unchanged
                )

                PRESERVATION.append({
                    "Database": label,
                    "SHA256_Before": before,
                    "SHA256_After": after,
                    "Unchanged": unchanged
                })

        except Exception as exc:

            message = (
                f"{type(exc).__name__}: {exc}"
            )

            ERROR = (
                f"{ERROR}; {message}"
                if ERROR else message
            )

    summary = generate_reports()

    print()
    print("=" * 75)
    print("HR SQL DEVELOPMENT COMPLETION")
    print("=" * 75)

    for key, value in summary.items():

        if key in {
            "Database_SHA256_Before",
            "Database_SHA256_After",
            "Report_SHA256"
        }:
            continue

        print(
            f"{key.replace('_', ' ')}: {value}"
        )

    print("=" * 75)

    print("\nFINAL SUMMARY JSON")

    print(
        json.dumps(summary, indent=2)
    )

    return (
        0
        if summary["HR_SQL_Development_Passed"]
        else 1
    )


if __name__ == "__main__":
    sys.exit(main())