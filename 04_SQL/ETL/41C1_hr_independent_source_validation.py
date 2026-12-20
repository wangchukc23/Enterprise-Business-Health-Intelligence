"""
Enterprise Business Health Intelligence
Script 41C1: Independent HR Source-to-View Validation
Version: 1.0

Validation method:
    Production source tables -> independent Python reconstruction
    HR development views -> actual analytical values
    Expected versus actual -> complete cell reconciliation

All seven databases are protected.
No source modifications or production promotion.
"""

from pathlib import Path
from datetime import datetime
from collections import defaultdict, Counter
from decimal import Decimal
import sqlite3
import hashlib
import json
import csv
import math
import time
import sys
import shutil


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

PREVIOUS_RUN = "20261212_144145_216761"

PREVIOUS_ARCHIVE = (
    DB_DIR / "Backups"
    / "HR_SQL_Development_Runs"
    / PREVIOUS_RUN
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    DB_DIR / "Backups"
    / "HR_Independent_Source_Validation_Runs"
    / RUN_ID
)

ARCHIVE.mkdir(parents=True, exist_ok=False)
VALIDATION_DIR.mkdir(parents=True, exist_ok=True)

PRODUCTION = DB_DIR / "enterprise_business_health.db"

HR_DEVELOPMENT = (
    DEV_DIR / "enterprise_business_health_hr_dev.db"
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
    "Production":
        "7E1C3547B4C6C29EB65BFBE1952024FE76359E3EA86CAACA4F6A1BF33341D998",

    "Finance Development":
        "794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0",

    "Sales Development":
        "A5E569601036852E665055562091165D84D2B1209F49572C193BE2F50CB64264",

    "Procurement Development":
        "E2D785C29B4205FBAD7D4F8521F68DFDAF3723031C245AD96A0D5181FB350B11",

    "Manufacturing Development":
        "DAEE3DECD67A864EF13D3F6343680FD1EF9B25E8B1C42D21FA3A47D2FB55E2A2",

    "Inventory Development":
        "7E1C3547B4C6C29EB65BFBE1952024FE76359E3EA86CAACA4F6A1BF33341D998",

    "HR Development":
        "737345E8B2F1A6685F23FF4D57F574AC5841D01B719162131EBF794A8634E0E1"
}

ABS_TOLERANCE = 0.000001
REL_TOLERANCE = 0.000000000001

START = time.perf_counter()

CONTROLS = []
EVIDENCE = []
INVENTORY = []
RECONCILIATION = []
EXCEPTIONS = []
DIAGNOSTICS = []
BENCHMARKS = []
PRESERVATION = []

BEFORE = {}
AFTER = {}

PREVIOUS = {}
PREVIOUS_INVENTORY = {}

ERROR = None

SOURCE = None
DEVELOPMENT = None

VALIDATED = set()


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
            lambda: stream.read(1024 * 1024),
            b""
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


def write_csv(name, rows):

    path = ARCHIVE / name

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as stream:

        if not rows:

            stream.write("No_Records\n")
            return

        fields = list(dict.fromkeys(
            key
            for row in rows
            for key in row
        ))

        writer = csv.DictWriter(
            stream,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(rows)


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as stream:

        return list(csv.DictReader(stream))


def readonly_connection(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def scalar(connection, sql, parameters=()):

    return connection.execute(
        sql,
        parameters
    ).fetchone()[0]


def read_rows(connection, table, fields=None):

    selection = (
        "*"
        if fields is None
        else ", ".join(q(field) for field in fields)
    )

    cursor = connection.execute(
        f"SELECT {selection} FROM {q(table)}"
    )

    return [dict(row) for row in cursor]


def field_names(connection, table):

    return [
        row[1]
        for row in connection.execute(
            f"PRAGMA table_info({q(table)})"
        )
    ]


def missing(value):

    return (
        value is None
        or (
            isinstance(value, str)
            and value.strip(" ") == ""
        )
    )


def number(value):

    if missing(value):
        return None

    result = Decimal(str(value).strip())

    if not result.is_finite():

        raise ValueError(
            "Nonfinite source numeric value detected"
        )

    return result


def total(left, right):

    if left is None or right is None:
        return None

    return left + right


def nullable_sum(values):

    eligible = [
        value for value in values
        if value is not None
    ]

    if not eligible:
        return None

    return sum(eligible, Decimal("0"))


def equal(expected, actual):

    if expected is None or actual is None:
        return expected is None and actual is None

    if isinstance(expected, Decimal):

        if not isinstance(actual, (int, float)):
            return False

        if not math.isfinite(float(actual)):
            return False

        return math.isclose(
            float(expected),
            float(actual),
            rel_tol=REL_TOLERANCE,
            abs_tol=ABS_TOLERANCE
        )

    if isinstance(expected, int):

        return (
            isinstance(actual, int)
            and expected == actual
        )

    return (
        type(expected) is type(actual)
        and expected == actual
    )


def key_for(row, fields):

    return tuple(row[field] for field in fields)


def group_rows(rows, fields):

    groups = defaultdict(list)

    for row in rows:

        groups[key_for(row, fields)].append(row)

    return groups


def diagnostic(name, value, interpretation):

    DIAGNOSTICS.append({
        "Diagnostic": name,
        "Value": value,
        "Interpretation": interpretation
    })


def benchmark(name, expected, actual):

    passed = control(
        "Independent benchmark",
        name,
        expected,
        actual
    )

    BENCHMARKS.append({
        "Benchmark": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL"
    })


# ============================================================
# 3. DATABASE PRESERVATION
# ============================================================

def database_fingerprints():

    result = {}

    for label, path in DATABASES.items():

        require(
            "Database protection",
            f"{label}: exists",
            True,
            path.is_file()
        )

        for suffix in ("-wal", "-shm", "-journal"):

            require(
                "Database protection",
                f"{label}: no {suffix} sidecar",
                False,
                Path(str(path) + suffix).exists()
            )

        result[label] = sha256_file(path)

    return result


# ============================================================
# 4. HISTORICAL EVIDENCE VERIFICATION
# ============================================================

def verify_previous_evidence():

    global PREVIOUS
    global PREVIOUS_INVENTORY

    summary_path = (
        PREVIOUS_ARCHIVE
        / "803_hr_development_summary.json"
    )

    PREVIOUS = json.loads(
        summary_path.read_text(
            encoding="utf-8-sig"
        )
    )

    expected_summary = {
        "Run_ID": PREVIOUS_RUN,
        "Script": "41B",
        "Script_Version": "1.0",
        "Controls_Assessed": 695,
        "Controls_Passed": 695,
        "Controls_Failed": 0,
        "HR_Views_Validated": 25,
        "HR_Analytical_Rows": 523219,
        "HR_Analytical_Columns": 220,
        "HR_Analytical_Cells": 5836328,
        "Benchmarks_Assessed": 37,
        "Benchmarks_Passed": 37,
        "Dependencies_Documented": 42,
        "Governance_Rules": 32,
        "Total_Enterprise_Views": 122,
        "All_Protected_Databases_Unchanged": True,
        "Development_Database_Published": True,
        "HR_SQL_Development_Passed": True,
        "Ready_For_Script_41C1": True,
        "Production_Database_Promoted": False,
        "Execution_Error": None
    }

    for field, expected in expected_summary.items():

        require(
            "Historical evidence",
            field,
            expected,
            PREVIOUS.get(field)
        )

    pinned_hashes = {

        "793_hr_analytical_sql_definitions.sql":
            "55D9BC8CE134D39304EDB09CBF1244C48BEA0EB420F2D944F5699B680A016F98",

        "794_hr_development_evidence.csv":
            "C6F7021554534D97AAF0DF5852573893F81217F4B707BE546D654E8A2286BCA9",

        "795_hr_analytical_view_inventory.csv":
            "044617A442473C687E0AFB7EF06E0B89D0996960F996827F66F5563D030FAED4",

        "796_hr_analytical_grain_validation.csv":
            "D77A07E1F617E9B137DA57BC474A973C3B3F9697B0574C838DCEF9759BFCB18D",

        "797_hr_enterprise_continuity.csv":
            "A8B712F18FA56ED55376B82619A5C30D123BB74FE8E6AF254962750341551225",

        "798_hr_dependency_catalog.csv":
            "8E8432EF3E1BEF6DDAFF6A937C817A4B4033F5D929CE7B9165CFBFE955B1DF54",

        "799_hr_development_benchmarks.csv":
            "77A06F0DBE3AF2EC34CA4565848BABDEB511927CEEAFAB4CCF612AAFE2A54032",

        "800_hr_development_governance.csv":
            "FE0D4480AE98C0EB88C0DADAFF072872FD4DD5D959394291D81B19348899D7F5",

        "801_hr_database_preservation.csv":
            "A143A8A69C29B2A7FBE77B76256A21FC233AB5498992E520FB5AF18B209742D3",

        "802_hr_development_controls.csv":
            "132EF1A91518F0651B1ADEF7D305FFEC0F989170D1B7331C5BCAB996A3C4EDC5"
    }

    require(
        "Historical evidence",
        "Prior report fingerprints",
        pinned_hashes,
        PREVIOUS["Report_SHA256"]
    )

    for name, expected in pinned_hashes.items():

        actual = sha256_file(
            PREVIOUS_ARCHIVE / name
        )

        require(
            "Historical evidence",
            name,
            expected,
            actual
        )

        EVIDENCE.append({
            "File": name,
            "Expected_SHA256": expected,
            "Actual_SHA256": actual,
            "Status": "PASS"
        })

    prior_controls = read_csv(
        PREVIOUS_ARCHIVE
        / "802_hr_development_controls.csv"
    )

    require(
        "Historical evidence",
        "Previous control count",
        695,
        len(prior_controls)
    )

    require(
        "Historical evidence",
        "Previous failed controls",
        0,
        sum(
            row["Status"] != "PASS"
            for row in prior_controls
        )
    )

    previous_benchmarks = read_csv(
        PREVIOUS_ARCHIVE
        / "799_hr_development_benchmarks.csv"
    )

    require(
        "Historical evidence",
        "Previous benchmark count",
        37,
        len(previous_benchmarks)
    )

    require(
        "Historical evidence",
        "Previous failed benchmarks",
        0,
        sum(
            row["Status"] != "PASS"
            for row in previous_benchmarks
        )
    )

    PREVIOUS_INVENTORY = {
        row["View"]: row
        for row in read_csv(
            PREVIOUS_ARCHIVE
            / "795_hr_analytical_view_inventory.csv"
        )
    }

    require(
        "Historical evidence",
        "Previous HR view inventory",
        25,
        len(PREVIOUS_INVENTORY)
    )

    expected_prior_databases = {
        key: value
        for key, value in EXPECTED_HASHES.items()
        if key != "HR Development"
    }

    require(
        "Historical evidence",
        "Previous protected database fingerprints",
        expected_prior_databases,
        PREVIOUS["Database_SHA256_After"]
    )

    require(
        "Historical evidence",
        "Previous HR development fingerprint",
        EXPECTED_HASHES["HR Development"],
        PREVIOUS["HR_Development_Database_SHA256"]
    )


# ============================================================
# 5. INDEPENDENT CELL RECONCILIATION ENGINE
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


def reconcile(view, expected_rows, fields, grain):

    require(
        "Coverage",
        f"{view}: not previously validated",
        False,
        view in VALIDATED
    )

    previous = PREVIOUS_INVENTORY[view]

    actual_fields = field_names(
        DEVELOPMENT,
        view
    )

    require(
        "Schema",
        f"{view}: exact field names and order",
        fields,
        actual_fields
    )

    require(
        "Schema",
        f"{view}: previous column count",
        int(previous["Columns"]),
        len(fields)
    )

    require(
        "Schema",
        f"{view}: analytical grain",
        previous["Analytical_Key"],
        "|".join(grain)
    )

    require(
        "Privacy",
        f"{view}: restricted direct fields",
        [],
        sorted(
            set(
                field.lower()
                for field in actual_fields
            ) & RESTRICTED_COLUMNS
        )
    )

    expected_index = {}

    for row in expected_rows:

        if set(row) != set(fields):

            raise RuntimeError(
                f"{view}: incomplete reconstruction fields"
            )

        key = key_for(row, grain)

        if any(missing(value) for value in key):

            raise RuntimeError(
                f"{view}: null expected analytical key"
            )

        if key in expected_index:

            raise RuntimeError(
                f"{view}: duplicate expected analytical key"
            )

        expected_index[key] = row

    profiles = {
        field: {
            "Comparisons": 0,
            "Differences": 0,
            "Expected_Nulls": 0,
            "Actual_Nulls": 0,
            "Numeric_Comparisons": 0
        }
        for field in fields
    }

    seen = set()

    actual_count = 0
    duplicate_keys = 0
    null_keys = 0
    unexpected_rows = 0

    cursor = DEVELOPMENT.execute(
        f"SELECT * FROM {q(view)}"
    )

    for actual_row in cursor:

        actual = dict(actual_row)
        actual_count += 1

        key = key_for(actual, grain)

        if any(missing(value) for value in key):

            null_keys += 1
            continue

        if key in seen:

            duplicate_keys += 1
            continue

        seen.add(key)

        expected = expected_index.get(key)

        if expected is None:

            unexpected_rows += 1
            continue

        for field in fields:

            left = expected[field]
            right = actual[field]

            profile = profiles[field]

            profile["Comparisons"] += 1

            if left is None:
                profile["Expected_Nulls"] += 1

            if right is None:
                profile["Actual_Nulls"] += 1

            if isinstance(left, Decimal):
                profile["Numeric_Comparisons"] += 1

            if not equal(left, right):

                profile["Differences"] += 1

    missing_rows = len(
        set(expected_index) - seen
    )

    control(
        "Source coverage",
        f"{view}: expected rows",
        int(previous["Rows"]),
        len(expected_rows)
    )

    control(
        "Source coverage",
        f"{view}: actual rows",
        len(expected_rows),
        actual_count
    )

    control(
        "Analytical grain",
        f"{view}: null keys",
        0,
        null_keys
    )

    control(
        "Analytical grain",
        f"{view}: duplicate keys",
        0,
        duplicate_keys
    )

    control(
        "Source coverage",
        f"{view}: missing expected rows",
        0,
        missing_rows
    )

    control(
        "Source coverage",
        f"{view}: unexpected actual rows",
        0,
        unexpected_rows
    )

    differences = 0
    comparisons = 0

    for field, profile in profiles.items():

        differences += profile["Differences"]
        comparisons += profile["Comparisons"]

        control(
            "Cell reconciliation",
            f"{view}.{field}: complete comparisons",
            len(expected_rows),
            profile["Comparisons"]
        )

        control(
            "Cell reconciliation",
            f"{view}.{field}: differences",
            0,
            profile["Differences"]
        )

        control(
            "Null reconciliation",
            f"{view}.{field}: null counts",
            profile["Expected_Nulls"],
            profile["Actual_Nulls"]
        )

        RECONCILIATION.append({
            "View": view,
            "Column": field,
            **profile,
            "Status": (
                "PASS"
                if profile["Differences"] == 0
                and profile["Comparisons"] == len(expected_rows)
                and profile["Expected_Nulls"]
                    == profile["Actual_Nulls"]
                else "FAIL"
            )
        })

        if profile["Differences"]:

            EXCEPTIONS.append({
                "View": view,
                "Column": field,
                "Exception_Type": "CELL_DIFFERENCE",
                "Affected_Count": profile["Differences"]
            })

    for category, count in (
        ("MISSING_ROWS", missing_rows),
        ("UNEXPECTED_ROWS", unexpected_rows),
        ("NULL_KEYS", null_keys),
        ("DUPLICATE_KEYS", duplicate_keys)
    ):

        if count:

            EXCEPTIONS.append({
                "View": view,
                "Column": None,
                "Exception_Type": category,
                "Affected_Count": count
            })

    passed = (
        differences == 0
        and missing_rows == 0
        and unexpected_rows == 0
        and null_keys == 0
        and duplicate_keys == 0
        and actual_count == len(expected_rows)
        and actual_count == int(previous["Rows"])
        and comparisons == len(expected_rows) * len(fields)
    )

    INVENTORY.append({
        "View": view,
        "Expected_Rows": len(expected_rows),
        "Actual_Rows": actual_count,
        "Columns": len(fields),
        "Expected_Cells": len(expected_rows) * len(fields),
        "Cell_Comparisons": comparisons,
        "Cell_Differences": differences,
        "Missing_Rows": missing_rows,
        "Unexpected_Rows": unexpected_rows,
        "Null_Keys": null_keys,
        "Duplicate_Keys": duplicate_keys,
        "Analytical_Key": "|".join(grain),
        "Status": "PASS" if passed else "FAIL"
    })

    VALIDATED.add(view)

    log(
        f"{view}: "
        f"{actual_count:,} rows, "
        f"{comparisons:,} comparisons, "
        f"{differences:,} differences"
    )


# ============================================================
# 6. INDEPENDENT SOURCE PROJECTION
# ============================================================

def project(
    table,
    view,
    grain,
    specification,
    derived=None
):

    derived = derived or {}

    source_fields = list(dict.fromkeys(
        source
        for target, source, converter in specification
    ))

    raw_rows = read_rows(
        SOURCE,
        table,
        source_fields
    )

    result = []

    for raw in raw_rows:

        row = {}

        for target, source, converter in specification:

            value = raw[source]

            row[target] = (
                converter(value)
                if converter is not None
                else value
            )

        for target, calculator in derived.items():

            row[target] = calculator(row)

        result.append(row)

    fields = [
        target
        for target, source, converter in specification
    ] + list(derived)

    reconcile(
        view,
        result,
        fields,
        grain
    )

    return result


def direct(*fields):

    return [
        (field, field, None)
        for field in fields
    ]


def numeric(*fields):

    return [
        (field, field, number)
        for field in fields
    ]


def alias(target, source):

    return (target, source, None)


# ============================================================
# 7. EMPLOYEE AND ORGANIZATION
# ============================================================

def validate_employee():

    return project(
        "Employee",
        "vw_hr_employee",
        ["EmployeeID"],

        direct(
            "EmployeeID",
            "CostCenterID",
            "JobFamily",
            "JobLevel",
            "WorkLocation",
            "HireDate",
            "TerminationDate",
            "EmploymentStatus",
            "IsActive",
            "PayClass",
            "OvertimeEligible"
        )

        + numeric("StandardHoursPerWeek")
    )


def validate_cost_center():

    return project(
        "CostCenter",
        "vw_hr_cost_center",
        ["CostCenterID"],

        direct(
            "CostCenterID",
            "CostCenterName",
            "ParentCostCenterID",
            "IsActive"
        )
    )


def validate_employment_events(employees):

    result = []

    for employee in employees:

        for event_type, source_field in (
            ("Hire", "HireDate"),
            ("Termination", "TerminationDate")
        ):

            if not missing(employee[source_field]):

                result.append({
                    "EmployeeID": employee["EmployeeID"],
                    "EventType": event_type,
                    "EventDate": employee[source_field],
                    "CurrentCostCenterID":
                        employee["CostCenterID"]
                })

    reconcile(
        "vw_hr_employment_events",
        result,

        [
            "EmployeeID",
            "EventType",
            "EventDate",
            "CurrentCostCenterID"
        ],

        ["EmployeeID", "EventType"]
    )

    counts = Counter(
        row["EventType"]
        for row in result
    )

    diagnostic(
        "Recorded hire events",
        counts["Hire"],
        "Recorded events, not historical headcount."
    )

    diagnostic(
        "Recorded termination events",
        counts["Termination"],
        "Recorded events, not turnover rates."
    )

    benchmark(
        "Employment event rows",
        133,
        len(result)
    )


# ============================================================
# 8. SHIFT DEFINITIONS AND ASSIGNMENTS
# ============================================================

def validate_shift_definition():

    return project(
        "ShiftDefinition",
        "vw_hr_shift_definition",
        ["ShiftDefinitionID"],

        direct(
            "ShiftDefinitionID",
            "ShiftCode",
            "ShiftName",
            "Department"
        )

        + [
            alias(
                "RecordedWorkCenterID",
                "WorkCenterID"
            )
        ]

        + direct(
            "StartTime",
            "EndTime",
            "StandardBreakMinutes",
            "ShiftType",
            "IsOvernight",
            "IsActive"
        )
    )


def validate_shift_assignment():

    return project(
        "EmployeeShiftAssignment",
        "vw_hr_shift_assignment",
        ["EmployeeShiftAssignmentID"],

        direct(
            "EmployeeShiftAssignmentID",
            "EmployeeID",
            "ShiftDefinitionID",
            "EffectiveStartDate",
            "EffectiveEndDate"
        )

        + [
            alias(
                "RecordedWorkCenterID",
                "WorkCenterID"
            )
        ]

        + direct("IsPrimary"),

        {
            "IsOpenEnded":
                lambda row: int(
                    missing(row["EffectiveEndDate"])
                )
        }
    )


def validate_shift_roster():

    return project(
        "EmployeeShiftRoster",
        "vw_hr_shift_roster",
        ["EmployeeShiftRosterID"],

        direct(
            "EmployeeShiftRosterID",
            "EmployeeID",
            "RosterDate",
            "ShiftDefinitionID"
        )

        + [
            alias(
                "RecordedWorkCenterID",
                "WorkCenterID"
            )
        ]

        + direct(
            "ScheduledStartTime",
            "ScheduledEndTime"
        )

        + numeric("ScheduledHours")

        + direct("RosterStatus")
    )


# ============================================================
# 9. TIME CLOCK AND PUNCH RECORDS
# ============================================================

def validate_time_clock():

    raw = read_rows(
        SOURCE,
        "TimeClockEntry",

        [
            "TimeClockEntryID",
            "EmployeeID",
            "PayrollPeriodID",
            "WorkDate",
            "ShiftDefinitionID",
            "EmployeeShiftRosterID",
            "OvertimeApprovalID",
            "WorkCenterID",
            "WorkOrderID",
            "WorkOrderOperationID",
            "ClockInTime",
            "ClockOutTime",
            "BreakMinutes",
            "RegularHours",
            "OvertimeHours",
            "ClockStatus"
        ]
    )

    result = []

    for row in raw:

        regular = number(row["RegularHours"])
        overtime = number(row["OvertimeHours"])

        result.append({
            "TimeClockEntryID": row["TimeClockEntryID"],
            "EmployeeID": row["EmployeeID"],
            "PayrollPeriodID": row["PayrollPeriodID"],
            "WorkDate": row["WorkDate"],
            "ShiftDefinitionID": row["ShiftDefinitionID"],
            "EmployeeShiftRosterID":
                row["EmployeeShiftRosterID"],

            "RecordedOvertimeApprovalID":
                row["OvertimeApprovalID"],

            "RecordedWorkCenterID":
                row["WorkCenterID"],

            "RecordedWorkOrderID":
                row["WorkOrderID"],

            "RecordedWorkOrderOperationID":
                row["WorkOrderOperationID"],

            "ClockInTime": row["ClockInTime"],
            "ClockOutTime": row["ClockOutTime"],
            "BreakMinutes": row["BreakMinutes"],

            "RegularHours": regular,
            "OvertimeHours": overtime,

            "RecordedTotalHours":
                total(regular, overtime),

            "ClockStatus": row["ClockStatus"],

            "IncompleteClockFlag":
                int(
                    missing(row["ClockInTime"])
                    or missing(row["ClockOutTime"])
                )
        })

    fields = [
        "TimeClockEntryID",
        "EmployeeID",
        "PayrollPeriodID",
        "WorkDate",
        "ShiftDefinitionID",
        "EmployeeShiftRosterID",
        "RecordedOvertimeApprovalID",
        "RecordedWorkCenterID",
        "RecordedWorkOrderID",
        "RecordedWorkOrderOperationID",
        "ClockInTime",
        "ClockOutTime",
        "BreakMinutes",
        "RegularHours",
        "OvertimeHours",
        "RecordedTotalHours",
        "ClockStatus",
        "IncompleteClockFlag"
    ]

    reconcile(
        "vw_hr_time_clock",
        result,
        fields,
        ["TimeClockEntryID"]
    )

    benchmark(
        "Incomplete clock records",
        3,
        sum(
            row["IncompleteClockFlag"]
            for row in result
        )
    )

    return result


def validate_time_clock_punch():

    return project(
        "TimeClockPunch",
        "vw_hr_time_clock_punch",
        ["TimeClockPunchID"],

        direct(
            "TimeClockPunchID",
            "EmployeeID",
            "PayrollPeriodID",
            "WorkDate",
            "EmployeeShiftRosterID",
            "TimeClockEntryID"
        )

        + [
            alias(
                "RecordedWorkCenterID",
                "WorkCenterID"
            )
        ]

        + direct(
            "PunchTimestamp",
            "PunchType",
            "PunchSource",
            "SequenceNumber"
        )
    )


def validate_punch_reconciliation(clock, punches):

    groups = defaultdict(list)

    for punch in punches:

        reference = punch["TimeClockEntryID"]

        if reference is not None:

            groups[reference].append(punch)

    result = []

    for row in clock:

        records = groups.get(
            row["TimeClockEntryID"],
            []
        )

        sequences = [
            punch["SequenceNumber"]
            for punch in records
            if punch["SequenceNumber"] is not None
        ]

        count = len(records)

        result.append({
            "TimeClockEntryID":
                row["TimeClockEntryID"],

            "EmployeeID": row["EmployeeID"],
            "WorkDate": row["WorkDate"],

            "PunchCount": count,

            "DistinctSequenceCount":
                len(set(sequences)),

            "MissingSequenceCount":
                count - len(sequences),

            "OddPunchCountFlag":
                int(count % 2 == 1),

            "NoPunchRecordsFlag":
                int(count == 0)
        })

    reconcile(
        "vw_hr_punch_reconciliation",
        result,

        [
            "TimeClockEntryID",
            "EmployeeID",
            "WorkDate",
            "PunchCount",
            "DistinctSequenceCount",
            "MissingSequenceCount",
            "OddPunchCountFlag",
            "NoPunchRecordsFlag"
        ],

        ["TimeClockEntryID"]
    )

    diagnostic(
        "Clock records with odd punch counts",
        sum(
            row["OddPunchCountFlag"]
            for row in result
        ),
        "Sequence diagnostic only; not certified punch pairing."
    )

    diagnostic(
        "Clock records without punches",
        sum(
            row["NoPunchRecordsFlag"]
            for row in result
        ),
        "Missing recorded punch activity."
    )

    clock_ids = {
        row["TimeClockEntryID"]
        for row in clock
    }

    diagnostic(
        "Punch records with unmatched clock references",
        sum(
            row["TimeClockEntryID"] is not None
            and row["TimeClockEntryID"] not in clock_ids
            for row in punches
        ),
        "Exact identifier comparison."
    )

    return result


# ============================================================
# 10. ATTENDANCE, ABSENCE AND OVERTIME
# ============================================================

def validate_attendance_exception():

    return project(
        "AttendanceException",
        "vw_hr_attendance_exception",
        ["AttendanceExceptionID"],

        direct(
            "AttendanceExceptionID",
            "EmployeeID",
            "PayrollPeriodID",
            "WorkDate",
            "ShiftDefinitionID",
            "EmployeeShiftRosterID",
            "TimeClockEntryID",
            "ExceptionType",
            "Severity"
        )

        + numeric("MinutesVariance")

        + direct(
            "Status",
            "ReviewedDate"
        )
    )


def validate_absence():

    return project(
        "EmployeeAbsence",
        "vw_hr_absence",
        ["EmployeeAbsenceID"],

        direct(
            "EmployeeAbsenceID",
            "EmployeeID",
            "PayrollPeriodID",
            "AbsenceDate",
            "EmployeeShiftRosterID",
            "AbsenceType"
        )

        + numeric("HoursAbsent")

        + direct(
            "IsPaid",
            "ApprovedDate"
        )
    )


def validate_overtime():

    return project(
        "OvertimeApproval",
        "vw_hr_overtime_approval",
        ["OvertimeApprovalID"],

        direct(
            "OvertimeApprovalID",
            "EmployeeID",
            "PayrollPeriodID",
            "WorkDate",
            "EmployeeShiftRosterID"
        )

        + [
            alias(
                "RecordedWorkCenterID",
                "WorkCenterID"
            ),

            alias(
                "RecordedWorkOrderID",
                "WorkOrderID"
            ),

            alias(
                "RecordedWorkOrderOperationID",
                "WorkOrderOperationID"
            )
        ]

        + numeric(
            "RequestedHours",
            "ApprovedHours"
        )

        + direct(
            "ReasonCode",
            "ApprovedDate",
            "Status"
        )
    )


# ============================================================
# 11. MANUFACTURING AND SERVICE LABOR
# ============================================================

def validate_manufacturing_labor():

    return project(
        "LaborTimeEntry",
        "vw_hr_manufacturing_labor",
        ["LaborTimeEntryID"],

        direct(
            "LaborTimeEntryID",
            "PayrollPeriodID",
            "EmployeeID"
        )

        + [
            alias(
                "RecordedWorkOrderID",
                "WorkOrderID"
            ),

            alias(
                "RecordedWorkOrderOperationID",
                "WorkOrderOperationID"
            )
        ]

        + direct(
            "TimeClockEntryID",
            "WorkDate",
            "LaborType"
        )

        + numeric(
            "RegularHours",
            "OvertimeHours"
        ),

        {
            "RecordedAllocatedHours":
                lambda row: total(
                    row["RegularHours"],
                    row["OvertimeHours"]
                )
        }
    )


def validate_service_assignment():

    return project(
        "ServiceEngagementAssignment",
        "vw_hr_service_assignment",
        ["ServiceEngagementAssignmentID"],

        direct(
            "ServiceEngagementAssignmentID",
            "ServiceEngagementID",
            "EmployeeID",
            "AssignedRole"
        )

        + numeric("AssignedHours")

        + direct("Status")
    )


def validate_service_labor():

    raw = read_rows(
        SOURCE,
        "ServiceTimeEntry",

        [
            "ServiceTimeEntryID",
            "ServiceEngagementID",
            "ServiceEngagementAssignmentID",
            "EmployeeID",
            "WorkDate",
            "BillableHours",
            "NonBillableHours",
            "BillingStatus"
        ]
    )

    result = []

    for row in raw:

        billable = number(row["BillableHours"])

        nonbillable = number(
            row["NonBillableHours"]
        )

        result.append({
            "ServiceTimeEntryID":
                row["ServiceTimeEntryID"],

            "ServiceEngagementID":
                row["ServiceEngagementID"],

            "ServiceEngagementAssignmentID":
                row["ServiceEngagementAssignmentID"],

            "EmployeeID": row["EmployeeID"],
            "WorkDate": row["WorkDate"],

            "BillableHours": billable,

            "NonBillableHours": nonbillable,

            "RecordedServiceHours":
                total(billable, nonbillable),

            "BillingStatus": row["BillingStatus"]
        })

    reconcile(
        "vw_hr_service_labor",
        result,

        [
            "ServiceTimeEntryID",
            "ServiceEngagementID",
            "ServiceEngagementAssignmentID",
            "EmployeeID",
            "WorkDate",
            "BillableHours",
            "NonBillableHours",
            "RecordedServiceHours",
            "BillingStatus"
        ],

        ["ServiceTimeEntryID"]
    )

    return result


# ============================================================
# 12. EMPLOYEE-DAY LABOR RECONCILIATION
# ============================================================

def employee_day_summary(rows, hours_field):

    groups = defaultdict(list)

    excluded = 0

    for row in rows:

        if (
            row["EmployeeID"] is None
            or missing(row["WorkDate"])
        ):

            excluded += 1
            continue

        key = (
            row["EmployeeID"],
            row["WorkDate"]
        )

        groups[key].append(
            row[hours_field]
        )

    result = {
        key: (
            len(values),
            nullable_sum(values)
        )
        for key, values in groups.items()
    }

    return result, excluded


def validate_labor_reconciliation(
    clock,
    manufacturing,
    service
):

    c, excluded_clock = employee_day_summary(
        clock,
        "RecordedTotalHours"
    )

    m, excluded_manufacturing = employee_day_summary(
        manufacturing,
        "RecordedAllocatedHours"
    )

    s, excluded_service = employee_day_summary(
        service,
        "RecordedServiceHours"
    )

    keys = set(c) | set(m) | set(s)

    result = []

    for employee_id, work_date in keys:

        key = (employee_id, work_date)

        clock_count, clock_hours = c.get(
            key,
            (None, None)
        )

        manufacturing_count, manufacturing_hours = m.get(
            key,
            (None, None)
        )

        service_count, service_hours = s.get(
            key,
            (None, None)
        )

        difference = (
            clock_hours - manufacturing_hours

            if clock_hours is not None
            and manufacturing_hours is not None

            else None
        )

        result.append({
            "EmployeeID": employee_id,
            "WorkDate": work_date,

            "ClockRecords": clock_count,
            "ClockHours": clock_hours,

            "ManufacturingRecords":
                manufacturing_count,

            "ManufacturingHours":
                manufacturing_hours,

            "ServiceRecords": service_count,
            "ServiceHours": service_hours,

            "HasClockRecords": int(key in c),

            "HasManufacturingRecords":
                int(key in m),

            "HasServiceRecords": int(key in s),

            "ClockManufacturingDifference":
                difference
        })

    reconcile(
        "vw_hr_labor_reconciliation",
        result,

        [
            "EmployeeID",
            "WorkDate",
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
        ],

        ["EmployeeID", "WorkDate"]
    )

    benchmark(
        "Clock employee-day groups",
        52961,
        len(c)
    )

    benchmark(
        "Manufacturing employee-day groups",
        52964,
        len(m)
    )

    benchmark(
        "Service employee-day groups",
        2135,
        len(s)
    )

    benchmark(
        "Clock-manufacturing overlap",
        52961,
        len(set(c) & set(m))
    )

    benchmark(
        "Manufacturing groups without clock records",
        3,
        len(set(m) - set(c))
    )

    benchmark(
        "Service groups without clock records",
        2135,
        len(set(s) - set(c))
    )

    benchmark(
        "Combined distinct employee-day groups",
        55099,
        len(keys)
    )

    diagnostic(
        "Clock records excluded from employee-day grouping",
        excluded_clock,
        "Missing grouping keys."
    )

    diagnostic(
        "Manufacturing records excluded from grouping",
        excluded_manufacturing,
        "Missing grouping keys."
    )

    diagnostic(
        "Service records excluded from grouping",
        excluded_service,
        "Missing grouping keys."
    )

    diagnostic(
        "Manufacturing employee-days exceeding clock hours",
        sum(
            row["ClockManufacturingDifference"] is not None

            and row["ClockManufacturingDifference"]
                < -Decimal(str(ABS_TOLERANCE))

            for row in result
        ),
        "Source-specific hours remain nonadditive."
    )

    return result


# ============================================================
# 13. ROSTER RECONCILIATION
# ============================================================

def validate_roster_reconciliation(clock, roster):

    roster_index = {
        row["EmployeeShiftRosterID"]: row
        for row in roster
    }

    require(
        "Relationship",
        "Roster reference key uniqueness",
        len(roster),
        len(roster_index)
    )

    result = []

    for row in clock:

        reference = row["EmployeeShiftRosterID"]

        match = (
            roster_index.get(reference)
            if reference is not None
            else None
        )

        if missing(reference):

            status = "MISSING_REFERENCE"

        elif match is None:

            status = "UNMATCHED_REFERENCE"

        elif row["EmployeeID"] != match["EmployeeID"]:

            status = "EMPLOYEE_MISMATCH"

        elif row["WorkDate"] != match["RosterDate"]:

            status = "DATE_MISMATCH"

        elif (
            row["ShiftDefinitionID"]
            != match["ShiftDefinitionID"]
        ):

            status = "SHIFT_MISMATCH"

        else:

            status = "EXACT_CONSISTENT_MATCH"

        difference = None

        if match is not None:

            comparisons = (
                (
                    row["EmployeeID"],
                    match["EmployeeID"]
                ),
                (
                    row["WorkDate"],
                    match["RosterDate"]
                ),
                (
                    row["ShiftDefinitionID"],
                    match["ShiftDefinitionID"]
                )
            )

            consistent = all(
                left is not None
                and right is not None
                and left == right

                for left, right in comparisons
            )

            if (
                consistent
                and row["RecordedTotalHours"] is not None
                and match["ScheduledHours"] is not None
            ):

                difference = (
                    row["RecordedTotalHours"]
                    - match["ScheduledHours"]
                )

        result.append({
            "TimeClockEntryID":
                row["TimeClockEntryID"],

            "EmployeeID": row["EmployeeID"],
            "WorkDate": row["WorkDate"],

            "EmployeeShiftRosterID": reference,

            "RosterDate":
                match["RosterDate"]
                if match is not None else None,

            "ScheduledHours":
                match["ScheduledHours"]
                if match is not None else None,

            "RecordedTotalHours":
                row["RecordedTotalHours"],

            "ReconciliationStatus": status,

            "RecordedScheduleHoursDifference":
                difference
        })

    reconcile(
        "vw_hr_roster_reconciliation",
        result,

        [
            "TimeClockEntryID",
            "EmployeeID",
            "WorkDate",
            "EmployeeShiftRosterID",
            "RosterDate",
            "ScheduledHours",
            "RecordedTotalHours",
            "ReconciliationStatus",
            "RecordedScheduleHoursDifference"
        ],

        ["TimeClockEntryID"]
    )

    counts = Counter(
        row["ReconciliationStatus"]
        for row in result
    )

    for status in (
        "MISSING_REFERENCE",
        "UNMATCHED_REFERENCE",
        "EMPLOYEE_MISMATCH",
        "DATE_MISMATCH",
        "SHIFT_MISMATCH",
        "EXACT_CONSISTENT_MATCH"
    ):

        diagnostic(
            f"Roster reconciliation: {status}",
            counts[status],
            "Mutually exclusive SQL-compatible status."
        )

    # Separate diagnostics count overlapping inconsistencies.

    date_mismatches = 0
    employee_mismatches = 0
    shift_mismatches = 0

    for row in clock:

        match = roster_index.get(
            row["EmployeeShiftRosterID"]
        )

        if match is None:
            continue

        date_mismatches += int(
            row["WorkDate"] != match["RosterDate"]
        )

        employee_mismatches += int(
            row["EmployeeID"] != match["EmployeeID"]
        )

        shift_mismatches += int(
            row["ShiftDefinitionID"]
            != match["ShiftDefinitionID"]
        )

    benchmark(
        "Clock-to-roster date mismatches",
        6,
        date_mismatches
    )

    diagnostic(
        "Independent roster employee mismatches",
        employee_mismatches,
        "May overlap other inconsistency categories."
    )

    diagnostic(
        "Independent roster shift mismatches",
        shift_mismatches,
        "May overlap other inconsistency categories."
    )

    return result


# ============================================================
# 14. SUPPLEMENTARY RELATIONSHIP DIAGNOSTICS
# ============================================================

def validate_relationship_diagnostics(
    employees,
    clock,
    roster,
    overtime,
    attendance,
    service_assignments,
    service
):

    employee_ids = {
        row["EmployeeID"]
        for row in employees
    }

    raw_managers = read_rows(
        SOURCE,
        "Employee",
        ["ManagerID"]
    )

    unresolved_managers = sum(
        not missing(row["ManagerID"])
        and row["ManagerID"] not in employee_ids

        for row in raw_managers
    )

    benchmark(
        "Unresolved employee manager references",
        119,
        unresolved_managers
    )

    approval_ids = {
        row["OvertimeApprovalID"]
        for row in overtime
    }

    positive_overtime = [
        row
        for row in clock

        if row["OvertimeHours"] is not None
        and row["OvertimeHours"] > 0
    ]

    benchmark(
        "Positive recorded overtime entries",
        23268,
        len(positive_overtime)
    )

    unmatched_positive_overtime = sum(
        row["RecordedOvertimeApprovalID"]
        not in approval_ids

        for row in positive_overtime
    )

    benchmark(
        "Positive overtime without exact approval reference",
        23268,
        unmatched_positive_overtime
    )

    diagnostic(
        "Positive overtime without exact approval reference",
        unmatched_positive_overtime,
        "Does not establish unauthorized overtime."
    )

    roster_index = {
        row["EmployeeShiftRosterID"]: row
        for row in roster
    }

    missing_attendance_roster = 0
    attendance_employee_mismatches = 0
    attendance_date_mismatches = 0

    for row in attendance:

        reference = row["EmployeeShiftRosterID"]

        if missing(reference):

            missing_attendance_roster += 1
            continue

        match = roster_index.get(reference)

        if match is None:
            continue

        attendance_employee_mismatches += int(
            row["EmployeeID"] != match["EmployeeID"]
        )

        attendance_date_mismatches += int(
            row["WorkDate"] != match["RosterDate"]
        )

    diagnostic(
        "Attendance exceptions missing roster reference",
        missing_attendance_roster,
        "Reference completeness diagnostic."
    )

    diagnostic(
        "Attendance exception-to-roster employee mismatches",
        attendance_employee_mismatches,
        "Roster-based diagnostic."
    )

    diagnostic(
        "Attendance exception-to-roster date mismatches",
        attendance_date_mismatches,
        "Roster-based diagnostic."
    )

    assignment_index = {
        row["ServiceEngagementAssignmentID"]: row
        for row in service_assignments
    }

    missing_assignment = 0
    unmatched_assignment = 0
    employee_mismatch = 0
    engagement_mismatch = 0

    for row in service:

        reference = row["ServiceEngagementAssignmentID"]

        if missing(reference):

            missing_assignment += 1
            continue

        match = assignment_index.get(reference)

        if match is None:

            unmatched_assignment += 1
            continue

        employee_mismatch += int(
            row["EmployeeID"] != match["EmployeeID"]
        )

        engagement_mismatch += int(
            row["ServiceEngagementID"]
            != match["ServiceEngagementID"]
        )

    diagnostic(
        "Service labor missing assignment references",
        missing_assignment,
        "No assignment attribution assumed."
    )

    diagnostic(
        "Service labor unmatched assignment references",
        unmatched_assignment,
        "Exact identifier comparison."
    )

    diagnostic(
        "Service assignment employee mismatches",
        employee_mismatch,
        "Employee consistency diagnostic."
    )

    diagnostic(
        "Service assignment engagement mismatches",
        engagement_mismatch,
        "Engagement consistency diagnostic."
    )


# ============================================================
# 15. VALIDATION SCOPE
# ============================================================

SOURCE_VIEWS = {
    "vw_hr_employee",
    "vw_hr_cost_center",
    "vw_hr_employment_events",
    "vw_hr_shift_definition",
    "vw_hr_shift_assignment",
    "vw_hr_shift_roster",
    "vw_hr_time_clock",
    "vw_hr_time_clock_punch",
    "vw_hr_punch_reconciliation",
    "vw_hr_attendance_exception",
    "vw_hr_absence",
    "vw_hr_overtime_approval",
    "vw_hr_manufacturing_labor",
    "vw_hr_service_assignment",
    "vw_hr_service_labor",
    "vw_hr_labor_reconciliation",
    "vw_hr_roster_reconciliation"
}

DEFERRED_VIEWS = {
    "vw_hr_workforce_composition",
    "vw_hr_monthly_schedule",
    "vw_hr_monthly_attendance",
    "vw_hr_monthly_absence",
    "vw_hr_monthly_overtime",
    "vw_hr_cost_center_performance",
    "vw_hr_monthly_performance",
    "vw_hr_data_quality"
}


def validate_scope():

    require(
        "Validation scope",
        "Source-level views",
        17,
        len(SOURCE_VIEWS)
    )

    require(
        "Validation scope",
        "Deferred aggregation views",
        8,
        len(DEFERRED_VIEWS)
    )

    require(
        "Validation scope",
        "No overlap between validation stages",
        [],
        sorted(SOURCE_VIEWS & DEFERRED_VIEWS)
    )

    require(
        "Validation scope",
        "All HR views allocated",
        sorted(PREVIOUS_INVENTORY),
        sorted(SOURCE_VIEWS | DEFERRED_VIEWS)
    )

    require(
        "Validation scope",
        "All source-level views independently assessed",
        sorted(SOURCE_VIEWS),
        sorted(VALIDATED)
    )

    expected_rows = sum(
        int(PREVIOUS_INVENTORY[name]["Rows"])
        for name in SOURCE_VIEWS
    )

    expected_columns = sum(
        int(PREVIOUS_INVENTORY[name]["Columns"])
        for name in SOURCE_VIEWS
    )

    expected_cells = sum(
        int(PREVIOUS_INVENTORY[name]["Cells"])
        for name in SOURCE_VIEWS
    )

    require(
        "Validation coverage",
        "Source-level analytical rows",
        expected_rows,
        sum(
            row["Actual_Rows"]
            for row in INVENTORY
        )
    )

    require(
        "Validation coverage",
        "Source-level analytical columns",
        expected_columns,
        len(RECONCILIATION)
    )

    require(
        "Validation coverage",
        "Complete analytical cell comparisons",
        expected_cells,
        sum(
            row["Comparisons"]
            for row in RECONCILIATION
        )
    )

    require(
        "Validation coverage",
        "Total cell differences",
        0,
        sum(
            row["Differences"]
            for row in RECONCILIATION
        )
    )


# ============================================================
# 16. REPORT GENERATION
# ============================================================

def generate_reports():

    reports = {

        "804_hr_independent_source_evidence.csv":
            EVIDENCE,

        "805_hr_independent_view_inventory.csv":
            INVENTORY,

        "806_hr_source_cell_reconciliation.csv":
            RECONCILIATION,

        "807_hr_source_validation_exceptions.csv":
            EXCEPTIONS,

        "808_hr_relationship_diagnostics.csv":
            DIAGNOSTICS,

        "809_hr_independent_source_benchmarks.csv":
            BENCHMARKS,

        "810_hr_source_database_preservation.csv":
            PRESERVATION,

        "811_hr_independent_source_controls.csv":
            CONTROLS
    }

    for name, rows in reports.items():

        write_csv(name, rows)

    report_hashes = {
        name: sha256_file(ARCHIVE / name)
        for name in reports
    }

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    unchanged = (
        len(BEFORE) == 7
        and BEFORE == AFTER
        and BEFORE == EXPECTED_HASHES
    )

    validated_columns = sum(
        row["Status"] == "PASS"
        for row in RECONCILIATION
    )

    validated_views = sum(
        row["Status"] == "PASS"
        for row in INVENTORY
    )

    differences = sum(
        row["Differences"]
        for row in RECONCILIATION
    )

    comparisons = sum(
        row["Comparisons"]
        for row in RECONCILIATION
    )

    passed = (
        ERROR is None
        and failed == 0
        and unchanged
        and validated_views == 17
        and differences == 0
        and not EXCEPTIONS
        and VALIDATED == SOURCE_VIEWS
    )

    summary = {

        "Run_ID": RUN_ID,
        "Script": "41C1",
        "Script_Version": VERSION,

        "Previous_Development_Run_ID":
            PREVIOUS_RUN,

        "Previous_Development_Summary_SHA256":
            sha256_file(
                PREVIOUS_ARCHIVE
                / "803_hr_development_summary.json"
            )
            if (
                PREVIOUS_ARCHIVE
                / "803_hr_development_summary.json"
            ).is_file()
            else None,

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Controls_Assessed":
            len(CONTROLS),

        "Controls_Passed":
            len(CONTROLS) - failed,

        "Controls_Failed":
            failed,

        "Total_HR_Views":
            25,

        "Source_Level_Views_Assessed":
            len(INVENTORY),

        "Source_Level_Views_Validated":
            validated_views,

        "Source_Level_Rows_Assessed":
            sum(
                row["Actual_Rows"]
                for row in INVENTORY
            ),

        "Source_Level_Columns_Assessed":
            len(RECONCILIATION),

        "Source_Level_Columns_Validated":
            validated_columns,

        "Cell_Comparisons":
            comparisons,

        "Cell_Differences":
            differences,

        "Numeric_Cell_Comparisons":
            sum(
                row["Numeric_Comparisons"]
                for row in RECONCILIATION
            ),

        "Expected_Null_Values":
            sum(
                row["Expected_Nulls"]
                for row in RECONCILIATION
            ),

        "Actual_Null_Values":
            sum(
                row["Actual_Nulls"]
                for row in RECONCILIATION
            ),

        "Missing_Analytical_Rows":
            sum(
                row["Missing_Rows"]
                for row in INVENTORY
            ),

        "Unexpected_Analytical_Rows":
            sum(
                row["Unexpected_Rows"]
                for row in INVENTORY
            ),

        "Null_Analytical_Keys":
            sum(
                row["Null_Keys"]
                for row in INVENTORY
            ),

        "Duplicate_Analytical_Keys":
            sum(
                row["Duplicate_Keys"]
                for row in INVENTORY
            ),

        "Exception_Categories":
            len(EXCEPTIONS),

        "Relationship_Diagnostics":
            len(DIAGNOSTICS),

        "Benchmarks_Assessed":
            len(BENCHMARKS),

        "Benchmarks_Passed":
            sum(
                row["Status"] == "PASS"
                for row in BENCHMARKS
            ),

        "Deferred_Aggregation_Views":
            len(DEFERRED_VIEWS),

        "Deferred_View_Names":
            sorted(DEFERRED_VIEWS),

        "Validated_View_Names":
            sorted(VALIDATED),

        "Deferred_Columns":
            sum(
                int(PREVIOUS_INVENTORY[name]["Columns"])
                for name in DEFERRED_VIEWS
                if name in PREVIOUS_INVENTORY
            ),

        "Deferred_Cells":
            sum(
                int(PREVIOUS_INVENTORY[name]["Cells"])
                for name in DEFERRED_VIEWS
                if name in PREVIOUS_INVENTORY
            ),

        "Numeric_Absolute_Tolerance":
            ABS_TOLERANCE,

        "Numeric_Relative_Tolerance":
            REL_TOLERANCE,

        "Database_SHA256_Before":
            BEFORE,

        "Database_SHA256_After":
            AFTER,

        "All_Databases_Unchanged":
            unchanged,

        "Employee_Level_Personal_Records_Exported":
            0,

        "Source_Data_Modifications":
            0,

        "SQL_Definitions_Modified":
            False,

        "Monetary_Analytical_Fields_Assessed":
            0,

        "Full_Monetary_Precision_Certified":
            False,

        "Full_Independent_Column_Coverage":
            False,

        "Final_Aggregation_Certification_Completed":
            False,

        "Management_Hierarchy_Approved":
            False,

        "Historical_Headcount_Completeness_Confirmed":
            False,

        "Enterprise_Workforce_Hours_Certified":
            False,

        "Business_KPIs_Certified":
            0,

        "Business_Approval_Completed":
            False,

        "Public_Release_Approved":
            False,

        "HR_Independent_Source_Validation_Passed":
            passed,

        "Ready_For_Script_41C2":
            passed,

        "Ready_For_Script_41D":
            False,

        "Production_Database_Promoted":
            False,

        "Execution_Error":
            ERROR,

        "Execution_Time_Seconds":
            round(time.perf_counter() - START, 2),

        "Run_Archive":
            str(ARCHIVE),

        "Report_SHA256":
            report_hashes
    }

    summary_path = (
        ARCHIVE
        / "812_hr_independent_source_summary.json"
    )

    summary_path.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8"
    )

    if passed:

        for name in [
            *reports,
            summary_path.name
        ]:

            shutil.copy2(
                ARCHIVE / name,
                VALIDATION_DIR / f"{RUN_ID}_{name}"
            )

    return summary


# ============================================================
# 17. MAIN EXECUTION
# ============================================================

def main():

    global SOURCE
    global DEVELOPMENT
    global BEFORE
    global AFTER
    global ERROR

    print("=" * 75)
    print("HR INDEPENDENT SOURCE VALIDATION")
    print("=" * 75)
    print(f"Run ID: {RUN_ID}")
    print(f"Script version: {VERSION}")
    print(f"Previous development run: {PREVIOUS_RUN}")
    print("Database access: READ ONLY")
    print("=" * 75)

    try:

        log("[1/12] Verifying seven protected databases")

        BEFORE = database_fingerprints()

        require(
            "Database protection",
            "All database fingerprints match",
            EXPECTED_HASHES,
            BEFORE
        )

        log("[2/12] Verifying successful development evidence")

        verify_previous_evidence()

        log("[3/12] Opening read-only database connections")

        SOURCE = readonly_connection(PRODUCTION)

        DEVELOPMENT = readonly_connection(
            HR_DEVELOPMENT
        )

        for label, connection in (
            ("Production", SOURCE),
            ("HR Development", DEVELOPMENT)
        ):

            require(
                "Database integrity",
                f"{label}: integrity check",
                [("ok",)],
                [
                    tuple(row)
                    for row in connection.execute(
                        "PRAGMA integrity_check"
                    )
                ]
            )

            require(
                "Database integrity",
                f"{label}: foreign key violations",
                0,
                len(
                    connection.execute(
                        "PRAGMA foreign_key_check"
                    ).fetchall()
                )
            )

            require(
                "Enterprise continuity",
                f"{label}: source and audit tables",
                85,
                scalar(
                    connection,
                    """
                    SELECT COUNT(*)
                    FROM sqlite_master
                    WHERE type = 'table'
                      AND name NOT LIKE 'sqlite_%'
                    """
                )
            )

        require(
            "Enterprise continuity",
            "Production analytical views",
            97,
            scalar(
                SOURCE,
                """
                SELECT COUNT(*)
                FROM sqlite_master
                WHERE type = 'view'
                """
            )
        )

        require(
            "Enterprise continuity",
            "Development analytical views",
            122,
            scalar(
                DEVELOPMENT,
                """
                SELECT COUNT(*)
                FROM sqlite_master
                WHERE type = 'view'
                """
            )
        )

        log("[4/12] Validating employee and organization records")

        employees = validate_employee()

        validate_cost_center()

        validate_employment_events(
            employees
        )

        log("[5/12] Validating workforce scheduling")

        validate_shift_definition()

        validate_shift_assignment()

        roster = validate_shift_roster()

        log("[6/12] Validating clock and punch records")

        clock = validate_time_clock()

        punches = validate_time_clock_punch()

        validate_punch_reconciliation(
            clock,
            punches
        )

        del punches

        log("[7/12] Validating attendance, absence and overtime")

        attendance = validate_attendance_exception()

        validate_absence()

        overtime = validate_overtime()

        log("[8/12] Validating manufacturing and service labor")

        manufacturing = validate_manufacturing_labor()

        service_assignments = validate_service_assignment()

        service = validate_service_labor()

        log("[9/12] Reconstructing employee-day labor reconciliation")

        validate_labor_reconciliation(
            clock,
            manufacturing,
            service
        )

        log("[10/12] Reconstructing roster reconciliation")

        validate_roster_reconciliation(
            clock,
            roster
        )

        log("[11/12] Assessing relationships and complete coverage")

        validate_relationship_diagnostics(
            employees,
            clock,
            roster,
            overtime,
            attendance,
            service_assignments,
            service
        )

        validate_scope()

        require(
            "Final validation",
            "Failed controls",
            0,
            sum(
                row["Status"] == "FAIL"
                for row in CONTROLS
            )
        )

        log("[12/12] Source validation completed")

    except Exception as exc:

        ERROR = (
            f"{type(exc).__name__}: {exc}"
        )

        log(f"VALIDATION ERROR: {ERROR}")

    finally:

        if SOURCE is not None:

            SOURCE.close()
            SOURCE = None

        if DEVELOPMENT is not None:

            DEVELOPMENT.close()
            DEVELOPMENT = None

        try:

            AFTER = database_fingerprints()

            for label in DATABASES:

                before = BEFORE.get(label)
                after = AFTER.get(label)

                unchanged = (
                    before is not None
                    and before == after
                    and after == EXPECTED_HASHES[label]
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
                    "Unchanged": unchanged,
                    "Status": (
                        "PASS"
                        if unchanged
                        else "FAIL"
                    )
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
    print("HR INDEPENDENT SOURCE VALIDATION COMPLETION")
    print("=" * 75)

    excluded_fields = {
        "Database_SHA256_Before",
        "Database_SHA256_After",
        "Report_SHA256",
        "Validated_View_Names",
        "Deferred_View_Names"
    }

    for key, value in summary.items():

        if key in excluded_fields:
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
        if summary[
            "HR_Independent_Source_Validation_Passed"
        ]
        else 1
    )


if __name__ == "__main__":

    sys.exit(main())