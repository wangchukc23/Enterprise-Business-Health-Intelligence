
"""
=======================================================================
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
=======================================================================
Script: 49A4_service_hr_transformation_resolution.py
Version: 1.0
Department: Service Management

Purpose:
    Authenticate Script 49A3 investigation evidence.
    Resolve HR numerical representation discrepancies.
    Validate source-to-view numerical equivalence.
    Independently validate derived recorded service hours.
    Preserve existing databases, evidence and SQL definitions.

Dependencies: Python standard library.
Database execution mode: Strictly read-only.
=======================================================================
"""

from pathlib import Path
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from collections import Counter
import hashlib
import sqlite3
import json
import math
import os
import time
import traceback


# =====================================================================
# 1. CONFIGURATION
# =====================================================================

SCRIPT = "49A4"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DB_ROOT = ROOT / "04_SQL" / "Database"
BACKUPS = DB_ROOT / "Backups"

PRODUCTION = DB_ROOT / "enterprise_business_health.db"

PRODUCTION_SHA256 = (
    "2267A169252079702BE02C02DAF7230C5"
    "B66EC13FF7CA65580AA2C8BC6638A81"
)

PREVIOUS_RUN_ID = "20261213_130834_273435"

PREVIOUS_ARCHIVE = (
    BACKUPS
    / "Service_Management_Exception_Resolution_Runs"
    / PREVIOUS_RUN_ID
)

PREVIOUS_SUMMARY = (
    PREVIOUS_ARCHIVE
    / "1074_service_exception_resolution_summary.json"
)

PREVIOUS_SHA256 = (
    "2EEACB0BB879E62A3E0E3B20C0597A8D"
    "1ED300D1D13297C92ACCBE88100CE6A4"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    BACKUPS
    / "Service_HR_Transformation_Resolution_Runs"
    / RUN_ID
)

LOCK = BACKUPS / "49A4_service_hr_transformation.lock"

SPECIFICATIONS = {
    "vw_hr_service_assignment": {
        "Table": "ServiceEngagementAssignment",
        "Key": "ServiceEngagementAssignmentID",
        "Rows": 561,
        "Columns": ["AssignedHours"],
    },
    "vw_hr_service_labor": {
        "Table": "ServiceTimeEntry",
        "Key": "ServiceTimeEntryID",
        "Rows": 2872,
        "Columns": ["BillableHours", "NonBillableHours"],
    },
}

EXPECTED_TOTALS = {
    "AssignedHours": 1964454,
    "BillableHours": 1962749,
    "NonBillableHours": 96624,
    "RecordedServiceHours": 2059373,
}


# =====================================================================
# 2. EXECUTION REGISTRIES
# =====================================================================

START = time.perf_counter()
PHASE = "Initialization"

CONTROLS = []
EVENTS = []
EVIDENCE = []

TYPE_PROFILES = []
DIRECT_RESULTS = []
DERIVED_RESULTS = []
SQL_DEFINITIONS = []
AGGREGATION_RESULTS = []

DISPOSITIONS = []
REQUIREMENTS = []
GOVERNANCE = []

DATABASE_BEFORE = {}
FILE_BEFORE = {}

DATABASE_PRESERVATION = []
FILE_PRESERVATION = []

REPORT_HASHES = {}

SCHEMA_BEFORE = None
SCHEMA_AFTER = None

ERROR = None
LOCK_ACQUIRED = False
ASSESSMENT_COMPLETED = False

SUMMARY = {}


# =====================================================================
# 3. GENERAL UTILITIES
# =====================================================================

def elapsed():
    return round(time.perf_counter() - START, 2)


def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as handle:

        for block in iter(
            lambda: handle.read(1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def text_sha256(value):

    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest().upper()


def read_json(path):

    with path.open(
        "r", encoding="utf-8-sig"
    ) as handle:

        return json.load(handle)


def read_jsonl(path):

    with path.open(
        "r", encoding="utf-8-sig"
    ) as handle:

        return [
            json.loads(line)
            for line in handle
            if line.strip()
        ]


def append_log(filename, row):

    with (ARCHIVE / filename).open(
        "a", encoding="utf-8"
    ) as handle:

        handle.write(
            json.dumps(
                row,
                ensure_ascii=False,
                allow_nan=False
            ) + "\n"
        )


def log(message):

    row = {
        "Timestamp": datetime.now().isoformat(),
        "Elapsed_Seconds": elapsed(),
        "Phase": PHASE,
        "Message": str(message),
    }

    EVENTS.append(row)

    append_log("events.jsonl", row)

    print(
        f"[{elapsed():.2f}s] {message}",
        flush=True
    )


def phase(name):

    global PHASE

    PHASE = name

    log("=" * 72)
    log(name)


def control(name, expected, actual):

    passed = expected == actual

    row = {
        "Control_ID": len(CONTROLS) + 1,
        "Phase": PHASE,
        "Control": name,
        "Expected": str(expected),
        "Actual": str(actual),
        "Status": "PASS" if passed else "FAIL",
    }

    CONTROLS.append(row)

    append_log("controls.jsonl", row)

    if not passed:

        raise RuntimeError(
            f"Control failed: {name}; "
            f"expected={expected}; actual={actual}"
        )


def qi(name):

    return '"' + str(name).replace('"', '""') + '"'


def scalar(connection, sql, parameters=()):

    return connection.execute(
        sql, parameters
    ).fetchone()[0]


def dec(value):

    if value is None:

        raise ValueError(
            "Unexpected numerical NULL"
        )

    if isinstance(value, bool):

        raise ValueError(
            "Unexpected Boolean numerical value"
        )

    number = Decimal(str(value).strip())

    if not number.is_finite():

        raise ValueError(
            "Non-finite numerical value"
        )

    return number


def exact_s100(value):

    scaled = dec(value) * 100

    if scaled != scaled.to_integral_value():

        raise ValueError(
            "Value is not exactly representable at scale 100"
        )

    return int(scaled)


def rounded_s100(value):

    return int(
        (dec(value) * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def schema_snapshot(connection):

    return [
        tuple(row)
        for row in connection.execute("""
            SELECT type, name, tbl_name, sql
            FROM sqlite_master
            ORDER BY type, name
        """)
    ]


def write_report(filename, data):

    path = ARCHIVE / filename

    with path.open(
        "w", encoding="utf-8"
    ) as handle:

        json.dump(
            data,
            handle,
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        )

        handle.write("\n")

    REPORT_HASHES[filename] = sha256(path)


def authenticate(path, expected):

    path = path.resolve()

    control(
        f"Evidence inside project: {path.name}",
        True,
        path.is_relative_to(ROOT.resolve())
    )

    control(
        f"Evidence exists: {path.name}",
        True,
        path.is_file()
    )

    actual = sha256(path)

    control(
        f"Evidence SHA256: {path.name}",
        expected.upper(),
        actual
    )

    if path in FILE_BEFORE:

        control(
            f"Repeated evidence fingerprint: {path.name}",
            FILE_BEFORE[path],
            actual
        )

    FILE_BEFORE[path] = actual

    EVIDENCE.append({
        "File": str(path),
        "SHA256": actual,
        "Verified": True,
    })


def check_sidecars(path):

    for suffix in ("-journal", "-wal", "-shm"):

        control(
            f"Inactive sidecar: {path.name}{suffix}",
            False,
            Path(str(path) + suffix).exists()
        )


# =====================================================================
# 4. EXECUTION PROTECTION
# =====================================================================

def preflight():

    global LOCK_ACQUIRED

    phase("1. Execution protection")

    control(
        "Production database exists",
        True,
        PRODUCTION.is_file()
    )

    descriptor = os.open(
        str(LOCK),
        os.O_CREAT | os.O_EXCL | os.O_WRONLY
    )

    LOCK_ACQUIRED = True

    with os.fdopen(
        descriptor,
        "w",
        encoding="utf-8"
    ) as handle:

        json.dump({
            "Run_ID": RUN_ID,
            "PID": os.getpid(),
            "Script": SCRIPT,
        }, handle)

    log("Exclusive execution lock acquired.")


# =====================================================================
# 5. AUTHENTICATE SCRIPT 49A3
# =====================================================================

def authenticate_previous_run():

    global SUMMARY

    phase("2. Historical investigation authentication")

    authenticate(
        PREVIOUS_SUMMARY,
        PREVIOUS_SHA256
    )

    SUMMARY = read_json(PREVIOUS_SUMMARY)

    expected = {
        "Run_ID": PREVIOUS_RUN_ID,
        "Script": "49A3",
        "Version": "1.0",
        "Production_SHA256": PRODUCTION_SHA256,
        "Controls_Assessed": 3205,
        "Controls_Passed": 3205,
        "Controls_Failed": 0,
        "Historical_Evidence_Files": 41,
        "Service_Source_Records": 4111,
        "Exception_Categories_Investigated": 5,
        "Assignments_Assessed": 561,
        "Labor_Records_Assessed": 2872,
        "Rounding_Methods_Tested": 9,
        "Fully_Matching_Rounding_Methods": [],
        "HR_Numerical_Columns_Assessed": 3,
        "HR_Direct_Differences_Reproduced": 6305,
        "HR_Transformation_Categories_Unresolved": 2,
        "Protected_Databases": 10,
        "All_Databases_Unchanged": True,
        "All_Protected_Files_Unchanged": True,
        "Database_Schema_Unchanged": True,
        "Exception_Investigation_Passed": True,
        "Additional_Transformation_Review_Required": True,
        "Ready_For_Script_49B": False,
        "Source_Data_Modifications": 0,
        "SQL_Views_Modified": 0,
        "Business_KPIs_Certified": 0,
        "Execution_Error": None,
    }

    for key, value in expected.items():

        control(
            f"Historical summary: {key}",
            value,
            SUMMARY.get(key)
        )

    registry = SUMMARY["Report_SHA256"]

    control(
        "Registered historical reports",
        14,
        len(registry)
    )

    for filename, digest in registry.items():

        control(
            f"Safe report filename: {filename}",
            filename,
            Path(filename).name
        )

        authenticate(
            PREVIOUS_ARCHIVE / filename,
            digest
        )

    controls = read_json(
        PREVIOUS_ARCHIVE
        / "1072_service_exception_controls.json"
    )

    events = read_json(
        PREVIOUS_ARCHIVE
        / "1073_service_exception_events.json"
    )

    control(
        "Historical control coverage",
        3205,
        len(controls)
    )

    control(
        "Historical failed controls",
        0,
        sum(
            row["Status"] != "PASS"
            for row in controls
        )
    )

    control(
        "Historical expected/actual discrepancies",
        0,
        sum(
            row["Expected"] != row["Actual"]
            for row in controls
        )
    )

    control(
        "Historical control identifiers",
        list(range(1, 3206)),
        [row["Control_ID"] for row in controls]
    )

    for filename, expected_rows in [
        ("controls.jsonl", controls),
        ("events.jsonl", events),
    ]:

        path = PREVIOUS_ARCHIVE / filename

        control(
            f"Incremental log agreement: {filename}",
            True,
            read_jsonl(path) == expected_rows
        )

        FILE_BEFORE[path.resolve()] = sha256(path)

    log(
        "Script 49A3 summary, 14 reports "
        "and two incremental logs authenticated."
    )


# =====================================================================
# 6. HISTORICAL EVIDENCE PROTECTION
# =====================================================================

def protect_historical_files():

    phase("3. Inherited evidence protection")

    rows = read_json(
        PREVIOUS_ARCHIVE
        / "1071_service_file_preservation.json"
    )

    control(
        "Inherited evidence records",
        41,
        len(rows)
    )

    for row in rows:

        control(
            "Historical file preservation status",
            True,
            row["Unchanged"]
        )

        control(
            "Historical file fingerprint continuity",
            row["Before_SHA256"],
            row["After_SHA256"]
        )

        authenticate(
            Path(row["File"]),
            row["After_SHA256"]
        )

    control(
        "Unique protected evidence files",
        58,
        len(FILE_BEFORE)
    )

    log(
        f"Protected historical files: "
        f"{len(FILE_BEFORE)}"
    )


# =====================================================================
# 7. DATABASE FINGERPRINT PROTECTION
# =====================================================================

def protect_databases():

    phase("4. Database fingerprint authentication")

    rows = read_json(
        PREVIOUS_ARCHIVE
        / "1070_service_database_preservation.json"
    )

    control(
        "Protected database records",
        10,
        len(rows)
    )

    for row in rows:

        path = Path(row["Database"]).resolve()

        control(
            f"Database inside project: {path.name}",
            True,
            path.is_relative_to(ROOT.resolve())
        )

        control(
            f"Database exists: {path.name}",
            True,
            path.is_file()
        )

        control(
            f"Historical database preservation: {path.name}",
            row["Before_SHA256"],
            row["After_SHA256"]
        )

        control(
            f"Historical database unchanged: {path.name}",
            True,
            row["Unchanged"]
        )

        check_sidecars(path)

        actual = sha256(path)

        DATABASE_BEFORE[path] = actual

        control(
            f"Database fingerprint: {path.name}",
            row["After_SHA256"],
            actual
        )

        log(f"Protected database: {path.name}")

    control(
        "Unique protected databases",
        10,
        len(DATABASE_BEFORE)
    )

    control(
        "Production database fingerprint",
        PRODUCTION_SHA256,
        DATABASE_BEFORE.get(PRODUCTION.resolve())
    )


# =====================================================================
# 8. READ-ONLY DATABASE CONNECTION
# =====================================================================

def connect_readonly():

    connection = sqlite3.connect(
        PRODUCTION.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def verify_baseline(connection):

    global SCHEMA_BEFORE

    phase("5. Enterprise database baseline")

    SCHEMA_BEFORE = schema_snapshot(connection)

    control(
        "Read-only query protection",
        1,
        scalar(connection, "PRAGMA query_only")
    )

    control(
        "Database integrity",
        ["ok"],
        [
            row[0]
            for row in connection.execute(
                "PRAGMA integrity_check"
            )
        ]
    )

    control(
        "Foreign key violations",
        0,
        len(list(connection.execute(
            "PRAGMA foreign_key_check"
        )))
    )

    tables = [
        row[1]
        for row in SCHEMA_BEFORE
        if row[0] == "table"
        and not row[1].startswith("sqlite_")
    ]

    views = [
        row[1]
        for row in SCHEMA_BEFORE
        if row[0] == "view"
    ]

    control("Enterprise tables", 85, len(tables))
    control("Enterprise views", 148, len(views))

    records = sum(
        scalar(
            connection,
            f"SELECT COUNT(*) FROM {qi(table)}"
        )
        for table in tables
    )

    control(
        "Enterprise source and audit records",
        2270350,
        records
    )

    expected_rows = {
        "ServiceEngagement": 239,
        "ServiceEngagementAssignment": 561,
        "ServiceTimeEntry": 2872,
        "ServiceBillingLine": 439,
    }

    for table, expected in expected_rows.items():

        control(
            f"Service source rows: {table}",
            expected,
            scalar(
                connection,
                f"SELECT COUNT(*) FROM {qi(table)}"
            )
        )

    log("Enterprise baseline verified.")


# =====================================================================
# 9. EXISTING SQL DEFINITION AUTHENTICATION
# =====================================================================

def authenticate_sql_definitions(connection):

    phase("6. Existing HR SQL definition authentication")

    historical = read_json(
        PREVIOUS_ARCHIVE
        / "1066_service_existing_hr_sql_definitions.json"
    )

    control(
        "Historical SQL definition coverage",
        2,
        len(historical)
    )

    registry = {
        row["View"]: row
        for row in historical
    }

    control(
        "Expected SQL view registry",
        sorted(SPECIFICATIONS),
        sorted(registry)
    )

    for view in SPECIFICATIONS:

        sql = scalar(
            connection,
            """
            SELECT sql
            FROM sqlite_master
            WHERE type = 'view'
              AND name = ?
            """,
            (view,)
        )

        control(
            f"SQL definition exists: {view}",
            True,
            bool(sql)
        )

        digest = text_sha256(sql)

        control(
            f"SQL definition SHA256: {view}",
            registry[view]["Definition_SHA256"],
            digest
        )

        control(
            f"Exact SQL definition agreement: {view}",
            True,
            sql == registry[view]["SQL_Definition"]
        )

        SQL_DEFINITIONS.append({
            "View": view,
            "Definition_SHA256": digest,
            "SQL_Definition": sql,
            "Modified": False,
        })

        log(f"SQL definition authenticated: {view}")


# =====================================================================
# 10. SOURCE AND VIEW LOADING
# =====================================================================

def load_index(connection, object_name, key, fields):

    expressions = [qi(key)]

    for field in fields:

        expressions.append(qi(field))

        expressions.append(
            f"typeof({qi(field)}) "
            f"AS {qi(field + '__storage_type')}"
        )

    sql = (
        f"SELECT {', '.join(expressions)} "
        f"FROM {qi(object_name)}"
    )

    rows = [
        dict(row)
        for row in connection.execute(sql)
    ]

    control(
        f"Null keys: {object_name}",
        0,
        sum(row[key] is None for row in rows)
    )

    control(
        f"Unique keys: {object_name}",
        len(rows),
        len({row[key] for row in rows})
    )

    return {
        row[key]: row
        for row in rows
    }


# =====================================================================
# 11. DIRECT NUMERICAL TRANSFORMATION VALIDATION
# =====================================================================

def validate_direct_column(
    view,
    table,
    column,
    source,
    observed
):

    raw_differences = 0
    decimal_differences = 0
    fixed_point_differences = 0

    type_only_differences = 0
    null_differences = 0
    invalid_values = 0

    source_total = 0
    view_total = 0

    maximum_difference = Decimal("0")

    source_python_types = Counter()
    view_python_types = Counter()

    source_sqlite_types = Counter()
    view_sqlite_types = Counter()

    for key in source:

        expected = source[key][column]
        actual = observed[key][column]

        source_python_types[
            type(expected).__name__
        ] += 1

        view_python_types[
            type(actual).__name__
        ] += 1

        source_sqlite_types[
            source[key][column + "__storage_type"]
        ] += 1

        view_sqlite_types[
            observed[key][column + "__storage_type"]
        ] += 1

        raw_difference = expected != actual

        raw_differences += int(raw_difference)

        if expected is None or actual is None:

            null_differences += int(
                expected is not None
                or actual is not None
            )

            invalid_values += 1

            continue

        try:

            expected_decimal = dec(expected)
            actual_decimal = dec(actual)

            expected_s100 = exact_s100(expected)
            actual_s100 = exact_s100(actual)

        except (ValueError, ArithmeticError):

            invalid_values += 1

            continue

        numerical_difference = (
            expected_decimal != actual_decimal
        )

        decimal_differences += int(
            numerical_difference
        )

        fixed_point_differences += int(
            expected_s100 != actual_s100
        )

        type_only_differences += int(
            raw_difference
            and not numerical_difference
            and type(expected) is not type(actual)
        )

        source_total += expected_s100
        view_total += actual_s100

        maximum_difference = max(
            maximum_difference,
            abs(expected_decimal - actual_decimal)
        )

    result = {
        "View": view,
        "Source_Table": table,
        "Column": column,
        "Cells_Compared": len(source),
        "Raw_Differences": raw_differences,
        "Decimal_Numerical_Differences":
            decimal_differences,
        "Exact_Scale_100_Differences":
            fixed_point_differences,
        "Type_Only_Differences":
            type_only_differences,
        "NULL_Differences": null_differences,
        "Invalid_Values": invalid_values,
        "Source_Total_S100": source_total,
        "View_Total_S100": view_total,
        "Maximum_Absolute_Difference":
            str(maximum_difference),
    }

    DIRECT_RESULTS.append(result)

    TYPE_PROFILES.append({
        "View": view,
        "Source_Table": table,
        "Column": column,
        "Source_Python_Types":
            dict(source_python_types),
        "View_Python_Types":
            dict(view_python_types),
        "Source_SQLite_Storage_Types":
            dict(source_sqlite_types),
        "View_SQLite_Storage_Types":
            dict(view_sqlite_types),
    })

    control(
        f"Historical raw differences: {view}.{column}",
        len(source),
        raw_differences
    )

    control(
        f"Valid numerical positions: {view}.{column}",
        0,
        invalid_values
    )

    control(
        f"NULL agreement: {view}.{column}",
        0,
        null_differences
    )

    control(
        f"Unscaled Decimal equivalence: {view}.{column}",
        0,
        decimal_differences
    )

    control(
        f"Exact scale-100 equivalence: {view}.{column}",
        0,
        fixed_point_differences
    )

    control(
        f"Type-only explanation: {view}.{column}",
        len(source),
        type_only_differences
    )

    control(
        f"Source total: {column}",
        EXPECTED_TOTALS[column],
        source_total
    )

    control(
        f"View total: {column}",
        source_total,
        view_total
    )

    AGGREGATION_RESULTS.append({
        "Column": column,
        "Source_Total_S100": source_total,
        "View_Total_S100": view_total,
        "Difference_S100": view_total - source_total,
        "Passed": source_total == view_total,
    })

    log(
        f"{view}.{column}: "
        f"raw differences={raw_differences:,}; "
        f"numerical differences={decimal_differences:,}; "
        f"type-only={type_only_differences:,}"
    )


# =====================================================================
# 12. DERIVED RECORDED SERVICE HOURS
# =====================================================================

def validate_derived_hours(source, observed):

    phase("8. Independent derived service hours validation")

    decimal_differences = 0
    scale100_differences = 0
    float_formula_differences = 0

    floating_point_artifacts = 0
    excessive_precision_differences = 0

    invalid_values = 0
    null_differences = 0

    source_total = 0
    view_total = 0

    maximum_difference = Decimal("0")

    for key in source:

        billable = source[key]["BillableHours"]

        nonbillable = source[key]["NonBillableHours"]

        actual = observed[key]["RecordedServiceHours"]

        if (
            billable is None
            or nonbillable is None
            or actual is None
        ):

            null_differences += 1

            continue

        try:

            expected_s100 = (
                exact_s100(billable)
                + exact_s100(nonbillable)
            )

            expected_decimal = (
                Decimal(expected_s100) / 100
            )

            actual_decimal = dec(actual)

            actual_s100 = rounded_s100(actual)

            expected_float = (
                float(dec(billable))
                + float(dec(nonbillable))
            )

            actual_float = float(actual)

            if not math.isfinite(actual_float):

                raise ValueError(
                    "Non-finite derived value"
                )

        except (ValueError, ArithmeticError):

            invalid_values += 1

            continue

        decimal_difference = abs(
            actual_decimal - expected_decimal
        )

        maximum_difference = max(
            maximum_difference,
            decimal_difference
        )

        decimal_differences += int(
            decimal_difference != 0
        )

        scale100_differences += int(
            actual_s100 != expected_s100
        )

        float_formula_differences += int(
            actual_float != expected_float
        )

        # A small tolerance is used only for the
        # independently verified floating-point sum.
        # It does not replace exact scale-100 comparison.

        tolerance = (
            Decimal(
                str(math.ulp(expected_float))
            ) * 2
        )

        excessive_precision_differences += int(
            decimal_difference > tolerance
        )

        floating_point_artifacts += int(
            decimal_difference != 0
            and decimal_difference <= tolerance
            and actual_s100 == expected_s100
            and actual_float == expected_float
        )

        source_total += expected_s100
        view_total += actual_s100

    result = {
        "View": "vw_hr_service_labor",
        "Column": "RecordedServiceHours",
        "Cells_Compared": len(source),
        "Independent_Formula":
            "BillableHours + NonBillableHours",
        "Unrounded_Decimal_Differences":
            decimal_differences,
        "Scale_100_Differences":
            scale100_differences,
        "Floating_Point_Formula_Differences":
            float_formula_differences,
        "Explained_Floating_Point_Artifacts":
            floating_point_artifacts,
        "Excessive_Precision_Differences":
            excessive_precision_differences,
        "Invalid_Values": invalid_values,
        "NULL_Differences": null_differences,
        "Maximum_Absolute_Difference":
            str(maximum_difference),
        "Source_Total_S100": source_total,
        "View_Total_S100": view_total,
        "Existing_SQL_Modified": False,
    }

    DERIVED_RESULTS.append(result)

    control(
        "Derived hours coverage",
        2872,
        len(source)
    )

    control(
        "Derived hours invalid values",
        0,
        invalid_values
    )

    control(
        "Derived hours NULL differences",
        0,
        null_differences
    )

    control(
        "Derived hours scale-100 differences",
        0,
        scale100_differences
    )

    control(
        "Independent floating-point formula differences",
        0,
        float_formula_differences
    )

    control(
        "Excessive floating-point precision differences",
        0,
        excessive_precision_differences
    )

    control(
        "All Decimal differences explained",
        decimal_differences,
        floating_point_artifacts
    )

    control(
        "Recorded service hours source total",
        EXPECTED_TOTALS["RecordedServiceHours"],
        source_total
    )

    control(
        "Recorded service hours view total",
        source_total,
        view_total
    )

    AGGREGATION_RESULTS.append({
        "Column": "RecordedServiceHours",
        "Source_Total_S100": source_total,
        "View_Total_S100": view_total,
        "Difference_S100": view_total - source_total,
        "Passed": source_total == view_total,
    })

    log(
        f"Derived hours validated: {len(source):,}"
    )

    log(
        "Explained floating-point artifacts: "
        f"{floating_point_artifacts:,}"
    )

    log(
        "Maximum absolute floating-point difference: "
        f"{maximum_difference}"
    )


# =====================================================================
# 13. EXECUTE NUMERICAL TRANSFORMATION VALIDATION
# =====================================================================

def validate_transformations(connection):

    phase("7. Direct HR numerical transformation validation")

    labor_source = None
    labor_observed = None

    for view, specification in SPECIFICATIONS.items():

        table = specification["Table"]
        key = specification["Key"]
        fields = specification["Columns"]

        view_fields = list(fields)

        if view == "vw_hr_service_labor":

            view_fields.append(
                "RecordedServiceHours"
            )

        source = load_index(
            connection,
            table,
            key,
            fields
        )

        observed = load_index(
            connection,
            view,
            key,
            view_fields
        )

        control(
            f"Source record coverage: {table}",
            specification["Rows"],
            len(source)
        )

        control(
            f"View record coverage: {view}",
            specification["Rows"],
            len(observed)
        )

        control(
            f"Source-to-view key coverage: {view}",
            True,
            set(source) == set(observed)
        )

        for column in fields:

            validate_direct_column(
                view,
                table,
                column,
                source,
                observed
            )

        if view == "vw_hr_service_labor":

            labor_source = source
            labor_observed = observed

    control(
        "Direct numerical columns validated",
        3,
        len(DIRECT_RESULTS)
    )

    control(
        "Direct numerical positions validated",
        6305,
        sum(
            row["Cells_Compared"]
            for row in DIRECT_RESULTS
        )
    )

    control(
        "Historical raw differences explained",
        6305,
        sum(
            row["Type_Only_Differences"]
            for row in DIRECT_RESULTS
        )
    )

    validate_derived_hours(
        labor_source,
        labor_observed
    )

    control(
        "Total numerical positions validated",
        9177,
        sum(
            row["Cells_Compared"]
            for row in DIRECT_RESULTS
        )
        + sum(
            row["Cells_Compared"]
            for row in DERIVED_RESULTS
        )
    )


# =====================================================================
# 14. HISTORICAL EXCEPTION DISPOSITIONS
# =====================================================================

def review_exception_dispositions():

    phase("9. Consolidated exception disposition review")

    assignments = read_json(
        PREVIOUS_ARCHIVE
        / "1061_service_assignment_hours_investigation.json"
    )

    rounding = read_json(
        PREVIOUS_ARCHIVE
        / "1062_service_labor_rounding_comparison.json"
    )

    billing = read_json(
        PREVIOUS_ARCHIVE
        / "1064_service_billing_exception_investigation.json"
    )

    historical = read_json(
        PREVIOUS_ARCHIVE
        / "1067_service_exception_dispositions.json"
    )

    control(
        "Historical exception categories",
        5,
        len(historical)
    )

    decomposition = next(
        row for row in assignments
        if row["Comparison"]
        == "Total-hours difference decomposition"
    )

    control(
        "Differences explained by nonbillable hours",
        559,
        decomposition[
            "Exactly_Explained_By_Nonbillable_Hours"
        ]
    )

    control(
        "Remaining assignment billable variance",
        1,
        decomposition[
            "Remaining_Billable_Variance"
        ]
    )

    completed = decomposition[
        "Status_Breakdown"
    ]["Completed"]

    in_progress = decomposition[
        "Status_Breakdown"
    ]["In Progress"]

    control(
        "Completed assignment coverage",
        560,
        completed["Assignments"]
    )

    control(
        "Completed assignment billable differences",
        0,
        completed["Billable_Differences"]
    )

    control(
        "In-progress assignment coverage",
        1,
        in_progress["Assignments"]
    )

    control(
        "In-progress assignment billable variance",
        -1705,
        in_progress["Billable_S100"]
        - in_progress["Assigned_S100"]
    )

    half_up = next(
        row for row in rounding
        if row["Method"] == "Decimal_total_half_up"
    )

    control(
        "Historical labor rounding differences",
        14,
        half_up["Different_Records"]
    )

    control(
        "Historical absolute labor rounding variance",
        14,
        half_up["Absolute_Difference_S100"]
    )

    coverage = next(
        row for row in billing
        if row["Assessment"]
        == "Billing-period coverage"
    )

    control(
        "Unmatched billing entries",
        1,
        coverage["Unmatched_Entries"]
    )

    control(
        "Unmatched billable hours",
        0,
        coverage["Unmatched_Billable_Hours_S100"]
    )

    control(
        "Unmatched nonbillable hours",
        0,
        coverage["Unmatched_Nonbillable_Hours_S100"]
    )

    control(
        "Ambiguous billing entries",
        0,
        coverage["Ambiguous_Entries"]
    )

    control(
        "Billing-period groups",
        439,
        coverage["Billing_Period_Groups"]
    )

    control(
        "Billing-period reconciliation differences",
        0,
        coverage["Billing_Period_Differences"]
    )

    dispositions = [
        (
            "SRV-EX-01",
            "ACCEPTED_WITH_DOCUMENTED_LIMITATIONS",
            "All 560 completed assignments reconcile "
            "against billable hours. One in-progress "
            "assignment has a remaining billable variance.",
            "Preserve planned and actual hours separately. "
            "Business semantics are not approved."
        ),
        (
            "SRV-EX-02",
            "ACCEPTED_WITH_DOCUMENTED_LIMITATIONS",
            "Fourteen recorded labor costs differ "
            "from the half-up reconstruction.",
            "Preserve recorded costs. Historical rounding "
            "algorithm and policy remain unconfirmed."
        ),
        (
            "SRV-EX-03",
            "ACCEPTED_WITH_DOCUMENTED_LIMITATIONS",
            "One unmatched time entry contains zero "
            "billable and nonbillable hours. All 439 "
            "observed billing groups reconcile.",
            "Historical billing completeness and "
            "lifecycle definitions remain unapproved."
        ),
        (
            "SRV-EX-04",
            "RESOLVED_NUMERICAL_REPRESENTATION",
            "AssignedHours source and view values "
            "are numerically equivalent after "
            "unscaled Decimal normalization.",
            "Existing HR SQL remains unchanged. "
            "Business unit definitions remain unapproved."
        ),
        (
            "SRV-EX-05",
            "RESOLVED_NUMERICAL_REPRESENTATION",
            "BillableHours and NonBillableHours "
            "are numerically equivalent. Derived "
            "RecordedServiceHours is independently "
            "validated at scale 100.",
            "Floating-point artifacts are documented. "
            "Use fixed-point arithmetic for controlled "
            "cross-department analytical aggregation."
        ),
    ]

    for identifier, status, basis, limitation in dispositions:

        DISPOSITIONS.append({
            "Exception_ID": identifier,
            "Disposition": status,
            "Technical_Basis": basis,
            "Remaining_Limitation": limitation,
            "Technical_Acceptance": True,
            "Business_Approval": False,
            "Source_Modified": False,
            "Existing_SQL_Modified": False,
        })

    control(
        "Consolidated exception dispositions",
        5,
        len(DISPOSITIONS)
    )

    control(
        "Unresolved technical transformation categories",
        0,
        sum(
            not row["Technical_Acceptance"]
            for row in DISPOSITIONS
        )
    )


# =====================================================================
# 15. SQL DEVELOPMENT REQUIREMENTS
# =====================================================================

def establish_requirements():

    phase("10. Controlled SQL development requirements")

    inherited = read_json(
        PREVIOUS_ARCHIVE
        / "1068_service_sql_development_requirements.json"
    )

    control(
        "Inherited SQL development requirements",
        17,
        len(inherited)
    )

    REQUIREMENTS.extend(inherited)

    additional = [
        "Treat validated HR hour differences as "
        "numerical representation differences, not "
        "source data errors.",

        "Use unscaled Decimal equivalence for "
        "independent source-to-view validation.",

        "Use exact scale-100 integer representations "
        "for controlled numerical aggregation.",

        "Do not assume all SQLite REAL values "
        "are exactly representable in binary.",

        "Independently validate derived service "
        "hours from billable and nonbillable hours.",

        "Preserve existing HR and Sales SQL "
        "definitions without remediation.",

        "Retain the single in-progress assignment "
        "variance as an analytical observation.",

        "Preserve recorded labor costs and expose "
        "reconstruction differences separately.",

        "Do not equate technical exception acceptance "
        "with business KPI approval.",

        "Require independent review of Script 49A4 "
        "evidence before authorizing Script 49B.",
    ]

    for number, requirement in enumerate(
        additional,
        start=1
    ):

        REQUIREMENTS.append({
            "Requirement_ID": f"SRV-HRT-R{number:02d}",
            "Requirement": requirement,
            "Business_Approval": False,
        })

    control(
        "Combined development requirements",
        27,
        len(REQUIREMENTS)
    )

    control(
        "Unique development requirement identifiers",
        27,
        len({
            row["Requirement_ID"]
            for row in REQUIREMENTS
        })
    )


# =====================================================================
# 16. GOVERNANCE
# =====================================================================

def establish_governance():

    phase("11. Governance registration")

    rules = {
        "Read-only database investigation": True,
        "Historical evidence authenticated": True,
        "Existing HR SQL definitions authenticated": True,
        "Direct numerical equivalence established": True,
        "Exact scale-100 equivalence established": True,
        "Derived service hours validated": True,
        "Floating-point artifacts assessed": True,
        "Technical transformation exceptions resolved": True,
        "Five exception dispositions registered": True,
        "Original recorded labor costs preserved": True,
        "Historical rounding algorithm confirmed": False,
        "Business rounding policy approved": False,
        "Assigned hours business semantics approved": False,
        "HR numerical business units approved": False,
        "Billing lifecycle mapping approved": False,
        "Currency confirmed": False,
        "Monetary unit confirmed": False,
        "Full service profitability certified": False,
        "General ledger reconciliation certified": False,
        "Employee utilization certified": False,
        "Historical completeness certified": False,
        "Employee-level records exported": False,
        "Customer-level records exported": False,
        "Operating system permissions verified": False,
        "Anonymization certified": False,
        "Business KPI certification completed": False,
        "Business approval completed": False,
        "Production database promoted": False,
        "Public release approved": False,
    }

    for rule, status in rules.items():

        GOVERNANCE.append({
            "Rule": rule,
            "Status": status,
        })

    control(
        "Governance rules registered",
        29,
        len(GOVERNANCE)
    )


# =====================================================================
# 17. FINAL PRESERVATION
# =====================================================================

def verify_preservation():

    phase("12. Final database and evidence preservation")

    for path, before in DATABASE_BEFORE.items():

        after = (
            sha256(path)
            if path.is_file()
            else None
        )

        DATABASE_PRESERVATION.append({
            "Database": str(path),
            "Before_SHA256": before,
            "After_SHA256": after,
            "Unchanged": before == after,
        })

    for path, before in FILE_BEFORE.items():

        after = (
            sha256(path)
            if path.is_file()
            else None
        )

        FILE_PRESERVATION.append({
            "File": str(path),
            "Before_SHA256": before,
            "After_SHA256": after,
            "Unchanged": before == after,
        })

    control(
        "Changed protected databases",
        0,
        sum(
            not row["Unchanged"]
            for row in DATABASE_PRESERVATION
        )
    )

    control(
        "Changed protected historical files",
        0,
        sum(
            not row["Unchanged"]
            for row in FILE_PRESERVATION
        )
    )

    if ASSESSMENT_COMPLETED:

        control(
            "Protected database coverage",
            10,
            len(DATABASE_PRESERVATION)
        )

        control(
            "Protected historical file coverage",
            58,
            len(FILE_PRESERVATION)
        )

        control(
            "Production schema unchanged",
            True,
            SCHEMA_BEFORE == SCHEMA_AFTER
        )

        for path in DATABASE_BEFORE:

            check_sidecars(path)

    log("Final preservation assessment completed.")


# =====================================================================
# 18. REPORT GENERATION
# =====================================================================

def generate_reports():

    phase("13. Transformation resolution report generation")

    reports = {
        "1075_service_hr_resolution_evidence.json":
            EVIDENCE,

        "1076_service_hr_storage_type_profiles.json":
            TYPE_PROFILES,

        "1077_service_hr_direct_numerical_validation.json":
            DIRECT_RESULTS,

        "1078_service_hr_derived_hours_validation.json":
            DERIVED_RESULTS,

        "1079_service_hr_sql_definition_validation.json":
            SQL_DEFINITIONS,

        "1080_service_hr_aggregation_validation.json":
            AGGREGATION_RESULTS,

        "1081_service_consolidated_exception_dispositions.json":
            DISPOSITIONS,

        "1082_service_consolidated_development_requirements.json":
            REQUIREMENTS,

        "1083_service_hr_resolution_governance.json":
            GOVERNANCE,

        "1084_service_hr_database_preservation.json":
            DATABASE_PRESERVATION,

        "1085_service_hr_file_preservation.json":
            FILE_PRESERVATION,
    }

    for filename, data in reports.items():

        write_report(filename, data)

    log("Supporting transformation reports written.")

    write_report(
        "1086_service_hr_resolution_controls.json",
        CONTROLS
    )

    write_report(
        "1087_service_hr_resolution_events.json",
        EVENTS
    )


# =====================================================================
# 19. FINAL SUMMARY
# =====================================================================

def generate_summary():

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    direct_positions = sum(
        row["Cells_Compared"]
        for row in DIRECT_RESULTS
    )

    derived_positions = sum(
        row["Cells_Compared"]
        for row in DERIVED_RESULTS
    )

    raw_differences = sum(
        row["Raw_Differences"]
        for row in DIRECT_RESULTS
    )

    type_only = sum(
        row["Type_Only_Differences"]
        for row in DIRECT_RESULTS
    )

    decimal_differences = sum(
        row["Decimal_Numerical_Differences"]
        for row in DIRECT_RESULTS
    )

    direct_scale100 = sum(
        row["Exact_Scale_100_Differences"]
        for row in DIRECT_RESULTS
    )

    derived_scale100 = sum(
        row["Scale_100_Differences"]
        for row in DERIVED_RESULTS
    )

    floating_artifacts = sum(
        row["Explained_Floating_Point_Artifacts"]
        for row in DERIVED_RESULTS
    )

    formula_differences = sum(
        row["Floating_Point_Formula_Differences"]
        for row in DERIVED_RESULTS
    )

    excessive_precision = sum(
        row["Excessive_Precision_Differences"]
        for row in DERIVED_RESULTS
    )

    databases_unchanged = (
        len(DATABASE_PRESERVATION) == 10
        and all(
            row["Unchanged"]
            for row in DATABASE_PRESERVATION
        )
    )

    files_unchanged = (
        len(FILE_PRESERVATION) == 58
        and all(
            row["Unchanged"]
            for row in FILE_PRESERVATION
        )
    )

    schema_unchanged = (
        SCHEMA_BEFORE is not None
        and SCHEMA_BEFORE == SCHEMA_AFTER
    )

    transformations_resolved = sum(
        row["Disposition"]
        == "RESOLVED_NUMERICAL_REPRESENTATION"
        for row in DISPOSITIONS
    )

    passed = (
        ERROR is None
        and ASSESSMENT_COMPLETED
        and failed == 0
        and direct_positions == 6305
        and derived_positions == 2872
        and raw_differences == 6305
        and type_only == 6305
        and decimal_differences == 0
        and direct_scale100 == 0
        and derived_scale100 == 0
        and formula_differences == 0
        and excessive_precision == 0
        and transformations_resolved == 2
        and len(DISPOSITIONS) == 5
        and databases_unchanged
        and files_unchanged
        and schema_unchanged
    )

    summary = {
        "Run_ID": RUN_ID,
        "Script": SCRIPT,
        "Version": VERSION,

        "Previous_Run_ID": PREVIOUS_RUN_ID,
        "Previous_Summary_SHA256": PREVIOUS_SHA256,
        "Production_SHA256": PRODUCTION_SHA256,

        "Controls_Assessed": len(CONTROLS),
        "Controls_Passed": len(CONTROLS) - failed,
        "Controls_Failed": failed,

        "Historical_Evidence_Files":
            len(FILE_PRESERVATION),

        "Existing_HR_Views_Assessed":
            len(SQL_DEFINITIONS),

        "Direct_Numerical_Columns":
            len(DIRECT_RESULTS),

        "Derived_Numerical_Columns":
            len(DERIVED_RESULTS),

        "Direct_Numerical_Positions":
            direct_positions,

        "Derived_Numerical_Positions":
            derived_positions,

        "Total_Numerical_Positions":
            direct_positions + derived_positions,

        "Historical_Raw_Differences_Reproduced":
            raw_differences,

        "Type_Only_Differences_Explained":
            type_only,

        "Direct_Decimal_Numerical_Differences":
            decimal_differences,

        "Direct_Exact_Scale_100_Differences":
            direct_scale100,

        "Derived_Scale_100_Differences":
            derived_scale100,

        "Derived_Floating_Point_Formula_Differences":
            formula_differences,

        "Explained_Floating_Point_Artifacts":
            floating_artifacts,

        "Excessive_Precision_Differences":
            excessive_precision,

        "Aggregation_Controls":
            len(AGGREGATION_RESULTS),

        "Aggregation_Differences":
            sum(
                not row["Passed"]
                for row in AGGREGATION_RESULTS
            ),

        "Exception_Categories_Reviewed":
            len(DISPOSITIONS),

        "Technical_Transformation_Categories_Resolved":
            transformations_resolved,

        "Technical_Transformation_Categories_Unresolved":
            2 - transformations_resolved,

        "Exception_Categories_Accepted_With_Limitations":
            sum(
                row["Disposition"]
                == "ACCEPTED_WITH_DOCUMENTED_LIMITATIONS"
                for row in DISPOSITIONS
            ),

        "Development_Requirements":
            len(REQUIREMENTS),

        "Governance_Rules":
            len(GOVERNANCE),

        "Protected_Databases":
            len(DATABASE_PRESERVATION),

        "All_Databases_Unchanged":
            databases_unchanged,

        "All_Protected_Files_Unchanged":
            files_unchanged,

        "Database_Schema_Unchanged":
            schema_unchanged,

        "Source_Data_Modifications": 0,
        "SQL_Views_Created": 0,
        "SQL_Views_Modified": 0,
        "New_Foreign_Keys": 0,

        "Employee_Level_Records_Exported": 0,
        "Customer_Level_Records_Exported": 0,

        "Historical_Rounding_Algorithm_Confirmed": False,
        "Business_Rounding_Policy_Approved": False,
        "Currency_Confirmed": False,
        "Monetary_Unit_Confirmed": False,
        "Service_Profitability_Certified": False,
        "Service_To_Finance_Reconciled": False,
        "Business_KPIs_Certified": 0,
        "Business_Approval_Completed": False,
        "Public_Release_Approved": False,

        "HR_Transformation_Resolution_Passed":
            passed,

        "Ready_For_Independent_Evidence_Review":
            passed,

        "Technical_Prerequisites_For_Script_49B_Satisfied":
            passed,

        "Independent_Evidence_Review_Completed":
            False,

        "Ready_For_Script_49B":
            False,

        "Production_Database_Promoted":
            False,

        "Execution_Error": ERROR,
        "Execution_Time_Seconds": elapsed(),

        "Archive": str(ARCHIVE),

        "Report_SHA256": dict(REPORT_HASHES),
    }

    path = (
        ARCHIVE
        / "1088_service_hr_resolution_summary.json"
    )

    with path.open(
        "w", encoding="utf-8"
    ) as handle:

        json.dump(
            summary,
            handle,
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        )

        handle.write("\n")

    print("\n" + "=" * 75)

    print(
        "SERVICE MANAGEMENT HR TRANSFORMATION "
        "RESOLUTION COMPLETION"
    )

    print("=" * 75)

    for key, value in summary.items():

        if key != "Report_SHA256":

            print(f"{key}: {value}")

    print("\nCONSOLIDATED EXCEPTION DISPOSITIONS")

    for row in DISPOSITIONS:

        print(
            f"{row['Exception_ID']}: "
            f"{row['Disposition']}"
        )

    print("\nFINAL SUMMARY")

    print(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False
        )
    )

    print(
        "\nSummary SHA256:",
        sha256(path)
    )

    print("=" * 75)

    return passed


# =====================================================================
# 20. MAIN EXECUTION
# =====================================================================

def main():

    global ERROR
    global SCHEMA_AFTER
    global ASSESSMENT_COMPLETED

    connection = None
    passed = False

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False
    )

    try:

        preflight()

        authenticate_previous_run()

        protect_historical_files()

        protect_databases()

        connection = connect_readonly()

        connection.execute("BEGIN")

        verify_baseline(connection)

        authenticate_sql_definitions(connection)

        validate_transformations(connection)

        review_exception_dispositions()

        establish_requirements()

        establish_governance()

        SCHEMA_AFTER = schema_snapshot(connection)

        connection.rollback()
        connection.close()

        connection = None

        ASSESSMENT_COMPLETED = True

    except Exception as exception:

        ERROR = (
            f"{type(exception).__name__}: "
            f"{exception}"
        )

        log(ERROR)

        with (
            ARCHIVE / "execution_error.txt"
        ).open(
            "w", encoding="utf-8"
        ) as handle:

            handle.write(traceback.format_exc())

    finally:

        if connection is not None:

            try:

                SCHEMA_AFTER = schema_snapshot(
                    connection
                )

                connection.rollback()

            except Exception as exception:

                message = (
                    "Connection cleanup error: "
                    + str(exception)
                )

                ERROR = (
                    f"{ERROR}; {message}"
                    if ERROR else message
                )

                log(message)

            finally:

                connection.close()

        try:

            verify_preservation()

        except Exception as exception:

            message = (
                f"{type(exception).__name__}: "
                f"{exception}"
            )

            ERROR = (
                f"{ERROR}; {message}"
                if ERROR else message
            )

            log(message)

        try:

            generate_reports()

            passed = generate_summary()

        finally:

            if LOCK_ACQUIRED:

                LOCK.unlink(missing_ok=True)

    if not passed:

        raise SystemExit(1)


if __name__ == "__main__":

    main()
