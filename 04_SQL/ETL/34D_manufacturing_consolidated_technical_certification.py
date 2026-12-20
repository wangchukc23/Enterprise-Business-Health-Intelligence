
# ===========================================================================
# ENTERPRISE BUSINESS HEALTH INTELLIGENCE
# SCRIPT 34D - MANUFACTURING CONSOLIDATED TECHNICAL CERTIFICATION
# ===========================================================================
# Version: 1.1
# Database access: READ ONLY
# Dependencies: Python standard library
#
# Version 1.1 corrections:
#   1. Correct composite analytical key parsing.
#   2. Independently validate production work order status.
#   3. Complete field-level aggregation coverage.
#   4. Retain historical evidence and database preservation controls.
#
# Certification exclusions:
#   - Currency confirmation
#   - Financial integration approval
#   - Business KPI approval
# ===========================================================================

import csv
import json
import hashlib
import sqlite3
import time
import traceback

from pathlib import Path
from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP, localcontext
from collections import defaultdict


# ===========================================================================
# 1. CONFIGURATION
# ===========================================================================

VERSION = "1.1"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL = ROOT / "04_SQL"
DB = SQL / "Database"
DEV = DB / "Development"
VAL = SQL / "Validation"

RUN = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ARCH = (
    DB
    / "Backups"
    / "Manufacturing_Consolidated_Certification_Runs"
    / RUN
)

RUN_33D = "20261211_212409_543372"
RUN_34A = "20261212_040117_822899"
RUN_34B_ORIGINAL = "20261212_041003_589281"
RUN_34B_CORRECTED = "20261212_043111_542756"
RUN_34C = "20261212_043240_410797"

PREVIOUS_34D_RUN = "20261212_044110_000349"

DATABASES = {
    "Production":
        DB / "enterprise_business_health.db",

    "Finance Development":
        DEV / "enterprise_business_health_dev.db",

    "Sales Development":
        DEV / "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DEV / "enterprise_business_health_procurement_dev.db",

    "Manufacturing Development":
        DEV / "enterprise_business_health_manufacturing_dev.db"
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
        "DAEE3DECD67A864EF13D3F6343680FD1EF9B25E8B1C42D21FA3A47D2FB55E2A2"
}

EXPECTED_34C_REPORTS = {
    "631_manufacturing_aggregation_reconciliation.csv":
        "3B1EFB3BB7AD9D512E66B18D9855EAAF7E602429D3A2EB43F2DE2AF415A0E5FB",

    "632_manufacturing_aggregation_exceptions.csv":
        "E8D79517FFF159250B4CCA609212A498C7B8C015E24B1F47CC259725D60B5A65",

    "633_manufacturing_aggregation_benchmarks.csv":
        "3EFFFFFE2B06DB9EBAA371E2BDB8EC274C5DAA6F4F127D750FE06A982A8EDAF8",

    "634_manufacturing_analytical_grain_validation.csv":
        "9F1BC6E6F1B5A44EC883F55236841086A52F8D634FBC0BEF4136C3AEF38EBDB6",

    "635_manufacturing_aggregation_standards.csv":
        "11DD5C6EDB90406FCEE6404EAF3885C641A5D12B949344538AC02982F52D43E7",

    "636_manufacturing_aggregation_controls.csv":
        "A813A8008964803FC524814E4378C4A9D21EFB8580F6F6402B50BEF7344A1F52"
}

CONTROLS = []
EVIDENCE = []
RECONCILIATION = []
EXCEPTIONS = []
COVERAGE = []
INVENTORY = []

MAX_EXCEPTION_DETAILS = 10000


# ===========================================================================
# 2. UTILITY FUNCTIONS
# ===========================================================================

def sha(path):

    with path.open("rb") as handle:

        return hashlib.file_digest(
            handle,
            "sha256"
        ).hexdigest().upper()


def q(name):

    return '"' + name.replace('"', '""') + '"'


def check(control, expected, actual):

    passed = expected == actual

    CONTROLS.append({
        "Control": control,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL"
    })

    return passed


def require(control, expected, actual):

    if not check(control, expected, actual):

        raise RuntimeError(
            f"{control}: expected {expected!r}; "
            f"actual {actual!r}"
        )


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


def write_csv(name, records):

    path = ARCH / name

    fields = list(dict.fromkeys(
        key
        for record in records
        for key in record
    )) or ["Status"]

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
        writer.writerows(records)

    return path


def hashes():

    return {
        name: sha(path)
        for name, path in DATABASES.items()
    }


def verify_sidecars():

    for name, path in DATABASES.items():

        for suffix in ("-wal", "-journal"):

            require(
                f"{name}: no active {suffix}",
                False,
                Path(str(path) + suffix).exists()
            )


def decimal_value(value):

    if value is None:

        return None

    result = Decimal(str(value))

    if not result.is_finite():

        raise ValueError(
            "Nonfinite numeric value"
        )

    return result


def hundredths(value):

    if value is None:

        return None

    return int(
        (decimal_value(value) * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def sql_sum(values):

    valid = [
        value
        for value in values
        if value is not None
    ]

    return sum(valid) if valid else None


def nullable_add(*values):

    if any(value is None for value in values):

        return None

    return sum(values)


def nullable_subtract(first, *others):

    if first is None or any(
        value is None for value in others
    ):

        return None

    return first - sum(others)


def ratio(numerator, denominator, scale=100):

    if (
        numerator is None
        or denominator is None
        or denominator <= 0
    ):

        return None

    return (
        decimal_value(numerator)
        * scale
        / decimal_value(denominator)
    )


def parse_date(value):

    if value is None:

        return None

    try:

        return date.fromisoformat(
            str(value)[:10]
        )

    except (ValueError, TypeError):

        return None


def date_difference(end, start):

    end = parse_date(end)
    start = parse_date(start)

    if end is None or start is None:

        return None

    return (end - start).days


def equivalent(expected, actual, exact=False):

    if expected is None or actual is None:

        return expected is actual

    if exact:

        return (
            expected == actual
            and type(actual) is int
        )

    if isinstance(
        expected,
        (int, float, Decimal)
    ):

        if not isinstance(actual, (int, float)):

            return False

        a = decimal_value(expected)
        b = decimal_value(actual)

        return abs(a - b) <= max(
            Decimal("1e-8"),
            abs(a) * Decimal("1e-12")
        )

    return expected == actual


def records(connection, table):

    return [
        dict(row)
        for row in connection.execute(
            "SELECT * FROM " + q(table)
        )
    ]


def keyed(connection, table, keys):

    result = {}

    for row in records(connection, table):

        key = tuple(
            row[column]
            for column in keys
        )

        if key in result:

            raise RuntimeError(
                f"Duplicate analytical key: "
                f"{table} {key}"
            )

        result[key] = row

    return result


# ===========================================================================
# 3. HISTORICAL EVIDENCE VERIFICATION
# ===========================================================================

def verify_manifest(run_id, manifest):

    for filename, expected_hash in manifest.items():

        path = VAL / (run_id + "_" + filename)

        actual_hash = sha(path)

        require(
            f"{run_id}: {filename}",
            expected_hash,
            actual_hash
        )

        EVIDENCE.append({
            "Run_ID": run_id,
            "Filename": filename,
            "Expected_SHA256": expected_hash,
            "Actual_SHA256": actual_hash,
            "Status": "PASS"
        })


def validate_summary(summary, requirements, label):

    for field, expected in requirements.items():

        require(
            f"{label}: {field}",
            expected,
            summary[field]
        )


def verify_historical_evidence():

    # -----------------------------------------------------------------------
    # 3.1 Production promotion certificate
    # -----------------------------------------------------------------------

    promotion = read_json(
        VAL / (
            RUN_33D
            + "_618_manufacturing_promotion_certificate.json"
        )
    )

    validate_summary(
        promotion,
        {
            "Run_ID": RUN_33D,
            "Technical_Validation_Passed": True,
            "Validation_Controls_Assessed": 2544,
            "Validation_Controls_Failed": 0,
            "Production_Promoted": True,
            "Post_Promotion_Validation_Passed": True,
            "Ready_For_Script_34": True,
            "Source_Data_Modifications": 0,
            "Production_Database_SHA256":
                EXPECTED_HASHES["Production"]
        },
        "33D"
    )

    verify_manifest(
        RUN_33D,
        promotion["Validation_Report_SHA256"]
    )

    # -----------------------------------------------------------------------
    # 3.2 Manufacturing preflight
    # -----------------------------------------------------------------------

    preflight = read_json(
        VAL / (
            RUN_34A
            + "_625_manufacturing_preflight_summary.json"
        )
    )

    validate_summary(
        preflight,
        {
            "Run_ID": RUN_34A,
            "Previous_Promotion_Run_ID": RUN_33D,
            "Preflight_Validation_Passed": True,
            "Validation_Controls_Failed": 0,
            "Ready_For_Script_34B": True,
            "Database_SHA256_After": EXPECTED_HASHES
        },
        "34A"
    )

    verify_manifest(
        RUN_34A,
        preflight["Report_SHA256"]
    )

    # -----------------------------------------------------------------------
    # 3.3 Original and corrected numerical certification
    # -----------------------------------------------------------------------

    precision_summaries = []

    for run_id in (
        RUN_34B_ORIGINAL,
        RUN_34B_CORRECTED
    ):

        summary = read_json(
            VAL / (
                run_id
                + "_630_manufacturing_precision_summary.json"
            )
        )

        validate_summary(
            summary,
            {
                "Run_ID": run_id,
                "Previous_Preflight_Run_ID": RUN_34A,
                "Numeric_Columns_Assessed": 132,
                "Numeric_Cell_Positions": 2043591,
                "Monetary_Fields_Assessed": 14,
                "Monetary_Values_Assessed": 376946,
                "Monetary_Differences": 0,
                "Direct_Nonmonetary_Fields_Assessed": 15,
                "Controls_Assessed": 1247,
                "Controls_Failed": 0,
                "Monetary_Precision_Certified": True,
                "Ready_For_Script_34C": True,
                "Database_SHA256_After": EXPECTED_HASHES
            },
            run_id
        )

        verify_manifest(
            run_id,
            summary["Report_SHA256"]
        )

        precision_summaries.append(summary)

    require(
        "Original and corrected 34B evidence identical",
        precision_summaries[0]["Report_SHA256"],
        precision_summaries[1]["Report_SHA256"]
    )

    require(
        "Corrected precision script version",
        "1.1",
        precision_summaries[1]["Script_Version"]
    )

    # -----------------------------------------------------------------------
    # 3.4 Aggregation certification
    # -----------------------------------------------------------------------

    aggregation = read_json(
        VAL / (
            RUN_34C
            + "_637_manufacturing_aggregation_summary.json"
        )
    )

    validate_summary(
        aggregation,
        {
            "Run_ID": RUN_34C,

            "Previous_Precision_Run_ID":
                RUN_34B_ORIGINAL,

            "Previous_Preflight_Run_ID": RUN_34A,
            "Aggregation_Values_Assessed": 590914,
            "Aggregation_Differences": 0,
            "Monetary_Aggregation_Differences": 0,
            "Ratio_Differences": 0,
            "Duplicate_Analytical_Keys": 0,
            "Benchmarks_Passed": 23,
            "Controls_Assessed": 185,
            "Controls_Failed": 0,
            "Technical_Validation_Passed": True,
            "Tested_Aggregations_Passed": True,
            "Ready_For_Script_34D": True,
            "Database_SHA256_After": EXPECTED_HASHES,
            "Report_SHA256": EXPECTED_34C_REPORTS
        },
        "34C"
    )

    verify_manifest(
        RUN_34C,
        aggregation["Report_SHA256"]
    )

    print(
        f"  Historical report files verified: "
        f"{len(EVIDENCE):,}"
    )


# ===========================================================================
# 4. GENERIC FIELD-LEVEL RECONCILIATION
# ===========================================================================

def reconcile(
    connection,
    view,
    keys,
    expected,
    fields,
    exact_fields=()
):

    actual = keyed(
        connection,
        view,
        keys
    )

    require(
        view + ": expected group population",
        len(expected),
        len(actual)
    )

    require(
        view + ": complete key coverage",
        True,
        set(expected) == set(actual)
    )

    for field in fields:

        differences = 0
        comparisons = 0

        for key, expected_row in expected.items():

            e = expected_row[field]
            a = actual[key][field]

            comparisons += 1

            if not equivalent(
                e,
                a,
                exact=field in exact_fields
            ):

                differences += 1

                if len(EXCEPTIONS) < MAX_EXCEPTION_DETAILS:

                    EXCEPTIONS.append({
                        "View": view,
                        "Field": field,
                        "Key": repr(key),
                        "Expected": str(e),
                        "Actual": str(a)
                    })

        RECONCILIATION.append({
            "View": view,
            "Field": field,
            "Comparisons": comparisons,
            "Differences": differences,
            "Status":
                "PASS" if differences == 0 else "FAIL"
        })

        check(
            view + "." + field + ": differences",
            0,
            differences
        )

    print(
        f"  {view}: "
        f"{len(expected):,} groups; "
        f"{len(expected) * len(fields):,} comparisons",
        flush=True
    )


# ===========================================================================
# 5. INDEPENDENT WORK ORDER SCHEDULE VALIDATION
# ===========================================================================

def validate_schedule(connection):

    expected = {}

    for row in records(connection, "WorkOrder"):

        cycle = date_difference(
            row["CompletedDate"],
            row["ReleasedDate"]
        )

        delay = date_difference(
            row["CompletedDate"],
            row["DueDate"]
        )

        eligible = int(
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

        expected[(row["WorkOrderID"],)] = {

            "RawProductionCycleDays": cycle,

            "RawCompletionDelayDays": delay,

            "ProductionCycleDays":
                cycle
                if cycle is not None and cycle >= 0
                else None,

            "ScheduleEligible": eligible,

            "OnTimeCompletion":
                int(delay <= 0)
                if eligible else None,

            "ScheduleStatus": status
        }

    reconcile(
        connection,
        "vw_mfg_schedule_performance",
        ["WorkOrderID"],
        expected,
        [
            "RawProductionCycleDays",
            "RawCompletionDelayDays",
            "ProductionCycleDays",
            "ScheduleEligible",
            "OnTimeCompletion",
            "ScheduleStatus"
        ]
    )


# ===========================================================================
# 6. INDEPENDENT OPERATION SCHEDULE VALIDATION
# ===========================================================================

def validate_operations(connection):

    operations = records(
        connection,
        "WorkOrderOperation"
    )

    expected = {}

    operation_lookup = {
        row["WorkOrderOperationID"]: row
        for row in operations
    }

    for row in operations:

        actual_start = parse_date(
            row["ActualStartDate"]
        )

        actual_end = parse_date(
            row["ActualEndDate"]
        )

        planned_end = parse_date(
            row["PlannedEndDate"]
        )

        eligible = int(
            actual_start is not None
            and actual_end is not None
            and planned_end is not None
            and actual_end >= actual_start
        )

        expected[
            (row["WorkOrderOperationID"],)
        ] = {

            "ScheduleEligible": eligible,

            "OnTimeOperation":
                int(actual_end <= planned_end)
                if eligible else None
        }

    reconcile(
        connection,
        "vw_mfg_operation",
        ["WorkOrderOperationID"],
        expected,
        [
            "ScheduleEligible",
            "OnTimeOperation"
        ]
    )

    expected_schedule = {}

    for row in records(
        connection,
        "WorkOrderOperationSchedule"
    ):

        operation = operation_lookup.get(
            row["WorkOrderOperationID"]
        )

        consistent = int(
            operation is not None
            and row["WorkCenterID"] is not None
            and row["WorkCenterID"]
                == operation["WorkCenterID"]
        )

        expected_schedule[
            (row["WorkOrderOperationScheduleID"],)
        ] = {

            "WorkCenterConsistent": consistent
        }

    reconcile(
        connection,
        "vw_mfg_operation_schedule",
        ["WorkOrderOperationScheduleID"],
        expected_schedule,
        ["WorkCenterConsistent"]
    )


# ===========================================================================
# 7. INDEPENDENT DAILY CAPACITY RECONSTRUCTION
# ===========================================================================

def validate_daily_capacity(connection):

    calendar = defaultdict(list)
    schedule = defaultdict(list)

    operation_lookup = {
        row["WorkOrderOperationID"]: row
        for row in records(
            connection,
            "WorkOrderOperation"
        )
    }

    for row in records(
        connection,
        "WorkCenterCalendar"
    ):

        day = parse_date(
            row["CalendarDate"]
        )

        key = (
            row["WorkCenterID"],
            day.isoformat() if day else None
        )

        calendar[key].append(
            hundredths(row["AvailableHours"])
        )

    for row in records(
        connection,
        "WorkOrderOperationSchedule"
    ):

        day = parse_date(
            row["ScheduleDate"]
        )

        key = (
            row["WorkCenterID"],
            day.isoformat() if day else None
        )

        operation = operation_lookup.get(
            row["WorkOrderOperationID"]
        )

        consistent = int(
            operation is not None
            and row["WorkCenterID"] is not None
            and row["WorkCenterID"]
                == operation["WorkCenterID"]
        )

        schedule[key].append((
            hundredths(row["ScheduledHours"]),
            consistent
        ))

    expected = {}

    for key in set(calendar) | set(schedule):

        if any(value is None for value in key):

            raise RuntimeError(
                f"Null daily capacity key: {key}"
            )

        calendar_rows = calendar.get(key, [])
        schedule_rows = schedule.get(key, [])

        available = sql_sum(calendar_rows)

        scheduled = sql_sum([
            value
            for value, consistent in schedule_rows
        ])

        scheduled = (
            scheduled
            if scheduled is not None
            else 0
        )

        consistent = min(
            (
                flag
                for value, flag in schedule_rows
            ),
            default=1
        )

        eligible = int(
            len(calendar_rows) == 1
            and available is not None
            and available >= 0
            and scheduled >= 0
            and consistent == 1
        )

        overloaded = int(
            eligible == 1
            and scheduled > available
        )

        expected[key] = {

            "CalendarRecords":
                len(calendar_rows),

            "ScheduleRecords":
                len(schedule_rows),

            "AvailableHours":
                Decimal(available) / 100
                if available is not None
                else None,

            "ScheduledHours":
                Decimal(scheduled) / 100,

            "WorkCenterConsistent":
                consistent,

            "CapacityEligible":
                eligible,

            "ScheduledLoadPct":
                ratio(scheduled, available)
                if eligible else None,

            "Overloaded":
                overloaded,

            "OverloadHours":
                Decimal(
                    max(scheduled - available, 0)
                ) / 100
                if eligible else None
        }

    require(
        "Daily capacity population",
        5900,
        len(expected)
    )

    reconcile(
        connection,
        "vw_mfg_daily_capacity",
        ["WorkCenterID", "CalendarDate"],
        expected,
        [
            "CalendarRecords",
            "ScheduleRecords",
            "AvailableHours",
            "ScheduledHours",
            "WorkCenterConsistent",
            "CapacityEligible",
            "ScheduledLoadPct",
            "Overloaded",
            "OverloadHours"
        ]
    )


# ===========================================================================
# 8. INDEPENDENT COST VARIANCE VALIDATION
# ===========================================================================

def validate_cost_variance(connection):

    expected = {}

    for row in records(
        connection,
        "WorkOrderClose"
    ):

        material = hundredths(
            row["MaterialVarianceAmount"]
        )

        labor = hundredths(
            row["DirectLaborVarianceAmount"]
        )

        overhead = hundredths(
            row["OverheadVarianceAmount"]
        )

        conversion = hundredths(
            row["ConversionVarianceAmount"]
        )

        total = hundredths(
            row["TotalVarianceAmount"]
        )

        expected[
            (row["WorkOrderCloseID"],)
        ] = {

            "MaterialVarianceMinor":
                material,

            "DirectLaborVarianceMinor":
                labor,

            "OverheadVarianceMinor":
                overhead,

            "ConversionVarianceMinor":
                conversion,

            "TotalVarianceMinor":
                total,

            "CalculatedConversionVarianceMinor":
                nullable_add(labor, overhead),

            "CalculatedTotalVarianceMinor":
                nullable_add(material, conversion),

            "ConversionEquationDifferenceMinor":
                nullable_subtract(
                    conversion,
                    labor,
                    overhead
                ),

            "TotalEquationDifferenceMinor":
                nullable_subtract(
                    total,
                    material,
                    conversion
                ),

            "VarianceSignApproved": 0
        }

    fields = [
        "MaterialVarianceMinor",
        "DirectLaborVarianceMinor",
        "OverheadVarianceMinor",
        "ConversionVarianceMinor",
        "TotalVarianceMinor",
        "CalculatedConversionVarianceMinor",
        "CalculatedTotalVarianceMinor",
        "ConversionEquationDifferenceMinor",
        "TotalEquationDifferenceMinor",
        "VarianceSignApproved"
    ]

    reconcile(
        connection,
        "vw_mfg_cost_variance",
        ["WorkOrderCloseID"],
        expected,
        fields,
        exact_fields=fields
    )


# ===========================================================================
# 9. MONTHLY DERIVED INDICATORS
# ===========================================================================

def validate_monthly_indicators(connection):

    expected = {}

    for row in records(
        connection,
        "vw_mfg_monthly_performance"
    ):

        period = row["Period"]

        expected[(period,)] = {

            "CalendarYear":
                int(period[:4]),

            "CalendarMonth":
                int(period[5:7]),

            "OnTimeCompletionPct":
                ratio(
                    row["OnTimeCompletedOrders"],
                    row["ScheduleEligibleOrders"]
                ),

            "AverageProductionCycleDays":
                ratio(
                    row["ProductionCycleDaysTotal"],
                    row["ProductionCycleEligibleOrders"],
                    scale=1
                )
        }

    reconcile(
        connection,
        "vw_mfg_monthly_performance",
        ["Period"],
        expected,
        [
            "CalendarYear",
            "CalendarMonth",
            "OnTimeCompletionPct",
            "AverageProductionCycleDays"
        ]
    )


# ===========================================================================
# 10. WORK CENTER DERIVED INDICATORS
# ===========================================================================

def validate_work_center_indicators(connection):

    expected = {}

    centers = keyed(
        connection,
        "WorkCenter",
        ["WorkCenterID"]
    )

    for row in records(
        connection,
        "vw_mfg_work_center_performance"
    ):

        key = (row["WorkCenterID"],)

        center = centers[key]

        expected[key] = {

            "WorkCenterCode":
                center["WorkCenterCode"],

            "WorkCenterName":
                center["WorkCenterName"],

            "OnTimeOperationPct":
                ratio(
                    row["OnTimeOperations"],
                    row["ScheduleEligibleOperations"]
                ),

            "ActualUtilisationApproved": 0
        }

    reconcile(
        connection,
        "vw_mfg_work_center_performance",
        ["WorkCenterID"],
        expected,
        [
            "WorkCenterCode",
            "WorkCenterName",
            "OnTimeOperationPct",
            "ActualUtilisationApproved"
        ]
    )


# ===========================================================================
# 10A. INDEPENDENT PRODUCTION STATUS VALIDATION
# ===========================================================================
# Added in Version 1.1.
#
# The Status field in vw_mfg_production_attainment is inherited
# from the original WorkOrder source table.
#
# This validation independently reconciles all 13,668 values.
# ===========================================================================

def validate_production_status(connection):

    expected = {}

    for row in records(
        connection,
        "WorkOrder"
    ):

        key = (row["WorkOrderID"],)

        if key in expected:

            raise RuntimeError(
                f"Duplicate source work order: {key}"
            )

        expected[key] = {
            "Status": row["Status"]
        }

    require(
        "Production status source population",
        13668,
        len(expected)
    )

    reconcile(
        connection,
        "vw_mfg_production_attainment",
        ["WorkOrderID"],
        expected,
        ["Status"]
    )


# ===========================================================================
# 11. CONSOLIDATED FIELD-LEVEL COVERAGE MATRIX
# ===========================================================================

AGGREGATION_VIEWS = {

    "Production attainment":
        "vw_mfg_production_attainment",

    "Labor by work order":
        "vw_mfg_labor_order",

    "Material component aggregation":
        "vw_mfg_material_component",

    "Standard cost by work order":
        "vw_mfg_standard_cost",

    "Item performance":
        "vw_mfg_item_performance",

    "Monthly performance":
        "vw_mfg_monthly_performance",

    "Work center performance":
        "vw_mfg_work_center_performance"
}


def validate_coverage(connection):

    # -----------------------------------------------------------------------
    # 11.1 Previously certified aggregation fields
    # -----------------------------------------------------------------------

    historical = read_csv(
        VAL / (
            RUN_34C
            + "_631_manufacturing_aggregation_reconciliation.csv"
        )
    )

    historical_fields = {}

    for row in historical:

        require(
            "Historical field status: "
            + row["Aggregation"]
            + "."
            + row["Field"],
            "PASS",
            row["Status"]
        )

        require(
            "Historical field differences",
            0,
            int(row["Differences"])
        )

        key = (
            AGGREGATION_VIEWS[row["Aggregation"]],
            row["Field"]
        )

        historical_fields[key] = int(
            row["Comparisons"]
        )

    require(
        "Historical aggregation comparisons",
        590914,
        sum(historical_fields.values())
    )

    # -----------------------------------------------------------------------
    # 11.2 Supplementary reconciliation evidence
    # -----------------------------------------------------------------------

    supplementary_fields = {

        (row["View"], row["Field"]): row

        for row in RECONCILIATION
    }

    # -----------------------------------------------------------------------
    # 11.3 Previously certified analytical keys
    # -----------------------------------------------------------------------

    grain_report = read_csv(
        VAL / (
            RUN_34C
            + "_634_manufacturing_analytical_grain_validation.csv"
        )
    )

    grain_keys = {}

    for row in grain_report:

        require(
            row["View"] + ": historical grain status",
            "PASS",
            row["Status"]
        )

        # VERSION 1.1 CORRECTION:
        #
        # Composite analytical keys are separated by pipes.
        # Both pipe-separated and comma-separated keys are
        # supported without weakening validation.

        grain_keys[row["View"]] = [

            value.strip()

            for value in row["Analytical_Key"]
                .replace("|", ",")
                .split(",")

            if value.strip()
        ]

    # -----------------------------------------------------------------------
    # 11.4 Defined aggregation certification scope
    # -----------------------------------------------------------------------

    target_views = set(
        AGGREGATION_VIEWS.values()
    ) | {
        "vw_mfg_daily_capacity"
    }

    for view in sorted(target_views):

        columns = [

            row["name"]

            for row in connection.execute(
                "PRAGMA table_info(" + q(view) + ")"
            )
        ]

        for field in columns:

            key = (view, field)

            if key in supplementary_fields:

                evidence = supplementary_fields[key]

                method = "34D supplementary validation"

                status = evidence["Status"]

            elif key in historical_fields:

                method = "34C independent aggregation"

                status = "PASS"

            elif field in grain_keys.get(view, []):

                method = "34C analytical key validation"

                status = "PASS"

            else:

                method = "Outstanding field"

                status = "NOT_COVERED"

            COVERAGE.append({
                "View": view,
                "Field": field,
                "Evidence": method,
                "Status": status
            })

    # -----------------------------------------------------------------------
    # 11.5 Final coverage assessment
    # -----------------------------------------------------------------------

    outstanding = [

        row

        for row in COVERAGE

        if row["Status"] != "PASS"
    ]

    check(
        "Outstanding aggregation fields",
        0,
        len(outstanding)
    )

    print(
        f"  Aggregation fields documented: "
        f"{len(COVERAGE):,}"
    )

    print(
        f"  Outstanding fields: "
        f"{len(outstanding):,}"
    )

    for row in outstanding:

        print(
            "  Outstanding:",
            row["View"],
            row["Field"]
        )


# ===========================================================================
# 12. DATABASE STRUCTURE AND PRESERVATION
# ===========================================================================

def inspect_database(connection):

    require(
        "SQLite integrity",
        "ok",
        connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]
    )

    views = [

        row["name"]

        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
            ORDER BY name
            """
        )
    ]

    require(
        "Enterprise analytical views",
        72,
        len(views)
    )

    manufacturing = [

        name

        for name in views

        if name.startswith("vw_mfg_")
    ]

    require(
        "Manufacturing analytical views",
        24,
        len(manufacturing)
    )

    for view in manufacturing:

        row_count = connection.execute(
            "SELECT COUNT(*) FROM " + q(view)
        ).fetchone()[0]

        columns = len(
            connection.execute(
                "PRAGMA table_info(" + q(view) + ")"
            ).fetchall()
        )

        INVENTORY.append({
            "View": view,
            "Rows": row_count,
            "Columns": columns,
            "Cells": row_count * columns
        })

    require(
        "Manufacturing rows",
        444252,
        sum(row["Rows"] for row in INVENTORY)
    )

    require(
        "Manufacturing columns",
        273,
        sum(row["Columns"] for row in INVENTORY)
    )

    require(
        "Manufacturing cells",
        5401444,
        sum(row["Cells"] for row in INVENTORY)
    )


# ===========================================================================
# 13. REPORT GENERATION
# ===========================================================================

def generate_reports(before, after, error, start):

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    differences = sum(
        row["Differences"]
        for row in RECONCILIATION
    )

    comparisons = sum(
        row["Comparisons"]
        for row in RECONCILIATION
    )

    outstanding = sum(
        row["Status"] != "PASS"
        for row in COVERAGE
    )

    unchanged = (
        before == after == EXPECTED_HASHES
    )

    passed = (
        error is None
        and failed == 0
        and differences == 0
        and unchanged
        and len(EVIDENCE) == 30
        and len(INVENTORY) == 24
        and len(RECONCILIATION) == 37
        and comparisons == 432862
        and len(COVERAGE) == 94
        and outstanding == 0
    )

    # -----------------------------------------------------------------------
    # 13.1 Generate validation reports
    # -----------------------------------------------------------------------

    reports = [

        write_csv(
            "638_manufacturing_historical_evidence.csv",
            EVIDENCE
        ),

        write_csv(
            "639_manufacturing_supplementary_reconciliation.csv",
            RECONCILIATION
        ),

        write_csv(
            "640_manufacturing_supplementary_exceptions.csv",
            EXCEPTIONS
        ),

        write_csv(
            "641_manufacturing_aggregation_coverage.csv",
            COVERAGE
        ),

        write_csv(
            "642_manufacturing_certified_view_inventory.csv",
            INVENTORY
        ),

        write_csv(
            "643_manufacturing_consolidated_controls.csv",
            CONTROLS
        )
    ]

    # -----------------------------------------------------------------------
    # 13.2 Consolidated certification summary
    # -----------------------------------------------------------------------

    result = {

        "Run_ID": RUN,

        "Script": "34D",

        "Script_Version": VERSION,

        "Previous_34D_Run_ID":
            PREVIOUS_34D_RUN,

        "Previous_Promotion_Run_ID":
            RUN_33D,

        "Previous_Preflight_Run_ID":
            RUN_34A,

        "Original_Precision_Run_ID":
            RUN_34B_ORIGINAL,

        "Corrected_Precision_Run_ID":
            RUN_34B_CORRECTED,

        "Previous_Aggregation_Run_ID":
            RUN_34C,

        "Database_Access":
            "READ ONLY",

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Manufacturing_Views_Inspected":
            len(INVENTORY),

        "Manufacturing_Rows_Inspected":
            sum(row["Rows"] for row in INVENTORY),

        "Manufacturing_Columns_Inspected":
            sum(row["Columns"] for row in INVENTORY),

        "Manufacturing_Cells_Inspected":
            sum(row["Cells"] for row in INVENTORY),

        "Supplementary_Fields_Assessed":
            len(RECONCILIATION),

        "Supplementary_Values_Assessed":
            comparisons,

        "Supplementary_Differences":
            differences,

        "Aggregation_Fields_Documented":
            len(COVERAGE),

        "Aggregation_Fields_Covered":
            len(COVERAGE) - outstanding,

        "Outstanding_Aggregation_Fields":
            outstanding,

        "Aggregation_Coverage_Percentage":
            round(
                100 * (
                    len(COVERAGE) - outstanding
                ) / len(COVERAGE),
                4
            ) if COVERAGE else 0,

        "Controls_Assessed":
            len(CONTROLS),

        "Controls_Passed":
            len(CONTROLS) - failed,

        "Controls_Failed":
            failed,

        "Database_SHA256_Before":
            before,

        "Database_SHA256_After":
            after,

        "All_Databases_Unchanged":
            unchanged,

        "Source_Data_Modifications":
            0 if unchanged else None,

        "Production_SQL_Definitions_Modified":
            False if unchanged else None,

        "Monetary_Precision_Certified":
            passed,

        "Full_Aggregation_Coverage_Certified":
            passed,

        "Aggregation_Coverage_Scope":
            sorted(
                set(AGGREGATION_VIEWS.values())
                | {"vw_mfg_daily_capacity"}
            ),

        "Currency_Confirmed":
            False,

        "Financial_Integration_Approved":
            False,

        "Business_Approval_Completed":
            False,

        "Business_KPIs_Certified":
            0,

        "Technical_Validation_Passed":
            passed,

        "Ready_For_Script_35":
            passed,

        "Ready_For_Script_36":
            False,

        "Execution_Error":
            error,

        "Execution_Time_Seconds":
            round(
                time.monotonic() - start,
                2
            ),

        "Run_Archive":
            str(ARCH),

        "Report_SHA256": {
            path.name: sha(path)
            for path in reports
        }
    }

    summary = (
        ARCH
        / "644_manufacturing_consolidated_summary.json"
    )

    summary.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8"
    )

    reports.append(summary)

    # -----------------------------------------------------------------------
    # 13.3 Generate technical certificate only after successful validation
    # -----------------------------------------------------------------------

    if passed:

        certificate = (
            ARCH
            / "645_manufacturing_technical_certificate.json"
        )

        certificate.write_text(
            json.dumps(
                {
                    **result,

                    "Certificate_Type":
                        "Manufacturing Technical Certification",

                    "Summary_SHA256":
                        sha(summary),

                    "Certificate_Scope":
                        "Numerical precision and defined "
                        "manufacturing aggregation coverage",

                    "Business_Certification":
                        "NOT APPROVED",

                    "Correction_History": {
                        "Previous_Version": "1.0",
                        "Previous_Run_ID": PREVIOUS_34D_RUN,
                        "Previous_Outstanding_Fields": 6,
                        "Current_Version": VERSION,
                        "Composite_Key_Parsing_Corrected": True,
                        "Production_Status_Validated": True
                    }
                },
                indent=2
            ),
            encoding="utf-8"
        )

        reports.append(certificate)

        # -------------------------------------------------------------------
        # 13.4 Publish certified reports
        # -------------------------------------------------------------------

        published = []

        try:

            for path in reports:

                destination = (
                    VAL
                    / (RUN + "_" + path.name)
                )

                with destination.open("xb") as handle:

                    published.append(destination)

                    handle.write(
                        path.read_bytes()
                    )

                if sha(destination) != sha(path):

                    raise RuntimeError(
                        "Publication hash mismatch: "
                        + str(destination)
                    )

        except Exception as exc:

            for path in published:

                path.unlink(missing_ok=True)

            certificate.unlink(missing_ok=True)

            passed = False

            result["Technical_Validation_Passed"] = False

            result["Ready_For_Script_35"] = False

            result["Monetary_Precision_Certified"] = False

            result["Full_Aggregation_Coverage_Certified"] = False

            result["Execution_Error"] = (
                f"Publication failure: {exc}"
            )

            summary.write_text(
                json.dumps(result, indent=2),
                encoding="utf-8"
            )

    # -----------------------------------------------------------------------
    # 13.5 Final execution summary
    # -----------------------------------------------------------------------

    print("\n" + "=" * 75)

    print(
        "MANUFACTURING CONSOLIDATED "
        "TECHNICAL CERTIFICATION"
    )

    print("=" * 75)

    print(
        json.dumps(
            result,
            indent=2
        )
    )

    print("=" * 75)

    if passed:

        print(
            "SCRIPT 34D COMPLETED SUCCESSFULLY."
        )

        print(
            "Manufacturing technical certification passed."
        )

        print(
            "All 94 defined aggregation fields covered."
        )

        print(
            "Ready for Script 35."
        )

    else:

        print(
            "SCRIPT 34D DID NOT PASS."
        )

        print(
            "Review the archived validation reports."
        )

        print(
            "Do not proceed to Script 35."
        )

    print(
        "Archive:",
        ARCH
    )

    return passed


# ===========================================================================
# 14. MAIN EXECUTION
# ===========================================================================

def main():

    start = time.monotonic()

    ARCH.mkdir(
        parents=True,
        exist_ok=False
    )

    before = {}
    after = {}
    error = None
    connection = None

    print("=" * 75)

    print(
        "ENTERPRISE BUSINESS HEALTH INTELLIGENCE"
    )

    print(
        "SCRIPT 34D - MANUFACTURING "
        "CONSOLIDATED TECHNICAL CERTIFICATION"
    )

    print("=" * 75)

    print(
        "Version:",
        VERSION
    )

    print(
        "Run ID:",
        RUN
    )

    print(
        "Previous 34D run:",
        PREVIOUS_34D_RUN
    )

    print(
        "Database access: READ ONLY"
    )

    print(
        "Archive:",
        ARCH
    )

    try:

        # -------------------------------------------------------------------
        # Stage 1: Historical evidence
        # -------------------------------------------------------------------

        print(
            "\n[1/12] Historical evidence continuity"
        )

        verify_sidecars()

        before = hashes()

        require(
            "Initial database hashes",
            EXPECTED_HASHES,
            before
        )

        verify_historical_evidence()

        connection = sqlite3.connect(
            DATABASES["Production"]
            .resolve()
            .as_uri()
            + "?mode=ro",
            uri=True
        )

        connection.row_factory = sqlite3.Row

        connection.execute(
            "PRAGMA query_only=ON"
        )

        # -------------------------------------------------------------------
        # Stage 2: Database structure
        # -------------------------------------------------------------------

        print(
            "\n[2/12] Database structure and integrity"
        )

        inspect_database(connection)

        # -------------------------------------------------------------------
        # Stage 3: Work order schedule
        # -------------------------------------------------------------------

        print(
            "\n[3/12] Work order schedule validation"
        )

        validate_schedule(connection)

        # -------------------------------------------------------------------
        # Stage 4: Operation scheduling
        # -------------------------------------------------------------------

        print(
            "\n[4/12] Operation schedule validation"
        )

        validate_operations(connection)

        # -------------------------------------------------------------------
        # Stage 5: Daily capacity
        # -------------------------------------------------------------------

        print(
            "\n[5/12] Independent daily capacity"
        )

        validate_daily_capacity(connection)

        # -------------------------------------------------------------------
        # Stage 6: Cost variance
        # -------------------------------------------------------------------

        print(
            "\n[6/12] Cost variance equations"
        )

        validate_cost_variance(connection)

        # -------------------------------------------------------------------
        # Stage 7: Monthly indicators
        # -------------------------------------------------------------------

        print(
            "\n[7/12] Monthly derived indicators"
        )

        validate_monthly_indicators(connection)

        # -------------------------------------------------------------------
        # Stage 8: Work center indicators
        # -------------------------------------------------------------------

        print(
            "\n[8/12] Work center derived indicators"
        )

        validate_work_center_indicators(connection)

        # -------------------------------------------------------------------
        # Stage 9: Production status - Version 1.1 addition
        # -------------------------------------------------------------------

        print(
            "\n[9/12] Independent production status validation"
        )

        validate_production_status(connection)

        # -------------------------------------------------------------------
        # Stage 10: Consolidated aggregation coverage
        # -------------------------------------------------------------------

        print(
            "\n[10/12] Consolidated aggregation coverage"
        )

        validate_coverage(connection)

    except Exception as exc:

        error = (
            f"{type(exc).__name__}: {exc}"
        )

        traceback.print_exc()

        check(
            "Execution completed",
            True,
            False
        )

    finally:

        # Cleanup only.
        # No return statement inside finally.

        if connection is not None:

            connection.close()

    # -----------------------------------------------------------------------
    # Stage 11: Database preservation
    # -----------------------------------------------------------------------

    print(
        "\n[11/12] Database preservation"
    )

    try:

        verify_sidecars()

        after = hashes()

        require(
            "Final database hashes",
            EXPECTED_HASHES,
            after
        )

        require(
            "All databases unchanged",
            before,
            after
        )

    except Exception as exc:

        error = error or (
            f"{type(exc).__name__}: {exc}"
        )

        traceback.print_exc()

    # -----------------------------------------------------------------------
    # Stage 12: Consolidated certification reports
    # -----------------------------------------------------------------------

    print(
        "\n[12/12] Consolidated certification reports"
    )

    passed = generate_reports(
        before,
        after,
        error,
        start
    )

    return 0 if passed else 1


# ===========================================================================
# 15. ENTRY POINT
# ===========================================================================

if __name__ == "__main__":

    with localcontext() as context:

        context.prec = 50

        raise SystemExit(main())


# ===========================================================================
# END OF SCRIPT 34D - VERSION 1.1
# ===========================================================================
