"""
Enterprise Business Health Intelligence
Script 41C2: Independent HR Aggregation Validation
Version: 1.0

Objectives:
    1. Verify successful 41B and 41C1 evidence.
    2. Protect all seven databases.
    3. Independently reconstruct eight HR aggregation views.
    4. Compare all remaining 2,000 analytical cells.
    5. Consolidate independent validation coverage.
    6. Establish technical readiness for Script 41D.

No database modifications.
No production promotion.
No employee-level records exported.
"""

from pathlib import Path
from datetime import datetime, date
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

DEVELOPMENT_RUN = "20261212_144145_216761"
SOURCE_RUN = "20261212_153701_090059"

DEVELOPMENT_ARCHIVE = (
    DB_DIR / "Backups"
    / "HR_SQL_Development_Runs"
    / DEVELOPMENT_RUN
)

SOURCE_ARCHIVE = (
    DB_DIR / "Backups"
    / "HR_Independent_Source_Validation_Runs"
    / SOURCE_RUN
)

DEVELOPMENT_SUMMARY_HASH = (
    "461EC710C95018E51823B2DD9E1F223F5D7EBDEAA5C938C6424F12196E374FF0"
)

SOURCE_SUMMARY_HASH = (
    "44F6956F9766A55ED4A6E1995C4866BB2788FC4AD29D069D033D61128AF5B02A"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    DB_DIR / "Backups"
    / "HR_Independent_Aggregation_Validation_Runs"
    / RUN_ID
)

ARCHIVE.mkdir(parents=True, exist_ok=False)
VALIDATION_DIR.mkdir(parents=True, exist_ok=True)

DATABASES = {

    "Production":
        DB_DIR / "enterprise_business_health.db",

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

    "HR Development":
        DEV_DIR / "enterprise_business_health_hr_dev.db"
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

EXPECTED_AGGREGATIONS = {

    "vw_hr_workforce_composition":
        (18, 6, 108),

    "vw_hr_monthly_schedule":
        (36, 5, 180),

    "vw_hr_monthly_attendance":
        (36, 8, 288),

    "vw_hr_monthly_absence":
        (28, 7, 196),

    "vw_hr_monthly_overtime":
        (36, 5, 180),

    "vw_hr_cost_center_performance":
        (10, 6, 60),

    "vw_hr_monthly_performance":
        (68, 14, 952),

    "vw_hr_data_quality":
        (12, 3, 36)
}

START = time.perf_counter()

CONTROLS = []
EVIDENCE = []
INVENTORY = []
RECONCILIATION = []
EXCEPTIONS = []
BENCHMARKS = []
PRESERVATION = []
CONSOLIDATED = []

BEFORE = {}
AFTER = {}

PRIOR_SOURCE = {}
PRIOR_DEVELOPMENT = {}
PRIOR_INVENTORY = {}
PRIOR_VIEW_RESULTS = []
PRIOR_COLUMN_RESULTS = []

VALIDATED = set()

SOURCE = None
DEVELOPMENT = None
ERROR = None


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


def benchmark(description, expected, actual):

    passed = control(
        "Independent aggregation benchmark",
        description,
        expected,
        actual
    )

    BENCHMARKS.append({
        "Benchmark": description,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL"
    })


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

    limit = sys.maxsize

    while True:

        try:

            csv.field_size_limit(limit)
            break

        except OverflowError:

            limit //= 10

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as stream:

        return list(csv.DictReader(stream))


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def readonly_connection(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def read_rows(connection, table, fields=None):

    selection = (
        "*"
        if fields is None
        else ", ".join(q(field) for field in fields)
    )

    return [
        dict(row)
        for row in connection.execute(
            f"SELECT {selection} FROM {q(table)}"
        )
    ]


def field_names(connection, table):

    return [
        row[1]
        for row in connection.execute(
            f"PRAGMA table_info({q(table)})"
        )
    ]


def scalar(connection, sql):

    return connection.execute(sql).fetchone()[0]


def decimal_value(value):

    if value is None:
        return None

    result = Decimal(str(value))

    if not result.is_finite():

        raise ValueError(
            "Nonfinite numeric value detected"
        )

    return result


def nullable_sum(values):

    eligible = [
        decimal_value(value)
        for value in values
        if value is not None
    ]

    if not eligible:
        return None

    return sum(
        eligible,
        Decimal("0")
    )


def sum_field(rows, field):

    return nullable_sum(
        row[field]
        for row in rows
    )


def distinct_count(rows, field):

    return len({
        row[field]
        for row in rows
        if row[field] is not None
    })


def group_rows(rows, key_function):

    result = defaultdict(list)

    for row in rows:

        result[key_function(row)].append(row)

    return result


def month_key(value):

    if value is None:
        return "__UNKNOWN__"

    if not isinstance(value, str):

        raise ValueError(
            "Unsupported non-text date format"
        )

    # Independently parse ISO calendar dates.
    # Do not silently normalize unsupported date formats.

    if len(value) == 10:

        try:

            parsed = date.fromisoformat(value)

            if parsed.isoformat() == value:

                return parsed.strftime("%Y-%m")

        except ValueError:

            pass

    if (
        len(value) > 10
        and value[10] in (" ", "T")
    ):

        try:

            parsed = datetime.fromisoformat(value)

            if parsed.tzinfo is not None:

                from datetime import timezone

                parsed = parsed.astimezone(
                    timezone.utc
                )

            return parsed.strftime("%Y-%m")

        except ValueError:

            pass

    if value.strip(" ") == "":
        return "__UNKNOWN__"

    raise ValueError(
        "Unsupported source date format; "
        "independent date semantics require review"
    )


def cost_center_key(value):

    if value is None:
        return "__MISSING__"

    return str(value)


def status_key(value):

    if value is None:
        return "__MISSING__"

    cleaned = str(value).strip(" ")

    return cleaned or "__MISSING__"


def equal(expected, actual):

    if expected is None or actual is None:

        return (
            expected is None
            and actual is None
        )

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

    return (
        type(expected) is type(actual)
        and expected == actual
    )


def database_fingerprints():

    result = {}

    for label, path in DATABASES.items():

        require(
            "Database protection",
            f"{label}: file exists",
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
# 3. HISTORICAL EVIDENCE
# ============================================================

def verify_archive(
    archive,
    summary_name,
    expected_hash,
    expected_run,
    expected_script,
    expected_reports
):

    summary_path = archive / summary_name

    actual_hash = sha256_file(summary_path)

    require(
        "Historical evidence",
        f"{expected_script}: summary fingerprint",
        expected_hash,
        actual_hash
    )

    summary = read_json(summary_path)

    require(
        "Historical evidence",
        f"{expected_script}: run ID",
        expected_run,
        summary["Run_ID"]
    )

    require(
        "Historical evidence",
        f"{expected_script}: script",
        expected_script,
        summary["Script"]
    )

    require(
        "Historical evidence",
        f"{expected_script}: execution error",
        None,
        summary["Execution_Error"]
    )

    EVIDENCE.append({
        "Stage": expected_script,
        "File": summary_name,
        "Expected_SHA256": expected_hash,
        "Actual_SHA256": actual_hash,
        "Status": "PASS"
    })

    fingerprints = summary["Report_SHA256"]

    require(
        "Historical evidence",
        f"{expected_script}: report count",
        expected_reports,
        len(fingerprints)
    )

    for name, expected in fingerprints.items():

        require(
            "Historical evidence",
            f"{expected_script}: safe filename",
            Path(name).name,
            name
        )

        actual = sha256_file(
            archive / name
        )

        require(
            "Historical evidence",
            f"{expected_script}: {name}",
            expected,
            actual
        )

        EVIDENCE.append({
            "Stage": expected_script,
            "File": name,
            "Expected_SHA256": expected,
            "Actual_SHA256": actual,
            "Status": "PASS"
        })

    return summary


def verify_historical_evidence():

    global PRIOR_SOURCE
    global PRIOR_DEVELOPMENT
    global PRIOR_INVENTORY
    global PRIOR_VIEW_RESULTS
    global PRIOR_COLUMN_RESULTS

    PRIOR_DEVELOPMENT = verify_archive(

        DEVELOPMENT_ARCHIVE,

        "803_hr_development_summary.json",

        DEVELOPMENT_SUMMARY_HASH,

        DEVELOPMENT_RUN,

        "41B",

        10
    )

    PRIOR_SOURCE = verify_archive(

        SOURCE_ARCHIVE,

        "812_hr_independent_source_summary.json",

        SOURCE_SUMMARY_HASH,

        SOURCE_RUN,

        "41C1",

        8
    )

    development_requirements = {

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
        "Development_Database_Published": True,
        "HR_SQL_Development_Passed": True,
        "Ready_For_Script_41C1": True,
        "Production_Database_Promoted": False
    }

    for field, expected in development_requirements.items():

        require(
            "Historical development",
            field,
            expected,
            PRIOR_DEVELOPMENT.get(field)
        )

    source_requirements = {

        "Previous_Development_Run_ID":
            DEVELOPMENT_RUN,

        "Previous_Development_Summary_SHA256":
            DEVELOPMENT_SUMMARY_HASH,

        "Controls_Assessed": 820,
        "Controls_Passed": 820,
        "Controls_Failed": 0,
        "Source_Level_Views_Validated": 17,
        "Source_Level_Rows_Assessed": 522975,
        "Source_Level_Columns_Validated": 166,
        "Cell_Comparisons": 5834328,
        "Cell_Differences": 0,
        "Numeric_Cell_Comparisons": 784039,
        "Expected_Null_Values": 308967,
        "Actual_Null_Values": 308967,
        "Missing_Analytical_Rows": 0,
        "Unexpected_Analytical_Rows": 0,
        "Null_Analytical_Keys": 0,
        "Duplicate_Analytical_Keys": 0,
        "Exception_Categories": 0,
        "Benchmarks_Assessed": 13,
        "Benchmarks_Passed": 13,
        "Deferred_Aggregation_Views": 8,
        "Deferred_Columns": 54,
        "Deferred_Cells": 2000,
        "All_Databases_Unchanged": True,
        "Database_SHA256_Before": EXPECTED_HASHES,
        "Database_SHA256_After": EXPECTED_HASHES,
        "HR_Independent_Source_Validation_Passed": True,
        "Ready_For_Script_41C2": True,
        "Ready_For_Script_41D": False,
        "Production_Database_Promoted": False
    }

    for field, expected in source_requirements.items():

        require(
            "Historical source validation",
            field,
            expected,
            PRIOR_SOURCE.get(field)
        )

    require(
        "Historical source validation",
        "Deferred view names",
        sorted(EXPECTED_AGGREGATIONS),
        sorted(PRIOR_SOURCE["Deferred_View_Names"])
    )

    for archive, filename, count in (

        (
            DEVELOPMENT_ARCHIVE,
            "802_hr_development_controls.csv",
            695
        ),

        (
            SOURCE_ARCHIVE,
            "811_hr_independent_source_controls.csv",
            820
        ),

        (
            DEVELOPMENT_ARCHIVE,
            "799_hr_development_benchmarks.csv",
            37
        ),

        (
            SOURCE_ARCHIVE,
            "809_hr_independent_source_benchmarks.csv",
            13
        )
    ):

        records = read_csv(
            archive / filename
        )

        require(
            "Historical evidence",
            f"{filename}: record count",
            count,
            len(records)
        )

        require(
            "Historical evidence",
            f"{filename}: failed records",
            0,
            sum(
                row["Status"] != "PASS"
                for row in records
            )
        )

    inventory_rows = read_csv(
        DEVELOPMENT_ARCHIVE
        / "795_hr_analytical_view_inventory.csv"
    )

    PRIOR_INVENTORY = {
        row["View"]: row
        for row in inventory_rows
    }

    require(
        "Historical inventory",
        "Unique analytical views",
        25,
        len(PRIOR_INVENTORY)
    )

    require(
        "Historical inventory",
        "Inventory record count",
        25,
        len(inventory_rows)
    )

    for name, expected in EXPECTED_AGGREGATIONS.items():

        row = PRIOR_INVENTORY[name]

        require(
            "Historical inventory",
            f"{name}: expected dimensions",
            expected,
            (
                int(row["Rows"]),
                int(row["Columns"]),
                int(row["Cells"])
            )
        )

    PRIOR_VIEW_RESULTS = read_csv(
        SOURCE_ARCHIVE
        / "805_hr_independent_view_inventory.csv"
    )

    PRIOR_COLUMN_RESULTS = read_csv(
        SOURCE_ARCHIVE
        / "806_hr_source_cell_reconciliation.csv"
    )

    require(
        "Historical coverage",
        "Previously validated view records",
        17,
        len(PRIOR_VIEW_RESULTS)
    )

    require(
        "Historical coverage",
        "Previously validated column records",
        166,
        len(PRIOR_COLUMN_RESULTS)
    )

    require(
        "Historical coverage",
        "Previously failed view records",
        0,
        sum(
            row["Status"] != "PASS"
            for row in PRIOR_VIEW_RESULTS
        )
    )

    require(
        "Historical coverage",
        "Previously failed column records",
        0,
        sum(
            row["Status"] != "PASS"
            for row in PRIOR_COLUMN_RESULTS
        )
    )

    require(
        "Historical coverage",
        "Previous cell comparisons",
        5834328,
        sum(
            int(row["Comparisons"])
            for row in PRIOR_COLUMN_RESULTS
        )
    )

    require(
        "Historical coverage",
        "Previous cell differences",
        0,
        sum(
            int(row["Differences"])
            for row in PRIOR_COLUMN_RESULTS
        )
    )

    require(
        "Historical coverage",
        "Unique previous view-column combinations",
        166,
        len({
            (row["View"], row["Column"])
            for row in PRIOR_COLUMN_RESULTS
        })
    )

    require(
        "Historical evidence",
        "Total verified evidence files",
        20,
        len(EVIDENCE)
    )


# ============================================================
# 4. VALIDATED DETAIL VIEW INPUTS
# ============================================================

def load_validated_view(name, fields=None):

    require(
        "Independent input",
        f"{name}: validated during 41C1",
        True,
        name in PRIOR_SOURCE["Validated_View_Names"]
    )

    rows = read_rows(
        DEVELOPMENT,
        name,
        fields
    )

    require(
        "Independent input",
        f"{name}: complete input rows",
        int(PRIOR_INVENTORY[name]["Rows"]),
        len(rows)
    )

    return rows


# ============================================================
# 5. INDEPENDENT RECONCILIATION ENGINE
# ============================================================

def reconcile(view, rows, fields, grain):

    require(
        "Aggregation coverage",
        f"{view}: not previously assessed",
        False,
        view in VALIDATED
    )

    expected_count, expected_columns, expected_cells = (
        EXPECTED_AGGREGATIONS[view]
    )

    require(
        "Aggregation schema",
        f"{view}: exact fields and order",
        fields,
        field_names(DEVELOPMENT, view)
    )

    require(
        "Aggregation schema",
        f"{view}: column count",
        expected_columns,
        len(fields)
    )

    require(
        "Aggregation schema",
        f"{view}: analytical grain",
        PRIOR_INVENTORY[view]["Analytical_Key"],
        "|".join(grain)
    )

    require(
        "Aggregation coverage",
        f"{view}: independently reconstructed rows",
        expected_count,
        len(rows)
    )

    expected_index = {}

    for row in rows:

        if set(row) != set(fields):

            raise RuntimeError(
                f"{view}: incomplete reconstructed schema"
            )

        key = tuple(
            row[field]
            for field in grain
        )

        if any(
            value is None
            or value == ""
            for value in key
        ):

            raise RuntimeError(
                f"{view}: invalid expected analytical key"
            )

        if key in expected_index:

            raise RuntimeError(
                f"{view}: duplicate expected key"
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
    null_keys = 0
    duplicate_keys = 0
    unexpected_rows = 0

    for record in DEVELOPMENT.execute(
        f"SELECT * FROM {q(view)}"
    ):

        actual_count += 1

        actual = dict(record)

        key = tuple(
            actual[field]
            for field in grain
        )

        if any(
            value is None
            or value == ""
            for value in key
        ):

            null_keys += 1
            continue

        if key in seen:

            duplicate_keys += 1
            continue

        seen.add(key)

        if key not in expected_index:

            unexpected_rows += 1
            continue

        expected = expected_index[key]

        for field in fields:

            left = expected[field]
            right = actual[field]

            profile = profiles[field]

            profile["Comparisons"] += 1

            profile["Expected_Nulls"] += int(
                left is None
            )

            profile["Actual_Nulls"] += int(
                right is None
            )

            profile["Numeric_Comparisons"] += int(
                isinstance(left, (int, Decimal))
            )

            if not equal(left, right):

                profile["Differences"] += 1

    missing_rows = len(
        set(expected_index) - seen
    )

    control(
        "Aggregation coverage",
        f"{view}: actual row count",
        expected_count,
        actual_count
    )

    for label, value in (

        ("Null analytical keys", null_keys),

        ("Duplicate analytical keys", duplicate_keys),

        ("Missing analytical rows", missing_rows),

        ("Unexpected analytical rows", unexpected_rows)
    ):

        control(
            "Aggregation coverage",
            f"{view}: {label}",
            0,
            value
        )

        if value:

            EXCEPTIONS.append({
                "View": view,
                "Column": None,
                "Exception_Type": label,
                "Affected_Count": value
            })

    comparisons = 0
    differences = 0

    for field, profile in profiles.items():

        comparisons += profile["Comparisons"]
        differences += profile["Differences"]

        control(
            "Cell reconciliation",
            f"{view}.{field}: comparisons",
            expected_count,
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

        passed = (

            profile["Comparisons"] == expected_count

            and profile["Differences"] == 0

            and profile["Expected_Nulls"]
                == profile["Actual_Nulls"]
        )

        RECONCILIATION.append({
            "View": view,
            "Column": field,
            **profile,
            "Status": "PASS" if passed else "FAIL"
        })

        if not passed:

            EXCEPTIONS.append({
                "View": view,
                "Column": field,
                "Exception_Type":
                    "INCOMPLETE_OR_DIFFERENT_CELLS",
                "Affected_Count":
                    profile["Differences"],
                "Missing_Comparisons":
                    expected_count - profile["Comparisons"]
            })

    control(
        "Aggregation coverage",
        f"{view}: complete analytical cells",
        expected_cells,
        comparisons
    )

    passed = (

        actual_count == expected_count

        and comparisons == expected_cells

        and differences == 0

        and null_keys == 0

        and duplicate_keys == 0

        and missing_rows == 0

        and unexpected_rows == 0
    )

    INVENTORY.append({
        "View": view,
        "Expected_Rows": expected_count,
        "Actual_Rows": actual_count,
        "Columns": len(fields),
        "Expected_Cells": expected_cells,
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
        f"{comparisons:,} cells, "
        f"{differences:,} differences"
    )


# ============================================================
# 6. WORKFORCE COMPOSITION
# ============================================================

def validate_workforce_composition(employees):

    groups = group_rows(

        employees,

        lambda row: (

            cost_center_key(row["CostCenterID"]),

            status_key(row["EmploymentStatus"])
        )
    )

    result = []

    for (center, status), rows in groups.items():

        result.append({

            "CostCenterKey": center,

            "EmploymentStatusKey": status,

            "RecordedEmployeeCount":
                len(rows),

            "RecordedActiveCount":
                sum(
                    row["IsActive"] == 1
                    for row in rows
                ),

            "RecordedInactiveCount":
                sum(
                    row["IsActive"] == 0
                    for row in rows
                ),

            "UnknownActiveStatusCount":
                sum(
                    row["IsActive"] not in (0, 1)
                    for row in rows
                )
        })

    reconcile(

        "vw_hr_workforce_composition",

        result,

        [
            "CostCenterKey",
            "EmploymentStatusKey",
            "RecordedEmployeeCount",
            "RecordedActiveCount",
            "RecordedInactiveCount",
            "UnknownActiveStatusCount"
        ],

        ["CostCenterKey", "EmploymentStatusKey"]
    )

    benchmark(
        "Workforce composition employee conservation",
        len(employees),
        sum(
            row["RecordedEmployeeCount"]
            for row in result
        )
    )

    benchmark(
        "Workforce active-status partition",
        len(employees),
        sum(

            row["RecordedActiveCount"]

            + row["RecordedInactiveCount"]

            + row["UnknownActiveStatusCount"]

            for row in result
        )
    )

    return result


# ============================================================
# 7. MONTHLY SCHEDULE
# ============================================================

def validate_monthly_schedule(roster):

    groups = group_rows(

        roster,

        lambda row: month_key(
            row["RosterDate"]
        )
    )

    result = []

    for month, rows in groups.items():

        result.append({

            "YearMonth": month,

            "RosterRecords":
                len(rows),

            "DistinctScheduledEmployees":
                distinct_count(
                    rows,
                    "EmployeeID"
                ),

            "RecordedScheduledHours":
                sum_field(
                    rows,
                    "ScheduledHours"
                ),

            "MissingScheduledHoursRecords":
                sum(
                    row["ScheduledHours"] is None
                    for row in rows
                )
        })

    reconcile(

        "vw_hr_monthly_schedule",

        result,

        [
            "YearMonth",
            "RosterRecords",
            "DistinctScheduledEmployees",
            "RecordedScheduledHours",
            "MissingScheduledHoursRecords"
        ],

        ["YearMonth"]
    )

    benchmark(
        "Monthly schedule record conservation",
        len(roster),
        sum(
            row["RosterRecords"]
            for row in result
        )
    )

    benchmark(
        "Scheduled hours conservation",
        sum_field(
            roster,
            "ScheduledHours"
        ),
        sum_field(
            result,
            "RecordedScheduledHours"
        )
    )

    benchmark(
        "Missing scheduled hours conservation",
        sum(
            row["ScheduledHours"] is None
            for row in roster
        ),
        sum(
            row["MissingScheduledHoursRecords"]
            for row in result
        )
    )

    return result


# ============================================================
# 8. MONTHLY ATTENDANCE
# ============================================================

def validate_monthly_attendance(clock):

    groups = group_rows(

        clock,

        lambda row: month_key(
            row["WorkDate"]
        )
    )

    result = []

    for month, rows in groups.items():

        result.append({

            "YearMonth": month,

            "ClockRecords":
                len(rows),

            "DistinctRecordedEmployees":
                distinct_count(
                    rows,
                    "EmployeeID"
                ),

            "RecordedRegularHours":
                sum_field(
                    rows,
                    "RegularHours"
                ),

            "RecordedOvertimeHours":
                sum_field(
                    rows,
                    "OvertimeHours"
                ),

            "RecordedTotalHours":
                sum_field(
                    rows,
                    "RecordedTotalHours"
                ),

            "IncompleteClockRecords":
                sum(
                    row["IncompleteClockFlag"]
                    for row in rows
                ),

            "MissingTotalHoursRecords":
                sum(
                    row["RecordedTotalHours"] is None
                    for row in rows
                )
        })

    reconcile(

        "vw_hr_monthly_attendance",

        result,

        [
            "YearMonth",
            "ClockRecords",
            "DistinctRecordedEmployees",
            "RecordedRegularHours",
            "RecordedOvertimeHours",
            "RecordedTotalHours",
            "IncompleteClockRecords",
            "MissingTotalHoursRecords"
        ],

        ["YearMonth"]
    )

    benchmark(
        "Monthly attendance record conservation",
        len(clock),
        sum(
            row["ClockRecords"]
            for row in result
        )
    )

    for source_field, target_field in (

        (
            "RegularHours",
            "RecordedRegularHours"
        ),

        (
            "OvertimeHours",
            "RecordedOvertimeHours"
        ),

        (
            "RecordedTotalHours",
            "RecordedTotalHours"
        )
    ):

        benchmark(
            f"Attendance {source_field} conservation",
            sum_field(clock, source_field),
            sum_field(result, target_field)
        )

    benchmark(
        "Incomplete clock record conservation",
        3,
        sum(
            row["IncompleteClockRecords"]
            for row in result
        )
    )

    benchmark(
        "Missing total clock hours conservation",
        sum(
            row["RecordedTotalHours"] is None
            for row in clock
        ),
        sum(
            row["MissingTotalHoursRecords"]
            for row in result
        )
    )

    return result


# ============================================================
# 9. MONTHLY ABSENCE
# ============================================================

def validate_monthly_absence(absences):

    groups = group_rows(

        absences,

        lambda row: month_key(
            row["AbsenceDate"]
        )
    )

    result = []

    for month, rows in groups.items():

        paid = nullable_sum(

            row["HoursAbsent"]
            if row["IsPaid"] == 1
            else 0

            for row in rows
        )

        unpaid = nullable_sum(

            row["HoursAbsent"]
            if row["IsPaid"] == 0
            else 0

            for row in rows
        )

        unknown = nullable_sum(

            row["HoursAbsent"]
            if row["IsPaid"] not in (0, 1)
            else 0

            for row in rows
        )

        result.append({

            "YearMonth": month,

            "AbsenceRecords":
                len(rows),

            "RecordedAbsenceHours":
                sum_field(
                    rows,
                    "HoursAbsent"
                ),

            "RecordedPaidAbsenceHours":
                paid,

            "RecordedUnpaidAbsenceHours":
                unpaid,

            "UnknownPaymentStatusHours":
                unknown,

            "MissingAbsenceHoursRecords":
                sum(
                    row["HoursAbsent"] is None
                    for row in rows
                )
        })

    reconcile(

        "vw_hr_monthly_absence",

        result,

        [
            "YearMonth",
            "AbsenceRecords",
            "RecordedAbsenceHours",
            "RecordedPaidAbsenceHours",
            "RecordedUnpaidAbsenceHours",
            "UnknownPaymentStatusHours",
            "MissingAbsenceHoursRecords"
        ],

        ["YearMonth"]
    )

    benchmark(
        "Monthly absence record conservation",
        len(absences),
        sum(
            row["AbsenceRecords"]
            for row in result
        )
    )

    benchmark(
        "Absence hours conservation",
        sum_field(
            absences,
            "HoursAbsent"
        ),
        sum_field(
            result,
            "RecordedAbsenceHours"
        )
    )

    benchmark(
        "Missing absence hours conservation",
        sum(
            row["HoursAbsent"] is None
            for row in absences
        ),
        sum(
            row["MissingAbsenceHoursRecords"]
            for row in result
        )
    )

    benchmark(
        "Absence payment classification partition",
        sum_field(
            absences,
            "HoursAbsent"
        ),
        nullable_sum(

            row[field]

            for row in result

            for field in (
                "RecordedPaidAbsenceHours",
                "RecordedUnpaidAbsenceHours",
                "UnknownPaymentStatusHours"
            )
        )
    )

    return result


# ============================================================
# 10. MONTHLY OVERTIME
# ============================================================

def validate_monthly_overtime(approvals, clock):

    approval_groups = group_rows(

        approvals,

        lambda row: month_key(
            row["WorkDate"]
        )
    )

    clock_groups = group_rows(

        clock,

        lambda row: month_key(
            row["WorkDate"]
        )
    )

    months = (
        set(approval_groups)
        | set(clock_groups)
    )

    result = []

    for month in sorted(months):

        a = approval_groups.get(month)
        c = clock_groups.get(month)

        result.append({

            "YearMonth": month,

            "ApprovalRecords":
                len(a)
                if a is not None
                else None,

            "RecordedRequestedHours":
                sum_field(
                    a,
                    "RequestedHours"
                )
                if a is not None
                else None,

            "RecordedApprovedHours":
                sum_field(
                    a,
                    "ApprovedHours"
                )
                if a is not None
                else None,

            "RecordedClockOvertimeHours":
                sum_field(
                    c,
                    "OvertimeHours"
                )
                if c is not None
                else None
        })

    reconcile(

        "vw_hr_monthly_overtime",

        result,

        [
            "YearMonth",
            "ApprovalRecords",
            "RecordedRequestedHours",
            "RecordedApprovedHours",
            "RecordedClockOvertimeHours"
        ],

        ["YearMonth"]
    )

    benchmark(
        "Overtime approval record conservation",
        len(approvals),
        sum(
            row["ApprovalRecords"] or 0
            for row in result
        )
    )

    benchmark(
        "Requested overtime hours conservation",
        sum_field(
            approvals,
            "RequestedHours"
        ),
        sum_field(
            result,
            "RecordedRequestedHours"
        )
    )

    benchmark(
        "Approved overtime hours conservation",
        sum_field(
            approvals,
            "ApprovedHours"
        ),
        sum_field(
            result,
            "RecordedApprovedHours"
        )
    )

    benchmark(
        "Clock overtime hours conservation",
        sum_field(
            clock,
            "OvertimeHours"
        ),
        sum_field(
            result,
            "RecordedClockOvertimeHours"
        )
    )

    return result


# ============================================================
# 11. COST CENTER PERFORMANCE
# ============================================================

def validate_cost_center_performance(
    employees,
    cost_centers
):

    center_index = {
        row["CostCenterID"]: row
        for row in cost_centers
    }

    require(
        "Relationship",
        "Cost center key uniqueness",
        len(cost_centers),
        len(center_index)
    )

    groups = group_rows(

        employees,

        lambda row: cost_center_key(
            row["CostCenterID"]
        )
    )

    result = []

    for center, rows in groups.items():

        matched = [

            center_index.get(
                row["CostCenterID"]
            )

            if row["CostCenterID"] is not None

            else None

            for row in rows
        ]

        names = [

            record["CostCenterName"]

            for record in matched

            if record is not None

            and record["CostCenterName"] is not None
        ]

        result.append({

            "CostCenterKey": center,

            "CostCenterName":
                max(names)
                if names
                else None,

            "RecordedEmployeeCount":
                len(rows),

            "RecordedActiveCount":
                sum(
                    row["IsActive"] == 1
                    for row in rows
                ),

            "RecordedInactiveCount":
                sum(
                    row["IsActive"] == 0
                    for row in rows
                ),

            "UnmatchedCostCenterRecords":
                sum(
                    record is None
                    for record in matched
                )
        })

    reconcile(

        "vw_hr_cost_center_performance",

        result,

        [
            "CostCenterKey",
            "CostCenterName",
            "RecordedEmployeeCount",
            "RecordedActiveCount",
            "RecordedInactiveCount",
            "UnmatchedCostCenterRecords"
        ],

        ["CostCenterKey"]
    )

    benchmark(
        "Cost center employee conservation",
        len(employees),
        sum(
            row["RecordedEmployeeCount"]
            for row in result
        )
    )

    benchmark(
        "Cost center active employee conservation",
        sum(
            row["IsActive"] == 1
            for row in employees
        ),
        sum(
            row["RecordedActiveCount"]
            for row in result
        )
    )

    benchmark(
        "Cost center inactive employee conservation",
        sum(
            row["IsActive"] == 0
            for row in employees
        ),
        sum(
            row["RecordedInactiveCount"]
            for row in result
        )
    )

    benchmark(
        "Cost center unmatched reference conservation",
        sum(
            row["CostCenterID"] is None

            or row["CostCenterID"] not in center_index

            for row in employees
        ),
        sum(
            row["UnmatchedCostCenterRecords"]
            for row in result
        )
    )

    return result


# ============================================================
# 12. CONSOLIDATED MONTHLY PERFORMANCE
# ============================================================

def validate_monthly_performance(

    schedule,

    attendance,

    absence,

    overtime,

    manufacturing,

    service,

    events
):

    schedule_index = {
        row["YearMonth"]: row
        for row in schedule
    }

    attendance_index = {
        row["YearMonth"]: row
        for row in attendance
    }

    absence_index = {
        row["YearMonth"]: row
        for row in absence
    }

    overtime_index = {
        row["YearMonth"]: row
        for row in overtime
    }

    manufacturing_groups = group_rows(

        manufacturing,

        lambda row: month_key(
            row["WorkDate"]
        )
    )

    service_groups = group_rows(

        service,

        lambda row: month_key(
            row["WorkDate"]
        )
    )

    event_groups = group_rows(

        events,

        lambda row: month_key(
            row["EventDate"]
        )
    )

    manufacturing_index = {

        month: {
            "ManufacturingAllocatedHours":
                sum_field(
                    rows,
                    "RecordedAllocatedHours"
                )
        }

        for month, rows in manufacturing_groups.items()
    }

    service_index = {

        month: {

            "ServiceBillableHours":
                sum_field(
                    rows,
                    "BillableHours"
                ),

            "ServiceNonBillableHours":
                sum_field(
                    rows,
                    "NonBillableHours"
                )
        }

        for month, rows in service_groups.items()
    }

    event_index = {}

    for month, rows in event_groups.items():

        event_index[month] = {

            "RecordedHireEvents":
                sum(
                    row["EventType"] == "Hire"
                    for row in rows
                ),

            "RecordedTerminationEvents":
                sum(
                    row["EventType"] == "Termination"
                    for row in rows
                )
        }

    months = (

        set(schedule_index)

        | set(attendance_index)

        | set(absence_index)

        | set(overtime_index)

        | set(manufacturing_index)

        | set(service_index)

        | set(event_index)
    )

    result = []

    for month in sorted(months):

        s = schedule_index.get(month, {})
        a = attendance_index.get(month, {})
        b = absence_index.get(month, {})
        o = overtime_index.get(month, {})
        f = manufacturing_index.get(month, {})
        v = service_index.get(month, {})
        e = event_index.get(month, {})

        result.append({

            "YearMonth": month,

            "RecordedScheduledHours":
                s.get("RecordedScheduledHours"),

            "RecordedRegularHours":
                a.get("RecordedRegularHours"),

            "RecordedOvertimeHours":
                a.get("RecordedOvertimeHours"),

            "RecordedTotalHours":
                a.get("RecordedTotalHours"),

            "RecordedAbsenceHours":
                b.get("RecordedAbsenceHours"),

            "RecordedRequestedHours":
                o.get("RecordedRequestedHours"),

            "RecordedApprovedHours":
                o.get("RecordedApprovedHours"),

            "ManufacturingAllocatedHours":
                f.get("ManufacturingAllocatedHours"),

            "ServiceBillableHours":
                v.get("ServiceBillableHours"),

            "ServiceNonBillableHours":
                v.get("ServiceNonBillableHours"),

            "RecordedHireEvents":
                e.get("RecordedHireEvents"),

            "RecordedTerminationEvents":
                e.get("RecordedTerminationEvents"),

            "IncompleteClockRecords":
                a.get("IncompleteClockRecords")
        })

    reconcile(

        "vw_hr_monthly_performance",

        result,

        [
            "YearMonth",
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

        ["YearMonth"]
    )

    benchmark(
        "Monthly performance union of months",
        68,
        len(months)
    )

    for source_rows, source_field, target_field in (

        (
            schedule,
            "RecordedScheduledHours",
            "RecordedScheduledHours"
        ),

        (
            attendance,
            "RecordedRegularHours",
            "RecordedRegularHours"
        ),

        (
            attendance,
            "RecordedOvertimeHours",
            "RecordedOvertimeHours"
        ),

        (
            attendance,
            "RecordedTotalHours",
            "RecordedTotalHours"
        ),

        (
            absence,
            "RecordedAbsenceHours",
            "RecordedAbsenceHours"
        ),

        (
            overtime,
            "RecordedRequestedHours",
            "RecordedRequestedHours"
        ),

        (
            overtime,
            "RecordedApprovedHours",
            "RecordedApprovedHours"
        ),

        (
            manufacturing,
            "RecordedAllocatedHours",
            "ManufacturingAllocatedHours"
        ),

        (
            service,
            "BillableHours",
            "ServiceBillableHours"
        ),

        (
            service,
            "NonBillableHours",
            "ServiceNonBillableHours"
        )
    ):

        benchmark(
            f"Monthly performance: {target_field}",
            sum_field(
                source_rows,
                source_field
            ),
            sum_field(
                result,
                target_field
            )
        )

    benchmark(
        "Monthly performance recorded hires",
        120,
        sum(
            row["RecordedHireEvents"] or 0
            for row in result
        )
    )

    benchmark(
        "Monthly performance recorded terminations",
        13,
        sum(
            row["RecordedTerminationEvents"] or 0
            for row in result
        )
    )

    benchmark(
        "Monthly performance incomplete clock records",
        3,
        sum(
            row["IncompleteClockRecords"] or 0
            for row in result
        )
    )

    return result


# ============================================================
# 13. DATA QUALITY RECONSTRUCTION
# ============================================================

def validate_data_quality(

    clock,

    punch_reconciliation,

    roster_reconciliation,

    labor_reconciliation
):

    employee_records = read_rows(

        SOURCE,

        "Employee",

        ["EmployeeID", "ManagerID"]
    )

    approval_records = read_rows(

        SOURCE,

        "OvertimeApproval",

        ["OvertimeApprovalID"]
    )

    employee_ids = {

        row["EmployeeID"]

        for row in employee_records

        if row["EmployeeID"] is not None
    }

    approval_ids = {

        row["OvertimeApprovalID"]

        for row in approval_records

        if row["OvertimeApprovalID"] is not None
    }

    unresolved_managers = sum(

        row["ManagerID"] is not None

        and str(row["ManagerID"]).strip(" ") != ""

        and row["ManagerID"] not in employee_ids

        for row in employee_records
    )

    unresolved_overtime = sum(

        row["OvertimeHours"] is not None

        and row["OvertimeHours"] > 0

        and row["RecordedOvertimeApprovalID"]
            not in approval_ids

        for row in clock
    )

    roster_counts = Counter(

        row["ReconciliationStatus"]

        for row in roster_reconciliation
    )

    definitions = [

        (
            "HR_DQ_001",
            "Incomplete clock records",

            sum(
                row["IncompleteClockFlag"] == 1
                for row in clock
            )
        ),

        (
            "HR_DQ_002",
            "Clock records with odd punch counts",

            sum(
                row["OddPunchCountFlag"] == 1
                for row in punch_reconciliation
            )
        ),

        (
            "HR_DQ_003",
            "Clock records without punches",

            sum(
                row["NoPunchRecordsFlag"] == 1
                for row in punch_reconciliation
            )
        ),

        (
            "HR_DQ_004",
            "Missing roster references",

            roster_counts["MISSING_REFERENCE"]
        ),

        (
            "HR_DQ_005",
            "Unmatched roster references",

            roster_counts["UNMATCHED_REFERENCE"]
        ),

        (
            "HR_DQ_006",
            "Roster employee mismatches",

            roster_counts["EMPLOYEE_MISMATCH"]
        ),

        (
            "HR_DQ_007",
            "Roster date mismatches",

            roster_counts["DATE_MISMATCH"]
        ),

        (
            "HR_DQ_008",
            "Roster shift mismatches",

            roster_counts["SHIFT_MISMATCH"]
        ),

        (
            "HR_DQ_009",
            "Manufacturing employee-days without clock records",

            sum(

                row["HasManufacturingRecords"] == 1

                and row["HasClockRecords"] == 0

                for row in labor_reconciliation
            )
        ),

        (
            "HR_DQ_010",
            "Service employee-days without clock records",

            sum(

                row["HasServiceRecords"] == 1

                and row["HasClockRecords"] == 0

                for row in labor_reconciliation
            )
        ),

        (
            "HR_DQ_011",
            "Employee manager references unresolved",

            unresolved_managers
        ),

        (
            "HR_DQ_012",
            "Positive overtime without exact approval reference",

            unresolved_overtime
        )
    ]

    result = [

        {
            "DiagnosticCode": code,
            "Diagnostic": description,
            "AffectedRecords": count
        }

        for code, description, count in definitions
    ]

    reconcile(

        "vw_hr_data_quality",

        result,

        [
            "DiagnosticCode",
            "Diagnostic",
            "AffectedRecords"
        ],

        ["DiagnosticCode"]
    )

    counts = {

        row["DiagnosticCode"]:
            row["AffectedRecords"]

        for row in result
    }

    for code, expected in {

        "HR_DQ_001": 3,

        "HR_DQ_002": 3,

        "HR_DQ_009": 3,

        "HR_DQ_010": 2135,

        "HR_DQ_011": 119,

        "HR_DQ_012": 23268

    }.items():

        benchmark(
            f"{code}: previous independent finding",
            expected,
            counts[code]
        )

    return result


# ============================================================
# 14. CONSOLIDATED VALIDATION COVERAGE
# ============================================================

def consolidate_validation():

    require(
        "Consolidated coverage",
        "All eight supplementary views assessed",
        sorted(EXPECTED_AGGREGATIONS),
        sorted(VALIDATED)
    )

    require(
        "Consolidated coverage",
        "Supplementary rows",
        244,
        sum(
            row["Actual_Rows"]
            for row in INVENTORY
        )
    )

    require(
        "Consolidated coverage",
        "Supplementary columns",
        54,
        len(RECONCILIATION)
    )

    require(
        "Consolidated coverage",
        "Supplementary cell comparisons",
        2000,
        sum(
            row["Comparisons"]
            for row in RECONCILIATION
        )
    )

    previous_names = {
        row["View"]
        for row in PRIOR_VIEW_RESULTS
    }

    require(
        "Consolidated coverage",
        "No overlapping view coverage",
        [],
        sorted(
            previous_names & VALIDATED
        )
    )

    require(
        "Consolidated coverage",
        "All 25 HR views covered",
        sorted(PRIOR_INVENTORY),
        sorted(previous_names | VALIDATED)
    )

    previous_columns = {

        (row["View"], row["Column"])

        for row in PRIOR_COLUMN_RESULTS
    }

    current_columns = {

        (row["View"], row["Column"])

        for row in RECONCILIATION
    }

    require(
        "Consolidated coverage",
        "No overlapping column coverage",
        0,
        len(
            previous_columns & current_columns
        )
    )

    require(
        "Consolidated coverage",
        "Unique independently assessed columns",
        220,
        len(
            previous_columns | current_columns
        )
    )

    actual_columns = {

        (view, field)

        for view in PRIOR_INVENTORY

        for field in field_names(
            DEVELOPMENT,
            view
        )
    }

    require(
        "Consolidated coverage",
        "Exact enterprise HR column coverage",
        True,
        actual_columns
        == previous_columns | current_columns
    )

    for stage, records in (

        ("41C1", PRIOR_VIEW_RESULTS),

        ("41C2", INVENTORY)
    ):

        for row in records:

            view = row["View"]

            expected = PRIOR_INVENTORY[view]

            for field, expected_field in (

                ("Actual_Rows", "Rows"),

                ("Columns", "Columns"),

                ("Cell_Comparisons", "Cells")
            ):

                require(
                    "Consolidated coverage",
                    f"{view}: {field}",
                    int(expected[expected_field]),
                    int(row[field])
                )

            require(
                "Consolidated coverage",
                f"{view}: analytical key",
                expected["Analytical_Key"],
                row["Analytical_Key"]
            )

            for field in (

                "Cell_Differences",

                "Missing_Rows",

                "Unexpected_Rows",

                "Null_Keys",

                "Duplicate_Keys"
            ):

                require(
                    "Consolidated coverage",
                    f"{view}: {field}",
                    0,
                    int(row[field])
                )

            require(
                "Consolidated coverage",
                f"{view}: validation status",
                "PASS",
                row["Status"]
            )

            CONSOLIDATED.append({

                "View": view,

                "Validation_Stage": stage,

                "Rows": int(row["Actual_Rows"]),

                "Columns": int(row["Columns"]),

                "Cell_Comparisons":
                    int(row["Cell_Comparisons"]),

                "Cell_Differences":
                    int(row["Cell_Differences"]),

                "Missing_Rows":
                    int(row["Missing_Rows"]),

                "Unexpected_Rows":
                    int(row["Unexpected_Rows"]),

                "Null_Keys":
                    int(row["Null_Keys"]),

                "Duplicate_Keys":
                    int(row["Duplicate_Keys"]),

                "Analytical_Key":
                    row["Analytical_Key"],

                "Status":
                    row["Status"]
            })

    require(
        "Consolidated coverage",
        "Total validated views",
        25,
        len(CONSOLIDATED)
    )

    require(
        "Consolidated coverage",
        "Total validated rows",
        523219,
        sum(
            row["Rows"]
            for row in CONSOLIDATED
        )
    )

    require(
        "Consolidated coverage",
        "Total validated columns",
        220,
        sum(
            row["Columns"]
            for row in CONSOLIDATED
        )
    )

    require(
        "Consolidated coverage",
        "Total independent cell comparisons",
        5836328,
        sum(
            row["Cell_Comparisons"]
            for row in CONSOLIDATED
        )
    )

    require(
        "Consolidated coverage",
        "Total independent cell differences",
        0,
        sum(
            row["Cell_Differences"]
            for row in CONSOLIDATED
        )
    )


# ============================================================
# 15. REPORT GENERATION
# ============================================================

def generate_reports():

    reports = {

        "813_hr_aggregation_evidence.csv":
            EVIDENCE,

        "814_hr_aggregation_view_inventory.csv":
            INVENTORY,

        "815_hr_aggregation_cell_reconciliation.csv":
            RECONCILIATION,

        "816_hr_aggregation_validation_exceptions.csv":
            EXCEPTIONS,

        "817_hr_aggregation_benchmarks.csv":
            BENCHMARKS,

        "818_hr_consolidated_view_validation.csv":
            CONSOLIDATED,

        "819_hr_aggregation_database_preservation.csv":
            PRESERVATION,

        "820_hr_aggregation_validation_controls.csv":
            CONTROLS
    }

    for name, rows in reports.items():

        write_csv(name, rows)

    report_hashes = {

        name: sha256_file(
            ARCHIVE / name
        )

        for name in reports
    }

    failed = sum(

        row["Status"] != "PASS"

        for row in CONTROLS
    )

    unchanged = (

        len(BEFORE) == 7

        and BEFORE == AFTER

        and BEFORE == EXPECTED_HASHES
    )

    supplementary_views = sum(

        row["Status"] == "PASS"

        for row in INVENTORY
    )

    supplementary_columns = sum(

        row["Status"] == "PASS"

        for row in RECONCILIATION
    )

    supplementary_cells = sum(

        row["Comparisons"]

        for row in RECONCILIATION
    )

    supplementary_differences = sum(

        row["Differences"]

        for row in RECONCILIATION
    )

    combined_views = len(CONSOLIDATED)

    combined_columns = sum(

        row["Columns"]

        for row in CONSOLIDATED
    )

    combined_cells = sum(

        row["Cell_Comparisons"]

        for row in CONSOLIDATED
    )

    combined_differences = sum(

        row["Cell_Differences"]

        for row in CONSOLIDATED
    )

    passed = (

        ERROR is None

        and failed == 0

        and unchanged

        and supplementary_views == 8

        and supplementary_columns == 54

        and supplementary_cells == 2000

        and supplementary_differences == 0

        and combined_views == 25

        and combined_columns == 220

        and combined_cells == 5836328

        and combined_differences == 0

        and not EXCEPTIONS

        and len(EVIDENCE) == 20
    )

    summary = {

        "Run_ID": RUN_ID,

        "Script": "41C2",

        "Script_Version": VERSION,

        "Previous_Development_Run_ID":
            DEVELOPMENT_RUN,

        "Previous_Development_Summary_SHA256":
            DEVELOPMENT_SUMMARY_HASH,

        "Previous_Source_Validation_Run_ID":
            SOURCE_RUN,

        "Previous_Source_Validation_Summary_SHA256":
            SOURCE_SUMMARY_HASH,

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Controls_Assessed":
            len(CONTROLS),

        "Controls_Passed":
            len(CONTROLS) - failed,

        "Controls_Failed":
            failed,

        "Previous_Independent_Controls":
            PRIOR_SOURCE.get("Controls_Assessed", 0),

        "Combined_Independent_Controls":
            PRIOR_SOURCE.get("Controls_Assessed", 0)
            + len(CONTROLS),

        "Previous_Validated_Views":
            PRIOR_SOURCE.get(
                "Source_Level_Views_Validated",
                0
            ),

        "Supplementary_Views_Assessed":
            len(INVENTORY),

        "Supplementary_Views_Validated":
            supplementary_views,

        "Combined_Validated_Views":
            combined_views,

        "Previous_Validated_Columns":
            PRIOR_SOURCE.get(
                "Source_Level_Columns_Validated",
                0
            ),

        "Supplementary_Columns_Validated":
            supplementary_columns,

        "Combined_Validated_Columns":
            combined_columns,

        "Supplementary_Rows_Assessed":
            sum(
                row["Actual_Rows"]
                for row in INVENTORY
            ),

        "Combined_Analytical_Rows":
            sum(
                row["Rows"]
                for row in CONSOLIDATED
            ),

        "Previous_Cell_Comparisons":
            PRIOR_SOURCE.get("Cell_Comparisons", 0),

        "Supplementary_Cell_Comparisons":
            supplementary_cells,

        "Combined_Cell_Comparisons":
            combined_cells,

        "Supplementary_Cell_Differences":
            supplementary_differences,

        "Combined_Cell_Differences":
            combined_differences,

        "Supplementary_Numeric_Cell_Comparisons":
            sum(
                row["Numeric_Comparisons"]
                for row in RECONCILIATION
            ),

        "Supplementary_Expected_Nulls":
            sum(
                row["Expected_Nulls"]
                for row in RECONCILIATION
            ),

        "Supplementary_Actual_Nulls":
            sum(
                row["Actual_Nulls"]
                for row in RECONCILIATION
            ),

        "Combined_Expected_Nulls":
            PRIOR_SOURCE.get("Expected_Null_Values", 0)
            + sum(
                row["Expected_Nulls"]
                for row in RECONCILIATION
            ),

        "Combined_Actual_Nulls":
            PRIOR_SOURCE.get("Actual_Null_Values", 0)
            + sum(
                row["Actual_Nulls"]
                for row in RECONCILIATION
            ),

        "Combined_Missing_Analytical_Rows":
            sum(
                row["Missing_Rows"]
                for row in CONSOLIDATED
            ),

        "Combined_Unexpected_Analytical_Rows":
            sum(
                row["Unexpected_Rows"]
                for row in CONSOLIDATED
            ),

        "Combined_Null_Analytical_Keys":
            sum(
                row["Null_Keys"]
                for row in CONSOLIDATED
            ),

        "Combined_Duplicate_Analytical_Keys":
            sum(
                row["Duplicate_Keys"]
                for row in CONSOLIDATED
            ),

        "Aggregation_Benchmarks_Assessed":
            len(BENCHMARKS),

        "Aggregation_Benchmarks_Passed":
            sum(
                row["Status"] == "PASS"
                for row in BENCHMARKS
            ),

        "Previous_Independent_Benchmarks":
            PRIOR_SOURCE.get("Benchmarks_Assessed", 0),

        "Combined_Independent_Benchmarks":
            PRIOR_SOURCE.get("Benchmarks_Assessed", 0)
            + len(BENCHMARKS),

        "Development_Benchmarks_Previously_Verified":
            PRIOR_DEVELOPMENT.get("Benchmarks_Passed", 0),

        "Exception_Categories":
            len(EXCEPTIONS),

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

        "Full_Independent_View_Coverage":
            passed,

        "Full_Independent_Column_Coverage":
            passed,

        "Independent_Aggregation_Validation_Passed":
            passed,

        "HR_Independent_Validation_Passed":
            passed,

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

        "Final_Aggregation_Certification_Completed":
            False,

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

        "Ready_For_Script_41D":
            passed,

        "Production_Database_Promoted":
            False,

        "Execution_Error":
            ERROR,

        "Execution_Time_Seconds":
            round(
                time.perf_counter() - START,
                2
            ),

        "Run_Archive":
            str(ARCHIVE),

        "Report_SHA256":
            report_hashes
    }

    summary_path = (

        ARCHIVE
        / "821_hr_consolidated_validation_summary.json"
    )

    summary_path.write_text(

        json.dumps(
            summary,
            indent=2
        ),

        encoding="utf-8"
    )

    if passed:

        for name in [
            *reports,
            summary_path.name
        ]:

            shutil.copy2(

                ARCHIVE / name,

                VALIDATION_DIR
                / f"{RUN_ID}_{name}"
            )

    return summary


# ============================================================
# 16. MAIN EXECUTION
# ============================================================

def main():

    global SOURCE
    global DEVELOPMENT
    global BEFORE
    global AFTER
    global ERROR

    print("=" * 75)
    print("HR INDEPENDENT AGGREGATION VALIDATION")
    print("=" * 75)

    print(f"Run ID: {RUN_ID}")
    print(f"Script version: {VERSION}")
    print(f"Development run: {DEVELOPMENT_RUN}")
    print(f"Source validation run: {SOURCE_RUN}")
    print("Database access: READ ONLY")

    print("=" * 75)

    try:

        log("[1/12] Verifying protected databases")

        BEFORE = database_fingerprints()

        require(
            "Database protection",
            "All seven database fingerprints",
            EXPECTED_HASHES,
            BEFORE
        )

        log("[2/12] Verifying historical evidence")

        verify_historical_evidence()

        log("[3/12] Opening read-only connections")

        SOURCE = readonly_connection(
            DATABASES["Production"]
        )

        DEVELOPMENT = readonly_connection(
            DATABASES["HR Development"]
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

        hr_views = [

            row[0]

            for row in DEVELOPMENT.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'view'
                ORDER BY name
                """
            )

            if row[0].startswith("vw_hr_")
        ]

        require(
            "Enterprise continuity",
            "Exact HR view inventory",
            sorted(PRIOR_INVENTORY),
            hr_views
        )

        log("[4/12] Loading validated detail inputs")

        employees = load_validated_view(

            "vw_hr_employee",

            [
                "EmployeeID",
                "CostCenterID",
                "EmploymentStatus",
                "IsActive"
            ]
        )

        cost_centers = load_validated_view(

            "vw_hr_cost_center",

            [
                "CostCenterID",
                "CostCenterName"
            ]
        )

        roster = load_validated_view(

            "vw_hr_shift_roster",

            [
                "EmployeeID",
                "RosterDate",
                "ScheduledHours"
            ]
        )

        clock = load_validated_view(

            "vw_hr_time_clock",

            [
                "EmployeeID",
                "WorkDate",
                "RegularHours",
                "OvertimeHours",
                "RecordedTotalHours",
                "IncompleteClockFlag",
                "RecordedOvertimeApprovalID"
            ]
        )

        absences = load_validated_view(

            "vw_hr_absence",

            [
                "AbsenceDate",
                "HoursAbsent",
                "IsPaid"
            ]
        )

        approvals = load_validated_view(

            "vw_hr_overtime_approval",

            [
                "WorkDate",
                "RequestedHours",
                "ApprovedHours"
            ]
        )

        manufacturing = load_validated_view(

            "vw_hr_manufacturing_labor",

            [
                "WorkDate",
                "RecordedAllocatedHours"
            ]
        )

        service = load_validated_view(

            "vw_hr_service_labor",

            [
                "WorkDate",
                "BillableHours",
                "NonBillableHours"
            ]
        )

        events = load_validated_view(

            "vw_hr_employment_events",

            [
                "EventType",
                "EventDate"
            ]
        )

        punches = load_validated_view(

            "vw_hr_punch_reconciliation",

            [
                "OddPunchCountFlag",
                "NoPunchRecordsFlag"
            ]
        )

        roster_reconciliation = load_validated_view(

            "vw_hr_roster_reconciliation",

            ["ReconciliationStatus"]
        )

        labor_reconciliation = load_validated_view(

            "vw_hr_labor_reconciliation",

            [
                "HasClockRecords",
                "HasManufacturingRecords",
                "HasServiceRecords"
            ]
        )

        log("[5/12] Validating workforce composition")

        validate_workforce_composition(
            employees
        )

        log("[6/12] Validating monthly scheduling")

        schedule = validate_monthly_schedule(
            roster
        )

        log("[7/12] Validating monthly attendance")

        attendance = validate_monthly_attendance(
            clock
        )

        log("[8/12] Validating monthly absence and overtime")

        absence = validate_monthly_absence(
            absences
        )

        overtime = validate_monthly_overtime(
            approvals,
            clock
        )

        log("[9/12] Validating cost center performance")

        validate_cost_center_performance(
            employees,
            cost_centers
        )

        log("[10/12] Validating consolidated monthly performance")

        validate_monthly_performance(

            schedule,

            attendance,

            absence,

            overtime,

            manufacturing,

            service,

            events
        )

        log("[11/12] Validating data quality indicators")

        validate_data_quality(

            clock,

            punches,

            roster_reconciliation,

            labor_reconciliation
        )

        log("[12/12] Consolidating independent validation")

        consolidate_validation()

        require(
            "Final independent validation",
            "Failed controls",
            0,
            sum(
                row["Status"] != "PASS"
                for row in CONTROLS
            )
        )

    except Exception as exc:

        ERROR = (
            f"{type(exc).__name__}: {exc}"
        )

        log(
            f"VALIDATION ERROR: {ERROR}"
        )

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

                    "Status":
                        "PASS"
                        if unchanged
                        else "FAIL"
                })

        except Exception as exc:

            message = (
                f"{type(exc).__name__}: {exc}"
            )

            ERROR = (

                f"{ERROR}; {message}"

                if ERROR

                else message
            )

    summary = generate_reports()

    print()
    print("=" * 75)
    print("HR INDEPENDENT AGGREGATION VALIDATION COMPLETION")
    print("=" * 75)

    excluded = {

        "Database_SHA256_Before",

        "Database_SHA256_After",

        "Report_SHA256"
    }

    for key, value in summary.items():

        if key not in excluded:

            print(
                f"{key.replace('_', ' ')}: {value}"
            )

    print("=" * 75)

    print("\nFINAL SUMMARY JSON")

    print(
        json.dumps(
            summary,
            indent=2
        )
    )

    return (

        0

        if summary[
            "HR_Independent_Validation_Passed"
        ]

        else 1
    )


if __name__ == "__main__":

    sys.exit(main())