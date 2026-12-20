"""
Enterprise Business Health Intelligence
Script 33C2 - Manufacturing Independent Validation Completion
Version 1.0

Completes the 52 outstanding analytical columns.
Preserves previous validation evidence and all databases.
Uses independent Python calculations and Decimal arithmetic.
"""

import csv
import hashlib
import json
import math
import re
import sqlite3
import traceback

from collections import defaultdict
from contextlib import closing
from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from time import perf_counter


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project"
    r"\Enterprise_Business_Health_Intelligence"
)

SQL = ROOT / "04_SQL"
VALIDATION = SQL / "Validation"
DATABASE_DIR = SQL / "Database"
DEVELOPMENT = DATABASE_DIR / "Development"

PREVIOUS_RUN = "20261211_201644_923161"

IMPLEMENTATION_RUN = "20261211_194251_221434"

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    DATABASE_DIR
    / "Backups"
    / "Manufacturing_Independent_Completion_Runs"
    / RUN_ID
)

ARCHIVE.mkdir(parents=True, exist_ok=False)

DATABASES = {
    "Production":
        DATABASE_DIR / "enterprise_business_health.db",

    "Finance Development":
        DEVELOPMENT / "enterprise_business_health_dev.db",

    "Sales Development":
        DEVELOPMENT / "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DEVELOPMENT / "enterprise_business_health_procurement_dev.db",

    "Manufacturing Development":
        DEVELOPMENT / "enterprise_business_health_manufacturing_dev.db"
}

DATABASE = DATABASES["Manufacturing Development"]

PREVIOUS_ARCHIVE = (
    DATABASE_DIR
    / "Backups"
    / "Manufacturing_Independent_Validation_Runs"
    / PREVIOUS_RUN
)

PREVIOUS_CERTIFICATE = (
    PREVIOUS_ARCHIVE
    / "598_manufacturing_independent_certificate.json"
)

PREVIOUS_COVERAGE = (
    PREVIOUS_ARCHIVE
    / "596_manufacturing_independent_coverage.csv"
)

IMPLEMENTATION_CERTIFICATE = (
    VALIDATION
    / "580_manufacturing_implementation_certificate.json"
)

PREFLIGHT_CERTIFICATE = (
    VALIDATION
    / "565_manufacturing_sql_preflight_certificate.json"
)

SQL_PACKAGE = (
    VALIDATION
    / "552_manufacturing_sql_view_package.sql"
)

START = perf_counter()

CONTROLS = []
EXCEPTIONS = []
COLUMN_RESULTS = []
MONETARY_RESULTS = []
AGGREGATION_RESULTS = []
DEPENDENCY_RESULTS = []
EVIDENCE_RESULTS = []

HASHES_BEFORE = {}
HASHES_AFTER = {}
EVIDENCE_HASHES = {}

VALIDATED_COLUMNS = set()

EXPECTED_DATABASE_HASH = (
    "DAEE3DECD67A864EF13D3F6343680FD1EF"
    "9B25E8B1C42D21FA3A47D2FB55E2A2"
)

EXPECTED_PACKAGE_HASH = (
    "156CF2414B00696A1682A2E7540429093"
    "63E870C33119277560F9E4F34629B28"
)


# ============================================================
# 2. OUTSTANDING COLUMN REGISTER
# ============================================================

OUTSTANDING = {
    "production_attainment": [
        "Status"
    ],

    "labor_entry": [
        "ApprovedByEmployeeID",
        "ApprovedDate",
        "HourlyRateMinor",
        "OperationLinkApproved",
        "RecordedLaborCostMinor",
        "WorkOrderAssignment"
    ],

    "labor_order": [
        "IncompleteHourEntries",
        "LaborEntries",
        "OvertimeSharePct",
        "RecordedLaborCostMinor",
        "TotalHours"
    ],

    "operation": [
        "ActualEndDate",
        "ActualStartDate",
        "ItemID",
        "OperationSequence",
        "PlannedEndDate",
        "PlannedLoadHours",
        "PlannedQuantity",
        "PlannedStartDate",
        "RoutingOperationID",
        "Status"
    ],

    "operation_schedule": [
        "OperationWorkCenterID",
        "WorkOrderID"
    ],

    "material_issue_line": [
        "ActualConsumptionApproved",
        "BOMComponentItemID",
        "BOMID",
        "ComponentMatchesBOM",
        "IssueDate",
        "IssueStatus",
        "LineNumber",
        "RecordedStandardCostMinor"
    ],

    "material_component": [
        "ComponentMatchesBOM",
        "MaterialConsumptionEfficiencyApproved",
        "MaterialIssueLines",
        "RecordedQuantityIssued",
        "RecordedStandardCostMinor"
    ],

    "monthly_performance": [
        "AverageProductionCycleDays",
        "CompletionLines",
        "DirectLaborCostMinor",
        "FixedOverheadCostMinor",
        "MaterialCostMinor",
        "OnTimeCompletedOrders",
        "OnTimeCompletionPct",
        "Period",
        "ProductionCycleDaysTotal",
        "ProductionCycleEligibleOrders",
        "RecordedCompletedOrders",
        "ReleasedWorkOrders",
        "ScheduleEligibleOrders",
        "TotalCostMinor",
        "VariableOverheadCostMinor"
    ]
}

KEYS = {
    "production_attainment": ["WorkOrderID"],
    "labor_entry": ["LaborTimeEntryID"],
    "labor_order": ["WorkOrderID"],
    "operation": ["WorkOrderOperationID"],
    "operation_schedule": ["WorkOrderOperationScheduleID"],
    "material_issue_line": ["MaterialIssueLineID"],

    "material_component": [
        "WorkOrderID",
        "ItemID",
        "BOMLineID"
    ],

    "monthly_performance": [
        "CalendarYear",
        "CalendarMonth"
    ]
}


# ============================================================
# 3. GENERAL UTILITIES
# ============================================================

def log(message):
    print(message, flush=True)


def quote(value):
    return '"' + value.replace('"', '""') + '"'


def sha256(path):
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


def read_csv(path):
    with path.open(
        encoding="utf-8-sig",
        newline=""
    ) as handle:

        return list(csv.DictReader(handle))


def decimal_value(value):
    if value is None:
        return None

    return Decimal(str(value))


def minor(value):
    if value is None:
        return None

    return int(
        (
            decimal_value(value) * 100
        ).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def sql_sum(values):
    populated = [
        value
        for value in values
        if value is not None
    ]

    return sum(populated) if populated else None


def ratio(numerator, denominator):
    if numerator is None:
        return None

    if denominator is None or denominator <= 0:
        return None

    return (
        Decimal(str(numerator))
        * 100
        / Decimal(str(denominator))
    )


def parse_date(value):
    if value is None:
        return None

    try:
        return date.fromisoformat(
            str(value)[:10]
        )
    except ValueError:
        return None


def period(value):
    parsed = parse_date(value)

    return (
        parsed.strftime("%Y-%m")
        if parsed is not None
        else None
    )


def days_between(end, start):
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

    if isinstance(expected, (Decimal, float)):

        try:
            return math.isclose(
                float(expected),
                float(actual),
                rel_tol=1e-10,
                abs_tol=1e-7
            )
        except (ValueError, TypeError):
            return False

    return expected == actual


def control(name, expected, actual, passed=None):
    if passed is None:
        passed = expected == actual

    CONTROLS.append({
        "Run_ID": RUN_ID,
        "Control": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL"
    })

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
            f"{name}: expected {expected}; "
            f"actual {actual}"
        )


def open_read_only(path):
    connection = sqlite3.connect(
        path.as_uri() + "?mode=ro",
        uri=True
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA query_only = ON")

    return connection


def rows(connection, table):
    return [
        dict(row)
        for row in connection.execute(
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

        key = tuple(
            record[column]
            for column in keys
        )

        result[key].append(record)

    return result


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


# ============================================================
# 4. CERTIFICATE AND EVIDENCE VERIFICATION
# ============================================================

def verify_evidence(path, expected_hash):
    path = Path(path)

    require(
        "Evidence exists: " + str(path),
        True,
        path.is_file()
    )

    actual_hash = sha256(path)

    require(
        "Evidence hash: " + str(path),
        str(expected_hash).upper(),
        actual_hash
    )

    EVIDENCE_HASHES[str(path)] = actual_hash

    EVIDENCE_RESULTS.append({
        "Run_ID": RUN_ID,
        "File": str(path),
        "SHA256": actual_hash,
        "Status": "PASS"
    })


def resolve_evidence(name, base):
    path = Path(name)

    candidates = [
        path,
        base / path,
        ROOT / path,
        VALIDATION / path
    ]

    for candidate in candidates:

        if candidate.is_file():
            return candidate

    raise FileNotFoundError(
        f"Cannot locate certified evidence: {name}"
    )


def verify_manifest(manifest, base):
    require(
        "Evidence manifest populated: " + str(base),
        True,
        isinstance(manifest, dict)
        and len(manifest) > 0
    )

    for filename, expected_hash in manifest.items():

        path = resolve_evidence(
            filename,
            base
        )

        verify_evidence(
            path,
            expected_hash
        )


def validate_prerequisites():
    log("\n[1/10] Verifying certification continuity")

    for name, path in DATABASES.items():

        require(
            name + " exists",
            True,
            path.is_file()
        )

        HASHES_BEFORE[name] = sha256(path)

    previous = read_json(
        PREVIOUS_CERTIFICATE
    )

    implementation = read_json(
        IMPLEMENTATION_CERTIFICATE
    )

    preflight = read_json(
        PREFLIGHT_CERTIFICATE
    )

    require(
        "Previous independent validation run",
        PREVIOUS_RUN,
        previous["Run_ID"]
    )

    require(
        "Implementation run",
        IMPLEMENTATION_RUN,
        implementation["Run_ID"]
    )

    require(
        "Previous implementation continuity",
        IMPLEMENTATION_RUN,
        previous["Previous_Implementation_Run_ID"]
    )

    require(
        "Preflight continuity",
        preflight["Run_ID"],
        implementation["Previous_Preflight_Run_ID"]
    )

    require(
        "Previous principal validation",
        True,
        previous["Principal_Validation_Passed"]
    )

    require(
        "Previous controls passed",
        520,
        previous["Validation_Controls_Passed"]
    )

    require(
        "Previous failed controls",
        0,
        previous["Validation_Controls_Failed"]
    )

    require(
        "Previous benchmarks passed",
        38,
        previous["Benchmarks_Passed"]
    )

    require(
        "Previous independent columns",
        221,
        previous["Independently_Checked_Columns"]
    )

    require(
        "Previous databases unchanged",
        True,
        previous["All_Operational_Databases_Unchanged"]
    )

    require(
        "Previous database preservation continuity",
        previous["Database_SHA256_After"],
        HASHES_BEFORE
    )

    require(
        "Manufacturing database SHA256",
        EXPECTED_DATABASE_HASH,
        HASHES_BEFORE["Manufacturing Development"]
    )

    require(
        "Implementation validation passed",
        True,
        implementation["Technical_Validation_Passed"]
    )

    require(
        "Preflight validation passed",
        True,
        preflight["Technical_Validation_Passed"]
    )

    verify_evidence(
        SQL_PACKAGE,
        EXPECTED_PACKAGE_HASH
    )

    verify_manifest(
        previous["Validation_Report_SHA256"],
        PREVIOUS_ARCHIVE
    )

    verify_manifest(
        implementation["Validation_Report_SHA256"],
        VALIDATION
    )

    verify_manifest(
        implementation["Input_Evidence_SHA256"],
        ROOT
    )

    verify_manifest(
        preflight["Validation_Report_SHA256"],
        VALIDATION
    )

    verify_manifest(
        preflight["Input_Evidence_SHA256"],
        ROOT
    )

    for path in (
        PREVIOUS_CERTIFICATE,
        IMPLEMENTATION_CERTIFICATE,
        PREFLIGHT_CERTIFICATE
    ):
        EVIDENCE_HASHES[str(path)] = sha256(path)

    coverage = read_csv(
        PREVIOUS_COVERAGE
    )

    actual_outstanding = {}

    for record in coverage:

        missing = record["Unchecked_Columns"]

        if missing:

            name = record["View"].removeprefix(
                "vw_mfg_"
            )

            actual_outstanding[name] = sorted(
                missing.split("|")
            )

    expected_outstanding = {
        name: sorted(columns)
        for name, columns in OUTSTANDING.items()
    }

    require(
        "Outstanding column register",
        expected_outstanding,
        actual_outstanding
    )

    require(
        "Outstanding column count",
        52,
        sum(
            len(columns)
            for columns in OUTSTANDING.values()
        )
    )

    return previous


# ============================================================
# 5. INDEPENDENT COLUMN COMPARISON
# ============================================================

def compare(connection, name, expected_records):

    view = "vw_mfg_" + name

    keys = KEYS[name]
    columns = OUTSTANDING[name]

    selection = ", ".join(
        quote(column)
        for column in keys + columns
    )

    actual_records = [
        dict(row)
        for row in connection.execute(
            f"SELECT {selection} FROM {quote(view)}"
        )
    ]

    expected_map = {
        tuple(record[key] for key in keys): record
        for record in expected_records
    }

    actual_map = {
        tuple(record[key] for key in keys): record
        for record in actual_records
    }

    require(
        view + " expected unique keys",
        len(expected_records),
        len(expected_map)
    )

    require(
        view + " actual unique keys",
        len(actual_records),
        len(actual_map)
    )

    require(
        view + " key coverage",
        True,
        set(expected_map) == set(actual_map)
    )

    for column in columns:

        differences = 0

        for key, expected in expected_map.items():

            expected_value = expected[column]
            actual_value = actual_map[key][column]

            if not equal(
                expected_value,
                actual_value
            ):

                differences += 1

                if differences <= 10:

                    EXCEPTIONS.append({
                        "Run_ID": RUN_ID,
                        "Severity": "CRITICAL",
                        "Control": view + "." + column,
                        "Key": str(key),
                        "Expected": expected_value,
                        "Actual": actual_value
                    })

        passed = control(
            view + "." + column,
            0,
            differences
        )

        if passed:

            VALIDATED_COLUMNS.add(
                (name, column)
            )

        COLUMN_RESULTS.append({
            "Run_ID": RUN_ID,
            "View": view,
            "Column": column,
            "Rows_Compared": len(expected_map),
            "Differences": differences,
            "Status": "PASS" if passed else "FAIL"
        })

    log(
        f"  {view}: "
        f"{len(columns)} columns; "
        f"{len(expected_map):,} rows; "
        f"{len(columns) * len(expected_map):,} comparisons"
    )


# ============================================================
# 6. PRODUCTION AND LABOR
# ============================================================

def validate_production_and_labor(connection, source):

    log("\n[2/10] Completing production and labor validation")

    orders = indexed(
        source["WorkOrder"],
        "WorkOrderID"
    )

    compare(
        connection,
        "production_attainment",
        [
            {
                "WorkOrderID": order["WorkOrderID"],
                "Status": order["Status"]
            }
            for order in orders.values()
        ]
    )

    labor_entries = []

    for entry in source["LaborTimeEntry"]:

        regular = decimal_value(
            entry["RegularHours"]
        )

        overtime = decimal_value(
            entry["OvertimeHours"]
        )

        order_id = entry["WorkOrderID"]

        assigned = (
            order_id is not None
            and str(order_id).strip() != ""
        )

        labor_entries.append({
            "LaborTimeEntryID":
                entry["LaborTimeEntryID"],

            "WorkOrderID": order_id,

            "ApprovedByEmployeeID":
                entry["ApprovedByEmployeeID"],

            "ApprovedDate":
                entry["ApprovedDate"],

            "HourlyRateMinor":
                minor(entry["HourlyRateUsed"]),

            "OperationLinkApproved": 0,

            "RecordedLaborCostMinor":
                minor(entry["ExtendedLaborCost"]),

            "WorkOrderAssignment":
                "ASSIGNED"
                if assigned
                else "UNASSIGNED",

            "RegularHours": regular,
            "OvertimeHours": overtime,

            "TotalHours":
                regular + overtime
                if regular is not None
                and overtime is not None
                else None
        })

    compare(
        connection,
        "labor_entry",
        labor_entries
    )

    assigned_entries = [
        record
        for record in labor_entries
        if record["WorkOrderAssignment"] == "ASSIGNED"
        and record["WorkOrderID"] in orders
    ]

    labor_groups = group(
        assigned_entries,
        "WorkOrderID"
    )

    labor_orders = []

    for (order_id,), records in labor_groups.items():

        total = sql_sum(
            record["TotalHours"]
            for record in records
        )

        overtime = sql_sum(
            record["OvertimeHours"]
            for record in records
        )

        labor_orders.append({
            "WorkOrderID": order_id,

            "LaborEntries": len(records),

            "IncompleteHourEntries": sum(
                record["TotalHours"] is None
                for record in records
            ),

            "TotalHours": total,

            "OvertimeSharePct":
                ratio(overtime, total),

            "RecordedLaborCostMinor":
                sql_sum(
                    record["RecordedLaborCostMinor"]
                    for record in records
                )
        })

    compare(
        connection,
        "labor_order",
        labor_orders
    )

    return labor_entries, labor_orders


# ============================================================
# 7. OPERATION VALIDATION
# ============================================================

def validate_operations(connection, source):

    log("\n[3/10] Completing operation validation")

    orders = indexed(
        source["WorkOrder"],
        "WorkOrderID"
    )

    operations = indexed(
        source["WorkOrderOperation"],
        "WorkOrderOperationID"
    )

    expected_operations = []

    for operation in operations.values():

        order = orders.get(
            operation["WorkOrderID"],
            {}
        )

        expected_operations.append({
            "WorkOrderOperationID":
                operation["WorkOrderOperationID"],

            "ActualEndDate":
                operation["ActualEndDate"],

            "ActualStartDate":
                operation["ActualStartDate"],

            "ItemID":
                order.get("ItemID"),

            "OperationSequence":
                operation["OperationSequence"],

            "PlannedEndDate":
                operation["PlannedEndDate"],

            "PlannedLoadHours":
                decimal_value(
                    operation["PlannedLoadHours"]
                ),

            "PlannedQuantity":
                decimal_value(
                    operation["PlannedQuantity"]
                ),

            "PlannedStartDate":
                operation["PlannedStartDate"],

            "RoutingOperationID":
                operation["RoutingOperationID"],

            "Status":
                operation["Status"]
        })

    compare(
        connection,
        "operation",
        expected_operations
    )

    expected_schedule = []

    for record in source["WorkOrderOperationSchedule"]:

        operation = operations.get(
            record["WorkOrderOperationID"],
            {}
        )

        expected_schedule.append({
            "WorkOrderOperationScheduleID":
                record["WorkOrderOperationScheduleID"],

            "OperationWorkCenterID":
                operation.get("WorkCenterID"),

            "WorkOrderID":
                operation.get("WorkOrderID")
        })

    compare(
        connection,
        "operation_schedule",
        expected_schedule
    )


# ============================================================
# 8. MATERIAL VALIDATION
# ============================================================

def validate_material(connection, source):

    log("\n[4/10] Completing material validation")

    headers = indexed(
        source["MaterialIssue"],
        "MaterialIssueID"
    )

    bom_lines = indexed(
        source["BillOfMaterialLine"],
        "BOMLineID"
    )

    material_lines = []

    for line in source["MaterialIssueLine"]:

        header = headers.get(
            line["MaterialIssueID"],
            {}
        )

        bom = bom_lines.get(
            line["BOMLineID"],
            {}
        )

        matches = (
            bom.get("BOMLineID") is not None
            and line["ItemID"] is not None
            and line["ItemID"] == bom.get(
                "ComponentItemID"
            )
        )

        material_lines.append({
            "MaterialIssueLineID":
                line["MaterialIssueLineID"],

            "WorkOrderID":
                header.get("WorkOrderID"),

            "ItemID":
                line["ItemID"],

            "BOMLineID":
                line["BOMLineID"],

            "ActualConsumptionApproved": 0,

            "BOMComponentItemID":
                bom.get("ComponentItemID"),

            "BOMID":
                bom.get("BOMID"),

            "ComponentMatchesBOM":
                int(matches),

            "IssueDate":
                header.get("IssueDate"),

            "IssueStatus":
                header.get("Status"),

            "LineNumber":
                line["LineNumber"],

            "QuantityIssued":
                decimal_value(
                    line["QuantityIssued"]
                ),

            "RecordedStandardCostMinor":
                minor(
                    line["ExtendedStandardCost"]
                )
        })

    compare(
        connection,
        "material_issue_line",
        material_lines
    )

    material_groups = group(
        material_lines,
        "WorkOrderID",
        "ItemID",
        "BOMLineID"
    )

    components = []

    for key, records in material_groups.items():

        components.append({
            "WorkOrderID": key[0],
            "ItemID": key[1],
            "BOMLineID": key[2],

            "ComponentMatchesBOM": min(
                record["ComponentMatchesBOM"]
                for record in records
            ),

            "MaterialConsumptionEfficiencyApproved": 0,

            "MaterialIssueLines":
                len(records),

            "RecordedQuantityIssued":
                sql_sum(
                    record["QuantityIssued"]
                    for record in records
                ),

            "RecordedStandardCostMinor":
                sql_sum(
                    record["RecordedStandardCostMinor"]
                    for record in records
                )
        })

    compare(
        connection,
        "material_component",
        components
    )

    return material_lines, components


# ============================================================
# 9. MONTHLY PERFORMANCE
# ============================================================

COST_FIELDS = {
    "MaterialCostMinor":
        "ExtendedStandardMaterialCost",

    "DirectLaborCostMinor":
        "ExtendedStandardDirectLaborCost",

    "VariableOverheadCostMinor":
        "ExtendedStandardVariableOverheadCost",

    "FixedOverheadCostMinor":
        "ExtendedStandardFixedOverheadCost",

    "TotalCostMinor":
        "ExtendedStandardTotalCost"
}


def validate_monthly(connection, source):

    log("\n[5/10] Independently reconstructing monthly performance")

    releases = defaultdict(list)
    completions = defaultdict(list)
    costs = defaultdict(list)

    for order in source["WorkOrder"]:

        release_period = period(
            order["ReleasedDate"]
        )

        completion_period = period(
            order["CompletedDate"]
        )

        if release_period is not None:

            releases[release_period].append(order)

        if completion_period is not None:

            cycle = days_between(
                order["CompletedDate"],
                order["ReleasedDate"]
            )

            delay = days_between(
                order["CompletedDate"],
                order["DueDate"]
            )

            valid_cycle = (
                cycle is not None
                and cycle >= 0
            )

            eligible = (
                valid_cycle
                and delay is not None
            )

            completions[completion_period].append({
                "ScheduleEligible": int(eligible),

                "OnTimeCompletion":
                    int(delay <= 0)
                    if eligible
                    else None,

                "ProductionCycleDays":
                    Decimal(cycle)
                    if valid_cycle
                    else None
            })

    headers = indexed(
        source["ProductionCompletion"],
        "ProductionCompletionID"
    )

    for line in source["ProductionCompletionLine"]:

        header = headers.get(
            line["ProductionCompletionID"],
            {}
        )

        completion_period = period(
            header.get("CompletionDate")
        )

        if completion_period is None:
            continue

        costs[completion_period].append({
            output: minor(line[raw])
            for output, raw in COST_FIELDS.items()
        })

    periods = (
        set(releases)
        | set(completions)
        | set(costs)
    )

    monthly = []

    for month in sorted(periods):

        release_records = releases.get(month, [])
        completion_records = completions.get(month, [])
        cost_records = costs.get(month, [])

        eligible = sum(
            record["ScheduleEligible"]
            for record in completion_records
        )

        ontime = sql_sum(
            record["OnTimeCompletion"]
            for record in completion_records
        )

        cycle_total = sql_sum(
            record["ProductionCycleDays"]
            for record in completion_records
        )

        cycle_count = sum(
            record["ProductionCycleDays"] is not None
            for record in completion_records
        )

        record = {
            "CalendarYear": int(month[:4]),
            "CalendarMonth": int(month[5:7]),
            "Period": month,

            "ReleasedWorkOrders":
                len(release_records),

            "RecordedCompletedOrders":
                len(completion_records),

            "ScheduleEligibleOrders":
                eligible,

            "OnTimeCompletedOrders":
                ontime or 0,

            "OnTimeCompletionPct":
                ratio(ontime, eligible),

            "ProductionCycleDaysTotal":
                cycle_total,

            "ProductionCycleEligibleOrders":
                cycle_count,

            "AverageProductionCycleDays":
                cycle_total / cycle_count
                if cycle_count > 0
                else None,

            "CompletionLines":
                len(cost_records)
        }

        for column in COST_FIELDS:

            record[column] = sql_sum(
                cost[column]
                for cost in cost_records
            )

        monthly.append(record)

    require(
        "Monthly analytical periods",
        36,
        len(monthly)
    )

    compare(
        connection,
        "monthly_performance",
        monthly
    )

    return monthly


# ============================================================
# 10. MONETARY PRECISION VALIDATION
# ============================================================

MONETARY_FIELDS = [
    (
        "LaborTimeEntry",
        "HourlyRateUsed",
        "labor_entry",
        "HourlyRateMinor",
        "LaborTimeEntryID"
    ),
    (
        "LaborTimeEntry",
        "ExtendedLaborCost",
        "labor_entry",
        "RecordedLaborCostMinor",
        "LaborTimeEntryID"
    ),
    (
        "MaterialIssueLine",
        "ExtendedStandardCost",
        "material_issue_line",
        "RecordedStandardCostMinor",
        "MaterialIssueLineID"
    ),
    (
        "ProductionCompletionLine",
        "ExtendedStandardMaterialCost",
        "completion_line",
        "MaterialCostMinor",
        "ProductionCompletionLineID"
    ),
    (
        "ProductionCompletionLine",
        "ExtendedStandardDirectLaborCost",
        "completion_line",
        "DirectLaborCostMinor",
        "ProductionCompletionLineID"
    ),
    (
        "ProductionCompletionLine",
        "ExtendedStandardVariableOverheadCost",
        "completion_line",
        "VariableOverheadCostMinor",
        "ProductionCompletionLineID"
    ),
    (
        "ProductionCompletionLine",
        "ExtendedStandardFixedOverheadCost",
        "completion_line",
        "FixedOverheadCostMinor",
        "ProductionCompletionLineID"
    ),
    (
        "ProductionCompletionLine",
        "ExtendedStandardTotalCost",
        "completion_line",
        "TotalCostMinor",
        "ProductionCompletionLineID"
    ),
    (
        "WorkOrderClose",
        "MaterialVarianceAmount",
        "work_order_close",
        "MaterialVarianceMinor",
        "WorkOrderCloseID"
    ),
    (
        "WorkOrderClose",
        "DirectLaborVarianceAmount",
        "work_order_close",
        "DirectLaborVarianceMinor",
        "WorkOrderCloseID"
    ),
    (
        "WorkOrderClose",
        "OverheadVarianceAmount",
        "work_order_close",
        "OverheadVarianceMinor",
        "WorkOrderCloseID"
    ),
    (
        "WorkOrderClose",
        "ConversionVarianceAmount",
        "work_order_close",
        "ConversionVarianceMinor",
        "WorkOrderCloseID"
    ),
    (
        "WorkOrderClose",
        "TotalVarianceAmount",
        "work_order_close",
        "TotalVarianceMinor",
        "WorkOrderCloseID"
    ),
    (
        "ProductionCompletionLine",
        "ExtendedStandardConversionCost",
        "completion_line",
        "ConversionCostMinor",
        "ProductionCompletionLineID"
    )
]


def validate_monetary(connection, source):

    log("\n[6/10] Validating monetary precision")

    historical_values = 0
    supplemental_values = 0

    for table, raw, view, output, key in MONETARY_FIELDS:

        actual = dict(
            connection.execute(
                f"SELECT {quote(key)}, {quote(output)} "
                f"FROM {quote('vw_mfg_' + view)}"
            ).fetchall()
        )

        expected = {
            record[key]: minor(record[raw])
            for record in source[table]
        }

        require(
            table + "." + raw + " key coverage",
            True,
            set(expected) == set(actual)
        )

        populated = sum(
            value is not None
            for value in expected.values()
        )

        differences = sum(
            not equal(value, actual[key_value])
            for key_value, value in expected.items()
        )

        supplemental = (
            raw == "ExtendedStandardConversionCost"
        )

        if supplemental:
            supplemental_values += populated
        else:
            historical_values += populated

        control(
            table + "." + raw + " precision differences",
            0,
            differences
        )

        MONETARY_RESULTS.append({
            "Run_ID": RUN_ID,
            "Source_Table": table,
            "Source_Column": raw,
            "View": "vw_mfg_" + view,
            "Output_Column": output,
            "Populated_Values": populated,
            "Null_Values": len(expected) - populated,
            "Expected_Minor_Total":
                sql_sum(expected.values()),
            "Actual_Minor_Total":
                sql_sum(actual.values()),
            "Differences": differences,
            "Supplemental_Field": supplemental,
            "Currency_Confirmed": False,
            "Status":
                "PASS"
                if differences == 0
                else "FAIL"
        })

    require(
        "Historical monetary values",
        359594,
        historical_values
    )

    require(
        "Supplemental conversion cost values",
        17352,
        supplemental_values
    )

    log(
        f"  Historical monetary values: "
        f"{historical_values:,}"
    )

    log(
        f"  Supplemental monetary values: "
        f"{supplemental_values:,}"
    )


# ============================================================
# 11. AGGREGATION RECONCILIATION
# ============================================================

def aggregate_control(name, expected, actual):

    passed = equal(expected, actual)

    control(
        "Aggregation: " + name,
        expected,
        actual,
        passed
    )

    AGGREGATION_RESULTS.append({
        "Run_ID": RUN_ID,
        "Aggregation": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL"
    })


def validate_aggregation(
    connection,
    source,
    labor_entries,
    labor_orders,
    material_lines,
    components,
    monthly
):

    log("\n[7/10] Validating aggregation reconciliation")

    orders = indexed(
        source["WorkOrder"],
        "WorkOrderID"
    )

    assigned = [
        record
        for record in labor_entries
        if record["WorkOrderAssignment"] == "ASSIGNED"
        and record["WorkOrderID"] in orders
    ]

    aggregate_control(
        "Assigned labor entry count",
        len(assigned),
        sum(
            record["LaborEntries"]
            for record in labor_orders
        )
    )

    aggregate_control(
        "Assigned labor recorded cost",
        sql_sum(
            record["RecordedLaborCostMinor"]
            for record in assigned
        ),
        sql_sum(
            record["RecordedLaborCostMinor"]
            for record in labor_orders
        )
    )

    aggregate_control(
        "Assigned labor total hours",
        sql_sum(
            record["TotalHours"]
            for record in assigned
        ),
        sql_sum(
            record["TotalHours"]
            for record in labor_orders
        )
    )

    aggregate_control(
        "Material issue line count",
        len(material_lines),
        sum(
            record["MaterialIssueLines"]
            for record in components
        )
    )

    aggregate_control(
        "Material issue cost",
        sql_sum(
            record["RecordedStandardCostMinor"]
            for record in material_lines
        ),
        sql_sum(
            record["RecordedStandardCostMinor"]
            for record in components
        )
    )

    aggregate_control(
        "Monthly released work orders",
        sum(
            parse_date(record["ReleasedDate"]) is not None
            for record in source["WorkOrder"]
        ),
        sum(
            record["ReleasedWorkOrders"]
            for record in monthly
        )
    )

    aggregate_control(
        "Monthly completed work orders",
        sum(
            parse_date(record["CompletedDate"]) is not None
            for record in source["WorkOrder"]
        ),
        sum(
            record["RecordedCompletedOrders"]
            for record in monthly
        )
    )

    aggregate_control(
        "Monthly eligible orders",
        13082,
        sum(
            record["ScheduleEligibleOrders"]
            for record in monthly
        )
    )

    aggregate_control(
        "Monthly on-time orders",
        4614,
        sum(
            record["OnTimeCompletedOrders"]
            for record in monthly
        )
    )

    headers = indexed(
        source["ProductionCompletion"],
        "ProductionCompletionID"
    )

    dated_lines = [
        record
        for record in source["ProductionCompletionLine"]
        if parse_date(
            headers[
                record["ProductionCompletionID"]
            ]["CompletionDate"]
        ) is not None
    ]

    aggregate_control(
        "Monthly production completion lines",
        len(dated_lines),
        sum(
            record["CompletionLines"]
            for record in monthly
        )
    )

    for output, raw in COST_FIELDS.items():

        aggregate_control(
            "Monthly " + output,
            sql_sum(
                minor(record[raw])
                for record in dated_lines
            ),
            sql_sum(
                record[output]
                for record in monthly
            )
        )

    actual_standard_cost = connection.execute(
        """
        SELECT SUM(TotalCostMinor)
        FROM vw_mfg_standard_cost
        """
    ).fetchone()[0]

    aggregate_control(
        "Work order standard production cost",
        sql_sum(
            minor(
                record["ExtendedStandardTotalCost"]
            )
            for record in source["ProductionCompletionLine"]
        ),
        actual_standard_cost
    )


# ============================================================
# 12. VIEW DEPENDENCY VALIDATION
# ============================================================

DEPENDENCIES = {
    "work_center": [
        "WorkCenter"
    ],

    "bom_header": [
        "BillOfMaterial"
    ],

    "bom_component": [
        "BillOfMaterialLine",
        "vw_mfg_bom_header"
    ],

    "routing": [
        "Routing"
    ],

    "routing_operation": [
        "RoutingOperation",
        "vw_mfg_routing"
    ],

    "work_order": [
        "WorkOrder"
    ],

    "completion_header": [
        "ProductionCompletion"
    ],

    "completion_line": [
        "ProductionCompletionLine",
        "vw_mfg_completion_header"
    ],

    "production_attainment": [
        "vw_mfg_work_order",
        "vw_mfg_completion_line"
    ],

    "schedule_performance": [
        "vw_mfg_work_order"
    ],

    "labor_entry": [
        "LaborTimeEntry"
    ],

    "labor_order": [
        "vw_mfg_labor_entry",
        "vw_mfg_work_order"
    ],

    "operation": [
        "WorkOrderOperation",
        "vw_mfg_work_order"
    ],

    "operation_schedule": [
        "WorkOrderOperationSchedule",
        "vw_mfg_operation"
    ],

    "daily_capacity": [
        "WorkCenterCalendar",
        "vw_mfg_operation_schedule"
    ],

    "material_issue_header": [
        "MaterialIssue"
    ],

    "material_issue_line": [
        "MaterialIssueLine",
        "vw_mfg_material_issue_header",
        "vw_mfg_bom_component"
    ],

    "material_component": [
        "vw_mfg_material_issue_line"
    ],

    "work_order_close": [
        "WorkOrderClose"
    ],

    "standard_cost": [
        "vw_mfg_completion_line",
        "vw_mfg_work_order"
    ],

    "cost_variance": [
        "vw_mfg_work_order_close"
    ],

    "item_performance": [
        "vw_mfg_production_attainment",
        "vw_mfg_schedule_performance"
    ],

    "monthly_performance": [
        "vw_mfg_work_order",
        "vw_mfg_schedule_performance",
        "vw_mfg_completion_line"
    ],

    "work_center_performance": [
        "vw_mfg_work_center",
        "vw_mfg_daily_capacity",
        "vw_mfg_operation"
    ]
}


def validate_dependencies(connection):

    log("\n[8/10] Validating manufacturing dependencies")

    schema_objects = {
        row[0].lower(): row[0]

        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_schema
            WHERE type IN ('table', 'view')
            """
        )
    }

    definitions = dict(
        connection.execute(
            """
            SELECT name, sql
            FROM sqlite_schema
            WHERE type = 'view'
              AND name GLOB 'vw_mfg_*'
            """
        ).fetchall()
    )

    require(
        "Manufacturing dependency view inventory",
        24,
        len(definitions)
    )

    total = 0

    for suffix, expected in DEPENDENCIES.items():

        name = "vw_mfg_" + suffix
        definition = definitions[name]

        # The certified manufacturing SQL uses explicit
        # FROM and JOIN references, including inside CTEs.
        # CTE names are excluded because they are not
        # persistent database objects.

        cleaned = re.sub(
            r"/\*.*?\*/|--[^\n]*",
            " ",
            definition,
            flags=re.S
        )

        references = re.findall(
            r'\b(?:FROM|JOIN)\s+'
            r'(?:"([^"]+)"|'
            r'\[([^\]]+)\]|'
            r'`([^`]+)`|'
            r'([A-Za-z_][A-Za-z0-9_]*))',
            cleaned,
            flags=re.I
        )

        actual = set()

        for match in references:

            token = next(
                value
                for value in match
                if value
            )

            if token.lower() in schema_objects:

                actual.add(
                    schema_objects[token.lower()]
                )

        expected_set = set(expected)

        control(
            name + " dependency set",
            sorted(expected_set),
            sorted(actual)
        )

        for dependency in sorted(
            expected_set | actual
        ):

            passed = (
                dependency in expected_set
                and dependency in actual
            )

            DEPENDENCY_RESULTS.append({
                "Run_ID": RUN_ID,
                "View": name,
                "Dependency": dependency,
                "Expected":
                    dependency in expected_set,
                "Observed":
                    dependency in actual,
                "Status":
                    "PASS"
                    if passed
                    else "FAIL"
            })

        total += len(actual)

    require(
        "Manufacturing direct dependencies",
        40,
        total
    )


# ============================================================
# 13. HISTORICAL DIAGNOSTIC CERTIFICATE
# ============================================================

def validate_diagnostic():

    log("\n[9/10] Verifying historical diagnostic certificate")

    diagnostic_run = "20261211_191643_330097"

    diagnostic_archive = (
        DATABASE_DIR
        / "Backups"
        / "Manufacturing_SQL_Definition_Diagnostic_Runs"
        / diagnostic_run
    )

    diagnostic_path = (
        diagnostic_archive
        / "586_manufacturing_sql_diagnostic_certificate.json"
    )

    diagnostic = read_json(
        diagnostic_path
    )

    require(
        "Diagnostic run continuity",
        diagnostic_run,
        diagnostic["Run_ID"]
    )

    require(
        "Diagnostic completed",
        True,
        diagnostic["Diagnostic_Completed"]
    )

    require(
        "Diagnostic views assessed",
        24,
        diagnostic["Manufacturing_Views_Assessed"]
    )

    require(
        "Diagnostic formatting-only differences",
        24,
        diagnostic["Formatting_Only_Differences"]
    )

    require(
        "Diagnostic substantive SQL differences",
        0,
        diagnostic[
            "SQL_Token_Differences_Requiring_Review"
        ]
    )

    require(
        "Diagnostic matching view outputs",
        24,
        diagnostic["Matching_View_Outputs"]
    )

    require(
        "Diagnostic mismatching outputs",
        0,
        diagnostic["Mismatching_View_Outputs"]
    )

    require(
        "Diagnostic formatting explanation",
        True,
        diagnostic[
            "Formatting_Only_Explanation_Supported"
        ]
    )

    require(
        "Diagnostic input preservation",
        True,
        diagnostic["All_Input_Files_Preserved"]
    )

    require(
        "Diagnostic database writes",
        False,
        diagnostic["Database_Writes_Performed"]
    )

    require(
        "Diagnostic historical hash continuity",
        diagnostic["Input_SHA256_Before"],
        diagnostic["Input_SHA256_After"]
    )

    # Historical database hashes are not compared directly
    # with the current development database because the
    # successful implementation subsequently changed it.

    EVIDENCE_HASHES[str(diagnostic_path)] = sha256(
        diagnostic_path
    )

    for filename in (
        "581_manufacturing_sql_definition_comparison.csv",
        "582_manufacturing_sql_output_comparison.csv",
        "583_manufacturing_diagnostic_preservation.csv",
        "584_manufacturing_sql_definition_differences.txt",
        "585_manufacturing_sql_diagnostic_summary.txt"
    ):

        path = diagnostic_archive / filename

        require(
            "Diagnostic evidence exists: " + filename,
            True,
            path.is_file()
        )

        EVIDENCE_HASHES[str(path)] = sha256(path)


# ============================================================
# 14. FINAL COVERAGE AND PRESERVATION
# ============================================================

def validate_final_coverage(connection):

    expected = {
        (view, column)

        for view, columns in OUTSTANDING.items()
        for column in columns
    }

    require(
        "Supplementary independent column coverage",
        sorted(expected),
        sorted(VALIDATED_COLUMNS)
    )

    require(
        "Supplementary validated columns",
        52,
        len(VALIDATED_COLUMNS)
    )

    require(
        "Combined independent column coverage",
        273,
        221 + len(VALIDATED_COLUMNS)
    )

    require(
        "Supplementary column mismatches",
        0,
        sum(
            record["Differences"]
            for record in COLUMN_RESULTS
        )
    )

    require(
        "Database integrity",
        ["ok"],
        [
            row[0]
            for row in connection.execute(
                "PRAGMA integrity_check"
            )
        ]
    )

    require(
        "Foreign key violations",
        0,
        len(
            connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()
        )
    )


def validate_preservation():

    log("\n[10/10] Verifying database and evidence preservation")

    for name, path in DATABASES.items():

        if not path.is_file():

            control(
                "Database remains available: " + name,
                True,
                False
            )

            continue

        HASHES_AFTER[name] = sha256(path)

        control(
            "Database unchanged: " + name,
            HASHES_BEFORE.get(name),
            HASHES_AFTER[name]
        )

    for filename, expected_hash in EVIDENCE_HASHES.items():

        path = Path(filename)

        actual_hash = (
            sha256(path)
            if path.is_file()
            else None
        )

        control(
            "Evidence unchanged: " + filename,
            expected_hash,
            actual_hash
        )


# ============================================================
# 15. REPORT GENERATION
# ============================================================

def publish_reports(error):

    failed = sum(
        record["Status"] == "FAIL"
        for record in CONTROLS
    )

    unchanged = (
        len(HASHES_BEFORE) == 5
        and HASHES_BEFORE == HASHES_AFTER
    )

    complete_coverage = (
        len(VALIDATED_COLUMNS) == 52
        and len(COLUMN_RESULTS) == 52
    )

    passed = (
        error is None
        and failed == 0
        and unchanged
        and complete_coverage
        and len(MONETARY_RESULTS) == 14
        and len(DEPENDENCY_RESULTS) == 40
    )

    comparisons = sum(
        record["Rows_Compared"]
        for record in COLUMN_RESULTS
    )

    files = [
        write_csv(
            "599_manufacturing_completion_controls.csv",
            CONTROLS
        ),

        write_csv(
            "600_manufacturing_completion_column_validation.csv",
            COLUMN_RESULTS
        ),

        write_csv(
            "601_manufacturing_completion_monetary_validation.csv",
            MONETARY_RESULTS
        ),

        write_csv(
            "602_manufacturing_completion_aggregation_validation.csv",
            AGGREGATION_RESULTS
        ),

        write_csv(
            "603_manufacturing_completion_dependency_validation.csv",
            DEPENDENCY_RESULTS
        ),

        write_csv(
            "604_manufacturing_completion_evidence_validation.csv",
            EVIDENCE_RESULTS
        ),

        write_csv(
            "605_manufacturing_completion_exceptions.csv",
            EXCEPTIONS
        )
    ]

    certificate = {
        "Run_ID": RUN_ID,
        "Script": "33C2",
        "Script_Version": "1.0",

        "Previous_Independent_Validation_Run_ID":
            PREVIOUS_RUN,

        "Previous_Implementation_Run_ID":
            IMPLEMENTATION_RUN,

        "Technical_Validation_Passed":
            passed,

        "Previous_Controls_Passed": 520,
        "Previous_Benchmarks_Passed": 38,
        "Previous_Validated_Columns": 221,

        "Supplementary_Validated_Columns":
            len(VALIDATED_COLUMNS),

        "Combined_Validated_Columns":
            221 + len(VALIDATED_COLUMNS),

        "Supplementary_Cell_Comparisons":
            comparisons,

        "Full_Independent_Column_Coverage":
            complete_coverage,

        "Validation_Controls_Assessed":
            len(CONTROLS),

        "Validation_Controls_Passed":
            len(CONTROLS) - failed,

        "Validation_Controls_Failed":
            failed,

        "Manufacturing_Views": 24,
        "Manufacturing_View_Rows": 444252,
        "Manufacturing_View_Columns": 273,

        "Monetary_Fields_Assessed":
            len(MONETARY_RESULTS),

        "Monetary_Values_Assessed":
            sum(
                record["Populated_Values"]
                for record in MONETARY_RESULTS
            ),

        "Monetary_Differences":
            sum(
                record["Differences"]
                for record in MONETARY_RESULTS
            ),

        "Aggregation_Controls":
            len(AGGREGATION_RESULTS),

        "Dependencies_Assessed":
            len(DEPENDENCY_RESULTS),

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE_HASHES),

        "All_Operational_Databases_Unchanged":
            unchanged,

        "Database_SHA256_Before":
            HASHES_BEFORE,

        "Database_SHA256_After":
            HASHES_AFTER,

        "Manufacturing_Development_Database":
            str(DATABASE),

        "Manufacturing_Development_Database_SHA256":
            HASHES_AFTER.get(
                "Manufacturing Development"
            ),

        "Input_Evidence_SHA256":
            EVIDENCE_HASHES,

        "Source_Data_Modifications": 0,
        "New_Foreign_Keys_Created": 0,
        "Manufacturing_KPIs_Certified": 0,

        "Business_Approval_Completed": False,
        "Currency_Confirmed": False,
        "Financial_Integration_Approved": False,

        "Ready_For_Script_33D":
            passed,

        "Ready_For_Production_Promotion":
            passed,

        "Production_Database_Promoted": False,

        "Execution_Error":
            error,

        "Execution_Time_Seconds":
            round(perf_counter() - START, 2),

        "Run_Archive":
            str(ARCHIVE)
    }

    summary = "\n".join([
        "=" * 75,
        "MANUFACTURING INDEPENDENT VALIDATION COMPLETION",
        "=" * 75,

        f"Run ID: {RUN_ID}",

        f"Previous validation run: {PREVIOUS_RUN}",

        f"Controls assessed: {len(CONTROLS):,}",

        f"Controls passed: {len(CONTROLS) - failed:,}",

        f"Controls failed: {failed:,}",

        "Previous validated columns: 221",

        "Supplementary validated columns: "
        f"{len(VALIDATED_COLUMNS)}",

        "Combined validated columns: "
        f"{221 + len(VALIDATED_COLUMNS)}/273",

        f"Supplementary cell comparisons: {comparisons:,}",

        "Monetary fields assessed: "
        f"{len(MONETARY_RESULTS)}",

        "Monetary values assessed: "
        f"{certificate['Monetary_Values_Assessed']:,}",

        "Monetary differences: "
        f"{certificate['Monetary_Differences']}",

        "Aggregation controls: "
        f"{len(AGGREGATION_RESULTS)}",

        "Dependencies assessed: "
        f"{len(DEPENDENCY_RESULTS)}/40",

        "Historical evidence files verified: "
        f"{len(EVIDENCE_HASHES):,}",

        f"Full independent column coverage: {complete_coverage}",

        f"All databases unchanged: {unchanged}",

        f"Technical validation passed: {passed}",

        f"Ready for Script 33D: {passed}",

        "Production database promoted: False",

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
        / "606_manufacturing_completion_summary.txt"
    )

    summary_path.write_text(
        summary,
        encoding="utf-8"
    )

    files.append(summary_path)

    certificate["Validation_Report_SHA256"] = {
        path.name: sha256(path)
        for path in files
    }

    certificate["Evidence_Publication_Completed"] = False

    # Publish reports before publishing the certificate.

    for path in files:

        destination = (
            VALIDATION
            / f"{RUN_ID}_{path.name}"
        )

        with destination.open("xb") as handle:
            handle.write(path.read_bytes())

        if sha256(destination) != sha256(path):

            raise RuntimeError(
                "Report publication hash mismatch: "
                + str(destination)
            )

    certificate["Evidence_Publication_Completed"] = True

    certificate_path = (
        ARCHIVE
        / "607_manufacturing_completion_certificate.json"
    )

    certificate_path.write_text(
        json.dumps(
            certificate,
            indent=4,
            default=str
        ),
        encoding="utf-8"
    )

    destination = (
        VALIDATION
        / f"{RUN_ID}_{certificate_path.name}"
    )

    with destination.open("xb") as handle:
        handle.write(certificate_path.read_bytes())

    log("\n" + summary)

    log(
        "\nCertificate generated:\n"
        + str(destination)
    )

    return passed


# ============================================================
# 16. MAIN EXECUTION
# ============================================================

def main():

    log("=" * 75)
    log("ENTERPRISE BUSINESS HEALTH INTELLIGENCE")
    log("SCRIPT 33C2 - INDEPENDENT VALIDATION COMPLETION")
    log("=" * 75)

    log(f"Run ID: {RUN_ID}")
    log("Database access: READ ONLY")

    error = None

    try:

        validate_prerequisites()

        with closing(
            open_read_only(DATABASE)
        ) as connection:

            require(
                "Read-only query mode",
                1,
                connection.execute(
                    "PRAGMA query_only"
                ).fetchone()[0]
            )

            source_tables = [
                "WorkOrder",
                "LaborTimeEntry",
                "WorkOrderOperation",
                "WorkOrderOperationSchedule",
                "MaterialIssue",
                "MaterialIssueLine",
                "BillOfMaterialLine",
                "ProductionCompletion",
                "ProductionCompletionLine",
                "WorkOrderClose"
            ]

            log("\nLoading required source tables")

            source = {
                table: rows(connection, table)
                for table in source_tables
            }

            labor_entries, labor_orders = (
                validate_production_and_labor(
                    connection,
                    source
                )
            )

            validate_operations(
                connection,
                source
            )

            material_lines, components = (
                validate_material(
                    connection,
                    source
                )
            )

            monthly = validate_monthly(
                connection,
                source
            )

            validate_monetary(
                connection,
                source
            )

            validate_aggregation(
                connection,
                source,
                labor_entries,
                labor_orders,
                material_lines,
                components,
                monthly
            )

            validate_dependencies(
                connection
            )

            validate_diagnostic()

            validate_final_coverage(
                connection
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

        log(traceback.format_exc())

    validate_preservation()

    passed = publish_reports(error)

    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()