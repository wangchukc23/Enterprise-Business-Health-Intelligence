
# ===========================================================================
# ENTERPRISE BUSINESS HEALTH INTELLIGENCE
# SCRIPT 34B - MANUFACTURING NUMERICAL PRECISION CERTIFICATION
# ===========================================================================
# Version: 1.1
#
# Objectives:
#   1. Verify historical certification evidence.
#   2. Reconcile all 132 manufacturing numeric columns.
#   3. Independently validate monetary precision using Decimal.
#   4. Validate source quantities and labor hours.
#   5. Preserve production and development databases.
#   6. Generate reproducible numerical certification evidence.
#
# Database access: READ ONLY
# Aggregation certification: Reserved for Script 34C
# Business KPI certification: NOT INCLUDED
# ===========================================================================

import csv
import json
import hashlib
import sqlite3
import time
import traceback
import shutil

from pathlib import Path
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP, localcontext
from collections import defaultdict


# ===========================================================================
# 1. CONFIGURATION
# ===========================================================================

SCRIPT_VERSION = "1.1"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL = ROOT / "04_SQL"
DB = SQL / "Database"
VAL = SQL / "Validation"
DEV = DB / "Development"

PREVIOUS = "20261212_040117_822899"

RUN = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCH = (
    DB
    / "Backups"
    / "Manufacturing_Numerical_Certification_Runs"
    / RUN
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

EXPECTED = {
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

controls = []
profiles = []
mappings = []
exceptions = []


# ===========================================================================
# 2. UTILITY FUNCTIONS
# ===========================================================================

def sha(p):

    with p.open("rb") as f:

        return hashlib.file_digest(
            f,
            "sha256"
        ).hexdigest().upper()


def check(name, expected, actual):

    ok = expected == actual

    controls.append({
        "Control": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if ok else "FAIL"
    })

    return ok


def require(name, expected, actual):

    if not check(name, expected, actual):

        raise RuntimeError(
            f"{name}: expected {expected}; "
            f"actual {actual}"
        )


def q(s):

    return '"' + s.replace('"', '""') + '"'


def dec(x):

    if x is None:

        return None

    d = Decimal(str(x))

    if not d.is_finite():

        raise ValueError(
            "Nonfinite numeric value"
        )

    return d


def minor(x):

    d = dec(x)

    if d is None:

        return None

    return int(
        (d * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def close(a, b):

    if a is None or b is None:

        return a is b

    a = dec(a)
    b = dec(b)

    return abs(a - b) <= max(
        Decimal("1e-9"),
        abs(a) * Decimal("1e-12")
    )


def readcsv(p):

    with p.open(
        encoding="utf-8-sig",
        newline=""
    ) as f:

        return list(
            csv.DictReader(f)
        )


def writecsv(name, rows):

    p = ARCH / name

    with p.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        fields = list(dict.fromkeys(
            k
            for r in rows
            for k in r
        )) or ["Status"]

        writer = csv.DictWriter(
            f,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(rows)

    return p


def database_hashes():

    return {
        name: sha(path)
        for name, path in DATABASES.items()
    }


# ===========================================================================
# 3. MONETARY SOURCE-TO-VIEW MAPPING
# ===========================================================================

MONEY = [

    (
        "ProductionCompletionLine",
        "ProductionCompletionLineID",
        "completion_line",

        [
            (
                f"ExtendedStandard{s}Cost",
                f"{s}CostMinor"
            )

            for s in [
                "Material",
                "DirectLabor",
                "VariableOverhead",
                "FixedOverhead",
                "Conversion",
                "Total"
            ]
        ]
    ),

    (
        "LaborTimeEntry",
        "LaborTimeEntryID",
        "labor_entry",

        [
            (
                "HourlyRateUsed",
                "HourlyRateMinor"
            ),

            (
                "ExtendedLaborCost",
                "RecordedLaborCostMinor"
            )
        ]
    ),

    (
        "MaterialIssueLine",
        "MaterialIssueLineID",
        "material_issue_line",

        [
            (
                "ExtendedStandardCost",
                "RecordedStandardCostMinor"
            )
        ]
    ),

    (
        "WorkOrderClose",
        "WorkOrderCloseID",
        "work_order_close",

        [
            (
                s + "VarianceAmount",
                s + "VarianceMinor"
            )

            for s in [
                "Material",
                "DirectLabor",
                "Overhead",
                "Conversion",
                "Total"
            ]
        ]
    )
]


# ===========================================================================
# 4. NONMONETARY SOURCE-TO-VIEW MAPPING
# ===========================================================================

DIRECT = [

    (
        "BillOfMaterial",
        "BOMID",
        "bom_header",

        [
            (
                "StandardBatchQuantity",
                "StandardBatchQuantity"
            )
        ]
    ),

    (
        "BillOfMaterialLine",
        "BOMLineID",
        "bom_component",

        [
            (
                "QuantityPerUnit",
                "QuantityPerUnit"
            ),

            (
                "ScrapFactorPct",
                "RecordedScrapFactor"
            )
        ]
    ),

    (
        "ProductionCompletionLine",
        "ProductionCompletionLineID",
        "completion_line",

        [
            (
                "QuantityCompleted",
                "QuantityCompleted"
            )
        ]
    ),

    (
        "LaborTimeEntry",
        "LaborTimeEntryID",
        "labor_entry",

        [
            (s, s)

            for s in [
                "RegularHours",
                "OvertimeHours"
            ]
        ]
    ),

    (
        "MaterialIssueLine",
        "MaterialIssueLineID",
        "material_issue_line",

        [
            (
                "QuantityIssued",
                "QuantityIssued"
            )
        ]
    ),

    (
        "WorkOrderOperation",
        "WorkOrderOperationID",
        "operation",

        [
            (s, s)

            for s in [
                "PlannedQuantity",
                "PlannedLoadHours"
            ]
        ]
    ),

    (
        "WorkOrderOperationSchedule",
        "WorkOrderOperationScheduleID",
        "operation_schedule",

        [
            (
                "ScheduledHours",
                "ScheduledHours"
            )
        ]
    ),

    (
        "RoutingOperation",
        "RoutingOperationID",
        "routing_operation",

        [
            (s, s)

            for s in [
                "StandardSetupHours",
                "StandardRunHoursPerUnit",
                "StandardQueueDays"
            ]
        ]
    ),

    (
        "WorkCenter",
        "WorkCenterID",
        "work_center",

        [
            (
                "NominalDailyCapacityHours",
                "NominalDailyCapacityHours"
            )
        ]
    ),

    (
        "WorkOrder",
        "WorkOrderID",
        "work_order",

        [
            (
                "PlannedQuantity",
                "PlannedQuantity"
            )
        ]
    )
]


# ===========================================================================
# 5. INDEPENDENT SOURCE PRECISION COMPARISON
# ===========================================================================

def compare_source(c, spec, monetary):

    table, key, suffix, pairs = spec

    view = "vw_mfg_" + suffix

    source_columns = [
        key
    ] + [
        a for a, b in pairs
    ]

    source_query = (
        "SELECT "
        + ",".join(map(q, source_columns))
        + " FROM "
        + q(table)
    )

    source = {}

    for r in c.execute(source_query):

        if r[0] in source:

            raise RuntimeError(
                f"Duplicate source key "
                f"in {table}: {r[0]}"
            )

        source[r[0]] = r[1:]

    seen = set()

    counts = [0] * len(pairs)
    diffs = [0] * len(pairs)
    fractional = [0] * len(pairs)

    view_columns = [
        key
    ] + [
        b for a, b in pairs
    ]

    view_query = (
        "SELECT "
        + ",".join(map(q, view_columns))
        + " FROM "
        + q(view)
    )

    for r in c.execute(view_query):

        k = r[0]

        if k in seen or k not in source:

            raise RuntimeError(
                f"Unexpected or duplicate key "
                f"in {view}: {k}"
            )

        seen.add(k)

        for i, ((a, b), raw, actual) in enumerate(
            zip(pairs, source[k], r[1:])
        ):

            counts[i] += 1

            d = dec(raw)

            expected = (
                minor(raw)
                if monetary
                else d
            )

            if (
                monetary
                and d is not None
                and d * 100 !=
                    (d * 100).to_integral_value()
            ):

                fractional[i] += 1

            if monetary:

                ok = (
                    expected == actual
                    and (
                        actual is None
                        or type(actual) is int
                    )
                )

            else:

                ok = close(
                    expected,
                    actual
                )

            if not ok:

                diffs[i] += 1

                if len(exceptions) < 1000:

                    exceptions.append({
                        "View": view,
                        "Column": b,
                        "Key": k,
                        "Expected": str(expected),
                        "Actual": str(actual)
                    })

    check(
        view + " source key coverage",
        len(source),
        len(seen)
    )

    for i, (a, b) in enumerate(pairs):

        mappings.append({

            "Source_Table": table,
            "Source_Column": a,
            "View": view,
            "Column": b,
            "Monetary": monetary,
            "Comparisons": counts[i],
            "Differences": diffs[i],

            "Source_Values_Beyond_Two_Decimals":
                fractional[i]
                if monetary
                else "N/A"
        })

        check(
            view + "." + b + " source differences",
            0,
            diffs[i]
        )

    print(
        f"  {view}: "
        f"{sum(counts):,} comparisons; "
        f"{sum(diffs):,} differences",
        flush=True
    )


# ===========================================================================
# 6. HISTORICAL EVIDENCE AND DATABASE CONTINUITY
# ===========================================================================

def verify_evidence():

    summary_path = (
        VAL
        / (
            PREVIOUS
            + "_625_manufacturing_preflight_summary.json"
        )
    )

    summary = json.loads(
        summary_path.read_text(
            encoding="utf-8-sig"
        )
    )

    require(
        "Preflight run",
        PREVIOUS,
        summary["Run_ID"]
    )

    require(
        "Preflight ready",
        True,
        summary["Ready_For_Script_34B"]
    )

    require(
        "Preflight hash baseline",
        EXPECTED,
        summary["Database_SHA256_After"]
    )

    for name, h in summary[
        "Report_SHA256"
    ].items():

        require(
            "Evidence " + name,
            h,
            sha(
                VAL / (PREVIOUS + "_" + name)
            )
        )

    before = database_hashes()

    require(
        "Database hashes",
        EXPECTED,
        before
    )

    return before


# ===========================================================================
# 7. DECIMAL PROFILING OF ALL NUMERIC COLUMNS
# ===========================================================================

def validate_numeric_profiles(c):

    rows = readcsv(
        VAL
        / (
            PREVIOUS
            + "_621_manufacturing_numeric_profile.csv"
        )
    )

    require(
        "Numeric fields",
        132,
        len(rows)
    )

    require(
        "Unique numeric fields",
        132,

        len({
            (
                r["View_Name"],
                r["Column_Name"]
            )

            for r in rows
        })
    )

    groups = defaultdict(list)

    for r in rows:

        groups[
            r["View_Name"]
        ].append(r)

    for view, fields in groups.items():

        print(
            " ",
            view,
            flush=True
        )

        cols = [
            r["Column_Name"]
            for r in fields
        ]

        stats = [

            {
                "n": 0,
                "null": 0,
                "neg": 0,
                "zero": 0,
                "total": Decimal(0),
                "lo": None,
                "hi": None
            }

            for _ in cols
        ]

        n = 0

        query = (
            "SELECT "
            + ",".join(map(q, cols))
            + " FROM "
            + q(view)
        )

        for record in c.execute(query):

            n += 1

            for s, x in zip(stats, record):

                if x is None:

                    s["null"] += 1

                    continue

                if type(x) not in (int, float):

                    raise ValueError(
                        f"Unexpected numeric type "
                        f"in {view}: {x!r}"
                    )

                d = dec(x)

                s["n"] += 1
                s["neg"] += d < 0
                s["zero"] += d == 0
                s["total"] += d

                s["lo"] = (
                    d
                    if s["lo"] is None
                    else min(s["lo"], d)
                )

                s["hi"] = (
                    d
                    if s["hi"] is None
                    else max(s["hi"], d)
                )

        for r, s in zip(fields, stats):

            label = (
                view
                + "."
                + r["Column_Name"]
            )

            checks = [

                check(
                    label + " " + k,
                    int(r[k]),
                    v
                )

                for k, v in [

                    ("Rows", n),

                    (
                        "Numeric_Values",
                        s["n"]
                    ),

                    (
                        "Null_Values",
                        s["null"]
                    ),

                    (
                        "Non_Null_Values",
                        s["n"]
                    ),

                    (
                        "Negative_Values",
                        s["neg"]
                    ),

                    (
                        "Zero_Values",
                        s["zero"]
                    )
                ]
            ]

            for k, v in [

                ("Minimum", s["lo"]),
                ("Maximum", s["hi"])

            ]:

                checks.append(

                    check(
                        label + " " + k,
                        True,

                        close(
                            dec(r[k])
                            if r[k]
                            else None,

                            v
                        )
                    )
                )

            # Diagnostic totals are not business KPIs.
            # Ratios, percentages and approval indicators
            # are not treated as additive business measures.

            checks.append(

                check(

                    label + " diagnostic total",

                    True,

                    close(

                        dec(
                            r["Diagnostic_SQL_Total"]
                        )

                        if r["Diagnostic_SQL_Total"]
                        else None,

                        s["total"]
                        if s["n"]
                        else None
                    )
                )
            )

            profiles.append({

                "View": view,

                "Column":
                    r["Column_Name"],

                "Rows": n,

                "Numeric": s["n"],

                "Null": s["null"],

                "Decimal_Total":
                    str(s["total"]),

                "Minimum": s["lo"],

                "Maximum": s["hi"],

                "Status":
                    "PASS"
                    if all(checks)
                    else "FAIL"
            })


# ===========================================================================
# 8. INDEPENDENT MONETARY CONVERSION
# ===========================================================================

def validate_monetary_precision(c):

    for spec in MONEY:

        compare_source(
            c,
            spec,
            True
        )

    require(

        "Monetary fields",

        14,

        sum(
            x["Monetary"]
            for x in mappings
        )
    )

    require(

        "Monetary comparisons",

        376946,

        sum(
            x["Comparisons"]

            for x in mappings

            if x["Monetary"]
        )
    )


# ===========================================================================
# 9. INDEPENDENT QUANTITY AND HOURS COMPARISONS
# ===========================================================================

def validate_nonmonetary_precision(c):

    for spec in DIRECT:

        compare_source(
            c,
            spec,
            False
        )


# ===========================================================================
# 10. CONSOLIDATED VALIDATION STATUS
# ===========================================================================

def generate_reports(before, after, error, start):

    failed = sum(

        r["Status"] == "FAIL"

        for r in controls
    )

    unchanged = (
        before == after == EXPECTED
    )

    numeric_positions = sum(
        x["Rows"]
        for x in profiles
    )

    monetary_fields = sum(
        x["Monetary"]
        for x in mappings
    )

    monetary_values = sum(

        x["Comparisons"]

        for x in mappings

        if x["Monetary"]
    )

    monetary_differences = sum(

        x["Differences"]

        for x in mappings

        if x["Monetary"]
    )

    nonmonetary_fields = sum(

        not x["Monetary"]

        for x in mappings
    )

    nonmonetary_differences = sum(

        x["Differences"]

        for x in mappings

        if not x["Monetary"]
    )

    passed = (

        error is None

        and bool(controls)

        and failed == 0

        and unchanged

        and len(profiles) == 132

        and numeric_positions == 2043591

        and monetary_fields == 14

        and monetary_values == 376946

        and monetary_differences == 0

        and nonmonetary_fields == 15

        and nonmonetary_differences == 0
    )

    # =======================================================================
    # 11. GENERATE VALIDATION REPORTS
    # =======================================================================

    reports = [

        writecsv(

            "626_manufacturing_numeric_reconciliation.csv",

            profiles
        ),

        writecsv(

            "627_manufacturing_source_precision.csv",

            mappings
        ),

        writecsv(

            "628_manufacturing_precision_exceptions.csv",

            exceptions
        ),

        writecsv(

            "629_manufacturing_precision_controls.csv",

            controls
        )
    ]

    # =======================================================================
    # 12. GENERATE CERTIFICATION SUMMARY
    # =======================================================================

    result = dict(

        Run_ID=RUN,

        Script="34B",

        Script_Version=SCRIPT_VERSION,

        Previous_Preflight_Run_ID=PREVIOUS,

        Database_Access="READ ONLY",

        Numeric_Columns_Assessed=
            len(profiles),

        Numeric_Cell_Positions=
            numeric_positions,

        Monetary_Fields_Assessed=
            monetary_fields,

        Monetary_Values_Assessed=
            monetary_values,

        Monetary_Differences=
            monetary_differences,

        Direct_Nonmonetary_Fields_Assessed=
            nonmonetary_fields,

        Direct_Nonmonetary_Differences=
            nonmonetary_differences,

        Controls_Assessed=
            len(controls),

        Controls_Passed=
            len(controls) - failed,

        Controls_Failed=
            failed,

        Database_SHA256_Before=
            before,

        Database_SHA256_After=
            after,

        All_Databases_Unchanged=
            unchanged,

        Source_Data_Modifications=
            0 if unchanged else None,

        Monetary_Precision_Certified=
            passed,

        Aggregation_Certified=
            False,

        Currency_Confirmed=
            False,

        Business_Approval_Completed=
            False,

        Business_KPIs_Certified=
            0,

        Technical_Validation_Passed=
            passed,

        Ready_For_Script_34C=
            passed,

        Ready_For_Script_35=
            False,

        Execution_Error=
            error,

        Execution_Time_Seconds=

            round(
                time.monotonic() - start,
                2
            ),

        Run_Archive=
            str(ARCH),

        Report_SHA256={

            p.name: sha(p)

            for p in reports
        }
    )

    summary_path = (

        ARCH

        / "630_manufacturing_precision_summary.json"
    )

    summary_path.write_text(

        json.dumps(
            result,
            indent=2
        ),

        encoding="utf-8"
    )

    reports.append(summary_path)

    # =======================================================================
    # 13. PUBLISH SUCCESSFUL VALIDATION EVIDENCE
    # =======================================================================

    if passed:

        published = []

        try:

            for p in reports:

                destination = (
                    VAL / (RUN + "_" + p.name)
                )

                # Exclusive creation prevents overwriting
                # previously published certification evidence.

                with destination.open("xb") as handle:

                    published.append(destination)

                    handle.write(
                        p.read_bytes()
                    )

                if sha(destination) != sha(p):

                    raise RuntimeError(
                        f"Report publication mismatch: "
                        f"{destination}"
                    )

        except Exception as exc:

            # Remove only files created by this publication
            # attempt. Historical evidence remains unchanged.

            for destination in published:

                destination.unlink(
                    missing_ok=True
                )

            passed = False

            result[
                "Technical_Validation_Passed"
            ] = False

            result[
                "Ready_For_Script_34C"
            ] = False

            result[
                "Monetary_Precision_Certified"
            ] = False

            result[
                "Execution_Error"
            ] = (
                f"Publication failure: "
                f"{type(exc).__name__}: {exc}"
            )

            summary_path.write_text(

                json.dumps(
                    result,
                    indent=2
                ),

                encoding="utf-8"
            )

            traceback.print_exc()

    # =======================================================================
    # 14. PRINT EXECUTION SUMMARY
    # =======================================================================

    print("\n" + "=" * 75)

    print(
        "MANUFACTURING NUMERICAL PRECISION CERTIFICATION"
    )

    print("=" * 75)

    print(

        json.dumps(
            result,
            indent=2
        )
    )

    print(
        "Archive:",
        ARCH
    )

    print("=" * 75)

    if passed:

        print(
            "SCRIPT 34B COMPLETED SUCCESSFULLY."
        )

        print(
            "Ready for Script 34C."
        )

    else:

        print(
            "SCRIPT 34B FAILED."
        )

        print(
            "Review the archived validation evidence."
        )

        print(
            "Do not proceed using this failed run."
        )

    return passed


# ===========================================================================
# 15. MAIN EXECUTION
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
    c = None

    print("=" * 75)

    print(
        "ENTERPRISE BUSINESS HEALTH INTELLIGENCE"
    )

    print(
        "SCRIPT 34B - MANUFACTURING NUMERICAL "
        "PRECISION CERTIFICATION"
    )

    print("=" * 75)

    print(
        "Script version:",
        SCRIPT_VERSION
    )

    print(
        "Run ID:",
        RUN
    )

    print(
        "Database access: READ ONLY"
    )

    print(
        "Archive:",
        ARCH
    )

    print("=" * 75)

    try:

        # ===================================================================
        # STEP 1 - HISTORICAL EVIDENCE AND DATABASE CONTINUITY
        # ===================================================================

        print(
            "\n[1/5] Evidence and database continuity"
        )

        before = verify_evidence()

        c = sqlite3.connect(

            DATABASES["Production"]
            .resolve()
            .as_uri()
            + "?mode=ro",

            uri=True
        )

        c.execute(
            "PRAGMA query_only=ON"
        )

        require(

            "Integrity check",

            [("ok",)],

            c.execute(
                "PRAGMA integrity_check"
            ).fetchall()
        )

        # ===================================================================
        # STEP 2 - DECIMAL PROFILING
        # ===================================================================

        print(
            "\n[2/5] Decimal profiling "
            "of all numeric columns"
        )

        validate_numeric_profiles(c)

        # ===================================================================
        # STEP 3 - INDEPENDENT MONETARY CONVERSION
        # ===================================================================

        print(
            "\n[3/5] Independent monetary conversion"
        )

        validate_monetary_precision(c)

        # ===================================================================
        # STEP 4 - INDEPENDENT NONMONETARY COMPARISONS
        # ===================================================================

        print(
            "\n[4/5] Independent source quantity "
            "and hours comparisons"
        )

        validate_nonmonetary_precision(c)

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

        # Database cleanup only.
        # No return statement is permitted here.

        if c is not None:

            c.close()

    # =======================================================================
    # STEP 5 - DATABASE PRESERVATION
    # =======================================================================

    # This section is outside the finally block.

    print(
        "\n[5/5] Database preservation"
    )

    try:

        after = database_hashes()

        check(

            "All databases unchanged",

            EXPECTED,

            after
        )

    except Exception as exc:

        error = error or (
            f"{type(exc).__name__}: {exc}"
        )

        traceback.print_exc()

        check(

            "Final hash verification",

            True,

            False
        )

    # =======================================================================
    # FINAL REPORT GENERATION
    # =======================================================================

    # Report generation is deliberately outside finally.

    passed = generate_reports(

        before,

        after,

        error,

        start
    )

    # Correct return statement:
    # Four spaces of indentation, outside finally.

    return 0 if passed else 1


# ===========================================================================
# 16. ENTRY POINT
# ===========================================================================

if __name__ == "__main__":

    with localcontext() as ctx:

        ctx.prec = 50

        raise SystemExit(main())
