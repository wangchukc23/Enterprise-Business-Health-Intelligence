
"""
===========================================================================
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
===========================================================================
Script       : 41A_hr_workforce_source_assessment.py
Version      : 1.1
Department   : Human Resources and Workforce Management
Stage        : Source Assessment
Mode         : Read-only
Author       : Cheki Wangchuk

Purpose:
    Assess workforce source tables, organizational relationships,
    attendance, scheduling, labor utilization, employment history,
    numerical fields, temporal coverage and governance restrictions.

Restrictions:
    - No source data modifications.
    - No production database modifications.
    - No analytical SQL view creation.
    - No relationship activation.
    - No business KPI certification.
    - No employee-level personal information in assessment reports.
===========================================================================
"""

from pathlib import Path
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from collections import Counter
from contextlib import closing
import csv
import hashlib
import json
import math
import re
import shutil
import sqlite3
import sys
import time
import traceback


# =========================================================================
# 01. PROJECT CONFIGURATION
# =========================================================================

START_TIME = time.perf_counter()

SCRIPT = "41A"
VERSION = "1.1"
RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_DIR = ROOT / "04_SQL"
DATABASE_DIR = SQL_DIR / "Database"
DEVELOPMENT_DIR = DATABASE_DIR / "Development"
VALIDATION_DIR = SQL_DIR / "Validation"
BACKUP_DIR = DATABASE_DIR / "Backups"

PROCESSED_DIR = ROOT / "03_Processed_Data"

RUN_ARCHIVE = (
    BACKUP_DIR
    / "HR_Source_Assessment_Runs"
    / RUN_ID
)

RUN_ARCHIVE.mkdir(parents=True, exist_ok=False)
VALIDATION_DIR.mkdir(parents=True, exist_ok=True)

INVENTORY_RUN_ID = "20261212_093335_808444"

INVENTORY_ARCHIVE = (
    BACKUP_DIR
    / "Inventory_Final_Certification_Runs"
    / INVENTORY_RUN_ID
)

INVENTORY_CERTIFICATION_DIR = (
    PROCESSED_DIR
    / "Inventory"
    / "Certification"
    / INVENTORY_RUN_ID
)

INVENTORY_POINTER = (
    PROCESSED_DIR
    / "Inventory"
    / "Latest_Certified_Run.json"
)

DATABASES = {
    "Production":
        DATABASE_DIR / "enterprise_business_health.db",

    "Finance Development":
        DEVELOPMENT_DIR / "enterprise_business_health_dev.db",

    "Sales Development":
        DEVELOPMENT_DIR / "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DEVELOPMENT_DIR / "enterprise_business_health_procurement_dev.db",

    "Manufacturing Development":
        DEVELOPMENT_DIR / "enterprise_business_health_manufacturing_dev.db",

    "Inventory Development":
        DEVELOPMENT_DIR / "enterprise_business_health_inventory_dev.db",
}

EXPECTED_DATABASE_HASHES = {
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
}

EXPECTED_CERTIFICATE_HASH = (
    "FE7F8AB491EDB2523BD8A35B8D0B26AFBE78F678F353D3F8B00118C398A299C8"
)

EXPECTED_SUMMARY_HASH = (
    "ECE737C18B70F77D90BE662CC5C8DA028FE31B693C541D4A638AAF0871E59A58"
)

EXPECTED_MANIFEST_HASH = (
    "12DBD53D026DAFB613190B6F08FA454FDC9B05C3228AB9F427DE2B00C74872D8"
)

EXPECTED_EXPORT_MANIFEST_HASH = (
    "EE6291E3A404F83B94172EF3F8CC57B8354B682F19C0BD8DCBED2809C80BA246"
)

EXPECTED_TABLES = 85
EXPECTED_VIEWS = 97
EXPECTED_SOURCE_ROWS = 2_270_350
EXPECTED_ANALYTICAL_ROWS = 2_584_025
EXPECTED_ANALYTICAL_CELLS = 51_672_279

EXPECTED_DEPARTMENT_VIEWS = {
    "Finance": 8,
    "Sales": 20,
    "Procurement": 20,
    "Manufacturing": 24,
    "Inventory": 25,
}


# =========================================================================
# 02. SOURCE ASSESSMENT SCOPE
# =========================================================================

CORE_TABLES = {
    "Employee": "Employee master and employment history",
    "CostCenter": "Organizational hierarchy",
    "EmployeeAbsence": "Recorded workforce absence",
    "AttendanceException": "Attendance exceptions",
    "EmployeeShiftAssignment": "Effective-dated shift assignments",
    "EmployeeShiftRoster": "Scheduled workforce allocation",
    "ShiftDefinition": "Shift configuration",
    "TimeClockEntry": "Recorded working hours",
    "TimeClockPunch": "Recorded attendance events",
    "OvertimeApproval": "Requested and approved overtime",
    "LaborTimeEntry": "Manufacturing labor allocation",
    "ServiceEngagementAssignment": "Service workforce allocation",
    "ServiceTimeEntry": "Service labor utilization",
}

SUPPORTING_TABLES = {
    "PayrollPeriod": "Payroll calendar reference",
    "PayrollRegister": "Payroll integration reference",
    "PayrollRegisterLine": "Payroll detail reference",
    "PayrollPayment": "Payroll payment reference",
    "PayrollLiabilityRemittance": "Payroll liability reference",
    "WorkCenter": "Operational work center",
    "WorkCenterCalendar": "Work center capacity calendar",
    "WorkOrder": "Manufacturing activity reference",
    "WorkOrderOperation": "Manufacturing operation reference",
    "WorkOrderOperationSchedule": "Manufacturing scheduling reference",
    "RoughCutCapacityPlan": "Capacity planning reference",
    "ServiceEngagement": "Service activity reference",
    "Warehouse": "Warehouse management reference",
    "RoutingOperation": "Manufacturing routing reference",
    "SalesCommissionAccrual": "Commission integration reference",
    "SalesCommissionAdjustment": "Commission adjustment reference",
    "SalesCommissionPayment": "Commission payment reference",
    "SalesCommissionPaymentLine": "Commission payment detail reference",
    "SalesCommissionRate": "Commission rate reference",
}

# Explicit field names, not broad numeric inference from all TEXT columns.
NUMERIC_FIELDS = {
    "BaseHourlyRate",
    "BaseAnnualSalary",
    "StandardHoursPerWeek",
    "MaxApprovalAmount",
    "HoursAbsent",
    "MinutesVariance",
    "ScheduledHours",
    "StandardBreakMinutes",
    "RequestedHours",
    "ApprovedHours",
    "RegularHours",
    "OvertimeHours",
    "BreakMinutes",
    "HourlyRateUsed",
    "ExtendedLaborCost",
    "AssignedHours",
    "BillableHours",
    "NonBillableHours",
    "CostRateUsed",
    "ExtendedCost",
    "SequenceNumber",
}

MONETARY_FIELDS = {
    "BaseHourlyRate",
    "BaseAnnualSalary",
    "MaxApprovalAmount",
    "HourlyRateUsed",
    "ExtendedLaborCost",
    "CostRateUsed",
    "ExtendedCost",
}

CATEGORY_FIELDS = {
    "EmploymentStatus",
    "JobFamily",
    "JobLevel",
    "PayClass",
    "IsActive",
    "OvertimeEligible",
    "IsPaid",
    "IsPrimary",
    "IsOvernight",
    "RosterStatus",
    "ClockStatus",
    "Status",
    "ExceptionType",
    "Severity",
    "ShiftType",
    "PunchType",
    "PunchSource",
    "LaborType",
    "BillingStatus",
}

# Sensitive values will not be exported.
SENSITIVE_FIELDS = {
    "EmployeeName",
    "EmployeeNumber",
    "Email",
    "Address",
    "City",
    "State",
    "WorkLocation",
    "JobTitle",
    "TerminationReason",
    "AbsenceType",
    "ReasonCode",
    "AuthorizationLevel",
    "BaseHourlyRate",
    "BaseAnnualSalary",
    "MaxApprovalAmount",
    "HourlyRateUsed",
    "ExtendedLaborCost",
    "CostRateUsed",
    "ExtendedCost",
}

CANDIDATE_GRAINS = {
    "Employee": [
        ("EmployeeNumber",),
    ],
    "EmployeeShiftAssignment": [
        ("EmployeeID", "ShiftDefinitionID", "EffectiveStartDate"),
        ("EmployeeID", "EffectiveStartDate"),
    ],
    "EmployeeShiftRoster": [
        ("EmployeeID", "RosterDate"),
        ("EmployeeID", "RosterDate", "ShiftDefinitionID"),
    ],
    "TimeClockEntry": [
        ("EmployeeID", "WorkDate"),
        ("EmployeeID", "WorkDate", "ShiftDefinitionID"),
    ],
    "TimeClockPunch": [
        ("EmployeeID", "PunchTimestamp"),
        ("TimeClockEntryID", "SequenceNumber"),
    ],
    "EmployeeAbsence": [
        ("EmployeeID", "AbsenceDate"),
        ("EmployeeID", "AbsenceDate", "AbsenceType"),
    ],
    "AttendanceException": [
        ("EmployeeID", "WorkDate", "ExceptionType"),
    ],
    "OvertimeApproval": [
        ("EmployeeID", "WorkDate"),
        ("EmployeeID", "WorkDate", "WorkOrderOperationID"),
    ],
    "LaborTimeEntry": [
        ("EmployeeID", "WorkDate", "WorkOrderOperationID"),
    ],
    "ServiceEngagementAssignment": [
        ("ServiceEngagementID", "EmployeeID", "AssignedRole"),
    ],
    "ServiceTimeEntry": [
        ("ServiceEngagementID", "EmployeeID", "WorkDate"),
    ],
}


# =========================================================================
# 03. REPORT CONFIGURATION
# =========================================================================

REPORTS = {
    "evidence": [],
    "inventory": [],
    "candidates": [],
    "columns": [],
    "keys": [],
    "relationships": [],
    "dates": [],
    "numeric": [],
    "categories": [],
    "hierarchy": [],
    "temporal": [],
    "opportunities": [],
    "governance": [],
    "continuity": [],
    "controls": [],
}

REPORT_FILES = {
    "evidence":
        "766_hr_source_evidence.csv",
    "inventory":
        "767_hr_source_table_inventory.csv",
    "candidates":
        "768_hr_source_candidates.csv",
    "columns":
        "769_hr_column_profiles.csv",
    "keys":
        "770_hr_key_assessment.csv",
    "relationships":
        "771_hr_relationship_candidates.csv",
    "dates":
        "772_hr_date_coverage.csv",
    "numeric":
        "773_hr_numeric_profiles.csv",
    "categories":
        "774_hr_category_profiles.csv",
    "hierarchy":
        "775_hr_hierarchy_diagnostics.csv",
    "temporal":
        "776_hr_temporal_diagnostics.csv",
    "opportunities":
        "777_hr_analytical_opportunities.csv",
    "governance":
        "778_hr_governance_register.csv",
    "continuity":
        "779_hr_enterprise_continuity.csv",
    "controls":
        "780_hr_source_assessment_controls.csv",
}

SQL_FILE = "781_hr_source_sql_definitions.sql"
SUMMARY_FILE = "782_hr_source_assessment_summary.json"

BEFORE_HASHES = {}
AFTER_HASHES = {}
SCHEMA_DEFINITIONS = []

EXECUTION_ERROR = None
ASSESSMENT_FINISHED = False
POINTER_VERIFIED = False

TOTAL_SOURCE_ROWS = 0
TOTAL_ANALYTICAL_ROWS = 0
TOTAL_ANALYTICAL_CELLS = 0
TABLE_COUNT = 0
VIEW_COUNT = 0

CONNECTION = None


# =========================================================================
# 04. GENERAL UTILITIES
# =========================================================================

def progress(message):
    print(
        f"[{datetime.now():%H:%M:%S}] {message}",
        flush=True,
    )


def quote(identifier):
    return '"' + str(identifier).replace('"', '""') + '"'


def sha256_file(path):
    digest = hashlib.sha256()

    with Path(path).open("rb") as file:
        for block in iter(lambda: file.read(8 * 1024 * 1024), b""):
            digest.update(block)

    return digest.hexdigest().upper()


def read_json(path):
    with Path(path).open("r", encoding="utf-8-sig") as file:
        return json.load(file)


def write_json(path, content):
    with Path(path).open("w", encoding="utf-8") as file:
        json.dump(
            content,
            file,
            indent=2,
            ensure_ascii=False,
            default=str,
        )


def write_csv(path, rows):
    if not rows:
        with Path(path).open(
            "w",
            encoding="utf-8-sig",
            newline="",
        ) as file:
            file.write("No_Records\n")
        return

    fields = list(dict.fromkeys(
        key
        for row in rows
        for key in row
    ))

    with Path(path).open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields,
            extrasaction="raise",
        )

        writer.writeheader()
        writer.writerows(rows)


def control(category, description, expected, actual, critical=True):
    passed = expected == actual

    REPORTS["controls"].append({
        "Control_ID": len(REPORTS["controls"]) + 1,
        "Category": category,
        "Description": description,
        "Expected": expected,
        "Actual": actual,
        "Critical": critical,
        "Status": "PASS" if passed else "FAIL",
    })

    return passed


def require(category, description, expected, actual):
    if not control(category, description, expected, actual):
        raise RuntimeError(
            f"{description}: expected {expected!r}, "
            f"received {actual!r}"
        )


def scalar(connection, sql, parameters=()):
    return connection.execute(sql, parameters).fetchone()[0]


def is_blank(value):
    return isinstance(value, str) and not value.strip()


def is_missing(value):
    return value is None or is_blank(value)


def column_info(connection, table):
    return connection.execute(
        f"PRAGMA table_xinfo({quote(table)})"
    ).fetchall()


def column_names(connection, table):
    return [
        row[1]
        for row in column_info(connection, table)
        if row[6] != 1
    ]


def open_readonly(path):
    connection = sqlite3.connect(
        Path(path).resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=60,
    )

    connection.execute("PRAGMA query_only = ON")

    if scalar(connection, "PRAGMA query_only") != 1:
        connection.close()
        raise RuntimeError("Read-only protection could not be enabled.")

    return connection


def find_evidence(filename):
    candidates = [
        INVENTORY_ARCHIVE / filename,
        INVENTORY_CERTIFICATION_DIR / filename,
        VALIDATION_DIR / f"{INVENTORY_RUN_ID}_{filename}",
        VALIDATION_DIR / filename,
    ]

    for path in candidates:
        if path.is_file():
            return path

    raise FileNotFoundError(
        f"Historical evidence not found: {filename}"
    )


def verify_evidence(filename, expected_hash, expected_size=None):
    path = find_evidence(filename)
    actual_hash = sha256_file(path)
    actual_size = path.stat().st_size

    require(
        "Historical evidence",
        f"{filename}: SHA-256",
        expected_hash.upper(),
        actual_hash,
    )

    if expected_size is not None:
        require(
            "Historical evidence",
            f"{filename}: file size",
            expected_size,
            actual_size,
        )

    REPORTS["evidence"].append({
        "File": filename,
        "Path": str(path),
        "Expected_SHA256": expected_hash,
        "Actual_SHA256": actual_hash,
        "Size_Bytes": actual_size,
        "Status": "PASS",
    })

    return path


# =========================================================================
# 05. DATABASE FINGERPRINT GATE
# =========================================================================

def capture_database_hashes():
    hashes = {}

    for name, path in DATABASES.items():
        if not path.is_file():
            raise FileNotFoundError(path)

        hashes[name] = sha256_file(path)

    return hashes


def check_database_sidecars():
    for name, path in DATABASES.items():
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = Path(str(path) + suffix)

            require(
                "Database protection",
                f"{name}: absence of {suffix}",
                False,
                sidecar.exists(),
            )


# =========================================================================
# 06. INVENTORY CERTIFICATION CONTINUITY
# =========================================================================

def verify_inventory_certification():
    global POINTER_VERIFIED

    progress("Verifying final inventory certification evidence...")

    manifest_path = verify_evidence(
        "765_inventory_final_certification_manifest.json",
        EXPECTED_MANIFEST_HASH,
    )

    manifest = read_json(manifest_path)

    require(
        "Historical evidence",
        "Inventory manifest run ID",
        INVENTORY_RUN_ID,
        manifest["Run_ID"],
    )

    require(
        "Historical evidence",
        "Inventory manifest file count",
        13,
        manifest["File_Count"],
    )

    entries = manifest["Files"]

    require(
        "Historical evidence",
        "Inventory manifest actual entries",
        13,
        len(entries),
    )

    require(
        "Historical evidence",
        "Inventory manifest unique filenames",
        13,
        len({entry["File"] for entry in entries}),
    )

    verified = {}

    for entry in entries:
        filename = entry["File"]

        if Path(filename).name != filename:
            raise RuntimeError("Invalid manifest filename.")

        verified[filename] = verify_evidence(
            filename,
            entry["SHA256"],
            entry["Size_Bytes"],
        )

    certificate_path = verified[
        "763_inventory_final_technical_certificate.json"
    ]

    summary_path = verified[
        "764_inventory_final_certification_summary.json"
    ]

    require(
        "Historical evidence",
        "Pinned inventory certificate fingerprint",
        EXPECTED_CERTIFICATE_HASH,
        sha256_file(certificate_path),
    )

    require(
        "Historical evidence",
        "Pinned inventory summary fingerprint",
        EXPECTED_SUMMARY_HASH,
        sha256_file(summary_path),
    )

    certificate = read_json(certificate_path)
    summary = read_json(summary_path)

    expected_summary = {
        "Run_ID": INVENTORY_RUN_ID,
        "Controls_Assessed": 6051,
        "Controls_Passed": 6051,
        "Controls_Failed": 0,
        "Datasets_Certified": 25,
        "Analytical_Rows_Certified": 689847,
        "Analytical_Columns_Certified": 348,
        "Analytical_Cells_Compared": 10489746,
        "Analytical_Cell_Differences": 0,
        "Enterprise_Analytical_Views": EXPECTED_VIEWS,
        "Enterprise_Analytical_Rows": EXPECTED_ANALYTICAL_ROWS,
        "Enterprise_Analytical_Cells": EXPECTED_ANALYTICAL_CELLS,
        "All_Databases_Unchanged": True,
        "Final_Inventory_Technical_Certification_Completed": True,
        "Business_KPIs_Certified": 0,
        "Business_Approval_Completed": False,
        "Source_Data_Modifications": 0,
        "Execution_Error": None,
    }

    for field, expected in expected_summary.items():
        require(
            "Inventory continuity",
            field,
            expected,
            summary.get(field),
        )

    require(
        "Inventory continuity",
        "Technical certificate status",
        "TECHNICALLY_CERTIFIED",
        certificate.get("Certification_Status"),
    )

    require(
        "Inventory continuity",
        "Certified production fingerprint",
        EXPECTED_DATABASE_HASHES["Production"],
        certificate.get("Production_Database_SHA256"),
    )

    for field in (
        "Currency_Confirmed",
        "Actual_Stock_On_Hand_Confirmed",
        "Complete_Inventory_Ledger_Confirmed",
        "Inventory_Valuation_Approved",
        "Inventory_Turnover_Certified",
        "Inventory_Ageing_Certified",
        "Actual_Stockout_Certified",
        "Business_Approval_Completed",
    ):
        require(
            "Inventory governance",
            field,
            False,
            certificate.get(field),
        )

    for filename, expected_hash in summary["Report_SHA256"].items():
        require(
            "Historical evidence",
            f"Summary fingerprint: {filename}",
            expected_hash,
            sha256_file(verified[filename]),
        )

    # Verify the publication pointer on the local computer.
    require(
        "Inventory publication",
        "Latest certified run pointer exists",
        True,
        INVENTORY_POINTER.is_file(),
    )

    pointer = read_json(INVENTORY_POINTER)

    pointer_expectations = {
        "Department":
            "Inventory and Warehouse Management",

        "Certification_Status":
            "TECHNICALLY_CERTIFIED",

        "Certification_Run_ID":
            INVENTORY_RUN_ID,

        "Export_Run_ID":
            "20261212_091957_887353",

        "Certificate_SHA256":
            EXPECTED_CERTIFICATE_HASH,

        "Certification_Summary_SHA256":
            EXPECTED_SUMMARY_HASH,

        "Certification_Manifest_SHA256":
            EXPECTED_MANIFEST_HASH,

        "Export_Manifest_SHA256":
            EXPECTED_EXPORT_MANIFEST_HASH,

        "Production_Database_SHA256":
            EXPECTED_DATABASE_HASHES["Production"],

        "Business_KPIs_Certified":
            0,

        "Business_Approval_Completed":
            False,

        "Ready_For_Enterprise_Integration":
            True,
    }

    for field, expected in pointer_expectations.items():

        actual = pointer.get(field)

        require(
            "Inventory publication",
            f"Pointer field type: {field}",
            type(expected).__name__,
            type(actual).__name__,
        )

        require(
            "Inventory publication",
            f"Pointer field: {field}",
            expected,
            actual,
        )

    pointer_files = {
        "Certificate_File":
            EXPECTED_CERTIFICATE_HASH,

        "Certification_Summary_File":
            EXPECTED_SUMMARY_HASH,

        "Certification_Manifest_File":
            EXPECTED_MANIFEST_HASH,
    }

    for field, expected_hash in pointer_files.items():

        require(
            "Inventory publication",
            f"Pointer file field exists: {field}",
            True,
            bool(pointer.get(field)),
        )

        pointed_file = Path(pointer[field])

        require(
            "Inventory publication",
            f"Pointed file exists: {field}",
            True,
            pointed_file.is_file(),
        )

        require(
            "Inventory publication",
            f"Pointed file fingerprint: {field}",
            expected_hash,
            sha256_file(pointed_file),
        )

    POINTER_VERIFIED = True

    REPORTS["evidence"].append({
        "File": INVENTORY_POINTER.name,
        "Path": str(INVENTORY_POINTER),
        "Actual_SHA256": sha256_file(INVENTORY_POINTER),
        "Size_Bytes": INVENTORY_POINTER.stat().st_size,
        "Status": "PASS",
    })


# =========================================================================
# 07. ENTERPRISE DATABASE INVENTORY
# =========================================================================

def assess_enterprise_inventory(connection):
    global TABLE_COUNT
    global VIEW_COUNT
    global TOTAL_SOURCE_ROWS
    global TOTAL_ANALYTICAL_ROWS
    global TOTAL_ANALYTICAL_CELLS

    progress("Assessing enterprise schema and analytical continuity...")

    integrity = connection.execute(
        "PRAGMA integrity_check"
    ).fetchall()

    require(
        "Database integrity",
        "Production integrity check",
        [("ok",)],
        integrity,
    )

    objects = connection.execute("""
        SELECT type, name, sql
        FROM sqlite_master
        WHERE name NOT LIKE 'sqlite_%'
        ORDER BY type, name
    """).fetchall()

    tables = []
    views = []

    for object_type, name, sql in objects:

        if sql:
            SCHEMA_DEFINITIONS.append(
                f"-- {object_type.upper()}: {name}\n"
                + sql.rstrip(";")
                + ";\n"
            )

        if object_type not in ("table", "view"):
            continue

        rows = scalar(
            connection,
            f"SELECT COUNT(*) FROM {quote(name)}",
        )

        columns = len(column_names(connection, name))

        if object_type == "table":
            tables.append(name)
            TOTAL_SOURCE_ROWS += rows

            REPORTS["inventory"].append({
                "Table": name,
                "Rows": rows,
                "Columns": columns,
                "Cells": rows * columns,
                "Audit_Table": name.lower().startswith("audit_"),
            })

        else:
            views.append(name)
            TOTAL_ANALYTICAL_ROWS += rows
            TOTAL_ANALYTICAL_CELLS += rows * columns

        REPORTS["continuity"].append({
            "Object": name,
            "Object_Type": object_type,
            "Rows": rows,
            "Columns": columns,
            "Cells": rows * columns,
            "Readable": True,
            "Status": "PASS",
        })

        control(
            "Enterprise continuity",
            f"{name}: readable schema",
            True,
            columns > 0,
        )

    TABLE_COUNT = len(tables)
    VIEW_COUNT = len(views)

    require(
        "Enterprise continuity",
        "Source and audit table count",
        EXPECTED_TABLES,
        TABLE_COUNT,
    )

    require(
        "Enterprise continuity",
        "Enterprise analytical view count",
        EXPECTED_VIEWS,
        VIEW_COUNT,
    )

    require(
        "Enterprise continuity",
        "Source and audit rows",
        EXPECTED_SOURCE_ROWS,
        TOTAL_SOURCE_ROWS,
    )

    require(
        "Enterprise continuity",
        "Enterprise analytical rows",
        EXPECTED_ANALYTICAL_ROWS,
        TOTAL_ANALYTICAL_ROWS,
    )

    require(
        "Enterprise continuity",
        "Enterprise analytical cells",
        EXPECTED_ANALYTICAL_CELLS,
        TOTAL_ANALYTICAL_CELLS,
    )

    require(
        "Enterprise continuity",
        "Inventory view count",
        25,
        sum(name.startswith("vw_inv_") for name in views),
    )

    require(
        "Enterprise continuity",
        "Procurement view count",
        20,
        sum(name.startswith("vw_prc_") for name in views),
    )

    require(
        "Development boundary",
        "Existing HR analytical views",
        0,
        sum(name.startswith("vw_hr_") for name in views),
    )

    foreign_key_violations = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    REPORTS["continuity"].append({
        "Object": "Declared foreign key diagnostics",
        "Object_Type": "Diagnostic",
        "Rows": len(foreign_key_violations),
        "Readable": True,
        "Status": "ASSESSED",
    })

    return tables, views


# =========================================================================
# 08. HR SOURCE DISCOVERY
# =========================================================================

def discover_hr_sources(connection, tables):
    progress("Identifying workforce source tables...")

    selected = {}

    for table in tables:

        if table.lower().startswith("audit_"):
            continue

        columns = column_names(connection, table)

        employee_fields = [
            column
            for column in columns
            if column.lower().endswith("employeeid")
            or column in ("EmployeeID", "ManagerID")
        ]

        if table in CORE_TABLES:
            role = "CORE"
            purpose = CORE_TABLES[table]

        elif table in SUPPORTING_TABLES:
            role = "SUPPORTING"
            purpose = SUPPORTING_TABLES[table]

        elif employee_fields:
            role = "CROSS_DEPARTMENT"
            purpose = "Recorded employee involvement in operations"

        else:
            continue

        selected[table] = role

        rows = scalar(
            connection,
            f"SELECT COUNT(*) FROM {quote(table)}",
        )

        REPORTS["candidates"].append({
            "Table": table,
            "Assessment_Role": role,
            "Purpose": purpose,
            "Rows": rows,
            "Columns": len(columns),
            "Employee_Reference_Fields": "|".join(employee_fields),
            "Source_Approved": False,
            "Business_KPI_Approved": False,
        })

    for table in CORE_TABLES:
        require(
            "Source discovery",
            f"Core source exists: {table}",
            True,
            table in selected,
        )

    return selected


# =========================================================================
# 09. COLUMN PROFILING
# =========================================================================

def assess_columns(connection, selected):
    progress("Profiling workforce source columns...")

    for table, role in selected.items():

        table_rows = scalar(
            connection,
            f"SELECT COUNT(*) FROM {quote(table)}",
        )

        for metadata in column_info(connection, table):

            cid, column, declared_type, not_null, default, pk, hidden = (
                metadata
            )

            if hidden == 1:
                continue

            qcolumn = quote(column)
            qtable = quote(table)

            result = connection.execute(f"""
                SELECT
                    COUNT(*),
                    COUNT({qcolumn}),
                    COUNT(DISTINCT {qcolumn}),
                    COALESCE(SUM(
                        CASE
                            WHEN typeof({qcolumn}) = 'text'
                             AND TRIM({qcolumn}) = ''
                            THEN 1 ELSE 0
                        END
                    ), 0)
                FROM {qtable}
            """).fetchone()

            rows, nonnull, distinct, blank = result
            nulls = rows - nonnull

            storage_types = connection.execute(f"""
                SELECT typeof({qcolumn}), COUNT(*)
                FROM {qtable}
                GROUP BY typeof({qcolumn})
                ORDER BY typeof({qcolumn})
            """).fetchall()

            sensitive = (
                column in SENSITIVE_FIELDS
                or column.lower().endswith("employeeid")
                or column == "ManagerID"
                or bool(re.search(
                    r"salary|wage|email|address|phone|birth|"
                    r"tax|bank|password|ssn|socialsecurity|"
                    r"costrate|hourlyrate|compensation",
                    column,
                    flags=re.I,
                ))
            )

            REPORTS["columns"].append({
                "Table": table,
                "Role": role,
                "Column": column,
                "Declared_Type": declared_type,
                "Not_Null_Constraint": bool(not_null),
                "Primary_Key_Position": pk,
                "Rows": rows,
                "Non_Null_Values": nonnull,
                "Null_Values": nulls,
                "Blank_Values": blank,
                "Distinct_Non_Null_Values": distinct,
                "Missing_Percentage": (
                    round((nulls + blank) / rows * 100, 6)
                    if rows else None
                ),
                "Storage_Types": "|".join(
                    f"{kind}:{count}"
                    for kind, count in storage_types
                ),
                "Sensitive_Or_Restricted": sensitive,
                "Individual_Values_Exported": False,
            })

            control(
                "Column profiling",
                f"{table}.{column}: row coverage",
                table_rows,
                rows,
            )

            control(
                "Column profiling",
                f"{table}.{column}: null reconciliation",
                rows,
                nonnull + nulls,
            )

            control(
                "Column profiling",
                f"{table}.{column}: storage type reconciliation",
                rows,
                sum(count for _, count in storage_types),
            )


# =========================================================================
# 10. PRIMARY KEYS AND CANDIDATE GRAINS
# =========================================================================

def assess_key(connection, table, columns, key_type):

    qtable = quote(table)
    key_expression = ", ".join(quote(c) for c in columns)

    missing_condition = " OR ".join(
        f"({quote(c)} IS NULL OR "
        f"TRIM(CAST({quote(c)} AS TEXT)) = '')"
        for c in columns
    )

    total_rows = scalar(
        connection,
        f"SELECT COUNT(*) FROM {qtable}",
    )

    missing_rows = scalar(
        connection,
        f"SELECT COUNT(*) FROM {qtable} "
        f"WHERE {missing_condition}",
    )

    eligible_rows = total_rows - missing_rows

    distinct_keys = scalar(connection, f"""
        SELECT COUNT(*)
        FROM (
            SELECT {key_expression}
            FROM {qtable}
            WHERE NOT ({missing_condition})
            GROUP BY {key_expression}
        )
    """)

    duplicate_excess = eligible_rows - distinct_keys

    duplicate_groups = scalar(connection, f"""
        SELECT COUNT(*)
        FROM (
            SELECT {key_expression}
            FROM {qtable}
            WHERE NOT ({missing_condition})
            GROUP BY {key_expression}
            HAVING COUNT(*) > 1
        )
    """)

    unique = (
        missing_rows == 0
        and duplicate_excess == 0
        and total_rows > 0
    )

    REPORTS["keys"].append({
        "Table": table,
        "Key_Type": key_type,
        "Columns": "|".join(columns),
        "Rows": total_rows,
        "Missing_Key_Rows": missing_rows,
        "Eligible_Rows": eligible_rows,
        "Distinct_Keys": distinct_keys,
        "Duplicate_Excess_Rows": duplicate_excess,
        "Duplicate_Groups": duplicate_groups,
        "Technically_Unique": unique,
        "Approved_Analytical_Grain": False,
    })

    control(
        "Key assessment",
        f"{table}: {'|'.join(columns)} reconciliation",
        total_rows,
        missing_rows + distinct_keys + duplicate_excess,
    )

    if key_type == "DECLARED_PRIMARY_KEY":
        control(
            "Primary key integrity",
            f"{table}: missing primary keys",
            0,
            missing_rows,
        )

        control(
            "Primary key integrity",
            f"{table}: duplicate primary keys",
            0,
            duplicate_excess,
        )


def assess_keys(connection, selected):
    progress("Assessing declared keys and candidate workforce grains...")

    for table in selected:

        metadata = column_info(connection, table)

        primary_keys = tuple(
            row[1]
            for row in sorted(
                [row for row in metadata if row[5] > 0],
                key=lambda row: row[5],
            )
        )

        if primary_keys:
            assess_key(
                connection,
                table,
                primary_keys,
                "DECLARED_PRIMARY_KEY",
            )

        available = set(column_names(connection, table))

        for columns in CANDIDATE_GRAINS.get(table, []):

            if set(columns).issubset(available):
                assess_key(
                    connection,
                    table,
                    columns,
                    "CANDIDATE_BUSINESS_GRAIN",
                )


# =========================================================================
# 11. RELATIONSHIP CANDIDATES
# =========================================================================

def assess_relationship(
    connection,
    source_table,
    source_column,
    target_table,
    target_column,
    basis,
):
    source = quote(source_table)
    target = quote(target_table)
    source_key = quote(source_column)
    target_key = quote(target_column)

    result = connection.execute(f"""
        WITH target_counts AS (
            SELECT
                {target_key} AS MatchKey,
                COUNT(*) AS MatchCount
            FROM {target}
            WHERE {target_key} IS NOT NULL
              AND TRIM(CAST({target_key} AS TEXT)) <> ''
            GROUP BY {target_key}
        )
        SELECT
            COUNT(*),
            COALESCE(SUM(
                CASE
                    WHEN s.{source_key} IS NULL
                      OR TRIM(CAST(s.{source_key} AS TEXT)) = ''
                    THEN 1 ELSE 0
                END
            ), 0),
            COALESCE(SUM(
                CASE
                    WHEN s.{source_key} IS NOT NULL
                     AND TRIM(CAST(s.{source_key} AS TEXT)) <> ''
                     AND t.MatchCount = 1
                    THEN 1 ELSE 0
                END
            ), 0),
            COALESCE(SUM(
                CASE
                    WHEN s.{source_key} IS NOT NULL
                     AND TRIM(CAST(s.{source_key} AS TEXT)) <> ''
                     AND t.MatchCount IS NULL
                    THEN 1 ELSE 0
                END
            ), 0),
            COALESCE(SUM(
                CASE
                    WHEN s.{source_key} IS NOT NULL
                     AND TRIM(CAST(s.{source_key} AS TEXT)) <> ''
                     AND t.MatchCount > 1
                    THEN 1 ELSE 0
                END
            ), 0)
        FROM {source} AS s
        LEFT JOIN target_counts AS t
            ON s.{source_key} = t.MatchKey
    """).fetchone()

    rows, missing, matched, unmatched, ambiguous = result
    eligible = rows - missing

    REPORTS["relationships"].append({
        "Source_Table": source_table,
        "Source_Column": source_column,
        "Target_Table": target_table,
        "Target_Column": target_column,
        "Discovery_Basis": basis,
        "Source_Rows": rows,
        "Missing_References": missing,
        "Eligible_References": eligible,
        "Unique_Matches": matched,
        "Unmatched_References": unmatched,
        "Ambiguous_References": ambiguous,
        "Match_Percentage": (
            round(matched / eligible * 100, 6)
            if eligible else None
        ),
        "Full_Eligible_Coverage": (
            eligible > 0
            and unmatched == 0
            and ambiguous == 0
        ),
        "Relationship_Approved": False,
    })

    control(
        "Relationship assessment",
        f"{source_table}.{source_column} -> "
        f"{target_table}.{target_column}: reconciliation",
        rows,
        missing + matched + unmatched + ambiguous,
    )


def assess_relationships(connection, tables, selected):
    progress("Assessing workforce relationship candidates...")

    primary_key_targets = {}

    for table in tables:

        metadata = column_info(connection, table)
        primary = [row[1] for row in metadata if row[5] > 0]

        if len(primary) == 1:
            primary_key_targets.setdefault(
                primary[0],
                [],
            ).append(table)

    seen = set()

    def add(source, column, target, target_column, basis):

        signature = (source, column, target, target_column)

        if signature in seen:
            return

        if target not in tables:
            return

        if target_column not in column_names(connection, target):
            return

        seen.add(signature)

        assess_relationship(
            connection,
            source,
            column,
            target,
            target_column,
            basis,
        )

    for table in selected:

        foreign_keys = connection.execute(
            f"PRAGMA foreign_key_list({quote(table)})"
        ).fetchall()

        fk_counts = Counter(row[0] for row in foreign_keys)

        for fk in foreign_keys:

            fk_id, sequence, target, source_col, target_col = fk[:5]

            # Composite foreign keys require separate assessment.
            if fk_counts[fk_id] != 1:
                continue

            if target_col is None:
                target_primary = [
                    row[1]
                    for row in column_info(connection, target)
                    if row[5] > 0
                ]

                if len(target_primary) != 1:
                    continue

                target_col = target_primary[0]

            add(
                table,
                source_col,
                target,
                target_col,
                "DECLARED_FOREIGN_KEY",
            )

        for column in column_names(connection, table):

            if (
                column.lower().endswith("employeeid")
                or column == "ManagerID"
            ):
                if not (
                    table == "Employee"
                    and column == "EmployeeID"
                ):
                    add(
                        table,
                        column,
                        "Employee",
                        "EmployeeID",
                        "EMPLOYEE_REFERENCE_CANDIDATE",
                    )

            if table == "CostCenter" and column == "ParentCostCenterID":
                add(
                    table,
                    column,
                    "CostCenter",
                    "CostCenterID",
                    "ORGANIZATIONAL_HIERARCHY",
                )

            for target in primary_key_targets.get(column, []):

                if target == table:
                    continue

                add(
                    table,
                    column,
                    target,
                    column,
                    "MATCHING_PRIMARY_KEY_NAME",
                )


# =========================================================================
# 12. DATE AND TIMESTAMP COVERAGE
# =========================================================================

def parse_temporal(value, timestamp=False):

    if is_missing(value):
        return None

    text = str(value).strip()

    try:
        if timestamp:
            return datetime.fromisoformat(
                text.replace("Z", "+00:00")
            ).date()

        return date.fromisoformat(text)

    except (ValueError, TypeError, OverflowError):
        return None


def assess_dates(connection, selected):
    progress("Assessing temporal source coverage...")

    for table, role in selected.items():

        if role == "CROSS_DEPARTMENT":
            continue

        for column in column_names(connection, table):

            timestamp = column.lower().endswith("timestamp")

            date_field = (
                column.lower().endswith("date")
                or timestamp
            )

            if not date_field:
                continue

            total = missing = valid = invalid = 0
            earliest = latest = None

            query = (
                f"SELECT {quote(column)} "
                f"FROM {quote(table)}"
            )

            for (value,) in connection.execute(query):

                total += 1

                if is_missing(value):
                    missing += 1
                    continue

                parsed = parse_temporal(value, timestamp)

                if parsed is None:
                    invalid += 1
                    continue

                valid += 1

                if earliest is None or parsed < earliest:
                    earliest = parsed

                if latest is None or parsed > latest:
                    latest = parsed

            REPORTS["dates"].append({
                "Table": table,
                "Column": column,
                "Temporal_Type": (
                    "TIMESTAMP" if timestamp else "DATE"
                ),
                "Rows": total,
                "Missing": missing,
                "Valid_ISO_Values": valid,
                "Invalid_Or_Nonstandard": invalid,
                "Earliest_Date": earliest,
                "Latest_Date": latest,
                "Date_Semantics_Approved": False,
            })

            control(
                "Temporal assessment",
                f"{table}.{column}: coverage reconciliation",
                total,
                missing + valid + invalid,
            )


# =========================================================================
# 13. NUMERICAL AND MONETARY SOURCE PROFILING
# =========================================================================

def assess_numeric_fields(connection, selected):
    progress("Assessing numeric and monetary source fields...")

    for table, role in selected.items():

        if role != "CORE":
            continue

        for column in column_names(connection, table):

            if column not in NUMERIC_FIELDS:
                continue

            total = nulls = blanks = invalid = valid = 0
            negative = zeros = fractional = 0
            minimum = maximum = None
            scale_counts = Counter()

            monetary = column in MONETARY_FIELDS

            query = (
                f"SELECT {quote(column)} "
                f"FROM {quote(table)}"
            )

            for (value,) in connection.execute(query):

                total += 1

                if value is None:
                    nulls += 1
                    continue

                if is_blank(value):
                    blanks += 1
                    continue

                try:
                    number = Decimal(str(value).strip())

                    if not number.is_finite():
                        raise InvalidOperation

                except (
                    InvalidOperation,
                    ValueError,
                    TypeError,
                ):
                    invalid += 1
                    continue

                valid += 1

                if number < 0:
                    negative += 1

                if number == 0:
                    zeros += 1

                if number != number.to_integral_value():
                    fractional += 1

                scale = max(0, -number.as_tuple().exponent)
                scale_counts[scale] += 1

                if minimum is None or number < minimum:
                    minimum = number

                if maximum is None or number > maximum:
                    maximum = number

            REPORTS["numeric"].append({
                "Table": table,
                "Column": column,
                "Monetary_Field": monetary,
                "Rows": total,
                "Null_Values": nulls,
                "Blank_Values": blanks,
                "Valid_Numeric_Values": valid,
                "Invalid_Numeric_Values": invalid,
                "Negative_Values": negative,
                "Zero_Values": zeros,
                "Fractional_Values": fractional,
                "Minimum": (
                    "RESTRICTED" if monetary else minimum
                ),
                "Maximum": (
                    "RESTRICTED" if monetary else maximum
                ),
                "Decimal_Scale_Distribution": "|".join(
                    f"{scale}:{count}"
                    for scale, count in sorted(scale_counts.items())
                ),
                "Currency_Confirmed": False,
                "Numerical_Precision_Certified": False,
            })

            control(
                "Numerical profiling",
                f"{table}.{column}: numeric coverage",
                total,
                nulls + blanks + valid + invalid,
            )


# =========================================================================
# 14. CATEGORY PROFILES WITH PRIVACY SUPPRESSION
# =========================================================================

def assess_categories(connection, selected):
    progress("Assessing workforce category distributions...")

    for table, role in selected.items():

        if role != "CORE":
            continue

        for column in column_names(connection, table):

            if column not in CATEGORY_FIELDS:
                continue

            if column in SENSITIVE_FIELDS:
                continue

            records = connection.execute(f"""
                SELECT {quote(column)}, COUNT(*)
                FROM {quote(table)}
                GROUP BY {quote(column)}
            """).fetchall()

            total = sum(count for _, count in records)
            suppressed_rows = 0
            suppressed_categories = 0
            exported_rows = 0

            for value, count in records:

                # Small categories are pooled.
                if count < 5:
                    suppressed_rows += count
                    suppressed_categories += 1
                    continue

                label = (
                    "[NULL]" if value is None
                    else "[BLANK]" if is_blank(value)
                    else str(value)
                )

                REPORTS["categories"].append({
                    "Table": table,
                    "Column": column,
                    "Category": label,
                    "Rows": count,
                    "Percentage": (
                        round(count / total * 100, 6)
                        if total else None
                    ),
                    "Suppressed": False,
                    "Business_Interpretation_Approved": False,
                })

                exported_rows += count

            if suppressed_categories:

                REPORTS["categories"].append({
                    "Table": table,
                    "Column": column,
                    "Category": "[POOLED_SMALL_CATEGORIES]",
                    "Rows": suppressed_rows,
                    "Percentage": (
                        round(suppressed_rows / total * 100, 6)
                        if total else None
                    ),
                    "Suppressed": True,
                    "Business_Interpretation_Approved": False,
                })

            control(
                "Category profiling",
                f"{table}.{column}: category reconciliation",
                total,
                exported_rows + suppressed_rows,
            )


# =========================================================================
# 15. ORGANIZATIONAL HIERARCHY DIAGNOSTICS
# =========================================================================

def hierarchy_diagnostics(
    connection,
    table,
    identifier,
    parent_column,
):
    records = connection.execute(f"""
        SELECT
            {quote(identifier)},
            {quote(parent_column)}
        FROM {quote(table)}
    """).fetchall()

    mapping = dict(records)

    roots = missing_parents = self_links = 0
    cycle_affected = valid_root_paths = 0
    unresolved_paths = 0
    max_depth = 0

    for node, parent in records:

        if is_missing(parent):
            roots += 1

        elif parent == node:
            self_links += 1

        elif parent not in mapping:
            missing_parents += 1

        visited = set()
        current = node
        depth = 0

        while True:

            if current in visited:
                cycle_affected += 1
                break

            visited.add(current)

            if current not in mapping:
                unresolved_paths += 1
                break

            next_node = mapping[current]

            if is_missing(next_node):
                valid_root_paths += 1
                max_depth = max(max_depth, depth)
                break

            current = next_node
            depth += 1

    REPORTS["hierarchy"].append({
        "Table": table,
        "Identifier": identifier,
        "Parent_Field": parent_column,
        "Records": len(records),
        "Root_Records": roots,
        "Direct_Missing_Parents": missing_parents,
        "Self_References": self_links,
        "Cycle_Affected_Records": cycle_affected,
        "Unresolved_Parent_Paths": unresolved_paths,
        "Valid_Root_Paths": valid_root_paths,
        "Maximum_Resolved_Depth": max_depth,
        "Hierarchy_Approved": False,
    })

    control(
        "Hierarchy assessment",
        f"{table}: hierarchy path reconciliation",
        len(records),
        cycle_affected + unresolved_paths + valid_root_paths,
    )


def assess_hierarchies(connection):
    progress("Assessing organizational hierarchy structure...")

    hierarchy_diagnostics(
        connection,
        "Employee",
        "EmployeeID",
        "ManagerID",
    )

    hierarchy_diagnostics(
        connection,
        "CostCenter",
        "CostCenterID",
        "ParentCostCenterID",
    )


# =========================================================================
# 16. TEMPORAL AND OPERATIONAL DIAGNOSTICS
# =========================================================================

def add_diagnostic(name, table, rows, interpretation):

    REPORTS["temporal"].append({
        "Diagnostic": name,
        "Table": table,
        "Records": rows,
        "Interpretation": interpretation,
        "Business_Rule_Approved": False,
    })


def assess_temporal_diagnostics(connection):
    progress("Assessing employment and workforce temporal diagnostics...")

    # Employment history.
    employment = connection.execute("""
        SELECT HireDate, TerminationDate, IsActive, EmploymentStatus
        FROM Employee
    """).fetchall()

    reversed_dates = 0
    active_with_termination = 0
    inactive_without_termination = 0
    missing_hire = 0
    invalid_date_pairs = 0

    for hire, termination, active, status in employment:

        hire_date = parse_temporal(hire)
        termination_date = parse_temporal(termination)

        if is_missing(hire):
            missing_hire += 1

        if not is_missing(hire) and hire_date is None:
            invalid_date_pairs += 1
        elif (
            not is_missing(termination)
            and termination_date is None
        ):
            invalid_date_pairs += 1

        if (
            hire_date is not None
            and termination_date is not None
            and termination_date < hire_date
        ):
            reversed_dates += 1

        if str(active) == "1" and not is_missing(termination):
            active_with_termination += 1

        if str(active) == "0" and is_missing(termination):
            inactive_without_termination += 1

    add_diagnostic(
        "Termination before hire date",
        "Employee",
        reversed_dates,
        "Potential employment chronology inconsistency",
    )

    add_diagnostic(
        "Active flag with recorded termination date",
        "Employee",
        active_with_termination,
        "Requires status and effective-date interpretation",
    )

    add_diagnostic(
        "Inactive flag without termination date",
        "Employee",
        inactive_without_termination,
        "Inactive does not necessarily mean terminated",
    )

    add_diagnostic(
        "Missing hire date",
        "Employee",
        missing_hire,
        "Potential tenure calculation limitation",
    )

    add_diagnostic(
        "Invalid employment date pairs",
        "Employee",
        invalid_date_pairs,
        "Nonstandard or invalid employment dates",
    )

    # Effective-dated shift assignments.
    assignments = connection.execute("""
        SELECT
            EmployeeID,
            EffectiveStartDate,
            EffectiveEndDate,
            IsPrimary
        FROM EmployeeShiftAssignment
    """).fetchall()

    reversed_intervals = 0
    invalid_intervals = 0
    open_intervals = 0
    missing_starts = 0

    primary_intervals = {}

    for employee, start, end, primary in assignments:

        start_date = parse_temporal(start)
        end_date = parse_temporal(end)

        if is_missing(start):
            missing_starts += 1

        if is_missing(end):
            open_intervals += 1

        if (
            start_date is None
            or (
                not is_missing(end)
                and end_date is None
            )
        ):
            invalid_intervals += 1
            continue

        if end_date is not None and end_date < start_date:
            reversed_intervals += 1
            continue

        if str(primary) == "1" and not is_missing(employee):

            primary_intervals.setdefault(
                employee,
                [],
            ).append((
                start_date,
                end_date or date.max,
            ))

    overlap_employees = 0
    overlapping_intervals = 0

    for intervals in primary_intervals.values():

        intervals.sort()
        latest_end = None
        employee_overlap = False

        for start, end in intervals:

            if latest_end is not None and start <= latest_end:
                overlapping_intervals += 1
                employee_overlap = True

            if latest_end is None or end > latest_end:
                latest_end = end

        if employee_overlap:
            overlap_employees += 1

    for name, value, interpretation in [
        (
            "Reversed effective intervals",
            reversed_intervals,
            "End date precedes start date",
        ),
        (
            "Invalid effective intervals",
            invalid_intervals,
            "Missing or invalid interval boundaries",
        ),
        (
            "Open-ended assignments",
            open_intervals,
            "End date not recorded",
        ),
        (
            "Missing effective start dates",
            missing_starts,
            "Effective-date matching limitation",
        ),
        (
            "Employees with overlapping primary assignments",
            overlap_employees,
            "Inclusive-date overlap diagnostic",
        ),
        (
            "Overlapping primary assignment intervals",
            overlapping_intervals,
            "Requires scheduling business rule review",
        ),
    ]:
        add_diagnostic(
            name,
            "EmployeeShiftAssignment",
            value,
            interpretation,
        )

    # Overtime requested versus approved.
    overtime = connection.execute("""
        SELECT RequestedHours, ApprovedHours
        FROM OvertimeApproval
    """).fetchall()

    approved_above_requested = 0
    comparable = 0
    unavailable = 0

    for requested, approved in overtime:

        try:
            requested_value = Decimal(str(requested))
            approved_value = Decimal(str(approved))

            if not (
                requested_value.is_finite()
                and approved_value.is_finite()
            ):
                raise InvalidOperation

        except (InvalidOperation, ValueError, TypeError):
            unavailable += 1
            continue

        comparable += 1

        if approved_value > requested_value:
            approved_above_requested += 1

    add_diagnostic(
        "Approved overtime exceeds requested overtime",
        "OvertimeApproval",
        approved_above_requested,
        "Potential approval exception; not automatically an error",
    )

    add_diagnostic(
        "Comparable overtime records",
        "OvertimeApproval",
        comparable,
        "Both numerical fields available",
    )

    add_diagnostic(
        "Unavailable overtime comparisons",
        "OvertimeApproval",
        unavailable,
        "Missing or invalid numerical fields",
    )

    control(
        "Overtime diagnostics",
        "Overtime comparison population reconciliation",
        len(overtime),
        comparable + unavailable,
    )

    # Clock-in and clock-out completeness.
    clock_records = connection.execute("""
        SELECT ClockInTime, ClockOutTime
        FROM TimeClockEntry
    """).fetchall()

    missing_in = sum(
        is_missing(clock_in)
        for clock_in, _ in clock_records
    )

    missing_out = sum(
        is_missing(clock_out)
        for _, clock_out in clock_records
    )

    add_diagnostic(
        "Missing clock-in values",
        "TimeClockEntry",
        missing_in,
        "Attendance completeness diagnostic",
    )

    add_diagnostic(
        "Missing clock-out values",
        "TimeClockEntry",
        missing_out,
        "Attendance completeness diagnostic",
    )

    # No duration inference from clock times at this stage.
    # Overnight shifts and break rules require supplementary validation.


# =========================================================================
# 17. PROPOSED ANALYTICAL OPPORTUNITIES
# =========================================================================

def document_opportunities():

    opportunities = [
        (
            "HR01",
            "Workforce composition",
            "Employee|CostCenter",
            "Recorded workforce population and classification",
            "Employment status and reporting date definitions",
        ),
        (
            "HR02",
            "Organizational staffing",
            "Employee|CostCenter",
            "Workforce distribution by organizational unit",
            "Current versus historical cost center assignment",
        ),
        (
            "HR03",
            "Employment tenure",
            "Employee",
            "Duration from recorded employment dates",
            "Explicit analytical as-of date",
        ),
        (
            "HR04",
            "Hiring and separation",
            "Employee",
            "Recorded hire and termination events",
            "Employment history completeness and status semantics",
        ),
        (
            "HR05",
            "Management hierarchy",
            "Employee|CostCenter",
            "Recorded reporting structure and management span",
            "Hierarchy cycles and effective dating",
        ),
        (
            "HR06",
            "Shift assignment",
            "EmployeeShiftAssignment|ShiftDefinition",
            "Effective-dated workforce scheduling",
            "Assignment overlap and primary shift rules",
        ),
        (
            "HR07",
            "Scheduled workforce capacity",
            "EmployeeShiftRoster|ShiftDefinition",
            "Recorded scheduled hours",
            "Roster status and overnight shift rules",
        ),
        (
            "HR08",
            "Attendance and timekeeping",
            "TimeClockEntry|TimeClockPunch",
            "Recorded clock activity and working hours",
            "Punch pairing, breaks and clock status",
        ),
        (
            "HR09",
            "Absence analysis",
            "EmployeeAbsence|EmployeeShiftRoster",
            "Recorded absence hours",
            "Eligible scheduled-hours denominator",
        ),
        (
            "HR10",
            "Attendance exceptions",
            "AttendanceException",
            "Recorded attendance exception frequency",
            "Severity, review and resolution definitions",
        ),
        (
            "HR11",
            "Overtime exposure",
            "OvertimeApproval|TimeClockEntry",
            "Requested, approved and recorded overtime",
            "Approval eligibility and grain alignment",
        ),
        (
            "HR12",
            "Manufacturing labor allocation",
            "LaborTimeEntry|WorkOrderOperation",
            "Recorded operational labor hours",
            "Overlap with attendance and production measures",
        ),
        (
            "HR13",
            "Service workforce allocation",
            "ServiceEngagementAssignment|ServiceTimeEntry",
            "Assigned, billable and nonbillable hours",
            "Assignment coverage and billing eligibility",
        ),
        (
            "HR14",
            "Workforce schedule adherence",
            "EmployeeShiftRoster|TimeClockEntry",
            "Comparison of scheduled and recorded hours",
            "Independent reconciliation of roster and clock grains",
        ),
        (
            "HR15",
            "Workforce retention",
            "Employee",
            "Potential retention and separation indicators",
            "Historical population completeness and denominator",
        ),
        (
            "HR16",
            "Compensation exposure",
            "Employee|PayrollRegisterLine",
            "Availability of recorded compensation fields",
            "Separate payroll certification and currency approval",
        ),
        (
            "HR17",
            "Cross-department workforce involvement",
            "Employee|Operational sources",
            "Recorded employee participation in operations",
            "Activity attribution and role-specific definitions",
        ),
        (
            "HR18",
            "Workforce risk diagnostics",
            "Employee|EmployeeAbsence|OvertimeApproval",
            "Potential staffing and scheduling exposure",
            "Business thresholds, privacy and fairness review",
        ),
    ]

    for identifier, name, sources, purpose, dependency in opportunities:

        REPORTS["opportunities"].append({
            "Opportunity_ID": identifier,
            "Analytical_Area": name,
            "Candidate_Sources": sources,
            "Proposed_Capability": purpose,
            "Required_Validation": dependency,
            "Design_Approved": False,
            "Business_KPI_Approved": False,
        })


# =========================================================================
# 18. HR GOVERNANCE REGISTER
# =========================================================================

def document_governance():

    rules = [
        (
            "HRG01",
            "Source preservation",
            "All existing source records must remain unchanged.",
        ),
        (
            "HRG02",
            "Employee privacy",
            "No employee names, emails, addresses or employee numbers "
            "in public analytical outputs.",
        ),
        (
            "HRG03",
            "Restricted employee identifiers",
            "Internal employee identifiers require controlled access.",
        ),
        (
            "HRG04",
            "Compensation confidentiality",
            "Individual salary, hourly rate and compensation records "
            "must not be publicly disclosed.",
        ),
        (
            "HRG05",
            "Small population suppression",
            "Small workforce category populations require disclosure review.",
        ),
        (
            "HRG06",
            "Employment status",
            "Active flags and employment statuses require business mapping.",
        ),
        (
            "HRG07",
            "Historical headcount",
            "Current employee records do not automatically establish "
            "historically complete workforce populations.",
        ),
        (
            "HRG08",
            "Tenure reference date",
            "Tenure calculations require an explicit analytical as-of date.",
        ),
        (
            "HRG09",
            "Turnover denominator",
            "Turnover rates require a validated workforce denominator.",
        ),
        (
            "HRG10",
            "Absence denominator",
            "Absence rates require validated eligible scheduled hours.",
        ),
        (
            "HRG11",
            "Absence confidentiality",
            "Individual absence reasons must not be publicly disclosed.",
        ),
        (
            "HRG12",
            "Overtime interpretation",
            "Requested, approved and recorded overtime are distinct.",
        ),
        (
            "HRG13",
            "Overnight shifts",
            "Clock duration requires overnight shift and break validation.",
        ),
        (
            "HRG14",
            "Labor overlap",
            "Time clock, labor and service hours must not be added "
            "without overlap reconciliation.",
        ),
        (
            "HRG15",
            "Productivity attribution",
            "Recorded employee activity does not independently establish "
            "individual productivity.",
        ),
        (
            "HRG16",
            "Cost center interpretation",
            "Cost centers must not automatically be treated as departments.",
        ),
        (
            "HRG17",
            "Hierarchy validation",
            "Reporting relationships require cycle and reference validation.",
        ),
        (
            "HRG18",
            "Monetary precision",
            "Monetary field profiling does not establish final precision.",
        ),
        (
            "HRG19",
            "Currency",
            "Currency remains unconfirmed.",
        ),
        (
            "HRG20",
            "Payroll boundary",
            "Payroll calculations and compensation KPIs require "
            "separate departmental certification.",
        ),
        (
            "HRG21",
            "Relationship activation",
            "Technical matching does not authorize relationship activation.",
        ),
        (
            "HRG22",
            "Historical completeness",
            "Historical employment and organizational coverage "
            "must be independently established.",
        ),
        (
            "HRG23",
            "Missing values",
            "Missing values must not automatically be replaced with zero.",
        ),
        (
            "HRG24",
            "Business approval",
            "No HR business KPI is approved during source assessment.",
        ),
        (
            "HRG25",
            "Fairness",
            "Workforce analytics must not support unjustified individual "
            "employment decisions or discriminatory profiling.",
        ),
        (
            "HRG26",
            "Public portfolio",
            "Public GitHub materials require source licensing and "
            "employee disclosure-risk review.",
        ),
        (
            "HRG27",
            "Cross-department consistency",
            "Existing departmental governance restrictions remain binding.",
        ),
        (
            "HRG28",
            "Analytical design",
            "Final HR SQL design requires supplementary source validation.",
        ),
    ]

    for identifier, category, rule in rules:

        REPORTS["governance"].append({
            "Rule_ID": identifier,
            "Category": category,
            "Rule": rule,
            "Status": "RESTRICTION_ACTIVE",
            "Business_Approval": False,
        })


# =========================================================================
# 19. REPORT GENERATION
# =========================================================================

def generate_reports():
    progress("Generating HR source assessment reports...")

    for key, filename in REPORT_FILES.items():

        write_csv(
            RUN_ARCHIVE / filename,
            REPORTS[key],
        )

    with (RUN_ARCHIVE / SQL_FILE).open(
        "w",
        encoding="utf-8",
    ) as file:

        file.write(
            "-- Enterprise Business Health Intelligence\n"
            "-- HR source assessment: schema snapshot only\n"
            f"-- Run ID: {RUN_ID}\n"
            "-- Not intended for execution.\n\n"
        )

        file.write("\n".join(SCHEMA_DEFINITIONS))

    report_hashes = {}

    for filename in list(REPORT_FILES.values()) + [SQL_FILE]:

        report_hashes[filename] = sha256_file(
            RUN_ARCHIVE / filename
        )

    return report_hashes


# =========================================================================
# 20. MAIN ASSESSMENT
# =========================================================================

print("=" * 75)
print("HUMAN RESOURCES AND WORKFORCE SOURCE ASSESSMENT")
print("=" * 75)
print(f"Run ID: {RUN_ID}")
print(f"Script version: {VERSION}")
print(f"Project root: {ROOT}")
print("Execution mode: READ ONLY")
print("=" * 75)

try:

    progress("Checking database protection...")

    check_database_sidecars()

    BEFORE_HASHES = capture_database_hashes()

    for name, expected_hash in EXPECTED_DATABASE_HASHES.items():

        require(
            "Database fingerprints",
            f"{name}: baseline fingerprint",
            expected_hash,
            BEFORE_HASHES[name],
        )

    verify_inventory_certification()

    CONNECTION = open_readonly(DATABASES["Production"])

    tables, views = assess_enterprise_inventory(CONNECTION)

    selected = discover_hr_sources(
        CONNECTION,
        tables,
    )

    assess_columns(CONNECTION, selected)

    assess_keys(CONNECTION, selected)

    assess_relationships(
        CONNECTION,
        tables,
        selected,
    )

    assess_dates(CONNECTION, selected)

    assess_numeric_fields(CONNECTION, selected)

    assess_categories(CONNECTION, selected)

    assess_hierarchies(CONNECTION)

    assess_temporal_diagnostics(CONNECTION)

    document_opportunities()

    document_governance()

    ASSESSMENT_FINISHED = True

except Exception as error:

    EXECUTION_ERROR = (
        f"{type(error).__name__}: {error}"
    )

    progress(f"ASSESSMENT ERROR: {EXECUTION_ERROR}")

    with (RUN_ARCHIVE / "execution_error.txt").open(
        "w",
        encoding="utf-8",
    ) as file:
        file.write(traceback.format_exc())

finally:

    if CONNECTION is not None:
        CONNECTION.close()

    try:

        progress("Verifying final database fingerprints...")

        AFTER_HASHES = capture_database_hashes()

        for name, expected_hash in EXPECTED_DATABASE_HASHES.items():

            control(
                "Database preservation",
                f"{name}: final certified fingerprint",
                expected_hash,
                AFTER_HASHES.get(name),
            )

            control(
                "Database preservation",
                f"{name}: before versus after",
                BEFORE_HASHES.get(name),
                AFTER_HASHES.get(name),
            )

        check_database_sidecars()

    except Exception as error:

        preservation_error = (
            f"{type(error).__name__}: {error}"
        )

        EXECUTION_ERROR = (
            f"{EXECUTION_ERROR}; {preservation_error}"
            if EXECUTION_ERROR
            else preservation_error
        )


# =========================================================================
# 21. FINAL ASSESSMENT SUMMARY
# =========================================================================

CONTROLS_ASSESSED = len(REPORTS["controls"])

CONTROLS_PASSED = sum(
    row["Status"] == "PASS"
    for row in REPORTS["controls"]
)

CONTROLS_FAILED = sum(
    row["Status"] == "FAIL"
    for row in REPORTS["controls"]
)

ALL_DATABASES_UNCHANGED = (
    len(BEFORE_HASHES) == len(DATABASES)
    and BEFORE_HASHES == AFTER_HASHES
    and AFTER_HASHES == EXPECTED_DATABASE_HASHES
)

ASSESSMENT_PASSED = (
    ASSESSMENT_FINISHED
    and EXECUTION_ERROR is None
    and CONTROLS_FAILED == 0
    and ALL_DATABASES_UNCHANGED
    and POINTER_VERIFIED
)

REPORT_HASHES = generate_reports()

SUMMARY = {
    "Run_ID": RUN_ID,
    "Script": SCRIPT,
    "Script_Version": VERSION,
    "Department": "Human Resources and Workforce Management",

    "Previous_Inventory_Certification_Run_ID":
        INVENTORY_RUN_ID,

    "Previous_Inventory_Certificate_SHA256":
        EXPECTED_CERTIFICATE_HASH,

    "Previous_Inventory_Summary_SHA256":
        EXPECTED_SUMMARY_HASH,

    "Previous_Inventory_Manifest_SHA256":
        EXPECTED_MANIFEST_HASH,

    "Historical_Evidence_Files_Verified":
        len(REPORTS["evidence"]),

    "Inventory_Publication_Pointer_Verified":
        POINTER_VERIFIED,

    "Source_And_Audit_Tables":
        TABLE_COUNT,

    "Source_And_Audit_Rows":
        TOTAL_SOURCE_ROWS,

    "Existing_Enterprise_Views":
        VIEW_COUNT,

    "Existing_Enterprise_Analytical_Rows":
        TOTAL_ANALYTICAL_ROWS,

    "Existing_Enterprise_Analytical_Cells":
        TOTAL_ANALYTICAL_CELLS,

    "HR_Candidate_Tables":
        len(REPORTS["candidates"]),

    "Core_HR_Tables":
        sum(
            row["Assessment_Role"] == "CORE"
            for row in REPORTS["candidates"]
        ),

    "Supporting_HR_Tables":
        sum(
            row["Assessment_Role"] == "SUPPORTING"
            for row in REPORTS["candidates"]
        ),

    "Cross_Department_Tables":
        sum(
            row["Assessment_Role"] == "CROSS_DEPARTMENT"
            for row in REPORTS["candidates"]
        ),

    "Source_Columns_Profiled":
        len(REPORTS["columns"]),

    "Sensitive_Or_Restricted_Columns":
        sum(
            row["Sensitive_Or_Restricted"]
            for row in REPORTS["columns"]
        ),

    "Key_Candidates_Assessed":
        len(REPORTS["keys"]),

    "Technically_Unique_Keys":
        sum(
            row["Technically_Unique"]
            for row in REPORTS["keys"]
        ),

    "Relationship_Candidates_Assessed":
        len(REPORTS["relationships"]),

    "Relationships_With_Full_Eligible_Coverage":
        sum(
            row["Full_Eligible_Coverage"]
            for row in REPORTS["relationships"]
        ),

    "Relationships_With_Unmatched_References":
        sum(
            row["Unmatched_References"] > 0
            for row in REPORTS["relationships"]
        ),

    "Relationships_With_Ambiguous_References":
        sum(
            row["Ambiguous_References"] > 0
            for row in REPORTS["relationships"]
        ),

    "Date_Fields_Assessed":
        len(REPORTS["dates"]),

    "Invalid_Or_Nonstandard_Date_Values":
        sum(
            row["Invalid_Or_Nonstandard"]
            for row in REPORTS["dates"]
        ),

    "Numeric_Fields_Assessed":
        len(REPORTS["numeric"]),

    "Numeric_Positions_Assessed":
        sum(
            row["Rows"]
            for row in REPORTS["numeric"]
        ),

    "Invalid_Numeric_Values":
        sum(
            row["Invalid_Numeric_Values"]
            for row in REPORTS["numeric"]
        ),

    "Monetary_Fields_Assessed":
        sum(
            row["Monetary_Field"]
            for row in REPORTS["numeric"]
        ),

    "Category_Profile_Records":
        len(REPORTS["categories"]),

    "Hierarchy_Assessments":
        len(REPORTS["hierarchy"]),

    "Temporal_Diagnostics":
        len(REPORTS["temporal"]),

    "Analytical_Opportunities":
        len(REPORTS["opportunities"]),

    "Governance_Rules":
        len(REPORTS["governance"]),

    "Controls_Assessed":
        CONTROLS_ASSESSED,

    "Controls_Passed":
        CONTROLS_PASSED,

    "Controls_Failed":
        CONTROLS_FAILED,

    "Database_SHA256_Before":
        BEFORE_HASHES,

    "Database_SHA256_After":
        AFTER_HASHES,

    "All_Databases_Unchanged":
        ALL_DATABASES_UNCHANGED,

    "Inventory_Certification_Continuity_Preserved":
        POINTER_VERIFIED and ALL_DATABASES_UNCHANGED,

    "Employee_Level_Personal_Records_Exported": 0,

    "Source_Data_Modifications": 0,
    "Analytical_Views_Created": 0,
    "Foreign_Keys_Created": 0,
    "Sources_Approved": 0,
    "Relationships_Approved": 0,
    "Business_KPIs_Certified": 0,

    "Currency_Confirmed": False,
    "Historical_Headcount_Completeness_Confirmed": False,
    "Employment_Status_Mapping_Approved": False,
    "Workforce_Turnover_Certified": False,
    "Absence_Rate_Certified": False,
    "Overtime_Rate_Certified": False,
    "Workforce_Utilization_Certified": False,
    "Individual_Productivity_Certified": False,
    "Compensation_Approved": False,
    "Full_Monetary_Precision_Certified": False,
    "Final_HR_SQL_Design_Approved": False,
    "Business_Approval_Completed": False,

    "HR_Source_Assessment_Passed":
        ASSESSMENT_PASSED,

    "Ready_For_Script_41A2":
        ASSESSMENT_PASSED,

    "Ready_For_Unconditional_SQL_Development": False,
    "Production_Database_Promoted": False,

    "Execution_Error":
        EXECUTION_ERROR,

    "Execution_Time_Seconds":
        round(time.perf_counter() - START_TIME, 2),

    "Run_Archive":
        str(RUN_ARCHIVE),

    "Report_SHA256":
        REPORT_HASHES,
}

write_json(
    RUN_ARCHIVE / SUMMARY_FILE,
    SUMMARY,
)


# =========================================================================
# 22. SUCCESSFUL REPORT PUBLICATION
# =========================================================================

if ASSESSMENT_PASSED:

    progress("Publishing successful assessment reports...")

    publication_files = (
        list(REPORT_FILES.values())
        + [SQL_FILE, SUMMARY_FILE]
    )

    published = []

    try:

        for filename in publication_files:

            source = RUN_ARCHIVE / filename
            destination = VALIDATION_DIR / f"{RUN_ID}_{filename}"

            if destination.exists():
                raise FileExistsError(destination)

            temporary = destination.with_suffix(
                destination.suffix + ".tmp"
            )

            try:
                shutil.copy2(source, temporary)

                if sha256_file(source) != sha256_file(temporary):
                    raise RuntimeError(
                        f"Publication fingerprint mismatch: {filename}"
                    )

                temporary.replace(destination)
                published.append(destination)

            finally:
                if temporary.exists():
                    temporary.unlink()

    except Exception as error:

        for path in published:
            path.unlink(missing_ok=True)

        ASSESSMENT_PASSED = False

        SUMMARY["HR_Source_Assessment_Passed"] = False
        SUMMARY["Ready_For_Script_41A2"] = False

        SUMMARY["Execution_Error"] = (
            f"Report publication failed: {error}"
        )

        write_json(
            RUN_ARCHIVE / SUMMARY_FILE,
            SUMMARY,
        )

else:

    progress(
        "Assessment did not pass. "
        "Diagnostic reports retained in run archive only."
    )


# =========================================================================
# 23. CONSOLE COMPLETION REPORT
# =========================================================================

print()
print("=" * 75)
print("HUMAN RESOURCES SOURCE ASSESSMENT COMPLETION")
print("=" * 75)

print(f"Run ID: {RUN_ID}")
print(f"Script version: {VERSION}")

print(
    "Historical evidence files verified:",
    SUMMARY["Historical_Evidence_Files_Verified"],
)

print(
    "Inventory publication pointer verified:",
    POINTER_VERIFIED,
)

print(f"Source and audit tables: {TABLE_COUNT:,}")
print(f"Source and audit rows: {TOTAL_SOURCE_ROWS:,}")
print(f"Existing enterprise views: {VIEW_COUNT:,}")

print(
    f"Existing enterprise analytical rows: "
    f"{TOTAL_ANALYTICAL_ROWS:,}"
)

print(
    f"Existing enterprise analytical cells: "
    f"{TOTAL_ANALYTICAL_CELLS:,}"
)

print(
    "HR candidate tables:",
    SUMMARY["HR_Candidate_Tables"],
)

print(
    "Core HR tables:",
    SUMMARY["Core_HR_Tables"],
)

print(
    "Supporting HR tables:",
    SUMMARY["Supporting_HR_Tables"],
)

print(
    "Cross-department tables:",
    SUMMARY["Cross_Department_Tables"],
)

print(
    "Source columns profiled:",
    SUMMARY["Source_Columns_Profiled"],
)

print(
    "Sensitive or restricted columns:",
    SUMMARY["Sensitive_Or_Restricted_Columns"],
)

print(
    "Candidate keys assessed:",
    SUMMARY["Key_Candidates_Assessed"],
)

print(
    "Technically unique keys:",
    SUMMARY["Technically_Unique_Keys"],
)

print(
    "Relationship candidates assessed:",
    SUMMARY["Relationship_Candidates_Assessed"],
)

print(
    "Relationships with full eligible coverage:",
    SUMMARY["Relationships_With_Full_Eligible_Coverage"],
)

print(
    "Relationships with unmatched references:",
    SUMMARY["Relationships_With_Unmatched_References"],
)

print(
    "Relationships with ambiguous references:",
    SUMMARY["Relationships_With_Ambiguous_References"],
)

print(
    "Date fields assessed:",
    SUMMARY["Date_Fields_Assessed"],
)

print(
    "Invalid or nonstandard date values:",
    SUMMARY["Invalid_Or_Nonstandard_Date_Values"],
)

print(
    "Numeric fields assessed:",
    SUMMARY["Numeric_Fields_Assessed"],
)

print(
    "Numeric positions assessed:",
    f"{SUMMARY['Numeric_Positions_Assessed']:,}",
)

print(
    "Invalid numeric values:",
    SUMMARY["Invalid_Numeric_Values"],
)

print(
    "Monetary fields assessed:",
    SUMMARY["Monetary_Fields_Assessed"],
)

print(
    "Category profile records:",
    SUMMARY["Category_Profile_Records"],
)

print(
    "Hierarchy assessments:",
    SUMMARY["Hierarchy_Assessments"],
)

print(
    "Temporal diagnostics:",
    SUMMARY["Temporal_Diagnostics"],
)

print(
    "Analytical opportunities:",
    SUMMARY["Analytical_Opportunities"],
)

print(
    "Governance rules:",
    SUMMARY["Governance_Rules"],
)

print(f"Controls assessed: {CONTROLS_ASSESSED:,}")
print(f"Controls passed: {CONTROLS_PASSED:,}")
print(f"Controls failed: {CONTROLS_FAILED:,}")

print(f"All databases unchanged: {ALL_DATABASES_UNCHANGED}")

print("Employee-level personal records exported: 0")
print("Source data modifications: 0")
print("Analytical views created: 0")
print("Foreign keys created: 0")
print("Sources approved: 0")
print("Relationships approved: 0")
print("Business KPIs certified: 0")
print("Currency confirmed: False")
print("Final HR SQL design approved: False")
print("Production database promoted: False")

print(f"HR source assessment passed: {ASSESSMENT_PASSED}")
print(f"Ready for Script 41A2: {ASSESSMENT_PASSED}")

print(
    "Execution time:",
    f"{SUMMARY['Execution_Time_Seconds']:.2f} seconds",
)

print(f"Execution error: {SUMMARY['Execution_Error']}")
print(f"Archive: {RUN_ARCHIVE}")

print("=" * 75)

if not ASSESSMENT_PASSED:
    sys.exit(1)
