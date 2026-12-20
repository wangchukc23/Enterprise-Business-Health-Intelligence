"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
Stage 4.7.5.5A

Script 33B1:
Manufacturing SQL Precision Correction

Purpose:
Correct verified floating-point classification errors
in manufacturing production and capacity SQL views.

No operational database modifications.
No historical benchmark modifications.
"""

from pathlib import Path
from decimal import Decimal
from collections import defaultdict, Counter
from contextlib import closing
from datetime import datetime
import sqlite3
import hashlib
import shutil
import json
import ast
import re
import traceback
import time


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"
ETL = SQL_ROOT / "ETL"
DATABASE = SQL_ROOT / "Database"
DEVELOPMENT = DATABASE / "Development"
BACKUPS = DATABASE / "Backups"

TARGET_SCRIPT = (
    ETL /
    "33B_manufacturing_sql_implementation_preflight.py"
)

FAILED_RUN_ID = "20261211_184631_543783"

FAILED_ARCHIVE = (
    BACKUPS /
    "Manufacturing_SQL_Preflight_Runs" /
    FAILED_RUN_ID
)

FAILED_TEST_DB = (
    FAILED_ARCHIVE /
    "manufacturing_preflight_test.db"
)

EXPECTED_TEST_HASH = (
    "031904c3a3b36ff11f6515f54ac1e45cc"
    "de829e9e3dffcf29eadc18f966a4c31"
).upper()

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    BACKUPS /
    "Manufacturing_SQL_Precision_Correction_Runs" /
    RUN_ID
)

ARCHIVE.mkdir(parents=True, exist_ok=False)

TEST_DB = ARCHIVE / "precision_correction_test.db"

ORIGINAL_BACKUP = (
    ARCHIVE / TARGET_SCRIPT.name
)

CORRECTED_CANDIDATE = (
    ARCHIVE / "corrected_script_33B.py"
)

CERTIFICATE = (
    ARCHIVE / "script_33B1_correction_certificate.json"
)

DATABASES = {
    "Production":
        DATABASE / "enterprise_business_health.db",

    "Finance Development":
        DEVELOPMENT /
        "enterprise_business_health_dev.db",

    "Sales Development":
        DEVELOPMENT /
        "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DEVELOPMENT /
        "enterprise_business_health_procurement_dev.db",

    "Manufacturing Development":
        DEVELOPMENT /
        "enterprise_business_health_manufacturing_dev.db"
}

SCALE = 100
INTEGER_MAX = 9223372036854775807

CONTROLS = []
METRICS = {}

START_TIME = time.perf_counter()


# ============================================================
# 2. VALIDATION UTILITIES
# ============================================================

def heading(title):

    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)


def require(condition, control, details=""):

    passed = bool(condition)

    CONTROLS.append({
        "Control": control,
        "Status": "PASS" if passed else "FAIL",
        "Details": str(details)
    })

    print(
        f"{'PASS' if passed else 'FAIL'}: {control}"
    )

    if details:
        print(f"    {details}")

    if not passed:
        raise RuntimeError(
            f"{control}: {details}"
        )


def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1048576),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def decimal_value(value):

    if value is None:
        return None

    result = Decimal(str(value))

    if not result.is_finite():
        raise ValueError(
            f"Non-finite numeric value: {value}"
        )

    return result


def scaled_integer(value):

    d = decimal_value(value)

    if d is None:
        return None

    scaled = d * SCALE

    if scaled != scaled.to_integral_value():

        raise ValueError(
            f"Value exceeds approved precision: {value}"
        )

    result = int(scaled)

    if abs(result) > INTEGER_MAX:

        raise OverflowError(
            f"Integer overflow: {value}"
        )

    return result


def readonly_connection(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True
    )

    connection.execute(
        "PRAGMA query_only = ON"
    )

    return connection


def no_sidecars(path):

    return all(
        not Path(str(path) + suffix).exists()
        for suffix in (
            "-wal",
            "-shm",
            "-journal"
        )
    )


def database_hashes():

    return {
        name: sha256(path)
        for name, path in DATABASES.items()
    }


def view_columns(connection, name):

    return [
        row[1]
        for row in connection.execute(
            f'PRAGMA table_info("{name}")'
        )
    ]


def view_definition(connection, name):

    row = connection.execute(
        """
        SELECT sql
        FROM sqlite_master
        WHERE type = 'view'
          AND name = ?
        """,
        (name,)
    ).fetchone()

    if row is None:

        raise RuntimeError(
            f"View not found: {name}"
        )

    return row[0]


# ============================================================
# 3. PREREQUISITE VALIDATION
# ============================================================

def validate_prerequisites():

    heading("PREREQUISITE VALIDATION")

    require(
        TARGET_SCRIPT.is_file(),
        "Original Script 33B exists"
    )

    require(
        FAILED_TEST_DB.is_file(),
        "Archived preflight test database exists"
    )

    require(
        sha256(FAILED_TEST_DB) == EXPECTED_TEST_HASH,
        "Archived test database hash verified"
    )

    require(
        no_sidecars(FAILED_TEST_DB),
        "Archived test database has no SQLite sidecars"
    )

    for name, path in DATABASES.items():

        require(
            path.is_file(),
            f"{name}: database exists"
        )

        require(
            no_sidecars(path),
            f"{name}: no SQLite sidecars"
        )

    source = TARGET_SCRIPT.read_text(
        encoding="utf-8-sig"
    )

    ast.parse(source)

    require(
        True,
        "Original Script 33B syntax valid"
    )

    return source


# ============================================================
# 4. EXACT SOURCE PRECISION VALIDATION
# ============================================================

def validate_numeric_precision(connection):

    heading("EXACT SOURCE NUMERIC PRECISION")

    fields = [
        (
            "WorkOrder",
            "PlannedQuantity",
            13668
        ),
        (
            "ProductionCompletionLine",
            "QuantityCompleted",
            17352
        ),
        (
            "WorkCenterCalendar",
            "AvailableHours",
            5900
        ),
        (
            "WorkOrderOperationSchedule",
            "ScheduledHours",
            52004
        )
    ]

    total_values = 0

    for table, column, expected_count in fields:

        records = 0
        missing = 0
        conversion_differences = 0
        maximum_scale = 0
        absolute_integer_total = 0

        exact_total = Decimal("0")
        sqlite_total = 0

        query = f"""
            SELECT
                "{column}",
                CAST(
                    ROUND(
                        CAST("{column}" AS REAL) * 100,
                        0
                    ) AS INTEGER
                )
            FROM "{table}"
        """

        for original, sql_integer in connection.execute(
            query
        ):

            records += 1

            if original is None:

                missing += 1
                continue

            d = decimal_value(original)
            expected_integer = scaled_integer(original)

            maximum_scale = max(
                maximum_scale,
                max(0, -d.as_tuple().exponent)
            )

            if sql_integer != expected_integer:

                conversion_differences += 1

            exact_total += d
            sqlite_total += sql_integer

            absolute_integer_total += abs(
                expected_integer
            )

        require(
            records == expected_count,
            f"{table}.{column}: source population",
            records
        )

        require(
            missing == 0,
            f"{table}.{column}: no missing values",
            missing
        )

        require(
            maximum_scale <= 2,
            f"{table}.{column}: scale supported",
            maximum_scale
        )

        require(
            conversion_differences == 0,
            f"{table}.{column}: exact conversion",
            conversion_differences
        )

        require(
            absolute_integer_total <= INTEGER_MAX,
            f"{table}.{column}: aggregation overflow safe"
        )

        require(
            Decimal(sqlite_total) / SCALE == exact_total,
            f"{table}.{column}: exact total reconciled"
        )

        print("    Exact source total:", exact_total)
        print("    Scaled integer total:", sqlite_total)

        total_values += records

    require(
        total_values == 88924,
        "Total numeric values validated",
        total_values
    )

    METRICS["Numeric_Attributes_Validated"] = 4

    METRICS["Numeric_Values_Validated"] = total_values

    METRICS["Approved_Technical_Scale"] = SCALE

    METRICS["Numeric_Conversion_Differences"] = 0


# ============================================================
# 5. SQL PRECISION CORRECTION
# ============================================================

def replace_once(text, old, new, description):

    pattern = re.escape(old)

    # Permit formatting differences in SQL source.
    pattern = re.sub(
        r"(?:\\\s)+",
        lambda match: r"\s+",
        pattern
    )

    result, count = re.subn(
        pattern,
        lambda match: new,
        text
    )

    require(
        count == 1,
        description,
        f"Occurrences={count}"
    )

    return result


def correct_production_sql(sql):

    heading("PRODUCTION SQL CORRECTION")

    sql = replace_once(
        sql,
        "SUM(QuantityCompleted)",
        """
        SUM(
            CAST(
                ROUND(QuantityCompleted * 100, 0)
                AS INTEGER
            )
        )
        """.strip(),
        "Completion quantities aggregated as integers"
    )

    sql = replace_once(
        sql,
        """
        COALESCE(c.CompletedQuantity, 0)
        AS RecordedCompletedQuantity
        """.strip(),
        """
        COALESCE(c.CompletedQuantity, 0) / 100.0
            AS RecordedCompletedQuantity
        """.strip(),
        "Completed quantity reporting units preserved"
    )

    comparison = (
        "c.CompletedQuantity >= w.PlannedQuantity"
    )

    corrected_comparison = """
        c.CompletedQuantity >= CAST(
            ROUND(w.PlannedQuantity * 100, 0)
            AS INTEGER
        )
    """.strip()

    require(
        sql.count(comparison) == 2,
        "Both production comparison expressions identified"
    )

    sql = sql.replace(
        comparison,
        corrected_comparison
    )

    sql = replace_once(
        sql,
        """
        COALESCE(c.CompletedQuantity, 0)
        / w.PlannedQuantity
        """.strip(),
        """
        COALESCE(c.CompletedQuantity, 0)
        / CAST(
            ROUND(w.PlannedQuantity * 100, 0)
            AS INTEGER
        )
        """.strip(),
        "Production attainment ratio uses scaled totals"
    )

    return sql


def correct_capacity_sql(sql):

    heading("CAPACITY SQL CORRECTION")

    sql = replace_once(
        sql,
        "SUM(CAST(AvailableHours AS REAL))",
        """
        SUM(
            CAST(
                ROUND(
                    CAST(AvailableHours AS REAL) * 100,
                    0
                ) AS INTEGER
            )
        )
        """.strip(),
        "Available hours aggregated as integers"
    )

    sql = replace_once(
        sql,
        "SUM(ScheduledHours)",
        """
        SUM(
            CAST(
                ROUND(ScheduledHours * 100, 0)
                AS INTEGER
            )
        )
        """.strip(),
        "Scheduled hours aggregated as integers"
    )

    # The daily CTE retains exact integer totals.
    # Only the final reporting projection restores units.

    sql = replace_once(
        sql,
        "SELECT *,",
        """
        SELECT
            WorkCenterID,
            CalendarDate,
            CalendarRecords,
            ScheduleRecords,
            AvailableHours / 100.0 AS AvailableHours,
            ScheduledHours / 100.0 AS ScheduledHours,
            WorkCenterConsistent,
            CapacityEligible,
        """.strip(),
        "Capacity output schema and reporting units preserved"
    )

    sql = replace_once(
        sql,
        """
        MAX(
            ScheduledHours - AvailableHours, 0
        )
        """.strip(),
        """
        MAX(
            ScheduledHours - AvailableHours, 0
        ) / 100.0
        """.strip(),
        "Overload hours restored to reporting units"
    )

    # The existing overload comparison now operates
    # on integer totals from the daily CTE.

    require(
        "ScheduledHours > AvailableHours" in sql,
        "Exact integer overload comparison retained"
    )

    return sql


# ============================================================
# 6. IDENTIFY SQL DEFINITIONS IN SCRIPT 33B
# ============================================================

def prepare_corrected_script(source):

    heading("PREPARE CORRECTED SCRIPT 33B")

    tree = ast.parse(source)

    candidates = {
        "production": [],
        "capacity": []
    }

    for node in ast.walk(tree):

        if not isinstance(node, ast.Constant):
            continue

        if not isinstance(node.value, str):
            continue

        value = node.value

        if (
            "WITH completion AS" in value
            and "AS QuantityStatus" in value
            and "AS MeetsPlannedQuantity" in value
        ):

            candidates["production"].append(node)

        if (
            "WITH calendar AS" in value
            and "AS CapacityEligible" in value
            and "AS OverloadHours" in value
        ):

            candidates["capacity"].append(node)

    for name, nodes in candidates.items():

        require(
            len(nodes) == 1,
            f"Unique {name} SQL definition identified",
            len(nodes)
        )

    replacements = []

    for name, nodes in candidates.items():

        node = nodes[0]

        original = node.value

        if name == "production":

            corrected = correct_production_sql(
                original
            )

        else:

            corrected = correct_capacity_sql(
                original
            )

        old_literal = ast.get_source_segment(
            source,
            node
        )

        require(
            old_literal is not None,
            f"{name}: original source segment recovered"
        )

        replacements.append(
            (
                old_literal,
                repr(corrected),
                name
            )
        )

    corrected_source = source

    for old, new, name in replacements:

        require(
            corrected_source.count(old) == 1,
            f"{name}: unique source replacement"
        )

        corrected_source = corrected_source.replace(
            old,
            new,
            1
        )

    ast.parse(corrected_source)

    compile(
        corrected_source,
        str(TARGET_SCRIPT),
        "exec"
    )

    require(
        True,
        "Corrected Script 33B syntax and compilation passed"
    )

    CORRECTED_CANDIDATE.write_text(
        corrected_source,
        encoding="utf-8"
    )

    return corrected_source


# ============================================================
# 7. INDEPENDENT TEST DATABASE
# ============================================================

def create_test_database():

    heading("CREATE ISOLATED CORRECTION TEST DATABASE")

    shutil.copy2(
        FAILED_TEST_DB,
        TEST_DB
    )

    require(
        sha256(TEST_DB) == sha256(FAILED_TEST_DB),
        "Test database copy verified"
    )

    with closing(
        sqlite3.connect(TEST_DB)
    ) as connection:

        production_name = (
            "vw_mfg_production_attainment"
        )

        capacity_name = (
            "vw_mfg_daily_capacity"
        )

        original_columns = {
            name: view_columns(connection, name)
            for name in (
                production_name,
                capacity_name
            )
        }

        original_inventory = {
            row[0]
            for row in connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'view'
                """
            )
        }

        production_sql = correct_production_sql(
            view_definition(
                connection,
                production_name
            )
        )

        capacity_sql = correct_capacity_sql(
            view_definition(
                connection,
                capacity_name
            )
        )

        with connection:

            connection.execute(
                f'DROP VIEW "{production_name}"'
            )

            connection.execute(production_sql)

            connection.execute(
                f'DROP VIEW "{capacity_name}"'
            )

            connection.execute(capacity_sql)

        for name, columns in original_columns.items():

            require(
                view_columns(connection, name) == columns,
                f"{name}: output schema preserved"
            )

        corrected_inventory = {
            row[0]
            for row in connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'view'
                """
            )
        }

        require(
            original_inventory == corrected_inventory,
            "Complete SQL view inventory preserved"
        )

        require(
            len(corrected_inventory) == 72,
            "Enterprise SQL view count",
            len(corrected_inventory)
        )

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchall()

        require(
            integrity == [("ok",)],
            "Corrected test database integrity"
        )

        foreign_keys = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        require(
            len(foreign_keys) == 0,
            "Corrected test database foreign key integrity"
        )


# ============================================================
# 8. EXACT PRODUCTION RECONCILIATION
# ============================================================

def validate_production(connection):

    heading("INDEPENDENT PRODUCTION RECONCILIATION")

    completed = defaultdict(int)
    line_counts = Counter()

    for order_id, item_id, quantity in connection.execute(
        """
        SELECT
            h.WorkOrderID,
            l.ItemID,
            l.QuantityCompleted
        FROM ProductionCompletionLine l
        JOIN ProductionCompletion h
          ON l.ProductionCompletionID =
             h.ProductionCompletionID
        """
    ):

        key = (order_id, item_id)

        completed[key] += scaled_integer(quantity)

        line_counts[key] += 1

    expected = {}

    for order_id, item_id, planned in connection.execute(
        """
        SELECT
            WorkOrderID,
            ItemID,
            PlannedQuantity
        FROM WorkOrder
        """
    ):

        key = (order_id, item_id)

        planned_integer = scaled_integer(planned)

        completed_integer = completed[key]

        count = line_counts[key]

        if (
            planned_integer is None
            or planned_integer <= 0
        ):

            status = "INELIGIBLE"

        elif count == 0:

            status = "NO_COMPLETION"

        elif completed_integer >= planned_integer:

            status = "FULL"

        else:

            status = "PARTIAL"

        expected[order_id] = {
            "Planned": planned_integer,
            "Completed": completed_integer,
            "Lines": count,
            "Status": status,
            "Meets": int(status == "FULL")
        }

    classifications = Counter()

    mismatches = 0
    assessed = 0
    seen = set()

    query = """
        SELECT
            WorkOrderID,
            PlannedQuantity,
            RecordedCompletedQuantity,
            CompletionLineCount,
            QuantityStatus,
            MeetsPlannedQuantity,
            ProductionAttainmentPct
        FROM vw_mfg_production_attainment
    """

    for row in connection.execute(query):

        (
            order_id,
            planned,
            completed_quantity,
            lines,
            status,
            meets,
            percentage
        ) = row

        assessed += 1

        if order_id in seen:

            mismatches += 1

        seen.add(order_id)

        reference = expected[order_id]

        comparisons = [
            scaled_integer(planned)
                == reference["Planned"],

            scaled_integer(completed_quantity)
                == reference["Completed"],

            lines == reference["Lines"],

            status == reference["Status"],

            meets == reference["Meets"]
        ]

        if reference["Planned"] > 0:

            expected_percentage = (
                Decimal(reference["Completed"])
                * 100
                / Decimal(reference["Planned"])
            )

            comparisons.append(
                percentage is not None
                and abs(
                    Decimal(str(percentage))
                    - expected_percentage
                ) <= Decimal("0.000000001")
            )

        if not all(comparisons):

            mismatches += 1

        classifications[status] += 1

    require(
        assessed == 13668,
        "All work orders independently reconciled",
        assessed
    )

    require(
        seen == set(expected),
        "Complete work order key coverage"
    )

    require(
        mismatches == 0,
        "Production row-level mismatches",
        mismatches
    )

    require(
        classifications["FULL"] == 13083,
        "Fully produced orders",
        classifications["FULL"]
    )

    require(
        classifications["PARTIAL"] == 27,
        "Partially produced orders",
        classifications["PARTIAL"]
    )

    require(
        classifications["NO_COMPLETION"] == 558,
        "Orders without completion",
        classifications["NO_COMPLETION"]
    )

    attainment = (
        Decimal(classifications["FULL"])
        * 100
        / Decimal(assessed)
    )

    require(
        abs(
            attainment - Decimal("95.719930")
        ) <= Decimal("0.000001"),
        "Orders meeting planned quantity percentage",
        attainment
    )

    METRICS["Production_Orders_Reconciled"] = assessed

    METRICS["Production_Row_Mismatches"] = mismatches

    METRICS["Fully_Produced_Orders"] = (
        classifications["FULL"]
    )

    METRICS["Partially_Produced_Orders"] = (
        classifications["PARTIAL"]
    )

    METRICS["Orders_With_No_Completion"] = (
        classifications["NO_COMPLETION"]
    )

    METRICS["Production_Attainment_Pct"] = str(
        attainment
    )


# ============================================================
# 9. EXACT CAPACITY RECONCILIATION
# ============================================================

def validate_capacity(connection):

    heading("INDEPENDENT CAPACITY RECONCILIATION")

    available = defaultdict(int)
    scheduled = defaultdict(int)

    calendar_counts = Counter()
    schedule_counts = Counter()

    for center, day, hours in connection.execute(
        """
        SELECT
            WorkCenterID,
            date(CalendarDate),
            AvailableHours
        FROM WorkCenterCalendar
        """
    ):

        key = (center, day)

        available[key] += scaled_integer(hours)

        calendar_counts[key] += 1

    consistency = defaultdict(lambda: 1)

    for center, day, hours, operation_center in (
        connection.execute(
            """
            SELECT
                s.WorkCenterID,
                date(s.ScheduleDate),
                s.ScheduledHours,
                o.WorkCenterID
            FROM WorkOrderOperationSchedule s
            LEFT JOIN WorkOrderOperation o
              ON s.WorkOrderOperationID =
                 o.WorkOrderOperationID
            """
        )
    ):

        key = (center, day)

        scheduled[key] += scaled_integer(hours)

        schedule_counts[key] += 1

        consistency[key] = min(
            consistency[key],
            int(
                operation_center is not None
                and operation_center == center
            )
        )

    expected_keys = (
        set(calendar_counts)
        | set(schedule_counts)
    )

    assessed = 0
    eligible_days = 0
    overloaded_days = 0
    mismatches = 0

    available_total = 0
    scheduled_total = 0
    overload_total = 0

    seen = set()

    query = """
        SELECT
            WorkCenterID,
            CalendarDate,
            CalendarRecords,
            ScheduleRecords,
            AvailableHours,
            ScheduledHours,
            WorkCenterConsistent,
            CapacityEligible,
            ScheduledLoadPct,
            Overloaded,
            OverloadHours
        FROM vw_mfg_daily_capacity
    """

    for row in connection.execute(query):

        (
            center,
            day,
            calendar_records,
            schedule_records,
            sql_available,
            sql_scheduled,
            sql_consistency,
            eligible,
            loading,
            overloaded,
            overload_hours
        ) = row

        assessed += 1

        key = (center, day)

        if key in seen:

            mismatches += 1

        seen.add(key)

        a = (
            available[key]
            if calendar_counts[key] > 0
            else None
        )

        s = scheduled[key]

        expected_eligible = int(
            calendar_counts[key] == 1
            and a is not None
            and a >= 0
            and s >= 0
            and consistency[key] == 1
        )

        expected_overloaded = int(
            expected_eligible == 1
            and s > a
        )

        expected_overload = (
            max(s - a, 0)
            if expected_eligible
            else None
        )

        comparisons = [
            calendar_records == calendar_counts[key],

            schedule_records == schedule_counts[key],

            scaled_integer(sql_available) == a,

            scaled_integer(sql_scheduled) == s,

            sql_consistency == consistency[key],

            eligible == expected_eligible,

            overloaded == expected_overloaded,

            scaled_integer(overload_hours)
                == expected_overload
        ]

        if expected_eligible and a > 0:

            expected_loading = (
                Decimal(s) * 100 / Decimal(a)
            )

            comparisons.append(
                loading is not None
                and abs(
                    Decimal(str(loading))
                    - expected_loading
                ) <= Decimal("0.000000001")
            )

        else:

            comparisons.append(
                loading is None
            )

        if not all(comparisons):

            mismatches += 1

        if expected_eligible:

            eligible_days += 1

            available_total += a
            scheduled_total += s

            overload_total += expected_overload

        overloaded_days += expected_overloaded

    require(
        seen == expected_keys,
        "Complete capacity day key coverage"
    )

    require(
        assessed == 5900,
        "All capacity days independently reconciled",
        assessed
    )

    require(
        mismatches == 0,
        "Capacity row-level mismatches",
        mismatches
    )

    require(
        eligible_days == 5900,
        "Eligible capacity days",
        eligible_days
    )

    require(
        overloaded_days == 6,
        "Overloaded work centre days",
        overloaded_days
    )

    require(
        available_total == 41576074,
        "Available capacity hours reconciled",
        Decimal(available_total) / SCALE
    )

    require(
        scheduled_total == 23476969,
        "Scheduled capacity hours reconciled",
        Decimal(scheduled_total) / SCALE
    )

    capacity_loading = (
        Decimal(scheduled_total)
        * 100
        / Decimal(available_total)
    )

    require(
        abs(
            capacity_loading
            - Decimal("56.467499")
        ) <= Decimal("0.000001"),
        "Scheduled capacity loading percentage",
        capacity_loading
    )

    METRICS["Capacity_Days_Reconciled"] = assessed

    METRICS["Capacity_Row_Mismatches"] = mismatches

    METRICS["Eligible_Capacity_Days"] = eligible_days

    METRICS["Overloaded_Work_Centre_Days"] = (
        overloaded_days
    )

    METRICS["Overload_Hours"] = str(
        Decimal(overload_total) / SCALE
    )

    METRICS["Scheduled_Capacity_Load_Pct"] = str(
        capacity_loading
    )


# ============================================================
# 10. COMPLETE VIEW REGRESSION VALIDATION
# ============================================================

def validate_view_regression():

    heading("COMPLETE MANUFACTURING VIEW REGRESSION")

    with closing(
        readonly_connection(FAILED_TEST_DB)
    ) as original:

        with closing(
            readonly_connection(TEST_DB)
        ) as corrected:

            names = [
                row[0]
                for row in original.execute(
                    """
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'view'
                      AND name LIKE 'vw_mfg_%'
                    ORDER BY name
                    """
                )
            ]

            require(
                len(names) == 24,
                "Manufacturing view inventory",
                len(names)
            )

            total_rows = 0
            total_columns = 0

            for name in names:

                old_columns = view_columns(
                    original,
                    name
                )

                new_columns = view_columns(
                    corrected,
                    name
                )

                require(
                    old_columns == new_columns,
                    f"{name}: column contract preserved"
                )

                old_count = original.execute(
                    f'SELECT COUNT(*) FROM "{name}"'
                ).fetchone()[0]

                new_count = corrected.execute(
                    f'SELECT COUNT(*) FROM "{name}"'
                ).fetchone()[0]

                require(
                    old_count == new_count,
                    f"{name}: row population preserved",
                    new_count
                )

                total_rows += new_count

                total_columns += len(new_columns)

                # Ensure every view can be queried.
                corrected.execute(
                    f'SELECT * FROM "{name}" LIMIT 1'
                ).fetchall()

            require(
                total_rows == 444252,
                "Total manufacturing view rows",
                total_rows
            )

            require(
                total_columns == 273,
                "Total manufacturing output columns",
                total_columns
            )

    METRICS["Manufacturing_Views_Validated"] = 24

    METRICS["Manufacturing_View_Rows"] = total_rows

    METRICS["Manufacturing_Output_Columns"] = (
        total_columns
    )


# ============================================================
# 11. DATABASE PRESERVATION
# ============================================================

def validate_preservation(before):

    heading("OPERATIONAL DATABASE PRESERVATION")

    after = database_hashes()

    for name, path in DATABASES.items():

        require(
            before[name] == after[name],
            f"{name}: database unchanged"
        )

        require(
            no_sidecars(path),
            f"{name}: no SQLite sidecars"
        )

    require(
        sha256(FAILED_TEST_DB) == EXPECTED_TEST_HASH,
        "Original failed-run test database preserved"
    )

    METRICS["Operational_Databases_Preserved"] = 5

    return after


# ============================================================
# 12. CONTROLLED SCRIPT PUBLICATION
# ============================================================

def publish_correction(original_hash):

    heading("CONTROLLED SCRIPT CORRECTION")

    require(
        sha256(TARGET_SCRIPT) == original_hash,
        "Original script unchanged during testing"
    )

    shutil.copy2(
        TARGET_SCRIPT,
        ORIGINAL_BACKUP
    )

    require(
        sha256(ORIGINAL_BACKUP) == original_hash,
        "Original script backup verified"
    )

    candidate_hash = sha256(
        CORRECTED_CANDIDATE
    )

    require(
        candidate_hash != original_hash,
        "Corrected script differs from original"
    )

    temporary_path = TARGET_SCRIPT.with_name(
        TARGET_SCRIPT.name + ".correction.tmp"
    )

    require(
        not temporary_path.exists(),
        "No temporary script collision"
    )

    try:

        shutil.copy2(
            CORRECTED_CANDIDATE,
            temporary_path
        )

        require(
            sha256(temporary_path) == candidate_hash,
            "Temporary corrected script verified"
        )

        temporary_path.replace(TARGET_SCRIPT)

        require(
            sha256(TARGET_SCRIPT) == candidate_hash,
            "Corrected Script 33B published"
        )

        compile(
            TARGET_SCRIPT.read_text(
                encoding="utf-8-sig"
            ),
            str(TARGET_SCRIPT),
            "exec"
        )

        require(
            True,
            "Published script compilation passed"
        )

    except Exception:

        shutil.copy2(
            ORIGINAL_BACKUP,
            TARGET_SCRIPT
        )

        if temporary_path.exists():

            temporary_path.unlink()

        raise

    return candidate_hash


# ============================================================
# 13. MAIN EXECUTION
# ============================================================

def main():

    before = {}
    after = {}

    original_hash = None
    corrected_hash = None

    success = False
    published = False
    error = None

    try:

        heading(
            "MANUFACTURING SQL PRECISION CORRECTION"
        )

        print("Run ID:", RUN_ID)

        print(
            "Previous failed run:",
            FAILED_RUN_ID
        )

        source = validate_prerequisites()

        before = database_hashes()

        original_hash = sha256(
            TARGET_SCRIPT
        )

        with closing(
            readonly_connection(FAILED_TEST_DB)
        ) as connection:

            validate_numeric_precision(
                connection
            )

        prepare_corrected_script(source)

        create_test_database()

        with closing(
            readonly_connection(TEST_DB)
        ) as connection:

            validate_production(connection)

            validate_capacity(connection)

        validate_view_regression()

        after = validate_preservation(before)

        corrected_hash = publish_correction(
            original_hash
        )

        published = True

        after = validate_preservation(before)

        success = True

    except Exception as exc:

        error = str(exc)

        heading("CORRECTION FAILURE")

        traceback.print_exc()

        if published and ORIGINAL_BACKUP.exists():

            shutil.copy2(
                ORIGINAL_BACKUP,
                TARGET_SCRIPT
            )

            published = False

            print(
                "Original Script 33B restored."
            )

        if before:

            after = database_hashes()

    finally:

        passed = sum(
            row["Status"] == "PASS"
            for row in CONTROLS
        )

        failed = sum(
            row["Status"] == "FAIL"
            for row in CONTROLS
        )

        preserved = bool(before) and (
            before == after
        )

        elapsed = round(
            time.perf_counter() - START_TIME,
            2
        )

        certificate = {
            "Run_ID": RUN_ID,

            "Previous_Failed_Run_ID":
                FAILED_RUN_ID,

            "Technical_Validation_Passed":
                success,

            "Validation_Controls_Assessed":
                len(CONTROLS),

            "Validation_Controls_Passed":
                passed,

            "Validation_Controls_Failed":
                failed,

            "Metrics": METRICS,

            "Original_Script_SHA256":
                original_hash,

            "Corrected_Script_SHA256":
                corrected_hash,

            "Database_SHA256_Before":
                before,

            "Database_SHA256_After":
                after,

            "All_Operational_Databases_Unchanged":
                preserved,

            "Historical_Benchmarks_Modified":
                False,

            "Operational_Source_Data_Modifications":
                0,

            "Operational_SQL_Views_Created":
                0,

            "Correction_Published":
                published,

            "Ready_To_Rerun_Script_33B":
                success and published and preserved,

            "Ready_For_Script_33B2":
                False,

            "Manufacturing_KPIs_Certified":
                0,

            "Execution_Time_Seconds":
                elapsed,

            "Error":
                error,

            "Controls":
                CONTROLS
        }

        CERTIFICATE.write_text(
            json.dumps(
                certificate,
                indent=4
            ),
            encoding="utf-8"
        )

        heading(
            "MANUFACTURING PRECISION CORRECTION SUMMARY"
        )

        print("Run ID:", RUN_ID)

        print(
            "Status:",
            "PASSED" if success else "FAILED"
        )

        print(
            "Validation Controls Assessed:",
            len(CONTROLS)
        )

        print(
            "Validation Controls Passed:",
            passed
        )

        print(
            "Validation Controls Failed:",
            failed
        )

        print("\nCORRECTION METRICS")

        for name, value in METRICS.items():

            print(
                name.replace("_", " ") + ":",
                value
            )

        print("\nFINAL TECHNICAL STATUS")

        print(
            "All Operational Databases Unchanged:",
            preserved
        )

        print(
            "Historical Benchmarks Modified:",
            False
        )

        print(
            "Correction Published:",
            published
        )

        print(
            "Ready To Rerun Script 33B:",
            success and published and preserved
        )

        print(
            "Ready For Script 33B2:",
            False
        )

        print(
            "Execution Time Seconds:",
            elapsed
        )

        print(
            "Run Archive:",
            ARCHIVE
        )

        print(
            "Correction Certificate:",
            CERTIFICATE
        )

        if error:

            print(
                "Failure Details:",
                error
            )

        if success:

            print(
                "\nPrecision correction completed successfully."
            )

            print(
                "Script 33B has been corrected."
            )

            print(
                "Full Script 33B preflight must be rerun."
            )

        else:

            print(
                "\nCorrection not approved."
            )

            print(
                "Do not proceed to Script 33B2."
            )

    return success


if __name__ == "__main__":

    raise SystemExit(
        0 if main() else 1
    )