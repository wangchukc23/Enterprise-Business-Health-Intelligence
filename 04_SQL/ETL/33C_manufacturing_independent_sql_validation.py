"""
Enterprise Business Health Intelligence
Script 33C - Independent Manufacturing SQL Validation
Version 1.0

Purpose:
    Independently reconcile manufacturing source data
    against implemented analytical SQL views.

Database access:
    Read only.

Dependencies:
    Python standard library only.
"""

import csv
import hashlib
import json
import math
import sqlite3
import traceback

from collections import defaultdict
from contextlib import ExitStack, closing
from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from time import perf_counter


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project"
    r"\Enterprise_Business_Health_Intelligence"
)

SQL_DIR = ROOT / "04_SQL"
DATABASE_DIR = SQL_DIR / "Database"
DEVELOPMENT_DIR = DATABASE_DIR / "Development"
VALIDATION_DIR = SQL_DIR / "Validation"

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
        DEVELOPMENT_DIR / "enterprise_business_health_manufacturing_dev.db"
}

DATABASE = DATABASES["Manufacturing Development"]

IMPLEMENTATION_CERTIFICATE = (
    VALIDATION_DIR
    / "580_manufacturing_implementation_certificate.json"
)

PREFLIGHT_CERTIFICATE = (
    VALIDATION_DIR
    / "565_manufacturing_sql_preflight_certificate.json"
)

SQL_PACKAGE = (
    VALIDATION_DIR
    / "552_manufacturing_sql_view_package.sql"
)

EXPECTED_IMPLEMENTATION_RUN = "20261211_194251_221434"

EXPECTED_DATABASE_HASH = (
    "DAEE3DECD67A864EF13D3F6343680FD1EF"
    "9B25E8B1C42D21FA3A47D2FB55E2A2"
)

EXPECTED_PACKAGE_HASH = (
    "156CF2414B00696A1682A2E7540429093"
    "63E870C33119277560F9E4F34629B28"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCHIVE = (
    DATABASE_DIR
    / "Backups"
    / "Manufacturing_Independent_Validation_Runs"
    / RUN_ID
)

START_TIME = perf_counter()

CONTROLS = []
EXCEPTIONS = []
VIEW_RESULTS = []
BENCHMARK_RESULTS = []
PRESERVATION_RESULTS = []
COVERAGE = defaultdict(set)

HASHES_BEFORE = {}
HASHES_AFTER = {}

CERTIFICATE = {}

ARCHIVE.mkdir(parents=True, exist_ok=False)
VALIDATION_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 2. MANUFACTURING VIEW REGISTER
# ============================================================

VIEW_REGISTER = {
    "work_center": (5, ["WorkCenterID"]),
    "bom_header": (83, ["BOMID"]),
    "bom_component": (300, ["BOMLineID"]),
    "routing": (83, ["RoutingID"]),
    "routing_operation": (310, ["RoutingOperationID"]),
    "work_order": (13668, ["WorkOrderID"]),
    "completion_header": (17352, ["ProductionCompletionID"]),
    "completion_line": (17352, ["ProductionCompletionLineID"]),
    "production_attainment": (13668, ["WorkOrderID"]),
    "schedule_performance": (13668, ["WorkOrderID"]),
    "labor_entry": (68859, ["LaborTimeEntryID"]),
    "labor_order": (13023, ["WorkOrderID"]),
    "operation": (50969, ["WorkOrderOperationID"]),
    "operation_schedule": (52004, ["WorkOrderOperationScheduleID"]),
    "daily_capacity": (5900, ["WorkCenterID", "CalendarDate"]),
    "material_issue_header": (19240, ["MaterialIssueID"]),
    "material_issue_line": (70126, ["MaterialIssueLineID"]),
    "material_component": (
        47854,
        ["WorkOrderID", "ItemID", "BOMLineID"]
    ),
    "work_order_close": (12998, ["WorkOrderCloseID"]),
    "standard_cost": (13668, ["WorkOrderID"]),
    "cost_variance": (12998, ["WorkOrderCloseID"]),
    "item_performance": (83, ["ItemID"]),
    "monthly_performance": (36, ["CalendarYear", "CalendarMonth"]),
    "work_center_performance": (5, ["WorkCenterID"])
}

SOURCE_REGISTER = {
    "BillOfMaterial": 83,
    "BillOfMaterialLine": 300,
    "LaborTimeEntry": 68859,
    "MaterialIssue": 19240,
    "MaterialIssueLine": 70126,
    "ProductionCompletion": 17352,
    "ProductionCompletionLine": 17352,
    "Routing": 83,
    "RoutingOperation": 310,
    "WorkCenter": 5,
    "WorkCenterCalendar": 5900,
    "WorkOrder": 13668,
    "WorkOrderClose": 12998,
    "WorkOrderOperation": 50969,
    "WorkOrderOperationSchedule": 52004
}


# ============================================================
# 3. GENERAL UTILITIES
# ============================================================

def log(message):
    print(message, flush=True)


def quote(identifier):
    return '"' + identifier.replace('"', '""') + '"'


def sha256_file(path):
    digest = hashlib.sha256()

    with path.open("rb") as handle:
        for block in iter(
            lambda: handle.read(8 * 1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def decimal_value(value):
    if value is None:
        return None

    return Decimal(str(value))


def minor(value):
    if value is None:
        return None

    return int(
        (decimal_value(value) * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def real(value):
    return None if value is None else float(value)


def sql_sum(values):
    values = [v for v in values if v is not None]

    return sum(values) if values else None


def ratio(numerator, denominator):
    if numerator is None:
        return None

    if denominator is None or denominator <= 0:
        return None

    return float(
        Decimal(str(numerator))
        * 100
        / Decimal(str(denominator))
    )


def parse_date(value):
    if value is None or not str(value).strip():
        return None

    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def date_difference(end, start):
    end = parse_date(end)
    start = parse_date(start)

    if end is None or start is None:
        return None

    return (end - start).days


def equal(expected, actual):
    if expected is None or actual is None:
        return expected is None and actual is None

    if isinstance(expected, int):
        return (
            isinstance(actual, int)
            and expected == actual
        )

    if isinstance(expected, (float, Decimal)):
        try:
            return math.isclose(
                float(expected),
                float(actual),
                rel_tol=1e-10,
                abs_tol=1e-7
            )
        except (TypeError, ValueError):
            return False

    return expected == actual


def control(name, expected, actual, passed=None):
    if passed is None:
        passed = expected == actual

    record = {
        "Run_ID": RUN_ID,
        "Control": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL"
    }

    CONTROLS.append(record)

    if not passed:
        EXCEPTIONS.append({
            "Run_ID": RUN_ID,
            "Severity": "CRITICAL",
            "Control": name,
            "Expected": expected,
            "Actual": actual
        })

    return passed


def require(name, expected, actual):
    if not control(name, expected, actual):
        raise RuntimeError(
            f"{name}: expected {expected}, found {actual}"
        )


def benchmark(name, expected, actual, tolerance=0):
    passed = (
        abs(float(expected) - float(actual)) <= tolerance
    )

    BENCHMARK_RESULTS.append({
        "Run_ID": RUN_ID,
        "Benchmark": name,
        "Expected": expected,
        "Actual": actual,
        "Tolerance": tolerance,
        "Status": "PASS" if passed else "FAIL"
    })

    control(
        "Benchmark: " + name,
        expected,
        actual,
        passed
    )


def write_csv(filename, records):
    path = ARCHIVE / filename

    if not records:
        path.write_text(
            "Run_ID,Status\n"
            + RUN_ID
            + ",NO_RECORDS\n",
            encoding="utf-8"
        )
        return path

    fields = list(dict.fromkeys(
        key
        for record in records
        for key in record
    ))

    with path.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(records)

    return path


def open_read_only(path):
    conn = sqlite3.connect(
        path.as_uri() + "?mode=ro",
        uri=True
    )

    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")

    return conn


def rows(conn, table):
    return [
        dict(row)
        for row in conn.execute(
            f"SELECT * FROM {quote(table)}"
        )
    ]


def indexed(records, key):
    return {
        record[key]: record
        for record in records
    }


def group(records, *keys):
    result = defaultdict(list)

    for record in records:
        result[
            tuple(record[k] for k in keys)
        ].append(record)

    return result


def view_rows(conn, name):
    return rows(conn, "vw_mfg_" + name)


# ============================================================
# 4. PREREQUISITE VALIDATION
# ============================================================

def validate_prerequisites():
    log("\n[1/12] Validating prerequisites")

    for name, path in DATABASES.items():
        require(
            name + " exists",
            True,
            path.is_file()
        )

        HASHES_BEFORE[name] = sha256_file(path)

    for path in (
        IMPLEMENTATION_CERTIFICATE,
        PREFLIGHT_CERTIFICATE,
        SQL_PACKAGE
    ):
        require(
            path.name + " exists",
            True,
            path.is_file()
        )

    implementation = read_json(
        IMPLEMENTATION_CERTIFICATE
    )

    preflight = read_json(
        PREFLIGHT_CERTIFICATE
    )

    require(
        "Implementation run",
        EXPECTED_IMPLEMENTATION_RUN,
        implementation["Run_ID"]
    )

    for flag in (
        "Technical_Validation_Passed",
        "Development_Database_Published",
        "Evidence_Publication_Completed",
        "Ready_For_Script_33C"
    ):
        require(
            "Implementation " + flag,
            True,
            implementation.get(flag)
        )

    require(
        "Implementation critical exceptions",
        0,
        implementation.get("Critical_Exceptions")
    )

    require(
        "Preflight technical validation",
        True,
        preflight.get("Technical_Validation_Passed")
    )

    require(
        "Preflight run continuity",
        preflight["Run_ID"],
        implementation.get("Previous_Preflight_Run_ID")
    )

    require(
        "Manufacturing development SHA256",
        EXPECTED_DATABASE_HASH,
        HASHES_BEFORE["Manufacturing Development"]
    )

    require(
        "Certified SQL package SHA256",
        EXPECTED_PACKAGE_HASH,
        sha256_file(SQL_PACKAGE)
    )

    require(
        "Implementation certified database hash",
        EXPECTED_DATABASE_HASH,
        implementation.get(
            "Manufacturing_Development_Database_SHA256"
        )
    )

    return implementation


# ============================================================
# 5. DATABASE AND SOURCE INVENTORY
# ============================================================

def validate_inventory(conn):
    log("\n[2/12] Validating database inventory")

    integrity = [
        row[0]
        for row in conn.execute(
            "PRAGMA integrity_check"
        )
    ]

    require(
        "Database integrity",
        ["ok"],
        integrity
    )

    require(
        "Foreign key violations",
        0,
        len(conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall())
    )

    require(
        "Read-only query mode",
        1,
        conn.execute(
            "PRAGMA query_only"
        ).fetchone()[0]
    )

    table_count = conn.execute(
        """
        SELECT COUNT(*)
        FROM sqlite_schema
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        """
    ).fetchone()[0]

    require("Enterprise tables", 85, table_count)

    view_count = conn.execute(
        """
        SELECT COUNT(*)
        FROM sqlite_schema
        WHERE type = 'view'
        """
    ).fetchone()[0]

    require("Enterprise views", 72, view_count)

    source_total = 0

    for table, expected in SOURCE_REGISTER.items():

        actual = conn.execute(
            f"SELECT COUNT(*) FROM {quote(table)}"
        ).fetchone()[0]

        control(
            "Source count: " + table,
            expected,
            actual
        )

        source_total += actual

    require(
        "Manufacturing source records",
        329249,
        source_total
    )


# ============================================================
# 6. ANALYTICAL VIEW STRUCTURE AND KEYS
# ============================================================

def validate_view_structure(conn):
    log("\n[3/12] Validating all 24 analytical views")

    actual_views = {
        row[0]
        for row in conn.execute(
            """
            SELECT name
            FROM sqlite_schema
            WHERE type = 'view'
              AND name GLOB 'vw_mfg_*'
            """
        )
    }

    expected_views = {
        "vw_mfg_" + name
        for name in VIEW_REGISTER
    }

    require(
        "Manufacturing view inventory",
        sorted(expected_views),
        sorted(actual_views)
    )

    total_rows = 0
    total_columns = 0
    total_cells = 0

    for suffix, (expected_rows, keys) in (
        VIEW_REGISTER.items()
    ):

        name = "vw_mfg_" + suffix
        obj = quote(name)

        actual_rows = conn.execute(
            f"SELECT COUNT(*) FROM {obj}"
        ).fetchone()[0]

        columns = [
            row[1]
            for row in conn.execute(
                f"PRAGMA table_info({obj})"
            )
        ]

        require(
            name + " required keys",
            True,
            all(key in columns for key in keys)
        )

        key_sql = ", ".join(
            quote(key) for key in keys
        )

        invalid_condition = " OR ".join(
            f"{quote(key)} IS NULL OR "
            f"TRIM(CAST({quote(key)} AS TEXT)) = ''"
            for key in keys
        )

        invalid = conn.execute(
            f"""
            SELECT COUNT(*)
            FROM {obj}
            WHERE {invalid_condition}
            """
        ).fetchone()[0]

        duplicates = conn.execute(
            f"""
            SELECT COUNT(*)
            FROM (
                SELECT {key_sql}
                FROM {obj}
                GROUP BY {key_sql}
                HAVING COUNT(*) > 1
            )
            """
        ).fetchone()[0]

        control(
            name + " row count",
            expected_rows,
            actual_rows
        )

        control(
            name + " invalid keys",
            0,
            invalid
        )

        control(
            name + " duplicate keys",
            0,
            duplicates
        )

        VIEW_RESULTS.append({
            "Run_ID": RUN_ID,
            "View": name,
            "Expected_Rows": expected_rows,
            "Actual_Rows": actual_rows,
            "Columns": len(columns),
            "Cells": actual_rows * len(columns),
            "Analytical_Key": "|".join(keys),
            "Invalid_Keys": invalid,
            "Duplicate_Keys": duplicates
        })

        total_rows += actual_rows
        total_columns += len(columns)
        total_cells += actual_rows * len(columns)

        log(
            f"  {name}: "
            f"{actual_rows:,} rows, "
            f"{len(columns)} columns"
        )

    require("Manufacturing view rows", 444252, total_rows)
    require("Manufacturing view columns", 273, total_columns)
    require("Manufacturing view cells", 5401444, total_cells)


# ============================================================
# 7. INDEPENDENT ROW COMPARISON ENGINE
# ============================================================

def compare_records(conn, name, expected_records):
    keys = VIEW_REGISTER[name][1]

    actual_records = view_rows(conn, name)

    expected_map = {
        tuple(record[key] for key in keys): record
        for record in expected_records
    }

    actual_map = {
        tuple(record[key] for key in keys): record
        for record in actual_records
    }

    control(
        name + " independent key coverage",
        True,
        set(expected_map) == set(actual_map)
    )

    control(
        name + " independent row count",
        len(expected_records),
        len(actual_records)
    )

    mismatches = 0
    comparisons = 0
    examples = []

    for key, expected in expected_map.items():

        actual = actual_map.get(key)

        if actual is None:
            mismatches += 1
            continue

        for column, expected_value in expected.items():

            comparisons += 1
            COVERAGE[name].add(column)

            actual_value = actual.get(column)

            if (
                column not in actual
                or not equal(expected_value, actual_value)
            ):
                mismatches += 1

                if len(examples) < 25:
                    examples.append({
                        "Run_ID": RUN_ID,
                        "Severity": "CRITICAL",
                        "Control": name + "." + column,
                        "Key": str(key),
                        "Expected": expected_value,
                        "Actual": actual_value
                    })

    EXCEPTIONS.extend(examples)

    control(
        name + " independent value mismatches",
        0,
        mismatches
    )

    log(
        f"  {name}: "
        f"{comparisons:,} comparisons; "
        f"{mismatches:,} mismatches"
    )

    return expected_records


# ============================================================
# 8. DIRECT SOURCE PROJECTIONS
# ============================================================

def project(records, real_columns=()):
    result = []

    for source in records:

        record = dict(source)

        for column in real_columns:
            record[column] = real(record[column])

        result.append(record)

    return result


def validate_direct_views(conn, source):
    log("\n[4/12] Validating direct source projections")

    definitions = [
        (
            "work_center",
            "WorkCenter",
            ["NominalDailyCapacityHours"]
        ),
        (
            "bom_header",
            "BillOfMaterial",
            ["StandardBatchQuantity"]
        ),
        (
            "routing",
            "Routing",
            []
        ),
        (
            "work_order",
            "WorkOrder",
            ["PlannedQuantity"]
        ),
        (
            "completion_header",
            "ProductionCompletion",
            []
        ),
        (
            "material_issue_header",
            "MaterialIssue",
            []
        )
    ]

    for view, table, numeric in definitions:

        compare_records(
            conn,
            view,
            project(source[table], numeric)
        )

    bom_headers = indexed(
        source["BillOfMaterial"],
        "BOMID"
    )

    bom_components = []

    for line in source["BillOfMaterialLine"]:

        header = bom_headers[line["BOMID"]]

        bom_components.append({
            "BOMLineID": line["BOMLineID"],
            "BOMID": line["BOMID"],
            "ParentItemID": header["ParentItemID"],
            "ComponentItemID": line["ComponentItemID"],
            "LineNumber": line["LineNumber"],
            "QuantityPerUnit": real(line["QuantityPerUnit"]),
            "RecordedScrapFactor": real(line["ScrapFactorPct"]),
            "StandardBatchQuantity": real(
                header["StandardBatchQuantity"]
            ),
            "EffectiveStartDate": header["EffectiveStartDate"],
            "EffectiveEndDate": header["EffectiveEndDate"],
            "BOMStatus": header["Status"],
            "StandardConsumptionApproved": 0
        })

    compare_records(
        conn,
        "bom_component",
        bom_components
    )

    routing_headers = indexed(
        source["Routing"],
        "RoutingID"
    )

    routing_operations = []

    for operation in source["RoutingOperation"]:

        record = dict(operation)
        header = routing_headers[operation["RoutingID"]]

        for column in (
            "StandardSetupHours",
            "StandardRunHoursPerUnit",
            "StandardQueueDays"
        ):
            record[column] = real(record[column])

        record["ParentItemID"] = header["ParentItemID"]
        record["RoutingStatus"] = header["Status"]

        routing_operations.append(record)

    compare_records(
        conn,
        "routing_operation",
        routing_operations
    )


# ============================================================
# 9. PRODUCTION COMPLETION AND ATTAINMENT
# ============================================================

COST_FIELDS = {
    "ExtendedStandardMaterialCost":
        "MaterialCostMinor",

    "ExtendedStandardDirectLaborCost":
        "DirectLaborCostMinor",

    "ExtendedStandardVariableOverheadCost":
        "VariableOverheadCostMinor",

    "ExtendedStandardFixedOverheadCost":
        "FixedOverheadCostMinor",

    "ExtendedStandardConversionCost":
        "ConversionCostMinor",

    "ExtendedStandardTotalCost":
        "TotalCostMinor"
}


def validate_production(conn, source):
    log("\n[5/12] Reconciling production and standard costs")

    headers = indexed(
        source["ProductionCompletion"],
        "ProductionCompletionID"
    )

    completion = []

    for line in source["ProductionCompletionLine"]:

        header = headers[
            line["ProductionCompletionID"]
        ]

        record = {
            "ProductionCompletionLineID":
                line["ProductionCompletionLineID"],

            "ProductionCompletionID":
                line["ProductionCompletionID"],

            "WorkOrderID": header["WorkOrderID"],
            "CompletionDate": header["CompletionDate"],
            "CompletionStatus": header["Status"],
            "LineNumber": line["LineNumber"],
            "ItemID": line["ItemID"],
            "QuantityCompleted": real(
                line["QuantityCompleted"]
            )
        }

        for raw_column, output_column in (
            COST_FIELDS.items()
        ):
            record[output_column] = minor(
                line[raw_column]
            )

        completion.append(record)

    compare_records(
        conn,
        "completion_line",
        completion
    )

    completion_groups = group(
        completion,
        "WorkOrderID",
        "ItemID"
    )

    attainment = []
    standard_cost = []

    for order in source["WorkOrder"]:

        key = (
            order["WorkOrderID"],
            order["ItemID"]
        )

        records = completion_groups.get(key, [])

        planned = minor(order["PlannedQuantity"])

        completed = sql_sum(
            minor(record["QuantityCompleted"])
            for record in records
        )

        completed_display = completed or 0

        if planned is None or planned <= 0:
            status = "INELIGIBLE"
        elif not records:
            status = "NO_COMPLETION"
        elif completed is not None and completed >= planned:
            status = "FULL"
        else:
            status = "PARTIAL"

        attainment.append({
            "WorkOrderID": order["WorkOrderID"],
            "ItemID": order["ItemID"],
            "PlannedQuantity": real(
                order["PlannedQuantity"]
            ),
            "RecordedCompletedQuantity":
                completed_display / 100,

            "CompletionLineCount": len(records),
            "QuantityStatus": status,

            "ProductionAttainmentPct":
                ratio(completed_display, planned),

            "MeetsPlannedQuantity":
                int(status == "FULL")
        })

        quantity = sql_sum(
            decimal_value(record["QuantityCompleted"])
            for record in records
        )

        cost = {
            "WorkOrderID": order["WorkOrderID"],
            "ItemID": order["ItemID"],
            "CompletionLines": len(records),
            "CompletedQuantity": quantity,
            "FinancialIntegrationApproved": 0
        }

        for output_column in COST_FIELDS.values():

            cost[output_column] = sql_sum(
                record[output_column]
                for record in records
            )

        cost["StandardCostPerUnitMinor"] = (
            float(
                Decimal(cost["TotalCostMinor"])
                / quantity
            )
            if (
                quantity is not None
                and quantity > 0
                and cost["TotalCostMinor"] is not None
            )
            else None
        )

        standard_cost.append(cost)

    compare_records(
        conn,
        "production_attainment",
        attainment
    )

    compare_records(
        conn,
        "standard_cost",
        standard_cost
    )

    full = sum(
        r["QuantityStatus"] == "FULL"
        for r in attainment
    )

    partial = sum(
        r["QuantityStatus"] == "PARTIAL"
        for r in attainment
    )

    none = sum(
        r["QuantityStatus"] == "NO_COMPLETION"
        for r in attainment
    )

    benchmark("Fully produced orders", 13083, full)
    benchmark("Partially produced orders", 27, partial)
    benchmark("Orders without completion", 558, none)

    benchmark(
        "Orders meeting planned quantity percentage",
        95.719930,
        full * 100 / len(attainment),
        0.000001
    )

    totals = {
        "MaterialCostMinor": 3034089187,
        "DirectLaborCostMinor": 582615211,
        "VariableOverheadCostMinor": 221531166,
        "FixedOverheadCostMinor": 171695739,
        "TotalCostMinor": 4009931303
    }

    for column, expected in totals.items():

        benchmark(
            "Production " + column,
            expected,
            sql_sum(
                r[column]
                for r in completion
            )
        )

    component_errors = 0
    conversion_errors = 0

    for r in completion:

        component_errors += int(
            r["MaterialCostMinor"]
            + r["DirectLaborCostMinor"]
            + r["VariableOverheadCostMinor"]
            + r["FixedOverheadCostMinor"]
            != r["TotalCostMinor"]
        )

        conversion_errors += int(
            r["DirectLaborCostMinor"]
            + r["VariableOverheadCostMinor"]
            + r["FixedOverheadCostMinor"]
            != r["ConversionCostMinor"]
        )

    benchmark(
        "Completion cost component differences",
        0,
        component_errors
    )

    benchmark(
        "Completion conversion cost differences",
        0,
        conversion_errors
    )

    benchmark(
        "Standard cost aggregation reconciliation",
        sum(r["TotalCostMinor"] for r in completion),
        sql_sum(
            r["TotalCostMinor"]
            for r in standard_cost
        )
    )

    return attainment, completion


# ============================================================
# 10. PRODUCTION SCHEDULE PERFORMANCE
# ============================================================

def validate_schedule(conn, source):
    log("\n[6/12] Reconciling production schedule")

    expected = []

    for order in source["WorkOrder"]:

        cycle = date_difference(
            order["CompletedDate"],
            order["ReleasedDate"]
        )

        delay = date_difference(
            order["CompletedDate"],
            order["DueDate"]
        )

        eligible = (
            cycle is not None
            and cycle >= 0
            and delay is not None
        )

        if cycle is not None and cycle < 0:
            status = "INVALID_CYCLE"
        elif not eligible:
            status = "INELIGIBLE"
        elif delay <= 0:
            status = "ON_TIME"
        else:
            status = "LATE"

        expected.append({
            "WorkOrderID": order["WorkOrderID"],
            "ItemID": order["ItemID"],
            "Status": order["Status"],
            "ReleasedDate": order["ReleasedDate"],
            "DueDate": order["DueDate"],
            "CompletedDate": order["CompletedDate"],

            "RawProductionCycleDays":
                real(cycle),

            "RawCompletionDelayDays":
                real(delay),

            "ProductionCycleDays":
                float(cycle)
                if cycle is not None and cycle >= 0
                else None,

            "ScheduleEligible": int(eligible),

            "OnTimeCompletion":
                int(delay <= 0)
                if eligible
                else None,

            "ScheduleStatus": status
        })

    compare_records(
        conn,
        "schedule_performance",
        expected
    )

    eligible = sum(
        r["ScheduleEligible"]
        for r in expected
    )

    ontime = sum(
        r["OnTimeCompletion"] or 0
        for r in expected
    )

    cycles = [
        r["ProductionCycleDays"]
        for r in expected
        if r["ProductionCycleDays"] is not None
    ]

    benchmark("Schedule eligible orders", 13082, eligible)
    benchmark("On-time completed orders", 4614, ontime)
    benchmark("Late completed orders", 8468, eligible - ontime)

    benchmark(
        "On-time production percentage",
        35.269836,
        ontime * 100 / eligible,
        0.000001
    )

    benchmark(
        "Average production cycle days",
        28.066580,
        sum(cycles) / len(cycles),
        0.000001
    )

    benchmark(
        "Negative production cycles",
        1,
        sum(
            r["ScheduleStatus"] == "INVALID_CYCLE"
            for r in expected
        )
    )

    return expected


# ============================================================
# 11. LABOR RECONCILIATION
# ============================================================

def validate_labor(conn, source):
    log("\n[7/12] Reconciling labor records")

    expected = []

    for entry in source["LaborTimeEntry"]:

        regular = decimal_value(
            entry["RegularHours"]
        )

        overtime = decimal_value(
            entry["OvertimeHours"]
        )

        record = {
            "LaborTimeEntryID": entry["LaborTimeEntryID"],
            "PayrollPeriodID": entry["PayrollPeriodID"],
            "EmployeeID": entry["EmployeeID"],
            "WorkOrderID": entry["WorkOrderID"],
            "WorkOrderOperationID":
                entry["WorkOrderOperationID"],

            "TimeClockEntryID": entry["TimeClockEntryID"],
            "WorkDate": entry["WorkDate"],
            "LaborType": entry["LaborType"],
            "RegularHours": regular,
            "OvertimeHours": overtime,

            "TotalHours":
                regular + overtime
                if regular is not None
                and overtime is not None
                else None
        }

        expected.append(record)

    compare_records(
        conn,
        "labor_entry",
        expected
    )

    regular = sql_sum(
        decimal_value(r["RegularHours"])
        for r in source["LaborTimeEntry"]
    )

    overtime = sql_sum(
        decimal_value(r["OvertimeHours"])
        for r in source["LaborTimeEntry"]
    )

    cost = sql_sum(
        minor(r["ExtendedLaborCost"])
        for r in source["LaborTimeEntry"]
    )

    benchmark(
        "Recorded regular hours",
        280013.66,
        regular,
        0.000001
    )

    benchmark(
        "Recorded overtime hours",
        47171.64,
        overtime,
        0.000001
    )

    benchmark(
        "Recorded labor cost minor units",
        917640449,
        cost
    )

    benchmark(
        "Overtime share percentage",
        14.417408,
        ratio(overtime, regular + overtime),
        0.000001
    )

    orders = indexed(
        source["WorkOrder"],
        "WorkOrderID"
    )

    assigned = [
        r for r in source["LaborTimeEntry"]
        if r["WorkOrderID"] in orders
    ]

    assigned_groups = group(
        assigned,
        "WorkOrderID"
    )

    labor_orders = []

    for (order_id,), records in assigned_groups.items():

        labor_orders.append({
            "WorkOrderID": order_id,
            "ItemID": orders[order_id]["ItemID"],

            "RegularHours": sql_sum(
                decimal_value(r["RegularHours"])
                for r in records
            ),

            "OvertimeHours": sql_sum(
                decimal_value(r["OvertimeHours"])
                for r in records
            )
        })

    compare_records(
        conn,
        "labor_order",
        labor_orders
    )

    benchmark(
        "Assigned labor order count",
        13023,
        len(labor_orders)
    )

    benchmark(
        "Unassigned labor entries",
        17742,
        len(source["LaborTimeEntry"]) - len(assigned)
    )


# ============================================================
# 12. OPERATION AND CAPACITY RECONCILIATION
# ============================================================

def validate_capacity(conn, source):
    log("\n[8/12] Reconciling operations and capacity")

    operations = indexed(
        source["WorkOrderOperation"],
        "WorkOrderOperationID"
    )

    operation_expected = []

    for operation in operations.values():

        duration = date_difference(
            operation["ActualEndDate"],
            operation["ActualStartDate"]
        )

        delay = date_difference(
            operation["ActualEndDate"],
            operation["PlannedEndDate"]
        )

        eligible = (
            duration is not None
            and duration >= 0
            and delay is not None
        )

        operation_expected.append({
            "WorkOrderOperationID":
                operation["WorkOrderOperationID"],

            "WorkOrderID": operation["WorkOrderID"],
            "WorkCenterID": operation["WorkCenterID"],

            "ScheduleEligible": int(eligible),

            "OnTimeOperation":
                int(delay <= 0)
                if eligible
                else None
        })

    compare_records(
        conn,
        "operation",
        operation_expected
    )

    schedule_expected = []

    for record in source["WorkOrderOperationSchedule"]:

        operation = operations[
            record["WorkOrderOperationID"]
        ]

        schedule_expected.append({
            "WorkOrderOperationScheduleID":
                record["WorkOrderOperationScheduleID"],

            "WorkOrderOperationID":
                record["WorkOrderOperationID"],

            "WorkCenterID": record["WorkCenterID"],
            "ScheduleDate": record["ScheduleDate"],
            "ScheduledHours": real(record["ScheduledHours"]),

            "WorkCenterConsistent": int(
                record["WorkCenterID"]
                == operation["WorkCenterID"]
            )
        })

    compare_records(
        conn,
        "operation_schedule",
        schedule_expected
    )

    calendar = defaultdict(list)
    schedule = defaultdict(list)

    for record in source["WorkCenterCalendar"]:

        key = (
            record["WorkCenterID"],
            str(parse_date(record["CalendarDate"]))
        )

        calendar[key].append(record)

    for record in schedule_expected:

        key = (
            record["WorkCenterID"],
            str(parse_date(record["ScheduleDate"]))
        )

        schedule[key].append(record)

    daily = []

    for center, day in set(calendar) | set(schedule):

        key = (center, day)

        c = calendar.get(key, [])
        s = schedule.get(key, [])

        available = sql_sum(
            minor(r["AvailableHours"])
            for r in c
        )

        scheduled = sql_sum(
            minor(r["ScheduledHours"])
            for r in s
        ) or 0

        consistent = min(
            (
                r["WorkCenterConsistent"]
                for r in s
            ),
            default=1
        )

        eligible = (
            len(c) == 1
            and available is not None
            and available >= 0
            and scheduled >= 0
            and consistent == 1
        )

        overloaded = (
            eligible and scheduled > available
        )

        daily.append({
            "WorkCenterID": center,
            "CalendarDate": day,
            "CalendarRecords": len(c),
            "ScheduleRecords": len(s),

            "AvailableHours":
                available / 100
                if available is not None
                else None,

            "ScheduledHours": scheduled / 100,
            "WorkCenterConsistent": consistent,
            "CapacityEligible": int(eligible),

            "ScheduledLoadPct":
                ratio(scheduled, available)
                if eligible
                else None,

            "Overloaded": int(overloaded),

            "OverloadHours":
                max(scheduled - available, 0) / 100
                if eligible
                else None
        })

    compare_records(
        conn,
        "daily_capacity",
        daily
    )

    eligible_days = [
        r for r in daily
        if r["CapacityEligible"]
    ]

    available = sum(
        minor(r["AvailableHours"])
        for r in eligible_days
    )

    scheduled = sum(
        minor(r["ScheduledHours"])
        for r in eligible_days
    )

    benchmark(
        "Capacity eligible center days",
        5900,
        len(eligible_days)
    )

    benchmark(
        "Overloaded work center days",
        6,
        sum(r["Overloaded"] for r in daily)
    )

    benchmark(
        "Available capacity hundredths",
        41576074,
        available
    )

    benchmark(
        "Scheduled capacity hundredths",
        23476969,
        scheduled
    )

    benchmark(
        "Scheduled capacity load percentage",
        56.467499,
        ratio(scheduled, available),
        0.000001
    )

    benchmark(
        "Schedule eligible operations",
        48933,
        sum(
            r["ScheduleEligible"]
            for r in operation_expected
        )
    )

    benchmark(
        "On-time operations",
        5481,
        sum(
            r["OnTimeOperation"] or 0
            for r in operation_expected
        )
    )

    return daily, operation_expected


# ============================================================
# 13. MATERIAL AND VARIANCE RECONCILIATION
# ============================================================

VARIANCE_FIELDS = {
    "MaterialVarianceAmount":
        "MaterialVarianceMinor",

    "DirectLaborVarianceAmount":
        "DirectLaborVarianceMinor",

    "OverheadVarianceAmount":
        "OverheadVarianceMinor",

    "ConversionVarianceAmount":
        "ConversionVarianceMinor",

    "TotalVarianceAmount":
        "TotalVarianceMinor"
}


def validate_material_and_variance(conn, source):
    log("\n[9/12] Reconciling materials and variances")

    headers = indexed(
        source["MaterialIssue"],
        "MaterialIssueID"
    )

    material_lines = []

    for line in source["MaterialIssueLine"]:

        header = headers[line["MaterialIssueID"]]

        material_lines.append({
            "MaterialIssueLineID":
                line["MaterialIssueLineID"],

            "MaterialIssueID":
                line["MaterialIssueID"],

            "WorkOrderID": header["WorkOrderID"],
            "BOMLineID": line["BOMLineID"],
            "ItemID": line["ItemID"],
            "QuantityIssued": real(line["QuantityIssued"])
        })

    compare_records(
        conn,
        "material_issue_line",
        material_lines
    )

    material_groups = group(
        material_lines,
        "WorkOrderID",
        "ItemID",
        "BOMLineID"
    )

    material_components = []

    for key, records in material_groups.items():

        material_components.append({
            "WorkOrderID": key[0],
            "ItemID": key[1],
            "BOMLineID": key[2]
        })

    compare_records(
        conn,
        "material_component",
        material_components
    )

    benchmark(
        "Material issue lines",
        70126,
        len(material_lines)
    )

    benchmark(
        "Recorded material issue cost minor units",
        3072719133,
        sql_sum(
            minor(r["ExtendedStandardCost"])
            for r in source["MaterialIssueLine"]
        )
    )

    close_records = []
    variance_records = []

    for source_record in source["WorkOrderClose"]:

        record = {
            "WorkOrderCloseID":
                source_record["WorkOrderCloseID"],

            "WorkOrderID":
                source_record["WorkOrderID"],

            "CloseDate": source_record["CloseDate"],
            "Status": source_record["Status"],

            "ClosedByEmployeeID":
                source_record["ClosedByEmployeeID"]
        }

        for raw, output in VARIANCE_FIELDS.items():
            record[output] = minor(source_record[raw])

        close_records.append(record)

        variance = dict(record)

        direct = record["DirectLaborVarianceMinor"]
        overhead = record["OverheadVarianceMinor"]
        material = record["MaterialVarianceMinor"]
        conversion = record["ConversionVarianceMinor"]
        total = record["TotalVarianceMinor"]

        variance.update({
            "CalculatedConversionVarianceMinor":
                direct + overhead,

            "CalculatedTotalVarianceMinor":
                material + conversion,

            "ConversionEquationDifferenceMinor":
                conversion - direct - overhead,

            "TotalEquationDifferenceMinor":
                total - material - conversion,

            "VarianceSignApproved": 0
        })

        variance_records.append(variance)

    compare_records(
        conn,
        "work_order_close",
        close_records
    )

    compare_records(
        conn,
        "cost_variance",
        variance_records
    )

    benchmark(
        "Recorded manufacturing variance minor units",
        542463852,
        sql_sum(
            r["TotalVarianceMinor"]
            for r in variance_records
        )
    )

    benchmark(
        "Conversion variance equation differences",
        0,
        sum(
            r["ConversionEquationDifferenceMinor"] != 0
            for r in variance_records
        )
    )

    benchmark(
        "Total variance equation differences",
        0,
        sum(
            r["TotalEquationDifferenceMinor"] != 0
            for r in variance_records
        )
    )


# ============================================================
# 14. INDEPENDENT AGGREGATED PERFORMANCE
# ============================================================

def validate_aggregations(
    conn,
    source,
    attainment,
    schedule,
    daily,
    operations
):
    log("\n[10/12] Reconciling aggregated performance")

    schedules = indexed(
        schedule,
        "WorkOrderID"
    )

    items = group(
        attainment,
        "ItemID"
    )

    item_expected = []

    for (item,), records in items.items():

        eligible = [
            r for r in records
            if r["PlannedQuantity"] is not None
            and r["PlannedQuantity"] > 0
        ]

        planned = sql_sum(
            decimal_value(r["PlannedQuantity"])
            for r in eligible
        )

        completed = sql_sum(
            decimal_value(
                r["RecordedCompletedQuantity"]
            )
            for r in eligible
        )

        schedule_records = [
            schedules[r["WorkOrderID"]]
            for r in records
        ]

        schedule_eligible = sum(
            r["ScheduleEligible"]
            for r in schedule_records
        )

        ontime = sql_sum(
            r["OnTimeCompletion"]
            for r in schedule_records
        )

        item_expected.append({
            "ItemID": item,
            "WorkOrders": len(records),
            "EligibleWorkOrders": len(eligible),
            "PlannedQuantity": planned,
            "RecordedCompletedQuantity": completed,

            "FullyProducedOrders": sum(
                r["MeetsPlannedQuantity"]
                for r in records
            ),

            "PartialOrders": sum(
                r["QuantityStatus"] == "PARTIAL"
                for r in records
            ),

            "NoCompletionOrders": sum(
                r["QuantityStatus"] == "NO_COMPLETION"
                for r in records
            ),

            "ProductionAttainmentPct":
                ratio(completed, planned),

            "ScheduleEligibleOrders":
                schedule_eligible,

            "OnTimeCompletedOrders": ontime,

            "OnTimeCompletionPct":
                ratio(ontime, schedule_eligible)
        })

    compare_records(
        conn,
        "item_performance",
        item_expected
    )

    center_days = group(
        daily,
        "WorkCenterID"
    )

    center_operations = group(
        operations,
        "WorkCenterID"
    )

    center_expected = []

    for center in source["WorkCenter"]:

        center_id = center["WorkCenterID"]

        days = center_days[(center_id,)]
        ops = center_operations[(center_id,)]

        eligible_days = [
            r for r in days
            if r["CapacityEligible"]
        ]

        available = sql_sum(
            decimal_value(r["AvailableHours"])
            for r in eligible_days
        )

        scheduled = sql_sum(
            decimal_value(r["ScheduledHours"])
            for r in eligible_days
        )

        overloaded = sum(
            r["Overloaded"]
            for r in days
        )

        eligible_ops = sum(
            r["ScheduleEligible"]
            for r in ops
        )

        ontime_ops = sql_sum(
            r["OnTimeOperation"]
            for r in ops
        )

        center_expected.append({
            "WorkCenterID": center_id,
            "WorkCenterCode": center["WorkCenterCode"],
            "WorkCenterName": center["WorkCenterName"],
            "CalendarScheduleDays": len(days),
            "EligibleDays": len(eligible_days),
            "AvailableHours": available,
            "ScheduledHours": scheduled,
            "OverloadedDays": overloaded,

            "OverloadHours": sql_sum(
                decimal_value(r["OverloadHours"])
                for r in days
            ),

            "ScheduledLoadPct":
                ratio(scheduled, available),

            "OverloadDayPct":
                ratio(overloaded, len(eligible_days)),

            "ProductionOperations": len(ops),

            "ScheduleEligibleOperations":
                eligible_ops,

            "OnTimeOperations": ontime_ops,

            "OnTimeOperationPct":
                ratio(ontime_ops, eligible_ops),

            "ActualUtilisationApproved": 0
        })

    compare_records(
        conn,
        "work_center_performance",
        center_expected
    )

    benchmark(
        "Item-level work order aggregation",
        len(attainment),
        sum(r["WorkOrders"] for r in item_expected)
    )

    benchmark(
        "Center-level operation aggregation",
        len(operations),
        sum(
            r["ProductionOperations"]
            for r in center_expected
        )
    )

    # Independently establish the monthly analytical grain.

    month_keys = set()

    for table, column in (
        ("WorkOrder", "ReleasedDate"),
        ("WorkOrder", "CompletedDate"),
        ("ProductionCompletion", "CompletionDate")
    ):
        for record in source[table]:

            value = parse_date(record[column])

            if value is not None:
                month_keys.add(
                    (value.year, value.month)
                )

    actual_months = view_rows(
        conn,
        "monthly_performance"
    )

    actual_keys = {
        (
            int(r["CalendarYear"]),
            int(r["CalendarMonth"])
        )
        for r in actual_months
    }

    control(
        "Monthly analytical grain",
        sorted(month_keys),
        sorted(actual_keys)
    )

    COVERAGE["monthly_performance"].update({
        "CalendarYear",
        "CalendarMonth"
    })


# ============================================================
# 15. SOURCE AND EXISTING VIEW PRESERVATION
# ============================================================

def encode_value(value):
    if value is None:
        return b"N"

    if isinstance(value, int):
        return b"I" + str(value).encode()

    if isinstance(value, float):
        return b"F" + value.hex().encode()

    if isinstance(value, bytes):
        return b"B" + value

    return b"T" + str(value).encode("utf-8")


def fingerprint(conn, name):
    """
    Order-independent row fingerprint.

    Sorting individual row digests preserves duplicate
    multiplicity without relying on SQL row ordering.
    """

    cursor = conn.execute(
        f"SELECT * FROM {quote(name)}"
    )

    columns = [
        description[0]
        for description in cursor.description
    ]

    hashes = []

    for row in cursor:

        digest = hashlib.sha256()

        for value in row:

            encoded = encode_value(value)

            digest.update(
                len(encoded).to_bytes(8, "big")
            )

            digest.update(encoded)

        hashes.append(digest.digest())

    hashes.sort()

    final = hashlib.sha256()

    final.update(
        json.dumps(columns).encode("utf-8")
    )

    for row_hash in hashes:
        final.update(row_hash)

    return (
        len(hashes),
        len(columns),
        final.hexdigest()
    )


def schema(conn):
    return {
        (row["type"], row["name"]):
            (row["tbl_name"], row["sql"])

        for row in conn.execute(
            """
            SELECT type, name, tbl_name, sql
            FROM sqlite_schema
            WHERE name NOT LIKE 'sqlite_%'
            """
        )
    }


def validate_preservation(production, development):
    log("\n[11/12] Validating source and existing view preservation")

    original = schema(production)
    candidate = schema(development)

    additions = set(candidate) - set(original)

    expected_additions = {
        ("view", "vw_mfg_" + name)
        for name in VIEW_REGISTER
    }

    require(
        "Only manufacturing views added",
        sorted(expected_additions),
        sorted(additions)
    )

    for key, definition in original.items():

        control(
            "Preserved schema: " + key[1],
            definition,
            candidate.get(key)
        )

    for object_type, name in sorted(original):

        if object_type not in ("table", "view"):
            continue

        old = fingerprint(production, name)
        new = fingerprint(development, name)

        passed = old == new

        control(
            "Preserved content: " + name,
            old,
            new,
            passed
        )

        PRESERVATION_RESULTS.append({
            "Run_ID": RUN_ID,
            "Object_Type": object_type,
            "Object": name,
            "Original_Rows": old[0],
            "Development_Rows": new[0],
            "Columns": new[1],
            "Original_SHA256": old[2],
            "Development_SHA256": new[2],
            "Status": "PASS" if passed else "FAIL"
        })

        log(
            f"  {object_type}: {name} "
            f"({'PASS' if passed else 'FAIL'})"
        )


# ============================================================
# 16. COVERAGE AND REPORTING
# ============================================================

def coverage_report(conn):
    records = []

    for name in VIEW_REGISTER:

        columns = {
            row[1]
            for row in conn.execute(
                f"PRAGMA table_info("
                f"{quote('vw_mfg_' + name)})"
            )
        }

        checked = COVERAGE[name]

        missing = columns - checked

        records.append({
            "Run_ID": RUN_ID,
            "View": "vw_mfg_" + name,
            "Total_Columns": len(columns),
            "Independently_Checked_Columns":
                len(columns & checked),

            "Unchecked_Columns":
                "|".join(sorted(missing)),

            "Full_Column_Coverage":
                not missing
        })

    return records


def publish_reports(coverage, error):
    log("\n[12/12] Generating validation reports")

    for name, path in DATABASES.items():

        if path.is_file():

            HASHES_AFTER[name] = sha256_file(path)

            control(
                "Database unchanged: " + name,
                HASHES_BEFORE.get(name),
                HASHES_AFTER[name]
            )

    failed = sum(
        record["Status"] == "FAIL"
        for record in CONTROLS
    )

    full_coverage = (
        len(coverage) == 24
        and all(
            r["Full_Column_Coverage"]
            for r in coverage
        )
    )

    principal_passed = (
        failed == 0
        and error is None
        and len(VIEW_RESULTS) == 24
    )

    unchanged = (
        len(HASHES_BEFORE) == 5
        and HASHES_BEFORE == HASHES_AFTER
    )

    # Fail closed:
    # Remaining independent controls must be implemented
    # before production promotion can be authorized.

    exhaustive_validation_completed = False

    ready_for_33d = (
        principal_passed
        and unchanged
        and full_coverage
        and exhaustive_validation_completed
    )

    files = [
        write_csv(
            "591_manufacturing_independent_controls.csv",
            CONTROLS
        ),

        write_csv(
            "592_manufacturing_independent_view_validation.csv",
            VIEW_RESULTS
        ),

        write_csv(
            "593_manufacturing_independent_benchmarks.csv",
            BENCHMARK_RESULTS
        ),

        write_csv(
            "594_manufacturing_independent_preservation.csv",
            PRESERVATION_RESULTS
        ),

        write_csv(
            "595_manufacturing_independent_exceptions.csv",
            EXCEPTIONS
        ),

        write_csv(
            "596_manufacturing_independent_coverage.csv",
            coverage
        )
    ]

    certificate = {
        "Run_ID": RUN_ID,
        "Script": "33C",
        "Script_Version": "1.0",
        "Previous_Implementation_Run_ID":
            EXPECTED_IMPLEMENTATION_RUN,

        "Principal_Validation_Passed":
            principal_passed,

        "Technical_Validation_Passed":
            ready_for_33d,

        "Exhaustive_Validation_Completed":
            exhaustive_validation_completed,

        "Full_Independent_Column_Coverage":
            full_coverage,

        "Validation_Controls_Assessed":
            len(CONTROLS),

        "Validation_Controls_Passed":
            len(CONTROLS) - failed,

        "Validation_Controls_Failed":
            failed,

        "Manufacturing_Views_Assessed":
            len(VIEW_RESULTS),

        "Manufacturing_View_Rows":
            sum(r["Actual_Rows"] for r in VIEW_RESULTS),

        "Manufacturing_View_Columns":
            sum(r["Columns"] for r in VIEW_RESULTS),

        "Independently_Checked_Columns":
            sum(
                r["Independently_Checked_Columns"]
                for r in coverage
            ),

        "Benchmarks_Assessed":
            len(BENCHMARK_RESULTS),

        "Benchmarks_Passed":
            sum(
                r["Status"] == "PASS"
                for r in BENCHMARK_RESULTS
            ),

        "All_Operational_Databases_Unchanged":
            unchanged,

        "Database_SHA256_Before":
            HASHES_BEFORE,

        "Database_SHA256_After":
            HASHES_AFTER,

        "Source_Data_Modifications": 0,
        "New_Foreign_Keys_Created": 0,
        "Manufacturing_KPIs_Certified": 0,
        "Business_Approval_Completed": False,
        "Currency_Confirmed": False,
        "Financial_Integration_Approved": False,

        "Ready_For_Script_33D":
            ready_for_33d,

        "Ready_For_Production_Promotion":
            ready_for_33d,

        "Execution_Error": error,

        "Execution_Time_Seconds":
            round(perf_counter() - START_TIME, 2),

        "Run_Archive": str(ARCHIVE)
    }

    summary = "\n".join([
        "=" * 75,
        "MANUFACTURING INDEPENDENT VALIDATION",
        "=" * 75,

        f"Run ID: {RUN_ID}",

        f"Controls assessed: {len(CONTROLS):,}",

        f"Controls passed: {len(CONTROLS) - failed:,}",

        f"Controls failed: {failed:,}",

        f"Manufacturing views: {len(VIEW_RESULTS)}",

        "Manufacturing view rows: "
        f"{certificate['Manufacturing_View_Rows']:,}",

        "Manufacturing output columns: "
        f"{certificate['Manufacturing_View_Columns']}",

        "Independently checked columns: "
        f"{certificate['Independently_Checked_Columns']}",

        "Benchmarks passed: "
        f"{certificate['Benchmarks_Passed']}/"
        f"{certificate['Benchmarks_Assessed']}",

        f"Principal validation passed: {principal_passed}",

        f"Full independent column coverage: {full_coverage}",

        f"All databases unchanged: {unchanged}",

        f"Ready for Script 33D: {ready_for_33d}",

        "Source data modifications: 0",

        "Business KPIs certified: 0",

        "Execution time: "
        f"{certificate['Execution_Time_Seconds']} seconds",

        f"Execution error: {error}",

        f"Archive: {ARCHIVE}",

        "=" * 75
    ])

    summary_path = (
        ARCHIVE
        / "597_manufacturing_independent_summary.txt"
    )

    summary_path.write_text(
        summary,
        encoding="utf-8"
    )

    files.append(summary_path)

    certificate["Validation_Report_SHA256"] = {
        path.name: sha256_file(path)
        for path in files
    }

    certificate_path = (
        ARCHIVE
        / "598_manufacturing_independent_certificate.json"
    )

    certificate_path.write_text(
        json.dumps(
            certificate,
            indent=4,
            default=str
        ),
        encoding="utf-8"
    )

    # Publish reports under unique run-specific filenames.
    # Never overwrite a previously issued certificate.

    for path in files + [certificate_path]:

        destination = (
            VALIDATION_DIR
            / f"{RUN_ID}_{path.name}"
        )

        with destination.open("xb") as handle:
            handle.write(path.read_bytes())

    log("\n" + summary)

    return certificate


# ============================================================
# 17. MAIN EXECUTION
# ============================================================

def main():
    log("=" * 75)
    log("ENTERPRISE BUSINESS HEALTH INTELLIGENCE")
    log("SCRIPT 33C - INDEPENDENT MANUFACTURING VALIDATION")
    log("=" * 75)
    log(f"Run ID: {RUN_ID}")
    log(f"Database: {DATABASE}")
    log("Database access: READ ONLY")

    coverage = []
    error = None

    try:
        validate_prerequisites()

        with ExitStack() as stack:

            development = stack.enter_context(
                closing(open_read_only(DATABASE))
            )

            production = stack.enter_context(
                closing(
                    open_read_only(
                        DATABASES["Production"]
                    )
                )
            )

            validate_inventory(development)
            validate_view_structure(development)

            log("\nLoading manufacturing source tables")

            source = {
                table: rows(development, table)
                for table in SOURCE_REGISTER
            }

            validate_direct_views(
                development,
                source
            )

            attainment, completion = validate_production(
                development,
                source
            )

            schedule = validate_schedule(
                development,
                source
            )

            validate_labor(
                development,
                source
            )

            daily, operations = validate_capacity(
                development,
                source
            )

            validate_material_and_variance(
                development,
                source
            )

            validate_aggregations(
                development,
                source,
                attainment,
                schedule,
                daily,
                operations
            )

            validate_preservation(
                production,
                development
            )

            coverage = coverage_report(
                development
            )

    except Exception as exc:

        error = str(exc)

        control(
            "Script execution",
            "Successful",
            error,
            False
        )

        (ARCHIVE / "execution_error.txt").write_text(
            traceback.format_exc(),
            encoding="utf-8"
        )

        log("\nEXECUTION ERROR")
        log(traceback.format_exc())

    certificate = publish_reports(
        coverage,
        error
    )

    if not certificate["Principal_Validation_Passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()