
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
============================================================

Stage 4.7.5.5
Script 33B: Manufacturing SQL Implementation Preflight

Version: 1.0
Author: Cheki Wangchuk

Purpose
-------
Prepare and test manufacturing analytical SQL definitions
inside an isolated temporary SQLite database.

Prerequisite
------------
Script 33A: Manufacturing Development Environment Setup

Restrictions
------------
- No operational database modifications.
- No permanent manufacturing view implementation.
- No source record modifications.
- No new foreign keys.
- No business KPI certification.
- No unapproved financial integration.

Dependencies
------------
Python standard library only.
"""

from pathlib import Path
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict
from contextlib import closing
import csv
import hashlib
import json
import os
import re
import shutil
import sqlite3
import sys
import time
import traceback


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_DIR = ROOT / "04_SQL"
DATABASE_DIR = SQL_DIR / "Database"
DEVELOPMENT_DIR = DATABASE_DIR / "Development"
VALIDATION_DIR = SQL_DIR / "Validation"
REFERENCE_DIR = ROOT / "02_Data" / "Reference"
DOCUMENTATION_DIR = ROOT / "09_Documentation"

PRODUCTION_DB = (
    DATABASE_DIR /
    "enterprise_business_health.db"
)

MANUFACTURING_DB = (
    DEVELOPMENT_DIR /
    "enterprise_business_health_manufacturing_dev.db"
)

DATABASES = {
    "Production": PRODUCTION_DB,

    "Finance Development":
        DEVELOPMENT_DIR /
        "enterprise_business_health_dev.db",

    "Sales Development":
        DEVELOPMENT_DIR /
        "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DEVELOPMENT_DIR /
        "enterprise_business_health_procurement_dev.db",

    "Manufacturing Development":
        MANUFACTURING_DB
}

PREREQUISITE = (
    VALIDATION_DIR /
    "549_manufacturing_development_setup_certificate.json"
)

PREIMPLEMENTATION_CERTIFICATE = (
    VALIDATION_DIR /
    "537_manufacturing_preimplementation_certificate.json"
)

METRIC_CERTIFICATE = (
    VALIDATION_DIR /
    "510_manufacturing_metric_definition_certificate.json"
)

VIEW_PLAN = (
    VALIDATION_DIR /
    "543_manufacturing_development_view_plan.csv"
)

DEPENDENCY_REGISTER = (
    VALIDATION_DIR /
    "530_manufacturing_view_dependencies.csv"
)

AGGREGATION_REGISTER = (
    VALIDATION_DIR /
    "531_manufacturing_aggregation_standards.csv"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    DATABASE_DIR /
    "Backups" /
    "Manufacturing_SQL_Preflight_Runs" /
    RUN_ID
)

TEST_DB = (
    ARCHIVE /
    "manufacturing_preflight_test.db"
)

LOG_PATH = (
    ARCHIVE /
    "563_manufacturing_sql_preflight_execution.log"
)

START = time.perf_counter()

CONTROLS = []
REVIEWS = []
REPORTS = {}
INPUT_HASHES = {}
DB_BEFORE = {}
DB_AFTER = {}
METRICS = {}
PUBLISHED = []

PREVIOUS_RUN_ID = None


# ============================================================
# 2. EXPECTED BENCHMARKS
# ============================================================

EXPECTED_VIEWS = {
    "vw_mfg_work_center": 5,
    "vw_mfg_bom_header": 83,
    "vw_mfg_bom_component": 300,
    "vw_mfg_routing": 83,
    "vw_mfg_routing_operation": 310,
    "vw_mfg_work_order": 13668,
    "vw_mfg_completion_header": 17352,
    "vw_mfg_completion_line": 17352,
    "vw_mfg_production_attainment": 13668,
    "vw_mfg_schedule_performance": 13668,
    "vw_mfg_labor_entry": 68859,
    "vw_mfg_labor_order": 13023,
    "vw_mfg_operation": 50969,
    "vw_mfg_operation_schedule": 52004,
    "vw_mfg_daily_capacity": 5900,
    "vw_mfg_material_issue_header": 19240,
    "vw_mfg_material_issue_line": 70126,
    "vw_mfg_material_component": 47854,
    "vw_mfg_work_order_close": 12998,
    "vw_mfg_standard_cost": 13668,
    "vw_mfg_cost_variance": 12998,
    "vw_mfg_item_performance": 83,
    "vw_mfg_monthly_performance": 36,
    "vw_mfg_work_center_performance": 5
}

EXPECTED_KEYS = {
    "vw_mfg_work_center": ["WorkCenterID"],
    "vw_mfg_bom_header": ["BOMID"],
    "vw_mfg_bom_component": ["BOMLineID"],
    "vw_mfg_routing": ["RoutingID"],
    "vw_mfg_routing_operation": ["RoutingOperationID"],
    "vw_mfg_work_order": ["WorkOrderID"],
    "vw_mfg_completion_header": ["ProductionCompletionID"],
    "vw_mfg_completion_line": ["ProductionCompletionLineID"],
    "vw_mfg_production_attainment": ["WorkOrderID"],
    "vw_mfg_schedule_performance": ["WorkOrderID"],
    "vw_mfg_labor_entry": ["LaborTimeEntryID"],
    "vw_mfg_labor_order": ["WorkOrderID"],
    "vw_mfg_operation": ["WorkOrderOperationID"],
    "vw_mfg_operation_schedule": [
        "WorkOrderOperationScheduleID"
    ],
    "vw_mfg_daily_capacity": [
        "WorkCenterID", "CalendarDate"
    ],
    "vw_mfg_material_issue_header": ["MaterialIssueID"],
    "vw_mfg_material_issue_line": ["MaterialIssueLineID"],
    "vw_mfg_material_component": [
        "WorkOrderID", "ItemID", "BOMLineID"
    ],
    "vw_mfg_work_order_close": ["WorkOrderCloseID"],
    "vw_mfg_standard_cost": ["WorkOrderID"],
    "vw_mfg_cost_variance": ["WorkOrderCloseID"],
    "vw_mfg_item_performance": ["ItemID"],
    "vw_mfg_monthly_performance": [
        "CalendarYear", "CalendarMonth"
    ],
    "vw_mfg_work_center_performance": ["WorkCenterID"]
}

AUDIT_TABLES = {
    "audit_project_metadata",
    "audit_data_loading",
    "audit_database_validation"
}

# Monetary fields from the historical metric definition.
# Conversion cost is assessed separately as a supplemental
# field, not added again to its component costs.

MONETARY_FIELDS = {
    "LaborTimeEntry": [
        "HourlyRateUsed",
        "ExtendedLaborCost"
    ],

    "MaterialIssueLine": [
        "ExtendedStandardCost"
    ],

    "ProductionCompletionLine": [
        "ExtendedStandardMaterialCost",
        "ExtendedStandardDirectLaborCost",
        "ExtendedStandardVariableOverheadCost",
        "ExtendedStandardFixedOverheadCost",
        "ExtendedStandardTotalCost"
    ],

    "WorkOrderClose": [
        "MaterialVarianceAmount",
        "DirectLaborVarianceAmount",
        "OverheadVarianceAmount",
        "ConversionVarianceAmount",
        "TotalVarianceAmount"
    ]
}


# ============================================================
# 3. OUTPUT REGISTER
# ============================================================

OUTPUTS = {
    "prerequisites":
        "550_manufacturing_sql_preflight_prerequisites.csv",

    "source_schema":
        "551_manufacturing_sql_source_schema.csv",

    "sql_package":
        "552_manufacturing_sql_view_package.sql",

    "view_validation":
        "553_manufacturing_sql_view_validation.csv",

    "columns":
        "554_manufacturing_sql_output_columns.csv",

    "keys":
        "555_manufacturing_sql_key_validation.csv",

    "dependencies":
        "556_manufacturing_sql_dependency_validation.csv",

    "precision":
        "557_manufacturing_sql_monetary_precision.csv",

    "benchmarks":
        "558_manufacturing_sql_benchmark_validation.csv",

    "aggregation":
        "559_manufacturing_sql_aggregation_validation.csv",

    "preservation":
        "560_manufacturing_sql_database_preservation.csv",

    "controls":
        "561_manufacturing_sql_preflight_controls.csv",

    "reviews":
        "562_manufacturing_sql_preflight_reviews.csv",

    "log":
        "563_manufacturing_sql_preflight_execution.log",

    "summary":
        "564_manufacturing_sql_preflight_summary.txt",

    "certificate":
        "565_manufacturing_sql_preflight_certificate.json"
}


# ============================================================
# 4. GENERAL UTILITIES
# ============================================================

def log(message=""):

    message = str(message)

    print(message, flush=True)

    with LOG_PATH.open(
        "a",
        encoding="utf-8"
    ) as file:

        file.write(message + "\n")


def section(title):

    log()
    log("=" * 78)
    log(title)
    log("=" * 78)


def require(description, condition, details=""):

    passed = bool(condition)

    CONTROLS.append({
        "Run_ID": RUN_ID,
        "Control_ID": f"CTRL-{len(CONTROLS) + 1:05d}",
        "Control": description,
        "Status": "PASS" if passed else "FAIL",
        "Details": str(details)
    })

    log(
        f"{'PASS' if passed else 'FAIL'}: "
        f"{description}"
    )

    if details:

        log(f"    {details}")

    if not passed:

        raise RuntimeError(
            f"{description}: {details}"
        )


def review(area, description, details=""):

    REVIEWS.append({
        "Run_ID": RUN_ID,
        "Severity": "REVIEW",
        "Area": area,
        "Description": description,
        "Details": str(details)
    })

    log(f"REVIEW: {area}: {description}")


def metric(name, value):

    METRICS[name] = value

    log(f"{name}: {value}")


def sha256(path):

    digest = hashlib.sha256()

    with Path(path).open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()


def text_hash(value):

    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest().upper()


def q(identifier):

    return (
        '"' +
        str(identifier).replace('"', '""') +
        '"'
    )


def sidecars(path):

    return [
        str(path) + suffix
        for suffix in (
            "-wal", "-shm", "-journal"
        )
        if Path(str(path) + suffix).exists()
    ]


def read_json(path):

    return json.loads(
        Path(path).read_text(
            encoding="utf-8-sig"
        )
    )


def read_csv(path):

    with Path(path).open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def save_report(key, rows, fields=None):

    path = ARCHIVE / OUTPUTS[key]

    rows = list(rows)

    if fields is None:

        fields = list(
            dict.fromkeys(
                field
                for row in rows
                for field in row
            )
        )

    if not fields:

        fields = ["Status"]

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(rows)

    REPORTS[path.name] = path

    return path


def normalize(value):

    return "".join(
        char.lower()
        for char in str(value)
        if char.isalnum()
    )


def field(row, *aliases):

    mapping = {
        normalize(key): value
        for key, value in row.items()
    }

    for alias in aliases:

        value = mapping.get(
            normalize(alias)
        )

        if value is not None and str(value).strip():

            return str(value).strip()

    raise RuntimeError(
        f"Missing field {aliases}; "
        f"available={list(row)}"
    )


def resolve_path(reference):

    path = Path(reference)

    candidates = [
        path
    ] if path.is_absolute() else [
        ROOT / path,
        VALIDATION_DIR / path,
        REFERENCE_DIR / path,
        DOCUMENTATION_DIR / path,
        SQL_DIR / path,
        SQL_DIR / "ETL" / path,
        SQL_DIR / "Views" / path
    ]

    matches = {
        candidate.resolve()
        for candidate in candidates
        if candidate.is_file()
    }

    if len(matches) != 1:

        raise RuntimeError(
            f"Cannot uniquely resolve evidence: "
            f"{reference}; matches={matches}"
        )

    return next(iter(matches))


def register_input(path, expected=None):

    path = Path(path).resolve()

    require(
        f"Input exists: {path.name}",
        path.is_file()
    )

    actual = sha256(path)

    if expected is not None:

        require(
            f"Certified checksum: {path.name}",
            actual == str(expected).upper()
        )

    if path in INPUT_HASHES:

        require(
            f"Repeated checksum consistent: {path.name}",
            INPUT_HASHES[path] == actual
        )

    INPUT_HASHES[path] = actual

    return actual


def scalar(connection, sql, parameters=()):

    return connection.execute(
        sql,
        parameters
    ).fetchone()[0]


def count_rows(connection, name):

    return scalar(
        connection,
        f"SELECT COUNT(*) FROM {q(name)}"
    )


def connect_readonly(path):

    connection = sqlite3.connect(
        Path(path).resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=60
    )

    connection.execute(
        "PRAGMA query_only = ON"
    )

    return connection


def money(expression):

    """
    Convert a two-decimal monetary value to integer
    hundredths. The reporting currency is not assumed.

    All conversions are independently validated against
    Python Decimal before SQL package approval.
    """

    return (
        f"CASE WHEN {expression} IS NULL "
        f"THEN NULL ELSE "
        f"CAST(ROUND(CAST({expression} AS REAL) "
        f"* 100.0, 0) AS INTEGER) END"
    )


def number(expression):

    return f"CAST({expression} AS REAL)"


def decimal_minor(value):

    if value is None:

        return None

    return int(
        (
            Decimal(str(value)) * Decimal("100")
        ).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


# ============================================================
# 5. HISTORICAL CERTIFICATION
# ============================================================

def validate_prerequisites():

    global PREVIOUS_RUN_ID

    section("HISTORICAL PREREQUISITE VALIDATION")

    for filename in OUTPUTS.values():

        require(
            f"No publication collision: {filename}",
            not (VALIDATION_DIR / filename).exists()
        )

    register_input(PREREQUISITE)

    certificate = read_json(PREREQUISITE)

    PREVIOUS_RUN_ID = certificate["Run_ID"]

    for flag in (
        "Technical_Validation_Passed",
        "Evidence_Publication_Completed",
        "Development_Database_Published",
        "All_Databases_Unchanged",
        "Ready_For_Script_33B_Preflight"
    ):

        require(
            f"Script 33A: {flag}",
            certificate.get(flag) is True
        )

    require(
        "Script 33A has zero critical exceptions",
        certificate["Critical_Exceptions"] == 0
    )

    require(
        "All Script 33A controls passed",
        certificate["Validation_Controls_Assessed"]
        == certificate["Validation_Controls_Passed"]
        and certificate["Validation_Controls_Failed"] == 0
    )

    rows = []

    for register_name in (
        "Input_Evidence_SHA256",
        "Validation_Report_SHA256"
    ):

        register = certificate[register_name]

        require(
            f"Historical register available: {register_name}",
            isinstance(register, dict)
            and bool(register)
        )

        for reference, expected in register.items():

            path = resolve_path(reference)

            actual = register_input(
                path,
                expected
            )

            rows.append({
                "Run_ID": RUN_ID,
                "Previous_Run_ID": PREVIOUS_RUN_ID,
                "Evidence_Register": register_name,
                "Evidence": str(path),
                "SHA256": actual,
                "Status": "PASS"
            })

    for path in (
        PREIMPLEMENTATION_CERTIFICATE,
        METRIC_CERTIFICATE,
        VIEW_PLAN,
        DEPENDENCY_REGISTER,
        AGGREGATION_REGISTER
    ):

        require(
            f"Required evidence certified: {path.name}",
            path.resolve() in INPUT_HASHES
        )

    preimplementation = read_json(
        PREIMPLEMENTATION_CERTIFICATE
    )

    require(
        "Script 32 and Script 33A run linkage verified",
        certificate["Previous_Preimplementation_Run_ID"]
        == preimplementation["Run_ID"]
    )

    require(
        "Script 32 technically passed",
        preimplementation["Technical_Validation_Passed"]
        is True
    )

    metric_certificate = read_json(
        METRIC_CERTIFICATE
    )

    require(
        "Script 31 technically passed",
        metric_certificate["Technical_Validation_Passed"]
        is True
    )

    expected_hashes = dict(
        certificate["Database_SHA256_After"]
    )

    expected_hashes["Manufacturing Development"] = (
        certificate[
            "Manufacturing_Development_Database_SHA256"
        ]
    )

    for name, path in DATABASES.items():

        require(
            f"{name}: database exists",
            path.is_file()
        )

        require(
            f"{name}: no SQLite sidecars",
            not sidecars(path)
        )

        actual = sha256(path)

        require(
            f"{name}: certified database hash preserved",
            actual == expected_hashes[name].upper()
        )

        DB_BEFORE[name] = actual

    require(
        "Manufacturing development matches production",
        DB_BEFORE["Manufacturing Development"]
        == DB_BEFORE["Production"]
    )

    require(
        "Sufficient disk space for isolated preflight",
        shutil.disk_usage(DATABASE_DIR).free
        >= MANUFACTURING_DB.stat().st_size
        + 200 * 1024 * 1024
    )

    save_report(
        "prerequisites",
        rows
    )

    metric(
        "Historical_Evidence_Files_Verified",
        len(INPUT_HASHES)
    )

    metric(
        "Previous_Development_Setup_Run_ID",
        PREVIOUS_RUN_ID
    )


# ============================================================
# 6. SOURCE SCHEMA VALIDATION
# ============================================================

def validate_source_schema(connection):

    section("SOURCE DATABASE SCHEMA VALIDATION")

    require(
        "SQLite integrity check passed",
        connection.execute(
            "PRAGMA integrity_check"
        ).fetchall() == [("ok",)]
    )

    require(
        "No foreign key violations",
        not connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()
    )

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
        "85 database tables available",
        len(tables) == 85
    )

    require(
        "48 existing SQL views available",
        len(views) == 48
    )

    require(
        "No manufacturing view name collisions",
        not set(EXPECTED_VIEWS).intersection(
            set(tables) | set(views)
        )
    )

    rows = []
    business_rows = 0
    business_columns = 0
    business_tables = 0
    primary_keys = 0
    foreign_keys = 0

    for table in tables:

        columns = connection.execute(
            f"PRAGMA table_info({q(table)})"
        ).fetchall()

        population = count_rows(
            connection,
            table
        )

        if table not in AUDIT_TABLES:

            business_tables += 1
            business_rows += population
            business_columns += len(columns)

            primary_keys += int(
                any(row[5] > 0 for row in columns)
            )

            foreign_keys += len({
                row[0]
                for row in connection.execute(
                    f"PRAGMA foreign_key_list({q(table)})"
                )
            })

        for column in columns:

            rows.append({
                "Table_Name": table,
                "Column_Name": column[1],
                "Declared_Type": column[2],
                "Not_Null": column[3],
                "Primary_Key_Position": column[5],
                "Table_Rows": population
            })

    require(
        "82 business tables reconciled",
        business_tables == 82
    )

    require(
        "Enterprise source population reconciled",
        business_rows == 2270230
    )

    require(
        "Enterprise source attributes reconciled",
        business_columns == 922
    )

    require(
        "Enterprise primary keys reconciled",
        primary_keys == 82
    )

    require(
        "Enterprise foreign keys reconciled",
        foreign_keys == 98
    )

    save_report(
        "source_schema",
        rows
    )

    metric(
        "Enterprise_Source_Records",
        business_rows
    )

    return tables, views


# ============================================================
# 7. INDEPENDENT MONETARY PRECISION VALIDATION
# ============================================================

def validate_monetary_precision(connection):

    section("INDEPENDENT MONETARY PRECISION VALIDATION")

    rows = []
    historical_values = 0
    historical_fields = 0

    fields = [
        (table, column, False)
        for table, columns in MONETARY_FIELDS.items()
        for column in columns
    ]

    fields.append((
        "ProductionCompletionLine",
        "ExtendedStandardConversionCost",
        True
    ))

    for table, column, supplemental in fields:

        expression = money(q(column))

        query = f"""
            SELECT
                {q(column)},
                {expression}
            FROM {q(table)}
            WHERE {q(column)} IS NOT NULL
        """

        count = 0
        differences = 0
        decimal_total = 0
        sql_total = 0
        absolute_total = 0

        for original, converted in connection.execute(query):

            expected = decimal_minor(original)

            count += 1

            decimal_total += expected
            absolute_total += abs(expected)

            if converted is None:

                differences += 1

            else:

                sql_total += converted

                if converted != expected:

                    differences += 1

        require(
            f"{table}.{column}: exact minor-unit conversion",
            differences == 0
        )

        require(
            f"{table}.{column}: aggregate total reconciled",
            decimal_total == sql_total
        )

        require(
            f"{table}.{column}: integer aggregation safe",
            absolute_total < 9223372036854775807
        )

        if not supplemental:

            historical_values += count
            historical_fields += 1

        rows.append({
            "Table": table,
            "Column": column,
            "Supplemental_Field": supplemental,
            "Populated_Values": count,
            "Decimal_Minor_Unit_Total": decimal_total,
            "SQLite_Minor_Unit_Total": sql_total,
            "Conversion_Differences": differences,
            "Absolute_Minor_Unit_Total": absolute_total,
            "Rate_Field": column == "HourlyRateUsed",
            "Business_Aggregation_Approved": False,
            "Currency_Confirmed": False,
            "Status": "PASS"
        })

    require(
        "13 historical monetary fields reconciled",
        historical_fields == 13
    )

    require(
        "Historical monetary population reconciled",
        historical_values == 359594
    )

    save_report(
        "precision",
        rows
    )

    metric(
        "Historical_Monetary_Fields_Validated",
        historical_fields
    )

    metric(
        "Historical_Monetary_Values_Validated",
        historical_values
    )

    metric(
        "Supplemental_Monetary_Fields_Validated",
        1
    )

    metric(
        "Monetary_Conversion_Differences",
        0
    )


# ============================================================
# 8. MANUFACTURING SQL DEFINITIONS
# ============================================================

def build_sql_definitions():

    sql = {}

    # --------------------------------------------------------
    # VIEW 01: WORK CENTRE
    # Grain: one row per work centre
    # --------------------------------------------------------

    sql["vw_mfg_work_center"] = """
        SELECT
            WorkCenterID,
            WorkCenterCode,
            WorkCenterName,
            Department,
            WarehouseID,
            ManagerEmployeeID,
            CAST(NominalDailyCapacityHours AS REAL)
                AS NominalDailyCapacityHours,
            IsActive
        FROM WorkCenter
    """

    # --------------------------------------------------------
    # VIEW 02: BILL OF MATERIAL HEADER
    # --------------------------------------------------------

    sql["vw_mfg_bom_header"] = """
        SELECT
            BOMID,
            ParentItemID,
            VersionNumber,
            EffectiveStartDate,
            EffectiveEndDate,
            Status,
            CAST(StandardBatchQuantity AS REAL)
                AS StandardBatchQuantity
        FROM BillOfMaterial
    """

    # --------------------------------------------------------
    # VIEW 03: BILL OF MATERIAL COMPONENT
    # Scrap-factor interpretation remains unapproved.
    # --------------------------------------------------------

    sql["vw_mfg_bom_component"] = """
        SELECT
            l.BOMLineID,
            l.BOMID,
            h.ParentItemID,
            l.ComponentItemID,
            l.LineNumber,
            CAST(l.QuantityPerUnit AS REAL)
                AS QuantityPerUnit,
            CAST(l.ScrapFactorPct AS REAL)
                AS RecordedScrapFactor,
            h.StandardBatchQuantity,
            h.EffectiveStartDate,
            h.EffectiveEndDate,
            h.Status AS BOMStatus,
            0 AS StandardConsumptionApproved
        FROM BillOfMaterialLine l
        LEFT JOIN vw_mfg_bom_header h
            ON l.BOMID = h.BOMID
    """

    # --------------------------------------------------------
    # VIEW 04: ROUTING HEADER
    # --------------------------------------------------------

    sql["vw_mfg_routing"] = """
        SELECT
            RoutingID,
            ParentItemID,
            VersionNumber,
            EffectiveStartDate,
            EffectiveEndDate,
            Status
        FROM Routing
    """

    # --------------------------------------------------------
    # VIEW 05: ROUTING OPERATION
    # --------------------------------------------------------

    sql["vw_mfg_routing_operation"] = """
        SELECT
            o.RoutingOperationID,
            o.RoutingID,
            r.ParentItemID,
            o.OperationSequence,
            o.OperationCode,
            o.OperationName,
            o.WorkCenterID,
            CAST(o.StandardSetupHours AS REAL)
                AS StandardSetupHours,
            CAST(o.StandardRunHoursPerUnit AS REAL)
                AS StandardRunHoursPerUnit,
            CAST(o.StandardQueueDays AS REAL)
                AS StandardQueueDays,
            r.Status AS RoutingStatus
        FROM RoutingOperation o
        LEFT JOIN vw_mfg_routing r
            ON o.RoutingID = r.RoutingID
    """

    # --------------------------------------------------------
    # VIEW 06: WORK ORDER
    # --------------------------------------------------------

    sql["vw_mfg_work_order"] = """
        SELECT
            WorkOrderID,
            WorkOrderNumber,
            ItemID,
            BOMID,
            RoutingID,
            WarehouseID,
            CAST(PlannedQuantity AS REAL)
                AS PlannedQuantity,
            ReleasedDate,
            DueDate,
            CompletedDate,
            ClosedDate,
            Status,
            CostCenterID,
            ReleasedByEmployeeID,
            ClosedByEmployeeID,
            SupplyPlanRecommendationID
        FROM WorkOrder
    """

    # --------------------------------------------------------
    # VIEW 07: PRODUCTION COMPLETION HEADER
    # --------------------------------------------------------

    sql["vw_mfg_completion_header"] = """
        SELECT
            ProductionCompletionID,
            CompletionNumber,
            WorkOrderID,
            CompletionDate,
            WarehouseID,
            ReceivedByEmployeeID,
            Status
        FROM ProductionCompletion
    """

    # --------------------------------------------------------
    # VIEW 08: PRODUCTION COMPLETION LINE
    # Preserve each standard cost stream independently.
    # --------------------------------------------------------

    sql["vw_mfg_completion_line"] = f"""
        SELECT
            l.ProductionCompletionLineID,
            l.ProductionCompletionID,
            h.WorkOrderID,
            h.CompletionDate,
            h.Status AS CompletionStatus,
            l.LineNumber,
            l.ItemID,
            CAST(l.QuantityCompleted AS REAL)
                AS QuantityCompleted,

            {money("l.ExtendedStandardMaterialCost")}
                AS MaterialCostMinor,

            {money("l.ExtendedStandardDirectLaborCost")}
                AS DirectLaborCostMinor,

            {money("l.ExtendedStandardVariableOverheadCost")}
                AS VariableOverheadCostMinor,

            {money("l.ExtendedStandardFixedOverheadCost")}
                AS FixedOverheadCostMinor,

            {money("l.ExtendedStandardConversionCost")}
                AS ConversionCostMinor,

            {money("l.ExtendedStandardTotalCost")}
                AS TotalCostMinor

        FROM ProductionCompletionLine l
        LEFT JOIN vw_mfg_completion_header h
            ON l.ProductionCompletionID =
               h.ProductionCompletionID
    """

    # --------------------------------------------------------
    # VIEW 09: PRODUCTION QUANTITY ATTAINMENT
    # Aggregate completion lines before joining work orders.
    # --------------------------------------------------------

    sql["vw_mfg_production_attainment"] = "\n        WITH completion AS (\n            SELECT\n                WorkOrderID,\n                ItemID,\n                COUNT(*) AS CompletionLineCount,\n                SUM(\n            CAST(\n                ROUND(QuantityCompleted * 100, 0)\n                AS INTEGER\n            )\n        )\n                    AS CompletedQuantity\n            FROM vw_mfg_completion_line\n            GROUP BY WorkOrderID, ItemID\n        )\n        SELECT\n            w.WorkOrderID,\n            w.ItemID,\n            w.Status,\n            w.PlannedQuantity,\n            COALESCE(c.CompletedQuantity, 0) / 100.0\n            AS RecordedCompletedQuantity,\n            COALESCE(c.CompletionLineCount, 0)\n                AS CompletionLineCount,\n\n            CASE\n                WHEN w.PlannedQuantity IS NULL\n                  OR w.PlannedQuantity <= 0\n                    THEN 'INELIGIBLE'\n                WHEN COALESCE(c.CompletionLineCount, 0) = 0\n                    THEN 'NO_COMPLETION'\n                WHEN c.CompletedQuantity >= CAST(\n            ROUND(w.PlannedQuantity * 100, 0)\n            AS INTEGER\n        )\n                    THEN 'FULL'\n                ELSE 'PARTIAL'\n            END AS QuantityStatus,\n\n            CASE\n                WHEN w.PlannedQuantity > 0\n                THEN 100.0 *\n                    COALESCE(c.CompletedQuantity, 0)\n        / CAST(\n            ROUND(w.PlannedQuantity * 100, 0)\n            AS INTEGER\n        )\n            END AS ProductionAttainmentPct,\n\n            CASE\n                WHEN w.PlannedQuantity > 0\n                 AND c.CompletedQuantity >= CAST(\n            ROUND(w.PlannedQuantity * 100, 0)\n            AS INTEGER\n        )\n                THEN 1 ELSE 0\n            END AS MeetsPlannedQuantity\n\n        FROM vw_mfg_work_order w\n        LEFT JOIN completion c\n            ON w.WorkOrderID = c.WorkOrderID\n           AND w.ItemID = c.ItemID\n    "

    # --------------------------------------------------------
    # VIEW 10: PRODUCTION SCHEDULE PERFORMANCE
    # Exclude invalid negative production cycles.
    # --------------------------------------------------------

    sql["vw_mfg_schedule_performance"] = """
        WITH dates AS (
            SELECT
                WorkOrderID,
                ItemID,
                Status,
                ReleasedDate,
                DueDate,
                CompletedDate,

                julianday(date(CompletedDate))
                    - julianday(date(ReleasedDate))
                    AS RawProductionCycleDays,

                julianday(date(CompletedDate))
                    - julianday(date(DueDate))
                    AS RawCompletionDelayDays

            FROM vw_mfg_work_order
        )
        SELECT
            *,

            CASE
                WHEN RawProductionCycleDays >= 0
                THEN RawProductionCycleDays
            END AS ProductionCycleDays,

            CASE
                WHEN RawProductionCycleDays >= 0
                 AND RawCompletionDelayDays IS NOT NULL
                THEN 1 ELSE 0
            END AS ScheduleEligible,

            CASE
                WHEN RawProductionCycleDays >= 0
                 AND RawCompletionDelayDays IS NOT NULL
                THEN CASE
                    WHEN RawCompletionDelayDays <= 0
                    THEN 1 ELSE 0
                END
            END AS OnTimeCompletion,

            CASE
                WHEN RawProductionCycleDays < 0
                    THEN 'INVALID_CYCLE'
                WHEN RawProductionCycleDays IS NULL
                  OR RawCompletionDelayDays IS NULL
                    THEN 'INELIGIBLE'
                WHEN RawCompletionDelayDays <= 0
                    THEN 'ON_TIME'
                ELSE 'LATE'
            END AS ScheduleStatus

        FROM dates
    """

    # --------------------------------------------------------
    # VIEW 11: LABOUR ENTRY
    # Preserve unassigned entries and unapproved operation IDs.
    # --------------------------------------------------------

    sql["vw_mfg_labor_entry"] = f"""
        SELECT
            LaborTimeEntryID,
            PayrollPeriodID,
            EmployeeID,
            WorkOrderID,
            WorkOrderOperationID,
            TimeClockEntryID,
            WorkDate,
            LaborType,

            CAST(RegularHours AS REAL)
                AS RegularHours,

            CAST(OvertimeHours AS REAL)
                AS OvertimeHours,

            CASE
                WHEN RegularHours IS NOT NULL
                 AND OvertimeHours IS NOT NULL
                THEN CAST(RegularHours AS REAL)
                   + CAST(OvertimeHours AS REAL)
            END AS TotalHours,

            {money("HourlyRateUsed")}
                AS HourlyRateMinor,

            {money("ExtendedLaborCost")}
                AS RecordedLaborCostMinor,

            ApprovedByEmployeeID,
            ApprovedDate,

            CASE
                WHEN WorkOrderID IS NULL
                  OR TRIM(WorkOrderID) = ''
                THEN 'UNASSIGNED'
                ELSE 'ASSIGNED'
            END AS WorkOrderAssignment,

            0 AS OperationLinkApproved

        FROM LaborTimeEntry
    """

    # --------------------------------------------------------
    # VIEW 12: LABOUR BY WORK ORDER
    # Only assigned work-order entries are included.
    # --------------------------------------------------------

    sql["vw_mfg_labor_order"] = """
        SELECT
            l.WorkOrderID,
            w.ItemID,
            COUNT(*) AS LaborEntries,
            SUM(l.RegularHours) AS RegularHours,
            SUM(l.OvertimeHours) AS OvertimeHours,
            SUM(l.TotalHours) AS TotalHours,
            SUM(l.RecordedLaborCostMinor)
                AS RecordedLaborCostMinor,

            SUM(
                CASE WHEN l.TotalHours IS NULL
                THEN 1 ELSE 0 END
            ) AS IncompleteHourEntries,

            CASE
                WHEN SUM(l.TotalHours) > 0
                THEN 100.0 * SUM(l.OvertimeHours)
                    / SUM(l.TotalHours)
            END AS OvertimeSharePct

        FROM vw_mfg_labor_entry l
        INNER JOIN vw_mfg_work_order w
            ON l.WorkOrderID = w.WorkOrderID

        WHERE l.WorkOrderAssignment = 'ASSIGNED'

        GROUP BY
            l.WorkOrderID,
            w.ItemID
    """

    # --------------------------------------------------------
    # VIEW 13: WORK ORDER OPERATION
    # No unapproved labour-to-operation join.
    # --------------------------------------------------------

    sql["vw_mfg_operation"] = """
        SELECT
            o.WorkOrderOperationID,
            o.WorkOrderID,
            w.ItemID,
            o.RoutingOperationID,
            o.OperationSequence,
            o.WorkCenterID,
            CAST(o.PlannedQuantity AS REAL)
                AS PlannedQuantity,
            CAST(o.PlannedLoadHours AS REAL)
                AS PlannedLoadHours,
            o.PlannedStartDate,
            o.PlannedEndDate,
            o.ActualStartDate,
            o.ActualEndDate,
            o.Status,

            CASE
                WHEN date(o.ActualEndDate) IS NOT NULL
                 AND date(o.PlannedEndDate) IS NOT NULL
                 AND date(o.ActualStartDate) IS NOT NULL
                 AND date(o.ActualEndDate)
                     >= date(o.ActualStartDate)
                THEN 1 ELSE 0
            END AS ScheduleEligible,

            CASE
                WHEN date(o.ActualEndDate) IS NOT NULL
                 AND date(o.PlannedEndDate) IS NOT NULL
                 AND date(o.ActualStartDate) IS NOT NULL
                 AND date(o.ActualEndDate)
                     >= date(o.ActualStartDate)
                THEN CASE
                    WHEN date(o.ActualEndDate)
                         <= date(o.PlannedEndDate)
                    THEN 1 ELSE 0
                END
            END AS OnTimeOperation

        FROM WorkOrderOperation o
        LEFT JOIN vw_mfg_work_order w
            ON o.WorkOrderID = w.WorkOrderID
    """

    # --------------------------------------------------------
    # VIEW 14: OPERATION SCHEDULE
    # --------------------------------------------------------

    sql["vw_mfg_operation_schedule"] = """
        SELECT
            s.WorkOrderOperationScheduleID,
            s.WorkOrderOperationID,
            o.WorkOrderID,
            s.WorkCenterID,
            o.WorkCenterID AS OperationWorkCenterID,
            s.ScheduleDate,
            CAST(s.ScheduledHours AS REAL)
                AS ScheduledHours,

            CASE
                WHEN s.WorkCenterID = o.WorkCenterID
                THEN 1 ELSE 0
            END AS WorkCenterConsistent

        FROM WorkOrderOperationSchedule s
        LEFT JOIN vw_mfg_operation o
            ON s.WorkOrderOperationID =
               o.WorkOrderOperationID
    """

    # --------------------------------------------------------
    # VIEW 15: DAILY CAPACITY
    # Aggregate both sides before joining.
    # Scheduled load is not actual utilisation.
    # --------------------------------------------------------

    sql["vw_mfg_daily_capacity"] = '\n        WITH calendar AS (\n            SELECT\n                WorkCenterID,\n                date(CalendarDate) AS CalendarDate,\n                COUNT(*) AS CalendarRecords,\n                SUM(\n            CAST(\n                ROUND(\n                    CAST(AvailableHours AS REAL) * 100,\n                    0\n                ) AS INTEGER\n            )\n        )\n                    AS AvailableHours\n            FROM WorkCenterCalendar\n            GROUP BY WorkCenterID, date(CalendarDate)\n        ),\n        schedule AS (\n            SELECT\n                WorkCenterID,\n                date(ScheduleDate) AS CalendarDate,\n                COUNT(*) AS ScheduleRecords,\n                SUM(\n            CAST(\n                ROUND(ScheduledHours * 100, 0)\n                AS INTEGER\n            )\n        ) AS ScheduledHours,\n                MIN(WorkCenterConsistent)\n                    AS WorkCenterConsistent\n            FROM vw_mfg_operation_schedule\n            GROUP BY WorkCenterID, date(ScheduleDate)\n        ),\n        day_keys AS (\n            SELECT WorkCenterID, CalendarDate\n            FROM calendar\n\n            UNION\n\n            SELECT WorkCenterID, CalendarDate\n            FROM schedule\n        ),\n        daily AS (\n            SELECT\n                k.WorkCenterID,\n                k.CalendarDate,\n                COALESCE(c.CalendarRecords, 0)\n                    AS CalendarRecords,\n                COALESCE(s.ScheduleRecords, 0)\n                    AS ScheduleRecords,\n                c.AvailableHours,\n                COALESCE(s.ScheduledHours, 0)\n                    AS ScheduledHours,\n                COALESCE(s.WorkCenterConsistent, 1)\n                    AS WorkCenterConsistent,\n\n                CASE\n                    WHEN c.CalendarRecords = 1\n                     AND c.AvailableHours >= 0\n                     AND COALESCE(s.ScheduledHours, 0) >= 0\n                     AND COALESCE(\n                         s.WorkCenterConsistent, 1\n                     ) = 1\n                    THEN 1 ELSE 0\n                END AS CapacityEligible\n\n            FROM day_keys k\n\n            LEFT JOIN calendar c\n                ON k.WorkCenterID = c.WorkCenterID\n               AND k.CalendarDate = c.CalendarDate\n\n            LEFT JOIN schedule s\n                ON k.WorkCenterID = s.WorkCenterID\n               AND k.CalendarDate = s.CalendarDate\n        )\n        SELECT\n            WorkCenterID,\n            CalendarDate,\n            CalendarRecords,\n            ScheduleRecords,\n            AvailableHours / 100.0 AS AvailableHours,\n            ScheduledHours / 100.0 AS ScheduledHours,\n            WorkCenterConsistent,\n            CapacityEligible,\n\n            CASE\n                WHEN CapacityEligible = 1\n                 AND AvailableHours > 0\n                THEN 100.0 * ScheduledHours\n                    / AvailableHours\n            END AS ScheduledLoadPct,\n\n            CASE\n                WHEN CapacityEligible = 1\n                 AND ScheduledHours > AvailableHours\n                THEN 1 ELSE 0\n            END AS Overloaded,\n\n            CASE\n                WHEN CapacityEligible = 1\n                THEN MAX(\n            ScheduledHours - AvailableHours, 0\n        ) / 100.0\n            END AS OverloadHours\n\n        FROM daily\n    '

    # --------------------------------------------------------
    # VIEW 16: MATERIAL ISSUE HEADER
    # --------------------------------------------------------

    sql["vw_mfg_material_issue_header"] = """
        SELECT
            MaterialIssueID,
            IssueNumber,
            WorkOrderID,
            IssueDate,
            WarehouseID,
            IssuedByEmployeeID,
            Status
        FROM MaterialIssue
    """

    # --------------------------------------------------------
    # VIEW 17: MATERIAL ISSUE LINE
    # Issued quantity is not confirmed actual consumption.
    # --------------------------------------------------------

    sql["vw_mfg_material_issue_line"] = f"""
        SELECT
            l.MaterialIssueLineID,
            l.MaterialIssueID,
            h.WorkOrderID,
            h.IssueDate,
            h.Status AS IssueStatus,
            l.BOMLineID,
            l.LineNumber,
            l.ItemID,

            CAST(l.QuantityIssued AS REAL)
                AS QuantityIssued,

            {money("l.ExtendedStandardCost")}
                AS RecordedStandardCostMinor,

            b.BOMID,
            b.ComponentItemID AS BOMComponentItemID,

            CASE
                WHEN b.BOMLineID IS NOT NULL
                 AND l.ItemID = b.ComponentItemID
                THEN 1 ELSE 0
            END AS ComponentMatchesBOM,

            0 AS ActualConsumptionApproved

        FROM MaterialIssueLine l

        LEFT JOIN vw_mfg_material_issue_header h
            ON l.MaterialIssueID = h.MaterialIssueID

        LEFT JOIN vw_mfg_bom_component b
            ON l.BOMLineID = b.BOMLineID
    """

    # --------------------------------------------------------
    # VIEW 18: MATERIAL ISSUE BY COMPONENT
    # --------------------------------------------------------

    sql["vw_mfg_material_component"] = """
        SELECT
            WorkOrderID,
            ItemID,
            BOMLineID,
            COUNT(*) AS MaterialIssueLines,
            SUM(QuantityIssued)
                AS RecordedQuantityIssued,
            SUM(RecordedStandardCostMinor)
                AS RecordedStandardCostMinor,
            MIN(ComponentMatchesBOM)
                AS ComponentMatchesBOM,
            0 AS MaterialConsumptionEfficiencyApproved

        FROM vw_mfg_material_issue_line

        GROUP BY
            WorkOrderID,
            ItemID,
            BOMLineID
    """

    # --------------------------------------------------------
    # VIEW 19: WORK ORDER CLOSE
    # --------------------------------------------------------

    sql["vw_mfg_work_order_close"] = f"""
        SELECT
            WorkOrderCloseID,
            WorkOrderID,
            CloseDate,

            {money("MaterialVarianceAmount")}
                AS MaterialVarianceMinor,

            {money("DirectLaborVarianceAmount")}
                AS DirectLaborVarianceMinor,

            {money("OverheadVarianceAmount")}
                AS OverheadVarianceMinor,

            {money("ConversionVarianceAmount")}
                AS ConversionVarianceMinor,

            {money("TotalVarianceAmount")}
                AS TotalVarianceMinor,

            Status,
            ClosedByEmployeeID

        FROM WorkOrderClose
    """

    # --------------------------------------------------------
    # VIEW 20: STANDARD PRODUCTION COST
    # Aggregate completion costs once per work order.
    # Conversion cost is not added again to its components.
    # --------------------------------------------------------

    sql["vw_mfg_standard_cost"] = """
        WITH costs AS (
            SELECT
                WorkOrderID,
                ItemID,
                COUNT(*) AS CompletionLines,
                SUM(QuantityCompleted)
                    AS CompletedQuantity,
                SUM(MaterialCostMinor)
                    AS MaterialCostMinor,
                SUM(DirectLaborCostMinor)
                    AS DirectLaborCostMinor,
                SUM(VariableOverheadCostMinor)
                    AS VariableOverheadCostMinor,
                SUM(FixedOverheadCostMinor)
                    AS FixedOverheadCostMinor,
                SUM(ConversionCostMinor)
                    AS ConversionCostMinor,
                SUM(TotalCostMinor)
                    AS TotalCostMinor

            FROM vw_mfg_completion_line

            GROUP BY WorkOrderID, ItemID
        )
        SELECT
            w.WorkOrderID,
            w.ItemID,
            COALESCE(c.CompletionLines, 0)
                AS CompletionLines,
            c.CompletedQuantity,
            c.MaterialCostMinor,
            c.DirectLaborCostMinor,
            c.VariableOverheadCostMinor,
            c.FixedOverheadCostMinor,
            c.ConversionCostMinor,
            c.TotalCostMinor,

            CASE
                WHEN c.CompletedQuantity > 0
                THEN c.TotalCostMinor * 1.0
                    / c.CompletedQuantity
            END AS StandardCostPerUnitMinor,

            0 AS FinancialIntegrationApproved

        FROM vw_mfg_work_order w

        LEFT JOIN costs c
            ON w.WorkOrderID = c.WorkOrderID
           AND w.ItemID = c.ItemID
    """

    # --------------------------------------------------------
    # VIEW 21: MANUFACTURING COST VARIANCE
    # No favourable/unfavourable interpretation.
    # --------------------------------------------------------

    sql["vw_mfg_cost_variance"] = """
        SELECT
            *,

            DirectLaborVarianceMinor
                + OverheadVarianceMinor
                AS CalculatedConversionVarianceMinor,

            MaterialVarianceMinor
                + ConversionVarianceMinor
                AS CalculatedTotalVarianceMinor,

            ConversionVarianceMinor
                - DirectLaborVarianceMinor
                - OverheadVarianceMinor
                AS ConversionEquationDifferenceMinor,

            TotalVarianceMinor
                - MaterialVarianceMinor
                - ConversionVarianceMinor
                AS TotalEquationDifferenceMinor,

            0 AS VarianceSignApproved

        FROM vw_mfg_work_order_close
    """

    # --------------------------------------------------------
    # VIEW 22: ITEM PRODUCTION PERFORMANCE
    # Quantity aggregation is restricted to each item.
    # --------------------------------------------------------

    sql["vw_mfg_item_performance"] = """
        SELECT
            a.ItemID,
            COUNT(*) AS WorkOrders,

            SUM(
                CASE WHEN a.PlannedQuantity > 0
                THEN 1 ELSE 0 END
            ) AS EligibleWorkOrders,

            SUM(
                CASE WHEN a.PlannedQuantity > 0
                THEN a.PlannedQuantity END
            ) AS PlannedQuantity,

            SUM(
                CASE WHEN a.PlannedQuantity > 0
                THEN a.RecordedCompletedQuantity END
            ) AS RecordedCompletedQuantity,

            SUM(a.MeetsPlannedQuantity)
                AS FullyProducedOrders,

            SUM(
                CASE WHEN a.QuantityStatus = 'PARTIAL'
                THEN 1 ELSE 0 END
            ) AS PartialOrders,

            SUM(
                CASE WHEN a.QuantityStatus = 'NO_COMPLETION'
                THEN 1 ELSE 0 END
            ) AS NoCompletionOrders,

            CASE
                WHEN SUM(
                    CASE WHEN a.PlannedQuantity > 0
                    THEN a.PlannedQuantity END
                ) > 0

                THEN 100.0 * SUM(
                    CASE WHEN a.PlannedQuantity > 0
                    THEN a.RecordedCompletedQuantity END
                ) / SUM(
                    CASE WHEN a.PlannedQuantity > 0
                    THEN a.PlannedQuantity END
                )
            END AS ProductionAttainmentPct,

            SUM(s.ScheduleEligible)
                AS ScheduleEligibleOrders,

            SUM(s.OnTimeCompletion)
                AS OnTimeCompletedOrders,

            CASE
                WHEN SUM(s.ScheduleEligible) > 0
                THEN 100.0 * SUM(s.OnTimeCompletion)
                    / SUM(s.ScheduleEligible)
            END AS OnTimeCompletionPct

        FROM vw_mfg_production_attainment a

        LEFT JOIN vw_mfg_schedule_performance s
            ON a.WorkOrderID = s.WorkOrderID

        GROUP BY a.ItemID
    """

    # --------------------------------------------------------
    # VIEW 23: MONTHLY MANUFACTURING PERFORMANCE
    # Separate release, completion and cost-event date roles.
    # Do not aggregate quantities across different items.
    # --------------------------------------------------------

    sql["vw_mfg_monthly_performance"] = """
        WITH releases AS (
            SELECT
                strftime('%Y-%m', ReleasedDate)
                    AS Period,
                COUNT(*) AS ReleasedWorkOrders
            FROM vw_mfg_work_order
            WHERE date(ReleasedDate) IS NOT NULL
            GROUP BY strftime('%Y-%m', ReleasedDate)
        ),
        completion AS (
            SELECT
                strftime('%Y-%m', CompletedDate)
                    AS Period,
                COUNT(*) AS RecordedCompletedOrders,
                SUM(ScheduleEligible)
                    AS ScheduleEligibleOrders,
                SUM(OnTimeCompletion)
                    AS OnTimeCompletedOrders,
                SUM(ProductionCycleDays)
                    AS ProductionCycleDaysTotal,
                COUNT(ProductionCycleDays)
                    AS ProductionCycleEligibleOrders
            FROM vw_mfg_schedule_performance
            WHERE date(CompletedDate) IS NOT NULL
            GROUP BY strftime('%Y-%m', CompletedDate)
        ),
        costs AS (
            SELECT
                strftime('%Y-%m', CompletionDate)
                    AS Period,
                COUNT(*) AS CompletionLines,
                SUM(MaterialCostMinor)
                    AS MaterialCostMinor,
                SUM(DirectLaborCostMinor)
                    AS DirectLaborCostMinor,
                SUM(VariableOverheadCostMinor)
                    AS VariableOverheadCostMinor,
                SUM(FixedOverheadCostMinor)
                    AS FixedOverheadCostMinor,
                SUM(TotalCostMinor)
                    AS TotalCostMinor
            FROM vw_mfg_completion_line
            WHERE date(CompletionDate) IS NOT NULL
            GROUP BY strftime('%Y-%m', CompletionDate)
        ),
        periods AS (
            SELECT Period FROM releases
            UNION
            SELECT Period FROM completion
            UNION
            SELECT Period FROM costs
        )
        SELECT
            CAST(substr(p.Period, 1, 4) AS INTEGER)
                AS CalendarYear,

            CAST(substr(p.Period, 6, 2) AS INTEGER)
                AS CalendarMonth,

            p.Period,

            COALESCE(r.ReleasedWorkOrders, 0)
                AS ReleasedWorkOrders,

            COALESCE(c.RecordedCompletedOrders, 0)
                AS RecordedCompletedOrders,

            COALESCE(c.ScheduleEligibleOrders, 0)
                AS ScheduleEligibleOrders,

            COALESCE(c.OnTimeCompletedOrders, 0)
                AS OnTimeCompletedOrders,

            CASE
                WHEN c.ScheduleEligibleOrders > 0
                THEN 100.0 * c.OnTimeCompletedOrders
                    / c.ScheduleEligibleOrders
            END AS OnTimeCompletionPct,

            c.ProductionCycleDaysTotal,

            COALESCE(c.ProductionCycleEligibleOrders, 0)
                AS ProductionCycleEligibleOrders,

            CASE
                WHEN c.ProductionCycleEligibleOrders > 0
                THEN c.ProductionCycleDaysTotal
                    / c.ProductionCycleEligibleOrders
            END AS AverageProductionCycleDays,

            COALESCE(k.CompletionLines, 0)
                AS CompletionLines,

            k.MaterialCostMinor,
            k.DirectLaborCostMinor,
            k.VariableOverheadCostMinor,
            k.FixedOverheadCostMinor,
            k.TotalCostMinor

        FROM periods p

        LEFT JOIN releases r
            ON p.Period = r.Period

        LEFT JOIN completion c
            ON p.Period = c.Period

        LEFT JOIN costs k
            ON p.Period = k.Period
    """

    # --------------------------------------------------------
    # VIEW 24: WORK CENTRE PERFORMANCE
    # Capacity and operation measures are separately aggregated.
    # --------------------------------------------------------

    sql["vw_mfg_work_center_performance"] = """
        WITH capacity AS (
            SELECT
                WorkCenterID,
                COUNT(*) AS CalendarScheduleDays,
                SUM(CapacityEligible)
                    AS EligibleDays,

                SUM(
                    CASE WHEN CapacityEligible = 1
                    THEN AvailableHours END
                ) AS AvailableHours,

                SUM(
                    CASE WHEN CapacityEligible = 1
                    THEN ScheduledHours END
                ) AS ScheduledHours,

                SUM(Overloaded) AS OverloadedDays,
                SUM(OverloadHours) AS OverloadHours

            FROM vw_mfg_daily_capacity
            GROUP BY WorkCenterID
        ),
        operations AS (
            SELECT
                WorkCenterID,
                COUNT(*) AS ProductionOperations,
                SUM(ScheduleEligible)
                    AS ScheduleEligibleOperations,
                SUM(OnTimeOperation)
                    AS OnTimeOperations
            FROM vw_mfg_operation
            GROUP BY WorkCenterID
        )
        SELECT
            w.WorkCenterID,
            w.WorkCenterCode,
            w.WorkCenterName,
            c.CalendarScheduleDays,
            c.EligibleDays,
            c.AvailableHours,
            c.ScheduledHours,
            c.OverloadedDays,
            c.OverloadHours,

            CASE
                WHEN c.AvailableHours > 0
                THEN 100.0 * c.ScheduledHours
                    / c.AvailableHours
            END AS ScheduledLoadPct,

            CASE
                WHEN c.EligibleDays > 0
                THEN 100.0 * c.OverloadedDays
                    / c.EligibleDays
            END AS OverloadDayPct,

            o.ProductionOperations,
            o.ScheduleEligibleOperations,
            o.OnTimeOperations,

            CASE
                WHEN o.ScheduleEligibleOperations > 0
                THEN 100.0 * o.OnTimeOperations
                    / o.ScheduleEligibleOperations
            END AS OnTimeOperationPct,

            0 AS ActualUtilisationApproved

        FROM vw_mfg_work_center w

        LEFT JOIN capacity c
            ON w.WorkCenterID = c.WorkCenterID

        LEFT JOIN operations o
            ON w.WorkCenterID = o.WorkCenterID
    """

    return sql


# ============================================================
# 9. IMPLEMENTATION PLAN AND DEPENDENCY VALIDATION
# ============================================================

def validate_dependencies(sql, tables, existing_views):

    section("SQL IMPLEMENTATION PLAN AND DEPENDENCIES")

    plan = read_csv(VIEW_PLAN)

    dependencies = read_csv(
        DEPENDENCY_REGISTER
    )

    require(
        "24 certified view specifications available",
        len(plan) == 24
    )

    require(
        "40 certified dependencies available",
        len(dependencies) == 40
    )

    require(
        "24 SQL definitions prepared",
        set(sql) == set(EXPECTED_VIEWS)
    )

    expected = defaultdict(set)

    for row in dependencies:

        name = field(
            row,
            "View_Name",
            "Dependent_View",
            "Target_View",
            "View"
        )

        dependency = field(
            row,
            "Dependency",
            "Dependency_Name",
            "Dependency_Object",
            "Source_Object",
            "Source_Name",
            "Depends_On",
            "Depends_On_Object",
            "Source_Table_Or_View",
            "Dependency_Table_Or_View"
        )

        expected[name].add(dependency)

    require(
        "40 unique planned dependencies",
        sum(map(len, expected.values())) == 40
    )

    all_objects = (
        set(tables)
        | set(existing_views)
        | set(sql)
    )

    # This static check is deliberately limited to the
    # authored SQL package's simple FROM/JOIN identifiers.
    # It is not a general-purpose SQL parser.

    canonical = {
        name.lower(): name
        for name in all_objects
    }

    actual = {}

    rows = []

    for name, definition in sql.items():

        references = re.findall(
            r"\b(?:FROM|JOIN)\s+"
            r'(?:"([^"]+)"|([A-Za-z_][A-Za-z0-9_]*))',
            definition,
            flags=re.IGNORECASE
        )

        objects = set()

        for quoted, unquoted in references:

            identifier = quoted or unquoted

            if identifier.lower() in canonical:

                objects.add(
                    canonical[identifier.lower()]
                )

        actual[name] = objects

        missing = expected[name] - objects

        additional = objects - expected[name]

        for dependency in sorted(
            expected[name] | objects
        ):

            rows.append({
                "View_Name": name,
                "Dependency": dependency,
                "Planned": dependency in expected[name],
                "Detected_In_SQL": dependency in objects,
                "Status":
                    "MATCH"
                    if dependency in expected[name]
                    and dependency in objects
                    else "REVIEW"
            })

        if missing or additional:

            review(
                "Dependency reconciliation",
                f"{name}: dependency contract differs",
                f"Missing={sorted(missing)}; "
                f"Additional={sorted(additional)}"
            )

    save_report(
        "dependencies",
        rows
    )

    differences = sum(
        len(expected[name] ^ actual[name])
        for name in sql
    )

    metric(
        "Planned_View_Dependencies",
        40
    )

    metric(
        "Detected_View_Dependencies",
        sum(map(len, actual.values()))
    )

    metric(
        "Dependency_Contract_Differences",
        differences
    )

    require(
        "SQL dependencies match certified contract",
        differences == 0
    )

    ordered = sorted(
        plan,
        key=lambda row: int(
            field(row, "Implementation_Sequence")
        )
    )

    names = [
        field(row, "View_Name")
        for row in ordered
    ]

    require(
        "All 24 planned view names reconciled",
        len(names) == 24
        and set(names) == set(sql)
    )

    available = set(tables) | set(existing_views)

    for row in ordered:

        name = field(row, "View_Name")

        expected_rows = int(
            Decimal(field(row, "Expected_Rows"))
        )

        require(
            f"{name}: expected population preserved",
            expected_rows == EXPECTED_VIEWS[name]
        )

        require(
            f"{name}: dependencies available in sequence",
            actual[name].issubset(available)
        )

        available.add(name)

    return names


# ============================================================
# 10. SQL PACKAGE GENERATION
# ============================================================

def save_sql_package(sql, names):

    section("MANUFACTURING SQL PACKAGE GENERATION")

    statements = [
        "-- ENTERPRISE BUSINESS HEALTH INTELLIGENCE",
        "-- Manufacturing analytical SQL package",
        f"-- Preflight run: {RUN_ID}",
        "-- Business KPI approval: NOT COMPLETED",
        "-- Reporting currency: NOT CONFIRMED",
        "-- Execute only through controlled Script 33B2.",
        "",
        "BEGIN TRANSACTION;",
        ""
    ]

    for index, name in enumerate(names, start=1):

        statements.extend([
            f"-- VIEW {index:02d}: {name}",
            f"CREATE VIEW {q(name)} AS",
            sql[name].strip() + ";",
            ""
        ])

    statements.append("COMMIT;")

    package = "\n".join(statements) + "\n"

    path = ARCHIVE / OUTPUTS["sql_package"]

    path.write_text(
        package,
        encoding="utf-8"
    )

    REPORTS[path.name] = path

    metric(
        "SQL_Package_SHA256",
        sha256(path)
    )

    return path


# ============================================================
# 11. ISOLATED DATABASE TESTING
# ============================================================

def create_test_database():

    section("ISOLATED TEST DATABASE CREATION")

    require(
        "Test database does not exist",
        not TEST_DB.exists()
    )

    shutil.copy2(
        MANUFACTURING_DB,
        TEST_DB
    )

    require(
        "Test database matches certified development database",
        sha256(TEST_DB)
        == DB_BEFORE["Manufacturing Development"]
    )

    require(
        "Manufacturing development database unchanged",
        sha256(MANUFACTURING_DB)
        == DB_BEFORE["Manufacturing Development"]
    )


def install_test_views(connection, sql, names):

    section("TEMPORARY SQL VIEW IMPLEMENTATION")

    # Restrict the SQLite authorizer to read operations,
    # view creation and the SQLite catalog writes needed
    # to register views.

    allowed_actions = {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION,
        sqlite3.SQLITE_CREATE_VIEW,
        sqlite3.SQLITE_TRANSACTION,
        sqlite3.SQLITE_RECURSIVE
    }

    catalog_actions = {
        sqlite3.SQLITE_INSERT,
        sqlite3.SQLITE_UPDATE,
        sqlite3.SQLITE_DELETE
    }

    def authorizer(action, arg1, arg2, db, trigger):

        if action in allowed_actions:

            return sqlite3.SQLITE_OK

        if (
            action in catalog_actions
            and arg1 in (
                "sqlite_master",
                "sqlite_schema"
            )
        ):

            return sqlite3.SQLITE_OK

        return sqlite3.SQLITE_DENY

    connection.set_authorizer(authorizer)

    try:

        connection.execute("BEGIN")

        for name in names:

            connection.execute(
                f"CREATE VIEW {q(name)} AS "
                + sql[name].strip()
            )

            # Force SQLite to resolve output columns,
            # expressions and dependencies.

            connection.execute(
                f"SELECT * FROM {q(name)} LIMIT 0"
            )

            require(
                f"{name}: SQL compiles successfully",
                True
            )

        connection.commit()

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.set_authorizer(None)

    connection.execute(
        "PRAGMA query_only = ON"
    )

    require(
        "Test database read-only query protection enabled",
        scalar(connection, "PRAGMA query_only") == 1
    )

    require(
        "72 analytical views available in test database",
        scalar(
            connection,
            """
            SELECT COUNT(*)
            FROM sqlite_master
            WHERE type = 'view'
            """
        ) == 72
    )


# ============================================================
# 12. VIEW POPULATION AND OUTPUT COLUMN VALIDATION
# ============================================================

def validate_views(connection, names):

    section("VIEW POPULATION AND COLUMN VALIDATION")

    view_rows = []
    column_rows = []
    key_rows = []

    total_rows = 0
    total_columns = 0

    for name in names:

        population = count_rows(
            connection,
            name
        )

        expected = EXPECTED_VIEWS[name]

        columns = connection.execute(
            f"PRAGMA table_info({q(name)})"
        ).fetchall()

        names_found = [
            column[1]
            for column in columns
        ]

        require(
            f"{name}: output columns available",
            bool(columns)
        )

        require(
            f"{name}: unique output column names",
            len(set(names_found)) == len(names_found)
        )

        keys = EXPECTED_KEYS[name]

        require(
            f"{name}: all key columns available",
            set(keys).issubset(names_found)
        )

        key_expression = ", ".join(
            q(key)
            for key in keys
        )

        null_condition = " OR ".join(
            f"{q(key)} IS NULL "
            f"OR TRIM(CAST({q(key)} AS TEXT)) = ''"
            for key in keys
        )

        null_keys = scalar(
            connection,
            f"""
            SELECT COUNT(*)
            FROM {q(name)}
            WHERE {null_condition}
            """
        )

        duplicate_groups = scalar(
            connection,
            f"""
            SELECT COUNT(*)
            FROM (
                SELECT {key_expression}
                FROM {q(name)}
                GROUP BY {key_expression}
                HAVING COUNT(*) > 1
            )
            """
        )

        key_rows.append({
            "View_Name": name,
            "Analytical_Key": "|".join(keys),
            "Rows": population,
            "Null_Or_Blank_Keys": null_keys,
            "Duplicate_Key_Groups": duplicate_groups,
            "Status":
                "PASS"
                if null_keys == 0
                and duplicate_groups == 0
                else "FAIL"
        })

        view_rows.append({
            "View_Name": name,
            "Expected_Rows": expected,
            "Actual_Rows": population,
            "Row_Difference": population - expected,
            "Output_Columns": len(columns),
            "Status":
                "PASS"
                if population == expected
                else "FAIL"
        })

        for column in columns:

            column_name = column[1]

            column_rows.append({
                "View_Name": name,
                "Column_Position": column[0] + 1,
                "Column_Name": column_name,
                "SQLite_Declared_Type": column[2],
                "Analytical_Key":
                    column_name in keys,
                "Minor_Unit_Field":
                    column_name.endswith("Minor")
            })

        total_rows += population
        total_columns += len(columns)

        log(
            f"{name}: "
            f"{population:,} rows; "
            f"{len(columns)} columns; "
            f"{duplicate_groups} duplicate key groups; "
            f"{null_keys} null keys"
        )

    # Save complete diagnostic evidence before stopping
    # on any population or analytical-key differences.

    save_report(
        "view_validation",
        view_rows
    )

    save_report(
        "columns",
        column_rows
    )

    save_report(
        "keys",
        key_rows
    )

    for row in view_rows:

        require(
            f"{row['View_Name']}: expected row count",
            row["Status"] == "PASS",
            f"Expected={row['Expected_Rows']}; "
            f"Actual={row['Actual_Rows']}"
        )

    for row in key_rows:

        require(
            f"{row['View_Name']}: analytical key validated",
            row["Status"] == "PASS",
            f"Null={row['Null_Or_Blank_Keys']}; "
            f"Duplicates={row['Duplicate_Key_Groups']}"
        )

    require(
        "Total manufacturing analytical population reconciled",
        total_rows == 444252,
        f"Actual={total_rows}"
    )

    metric(
        "Manufacturing_SQL_Views_Tested",
        len(names)
    )

    metric(
        "Manufacturing_View_Rows",
        total_rows
    )

    metric(
        "Manufacturing_Output_Columns",
        total_columns
    )

    metric(
        "Manufacturing_Analytical_Keys_Validated",
        len(key_rows)
    )


# ============================================================
# 13. HISTORICAL BENCHMARK RECONCILIATION
# ============================================================

def validate_benchmarks(connection):

    section("MANUFACTURING BENCHMARK RECONCILIATION")

    tests = [

        (
            "Work orders",
            "SELECT COUNT(*) FROM vw_mfg_work_order",
            13668,
            0
        ),

        (
            "Fully produced orders",
            """
            SELECT SUM(MeetsPlannedQuantity)
            FROM vw_mfg_production_attainment
            """,
            13083,
            0
        ),

        (
            "Partially produced orders",
            """
            SELECT COUNT(*)
            FROM vw_mfg_production_attainment
            WHERE QuantityStatus = 'PARTIAL'
            """,
            27,
            0
        ),

        (
            "Orders with no completion",
            """
            SELECT COUNT(*)
            FROM vw_mfg_production_attainment
            WHERE QuantityStatus = 'NO_COMPLETION'
            """,
            558,
            0
        ),

        (
            "Orders meeting planned quantity percentage",
            """
            SELECT
                100.0 * SUM(MeetsPlannedQuantity)
                / COUNT(*)
            FROM vw_mfg_production_attainment
            """,
            95.719930,
            0.000001
        ),

        (
            "Schedule eligible orders",
            """
            SELECT SUM(ScheduleEligible)
            FROM vw_mfg_schedule_performance
            """,
            13082,
            0
        ),

        (
            "On-time completed orders",
            """
            SELECT SUM(OnTimeCompletion)
            FROM vw_mfg_schedule_performance
            """,
            4614,
            0
        ),

        (
            "Late completed orders",
            """
            SELECT COUNT(*)
            FROM vw_mfg_schedule_performance
            WHERE ScheduleStatus = 'LATE'
            """,
            8468,
            0
        ),

        (
            "On-time production completion percentage",
            """
            SELECT
                100.0 * SUM(OnTimeCompletion)
                / SUM(ScheduleEligible)
            FROM vw_mfg_schedule_performance
            """,
            35.269836,
            0.000001
        ),

        (
            "Average production cycle days",
            """
            SELECT AVG(ProductionCycleDays)
            FROM vw_mfg_schedule_performance
            """,
            28.066580,
            0.000001
        ),

        (
            "Negative production cycles",
            """
            SELECT COUNT(*)
            FROM vw_mfg_schedule_performance
            WHERE RawProductionCycleDays < 0
            """,
            1,
            0
        ),

        (
            "Recorded regular hours",
            """
            SELECT SUM(RegularHours)
            FROM vw_mfg_labor_entry
            """,
            280013.66,
            0.0001
        ),

        (
            "Recorded overtime hours",
            """
            SELECT SUM(OvertimeHours)
            FROM vw_mfg_labor_entry
            """,
            47171.64,
            0.0001
        ),

        (
            "Recorded labour cost minor units",
            """
            SELECT SUM(RecordedLaborCostMinor)
            FROM vw_mfg_labor_entry
            """,
            917640449,
            0
        ),

        (
            "Unassigned labour entries",
            """
            SELECT COUNT(*)
            FROM vw_mfg_labor_entry
            WHERE WorkOrderAssignment = 'UNASSIGNED'
            """,
            17742,
            0
        ),

        (
            "Incomplete labour hours",
            """
            SELECT COUNT(*)
            FROM vw_mfg_labor_entry
            WHERE TotalHours IS NULL
            """,
            0,
            0
        ),

        (
            "Recorded overtime share percentage",
            """
            SELECT
                100.0 * SUM(OvertimeHours)
                / SUM(TotalHours)
            FROM vw_mfg_labor_entry
            """,
            14.417408,
            0.000001
        ),

        (
            "Capacity eligible centre days",
            """
            SELECT SUM(CapacityEligible)
            FROM vw_mfg_daily_capacity
            """,
            5900,
            0
        ),

        (
            "Overloaded work centre days",
            """
            SELECT SUM(Overloaded)
            FROM vw_mfg_daily_capacity
            """,
            6,
            0
        ),

        (
            "Available capacity hours",
            """
            SELECT SUM(AvailableHours)
            FROM vw_mfg_daily_capacity
            WHERE CapacityEligible = 1
            """,
            415760.74,
            0.0001
        ),

        (
            "Scheduled load hours",
            """
            SELECT SUM(ScheduledHours)
            FROM vw_mfg_daily_capacity
            WHERE CapacityEligible = 1
            """,
            234769.69,
            0.0001
        ),

        (
            "Scheduled capacity loading percentage",
            """
            SELECT
                100.0 * SUM(ScheduledHours)
                / SUM(AvailableHours)
            FROM vw_mfg_daily_capacity
            WHERE CapacityEligible = 1
            """,
            56.467499,
            0.000001
        ),

        (
            "Production operations",
            "SELECT COUNT(*) FROM vw_mfg_operation",
            50969,
            0
        ),

        (
            "Schedule eligible operations",
            """
            SELECT SUM(ScheduleEligible)
            FROM vw_mfg_operation
            """,
            48933,
            0
        ),

        (
            "On-time operations",
            """
            SELECT SUM(OnTimeOperation)
            FROM vw_mfg_operation
            """,
            5481,
            0
        ),

        (
            "On-time operation percentage",
            """
            SELECT
                100.0 * SUM(OnTimeOperation)
                / SUM(ScheduleEligible)
            FROM vw_mfg_operation
            """,
            11.201030,
            0.000001
        ),

        (
            "Material issue lines",
            """
            SELECT COUNT(*)
            FROM vw_mfg_material_issue_line
            """,
            70126,
            0
        ),

        (
            "Recorded material issue cost minor units",
            """
            SELECT SUM(RecordedStandardCostMinor)
            FROM vw_mfg_material_issue_line
            """,
            3072719133,
            0
        ),

        (
            "Completion material cost minor units",
            """
            SELECT SUM(MaterialCostMinor)
            FROM vw_mfg_completion_line
            """,
            3034089187,
            0
        ),

        (
            "Completion direct labour cost minor units",
            """
            SELECT SUM(DirectLaborCostMinor)
            FROM vw_mfg_completion_line
            """,
            582615211,
            0
        ),

        (
            "Completion variable overhead minor units",
            """
            SELECT SUM(VariableOverheadCostMinor)
            FROM vw_mfg_completion_line
            """,
            221531166,
            0
        ),

        (
            "Completion fixed overhead minor units",
            """
            SELECT SUM(FixedOverheadCostMinor)
            FROM vw_mfg_completion_line
            """,
            171695739,
            0
        ),

        (
            "Recorded standard production cost minor units",
            """
            SELECT SUM(TotalCostMinor)
            FROM vw_mfg_completion_line
            """,
            4009931303,
            0
        ),

        (
            "Work order close records",
            """
            SELECT COUNT(*)
            FROM vw_mfg_work_order_close
            """,
            12998,
            0
        ),

        (
            "Recorded total variance minor units",
            """
            SELECT SUM(TotalVarianceMinor)
            FROM vw_mfg_cost_variance
            """,
            542463852,
            0
        ),

        (
            "Conversion variance equation differences",
            """
            SELECT COUNT(*)
            FROM vw_mfg_cost_variance
            WHERE ConversionEquationDifferenceMinor <> 0
            """,
            0,
            0
        ),

        (
            "Total variance equation differences",
            """
            SELECT COUNT(*)
            FROM vw_mfg_cost_variance
            WHERE TotalEquationDifferenceMinor <> 0
            """,
            0,
            0
        ),

        (
            "Production items assessed",
            """
            SELECT COUNT(*)
            FROM vw_mfg_item_performance
            """,
            83,
            0
        )
    ]

    rows = []

    for name, query, expected, tolerance in tests:

        actual = scalar(
            connection,
            query
        )

        difference = (
            abs(
                Decimal(str(actual))
                - Decimal(str(expected))
            )
            if actual is not None
            else None
        )

        passed = (
            difference is not None
            and difference <= Decimal(str(tolerance))
        )

        rows.append({
            "Benchmark": name,
            "Expected_Value": expected,
            "Actual_Value": actual,
            "Absolute_Difference": difference,
            "Tolerance": tolerance,
            "Status": "PASS" if passed else "FAIL"
        })

        log(
            f"{name}: expected={expected}; "
            f"actual={actual}; "
            f"status={'PASS' if passed else 'FAIL'}"
        )

    save_report(
        "benchmarks",
        rows
    )

    for row in rows:

        require(
            f"Benchmark: {row['Benchmark']}",
            row["Status"] == "PASS",
            f"Expected={row['Expected_Value']}; "
            f"Actual={row['Actual_Value']}"
        )

    metric(
        "Manufacturing_Benchmarks_Assessed",
        len(rows)
    )

    metric(
        "Manufacturing_Benchmarks_Passed",
        len(rows)
    )


# ============================================================
# 14. AGGREGATION AND FANOUT SAFETY
# ============================================================

def validate_aggregation(connection):

    section("AGGREGATION AND FANOUT SAFETY")

    standards = read_csv(
        AGGREGATION_REGISTER
    )

    require(
        "28 historical aggregation standards preserved",
        len(standards) == 28
    )

    tests = [

        (
            "Completion cost preserved at work-order grain",
            """
            SELECT SUM(TotalCostMinor)
            FROM vw_mfg_completion_line
            """,
            """
            SELECT SUM(TotalCostMinor)
            FROM vw_mfg_standard_cost
            """
        ),

        (
            "Material cost preserved at component grain",
            """
            SELECT SUM(RecordedStandardCostMinor)
            FROM vw_mfg_material_issue_line
            """,
            """
            SELECT SUM(RecordedStandardCostMinor)
            FROM vw_mfg_material_component
            """
        ),

        (
            "Material issue line population preserved",
            """
            SELECT COUNT(*)
            FROM vw_mfg_material_issue_line
            """,
            """
            SELECT SUM(MaterialIssueLines)
            FROM vw_mfg_material_component
            """
        ),

        (
            "Assigned labour cost preserved",
            """
            SELECT SUM(RecordedLaborCostMinor)
            FROM vw_mfg_labor_entry
            WHERE WorkOrderAssignment = 'ASSIGNED'
            """,
            """
            SELECT SUM(RecordedLaborCostMinor)
            FROM vw_mfg_labor_order
            """
        ),

        (
            "Assigned labour entry population preserved",
            """
            SELECT COUNT(*)
            FROM vw_mfg_labor_entry
            WHERE WorkOrderAssignment = 'ASSIGNED'
            """,
            """
            SELECT SUM(LaborEntries)
            FROM vw_mfg_labor_order
            """
        ),

        (
            "Work orders preserved in item aggregation",
            """
            SELECT COUNT(*)
            FROM vw_mfg_work_order
            """,
            """
            SELECT SUM(WorkOrders)
            FROM vw_mfg_item_performance
            """
        ),

        (
            "Operations preserved in work centre aggregation",
            """
            SELECT COUNT(*)
            FROM vw_mfg_operation
            """,
            """
            SELECT SUM(ProductionOperations)
            FROM vw_mfg_work_center_performance
            """
        ),

        (
            "Completion costs preserved in monthly aggregation",
            """
            SELECT SUM(TotalCostMinor)
            FROM vw_mfg_completion_line
            """,
            """
            SELECT SUM(TotalCostMinor)
            FROM vw_mfg_monthly_performance
            """
        ),

        (
            "Schedule eligible orders preserved by month",
            """
            SELECT SUM(ScheduleEligible)
            FROM vw_mfg_schedule_performance
            """,
            """
            SELECT SUM(ScheduleEligibleOrders)
            FROM vw_mfg_monthly_performance
            """
        ),

        (
            "On-time orders preserved by item",
            """
            SELECT SUM(OnTimeCompletion)
            FROM vw_mfg_schedule_performance
            """,
            """
            SELECT SUM(OnTimeCompletedOrders)
            FROM vw_mfg_item_performance
            """
        )
    ]

    rows = []

    for name, source_query, target_query in tests:

        source = scalar(
            connection,
            source_query
        )

        target = scalar(
            connection,
            target_query
        )

        rows.append({
            "Validation": name,
            "Source_Value": source,
            "Aggregated_Value": target,
            "Difference":
                target - source
                if source is not None
                and target is not None
                else None,
            "Status":
                "PASS"
                if source == target
                else "FAIL"
        })

    # Explicitly test the cost-component equation.
    # Conversion cost is not added to its constituents.

    component_differences = scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM vw_mfg_completion_line
        WHERE TotalCostMinor <>
              MaterialCostMinor
            + DirectLaborCostMinor
            + VariableOverheadCostMinor
            + FixedOverheadCostMinor
        """
    )

    rows.append({
        "Validation": "Completion cost component equation",
        "Source_Value": 0,
        "Aggregated_Value": component_differences,
        "Difference": component_differences,
        "Status":
            "PASS"
            if component_differences == 0
            else "FAIL"
    })

    conversion_differences = scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM vw_mfg_completion_line
        WHERE ConversionCostMinor <>
              DirectLaborCostMinor
            + VariableOverheadCostMinor
            + FixedOverheadCostMinor
        """
    )

    rows.append({
        "Validation": "Supplemental conversion cost equation",
        "Source_Value": 0,
        "Aggregated_Value": conversion_differences,
        "Difference": conversion_differences,
        "Status":
            "PASS"
            if conversion_differences == 0
            else "FAIL"
    })

    save_report(
        "aggregation",
        rows
    )

    for row in rows:

        require(
            row["Validation"],
            row["Status"] == "PASS",
            f"Source={row['Source_Value']}; "
            f"Target={row['Aggregated_Value']}"
        )

    metric(
        "Aggregation_Reconciliation_Controls",
        len(rows)
    )

    metric(
        "Aggregation_Reconciliation_Differences",
        0
    )


# ============================================================
# 15. ORIGINAL DATABASE AND EVIDENCE PRESERVATION
# ============================================================

def verify_preservation():

    section("OPERATIONAL DATABASE PRESERVATION")

    rows = []

    for name, path in DATABASES.items():

        actual = sha256(path)

        DB_AFTER[name] = actual

        require(
            f"{name}: original checksum preserved",
            actual == DB_BEFORE[name]
        )

        require(
            f"{name}: no SQLite sidecars created",
            not sidecars(path)
        )

        rows.append({
            "Database": name,
            "Path": str(path),
            "SHA256_Before": DB_BEFORE[name],
            "SHA256_After": actual,
            "Unchanged": True,
            "Status": "PASS"
        })

    for path, expected in INPUT_HASHES.items():

        require(
            f"Historical evidence unchanged: {path.name}",
            sha256(path) == expected
        )

    save_report(
        "preservation",
        rows
    )

    metric(
        "Operational_Databases_Preserved",
        len(DB_AFTER)
    )

    metric(
        "Historical_Evidence_Files_Preserved",
        len(INPUT_HASHES)
    )


# ============================================================
# 16. BUSINESS GOVERNANCE
# ============================================================

def preserve_governance():

    section("BUSINESS GOVERNANCE CONTINUITY")

    review(
        "Labour-operation relationship",
        "Operation-level labour linkage remains unapproved.",
        "No operation-level labour cost or efficiency "
        "measure is implemented."
    )

    review(
        "Unassigned labour",
        "Unassigned labour is retained at entry grain.",
        "Excluded from assigned work-order aggregation."
    )

    review(
        "Production dates",
        "Negative production cycles remain in the source "
        "and are excluded from eligible calculations."
    )

    review(
        "BOM methodology",
        "Scrap factor and consumption efficiency remain "
        "unapproved."
    )

    review(
        "Manufacturing costs",
        "Recorded standard costs are not certified "
        "actual accounting expenses."
    )

    review(
        "Currency",
        "Integer hundredths are technical minor units.",
        "No reporting currency has been assumed."
    )

    review(
        "Variance interpretation",
        "Recorded variance signs are preserved without "
        "favourable or unfavourable classification."
    )

    review(
        "KPI continuity",
        "Original manufacturing KPI identifiers remain "
        "separate from candidate metric definitions."
    )

    review(
        "Capacity",
        "Scheduled capacity loading is not actual "
        "equipment or labour utilisation."
    )

    review(
        "Quantity aggregation",
        "Production and material quantities must not be "
        "summed across incompatible items or units."
    )

    review(
        "SQL validation scope",
        "Preflight does not replace independent "
        "source-to-view validation in Script 33C."
    )


# ============================================================
# 17. REPORT AND CERTIFICATE GENERATION
# ============================================================

def write_final_reports(status, error=None):

    successful = status == "PASSED"

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    save_report(
        "controls",
        CONTROLS,
        [
            "Run_ID",
            "Control_ID",
            "Control",
            "Status",
            "Details"
        ]
    )

    save_report(
        "reviews",
        REVIEWS,
        [
            "Run_ID",
            "Severity",
            "Area",
            "Description",
            "Details"
        ]
    )

    preserved = (
        len(DB_BEFORE) == 5
        and len(DB_AFTER) == 5
        and DB_BEFORE == DB_AFTER
        and all(
            not sidecars(path)
            for path in DATABASES.values()
        )
    )

    lines = [
        "=" * 78,
        "MANUFACTURING SQL IMPLEMENTATION PREFLIGHT",
        "STAGE 4.7.5.5 — SCRIPT 33B",
        "=" * 78,
        f"Run ID: {RUN_ID}",
        f"Previous Run ID: {PREVIOUS_RUN_ID}",
        f"Status: {status}",
        "",
        f"Validation Controls Assessed: {len(CONTROLS)}",
        f"Validation Controls Passed: {len(CONTROLS) - failed}",
        f"Validation Controls Failed: {failed}",
        f"Critical Exceptions: {0 if successful else 1}",
        f"Review Exceptions: {len(REVIEWS)}",
        "",
        "PREFLIGHT METRICS",
        "-" * 78
    ]

    for name, value in METRICS.items():

        lines.append(
            f"{name.replace('_', ' ')}: {value}"
        )

    lines.extend([
        "",
        "FINAL TECHNICAL STATUS",
        "-" * 78,
        f"Technical Validation Passed: {successful}",
        f"All Operational Databases Unchanged: {preserved}",
        "Permanent Manufacturing SQL Views Created: 0",
        "Operational Source Data Modifications: 0",
        "New Operational Foreign Keys Created: 0",
        "Business Metric Approval Completed: False",
        "Manufacturing KPIs Certified: 0",
        "Original KPI Mapping Approved: False",
        "Reporting Currency Confirmed: False",
        "Financial Integration Approved: False",
        f"Ready For Script 33B2: {successful}",
        "Ready For Production Promotion: False",
        f"Execution Time Seconds: "
        f"{time.perf_counter() - START:.2f}",
        f"Run Archive: {ARCHIVE}"
    ])

    if error is not None:

        lines.extend([
            "",
            "FAILURE DETAILS",
            str(error)
        ])

    lines.append("=" * 78)

    summary = "\n".join(lines) + "\n"

    summary_path = ARCHIVE / OUTPUTS["summary"]

    summary_path.write_text(
        summary,
        encoding="utf-8"
    )

    REPORTS[summary_path.name] = summary_path

    REPORTS[LOG_PATH.name] = LOG_PATH

    certificate = {
        "Run_ID": RUN_ID,
        "Script":
            "33B_manufacturing_sql_implementation_preflight.py",
        "Script_Version": "1.0",
        "Stage": "4.7.5.5",
        "Status": status,

        "Previous_Development_Setup_Run_ID":
            PREVIOUS_RUN_ID,

        "Technical_Validation_Passed":
            successful,

        "Evidence_Publication_Completed":
            successful,

        "All_Databases_Unchanged":
            preserved,

        "Validation_Controls_Assessed":
            len(CONTROLS),

        "Validation_Controls_Passed":
            len(CONTROLS) - failed,

        "Validation_Controls_Failed":
            failed,

        "Critical_Exceptions":
            0 if successful else 1,

        "Review_Exceptions":
            len(REVIEWS),

        "Database_SHA256_Before":
            DB_BEFORE,

        "Database_SHA256_After":
            DB_AFTER,

        "Input_Evidence_SHA256": {
            str(path): checksum
            for path, checksum in INPUT_HASHES.items()
        },

        "Validation_Report_SHA256": {
            name: sha256(path)
            for name, path in REPORTS.items()
            if path.is_file()
        },

        "Manufacturing_SQL_Preflight_Metrics":
            METRICS,

        "SQL_Package":
            OUTPUTS["sql_package"],

        "SQL_Package_SHA256":
            METRICS.get("SQL_Package_SHA256"),

        "Permanent_Manufacturing_SQL_Views_Created":
            0,

        "Source_Data_Modifications":
            0,

        "Business_Metric_Approval_Completed":
            False,

        "Manufacturing_KPIs_Certified":
            0,

        "Original_Enterprise_KPI_Mapping_Approved":
            False,

        "Enterprise_Reporting_Currency_Confirmed":
            False,

        "Financial_Integration_Approved":
            False,

        "Ready_For_Script_33B2":
            successful,

        "Ready_For_Production_Promotion":
            False,

        "Run_Archive":
            str(ARCHIVE)
    }

    certificate_path = (
        ARCHIVE / OUTPUTS["certificate"]
    )

    certificate_path.write_text(
        json.dumps(
            certificate,
            indent=4
        ),
        encoding="utf-8"
    )

    return summary, certificate_path


# ============================================================
# 18. EXCLUSIVE EVIDENCE PUBLICATION
# ============================================================

def exclusive_copy(source, destination):

    created = False

    try:

        with destination.open("xb") as target:

            created = True

            with source.open("rb") as original:

                shutil.copyfileobj(
                    original,
                    target,
                    length=1024 * 1024
                )

            target.flush()
            os.fsync(target.fileno())

        if sha256(source) != sha256(destination):

            raise RuntimeError(
                f"Publication checksum mismatch: "
                f"{destination}"
            )

    except Exception:

        if created and destination.exists():

            destination.unlink()

        raise


def publish_evidence(certificate_path):

    # Publish the certificate last.
    # Do not change the finalized execution log.

    for name, path in REPORTS.items():

        destination = VALIDATION_DIR / name

        exclusive_copy(
            path,
            destination
        )

        PUBLISHED.append(destination)

    destination = (
        VALIDATION_DIR / certificate_path.name
    )

    exclusive_copy(
        certificate_path,
        destination
    )

    PUBLISHED.append(destination)


# ============================================================
# 19. FAILURE HANDLING
# ============================================================

def handle_failure(error):

    log()
    log("CRITICAL PREFLIGHT FAILURE")
    log(traceback.format_exc())

    for path in reversed(PUBLISHED):

        if path.exists():

            path.unlink()

    PUBLISHED.clear()

    for name, path in DATABASES.items():

        if name in DB_BEFORE and path.is_file():

            try:

                DB_AFTER[name] = sha256(path)

                log(
                    f"{name}: preservation="
                    f"{DB_AFTER[name] == DB_BEFORE[name]}"
                )

            except Exception:

                log(
                    f"{name}: preservation could not "
                    "be verified."
                )

    summary, _ = write_final_reports(
        "FAILED",
        error
    )

    print(summary)

    print(
        "Failed-run evidence retained in:",
        ARCHIVE
    )

    print(
        "Do not proceed to Script 33B2."
    )


# ============================================================
# 20. MAIN EXECUTION
# ============================================================

def main():

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False
    )

    section(
        "ENTERPRISE BUSINESS HEALTH INTELLIGENCE"
    )

    log("Script 33B: Manufacturing SQL Preflight")
    log("Version: 1.0")
    log(f"Run ID: {RUN_ID}")
    log(f"Python: {sys.version.split()[0]}")
    log(f"SQLite: {sqlite3.sqlite_version}")

    try:

        validate_prerequisites()

        with closing(
            connect_readonly(MANUFACTURING_DB)
        ) as source:

            tables, existing_views = (
                validate_source_schema(source)
            )

            validate_monetary_precision(
                source
            )

        sql = build_sql_definitions()

        names = validate_dependencies(
            sql,
            tables,
            existing_views
        )

        save_sql_package(
            sql,
            names
        )

        create_test_database()

        with closing(
            sqlite3.connect(
                TEST_DB,
                timeout=60
            )
        ) as test:

            test.execute(
                "PRAGMA foreign_keys = ON"
            )

            install_test_views(
                test,
                sql,
                names
            )

            validate_views(
                test,
                names
            )

            validate_benchmarks(test)

            validate_aggregation(test)

            require(
                "Final test database integrity passed",
                test.execute(
                    "PRAGMA integrity_check"
                ).fetchall() == [("ok",)]
            )

            require(
                "Final test database foreign keys valid",
                not test.execute(
                    "PRAGMA foreign_key_check"
                ).fetchall()
            )

            require(
                "Test database source table count unchanged",
                scalar(
                    test,
                    """
                    SELECT COUNT(*)
                    FROM sqlite_master
                    WHERE type = 'table'
                      AND name NOT LIKE 'sqlite_%'
                    """
                ) == 85
            )

        preserve_governance()

        verify_preservation()

        metric(
            "Temporary_Manufacturing_Views_Created",
            24
        )

        metric(
            "Projected_Enterprise_SQL_Views",
            72
        )

        metric(
            "Permanent_Manufacturing_Views_Created",
            0
        )

        metric(
            "Source_Data_Modifications",
            0
        )

        # The test database is retained in the archive
        # for inspection. It is never promoted.

        log(
            "Isolated test database retained in run archive."
        )

        log(
            "All preflight controls completed."
        )

        log(
            "Finalizing evidence and certificate."
        )

        summary, certificate_path = (
            write_final_reports("PASSED")
        )

        publish_evidence(
            certificate_path
        )

        print()
        print(summary)

        print(
            "Ready for controlled Script 33B2."
        )

        return 0

    except Exception as error:

        handle_failure(error)

        return 1


if __name__ == "__main__":

    sys.exit(main())
