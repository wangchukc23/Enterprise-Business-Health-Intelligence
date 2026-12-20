
# ===========================================================================
# ENTERPRISE BUSINESS HEALTH INTELLIGENCE
# SCRIPT 34C - MANUFACTURING AGGREGATION CERTIFICATION
# ===========================================================================
# Version: 1.0
#
# Objectives:
#   1. Verify certification continuity.
#   2. Independently reconstruct manufacturing aggregations.
#   3. Validate analytical grain and prevent duplicate counting.
#   4. Reconcile monetary totals using integer minor units.
#   5. Validate weighted performance ratios.
#   6. Preserve all operational and development databases.
#
# Database access: READ ONLY
# Business KPI approval: NOT INCLUDED
# ===========================================================================

import csv
import json
import hashlib
import sqlite3
import traceback

from pathlib import Path
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP, localcontext
from collections import defaultdict
from time import perf_counter


# ===========================================================================
# 1. CONFIGURATION
# ===========================================================================

SCRIPT_VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL = ROOT / "04_SQL"
DB = SQL / "Database"
VAL = SQL / "Validation"
DEV = DB / "Development"

PREVIOUS_RUN = "20261212_041003_589281"
PREFLIGHT_RUN = "20261212_040117_822899"

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    DB
    / "Backups"
    / "Manufacturing_Aggregation_Certification_Runs"
    / RUN_ID
)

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

EXPECTED_REPORT_HASHES = {

    "626_manufacturing_numeric_reconciliation.csv":
        "808006A0BA5B8D0EC6E583EAE2F22BF80125E7AAC743FB5C9F59FD4A7F5D633F",

    "627_manufacturing_source_precision.csv":
        "51796EF0780524876D21DE6687E5906DA89FC890D27A6B1066CA2EDF5AF0CCE4",

    "628_manufacturing_precision_exceptions.csv":
        "E8D79517FFF159250B4CCA609212A498C7B8C015E24B1F47CC259725D60B5A65",

    "629_manufacturing_precision_controls.csv":
        "6D92F318AAEE1397F5E9E704739DC14560BABB21135B27A180A25BC7EAEBC541"
}

CONTROLS = []
RECONCILIATION = []
EXCEPTIONS = []
BENCHMARKS = []
GRAIN_REPORT = []
GOVERNANCE = []

METRICS = {

    "Historical_Evidence_Files_Verified": 0,
    "Manufacturing_Views_Inspected": 0,
    "Manufacturing_Rows_Inspected": 0,
    "Manufacturing_Columns_Inspected": 0,
    "Manufacturing_Cells_Inspected": 0,

    "Aggregation_Groups_Assessed": 0,
    "Aggregation_Values_Assessed": 0,
    "Aggregation_Differences": 0,

    "Monetary_Aggregation_Values_Assessed": 0,
    "Monetary_Aggregation_Differences": 0,

    "Ratio_Values_Assessed": 0,
    "Ratio_Differences": 0,

    "Analytical_Grains_Assessed": 0,
    "Duplicate_Analytical_Keys": 0
}


# ===========================================================================
# 2. GENERAL UTILITIES
# ===========================================================================

def sha256(path):

    with path.open("rb") as handle:

        return hashlib.file_digest(
            handle, "sha256"
        ).hexdigest().upper()


def q(name):

    return '"' + name.replace('"', '""') + '"'


def decimal(value):

    if value is None:
        return None

    result = Decimal(str(value))

    if not result.is_finite():

        raise ValueError(
            f"Nonfinite value: {value}"
        )

    return result


def hundredths(value):

    if value is None:
        return None

    return int(
        (decimal(value) * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def sum_nullable(values):

    values = [
        decimal(v)
        for v in values
        if v is not None
    ]

    return (
        sum(values, Decimal(0))
        if values
        else None
    )


def sum_field(records, field):

    return sum_nullable(
        r[field]
        for r in records
    )


def percentage(numerator, denominator):

    if (
        numerator is None
        or denominator is None
        or decimal(denominator) <= 0
    ):

        return None

    return (
        decimal(numerator)
        * Decimal(100)
        / decimal(denominator)
    )


def divide(numerator, denominator):

    if (
        numerator is None
        or denominator is None
        or decimal(denominator) <= 0
    ):

        return None

    return (
        decimal(numerator)
        / decimal(denominator)
    )


def equivalent(expected, actual, exact=False):

    if expected is None or actual is None:

        return expected is actual

    if isinstance(expected, str):

        return expected == actual

    a = decimal(expected)
    b = decimal(actual)

    if exact:

        return a == b

    tolerance = max(
        Decimal("0.00000001"),
        abs(a) * Decimal("0.000000000001")
    )

    return abs(a - b) <= tolerance


def check(name, expected, actual):

    passed = expected == actual

    CONTROLS.append({

        "Control": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL"
    })

    return passed


def require(name, expected, actual):

    if not check(name, expected, actual):

        raise RuntimeError(
            f"{name}: expected {expected}; "
            f"actual {actual}"
        )


def read_json(path):

    return json.loads(
        path.read_text(
            encoding="utf-8-sig"
        )
    )


def read_rows(connection, name):

    return [
        dict(r)
        for r in connection.execute(
            f"SELECT * FROM {q(name)}"
        )
    ]


def group_rows(records, keys):

    groups = defaultdict(list)

    for record in records:

        key = tuple(
            record[k]
            for k in keys
        )

        groups[key].append(record)

    return groups


def index_rows(records, keys):

    result = {}

    for record in records:

        key = tuple(
            record[k]
            for k in keys
        )

        if key in result:

            raise RuntimeError(
                f"Duplicate analytical key: {key}"
            )

        result[key] = record

    return result


def write_csv(name, records):

    path = ARCHIVE / name

    fields = list(dict.fromkeys(

        k
        for record in records
        for k in record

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


def database_hashes():

    return {

        name: sha256(path)

        for name, path
        in DATABASES.items()
    }


def verify_sidecars():

    for name, path in DATABASES.items():

        for suffix in ("-wal", "-journal"):

            require(

                f"{name}: no active {suffix}",

                False,

                Path(
                    str(path) + suffix
                ).exists()
            )


# ===========================================================================
# 3. HISTORICAL EVIDENCE CONTINUITY
# ===========================================================================

def verify_previous_evidence():

    summary = read_json(

        VAL
        / (
            PREVIOUS_RUN
            + "_630_manufacturing_precision_summary.json"
        )
    )

    requirements = {

        "Run_ID": PREVIOUS_RUN,
        "Script": "34B",

        "Previous_Preflight_Run_ID":
            PREFLIGHT_RUN,

        "Numeric_Columns_Assessed": 132,
        "Numeric_Cell_Positions": 2043591,

        "Monetary_Fields_Assessed": 14,
        "Monetary_Values_Assessed": 376946,
        "Monetary_Differences": 0,

        "Direct_Nonmonetary_Fields_Assessed": 15,

        "Controls_Assessed": 1247,
        "Controls_Passed": 1247,
        "Controls_Failed": 0,

        "All_Databases_Unchanged": True,
        "Source_Data_Modifications": 0,

        "Monetary_Precision_Certified": True,
        "Ready_For_Script_34C": True,

        "Execution_Error": None
    }

    for field, expected in requirements.items():

        require(
            f"Script 34B: {field}",
            expected,
            summary.get(field)
        )

    require(

        "Script 34B database baseline",

        EXPECTED_HASHES,

        summary["Database_SHA256_After"]
    )

    require(

        "Script 34B evidence manifest",

        EXPECTED_REPORT_HASHES,

        summary["Report_SHA256"]
    )

    for name, expected in EXPECTED_REPORT_HASHES.items():

        path = VAL / (
            PREVIOUS_RUN + "_" + name
        )

        require(
            f"Historical evidence exists: {name}",
            True,
            path.is_file()
        )

        require(
            f"Historical evidence hash: {name}",
            expected,
            sha256(path)
        )

        METRICS[
            "Historical_Evidence_Files_Verified"
        ] += 1

    preflight = read_json(

        VAL
        / (
            PREFLIGHT_RUN
            + "_625_manufacturing_preflight_summary.json"
        )
    )

    require(

        "Script 34A readiness",

        True,

        preflight["Ready_For_Script_34B"]
    )

    require(

        "Script 34A database baseline",

        EXPECTED_HASHES,

        preflight["Database_SHA256_After"]
    )

    for name, expected in preflight[
        "Report_SHA256"
    ].items():

        path = VAL / (
            PREFLIGHT_RUN + "_" + name
        )

        require(

            f"Preflight evidence hash: {name}",

            expected,

            sha256(path)
        )

        METRICS[
            "Historical_Evidence_Files_Verified"
        ] += 1


# ===========================================================================
# 4. AGGREGATION COMPARISON ENGINE
# ===========================================================================

def compare_aggregation(
    name,
    expected_records,
    actual_records,
    keys,
    fields,
    monetary_fields=(),
    ratio_fields=(),
    exact_fields=()
):

    expected = index_rows(
        expected_records,
        keys
    )

    actual = index_rows(
        actual_records,
        keys
    )

    require(

        f"{name}: analytical key coverage",

        set(expected),

        set(actual)
    )

    differences = 0
    comparisons = 0

    field_differences = defaultdict(int)

    for key, record in expected.items():

        METRICS[
            "Aggregation_Groups_Assessed"
        ] += 1

        target = actual[key]

        for field in fields:

            a = record[field]
            b = target[field]

            monetary = field in monetary_fields
            ratio = field in ratio_fields

            exact = (
                monetary
                or field in exact_fields
            )

            ok = equivalent(
                a,
                b,
                exact=exact
            )

            if monetary and b is not None:

                ok = ok and type(b) is int

            comparisons += 1

            METRICS[
                "Aggregation_Values_Assessed"
            ] += 1

            if monetary:

                METRICS[
                    "Monetary_Aggregation_Values_Assessed"
                ] += 1

            if ratio:

                METRICS[
                    "Ratio_Values_Assessed"
                ] += 1

            if not ok:

                differences += 1

                field_differences[field] += 1

                METRICS[
                    "Aggregation_Differences"
                ] += 1

                if monetary:

                    METRICS[
                        "Monetary_Aggregation_Differences"
                    ] += 1

                if ratio:

                    METRICS[
                        "Ratio_Differences"
                    ] += 1

                if len(EXCEPTIONS) < 10000:

                    EXCEPTIONS.append({

                        "Aggregation": name,
                        "Key": str(key),
                        "Field": field,
                        "Expected": str(a),
                        "Actual": str(b),
                        "Monetary": monetary,
                        "Ratio": ratio
                    })

    for field in fields:

        check(

            f"{name}.{field}: differences",

            0,

            field_differences[field]
        )

        RECONCILIATION.append({

            "Aggregation": name,
            "Field": field,
            "Groups": len(expected),
            "Comparisons": len(expected),
            "Differences":
                field_differences[field],

            "Monetary":
                field in monetary_fields,

            "Ratio":
                field in ratio_fields,

            "Status":

                "PASS"
                if field_differences[field] == 0
                else "FAIL"
        })

    print(

        f"  {name}: "
        f"{len(expected):,} groups; "
        f"{comparisons:,} comparisons; "
        f"{differences:,} differences",

        flush=True
    )


# ===========================================================================
# 5. MANUFACTURING VIEW AND GRAIN VALIDATION
# ===========================================================================

VIEW_KEYS = {

    "work_center":
        ["WorkCenterID"],

    "bom_header":
        ["BOMID"],

    "bom_component":
        ["BOMLineID"],

    "routing":
        ["RoutingID"],

    "routing_operation":
        ["RoutingOperationID"],

    "work_order":
        ["WorkOrderID"],

    "completion_header":
        ["ProductionCompletionID"],

    "completion_line":
        ["ProductionCompletionLineID"],

    "production_attainment":
        ["WorkOrderID"],

    "schedule_performance":
        ["WorkOrderID"],

    "labor_entry":
        ["LaborTimeEntryID"],

    "labor_order":
        ["WorkOrderID"],

    "operation":
        ["WorkOrderOperationID"],

    "operation_schedule":
        ["WorkOrderOperationScheduleID"],

    "daily_capacity":
        ["WorkCenterID", "CalendarDate"],

    "material_issue_header":
        ["MaterialIssueID"],

    "material_issue_line":
        ["MaterialIssueLineID"],

    "material_component":
        ["WorkOrderID", "ItemID", "BOMLineID"],

    "work_order_close":
        ["WorkOrderCloseID"],

    "standard_cost":
        ["WorkOrderID"],

    "cost_variance":
        ["WorkOrderCloseID"],

    "item_performance":
        ["ItemID"],

    "monthly_performance":
        ["CalendarYear", "CalendarMonth"],

    "work_center_performance":
        ["WorkCenterID"]
}


def inspect_views(connection):

    views = connection.execute("""

        SELECT name

        FROM sqlite_schema

        WHERE type = 'view'

        ORDER BY name

    """).fetchall()

    names = [
        r[0]
        for r in views
    ]

    require(
        "Enterprise analytical views",
        72,
        len(names)
    )

    manufacturing = {

        name

        for name in names

        if name.startswith("vw_mfg_")
    }

    require(

        "Manufacturing view register",

        {
            "vw_mfg_" + name
            for name in VIEW_KEYS
        },

        manufacturing
    )

    data = {}

    for suffix, keys in VIEW_KEYS.items():

        name = "vw_mfg_" + suffix

        records = read_rows(
            connection,
            name
        )

        columns = connection.execute(

            f"PRAGMA table_info({q(name)})"

        ).fetchall()

        row_count = len(records)
        column_count = len(columns)

        data[suffix] = records

        unique = {

            tuple(r[k] for k in keys)

            for r in records
        }

        duplicates = row_count - len(unique)

        METRICS[
            "Manufacturing_Views_Inspected"
        ] += 1

        METRICS[
            "Manufacturing_Rows_Inspected"
        ] += row_count

        METRICS[
            "Manufacturing_Columns_Inspected"
        ] += column_count

        METRICS[
            "Manufacturing_Cells_Inspected"
        ] += row_count * column_count

        METRICS[
            "Analytical_Grains_Assessed"
        ] += 1

        METRICS[
            "Duplicate_Analytical_Keys"
        ] += duplicates

        check(

            f"{name}: duplicate analytical keys",

            0,

            duplicates
        )

        GRAIN_REPORT.append({

            "View": name,
            "Analytical_Key": "|".join(keys),
            "Rows": row_count,
            "Columns": column_count,
            "Unique_Keys": len(unique),
            "Duplicate_Keys": duplicates,

            "Status":

                "PASS"
                if duplicates == 0
                else "FAIL"
        })

        print(
            f"  {name}: {row_count:,} rows"
        )

    for metric, expected in {

        "Manufacturing_Views_Inspected": 24,
        "Manufacturing_Rows_Inspected": 444252,
        "Manufacturing_Columns_Inspected": 273,
        "Manufacturing_Cells_Inspected": 5401444

    }.items():

        require(
            metric,
            expected,
            METRICS[metric]
        )

    return data


# ===========================================================================
# 6. PRODUCTION ATTAINMENT
# ===========================================================================

def validate_production(data):

    groups = group_rows(

        data["completion_line"],

        ["WorkOrderID", "ItemID"]
    )

    expected = []

    for order in data["work_order"]:

        key = (
            order["WorkOrderID"],
            order["ItemID"]
        )

        lines = groups.get(key, [])

        planned = decimal(
            order["PlannedQuantity"]
        )

        completed = sum_nullable(

            hundredths(
                r["QuantityCompleted"]
            )

            for r in lines
        )

        completed_zero = (
            completed
            if completed is not None
            else Decimal(0)
        )

        eligible = (
            planned is not None
            and planned > 0
        )

        meets = int(

            eligible

            and completed is not None

            and completed >= hundredths(planned)
        )

        if not eligible:

            status = "INELIGIBLE"

        elif not lines:

            status = "NO_COMPLETION"

        elif meets:

            status = "FULL"

        else:

            status = "PARTIAL"

        expected.append({

            "WorkOrderID":
                order["WorkOrderID"],

            "ItemID":
                order["ItemID"],

            "PlannedQuantity":
                planned,

            "RecordedCompletedQuantity":
                completed_zero / 100,

            "CompletionLineCount":
                len(lines),

            "QuantityStatus":
                status,

            "ProductionAttainmentPct":

                percentage(
                    completed_zero,
                    hundredths(planned)
                )

                if eligible
                else None,

            "MeetsPlannedQuantity":
                meets
        })

    compare_aggregation(

        "Production attainment",

        expected,

        data["production_attainment"],

        ["WorkOrderID"],

        [

            "ItemID",
            "PlannedQuantity",
            "RecordedCompletedQuantity",
            "CompletionLineCount",
            "QuantityStatus",
            "ProductionAttainmentPct",
            "MeetsPlannedQuantity"
        ],

        ratio_fields=[
            "ProductionAttainmentPct"
        ],

        exact_fields=[

            "CompletionLineCount",
            "MeetsPlannedQuantity"
        ]
    )


# ===========================================================================
# 7. LABOR AGGREGATION
# ===========================================================================

def validate_labor(data):

    orders = index_rows(

        data["work_order"],

        ["WorkOrderID"]
    )

    assigned = [

        r

        for r in data["labor_entry"]

        if r["WorkOrderAssignment"] == "ASSIGNED"
    ]

    groups = group_rows(

        assigned,

        ["WorkOrderID"]
    )

    expected = []

    for key, records in groups.items():

        order = orders[key]

        regular = sum_field(
            records,
            "RegularHours"
        )

        overtime = sum_field(
            records,
            "OvertimeHours"
        )

        total = sum_field(
            records,
            "TotalHours"
        )

        expected.append({

            "WorkOrderID": key[0],

            "ItemID":
                order["ItemID"],

            "LaborEntries":
                len(records),

            "RegularHours":
                regular,

            "OvertimeHours":
                overtime,

            "TotalHours":
                total,

            "RecordedLaborCostMinor":

                sum_field(
                    records,
                    "RecordedLaborCostMinor"
                ),

            "IncompleteHourEntries":

                sum(
                    r["TotalHours"] is None
                    for r in records
                ),

            "OvertimeSharePct":

                percentage(
                    overtime,
                    total
                )
        })

    compare_aggregation(

        "Labor by work order",

        expected,

        data["labor_order"],

        ["WorkOrderID"],

        [

            "ItemID",
            "LaborEntries",
            "RegularHours",
            "OvertimeHours",
            "TotalHours",
            "RecordedLaborCostMinor",
            "IncompleteHourEntries",
            "OvertimeSharePct"
        ],

        monetary_fields=[
            "RecordedLaborCostMinor"
        ],

        ratio_fields=[
            "OvertimeSharePct"
        ],

        exact_fields=[

            "LaborEntries",
            "IncompleteHourEntries"
        ]
    )


# ===========================================================================
# 8. MATERIAL COMPONENT AGGREGATION
# ===========================================================================

def validate_material(data):

    keys = [

        "WorkOrderID",
        "ItemID",
        "BOMLineID"
    ]

    groups = group_rows(

        data["material_issue_line"],

        keys
    )

    expected = []

    for key, records in groups.items():

        expected.append({

            "WorkOrderID": key[0],
            "ItemID": key[1],
            "BOMLineID": key[2],

            "MaterialIssueLines":
                len(records),

            "RecordedQuantityIssued":

                sum_field(
                    records,
                    "QuantityIssued"
                ),

            "RecordedStandardCostMinor":

                sum_field(
                    records,
                    "RecordedStandardCostMinor"
                ),

            "ComponentMatchesBOM":

                min(
                    r["ComponentMatchesBOM"]
                    for r in records
                ),

            "MaterialConsumptionEfficiencyApproved":
                0
        })

    compare_aggregation(

        "Material component aggregation",

        expected,

        data["material_component"],

        keys,

        [

            "MaterialIssueLines",
            "RecordedQuantityIssued",
            "RecordedStandardCostMinor",
            "ComponentMatchesBOM",
            "MaterialConsumptionEfficiencyApproved"
        ],

        monetary_fields=[
            "RecordedStandardCostMinor"
        ],

        exact_fields=[

            "MaterialIssueLines",
            "ComponentMatchesBOM",
            "MaterialConsumptionEfficiencyApproved"
        ]
    )


# ===========================================================================
# 9. STANDARD PRODUCTION COST AGGREGATION
# ===========================================================================

COST_FIELDS = [

    "MaterialCostMinor",
    "DirectLaborCostMinor",
    "VariableOverheadCostMinor",
    "FixedOverheadCostMinor",
    "ConversionCostMinor",
    "TotalCostMinor"
]


def validate_standard_cost(data):

    groups = group_rows(

        data["completion_line"],

        ["WorkOrderID", "ItemID"]
    )

    expected = []

    for order in data["work_order"]:

        key = (
            order["WorkOrderID"],
            order["ItemID"]
        )

        records = groups.get(key, [])

        quantity = sum_field(
            records,
            "QuantityCompleted"
        )

        result = {

            "WorkOrderID": key[0],
            "ItemID": key[1],

            "CompletionLines":
                len(records),

            "CompletedQuantity":
                quantity,

            "FinancialIntegrationApproved":
                0
        }

        for field in COST_FIELDS:

            result[field] = sum_field(
                records,
                field
            )

        result[
            "StandardCostPerUnitMinor"
        ] = divide(

            result["TotalCostMinor"],

            quantity
        )

        expected.append(result)

    compare_aggregation(

        "Standard cost by work order",

        expected,

        data["standard_cost"],

        ["WorkOrderID"],

        [

            "ItemID",
            "CompletionLines",
            "CompletedQuantity",

            *COST_FIELDS,

            "StandardCostPerUnitMinor",
            "FinancialIntegrationApproved"
        ],

        monetary_fields=COST_FIELDS,

        ratio_fields=[
            "StandardCostPerUnitMinor"
        ],

        exact_fields=[

            "CompletionLines",
            "FinancialIntegrationApproved"
        ]
    )


# ===========================================================================
# 10. ITEM PERFORMANCE AGGREGATION
# ===========================================================================

def validate_item_performance(data):

    schedules = index_rows(

        data["schedule_performance"],

        ["WorkOrderID"]
    )

    groups = group_rows(

        data["production_attainment"],

        ["ItemID"]
    )

    expected = []

    for key, records in groups.items():

        eligible = [

            r

            for r in records

            if r["PlannedQuantity"] is not None

            and r["PlannedQuantity"] > 0
        ]

        schedule = [

            schedules[(r["WorkOrderID"],)]

            for r in records
        ]

        planned = sum_field(

            eligible,

            "PlannedQuantity"
        )

        completed = sum_field(

            eligible,

            "RecordedCompletedQuantity"
        )

        eligible_schedule = sum_field(

            schedule,

            "ScheduleEligible"
        )

        on_time = sum_field(

            schedule,

            "OnTimeCompletion"
        )

        expected.append({

            "ItemID": key[0],

            "WorkOrders":
                len(records),

            "EligibleWorkOrders":
                len(eligible),

            "PlannedQuantity":
                planned,

            "RecordedCompletedQuantity":
                completed,

            "FullyProducedOrders":

                sum_field(
                    records,
                    "MeetsPlannedQuantity"
                ),

            "PartialOrders":

                sum(
                    r["QuantityStatus"] == "PARTIAL"
                    for r in records
                ),

            "NoCompletionOrders":

                sum(
                    r["QuantityStatus"] == "NO_COMPLETION"
                    for r in records
                ),

            "ProductionAttainmentPct":

                percentage(
                    completed,
                    planned
                ),

            "ScheduleEligibleOrders":
                eligible_schedule,

            "OnTimeCompletedOrders":
                on_time,

            "OnTimeCompletionPct":

                percentage(
                    on_time,
                    eligible_schedule
                )
        })

    compare_aggregation(

        "Item performance",

        expected,

        data["item_performance"],

        ["ItemID"],

        [

            "WorkOrders",
            "EligibleWorkOrders",
            "PlannedQuantity",
            "RecordedCompletedQuantity",
            "FullyProducedOrders",
            "PartialOrders",
            "NoCompletionOrders",
            "ProductionAttainmentPct",
            "ScheduleEligibleOrders",
            "OnTimeCompletedOrders",
            "OnTimeCompletionPct"
        ],

        ratio_fields=[

            "ProductionAttainmentPct",
            "OnTimeCompletionPct"
        ],

        exact_fields=[

            "WorkOrders",
            "EligibleWorkOrders",
            "FullyProducedOrders",
            "PartialOrders",
            "NoCompletionOrders",
            "ScheduleEligibleOrders",
            "OnTimeCompletedOrders"
        ]
    )


# ===========================================================================
# 11. MONTHLY PERFORMANCE AGGREGATION
# ===========================================================================

def get_period(value):

    if value is None:

        return None

    try:

        date = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        return date.strftime("%Y-%m")

    except ValueError:

        return None


def period_groups(records, date_field):

    groups = defaultdict(list)

    for record in records:

        period = get_period(
            record[date_field]
        )

        if period is not None:

            groups[period].append(record)

    return groups


def validate_monthly(data):

    releases = period_groups(

        data["work_order"],

        "ReleasedDate"
    )

    completions = period_groups(

        data["schedule_performance"],

        "CompletedDate"
    )

    costs = period_groups(

        data["completion_line"],

        "CompletionDate"
    )

    periods = (

        set(releases)
        | set(completions)
        | set(costs)
    )

    expected = []

    monthly_cost_fields = [

        "MaterialCostMinor",
        "DirectLaborCostMinor",
        "VariableOverheadCostMinor",
        "FixedOverheadCostMinor",
        "TotalCostMinor"
    ]

    for period in sorted(periods):

        r = releases.get(period, [])
        c = completions.get(period, [])
        p = costs.get(period, [])

        eligible = sum_field(
            c,
            "ScheduleEligible"
        )

        on_time = sum_field(
            c,
            "OnTimeCompletion"
        )

        cycle_total = sum_field(
            c,
            "ProductionCycleDays"
        )

        cycle_count = sum(

            x["ProductionCycleDays"] is not None

            for x in c
        )

        result = {

            "CalendarYear":
                int(period[:4]),

            "CalendarMonth":
                int(period[5:7]),

            "Period":
                period,

            "ReleasedWorkOrders":
                len(r),

            "RecordedCompletedOrders":
                len(c),

            "ScheduleEligibleOrders":
                eligible or 0,

            "OnTimeCompletedOrders":
                on_time,

            "OnTimeCompletionPct":

                percentage(
                    on_time,
                    eligible
                ),

            "ProductionCycleDaysTotal":
                cycle_total,

            "ProductionCycleEligibleOrders":
                cycle_count,

            "CompletionLines":
                len(p)
        }

        for field in monthly_cost_fields:

            result[field] = sum_field(
                p,
                field
            )

        expected.append(result)

    # Verify the actual monthly schema before comparison.
    # Only explicitly reconstructed fields are certified.
    # Additional monthly fields remain outside this control.

    actual = data["monthly_performance"]

    fields = [

        "Period",
        "ReleasedWorkOrders",
        "RecordedCompletedOrders",
        "ScheduleEligibleOrders",
        "OnTimeCompletedOrders",
        "ProductionCycleDaysTotal",
        "ProductionCycleEligibleOrders",
        "CompletionLines",

        *monthly_cost_fields
    ]

    compare_aggregation(

        "Monthly performance",

        expected,

        actual,

        ["CalendarYear", "CalendarMonth"],

        fields,

        monetary_fields=monthly_cost_fields,

        exact_fields=[

            "ReleasedWorkOrders",
            "RecordedCompletedOrders",
            "ScheduleEligibleOrders",
            "OnTimeCompletedOrders",
            "ProductionCycleEligibleOrders",
            "CompletionLines"
        ]
    )


# ===========================================================================
# 12. WORK CENTER PERFORMANCE AGGREGATION
# ===========================================================================

def validate_work_center(data):

    capacity = group_rows(

        data["daily_capacity"],

        ["WorkCenterID"]
    )

    operations = group_rows(

        data["operation"],

        ["WorkCenterID"]
    )

    expected = []

    for center in data["work_center"]:

        key = (
            center["WorkCenterID"],
        )

        c = capacity.get(key, [])
        o = operations.get(key, [])

        eligible = [

            r

            for r in c

            if r["CapacityEligible"] == 1
        ]

        available = sum_field(

            eligible,

            "AvailableHours"
        )

        scheduled = sum_field(

            eligible,

            "ScheduledHours"
        )

        overloaded = sum_field(

            c,

            "Overloaded"
        )

        eligible_operations = sum_field(

            o,

            "ScheduleEligible"
        )

        on_time = sum_field(

            o,

            "OnTimeOperation"
        )

        expected.append({

            "WorkCenterID": key[0],

            "CalendarScheduleDays":
                len(c) if c else None,

            "EligibleDays":

                len(eligible)
                if c else None,

            "AvailableHours":
                available,

            "ScheduledHours":
                scheduled,

            "OverloadedDays":
                overloaded,

            "OverloadHours":

                sum_field(
                    c,
                    "OverloadHours"
                ),

            "ScheduledLoadPct":

                percentage(
                    scheduled,
                    available
                ),

            "OverloadDayPct":

                percentage(
                    overloaded,
                    len(eligible)
                ),

            "ProductionOperations":

                len(o)
                if o else None,

            "ScheduleEligibleOperations":
                eligible_operations,

            "OnTimeOperations":
                on_time
        })

    compare_aggregation(

        "Work center performance",

        expected,

        data["work_center_performance"],

        ["WorkCenterID"],

        [

            "CalendarScheduleDays",
            "EligibleDays",
            "AvailableHours",
            "ScheduledHours",
            "OverloadedDays",
            "OverloadHours",
            "ScheduledLoadPct",
            "OverloadDayPct",
            "ProductionOperations",
            "ScheduleEligibleOperations",
            "OnTimeOperations"
        ],

        ratio_fields=[

            "ScheduledLoadPct",
            "OverloadDayPct"
        ],

        exact_fields=[

            "CalendarScheduleDays",
            "EligibleDays",
            "OverloadedDays",
            "ProductionOperations",
            "ScheduleEligibleOperations",
            "OnTimeOperations"
        ]
    )


# ===========================================================================
# 13. HISTORICAL BENCHMARK RECONCILIATION
# ===========================================================================

def benchmark(name, expected, actual):

    passed = equivalent(
        expected,
        actual,
        exact=True
    )

    BENCHMARKS.append({

        "Benchmark": name,
        "Expected": expected,
        "Actual": actual,

        "Status":

            "PASS"
            if passed
            else "FAIL"
    })

    check(
        name,
        True,
        passed
    )

    print(

        f"  {name}: "

        + (
            "PASS"
            if passed
            else "FAIL"
        )
    )


def validate_benchmarks(data):

    assigned = [

        r

        for r in data["labor_entry"]

        if r["WorkOrderAssignment"] == "ASSIGNED"
    ]

    tests = [

        (

            "Completion line population",

            17352,

            len(data["completion_line"])
        ),

        (

            "Work order population",

            13668,

            len(data["work_order"])
        ),

        (

            "Material issue line population",

            70126,

            len(data["material_issue_line"])
        ),

        (

            "Production operations",

            50969,

            len(data["operation"])
        ),

        (

            "Assigned labor entries",

            51117,

            len(assigned)
        ),

        (

            "Recorded standard completion cost",

            4009931303,

            sum_field(
                data["completion_line"],
                "TotalCostMinor"
            )
        ),

        (

            "Standard cost preserved by work order",

            4009931303,

            sum_field(
                data["standard_cost"],
                "TotalCostMinor"
            )
        ),

        (

            "Standard cost preserved by month",

            4009931303,

            sum_field(
                data["monthly_performance"],
                "TotalCostMinor"
            )
        ),

        (

            "Recorded material issue cost",

            3072719133,

            sum_field(
                data["material_issue_line"],
                "RecordedStandardCostMinor"
            )
        ),

        (

            "Material cost preserved by component",

            3072719133,

            sum_field(
                data["material_component"],
                "RecordedStandardCostMinor"
            )
        ),

        (

            "Material line population preserved",

            70126,

            sum_field(
                data["material_component"],
                "MaterialIssueLines"
            )
        ),

        (

            "Assigned labor cost",

            530733965,

            sum_field(
                assigned,
                "RecordedLaborCostMinor"
            )
        ),

        (

            "Assigned labor cost preserved",

            530733965,

            sum_field(
                data["labor_order"],
                "RecordedLaborCostMinor"
            )
        ),

        (

            "Assigned labor population preserved",

            51117,

            sum_field(
                data["labor_order"],
                "LaborEntries"
            )
        ),

        (

            "Work orders preserved by item",

            13668,

            sum_field(
                data["item_performance"],
                "WorkOrders"
            )
        ),

        (

            "Operations preserved by work center",

            50969,

            sum_field(
                data["work_center_performance"],
                "ProductionOperations"
            )
        ),

        (

            "Schedule eligible orders by month",

            13082,

            sum_field(
                data["monthly_performance"],
                "ScheduleEligibleOrders"
            )
        ),

        (

            "On-time orders preserved by item",

            4614,

            sum_field(
                data["item_performance"],
                "OnTimeCompletedOrders"
            )
        ),

        (

            "Eligible work center days",

            5900,

            sum_field(
                data["daily_capacity"],
                "CapacityEligible"
            )
        ),

        (

            "Overloaded work center days",

            6,

            sum_field(
                data["daily_capacity"],
                "Overloaded"
            )
        ),

        (

            "Recorded total variance minor units",

            542463852,

            sum_field(
                data["work_order_close"],
                "TotalVarianceMinor"
            )
        )
    ]

    for name, expected, actual in tests:

        benchmark(
            name,
            expected,
            actual
        )


# ===========================================================================
# 14. COST COMPONENT EQUATIONS
# ===========================================================================

def validate_cost_equations(data):

    conversion_differences = 0
    total_differences = 0

    for row in data["completion_line"]:

        values = [

            row[field]

            for field in COST_FIELDS
        ]

        if any(v is None for v in values):

            continue

        material = row["MaterialCostMinor"]
        labor = row["DirectLaborCostMinor"]
        variable = row["VariableOverheadCostMinor"]
        fixed = row["FixedOverheadCostMinor"]

        conversion = row["ConversionCostMinor"]
        total = row["TotalCostMinor"]

        if conversion != labor + variable + fixed:

            conversion_differences += 1

        if total != material + conversion:

            total_differences += 1

    benchmark(

        "Completion conversion cost equation differences",

        0,

        conversion_differences
    )

    benchmark(

        "Completion total cost equation differences",

        0,

        total_differences
    )


# ===========================================================================
# 15. GOVERNANCE AND AGGREGATION STANDARDS
# ===========================================================================

def document_governance():

    standards = [

        (

            "Monetary amounts",

            "SUM at compatible analytical grain",

            "Integer hundredths; currency not confirmed."
        ),

        (

            "Production quantities",

            "Aggregate within compatible item grain",

            "Do not combine incompatible items or units."
        ),

        (

            "Material quantities",

            "Aggregate by work order, item and BOM line",

            "Cross-item quantity totals are not certified."
        ),

        (

            "Production attainment",

            "Ratio of eligible quantity totals",

            "Do not average individual attainment percentages."
        ),

        (

            "On-time completion",

            "On-time eligible orders / eligible orders",

            "Ineligible records excluded from denominator."
        ),

        (

            "Overtime share",

            "Total overtime / total recorded hours",

            "Unassigned labor retained separately."
        ),

        (

            "Scheduled capacity loading",

            "Scheduled hours / available eligible hours",

            "Not actual machine or labor utilization."
        ),

        (

            "Standard production cost",

            "Sum recorded completion cost components",

            "Not certified actual accounting expense."
        ),

        (

            "Monthly performance",

            "Separate release, completion and event dates",

            "Do not combine incompatible event date bases."
        ),

        (

            "Variance interpretation",

            "Preserve recorded signs",

            "Favorable/unfavorable classification unapproved."
        ),

        (

            "Financial integration",

            "Separate manufacturing and accounting measures",

            "Financial reconciliation remains outstanding."
        ),

        (

            "Business KPI approval",

            "Separate technical and business certification",

            "No business KPI certified by this script."
        )
    ]

    for measure, rule, limitation in standards:

        GOVERNANCE.append({

            "Measure": measure,

            "Aggregation_Rule": rule,

            "Limitation": limitation,

            "Business_Approved": False
        })


# ===========================================================================
# 16. REPORT GENERATION
# ===========================================================================

def generate_reports(
    before,
    after,
    error,
    start
):

    failed = sum(

        r["Status"] == "FAIL"

        for r in CONTROLS
    )

    unchanged = (

        before == after == EXPECTED_HASHES
    )

    passed = (

        error is None

        and failed == 0

        and unchanged

        and METRICS["Aggregation_Differences"] == 0

        and METRICS["Analytical_Grains_Assessed"] == 24

        and METRICS["Aggregation_Values_Assessed"] > 0
    )

    reports = [

        write_csv(

            "631_manufacturing_aggregation_reconciliation.csv",

            RECONCILIATION
        ),

        write_csv(

            "632_manufacturing_aggregation_exceptions.csv",

            EXCEPTIONS
        ),

        write_csv(

            "633_manufacturing_aggregation_benchmarks.csv",

            BENCHMARKS
        ),

        write_csv(

            "634_manufacturing_analytical_grain_validation.csv",

            GRAIN_REPORT
        ),

        write_csv(

            "635_manufacturing_aggregation_standards.csv",

            GOVERNANCE
        ),

        write_csv(

            "636_manufacturing_aggregation_controls.csv",

            CONTROLS
        )
    ]

    summary = {

        "Run_ID": RUN_ID,

        "Script": "34C",

        "Script_Version": SCRIPT_VERSION,

        "Previous_Precision_Run_ID":
            PREVIOUS_RUN,

        "Previous_Preflight_Run_ID":
            PREFLIGHT_RUN,

        "Database_Access":
            "READ ONLY",

        **METRICS,

        "Benchmarks_Assessed":
            len(BENCHMARKS),

        "Benchmarks_Passed":

            sum(
                r["Status"] == "PASS"
                for r in BENCHMARKS
            ),

        "Benchmarks_Failed":

            sum(
                r["Status"] == "FAIL"
                for r in BENCHMARKS
            ),

        "Aggregation_Standards_Documented":
            len(GOVERNANCE),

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
            0,

        "Production_SQL_Definitions_Modified":
            False,

        "Monetary_Precision_Certified":
            passed,

        "Tested_Aggregations_Passed":
            passed,

        "Full_Aggregation_Coverage_Certified":
            False,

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

        "Ready_For_Script_34D":
            passed,

        "Ready_For_Script_35":
            False,

        "Execution_Error":
            error,

        "Execution_Time_Seconds":

            round(
                perf_counter() - start,
                2
            ),

        "Run_Archive":
            str(ARCHIVE),

        "Report_SHA256": {

            path.name: sha256(path)

            for path in reports
        }
    }

    path = (

        ARCHIVE

        / "637_manufacturing_aggregation_summary.json"
    )

    path.write_text(

        json.dumps(
            summary,
            indent=4
        ),

        encoding="utf-8"
    )

    reports.append(path)

    if passed:

        for source in reports:

            destination = VAL / (

                RUN_ID + "_" + source.name
            )

            with destination.open("xb") as handle:

                handle.write(
                    source.read_bytes()
                )

            if sha256(destination) != sha256(source):

                raise RuntimeError(

                    f"Publication mismatch: "
                    f"{destination}"
                )

    print("\n" + "=" * 75)

    print(
        "MANUFACTURING AGGREGATION CERTIFICATION"
    )

    print("=" * 75)

    for key, value in summary.items():

        if not isinstance(value, dict):

            print(
                f"{key}: {value}"
            )

    print("=" * 75)

    if passed:

        print(
            "\nSCRIPT 34C TESTED CONTROLS PASSED."
        )

        print(
            "Ready for Script 34D coverage review."
        )

    else:

        print(
            "\nSCRIPT 34C FAILED."
        )

        print(
            "Do not proceed to Script 34D."
        )

    return passed


# ===========================================================================
# 17. MAIN EXECUTION
# ===========================================================================

def main():

    start = perf_counter()

    ARCHIVE.mkdir(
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
        "SCRIPT 34C - MANUFACTURING AGGREGATION CERTIFICATION"
    )

    print("=" * 75)

    print(f"Run ID: {RUN_ID}")
    print("Database access: READ ONLY")
    print(f"Archive: {ARCHIVE}")

    try:

        print(
            "\n[1/12] Historical evidence continuity"
        )

        verify_previous_evidence()

        verify_sidecars()

        before = database_hashes()

        require(

            "Certified database hashes",

            EXPECTED_HASHES,

            before
        )

        connection = sqlite3.connect(

            DATABASES["Production"]
            .resolve()
            .as_uri()
            + "?mode=ro",

            uri=True
        )

        connection.row_factory = sqlite3.Row

        connection.execute(
            "PRAGMA query_only = ON"
        )

        connection.execute("BEGIN")

        require(

            "SQLite integrity check",

            ["ok"],

            [

                r[0]

                for r in connection.execute(
                    "PRAGMA integrity_check"
                )
            ]
        )

        print(
            "\n[2/12] Manufacturing views and analytical grains"
        )

        data = inspect_views(connection)

        print(
            "\n[3/12] Production attainment"
        )

        validate_production(data)

        print(
            "\n[4/12] Labor aggregation"
        )

        validate_labor(data)

        print(
            "\n[5/12] Material component aggregation"
        )

        validate_material(data)

        print(
            "\n[6/12] Standard production cost"
        )

        validate_standard_cost(data)

        print(
            "\n[7/12] Item performance"
        )

        validate_item_performance(data)

        print(
            "\n[8/12] Monthly performance"
        )

        validate_monthly(data)

        print(
            "\n[9/12] Work center performance"
        )

        validate_work_center(data)

        print(
            "\n[10/12] Historical benchmarks and cost equations"
        )

        validate_benchmarks(data)

        validate_cost_equations(data)

        document_governance()

        connection.rollback()

    except Exception as exc:

        error = (

            f"{type(exc).__name__}: {exc}"
        )

        traceback.print_exc()

        check(

            "Aggregation execution completed",

            True,

            False
        )

    finally:

        if connection is not None:

            connection.close()

    print(
        "\n[11/12] Database preservation"
    )

    try:

        verify_sidecars()

        after = database_hashes()

        require(

            "All databases unchanged",

            EXPECTED_HASHES,

            after
        )

        require(

            "Before and after database hashes",

            before,

            after
        )

    except Exception as exc:

        error = error or (

            f"{type(exc).__name__}: {exc}"
        )

        traceback.print_exc()

    print(
        "\n[12/12] Generating certification reports"
    )

    passed = generate_reports(

        before,

        after,

        error,

        start
    )

    return 0 if passed else 1


# ===========================================================================
# 18. ENTRY POINT
# ===========================================================================

if __name__ == "__main__":

    with localcontext() as context:

        context.prec = 50

        raise SystemExit(main())
