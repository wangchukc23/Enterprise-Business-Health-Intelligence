
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
Script 37C2 - Inventory Independent Aggregation Validation
Version: 1.1

Purpose:
    Independently reconstruct eight inventory aggregate views,
    reconcile all remaining analytical fields, and consolidate
    the independent validation evidence from Scripts 37C1 and 37C2.

Restrictions:
    - Read-only database access.
    - No database or source data modifications.
    - No SQL definition modifications.
    - No production promotion.
    - No business KPI certification.
"""

import csv
import sys

# Support large historical validation evidence fields.
# Handle platform-specific integer limits on Windows.

csv_limit = sys.maxsize

while True:
    try:
        csv.field_size_limit(csv_limit)
        break

    except OverflowError:
        csv_limit //= 10

import json
import sqlite3
import hashlib
import time
import traceback

from pathlib import Path
from datetime import datetime
from decimal import Decimal, getcontext
from collections import defaultdict


# ============================================================
# 1. CONFIGURATION
# ============================================================

getcontext().prec = 50

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"
DB_ROOT = SQL_ROOT / "Database"
DEV_ROOT = DB_ROOT / "Development"
VALIDATION = SQL_ROOT / "Validation"

SCRIPT = "37C2"
VERSION = "1.2"

PREVIOUS_RUN = "20261212_074431_123562"

EXPECTED_SUMMARY_HASH = (
    "47EDD4FD7E21BD6682F7B5F6FFE5AD751"
    "6EE729D634153A25B8FF798BC5F707E"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    DB_ROOT
    / "Backups"
    / "Inventory_Independent_Aggregation_Validation_Runs"
    / RUN_ID
)

DATABASES = {
    "Production":
        DB_ROOT / "enterprise_business_health.db",

    "Finance Development":
        DEV_ROOT / "enterprise_business_health_dev.db",

    "Sales Development":
        DEV_ROOT / "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DEV_ROOT / "enterprise_business_health_procurement_dev.db",

    "Manufacturing Development":
        DEV_ROOT / "enterprise_business_health_manufacturing_dev.db",

    "Inventory Development":
        DEV_ROOT / "enterprise_business_health_inventory_dev.db"
}

EXPECTED_HASHES = {
    "Production":
        "DAEE3DECD67A864EF13D3F6343680FD1EF9B25E8B1C42D21FA3A47D2FB55E2A2",

    "Finance Development":
        "794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0",

    "Sales Development":
        "A5E569601036852E665055562091165D84D2B1209F49572C193BE2F50CB64264",

    "Procurement Development":
        "E2D785C29B4205FBAD7D4F8521F68DFDAF3723031C245AD96A0D5181FB350B11",

    "Manufacturing Development":
        "DAEE3DECD67A864EF13D3F6343680FD1EF9B25E8B1C42D21FA3A47D2FB55E2A2",

    "Inventory Development":
        "7E1C3547B4C6C29EB65BFBE1952024FE76359E3EA86CAACA4F6A1BF33341D998"
}

EXPECTED_TOTAL_VIEWS = 25
EXPECTED_TOTAL_COLUMNS = 348
EXPECTED_TOTAL_ROWS = 689847
EXPECTED_TOTAL_CELLS = 10489746

EXPECTED_PREVIOUS_FIELDS = 258
EXPECTED_PREVIOUS_COMPARISONS = 8874240

EXPECTED_NEW_FIELDS = 90
EXPECTED_NEW_COMPARISONS = 1615506

EXPECTED_PREVIOUS_CONTROLS = 19249
EXPECTED_PREVIOUS_BENCHMARKS = 34
EXPECTED_NEW_BENCHMARKS = 7

MAX_EXCEPTION_DETAILS = 10000

ABSOLUTE_TOLERANCE = Decimal("0.00000001")
RELATIVE_TOLERANCE = Decimal("0.000000000001")


# ============================================================
# 2. OUTSTANDING ANALYTICAL VIEW REGISTRY
# ============================================================

VIEW_SPECS = {
    "vw_inv_policy_coverage": {
        "keys": ["ItemID", "WarehouseID"],
        "rows": 532,
        "columns": 10
    },

    "vw_inv_forecast_weekly": {
        "keys": [
            "ItemID",
            "WarehouseID",
            "ForecastWeekStartDate"
        ],
        "rows": 66496,
        "columns": 9
    },

    "vw_inv_monthly_movement": {
        "keys": [
            "MovementMonth",
            "ItemID",
            "WarehouseID",
            "UnitOfMeasure",
            "MovementType"
        ],
        "rows": 21610,
        "columns": 12
    },

    "vw_inv_item_warehouse_movement": {
        "keys": [
            "ItemID",
            "WarehouseID",
            "UnitOfMeasure"
        ],
        "rows": 462,
        "columns": 10
    },

    "vw_inv_planning_performance": {
        "keys": [
            "ItemID",
            "WarehouseID",
            "PlanningWeek"
        ],
        "rows": 67574,
        "columns": 11
    },

    "vw_inv_warehouse_performance": {
        "keys": ["WarehouseID"],
        "rows": 2,
        "columns": 11
    },

    "vw_inv_item_performance": {
        "keys": ["ItemID"],
        "rows": 266,
        "columns": 15
    },

    "vw_inv_monthly_performance": {
        "keys": ["ReportingMonth"],
        "rows": 38,
        "columns": 12
    }
}


# ============================================================
# 3. VALIDATION STORAGE
# ============================================================

controls = []
evidence = []
reconciliation = []
exceptions = []
grain_results = []
benchmark_results = []
combined_coverage = []
standards = []

database_before = {}
database_after = {}

field_stats = defaultdict(
    lambda: {
        "Comparisons": 0,
        "Differences": 0,
        "Monetary_Comparisons": 0,
        "Monetary_Differences": 0,
        "Null_Comparisons": 0
    }
)


# ============================================================
# 4. GENERAL UTILITIES
# ============================================================

def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as handle:

        for block in iter(
            lambda: handle.read(1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def quote(identifier):

    return '"' + identifier.replace('"', '""') + '"'


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as handle:

        return list(csv.DictReader(handle))


def write_csv(path, rows, fallback=None):

    fields = list(fallback or ["Status"])

    if rows:

        fields = list(
            dict.fromkeys(
                field
                for row in rows
                for field in row
            )
        )

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(rows)


def write_json(path, value):

    with path.open("w", encoding="utf-8") as handle:

        json.dump(
            value,
            handle,
            indent=2,
            default=str
        )


def control(name, expected, actual, critical=False):

    passed = expected == actual

    controls.append({
        "Control": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL"
    })

    if not passed and critical:

        raise RuntimeError(
            f"{name}: expected {expected}; actual {actual}"
        )

    return passed


def previous_file(filename):

    return VALIDATION / f"{PREVIOUS_RUN}_{filename}"


def readonly_connection(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA query_only = ON")

    return connection


def records(connection, name):

    return [
        dict(row)
        for row in connection.execute(
            f"SELECT * FROM {quote(name)}"
        )
    ]


def decimal_value(value):

    if value is None:
        return None

    result = Decimal(str(value))

    if not result.is_finite():

        raise ValueError(
            f"Non-finite numeric value: {value}"
        )

    return result


def sql_sum(values):

    """
    Reproduce SQL SUM null behavior using Python Decimal.
    """

    total = Decimal("0")
    count = 0

    for value in values:

        if value is not None:

            total += decimal_value(value)
            count += 1

    return total if count else None


def integer_sum(values):

    """
    Exact aggregation of integer monetary minor units.
    """

    total = 0
    count = 0

    for value in values:

        if value is None:
            continue

        if type(value) is not int:

            raise TypeError(
                f"Expected integer monetary value: {value}"
            )

        total += value
        count += 1

    return total if count else None


def coalesce(value, replacement=0):

    return replacement if value is None else value


def ratio(numerator, denominator):

    if denominator is None or denominator == 0:
        return None

    return (
        Decimal(numerator)
        / Decimal(denominator)
    )


def month(value):

    return None if value is None else str(value)[:7]


def group_rows(rows, keys):

    result = defaultdict(list)

    for row in rows:

        key = tuple(row[field] for field in keys)

        result[key].append(row)

    return result


def field_sum(rows, field):

    return sql_sum(
        row[field]
        for row in rows
    )


def field_int_sum(rows, field):

    return integer_sum(
        row[field]
        for row in rows
    )


def negative_projection_count(rows):

    return sum(
        row["ProjectedAvailableQuantity"] is not None
        and decimal_value(
            row["ProjectedAvailableQuantity"]
        ) < 0
        for row in rows
    )


# ============================================================
# 5. HISTORICAL EVIDENCE VERIFICATION
# ============================================================

def verify_history():

    summary_path = previous_file(
        "712_inventory_independent_source_summary.json"
    )

    control(
        "Previous summary SHA256",
        EXPECTED_SUMMARY_HASH,
        sha256_file(summary_path),
        critical=True
    )

    with summary_path.open(
        encoding="utf-8-sig"
    ) as handle:

        summary = json.load(handle)

    prerequisites = {
        "Run_ID": PREVIOUS_RUN,
        "Script": "37C1",
        "Technical_Source_Validation_Passed": True,
        "Ready_For_Script_37C2": True,
        "Ready_For_Script_37D": False,
        "All_Databases_Unchanged": True,
        "Controls_Assessed": 19249,
        "Controls_Passed": 19249,
        "Controls_Failed": 0,
        "Independently_Reconciled_Views": 17,
        "Independently_Reconciled_Fields": 258,
        "Independent_Cell_Comparisons": 8874240,
        "Independent_Cell_Differences": 0,
        "Monetary_Fields_Reconciled": 8,
        "Monetary_Cell_Comparisons": 290962,
        "Monetary_Cell_Differences": 0,
        "Benchmarks_And_Diagnostics_Passed": 34,
        "Benchmarks_Deferred_To_37C2": 7,
        "Movement_Exclusions_Explained": 6,
        "Unmatched_Effective_Policies": 589,
        "Inactive_Effective_Policy_Matches": 35,
        "Source_Data_Modifications": 0,
        "Production_Database_Promoted": False,
        "Execution_Error": None
    }

    for field, expected in prerequisites.items():

        control(
            f"Historical prerequisite: {field}",
            expected,
            summary.get(field),
            critical=True
        )

    report_hashes = summary["Report_SHA256"]

    control(
        "Historical supporting reports",
        8,
        len(report_hashes),
        critical=True
    )

    for filename, expected in report_hashes.items():

        path = previous_file(filename)

        actual = sha256_file(path)

        passed = control(
            f"Historical report: {filename}",
            expected,
            actual
        )

        evidence.append({
            "Filename": filename,
            "Expected_SHA256": expected,
            "Actual_SHA256": actual,
            "Status": "PASS" if passed else "FAIL"
        })

        if not passed:

            raise RuntimeError(
                f"Historical evidence changed: {filename}"
            )

    previous_fields = read_csv(
        previous_file(
            "706_inventory_source_reconciliation.csv"
        )
    )

    previous_controls = read_csv(
        previous_file(
            "711_inventory_independent_source_controls.csv"
        )
    )

    previous_exceptions = read_csv(
        previous_file(
            "707_inventory_source_exceptions.csv"
        )
    )

    previous_inventory = read_csv(
        previous_file(
            "705_inventory_independent_view_inventory.csv"
        )
    )

    previous_benchmarks = read_csv(
        previous_file(
            "710_inventory_independent_benchmarks.csv"
        )
    )

    control(
        "Previous reconciliation fields",
        EXPECTED_PREVIOUS_FIELDS,
        len(previous_fields),
        critical=True
    )

    control(
        "Previous reconciliation comparisons",
        EXPECTED_PREVIOUS_COMPARISONS,
        sum(
            int(row["Comparisons"])
            for row in previous_fields
        ),
        critical=True
    )

    control(
        "Previous reconciliation differences",
        0,
        sum(
            int(row["Differences"])
            for row in previous_fields
        ),
        critical=True
    )

    control(
        "Previous failed field reconciliations",
        0,
        sum(
            row["Status"] != "PASS"
            for row in previous_fields
        ),
        critical=True
    )

    control(
        "Previous passing controls",
        EXPECTED_PREVIOUS_CONTROLS,
        sum(
            row["Status"] == "PASS"
            for row in previous_controls
        ),
        critical=True
    )

    control(
        "Previous control count",
        EXPECTED_PREVIOUS_CONTROLS,
        len(previous_controls),
        critical=True
    )

    control(
        "Previous exception records",
        0,
        len(previous_exceptions),
        critical=True
    )

    control(
        "Previous benchmark records",
        41,
        len(previous_benchmarks),
        critical=True
    )

    control(
        "Previous benchmark passes",
        34,
        sum(
            row["Status"] == "PASS"
            for row in previous_benchmarks
        ),
        critical=True
    )

    control(
        "Previous deferred benchmarks",
        7,
        sum(
            row["Status"] == "DEFERRED_TO_37C2"
            for row in previous_benchmarks
        ),
        critical=True
    )

    control(
        "Previous monetary comparisons",
        290962,
        sum(
            int(row["Monetary_Comparisons"])
            for row in previous_fields
        ),
        critical=True
    )

    return (
        summary,
        previous_fields,
        previous_inventory,
        previous_benchmarks
    )


# ============================================================
# 6. DATABASE PRESERVATION AND SCHEMA
# ============================================================

def database_hashes():

    result = {}

    for name, path in DATABASES.items():

        if not path.is_file():

            raise FileNotFoundError(path)

        for suffix in ("-wal", "-journal", "-shm"):

            if Path(str(path) + suffix).exists():

                raise RuntimeError(
                    f"Database sidecar detected: {path}{suffix}"
                )

        result[name] = sha256_file(path)

    return result


def validate_database(connection):

    control(
        "Read-only query setting",
        1,
        connection.execute(
            "PRAGMA query_only"
        ).fetchone()[0],
        critical=True
    )

    control(
        "Inventory database integrity",
        "ok",
        connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0],
        critical=True
    )

    control(
        "Source and audit table count",
        85,
        connection.execute("""
            SELECT COUNT(*)
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
        """).fetchone()[0],
        critical=True
    )

    control(
        "Total enterprise analytical views",
        97,
        connection.execute("""
            SELECT COUNT(*)
            FROM sqlite_master
            WHERE type = 'view'
        """).fetchone()[0],
        critical=True
    )


def get_schema(connection):

    views = [
        row[0]
        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
              AND name GLOB 'vw_inv_*'
            ORDER BY name
        """)
    ]

    schema = {}

    for view in views:

        schema[view] = [
            row["name"]
            for row in connection.execute(
                f"PRAGMA table_info({quote(view)})"
            )
        ]

    control(
        "Inventory schema view count",
        25,
        len(schema),
        critical=True
    )

    control(
        "Inventory schema column count",
        348,
        sum(len(fields) for fields in schema.values()),
        critical=True
    )

    return schema


def validate_coverage_registry(
    schema,
    previous_fields,
    previous_inventory
):

    all_fields = {
        (view, field)
        for view, fields in schema.items()
        for field in fields
    }

    previous_pairs = {
        (row["View"], row["Field"])
        for row in previous_fields
    }

    supplementary_pairs = {
        (view, field)
        for view in VIEW_SPECS
        for field in schema[view]
    }

    control(
        "Previous unique field identifiers",
        258,
        len(previous_pairs),
        critical=True
    )

    control(
        "Supplementary field identifiers",
        90,
        len(supplementary_pairs),
        critical=True
    )

    control(
        "Overlapping independent fields",
        0,
        len(previous_pairs & supplementary_pairs),
        critical=True
    )

    control(
        "Complete independent field registry",
        all_fields,
        previous_pairs | supplementary_pairs,
        critical=True
    )

    inventory_map = {
        row["View"]: row
        for row in previous_inventory
    }

    control(
        "Historical inventory unique views",
        25,
        len(inventory_map),
        critical=True
    )

    control(
        "Historical inventory row total",
        EXPECTED_TOTAL_ROWS,
        sum(
            int(row["Rows"])
            for row in previous_inventory
        ),
        critical=True
    )

    control(
        "Historical inventory cell total",
        EXPECTED_TOTAL_CELLS,
        sum(
            int(row["Cells"])
            for row in previous_inventory
        ),
        critical=True
    )

    for row in previous_fields:

        expected_rows = int(
            inventory_map[row["View"]]["Rows"]
        )

        control(
            f"Previous coverage: {row['View']}.{row['Field']}",
            expected_rows,
            int(row["Comparisons"]),
            critical=True
        )

    return all_fields, inventory_map


# ============================================================
# 7. INDEPENDENT FIELD COMPARISON
# ============================================================

def compare(view, key, field, expected, actual):

    stat = field_stats[(view, field)]

    stat["Comparisons"] += 1

    monetary = field.endswith("Minor")

    if monetary:
        stat["Monetary_Comparisons"] += 1

    if expected is None or actual is None:

        stat["Null_Comparisons"] += 1

        passed = expected is None and actual is None

    elif monetary:

        passed = (
            type(expected) is int
            and type(actual) is int
            and expected == actual
        )

    elif isinstance(expected, Decimal):

        observed = decimal_value(actual)

        tolerance = max(
            ABSOLUTE_TOLERANCE,
            abs(expected) * RELATIVE_TOLERANCE
        )

        passed = abs(expected - observed) <= tolerance

    elif type(expected) is int:

        passed = (
            type(actual) is int
            and expected == actual
        )

    else:

        passed = expected == actual

    if not passed:

        stat["Differences"] += 1

        if monetary:

            stat["Monetary_Differences"] += 1

        if len(exceptions) < MAX_EXCEPTION_DETAILS:

            exceptions.append({
                "View": view,
                "Analytical_Key": str(key),
                "Field": field,
                "Expected": expected,
                "Actual": actual,
                "Monetary": monetary,
                "Status": "FAIL"
            })


def validate_view(
    connection,
    view,
    expected_rows,
    schema
):

    specification = VIEW_SPECS[view]

    keys = specification["keys"]

    expected = {}
    actual = {}

    expected_duplicates = 0
    actual_duplicates = 0
    expected_nulls = 0
    actual_nulls = 0

    for row in expected_rows:

        control_fields = set(row)

        if control_fields != set(schema[view]):

            raise RuntimeError(
                f"{view}: reconstructed field registry mismatch. "
                f"Missing: {set(schema[view]) - control_fields}; "
                f"Extra: {control_fields - set(schema[view])}"
            )

        key = tuple(row[field] for field in keys)

        if any(value is None for value in key):
            expected_nulls += 1

        if key in expected:
            expected_duplicates += 1

        expected[key] = row

    actual_rows = records(connection, view)

    for row in actual_rows:

        key = tuple(row[field] for field in keys)

        if any(value is None for value in key):
            actual_nulls += 1

        if key in actual:
            actual_duplicates += 1

        actual[key] = row

    control(
        f"{view}: expected rows",
        specification["rows"],
        len(expected_rows),
        critical=True
    )

    control(
        f"{view}: observed rows",
        specification["rows"],
        len(actual_rows),
        critical=True
    )

    control(
        f"{view}: columns",
        specification["columns"],
        len(schema[view]),
        critical=True
    )

    control(
        f"{view}: expected null keys",
        0,
        expected_nulls,
        critical=True
    )

    control(
        f"{view}: actual null keys",
        0,
        actual_nulls,
        critical=True
    )

    control(
        f"{view}: expected duplicate keys",
        0,
        expected_duplicates,
        critical=True
    )

    control(
        f"{view}: actual duplicate keys",
        0,
        actual_duplicates,
        critical=True
    )

    missing = set(expected) - set(actual)
    unexpected = set(actual) - set(expected)

    control(
        f"{view}: missing analytical keys",
        0,
        len(missing),
        critical=True
    )

    control(
        f"{view}: unexpected analytical keys",
        0,
        len(unexpected),
        critical=True
    )

    for key, expected_row in expected.items():

        actual_row = actual[key]

        for field in schema[view]:

            compare(
                view,
                key,
                field,
                expected_row[field],
                actual_row[field]
            )

    differences = sum(
        field_stats[(view, field)]["Differences"]
        for field in schema[view]
    )

    grain_results.append({
        "View": view,
        "Analytical_Key": "|".join(keys),
        "Expected_Rows": len(expected_rows),
        "Actual_Rows": len(actual_rows),
        "Columns": len(schema[view]),
        "Cell_Comparisons":
            len(actual_rows) * len(schema[view]),
        "Null_Keys": actual_nulls,
        "Duplicate_Keys": actual_duplicates,
        "Missing_Keys": len(missing),
        "Unexpected_Keys": len(unexpected),
        "Cell_Differences": differences,
        "Status": "PASS" if differences == 0 else "FAIL"
    })

    print(
        f"    {view}: "
        f"{len(actual_rows):,} rows, "
        f"{len(schema[view])} columns, "
        f"{differences:,} differences"
    )

    return actual_rows


# ============================================================
# 8. LOAD PREVIOUSLY RECONCILED DETAIL VIEWS
# ============================================================

def load_inputs(connection):

    inputs = {
        "items":
            records(connection, "vw_inv_item"),

        "warehouses":
            records(connection, "vw_inv_warehouse"),

        "policies":
            records(connection, "vw_inv_policy"),

        "forecasts":
            records(connection, "vw_inv_demand_forecast"),

        "recommendations":
            records(
                connection,
                "vw_inv_supply_recommendation"
            ),

        "movements":
            records(
                connection,
                "vw_inv_recorded_movement"
            )
    }

    expected_counts = {
        "items": 266,
        "warehouses": 2,
        "policies": 478,
        "forecasts": 66496,
        "recommendations": 18732,
        "movements": 145215
    }

    for name, expected in expected_counts.items():

        control(
            f"Reconciled input: {name}",
            expected,
            len(inputs[name]),
            critical=True
        )

    return inputs


# ============================================================
# 9. POLICY COVERAGE RECONSTRUCTION
# ============================================================

def reconstruct_policy_coverage(inputs):

    policy_groups = group_rows(
        inputs["policies"],
        ["ItemID", "WarehouseID"]
    )

    result = []

    for item in inputs["items"]:

        for warehouse in inputs["warehouses"]:

            key = (
                item["ItemID"],
                warehouse["WarehouseID"]
            )

            policies = policy_groups.get(key, [])

            active = sum(
                row["IsActive"] == 1
                for row in policies
            )

            result.append({
                "ItemID": item["ItemID"],

                "WarehouseID":
                    warehouse["WarehouseID"],

                "ItemType": item["ItemType"],

                "UnitOfMeasure":
                    item["UnitOfMeasure"],

                "ItemIsActive": item["IsActive"],

                "PhysicalInventoryCandidateFlag":
                    item["PhysicalInventoryCandidateFlag"],

                "PolicyRecords": len(policies),

                "ActivePolicyRecords": active,

                "ActivePolicyPresentFlag":
                    int(active > 0),

                "ProposedCoverageDenominatorFlag":
                    int(
                        item["IsActive"] == 1
                        and item[
                            "PhysicalInventoryCandidateFlag"
                        ] == 1
                    )
            })

    return result


# ============================================================
# 10. WEEKLY FORECAST RECONSTRUCTION
# ============================================================

def reconstruct_weekly_forecast(inputs):

    current = [
        row
        for row in inputs["forecasts"]
        if row["IsCurrent"] == 1
    ]

    groups = group_rows(
        current,
        [
            "ItemID",
            "WarehouseID",
            "ForecastWeekStartDate",
            "UnitOfMeasure"
        ]
    )

    result = []

    for key, rows in groups.items():

        item, warehouse, week, unit = key

        result.append({
            "ItemID": item,

            "WarehouseID": warehouse,

            "ForecastWeekStartDate": week,

            "UnitOfMeasure": unit,

            "CurrentForecastRecords": len(rows),

            "BaselineForecastQuantity":
                field_sum(
                    rows,
                    "BaselineForecastQuantity"
                ),

            "ForecastQuantity":
                field_sum(rows, "ForecastQuantity"),

            "ForecastAdjustmentQuantity":
                field_sum(
                    rows,
                    "ForecastAdjustmentQuantity"
                ),

            "RecordsWithApprovalDate":
                field_int_sum(
                    rows,
                    "ApprovalDateRecordedFlag"
                )
        })

    control(
        "Current forecast records conserved",
        len(current),
        sum(
            row["CurrentForecastRecords"]
            for row in result
        )
    )

    return result


# ============================================================
# 11. MONTHLY MOVEMENT RECONSTRUCTION
# ============================================================

def reconstruct_monthly_movement(inputs):

    groups = group_rows(
        inputs["movements"],
        [
            "MovementMonth",
            "ItemID",
            "WarehouseID",
            "UnitOfMeasure",
            "MovementType"
        ]
    )

    result = []

    for key, rows in groups.items():

        reporting_month, item, warehouse, unit, kind = key

        result.append({
            "MovementMonth": reporting_month,

            "ItemID": item,

            "WarehouseID": warehouse,

            "UnitOfMeasure": unit,

            "MovementType": kind,

            "RecordedMovementLines": len(rows),

            "ProposedEligibleLines":
                field_int_sum(
                    rows,
                    "ProposedMovementEligibleFlag"
                ),

            "RecordedQuantity":
                field_sum(rows, "RecordedQuantity"),

            "RecordedStandardCostMinor":
                field_int_sum(
                    rows,
                    "RecordedStandardCostMinor"
                ),

            "ProposedInboundQuantity":
                field_sum(
                    rows,
                    "ProposedInboundQuantity"
                ),

            "ProposedOutboundQuantity":
                field_sum(
                    rows,
                    "ProposedOutboundQuantity"
                ),

            "RecordedReturnQuantity":
                field_sum(
                    rows,
                    "RecordedReturnQuantity"
                )
        })

    return result


# ============================================================
# 12. ITEM-WAREHOUSE MOVEMENT RECONSTRUCTION
# ============================================================

def reconstruct_item_warehouse_movement(inputs):

    groups = group_rows(
        inputs["movements"],
        ["ItemID", "WarehouseID", "UnitOfMeasure"]
    )

    result = []

    for key, rows in groups.items():

        item, warehouse, unit = key

        inbound = field_sum(
            rows,
            "ProposedInboundQuantity"
        )

        outbound = field_sum(
            rows,
            "ProposedOutboundQuantity"
        )

        net_flow = (
            inbound - outbound
            if inbound is not None
            and outbound is not None
            else None
        )

        result.append({
            "ItemID": item,

            "WarehouseID": warehouse,

            "UnitOfMeasure": unit,

            "RecordedMovementLines": len(rows),

            "ProposedEligibleLines":
                field_int_sum(
                    rows,
                    "ProposedMovementEligibleFlag"
                ),

            "ProposedInboundQuantity": inbound,

            "ProposedOutboundQuantity": outbound,

            "RecordedReturnQuantity":
                field_sum(
                    rows,
                    "RecordedReturnQuantity"
                ),

            "RecordedNetFlowExcludingReturns":
                net_flow,

            "GrossRecordedMovementCostMinor":
                field_int_sum(
                    rows,
                    "RecordedStandardCostMinor"
                )
        })

    return result


# ============================================================
# 13. PLANNING PERFORMANCE RECONSTRUCTION
# ============================================================

def reconstruct_planning_performance(
    inputs,
    weekly_forecast
):

    forecast_groups = group_rows(
        weekly_forecast,
        [
            "ItemID",
            "WarehouseID",
            "ForecastWeekStartDate"
        ]
    )

    recommendation_groups = group_rows(
        inputs["recommendations"],
        [
            "ItemID",
            "WarehouseID",
            "BucketWeekStartDate"
        ]
    )

    items = {
        row["ItemID"]: row
        for row in inputs["items"]
    }

    all_keys = (
        set(forecast_groups)
        | set(recommendation_groups)
    )

    result = []

    for key in all_keys:

        item, warehouse, week = key

        forecasts = forecast_groups.get(key, [])

        recommendations = recommendation_groups.get(
            key,
            []
        )

        converted = coalesce(
            field_int_sum(
                recommendations,
                "RecordedConvertedFlag"
            )
        )

        expedite = coalesce(
            field_int_sum(
                recommendations,
                "ExpediteFlag"
            )
        )

        result.append({
            "ItemID": item,

            "WarehouseID": warehouse,

            "PlanningWeek": week,

            "UnitOfMeasure":
                items.get(item, {}).get("UnitOfMeasure"),

            "ForecastGroups": len(forecasts),

            "ForecastQuantity":
                field_sum(
                    forecasts,
                    "ForecastQuantity"
                ),

            "RecommendationRecords":
                len(recommendations),

            "ConvertedRecords": converted,

            "ExpediteRecords": expedite,

            "NegativeProjectionRecords":
                negative_projection_count(
                    recommendations
                ),

            "RecordedConversionRate":
                ratio(
                    converted,
                    len(recommendations)
                )
        })

    return result


# ============================================================
# 14. WAREHOUSE PERFORMANCE RECONSTRUCTION
# ============================================================

def movement_counts(rows):

    return {
        "MovementLines": len(rows),

        "ProposedEligibleLines":
            coalesce(
                field_int_sum(
                    rows,
                    "ProposedMovementEligibleFlag"
                )
            ),

        "InboundLines":
            sum(
                row["MovementDirection"] == "INBOUND"
                for row in rows
            ),

        "OutboundLines":
            sum(
                row["MovementDirection"] == "OUTBOUND"
                for row in rows
            ),

        "ReturnLines":
            sum(
                row["MovementType"] == "CUSTOMER_RETURN"
                for row in rows
            )
    }


def reconstruct_warehouse_performance(
    inputs,
    policy_coverage
):

    movement_groups = group_rows(
        inputs["movements"],
        ["WarehouseID"]
    )

    policy_groups = group_rows(
        policy_coverage,
        ["WarehouseID"]
    )

    result = []

    for warehouse in inputs["warehouses"]:

        identifier = warehouse["WarehouseID"]

        movements = movement_groups.get(
            (identifier,),
            []
        )

        policies = policy_groups.get(
            (identifier,),
            []
        )

        candidate = sum(
            row["ProposedCoverageDenominatorFlag"] == 1
            for row in policies
        )

        covered = sum(
            row["ProposedCoverageDenominatorFlag"] == 1
            and row["ActivePolicyPresentFlag"] == 1
            for row in policies
        )

        expected = {
            "WarehouseID": identifier,

            "WarehouseName":
                warehouse["WarehouseName"],

            "DistinctMovementItems":
                len({
                    row["ItemID"]
                    for row in movements
                    if row["ItemID"] is not None
                }),

            "CandidateCoverageCombinations":
                candidate,

            "CoveredCandidateCombinations":
                covered,

            "ProposedPolicyCoverageRate":
                ratio(covered, candidate)
        }

        expected.update(
            movement_counts(movements)
        )

        result.append(expected)

    return result


# ============================================================
# 15. ITEM PERFORMANCE RECONSTRUCTION
# ============================================================

def reconstruct_item_performance(
    inputs,
    weekly_forecast
):

    movement_groups = group_rows(
        inputs["movements"],
        ["ItemID"]
    )

    forecast_groups = group_rows(
        weekly_forecast,
        ["ItemID"]
    )

    recommendation_groups = group_rows(
        inputs["recommendations"],
        ["ItemID"]
    )

    result = []

    for item in inputs["items"]:

        identifier = item["ItemID"]

        movements = movement_groups.get(
            (identifier,),
            []
        )

        forecasts = forecast_groups.get(
            (identifier,),
            []
        )

        recommendations = recommendation_groups.get(
            (identifier,),
            []
        )

        expected = {
            field: item[field]
            for field in [
                "ItemID",
                "ItemName",
                "ItemGroup",
                "ItemType",
                "UnitOfMeasure",
                "PhysicalInventoryCandidateFlag"
            ]
        }

        expected.update({
            "MovementLines": len(movements),

            "ProposedInboundQuantity":
                coalesce(
                    field_sum(
                        movements,
                        "ProposedInboundQuantity"
                    ),
                    Decimal("0")
                ),

            "ProposedOutboundQuantity":
                coalesce(
                    field_sum(
                        movements,
                        "ProposedOutboundQuantity"
                    ),
                    Decimal("0")
                ),

            "RecordedReturnQuantity":
                coalesce(
                    field_sum(
                        movements,
                        "RecordedReturnQuantity"
                    ),
                    Decimal("0")
                ),

            "ForecastGroups": len(forecasts),

            "ForecastQuantity":
                field_sum(
                    forecasts,
                    "ForecastQuantity"
                ),

            "RecommendationRecords":
                len(recommendations),

            "ConvertedRecords":
                coalesce(
                    field_int_sum(
                        recommendations,
                        "RecordedConvertedFlag"
                    )
                ),

            "NegativeProjectionRecords":
                negative_projection_count(
                    recommendations
                )
        })

        result.append(expected)

    return result


# ============================================================
# 16. MONTHLY PERFORMANCE RECONSTRUCTION
# ============================================================

def reconstruct_monthly_performance(
    inputs,
    weekly_forecast
):

    movement_groups = defaultdict(list)
    forecast_groups = defaultdict(list)
    recommendation_groups = defaultdict(list)

    for row in inputs["movements"]:

        movement_groups[
            row["MovementMonth"]
        ].append(row)

    for row in weekly_forecast:

        forecast_groups[
            month(row["ForecastWeekStartDate"])
        ].append(row)

    for row in inputs["recommendations"]:

        recommendation_groups[
            month(row["BucketWeekStartDate"])
        ].append(row)

    all_months = (
        set(movement_groups)
        | set(forecast_groups)
        | set(recommendation_groups)
    )

    result = []

    for reporting_month in all_months:

        movements = movement_groups.get(
            reporting_month,
            []
        )

        forecasts = forecast_groups.get(
            reporting_month,
            []
        )

        recommendations = recommendation_groups.get(
            reporting_month,
            []
        )

        converted = coalesce(
            field_int_sum(
                recommendations,
                "RecordedConvertedFlag"
            )
        )

        expected = {
            "ReportingMonth": reporting_month,

            "ForecastGroups": len(forecasts),

            "RecommendationRecords":
                len(recommendations),

            "ConvertedRecords": converted,

            "ExpediteRecords":
                coalesce(
                    field_int_sum(
                        recommendations,
                        "ExpediteFlag"
                    )
                ),

            "NegativeProjectionRecords":
                negative_projection_count(
                    recommendations
                ),

            "RecordedConversionRate":
                ratio(
                    converted,
                    len(recommendations)
                )
        }

        expected.update(
            movement_counts(movements)
        )

        result.append(expected)

    return result


# ============================================================
# 17. BENCHMARK CONSOLIDATION
# ============================================================

def validate_benchmarks(
    previous_benchmarks,
    reconstructed,
    observed
):

    benchmark_specs = {
        "Monthly movement line reconciliation": (
            "vw_inv_monthly_movement",
            "RecordedMovementLines"
        ),

        "Item-warehouse movement line reconciliation": (
            "vw_inv_item_warehouse_movement",
            "RecordedMovementLines"
        ),

        "Warehouse performance line reconciliation": (
            "vw_inv_warehouse_performance",
            "MovementLines"
        ),

        "Item performance line reconciliation": (
            "vw_inv_item_performance",
            "MovementLines"
        ),

        "Monthly performance line reconciliation": (
            "vw_inv_monthly_performance",
            "MovementLines"
        ),

        "Planning recommendation reconciliation": (
            "vw_inv_planning_performance",
            "RecommendationRecords"
        ),

        "Planning forecast reconciliation": (
            "vw_inv_planning_performance",
            "ForecastGroups"
        )
    }

    deferred = {
        row["Benchmark"]
        for row in previous_benchmarks
        if row["Status"] == "DEFERRED_TO_37C2"
    }

    control(
        "Deferred benchmark registry",
        set(benchmark_specs),
        deferred,
        critical=True
    )

    for row in previous_benchmarks:

        name = row["Benchmark"]

        historical = int(row["Historical_Value"])

        if row["Status"] == "PASS":

            independent = int(
                row["Independent_Value"]
            )

            passed = control(
                f"Historical benchmark: {name}",
                historical,
                independent
            )

            benchmark_results.append({
                "Benchmark": name,
                "Expected_Value": historical,
                "Independent_Value": independent,
                "Observed_Value": independent,
                "Validation_Stage": "37C1",
                "Status": "PASS" if passed else "FAIL"
            })

        else:

            view, field = benchmark_specs[name]

            independent = sum(
                item[field]
                for item in reconstructed[view]
            )

            actual = sum(
                item[field]
                for item in observed[view]
            )

            passed_independent = control(
                f"Independent benchmark: {name}",
                historical,
                independent
            )

            passed_observed = control(
                f"Observed benchmark: {name}",
                independent,
                actual
            )

            benchmark_results.append({
                "Benchmark": name,
                "Expected_Value": historical,
                "Independent_Value": independent,
                "Observed_Value": actual,
                "Validation_Stage": "37C2",
                "Status":
                    "PASS"
                    if passed_independent
                    and passed_observed
                    else "FAIL"
            })

    control(
        "Combined benchmark passes",
        41,
        sum(
            row["Status"] == "PASS"
            for row in benchmark_results
        )
    )


# ============================================================
# 18. AGGREGATION CONSERVATION CONTROLS
# ============================================================

def validate_conservation(inputs, reconstructed):

    movement_count = len(inputs["movements"])

    eligible_count = sum(
        row["ProposedMovementEligibleFlag"]
        for row in inputs["movements"]
    )

    source_cost = field_int_sum(
        inputs["movements"],
        "RecordedStandardCostMinor"
    )

    monthly = reconstructed[
        "vw_inv_monthly_movement"
    ]

    item_warehouse = reconstructed[
        "vw_inv_item_warehouse_movement"
    ]

    control(
        "Monthly movement monetary conservation",
        source_cost,
        field_int_sum(
            monthly,
            "RecordedStandardCostMinor"
        )
    )

    control(
        "Item-warehouse monetary conservation",
        source_cost,
        field_int_sum(
            item_warehouse,
            "GrossRecordedMovementCostMinor"
        )
    )

    for view in [
        "vw_inv_monthly_movement",
        "vw_inv_item_warehouse_movement",
        "vw_inv_warehouse_performance",
        "vw_inv_monthly_performance"
    ]:

        control(
            f"{view}: eligible line conservation",
            eligible_count,
            sum(
                row["ProposedEligibleLines"]
                for row in reconstructed[view]
            )
        )

    for view in [
        "vw_inv_warehouse_performance",
        "vw_inv_monthly_performance"
    ]:

        rows = reconstructed[view]

        control(
            f"{view}: movement direction conservation",
            movement_count,
            sum(
                row["InboundLines"]
                + row["OutboundLines"]
                + row["ReturnLines"]
                for row in rows
            )
        )

    recommendation_count = len(
        inputs["recommendations"]
    )

    converted_count = sum(
        row["RecordedConvertedFlag"]
        for row in inputs["recommendations"]
    )

    for view in [
        "vw_inv_planning_performance",
        "vw_inv_item_performance",
        "vw_inv_monthly_performance"
    ]:

        rows = reconstructed[view]

        control(
            f"{view}: recommendation conservation",
            recommendation_count,
            sum(
                row["RecommendationRecords"]
                for row in rows
            )
        )

        control(
            f"{view}: conversion conservation",
            converted_count,
            sum(
                row["ConvertedRecords"]
                for row in rows
            )
        )

    # Quantities are reconciled by item and unit.
    # No cross-unit quantity total is interpreted as a KPI.

    source_groups = group_rows(
        inputs["movements"],
        ["ItemID", "UnitOfMeasure"]
    )

    aggregate_groups = group_rows(
        item_warehouse,
        ["ItemID", "UnitOfMeasure"]
    )

    control(
        "Item-unit conservation group coverage",
        set(source_groups),
        set(aggregate_groups),
        critical=True
    )

    for key, source_rows in source_groups.items():

        aggregate_rows = aggregate_groups[key]

        for field in [
            "ProposedInboundQuantity",
            "ProposedOutboundQuantity",
            "RecordedReturnQuantity"
        ]:

            expected = field_sum(source_rows, field)

            actual = field_sum(aggregate_rows, field)

            control(
                f"Item-unit conservation {key}: {field}",
                expected,
                actual
            )


# ============================================================
# 19. CONSOLIDATED COLUMN COVERAGE
# ============================================================

def consolidate_fields(
    previous_fields,
    all_fields,
    inventory_map
):

    for (view, field), stat in sorted(
        field_stats.items()
    ):

        reconciliation.append({
            "View": view,
            "Field": field,
            **stat,
            "Status":
                "PASS"
                if stat["Differences"] == 0
                else "FAIL"
        })

        control(
            f"{view}.{field}: supplementary differences",
            0,
            stat["Differences"]
        )

        control(
            f"{view}.{field}: supplementary coverage",
            int(inventory_map[view]["Rows"]),
            stat["Comparisons"]
        )

    for row in previous_fields:

        combined_coverage.append({
            "View": row["View"],
            "Field": row["Field"],
            "Validation_Stage": "37C1",
            "Comparisons": int(row["Comparisons"]),
            "Differences": int(row["Differences"]),
            "Monetary_Comparisons":
                int(row["Monetary_Comparisons"]),
            "Monetary_Differences":
                int(row["Differences"])
                if int(row["Monetary_Comparisons"]) > 0
                else 0,
            "Status": row["Status"]
        })

    for row in reconciliation:

        combined_coverage.append({
            "View": row["View"],
            "Field": row["Field"],
            "Validation_Stage": "37C2",
            "Comparisons": row["Comparisons"],
            "Differences": row["Differences"],
            "Monetary_Comparisons":
                row["Monetary_Comparisons"],
            "Monetary_Differences":
                row["Monetary_Differences"],
            "Status": row["Status"]
        })

    combined_pairs = {
        (row["View"], row["Field"])
        for row in combined_coverage
    }

    control(
        "Supplementary fields reconciled",
        EXPECTED_NEW_FIELDS,
        len(reconciliation)
    )

    control(
        "Supplementary cell comparisons",
        EXPECTED_NEW_COMPARISONS,
        sum(
            row["Comparisons"]
            for row in reconciliation
        )
    )

    control(
        "Combined field registry",
        all_fields,
        combined_pairs
    )

    control(
        "Combined duplicate field coverage",
        0,
        len(combined_coverage) - len(combined_pairs)
    )

    control(
        "Combined independent field count",
        EXPECTED_TOTAL_COLUMNS,
        len(combined_coverage)
    )

    control(
        "Combined independent comparisons",
        EXPECTED_TOTAL_CELLS,
        sum(
            row["Comparisons"]
            for row in combined_coverage
        )
    )

    control(
        "Combined independent differences",
        0,
        sum(
            row["Differences"]
            for row in combined_coverage
        )
    )

    control(
        "Combined monetary differences",
        0,
        sum(
            row["Monetary_Differences"]
            for row in combined_coverage
        )
    )

    control(
        "Combined independently reconciled views",
        25,
        len({
            row["View"]
            for row in combined_coverage
        })
    )


# ============================================================
# 20. VALIDATION STANDARDS
# ============================================================

def document_standards():

    rules = [
        (
            "Input evidence",
            "Use only detail views reconciled in 37C1 "
            "with pinned database and evidence hashes."
        ),

        (
            "Monetary precision",
            "Aggregate integer minor units using exact "
            "Python integer arithmetic."
        ),

        (
            "Quantity precision",
            "Use Decimal arithmetic on reconciled detail "
            "values; compare using documented tolerance."
        ),

        (
            "Absolute tolerance",
            str(ABSOLUTE_TOLERANCE)
        ),

        (
            "Relative tolerance",
            str(RELATIVE_TOLERANCE)
        ),

        (
            "Null handling",
            "Preserve SQL SUM null semantics and "
            "explicit COALESCE rules."
        ),

        (
            "Analytical grain",
            "Require unique non-null analytical keys "
            "and exact key-set agreement."
        ),

        (
            "Forecast selection",
            "Include only IsCurrent = 1 records "
            "under the existing technical definition."
        ),

        (
            "Policy coverage",
            "Use active policy records for the proposed "
            "coverage indicator."
        ),

        (
            "Return treatment",
            "Do not classify customer returns as "
            "confirmed inbound inventory."
        ),

        (
            "Unit of measure",
            "Reconcile quantities at item and unit grain; "
            "do not combine incompatible units."
        ),

        (
            "Inventory balance",
            "Recorded net movement is not actual "
            "ending stock on hand."
        ),

        (
            "Currency",
            "Minor-unit reconciliation does not establish "
            "currency identity."
        ),

        (
            "Business approval",
            "Technical validation does not establish "
            "business KPI certification."
        ),

        (
            "Aggregation independence",
            "Reconstruct target aggregates in Python "
            "without querying their SQL aggregation logic."
        )
    ]

    for rule, definition in rules:

        standards.append({
            "Standard": rule,
            "Definition": definition,
            "Business_Approved": False
        })


# ============================================================
# 21. MAIN EXECUTION
# ============================================================

def main():

    started = time.perf_counter()

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False
    )

    connection = None
    execution_error = None

    previous_summary = {}
    previous_fields = []
    previous_inventory = []
    previous_benchmarks = []

    reconstructed = {}
    observed = {}

    print("=" * 75)
    print("INVENTORY INDEPENDENT AGGREGATION VALIDATION")
    print("=" * 75)
    print(f"Script: {SCRIPT}")
    print(f"Version: {VERSION}")
    print(f"Run ID: {RUN_ID}")

    document_standards()

    try:

        print("\n[1/13] Verifying six database fingerprints")

        database_before.update(database_hashes())

        for name, expected in EXPECTED_HASHES.items():

            control(
                f"{name}: baseline SHA256",
                expected,
                database_before[name],
                critical=True
            )

        print("\n[2/13] Verifying historical evidence")

        (
            previous_summary,
            previous_fields,
            previous_inventory,
            previous_benchmarks
        ) = verify_history()

        print("\n[3/13] Opening read-only inventory database")

        connection = readonly_connection(
            DATABASES["Inventory Development"]
        )

        validate_database(connection)

        schema = get_schema(connection)

        all_fields, inventory_map = (
            validate_coverage_registry(
                schema,
                previous_fields,
                previous_inventory
            )
        )

        print("\n[4/13] Loading independently reconciled inputs")

        inputs = load_inputs(connection)

        print("\n[5/13] Reconstructing policy coverage")

        reconstructed["vw_inv_policy_coverage"] = (
            reconstruct_policy_coverage(inputs)
        )

        print("\n[6/13] Reconstructing weekly forecasts")

        reconstructed["vw_inv_forecast_weekly"] = (
            reconstruct_weekly_forecast(inputs)
        )

        weekly_forecast = reconstructed[
            "vw_inv_forecast_weekly"
        ]

        print("\n[7/13] Reconstructing movement aggregations")

        reconstructed["vw_inv_monthly_movement"] = (
            reconstruct_monthly_movement(inputs)
        )

        reconstructed[
            "vw_inv_item_warehouse_movement"
        ] = reconstruct_item_warehouse_movement(
            inputs
        )

        print("\n[8/13] Reconstructing planning performance")

        reconstructed[
            "vw_inv_planning_performance"
        ] = reconstruct_planning_performance(
            inputs,
            weekly_forecast
        )

        print("\n[9/13] Reconstructing performance indicators")

        reconstructed[
            "vw_inv_warehouse_performance"
        ] = reconstruct_warehouse_performance(
            inputs,
            reconstructed["vw_inv_policy_coverage"]
        )

        reconstructed[
            "vw_inv_item_performance"
        ] = reconstruct_item_performance(
            inputs,
            weekly_forecast
        )

        reconstructed[
            "vw_inv_monthly_performance"
        ] = reconstruct_monthly_performance(
            inputs,
            weekly_forecast
        )

        print("\n[10/13] Reconciling eight aggregate views")

        for view in VIEW_SPECS:

            observed[view] = validate_view(
                connection,
                view,
                reconstructed[view],
                schema
            )

        print("\n[11/13] Validating benchmarks and conservation")

        validate_benchmarks(
            previous_benchmarks,
            reconstructed,
            observed
        )

        validate_conservation(
            inputs,
            reconstructed
        )

        print("\n[12/13] Consolidating independent coverage")

        consolidate_fields(
            previous_fields,
            all_fields,
            inventory_map
        )

        control(
            "Supplementary aggregate views",
            8,
            len(grain_results)
        )

        control(
            "Supplementary aggregate rows",
            156980,
            sum(
                row["Actual_Rows"]
                for row in grain_results
            )
        )

    except Exception as error:

        execution_error = (
            f"{type(error).__name__}: {error}"
        )

        traceback.print_exc()

        control(
            "Execution completed without error",
            True,
            False
        )

    finally:

        if connection is not None:

            connection.close()

    # ========================================================
    # 22. FINAL DATABASE PRESERVATION
    # ========================================================

    print("\n[13/13] Verifying database preservation")

    try:

        database_after.update(database_hashes())

        for name, expected in EXPECTED_HASHES.items():

            control(
                f"{name}: final SHA256",
                expected,
                database_after[name]
            )

    except Exception as error:

        execution_error = (
            execution_error
            or f"{type(error).__name__}: {error}"
        )

        control(
            "Final database verification",
            True,
            False
        )

    unchanged = (
        len(database_before) == 6
        and database_before == database_after
        and database_after == EXPECTED_HASHES
    )

    control(
        "All six databases unchanged",
        True,
        unchanged
    )

    # Preserve partial evidence if execution failed before
    # reaching consolidated coverage.

    if not reconciliation:

        for (view, field), stat in sorted(
            field_stats.items()
        ):

            reconciliation.append({
                "View": view,
                "Field": field,
                **stat,
                "Status":
                    "PASS"
                    if stat["Differences"] == 0
                    else "FAIL"
            })

    supplementary_comparisons = sum(
        row["Comparisons"]
        for row in reconciliation
    )

    supplementary_differences = sum(
        row["Differences"]
        for row in reconciliation
    )

    combined_comparisons = sum(
        row["Comparisons"]
        for row in combined_coverage
    )

    combined_differences = sum(
        row["Differences"]
        for row in combined_coverage
    )

    monetary_comparisons = sum(
        row["Monetary_Comparisons"]
        for row in combined_coverage
    )

    monetary_differences = sum(
        row["Monetary_Differences"]
        for row in combined_coverage
    )

    passed_controls = sum(
        row["Status"] == "PASS"
        for row in controls
    )

    failed_controls = len(controls) - passed_controls

    benchmark_passes = sum(
        row["Status"] == "PASS"
        for row in benchmark_results
    )

    full_coverage = (
        len(combined_coverage) == 348
        and len({
            (row["View"], row["Field"])
            for row in combined_coverage
        }) == 348
        and combined_comparisons == EXPECTED_TOTAL_CELLS
        and combined_differences == 0
    )

    technical_passed = (
        execution_error is None
        and failed_controls == 0
        and unchanged
        and full_coverage
        and len(grain_results) == 8
        and len(reconciliation) == 90
        and supplementary_comparisons
            == EXPECTED_NEW_COMPARISONS
        and supplementary_differences == 0
        and monetary_differences == 0
        and benchmark_passes == 41
    )

    # ========================================================
    # 23. REPORT GENERATION
    # ========================================================

    reports = {
        "713_inventory_aggregation_evidence.csv":
            evidence,

        "714_inventory_aggregation_reconciliation.csv":
            reconciliation,

        "715_inventory_aggregation_exceptions.csv":
            exceptions,

        "716_inventory_aggregation_grain_validation.csv":
            grain_results,

        "717_inventory_consolidated_benchmarks.csv":
            benchmark_results,

        "718_inventory_consolidated_column_coverage.csv":
            combined_coverage,

        "719_inventory_aggregation_standards.csv":
            standards,

        "720_inventory_aggregation_controls.csv":
            controls
    }

    for filename, rows in reports.items():

        write_csv(
            ARCHIVE / filename,
            rows
        )

    report_hashes = {
        filename: sha256_file(ARCHIVE / filename)
        for filename in reports
    }

    summary = {
        "Run_ID": RUN_ID,

        "Script": SCRIPT,

        "Script_Version": VERSION,

        "Previous_Validation_Run_ID": PREVIOUS_RUN,

        "Previous_Validation_Summary_SHA256":
            EXPECTED_SUMMARY_HASH,

        "Historical_Evidence_Files_Verified":
            sum(
                row["Status"] == "PASS"
                for row in evidence
            ),

        "Previous_Independently_Reconciled_Fields":
            len(previous_fields),

        "Supplementary_Independently_Reconciled_Fields":
            len(reconciliation),

        "Combined_Independently_Reconciled_Fields":
            len(combined_coverage),

        "Supplementary_Views_Assessed":
            len(grain_results),

        "Combined_Views_Assessed":
            len({
                row["View"]
                for row in combined_coverage
            }),

        "Supplementary_Aggregate_Rows":
            sum(
                row["Actual_Rows"]
                for row in grain_results
            ),

        "Previous_Independent_Cell_Comparisons":
            sum(
                int(row["Comparisons"])
                for row in previous_fields
            ),

        "Supplementary_Independent_Cell_Comparisons":
            supplementary_comparisons,

        "Supplementary_Independent_Cell_Differences":
            supplementary_differences,

        "Combined_Independent_Cell_Comparisons":
            combined_comparisons,

        "Combined_Independent_Cell_Differences":
            combined_differences,

        "Supplementary_Monetary_Fields":
            sum(
                row["Monetary_Comparisons"] > 0
                for row in reconciliation
            ),

        "Combined_Monetary_Fields":
            sum(
                row["Monetary_Comparisons"] > 0
                for row in combined_coverage
            ),

        "Supplementary_Monetary_Comparisons":
            sum(
                row["Monetary_Comparisons"]
                for row in reconciliation
            ),

        "Combined_Monetary_Comparisons":
            monetary_comparisons,

        "Combined_Monetary_Differences":
            monetary_differences,

        "Previous_Benchmarks_Passed":
            sum(
                row["Status"] == "PASS"
                and row["Validation_Stage"] == "37C1"
                for row in benchmark_results
            ),

        "Supplementary_Benchmarks_Passed":
            sum(
                row["Status"] == "PASS"
                and row["Validation_Stage"] == "37C2"
                for row in benchmark_results
            ),

        "Combined_Benchmarks_Passed":
            benchmark_passes,

        "Controls_Assessed": len(controls),

        "Controls_Passed": passed_controls,

        "Controls_Failed": failed_controls,

        "Previous_Controls_Passed":
            previous_summary.get(
                "Controls_Passed",
                0
            ),

        "Combined_Controls_Passed":
            previous_summary.get(
                "Controls_Passed",
                0
            ) + passed_controls,

        "Movement_Exclusions_Explained":
            previous_summary.get(
                "Movement_Exclusions_Explained"
            ),

        "Unmatched_Effective_Policies":
            previous_summary.get(
                "Unmatched_Effective_Policies"
            ),

        "Inactive_Effective_Policy_Matches":
            previous_summary.get(
                "Inactive_Effective_Policy_Matches"
            ),

        "Database_SHA256_Before":
            database_before,

        "Database_SHA256_After":
            database_after,

        "All_Databases_Unchanged": unchanged,

        "Full_Independent_Column_Coverage":
            technical_passed and full_coverage,

        "Independent_Aggregation_Validation_Passed":
            technical_passed,

        "Independent_Monetary_Reconciliation_Passed":
            technical_passed
            and monetary_differences == 0,

        "Full_Monetary_Precision_Certified": False,

        "Final_Aggregation_Certification_Completed":
            False,

        "Source_Data_Modifications": 0,

        "SQL_Definitions_Modified": False,

        "Production_Database_Promoted": False,

        "Currency_Confirmed": False,

        "Actual_Stock_On_Hand_Confirmed": False,

        "Complete_Inventory_Ledger_Confirmed": False,

        "Inventory_Valuation_Approved": False,

        "Inventory_Turnover_Certified": False,

        "Inventory_Ageing_Certified": False,

        "Business_KPIs_Certified": 0,

        "Business_Approval_Completed": False,

        "Technical_Independent_Validation_Passed":
            technical_passed,

        "Ready_For_Script_37D":
            technical_passed,

        "Execution_Error": execution_error,

        "Execution_Time_Seconds":
            round(time.perf_counter() - started, 2),

        "Run_Archive": str(ARCHIVE),

        "Report_SHA256": report_hashes
    }

    summary_filename = (
        "721_inventory_consolidated_validation_summary.json"
    )

    write_json(
        ARCHIVE / summary_filename,
        summary
    )

    # ========================================================
    # 24. CONTROLLED EVIDENCE PUBLICATION
    # ========================================================

    if technical_passed:

        published = []

        try:

            VALIDATION.mkdir(
                parents=True,
                exist_ok=True
            )

            for filename in [
                *reports.keys(),
                summary_filename
            ]:

                source = ARCHIVE / filename

                destination = (
                    VALIDATION
                    / f"{RUN_ID}_{filename}"
                )

                with destination.open("xb") as handle:

                    published.append(destination)

                    handle.write(
                        source.read_bytes()
                    )

                if (
                    sha256_file(source)
                    != sha256_file(destination)
                ):

                    raise RuntimeError(
                        f"Publication hash mismatch: {filename}"
                    )

        except Exception as error:

            for path in published:

                path.unlink(missing_ok=True)

            technical_passed = False

            for field in [
                "Full_Independent_Column_Coverage",
                "Independent_Aggregation_Validation_Passed",
                "Independent_Monetary_Reconciliation_Passed",
                "Technical_Independent_Validation_Passed",
                "Ready_For_Script_37D"
            ]:

                summary[field] = False

            summary["Execution_Error"] = (
                f"Evidence publication failed: {error}"
            )

            write_json(
                ARCHIVE / summary_filename,
                summary
            )

    # ========================================================
    # 25. FINAL EXECUTION OUTPUT
    # ========================================================

    print("\n" + "=" * 75)
    print("INVENTORY INDEPENDENT VALIDATION COMPLETION")
    print("=" * 75)

    print(f"Run ID: {RUN_ID}")

    print(f"Previous validation run: {PREVIOUS_RUN}")

    print(f"Controls assessed: {len(controls):,}")

    print(f"Controls passed: {passed_controls:,}")

    print(f"Controls failed: {failed_controls:,}")

    print(
        "Previous validated columns: "
        f"{len(previous_fields):,}"
    )

    print(
        "Supplementary validated columns: "
        f"{len(reconciliation):,}"
    )

    print(
        "Combined validated columns: "
        f"{len(combined_coverage):,}/348"
    )

    print(
        "Supplementary cell comparisons: "
        f"{supplementary_comparisons:,}"
    )

    print(
        "Supplementary cell differences: "
        f"{supplementary_differences:,}"
    )

    print(
        "Combined independent cell comparisons: "
        f"{combined_comparisons:,}"
    )

    print(
        "Combined independent cell differences: "
        f"{combined_differences:,}"
    )

    print(
        "Combined monetary fields: "
        f"{summary['Combined_Monetary_Fields']:,}"
    )

    print(
        "Combined monetary comparisons: "
        f"{monetary_comparisons:,}"
    )

    print(
        "Combined monetary differences: "
        f"{monetary_differences:,}"
    )

    print(
        "Supplementary aggregate views: "
        f"{len(grain_results):,}/8"
    )

    print(
        "Combined benchmark passes: "
        f"{benchmark_passes:,}/41"
    )

    print(
        "Full independent column coverage: "
        f"{summary['Full_Independent_Column_Coverage']}"
    )

    print(f"All databases unchanged: {unchanged}")

    print(
        "Technical independent validation passed: "
        f"{technical_passed}"
    )

    print(f"Ready for Script 37D: {technical_passed}")

    print("Production database promoted: False")

    print("Source data modifications: 0")

    print("Business KPIs certified: 0")

    print(
        "Execution time: "
        f"{summary['Execution_Time_Seconds']} seconds"
    )

    print(
        f"Execution error: {summary['Execution_Error']}"
    )

    print(f"Archive: {ARCHIVE}")

    print("=" * 75)

    print("\nFINAL SUMMARY JSON")

    print(
        json.dumps(
            summary,
            indent=2,
            default=str
        )
    )

    return 0 if technical_passed else 1


if __name__ == "__main__":

    raise SystemExit(main())
