
"""
===========================================================================
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
===========================================================================

Script: 38_inventory_numerical_aggregation_certification.py
Version: 1.0
Department: Inventory and Warehouse Management
Stage: Numerical and Aggregation Certification

Prerequisite:
    Script 37D
    Run ID: 20261212_082651_703102

Execution mode:
    Read-only database access.

Certification scope:
    - Historical evidence continuity
    - Monetary minor-unit precision
    - Source monetary reconciliation
    - Numerical validity
    - Quantity conservation
    - Aggregation reconciliation
    - Analytical grain preservation
    - Rate and denominator validation
    - Database preservation

Excluded from certification:
    - Currency confirmation
    - Actual stock on hand
    - Complete inventory ledger
    - Inventory valuation
    - Inventory turnover
    - Inventory ageing
    - Business KPI approval

===========================================================================
"""

import csv
import hashlib
import json
import math
import sqlite3
import sys
import time
import traceback

from collections import defaultdict
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from pathlib import Path

# =========================================================================
# 01. CONFIGURATION
# =========================================================================

SCRIPT = "38"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_DIR = ROOT / "04_SQL"
DATABASE_DIR = SQL_DIR / "Database"
DEVELOPMENT_DIR = DATABASE_DIR / "Development"
VALIDATION_DIR = SQL_DIR / "Validation"
BACKUP_DIR = DATABASE_DIR / "Backups"

PREVIOUS_RUN_ID = "20261212_082651_703102"

PREVIOUS_ARCHIVE = (
    BACKUP_DIR
    / "Inventory_Production_Promotion_Runs"
    / PREVIOUS_RUN_ID
)

PREVIOUS_SUMMARY_NAME = (
    "731_inventory_production_promotion_summary.json"
)

PREVIOUS_SUMMARY_SHA256 = (
    "0C10EFFB40BD8EBD028C65E6CFD0FD75EFD90D6E68F91A4BC24285B559B796CD"
)

INDEPENDENT_RUN_ID = "20261212_082042_475560"

INDEPENDENT_ARCHIVE = (
    BACKUP_DIR
    / "Inventory_Independent_Aggregation_Validation_Runs"
    / INDEPENDENT_RUN_ID
)

INDEPENDENT_SUMMARY_SHA256 = (
    "42FED6DF187A0407C2988CC27F5441885EF5131FDCB3D0627E286F7AABACC1F0"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

RUN_ARCHIVE = (
    BACKUP_DIR
    / "Inventory_Numerical_Certification_Runs"
    / RUN_ID
)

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
        DEVELOPMENT_DIR / "enterprise_business_health_manufacturing_dev.db",

    "Inventory Development":
        DEVELOPMENT_DIR / "enterprise_business_health_inventory_dev.db",
}

EXPECTED_DATABASE_HASHES = {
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
}

EXPECTED_REPORT_HASHES = {
    "722_inventory_promotion_evidence.csv":
        "C9D876A06C9E287A482822BB6A0F0760DCEF2ABAF3A20A8870E8B08D42817FF2",

    "723_inventory_source_table_preservation.csv":
        "6CA9F35F428606500CBFEF5BD96429D15D86ADEA51236E47346C9AFBE6E60C65",

    "724_inventory_existing_view_preservation.csv":
        "435FF9023D1AC8B1E447FD0FED16CE391FA37245D54108B897955B608332242D",

    "725_inventory_promoted_view_inventory.csv":
        "EEB31533D1390C1442E7C37C185F80CB364E78491926A54052ABA9957C44EEE0",

    "726_inventory_promoted_key_validation.csv":
        "2ED9DBEE171393B7EB5115067B8EC1B3A71DF35D664E3BE53E99BAFEE15B9F60",

    "727_inventory_database_fingerprints.csv":
        "7E44FD846E6954DCFE9CF84EC0FE46FA86F6AB3975DEA95687286855207D6EAE",

    "728_inventory_promotion_governance.csv":
        "B9F53D90588A5E0BFF06807961B762986754D9898AEE63DBFFAF389E39C241D7",

    "729_inventory_promotion_controls.csv":
        "DAF37850719B8380728E104FD7E37A7A634E5C919CF1397575D4F83B9163285B",

    "730_inventory_promotion_events.csv":
        "B2ADD2535321E9C4F4BE4A081005E17BD65274EE9A0156BE1E89A807789166E6",
}

PRODUCTION = DATABASES["Production"]

ZERO = Decimal("0")

QUANTITY_ABSOLUTE_TOLERANCE = Decimal("0.000001")
QUANTITY_RELATIVE_TOLERANCE = Decimal("0.000000000001")
RATE_TOLERANCE = Decimal("0.000000000001")

EXPECTED_INVENTORY_ROWS = 689847
EXPECTED_INVENTORY_COLUMNS = 348
EXPECTED_INVENTORY_CELLS = 10489746

EXPECTED_MONETARY_FIELDS = 10
EXPECTED_MONETARY_COMPARISONS = 313034

FETCH_SIZE = 10000

# Support historical CSV files containing long control values.

field_limit = sys.maxsize

while True:
    try:
        csv.field_size_limit(field_limit)
        break
    except OverflowError:
        field_limit //= 10

# =========================================================================
# 02. REPORT CONFIGURATION
# =========================================================================

REPORT_NAMES = {
    "evidence":
        "732_inventory_numerical_evidence.csv",

    "inventory":
        "733_inventory_numerical_view_inventory.csv",

    "numeric":
        "734_inventory_numeric_field_profile.csv",

    "monetary":
        "735_inventory_monetary_reconciliation.csv",

    "aggregation":
        "736_inventory_aggregation_certification.csv",

    "grain":
        "737_inventory_analytical_grain_certification.csv",

    "exceptions":
        "738_inventory_numerical_exceptions.csv",

    "governance":
        "739_inventory_numerical_standards.csv",

    "databases":
        "740_inventory_database_preservation.csv",

    "controls":
        "741_inventory_numerical_controls.csv",

    "summary":
        "742_inventory_numerical_certification_summary.json",
}

REPORT_FIELDS = {
    "evidence": [
        "Evidence",
        "Expected_SHA256",
        "Actual_SHA256",
        "Status",
    ],

    "inventory": [
        "View",
        "Rows",
        "Columns",
        "Cells",
        "Status",
    ],

    "numeric": [
        "View",
        "Field",
        "Rows",
        "Null_Values",
        "Numeric_Values",
        "Invalid_Values",
        "Negative_Values",
        "Minimum",
        "Maximum",
        "Status",
    ],

    "monetary": [
        "View",
        "Field",
        "Reference",
        "Values_Compared",
        "Null_Values",
        "Noninteger_Values",
        "Differences",
        "Maximum_Absolute_Difference_Minor",
        "Status",
    ],

    "aggregation": [
        "Control",
        "View",
        "Field",
        "Groups_Compared",
        "Differences",
        "Maximum_Absolute_Difference",
        "Status",
    ],

    "grain": [
        "View",
        "Analytical_Key",
        "Rows",
        "Null_Key_Rows",
        "Unique_Keys",
        "Duplicate_Excess_Rows",
        "Status",
    ],

    "exceptions": [
        "Category",
        "Object",
        "Key",
        "Field",
        "Expected",
        "Actual",
        "Description",
    ],

    "governance": [
        "Rule",
        "Status",
        "Description",
    ],

    "databases": [
        "Database",
        "SHA256_Before",
        "SHA256_After",
        "Status",
    ],

    "controls": [
        "Control_ID",
        "Category",
        "Control",
        "Expected",
        "Actual",
        "Status",
    ],
}

REPORTS = {
    name: []
    for name in REPORT_FIELDS
}

CONTROLS = REPORTS["controls"]

# =========================================================================
# 03. GENERAL UTILITIES
# =========================================================================

def sha256_file(path):

    digest = hashlib.sha256()

    with Path(path).open("rb") as handle:

        while True:

            block = handle.read(8 * 1024 * 1024)

            if not block:
                break

            digest.update(block)

    return digest.hexdigest().upper()

def control(name, expected, actual, category="General"):

    passed = expected == actual

    CONTROLS.append({
        "Control_ID": len(CONTROLS) + 1,
        "Category": category,
        "Control": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL",
    })

    return passed

def require(name, expected, actual, category="General"):

    if not control(name, expected, actual, category):

        raise RuntimeError(
            f"{name}: expected {expected!r}, actual {actual!r}"
        )

def failed_controls():

    return [
        row for row in CONTROLS
        if row["Status"] == "FAIL"
    ]

def read_json(path):

    with Path(path).open(
        "r",
        encoding="utf-8-sig"
    ) as handle:

        return json.load(handle)

def read_csv(path):

    with Path(path).open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as handle:

        return list(csv.DictReader(handle))

def write_csv(path, rows, fields):

    with Path(path).open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=fields,
        )

        writer.writeheader()
        writer.writerows(rows)

def write_json(path, data):

    with Path(path).open(
        "w",
        encoding="utf-8"
    ) as handle:

        json.dump(
            data,
            handle,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )

        handle.write("\n")

def qi(value):

    return '"' + str(value).replace('"', '""') + '"'

def decimal_value(value):

    if value is None:
        return None

    if isinstance(value, bool):
        raise ValueError("Boolean is not a numeric measure.")

    result = Decimal(str(value).strip())

    if not result.is_finite():
        raise ValueError("Nonfinite numeric value.")

    return result

def minor_units(value):

    if value is None:
        return None

    return int(
        (decimal_value(value) * Decimal("100"))
        .quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP,
        )
    )

def numeric_equal(expected, actual, mode="quantity"):

    if expected is None or actual is None:
        return expected is None and actual is None

    a = decimal_value(expected)
    b = decimal_value(actual)

    if mode in ("money", "count", "flag"):
        return a == b

    if mode == "rate":
        return abs(a - b) <= RATE_TOLERANCE

    tolerance = max(
        QUANTITY_ABSOLUTE_TOLERANCE,
        QUANTITY_RELATIVE_TOLERANCE
        * max(abs(a), abs(b)),
    )

    return abs(a - b) <= tolerance

def safe_rate(numerator, denominator):

    if denominator == 0:
        return None

    return (
        Decimal(numerator)
        / Decimal(denominator)
    )

def exception(
    category,
    object_name,
    key,
    field,
    expected,
    actual,
    description,
):

    REPORTS["exceptions"].append({
        "Category": category,
        "Object": object_name,
        "Key": repr(key),
        "Field": field,
        "Expected": expected,
        "Actual": actual,
        "Description": description,
    })

def database_hashes():

    return {
        name: sha256_file(path)
        for name, path in DATABASES.items()
    }

def verify_sidecars():

    for name, path in DATABASES.items():

        sidecars = [
            str(Path(str(path) + suffix))

            for suffix in (
                "-wal",
                "-shm",
                "-journal",
            )

            if Path(str(path) + suffix).exists()
        ]

        require(
            f"{name}: no SQLite sidecars",
            [],
            sidecars,
            "Database Safety",
        )

def open_readonly(path):

    connection = sqlite3.connect(
        Path(path).resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=30,
    )

    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA busy_timeout = 30000")

    connection.row_factory = sqlite3.Row

    return connection

def iter_rows(connection, sql):

    cursor = connection.execute(sql)

    while True:

        batch = cursor.fetchmany(FETCH_SIZE)

        if not batch:
            break

        for row in batch:
            yield row

def view_rows(connection, view):

    return iter_rows(
        connection,
        f"SELECT * FROM {qi(view)}",
    )

def columns(connection, view):

    cursor = connection.execute(
        f"SELECT * FROM {qi(view)} LIMIT 0"
    )

    return [
        item[0]
        for item in cursor.description
    ]

def row_count(connection, view):

    return connection.execute(
        f"SELECT COUNT(*) FROM {qi(view)}"
    ).fetchone()[0]

def make_key(row, fields):

    return tuple(
        row[field]
        for field in fields
    )

# =========================================================================
# 04. HISTORICAL EVIDENCE VERIFICATION
# =========================================================================

def verify_file(path, expected_hash):

    require(
        f"Evidence exists: {path.name}",
        True,
        path.is_file(),
        "Historical Evidence",
    )

    actual_hash = sha256_file(path)

    passed = control(
        f"Evidence fingerprint: {path.name}",
        expected_hash,
        actual_hash,
        "Historical Evidence",
    )

    REPORTS["evidence"].append({
        "Evidence": path.name,
        "Expected_SHA256": expected_hash,
        "Actual_SHA256": actual_hash,
        "Status": "PASS" if passed else "FAIL",
    })

    if not passed:
        raise RuntimeError(
            f"Historical fingerprint mismatch: {path}"
        )

def verify_history():

    summary_path = (
        PREVIOUS_ARCHIVE / PREVIOUS_SUMMARY_NAME
    )

    verify_file(
        summary_path,
        PREVIOUS_SUMMARY_SHA256,
    )

    summary = read_json(summary_path)

    expected = {
        "Run_ID": PREVIOUS_RUN_ID,
        "Script": "37D",
        "Script_Version": "1.0",
        "Controls_Assessed": 1512,
        "Controls_Passed": 1512,
        "Controls_Failed": 0,
        "Source_And_Audit_Tables_Preserved": 85,
        "Source_And_Audit_Rows_Preserved": 2270350,
        "Existing_Analytical_Views_Preserved": 72,
        "Inventory_Views_Promoted": 25,
        "Inventory_Analytical_Rows_Promoted": 689847,
        "Inventory_Analytical_Columns_Promoted": 348,
        "Inventory_Analytical_Cells_Promoted": 10489746,
        "Enterprise_Analytical_Views": 97,
        "Enterprise_Analytical_Rows": 2584025,
        "Enterprise_Analytical_Cells": 51672279,
        "Production_Database_Promoted": True,
        "Production_Matches_Validated_Candidate": True,
        "All_Development_Databases_Unchanged": True,
        "Technical_Production_Promotion_Passed": True,
        "Ready_For_Script_38": True,
        "Source_Data_Modifications": 0,
        "Business_KPIs_Certified": 0,
        "Execution_Error": None,
    }

    for field, value in expected.items():

        require(
            f"37D summary: {field}",
            value,
            summary.get(field),
            "Historical Evidence",
        )

    require(
        "37D final database fingerprints",
        EXPECTED_DATABASE_HASHES,
        summary.get("Database_SHA256_After"),
        "Historical Evidence",
    )

    require(
        "37D report manifest",
        EXPECTED_REPORT_HASHES,
        summary.get("Report_SHA256"),
        "Historical Evidence",
    )

    for filename, expected_hash in EXPECTED_REPORT_HASHES.items():

        verify_file(
            PREVIOUS_ARCHIVE / filename,
            expected_hash,
        )

    independent_path = (
        INDEPENDENT_ARCHIVE
        / "721_inventory_consolidated_validation_summary.json"
    )

    verify_file(
        independent_path,
        INDEPENDENT_SUMMARY_SHA256,
    )

    independent = read_json(independent_path)

    for field, expected_value in {
        "Run_ID": INDEPENDENT_RUN_ID,
        "Combined_Controls_Passed": 20615,
        "Combined_Independently_Reconciled_Fields": 348,
        "Combined_Independent_Cell_Comparisons": 10489746,
        "Combined_Independent_Cell_Differences": 0,
        "Combined_Monetary_Fields": 10,
        "Combined_Monetary_Comparisons": 313034,
        "Combined_Monetary_Differences": 0,
        "Combined_Benchmarks_Passed": 41,
        "Technical_Independent_Validation_Passed": True,
    }.items():

        require(
            f"37C2 summary: {field}",
            expected_value,
            independent.get(field),
            "Historical Evidence",
        )

    require(
        "37C2 supporting report count",
        8,
        len(independent["Report_SHA256"]),
        "Historical Evidence",
    )

    for filename, expected_hash in independent["Report_SHA256"].items():

        verify_file(
            INDEPENDENT_ARCHIVE / filename,
            expected_hash,
        )

    return read_csv(
        PREVIOUS_ARCHIVE
        / "725_inventory_promoted_view_inventory.csv"
    )

# =========================================================================
# 05. DATABASE AND ANALYTICAL GRAIN VALIDATION
# =========================================================================

def verify_database_structure(connection):

    integrity = [
        row[0]

        for row in connection.execute(
            "PRAGMA integrity_check"
        )
    ]

    require(
        "Production integrity check",
        ["ok"],
        integrity,
        "Database Integrity",
    )

    fk_violations = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    require(
        "Production foreign key violations",
        0,
        len(fk_violations),
        "Database Integrity",
    )

    tables = connection.execute(
        """
        SELECT COUNT(*)
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        """
    ).fetchone()[0]

    views = connection.execute(
        """
        SELECT COUNT(*)
        FROM sqlite_master
        WHERE type = 'view'
        """
    ).fetchone()[0]

    require(
        "Production source and audit tables",
        85,
        tables,
        "Database Structure",
    )

    require(
        "Production analytical views",
        97,
        views,
        "Database Structure",
    )

def verify_grains(connection, inventory):

    total_rows = 0
    total_columns = 0
    total_cells = 0

    require(
        "Historical inventory view count",
        25,
        len(inventory),
        "Analytical Grain",
    )

    expected_views = {
        record["View"]
        for record in inventory
    }

    actual_views = {
        row[0]

        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
              AND substr(name, 1, 7) = 'vw_inv_'
            """
        )
    }

    require(
        "Inventory view population",
        sorted(expected_views),
        sorted(actual_views),
        "Analytical Grain",
    )

    for record in inventory:

        view = record["View"]

        key = record["Analytical_Key"].split("|")

        expected_rows = int(record["Expected_Rows"])
        expected_columns = int(record["Expected_Columns"])

        actual_rows = row_count(
            connection,
            view,
        )

        actual_columns = len(
            columns(connection, view)
        )

        require(
            f"{view}: row count",
            expected_rows,
            actual_rows,
            "Analytical Grain",
        )

        require(
            f"{view}: column count",
            expected_columns,
            actual_columns,
            "Analytical Grain",
        )

        key_sql = ", ".join(
            qi(field)
            for field in key
        )

        null_sql = " OR ".join(
            f"{qi(field)} IS NULL"
            for field in key
        )

        null_keys = connection.execute(
            f"""
            SELECT COUNT(*)
            FROM {qi(view)}
            WHERE {null_sql}
            """
        ).fetchone()[0]

        unique_keys = connection.execute(
            f"""
            SELECT COUNT(*)
            FROM (
                SELECT {key_sql}
                FROM {qi(view)}
                GROUP BY {key_sql}
            )
            """
        ).fetchone()[0]

        duplicates = actual_rows - unique_keys

        require(
            f"{view}: null analytical keys",
            0,
            null_keys,
            "Analytical Grain",
        )

        require(
            f"{view}: duplicate analytical keys",
            0,
            duplicates,
            "Analytical Grain",
        )

        REPORTS["grain"].append({
            "View": view,
            "Analytical_Key": "|".join(key),
            "Rows": actual_rows,
            "Null_Key_Rows": null_keys,
            "Unique_Keys": unique_keys,
            "Duplicate_Excess_Rows": duplicates,
            "Status": "PASS",
        })

        REPORTS["inventory"].append({
            "View": view,
            "Rows": actual_rows,
            "Columns": actual_columns,
            "Cells": actual_rows * actual_columns,
            "Status": "PASS",
        })

        total_rows += actual_rows
        total_columns += actual_columns
        total_cells += actual_rows * actual_columns

        print(
            f"    {view}: "
            f"{actual_rows:,} rows, "
            f"{actual_columns} columns",
            flush=True,
        )

    require(
        "Inventory total rows",
        EXPECTED_INVENTORY_ROWS,
        total_rows,
        "Analytical Grain",
    )

    require(
        "Inventory total columns",
        EXPECTED_INVENTORY_COLUMNS,
        total_columns,
        "Analytical Grain",
    )

    require(
        "Inventory total cells",
        EXPECTED_INVENTORY_CELLS,
        total_cells,
        "Analytical Grain",
    )

# =========================================================================
# 06. NUMERIC FIELD PROFILING
# =========================================================================

def is_measure(field):

    suffixes = (
        "Quantity",
        "Minor",
        "Rate",
        "Flag",
        "Records",
        "Lines",
        "Groups",
        "Days",
        "Combinations",
    )

    explicit = {
        "IsActive",
        "IsCurrent",
        "DistinctMovementItems",
        "PolicyRecords",
        "ActivePolicyRecords",
        "TargetDaysSupply",
        "RecordsWithApprovalDate",
    }

    return (
        field.endswith(suffixes)
        or field in explicit
    )

def profile_numeric_fields(connection, inventory):

    for record in inventory:

        view = record["View"]

        fields = [
            field
            for field in columns(connection, view)
            if is_measure(field)
        ]

        if not fields:
            continue

        profiles = {
            field: {
                "rows": 0,
                "nulls": 0,
                "valid": 0,
                "invalid": 0,
                "negative": 0,
                "minimum": None,
                "maximum": None,
            }

            for field in fields
        }

        selected = ", ".join(
            qi(field)
            for field in fields
        )

        for row in iter_rows(
            connection,
            f"SELECT {selected} FROM {qi(view)}",
        ):

            for field in fields:

                profile = profiles[field]

                profile["rows"] += 1

                value = row[field]

                if value is None:

                    profile["nulls"] += 1
                    continue

                try:

                    number = decimal_value(value)

                    if not isinstance(value, (int, float)):

                        raise ValueError(
                            "Analytical measure stored as nonnumeric type."
                        )

                    if field.endswith("Minor"):

                        if type(value) is not int:

                            raise ValueError(
                                "Monetary minor units must be integers."
                            )

                    if (
                        field.endswith("Flag")
                        or field in {"IsActive", "IsCurrent"}
                    ):

                        if number not in (0, 1):

                            raise ValueError(
                                "Binary flag outside 0 and 1."
                            )

                    if field.endswith("Rate"):

                        if not ZERO <= number <= Decimal("1"):

                            raise ValueError(
                                "Rate outside valid interval."
                            )

                    if (
                        field.endswith((
                            "Records",
                            "Lines",
                            "Groups",
                            "Combinations",
                        ))
                        or field in {
                            "DistinctMovementItems",
                            "RecordsWithApprovalDate",
                        }
                    ):

                        if (
                            number < ZERO
                            or number != number.to_integral_value()
                        ):

                            raise ValueError(
                                "Invalid nonnegative integer count."
                            )

                    profile["valid"] += 1

                    if number < ZERO:
                        profile["negative"] += 1

                    if (
                        profile["minimum"] is None
                        or number < profile["minimum"]
                    ):

                        profile["minimum"] = number

                    if (
                        profile["maximum"] is None
                        or number > profile["maximum"]
                    ):

                        profile["maximum"] = number

                except (
                    ValueError,
                    TypeError,
                    InvalidOperation,
                ) as error:

                    profile["invalid"] += 1

                    exception(
                        "Numeric Profile",
                        view,
                        profile["rows"],
                        field,
                        "Valid numeric measure",
                        value,
                        str(error),
                    )

        for field, profile in profiles.items():

            passed = control(
                f"{view}.{field}: invalid numeric values",
                0,
                profile["invalid"],
                "Numerical Precision",
            )

            REPORTS["numeric"].append({
                "View": view,
                "Field": field,
                "Rows": profile["rows"],
                "Null_Values": profile["nulls"],
                "Numeric_Values": profile["valid"],
                "Invalid_Values": profile["invalid"],
                "Negative_Values": profile["negative"],
                "Minimum": profile["minimum"],
                "Maximum": profile["maximum"],
                "Status": "PASS" if passed else "FAIL",
            })

# =========================================================================
# 07. MONETARY RECONCILIATION
# =========================================================================

def reconcile_money(
    connection,
    view,
    field,
    key_fields,
    expected_values,
    reference,
):

    actual_keys = set()

    differences = 0
    null_values = 0
    noninteger_values = 0
    compared = 0

    maximum_difference = ZERO

    selected = ", ".join(
        qi(name)
        for name in (*key_fields, field)
    )

    for row in iter_rows(
        connection,
        f"SELECT {selected} FROM {qi(view)}",
    ):

        key = make_key(row, key_fields)

        require_unique = key not in actual_keys

        if not require_unique:

            differences += 1

            exception(
                "Monetary",
                view,
                key,
                field,
                "Unique analytical key",
                "Duplicate key",
                "Duplicate monetary comparison key.",
            )

        actual_keys.add(key)

        actual = row[field]

        compared += 1

        if actual is None:

            null_values += 1

        elif type(actual) is not int:

            noninteger_values += 1

        if key not in expected_values:

            differences += 1

            exception(
                "Monetary",
                view,
                key,
                field,
                "Existing source key",
                actual,
                "Unexpected monetary comparison key.",
            )

            continue

        expected = expected_values[key]

        if not numeric_equal(
            expected,
            actual,
            "money",
        ):

            differences += 1

            exception(
                "Monetary",
                view,
                key,
                field,
                expected,
                actual,
                "Monetary value differs from reference.",
            )

        if expected is not None and actual is not None:

            difference = abs(
                decimal_value(expected)
                - decimal_value(actual)
            )

            maximum_difference = max(
                maximum_difference,
                difference,
            )

    missing_keys = (
        set(expected_values)
        - actual_keys
    )

    differences += len(missing_keys)

    for key in missing_keys:

        exception(
            "Monetary",
            view,
            key,
            field,
            expected_values[key],
            None,
            "Expected monetary key is missing.",
        )

    control(
        f"{view}.{field}: monetary comparison differences",
        0,
        differences,
        "Monetary Precision",
    )

    control(
        f"{view}.{field}: noninteger minor units",
        0,
        noninteger_values,
        "Monetary Precision",
    )

    control(
        f"{view}.{field}: comparison population",
        len(expected_values),
        compared,
        "Monetary Precision",
    )

    REPORTS["monetary"].append({
        "View": view,
        "Field": field,
        "Reference": reference,
        "Values_Compared": compared,
        "Null_Values": null_values,
        "Noninteger_Values": noninteger_values,
        "Differences": differences,
        "Maximum_Absolute_Difference_Minor": maximum_difference,
        "Status": (
            "PASS"
            if differences == 0 and noninteger_values == 0
            else "FAIL"
        ),
    })

def raw_money_map(
    connection,
    table,
    source_key,
    source_field,
):

    result = {}

    sql = (
        f"SELECT {qi(source_key)}, {qi(source_field)} "
        f"FROM {qi(table)}"
    )

    for row in iter_rows(connection, sql):

        key = (row[0],)

        if key in result:

            raise RuntimeError(
                f"Duplicate source monetary key: {table} {key}"
            )

        result[key] = minor_units(row[1])

    return result

def certify_monetary(connection):

    # Item master monetary fields.

    for source_field, target_field in (
        ("StandardCost", "StandardCostMinor"),
        ("ListPrice", "ListPriceMinor"),
    ):

        expected = raw_money_map(
            connection,
            "Item",
            "ItemID",
            source_field,
        )

        reconcile_money(
            connection,
            "vw_inv_item",
            target_field,
            ("ItemID",),
            expected,
            f"Item.{source_field}",
        )

    # Five source movement populations.

    movement_specs = [
        (
            "GoodsReceiptLine",
            "GoodsReceiptLineID",
            "ExtendedStandardCost",
            "vw_inv_goods_receipt_line",
            "PURCHASE_RECEIPT",
        ),

        (
            "ProductionCompletionLine",
            "ProductionCompletionLineID",
            "ExtendedStandardTotalCost",
            "vw_inv_production_receipt",
            "PRODUCTION_RECEIPT",
        ),

        (
            "MaterialIssueLine",
            "MaterialIssueLineID",
            "ExtendedStandardCost",
            "vw_inv_material_issue",
            "MATERIAL_ISSUE",
        ),

        (
            "ShipmentLine",
            "ShipmentLineID",
            "ExtendedStandardCost",
            "vw_inv_shipment",
            "CUSTOMER_SHIPMENT",
        ),

        (
            "SalesReturnLine",
            "SalesReturnLineID",
            "ExtendedStandardCost",
            "vw_inv_sales_return",
            "CUSTOMER_RETURN",
        ),
    ]

    unified_expected = {}

    for (
        table,
        source_key,
        source_field,
        view,
        movement_type,
    ) in movement_specs:

        expected = raw_money_map(
            connection,
            table,
            source_key,
            source_field,
        )

        reconcile_money(
            connection,
            view,
            "RecordedStandardCostMinor",
            ("SourceLineID",),
            expected,
            f"{table}.{source_field}",
        )

        for key, value in expected.items():

            event_key = (
                f"{movement_type}:{key[0]}",
            )

            if event_key in unified_expected:

                raise RuntimeError(
                    f"Duplicate movement event: {event_key}"
                )

            unified_expected[event_key] = value

    # Unified movement monetary reconciliation.

    reconcile_money(
        connection,
        "vw_inv_recorded_movement",
        "RecordedStandardCostMinor",
        ("MovementEventID",),
        unified_expected,
        "Five raw source movement populations",
    )

    # Aggregate source-derived minor units using Python integers.

    monthly = defaultdict(int)
    item_warehouse = defaultdict(int)

    for row in view_rows(
        connection,
        "vw_inv_recorded_movement",
    ):

        source_key = (
            row["MovementEventID"],
        )

        amount = unified_expected[source_key]

        if amount is None:

            raise RuntimeError(
                f"Missing movement monetary value: {source_key}"
            )

        monthly_key = make_key(
            row,
            (
                "MovementMonth",
                "ItemID",
                "WarehouseID",
                "UnitOfMeasure",
                "MovementType",
            ),
        )

        item_warehouse_key = make_key(
            row,
            (
                "ItemID",
                "WarehouseID",
                "UnitOfMeasure",
            ),
        )

        monthly[monthly_key] += amount

        item_warehouse[item_warehouse_key] += amount

    reconcile_money(
        connection,
        "vw_inv_monthly_movement",
        "RecordedStandardCostMinor",
        (
            "MovementMonth",
            "ItemID",
            "WarehouseID",
            "UnitOfMeasure",
            "MovementType",
        ),
        monthly,
        "Source-derived integer minor-unit monthly sums",
    )

    reconcile_money(
        connection,
        "vw_inv_item_warehouse_movement",
        "GrossRecordedMovementCostMinor",
        (
            "ItemID",
            "WarehouseID",
            "UnitOfMeasure",
        ),
        item_warehouse,
        "Source-derived integer minor-unit item/warehouse sums",
    )

    require(
        "Monetary fields certified",
        EXPECTED_MONETARY_FIELDS,
        len(REPORTS["monetary"]),
        "Monetary Precision",
    )

    require(
        "Monetary comparison positions",
        EXPECTED_MONETARY_COMPARISONS,
        sum(
            row["Values_Compared"]
            for row in REPORTS["monetary"]
        ),
        "Monetary Precision",
    )

# =========================================================================
# 08. GENERIC AGGREGATION RECONCILIATION
# =========================================================================

def reconcile_aggregation(
    connection,
    view,
    key_fields,
    expected,
    field_modes,
    label,
):

    actual = {}

    for row in view_rows(connection, view):

        key = make_key(row, key_fields)

        if key in actual:

            raise RuntimeError(
                f"Duplicate aggregation key: {view} {key}"
            )

        actual[key] = {
            field: row[field]
            for field in field_modes
        }

    expected_keys = set(expected)
    actual_keys = set(actual)

    control(
        f"{label}: missing aggregation keys",
        0,
        len(expected_keys - actual_keys),
        "Aggregation",
    )

    control(
        f"{label}: unexpected aggregation keys",
        0,
        len(actual_keys - expected_keys),
        "Aggregation",
    )

    for key in expected_keys - actual_keys:

        exception(
            "Aggregation",
            view,
            key,
            "Analytical_Key",
            "Present",
            "Missing",
            label,
        )

    for key in actual_keys - expected_keys:

        exception(
            "Aggregation",
            view,
            key,
            "Analytical_Key",
            "Absent",
            "Unexpected",
            label,
        )

    shared_keys = expected_keys & actual_keys

    for field, mode in field_modes.items():

        differences = 0

        maximum_difference = ZERO

        for key in shared_keys:

            reference = expected[key][field]
            observed = actual[key][field]

            if not numeric_equal(
                reference,
                observed,
                mode,
            ):

                differences += 1

                exception(
                    "Aggregation",
                    view,
                    key,
                    field,
                    reference,
                    observed,
                    label,
                )

            if reference is not None and observed is not None:

                difference = abs(
                    decimal_value(reference)
                    - decimal_value(observed)
                )

                maximum_difference = max(
                    maximum_difference,
                    difference,
                )

        passed = control(
            f"{label}: {field}",
            0,
            differences,
            "Aggregation",
        )

        REPORTS["aggregation"].append({
            "Control": label,
            "View": view,
            "Field": field,
            "Groups_Compared": len(shared_keys),
            "Differences": differences,
            "Maximum_Absolute_Difference": maximum_difference,
            "Status": "PASS" if passed else "FAIL",
        })

# =========================================================================
# 09. POLICY COVERAGE RECONSTRUCTION
# =========================================================================

def certify_policy_coverage(connection):

    items = list(
        view_rows(connection, "vw_inv_item")
    )

    warehouses = list(
        view_rows(connection, "vw_inv_warehouse")
    )

    policies = defaultdict(
        lambda: [0, 0]
    )

    for row in view_rows(
        connection,
        "vw_inv_policy",
    ):

        key = (
            row["ItemID"],
            row["WarehouseID"],
        )

        policies[key][0] += 1

        policies[key][1] += int(
            row["IsActive"] == 1
        )

    expected = {}

    for item in items:

        for warehouse in warehouses:

            key = (
                item["ItemID"],
                warehouse["WarehouseID"],
            )

            records, active_records = policies[key]

            expected[key] = {
                "PolicyRecords": records,

                "ActivePolicyRecords": active_records,

                "ActivePolicyPresentFlag":
                    int(active_records > 0),

                "ProposedCoverageDenominatorFlag":
                    int(
                        item["IsActive"] == 1
                        and item["PhysicalInventoryCandidateFlag"] == 1
                    ),
            }

    reconcile_aggregation(
        connection,
        "vw_inv_policy_coverage",
        ("ItemID", "WarehouseID"),
        expected,
        {
            "PolicyRecords": "count",
            "ActivePolicyRecords": "count",
            "ActivePolicyPresentFlag": "flag",
            "ProposedCoverageDenominatorFlag": "flag",
        },
        "Policy coverage reconstruction",
    )

# =========================================================================
# 10. WEEKLY FORECAST RECONSTRUCTION
# =========================================================================

def certify_forecast(connection):

    expected = {}

    for row in view_rows(
        connection,
        "vw_inv_demand_forecast",
    ):

        if row["IsCurrent"] != 1:
            continue

        key = make_key(
            row,
            (
                "ItemID",
                "WarehouseID",
                "ForecastWeekStartDate",
                "UnitOfMeasure",
            ),
        )

        target = expected.setdefault(
            key,
            {
                "CurrentForecastRecords": 0,
                "BaselineForecastQuantity": ZERO,
                "ForecastQuantity": ZERO,
                "ForecastAdjustmentQuantity": ZERO,
                "RecordsWithApprovalDate": 0,
            },
        )

        target["CurrentForecastRecords"] += 1

        for field in (
            "BaselineForecastQuantity",
            "ForecastQuantity",
            "ForecastAdjustmentQuantity",
        ):

            target[field] += decimal_value(
                row[field]
            )

        target["RecordsWithApprovalDate"] += int(
            row["ApprovalDateRecordedFlag"] == 1
        )

    reconcile_aggregation(
        connection,
        "vw_inv_forecast_weekly",
        (
            "ItemID",
            "WarehouseID",
            "ForecastWeekStartDate",
            "UnitOfMeasure",
        ),
        expected,
        {
            "CurrentForecastRecords": "count",
            "BaselineForecastQuantity": "quantity",
            "ForecastQuantity": "quantity",
            "ForecastAdjustmentQuantity": "quantity",
            "RecordsWithApprovalDate": "count",
        },
        "Weekly forecast reconstruction",
    )

    require(
        "Current forecast groups",
        66496,
        len(expected),
        "Forecast",
    )

    require(
        "Forecast groups with exactly one current record",
        66496,
        sum(
            row["CurrentForecastRecords"] == 1
            for row in expected.values()
        ),
        "Forecast",
    )

    require(
        "Current forecast records with approval date",
        66493,
        sum(
            row["RecordsWithApprovalDate"]
            for row in expected.values()
        ),
        "Forecast",
    )

# =========================================================================
# 11. MOVEMENT AGGREGATION CERTIFICATION
# =========================================================================

def new_movement_group():

    return {
        "RecordedMovementLines": 0,
        "ProposedEligibleLines": 0,
        "RecordedQuantity": ZERO,
        "RecordedStandardCostMinor": 0,
        "ProposedInboundQuantity": ZERO,
        "ProposedOutboundQuantity": ZERO,
        "RecordedReturnQuantity": ZERO,
    }

def accumulate_movement(target, row):

    target["RecordedMovementLines"] += 1

    target["ProposedEligibleLines"] += int(
        row["ProposedMovementEligibleFlag"] == 1
    )

    for field in (
        "RecordedQuantity",
        "ProposedInboundQuantity",
        "ProposedOutboundQuantity",
        "RecordedReturnQuantity",
    ):

        target[field] += decimal_value(
            row[field]
        )

    target["RecordedStandardCostMinor"] += int(
        row["RecordedStandardCostMinor"]
    )

def certify_movements(connection):

    monthly = defaultdict(
        new_movement_group
    )

    item_warehouse = defaultdict(
        new_movement_group
    )

    source_counts = defaultdict(int)

    excluded = 0
    nonphysical_eligible = 0
    return_inbound = 0
    invalid_direction_quantities = 0

    total_lines = 0

    for row in view_rows(
        connection,
        "vw_inv_recorded_movement",
    ):

        total_lines += 1

        movement_type = row["MovementType"]

        source_counts[movement_type] += 1

        eligible = (
            row["ProposedMovementEligibleFlag"] == 1
        )

        physical = (
            row["PhysicalInventoryCandidateFlag"] == 1
        )

        if not eligible:
            excluded += 1

        if eligible and not physical:
            nonphysical_eligible += 1

        quantity = decimal_value(
            row["RecordedQuantity"]
        )

        direction = row["MovementDirection"]

        expected_inbound = (
            quantity
            if eligible and direction == "INBOUND"
            else ZERO
        )

        expected_outbound = (
            quantity
            if eligible and direction == "OUTBOUND"
            else ZERO
        )

        expected_return = (
            quantity
            if eligible and direction == "RETURN_UNCONFIRMED"
            else ZERO
        )

        for field, expected in (
            ("ProposedInboundQuantity", expected_inbound),
            ("ProposedOutboundQuantity", expected_outbound),
            ("RecordedReturnQuantity", expected_return),
        ):

            if not numeric_equal(
                expected,
                row[field],
            ):

                invalid_direction_quantities += 1

                exception(
                    "Movement",
                    "vw_inv_recorded_movement",
                    row["MovementEventID"],
                    field,
                    expected,
                    row[field],
                    "Direction and eligibility mismatch.",
                )

        if (
            movement_type == "CUSTOMER_RETURN"
            and decimal_value(
                row["ProposedInboundQuantity"]
            ) != ZERO
        ):

            return_inbound += 1

        monthly_key = make_key(
            row,
            (
                "MovementMonth",
                "ItemID",
                "WarehouseID",
                "UnitOfMeasure",
                "MovementType",
            ),
        )

        item_key = make_key(
            row,
            (
                "ItemID",
                "WarehouseID",
                "UnitOfMeasure",
            ),
        )

        accumulate_movement(
            monthly[monthly_key],
            row,
        )

        accumulate_movement(
            item_warehouse[item_key],
            row,
        )

    expected_counts = {
        "PURCHASE_RECEIPT": 29597,
        "PRODUCTION_RECEIPT": 17352,
        "MATERIAL_ISSUE": 70126,
        "CUSTOMER_SHIPMENT": 27503,
        "CUSTOMER_RETURN": 637,
    }

    require(
        "Movement source populations",
        expected_counts,
        dict(source_counts),
        "Movement Conservation",
    )

    require(
        "Unified recorded movement lines",
        145215,
        total_lines,
        "Movement Conservation",
    )

    require(
        "Documented movement exclusions",
        6,
        excluded,
        "Movement Conservation",
    )

    require(
        "Nonphysical eligible movement lines",
        0,
        nonphysical_eligible,
        "Movement Conservation",
    )

    require(
        "Customer returns treated as inbound",
        0,
        return_inbound,
        "Movement Conservation",
    )

    require(
        "Invalid movement direction quantities",
        0,
        invalid_direction_quantities,
        "Movement Conservation",
    )

    reconcile_aggregation(
        connection,
        "vw_inv_monthly_movement",
        (
            "MovementMonth",
            "ItemID",
            "WarehouseID",
            "UnitOfMeasure",
            "MovementType",
        ),
        monthly,
        {
            "RecordedMovementLines": "count",
            "ProposedEligibleLines": "count",
            "RecordedQuantity": "quantity",
            "RecordedStandardCostMinor": "money",
            "ProposedInboundQuantity": "quantity",
            "ProposedOutboundQuantity": "quantity",
            "RecordedReturnQuantity": "quantity",
        },
        "Monthly movement conservation",
    )

    for target in item_warehouse.values():

        target["RecordedNetFlowExcludingReturns"] = (
            target["ProposedInboundQuantity"]
            - target["ProposedOutboundQuantity"]
        )

        target["GrossRecordedMovementCostMinor"] = (
            target["RecordedStandardCostMinor"]
        )

    reconcile_aggregation(
        connection,
        "vw_inv_item_warehouse_movement",
        (
            "ItemID",
            "WarehouseID",
            "UnitOfMeasure",
        ),
        item_warehouse,
        {
            "RecordedMovementLines": "count",
            "ProposedEligibleLines": "count",
            "ProposedInboundQuantity": "quantity",
            "ProposedOutboundQuantity": "quantity",
            "RecordedReturnQuantity": "quantity",
            "RecordedNetFlowExcludingReturns": "quantity",
            "GrossRecordedMovementCostMinor": "money",
        },
        "Item and warehouse movement conservation",
    )

    # Reaggregate monthly results by identical item, warehouse and UOM.
    # No quantity is summed across incompatible items or UOMs.

    monthly_rollup = defaultdict(
        new_movement_group
    )

    for key, values in monthly.items():

        item_key = (
            key[1],
            key[2],
            key[3],
        )

        for field, value in values.items():

            monthly_rollup[item_key][field] += value

    require(
        "Movement conservation key population",
        set(item_warehouse),
        set(monthly_rollup),
        "Movement Conservation",
    )

    differences = 0

    for key, values in monthly_rollup.items():

        for field, expected in values.items():

            mode = (
                "money"
                if field.endswith("Minor")
                else "count"
                if field.endswith("Lines")
                else "quantity"
            )

            if not numeric_equal(
                expected,
                item_warehouse[key][field],
                mode,
            ):

                differences += 1

    require(
        "Cross-grain movement conservation differences",
        0,
        differences,
        "Movement Conservation",
    )

# =========================================================================
# 12. PLANNING PERFORMANCE RECONSTRUCTION
# =========================================================================

def new_planning_group():

    return {
        "ForecastGroups": 0,
        "ForecastQuantity": None,
        "RecommendationRecords": 0,
        "ConvertedRecords": 0,
        "ExpediteRecords": 0,
        "NegativeProjectionRecords": 0,
    }

def certify_planning(connection):

    expected = defaultdict(
        new_planning_group
    )

    for row in view_rows(
        connection,
        "vw_inv_forecast_weekly",
    ):

        key = (
            row["ItemID"],
            row["WarehouseID"],
            row["ForecastWeekStartDate"],
            row["UnitOfMeasure"],
        )

        target = expected[key]

        target["ForecastGroups"] += 1

        quantity = decimal_value(
            row["ForecastQuantity"]
        )

        if quantity is not None:

            target["ForecastQuantity"] = (
                (target["ForecastQuantity"] or ZERO)
                + quantity
            )

    for row in view_rows(
        connection,
        "vw_inv_supply_recommendation",
    ):

        key = (
            row["ItemID"],
            row["WarehouseID"],
            row["BucketWeekStartDate"],
            row["UnitOfMeasure"],
        )

        target = expected[key]

        target["RecommendationRecords"] += 1

        target["ConvertedRecords"] += int(
            row["RecordedConvertedFlag"] == 1
        )

        target["ExpediteRecords"] += int(
            row["ExpediteFlag"] == 1
        )

        projection = decimal_value(
            row["ProjectedAvailableQuantity"]
        )

        target["NegativeProjectionRecords"] += int(
            projection is not None
            and projection < ZERO
        )

    for target in expected.values():

        target["RecordedConversionRate"] = safe_rate(
            target["ConvertedRecords"],
            target["RecommendationRecords"],
        )

    reconcile_aggregation(
        connection,
        "vw_inv_planning_performance",
        (
            "ItemID",
            "WarehouseID",
            "PlanningWeek",
            "UnitOfMeasure",
        ),
        expected,
        {
            "ForecastGroups": "count",
            "ForecastQuantity": "quantity",
            "RecommendationRecords": "count",
            "ConvertedRecords": "count",
            "ExpediteRecords": "count",
            "NegativeProjectionRecords": "count",
            "RecordedConversionRate": "rate",
        },
        "Planning performance reconstruction",
    )

    require(
        "Planning forecast groups conserved",
        66496,
        sum(
            row["ForecastGroups"]
            for row in expected.values()
        ),
        "Planning Conservation",
    )

    require(
        "Planning recommendations conserved",
        18732,
        sum(
            row["RecommendationRecords"]
            for row in expected.values()
        ),
        "Planning Conservation",
    )

    require(
        "Recorded conversions conserved",
        17583,
        sum(
            row["ConvertedRecords"]
            for row in expected.values()
        ),
        "Planning Conservation",
    )

    require(
        "Expedite recommendations conserved",
        11412,
        sum(
            row["ExpediteRecords"]
            for row in expected.values()
        ),
        "Planning Conservation",
    )

# =========================================================================
# 13. PERFORMANCE VIEW RECONSTRUCTION
# =========================================================================

def new_performance_group():

    return {
        "MovementLines": 0,
        "ProposedEligibleLines": 0,
        "InboundLines": 0,
        "OutboundLines": 0,
        "ReturnLines": 0,
        "ForecastGroups": 0,
        "ForecastQuantity": None,
        "RecommendationRecords": 0,
        "ConvertedRecords": 0,
        "ExpediteRecords": 0,
        "NegativeProjectionRecords": 0,
        "ProposedInboundQuantity": ZERO,
        "ProposedOutboundQuantity": ZERO,
        "RecordedReturnQuantity": ZERO,
        "CandidateCoverageCombinations": 0,
        "CoveredCandidateCombinations": 0,
        "MovementItems": set(),
    }

def add_performance_movement(target, row):

    target["MovementLines"] += 1

    target["ProposedEligibleLines"] += int(
        row["ProposedMovementEligibleFlag"] == 1
    )

    direction = row["MovementDirection"]

    target["InboundLines"] += int(
        direction == "INBOUND"
    )

    target["OutboundLines"] += int(
        direction == "OUTBOUND"
    )

    target["ReturnLines"] += int(
        direction == "RETURN_UNCONFIRMED"
    )

    target["MovementItems"].add(
        row["ItemID"]
    )

def add_performance_forecast(target, row):

    target["ForecastGroups"] += 1

def add_performance_recommendation(target, row):

    target["RecommendationRecords"] += 1

    target["ConvertedRecords"] += int(
        row["RecordedConvertedFlag"] == 1
    )

    target["ExpediteRecords"] += int(
        row["ExpediteFlag"] == 1
    )

    projection = decimal_value(
        row["ProjectedAvailableQuantity"]
    )

    target["NegativeProjectionRecords"] += int(
        projection is not None
        and projection < ZERO
    )

def certify_performance(connection):

    warehouse = defaultdict(
        new_performance_group
    )

    item = defaultdict(
        new_performance_group
    )

    month = defaultdict(
        new_performance_group
    )

    item_uom = {}

    for row in view_rows(
        connection,
        "vw_inv_item",
    ):

        key = (row["ItemID"],)

        item[key]

        item_uom[row["ItemID"]] = row["UnitOfMeasure"]

    for row in view_rows(
        connection,
        "vw_inv_warehouse",
    ):

        warehouse[(row["WarehouseID"],)]

    uom_differences = 0

    for row in view_rows(
        connection,
        "vw_inv_recorded_movement",
    ):

        warehouse_key = (row["WarehouseID"],)
        item_key = (row["ItemID"],)
        month_key = (row["MovementMonth"],)

        add_performance_movement(
            warehouse[warehouse_key],
            row,
        )

        add_performance_movement(
            item[item_key],
            row,
        )

        add_performance_movement(
            month[month_key],
            row,
        )

        if row["UnitOfMeasure"] != item_uom.get(
            row["ItemID"]
        ):

            uom_differences += 1

        # Quantities are accumulated only at individual item grain.

        for field in (
            "ProposedInboundQuantity",
            "ProposedOutboundQuantity",
            "RecordedReturnQuantity",
        ):

            item[item_key][field] += decimal_value(
                row[field]
            )

    for row in view_rows(
        connection,
        "vw_inv_forecast_weekly",
    ):

        item_key = (row["ItemID"],)

        month_key = (
            row["ForecastWeekStartDate"][:7],
        )

        add_performance_forecast(
            item[item_key],
            row,
        )

        add_performance_forecast(
            month[month_key],
            row,
        )

        if row["UnitOfMeasure"] != item_uom.get(
            row["ItemID"]
        ):

            uom_differences += 1

        quantity = decimal_value(
            row["ForecastQuantity"]
        )

        if quantity is not None:

            item[item_key]["ForecastQuantity"] = (
                (item[item_key]["ForecastQuantity"] or ZERO)
                + quantity
            )

    for row in view_rows(
        connection,
        "vw_inv_supply_recommendation",
    ):

        item_key = (row["ItemID"],)

        month_key = (
            row["BucketWeekStartDate"][:7],
        )

        add_performance_recommendation(
            item[item_key],
            row,
        )

        add_performance_recommendation(
            month[month_key],
            row,
        )

        if row["UnitOfMeasure"] != item_uom.get(
            row["ItemID"]
        ):

            uom_differences += 1

    require(
        "Item unit-of-measure mismatches",
        0,
        uom_differences,
        "Quantity Governance",
    )

    for row in view_rows(
        connection,
        "vw_inv_policy_coverage",
    ):

        target = warehouse[
            (row["WarehouseID"],)
        ]

        candidate = (
            row["ProposedCoverageDenominatorFlag"] == 1
        )

        covered = (
            row["ActivePolicyPresentFlag"] == 1
        )

        target["CandidateCoverageCombinations"] += int(
            candidate
        )

        target["CoveredCandidateCombinations"] += int(
            candidate and covered
        )

    for target in warehouse.values():

        target["DistinctMovementItems"] = len(
            target["MovementItems"]
        )

        target["ProposedPolicyCoverageRate"] = safe_rate(
            target["CoveredCandidateCombinations"],
            target["CandidateCoverageCombinations"],
        )

    for target in month.values():

        target["RecordedConversionRate"] = safe_rate(
            target["ConvertedRecords"],
            target["RecommendationRecords"],
        )

    reconcile_aggregation(
        connection,
        "vw_inv_warehouse_performance",
        ("WarehouseID",),
        warehouse,
        {
            "MovementLines": "count",
            "DistinctMovementItems": "count",
            "ProposedEligibleLines": "count",
            "InboundLines": "count",
            "OutboundLines": "count",
            "ReturnLines": "count",
            "CandidateCoverageCombinations": "count",
            "CoveredCandidateCombinations": "count",
            "ProposedPolicyCoverageRate": "rate",
        },
        "Warehouse performance reconstruction",
    )

    reconcile_aggregation(
        connection,
        "vw_inv_item_performance",
        ("ItemID",),
        item,
        {
            "MovementLines": "count",
            "ProposedInboundQuantity": "quantity",
            "ProposedOutboundQuantity": "quantity",
            "RecordedReturnQuantity": "quantity",
            "ForecastGroups": "count",
            "ForecastQuantity": "quantity",
            "RecommendationRecords": "count",
            "ConvertedRecords": "count",
            "NegativeProjectionRecords": "count",
        },
        "Item performance reconstruction",
    )

    reconcile_aggregation(
        connection,
        "vw_inv_monthly_performance",
        ("ReportingMonth",),
        month,
        {
            "MovementLines": "count",
            "ProposedEligibleLines": "count",
            "InboundLines": "count",
            "OutboundLines": "count",
            "ReturnLines": "count",
            "ForecastGroups": "count",
            "RecommendationRecords": "count",
            "ConvertedRecords": "count",
            "ExpediteRecords": "count",
            "NegativeProjectionRecords": "count",
            "RecordedConversionRate": "rate",
        },
        "Monthly performance reconstruction",
    )

    for label, groups in (
        ("Warehouse", warehouse),
        ("Item", item),
        ("Month", month),
    ):

        require(
            f"{label}: movement lines conserved",
            145215,
            sum(
                row["MovementLines"]
                for row in groups.values()
            ),
            "Performance Conservation",
        )

# =========================================================================
# 14. DERIVED NUMERICAL MEASURE VALIDATION
# =========================================================================

def certify_derived_measures(connection):

    differences = 0
    comparisons = 0

    def compare(view, key, field, expected, actual, mode):

        nonlocal differences
        nonlocal comparisons

        comparisons += 1

        if not numeric_equal(
            expected,
            actual,
            mode,
        ):

            differences += 1

            exception(
                "Derived Measure",
                view,
                key,
                field,
                expected,
                actual,
                "Independent formula mismatch.",
            )

    for row in view_rows(
        connection,
        "vw_inv_demand_forecast",
    ):

        baseline = decimal_value(
            row["BaselineForecastQuantity"]
        )

        forecast = decimal_value(
            row["ForecastQuantity"]
        )

        expected = (
            forecast - baseline

            if forecast is not None
            and baseline is not None

            else None
        )

        compare(
            "vw_inv_demand_forecast",
            row["DemandForecastID"],
            "ForecastAdjustmentQuantity",
            expected,
            row["ForecastAdjustmentQuantity"],
            "quantity",
        )

    for row in view_rows(
        connection,
        "vw_inv_projected_shortage",
    ):

        projection = decimal_value(
            row["ProjectedAvailableQuantity"]
        )

        requirement = decimal_value(
            row["NetRequirementQuantity"]
        )

        shortage = (
            max(ZERO, -projection)
            if projection is not None
            else None
        )

        compare(
            "vw_inv_projected_shortage",
            row["SupplyPlanRecommendationID"],
            "ProjectedShortageQuantity",
            shortage,
            row["ProjectedShortageQuantity"],
            "quantity",
        )

        compare(
            "vw_inv_projected_shortage",
            row["SupplyPlanRecommendationID"],
            "NegativeProjectedAvailabilityFlag",
            int(
                projection is not None
                and projection < ZERO
            ),
            row["NegativeProjectedAvailabilityFlag"],
            "flag",
        )

        compare(
            "vw_inv_projected_shortage",
            row["SupplyPlanRecommendationID"],
            "PositiveNetRequirementFlag",
            int(
                requirement is not None
                and requirement > ZERO
            ),
            row["PositiveNetRequirementFlag"],
            "flag",
        )

    require(
        "Derived numerical formula differences",
        0,
        differences,
        "Derived Measures",
    )

    return comparisons

# =========================================================================
# 15. GOVERNANCE STANDARDS
# =========================================================================

def prepare_governance():

    standards = [
        (
            "Monetary representation",
            "REQUIRED",
            "Certified monetary fields use integer minor units.",
        ),

        (
            "Monetary conversion",
            "REQUIRED",
            "Decimal conversion uses ROUND_HALF_UP to two decimal places.",
        ),

        (
            "Monetary aggregation",
            "REQUIRED",
            "Aggregate integer minor units without floating-point summation.",
        ),

        (
            "Monetary equality",
            "EXACT",
            "Zero minor-unit difference is permitted.",
        ),

        (
            "Quantity tolerance",
            "DEFINED",
            "Maximum of 0.000001 absolute or 0.000000000001 relative.",
        ),

        (
            "Rate tolerance",
            "DEFINED",
            "Absolute numerical tolerance of 0.000000000001.",
        ),

        (
            "Count equality",
            "EXACT",
            "Counts and binary flags must reconcile exactly.",
        ),

        (
            "Quantity aggregation",
            "RESTRICTED",
            "Do not combine incompatible items or units of measure.",
        ),

        (
            "Null handling",
            "REQUIRED",
            "Missing values remain distinct from numerical zero.",
        ),

        (
            "Zero denominator",
            "REQUIRED",
            "Undefined rates must remain NULL.",
        ),

        (
            "Analytical grain",
            "REQUIRED",
            "Analytical keys must be unique and nonnull.",
        ),

        (
            "Forecast selection",
            "TECHNICAL_ONLY",
            "Current forecast selection is not business approval.",
        ),

        (
            "Movement eligibility",
            "TECHNICAL_ONLY",
            "Proposed movement eligibility is not business certification.",
        ),

        (
            "Movement exclusions",
            "DOCUMENTED",
            "Six nonphysical movement exclusions remain documented.",
        ),

        (
            "Effective policy gaps",
            "DOCUMENTED",
            "589 recommendations lack an effective policy match.",
        ),

        (
            "Inactive policy matches",
            "DOCUMENTED",
            "35 recommendations match inactive effective policies.",
        ),

        (
            "Currency",
            "UNCONFIRMED",
            "Do not assume the currency of monetary values.",
        ),

        (
            "Actual stock on hand",
            "UNCONFIRMED",
            "Recorded net flow is not an actual inventory balance.",
        ),

        (
            "Complete inventory ledger",
            "UNCONFIRMED",
            "Opening balances and complete movement coverage are unavailable.",
        ),

        (
            "Inventory valuation",
            "NOT_APPROVED",
            "Recorded movement costs are not certified inventory valuation.",
        ),

        (
            "Inventory turnover",
            "NOT_CERTIFIED",
            "Actual average inventory balances are unavailable.",
        ),

        (
            "Inventory ageing",
            "NOT_CERTIFIED",
            "Complete inventory balance and lot history is unavailable.",
        ),

        (
            "Customer return disposition",
            "UNCONFIRMED",
            "Customer returns must not automatically be treated as restocked.",
        ),

        (
            "Business KPI certification",
            "PENDING",
            "Technical numerical certification does not establish business approval.",
        ),

        (
            "Database modification",
            "PROHIBITED",
            "All six database fingerprints must remain unchanged.",
        ),
    ]

    for rule, status, description in standards:

        REPORTS["governance"].append({
            "Rule": rule,
            "Status": status,
            "Description": description,
        })

# =========================================================================
# 16. REPORT GENERATION
# =========================================================================

def write_reports():

    hashes = {}

    for name, fields in REPORT_FIELDS.items():

        path = RUN_ARCHIVE / REPORT_NAMES[name]

        write_csv(
            path,
            REPORTS[name],
            fields,
        )

        hashes[path.name] = sha256_file(path)

    return hashes

def publish_reports():

    import shutil
    import os

    VALIDATION_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    published = []

    try:

        for filename in REPORT_NAMES.values():

            source = RUN_ARCHIVE / filename

            destination = (
                VALIDATION_DIR
                / f"{RUN_ID}_{filename}"
            )

            if destination.exists():

                raise FileExistsError(destination)

            temporary = destination.with_suffix(
                destination.suffix + ".tmp"
            )

            try:

                shutil.copy2(
                    source,
                    temporary,
                )

                if sha256_file(source) != sha256_file(temporary):

                    raise RuntimeError(
                        f"Publication fingerprint mismatch: {filename}"
                    )

                os.replace(
                    temporary,
                    destination,
                )

                published.append(destination)

            finally:

                if temporary.exists():
                    temporary.unlink()

    except Exception:

        for path in published:

            if path.exists():
                path.unlink()

        raise

# =========================================================================
# 17. MAIN EXECUTION
# =========================================================================

def main():

    started = time.perf_counter()

    before = {}
    after = {}

    connection = None

    execution_error = None

    monetary_completed = False
    aggregation_completed = False
    profiling_completed = False
    grain_completed = False

    derived_comparisons = 0

    RUN_ARCHIVE.mkdir(
        parents=True,
        exist_ok=False,
    )

    prepare_governance()

    print("=" * 75)
    print("INVENTORY NUMERICAL AND AGGREGATION CERTIFICATION")
    print("=" * 75)
    print("Script:", SCRIPT)
    print("Version:", VERSION)
    print("Run ID:", RUN_ID)
    print("Previous promotion run:", PREVIOUS_RUN_ID)

    try:

        print("\n[1/13] Verifying six database fingerprints")

        before.update(
            database_hashes()
        )

        for name, expected in EXPECTED_DATABASE_HASHES.items():

            require(
                f"{name}: initial fingerprint",
                expected,
                before[name],
                "Database Preservation",
            )

        verify_sidecars()

        print("\n[2/13] Verifying historical evidence")

        inventory = verify_history()

        print("\n[3/13] Opening read-only production database")

        connection = open_readonly(
            PRODUCTION
        )

        verify_database_structure(
            connection
        )

        print("\n[4/13] Validating 25 analytical grains")

        verify_grains(
            connection,
            inventory,
        )

        grain_completed = True

        print("\n[5/13] Profiling numerical fields")

        profile_numeric_fields(
            connection,
            inventory,
        )

        profiling_completed = True

        print("\n[6/13] Reconciling monetary minor units")

        certify_monetary(
            connection
        )

        monetary_completed = True

        print("\n[7/13] Reconstructing policy coverage")

        certify_policy_coverage(
            connection
        )

        print("\n[8/13] Reconstructing weekly forecasts")

        certify_forecast(
            connection
        )

        print("\n[9/13] Certifying movement conservation")

        certify_movements(
            connection
        )

        print("\n[10/13] Certifying planning performance")

        certify_planning(
            connection
        )

        print("\n[11/13] Certifying performance aggregations")

        certify_performance(
            connection
        )

        aggregation_completed = True

        print("\n[12/13] Validating derived numerical measures")

        derived_comparisons = certify_derived_measures(
            connection
        )

    except BaseException as error:

        execution_error = (
            f"{type(error).__name__}: {error}"
        )

        control(
            "Execution completed without error",
            True,
            False,
            "Execution",
        )

        traceback.print_exc()

    finally:

        if connection is not None:
            connection.close()

    print("\n[13/13] Verifying database preservation")

    try:

        verify_sidecars()

        after.update(
            database_hashes()
        )

        for name in DATABASES:

            passed = control(
                f"{name}: database unchanged",
                before.get(name),
                after.get(name),
                "Database Preservation",
            )

            REPORTS["databases"].append({
                "Database": name,
                "SHA256_Before": before.get(name),
                "SHA256_After": after.get(name),
                "Status": "PASS" if passed else "FAIL",
            })

    except BaseException as error:

        if execution_error is None:

            execution_error = (
                f"{type(error).__name__}: {error}"
            )

        control(
            "Final database preservation verification",
            True,
            False,
            "Database Preservation",
        )

    monetary_differences = sum(
        row["Differences"]
        for row in REPORTS["monetary"]
    )

    noninteger_values = sum(
        row["Noninteger_Values"]
        for row in REPORTS["monetary"]
    )

    aggregation_differences = sum(
        row["Differences"]
        for row in REPORTS["aggregation"]
    )

    numeric_invalid = sum(
        row["Invalid_Values"]
        for row in REPORTS["numeric"]
    )

    all_databases_unchanged = (
        len(before) == 6
        and len(after) == 6
        and before == after
        and after == EXPECTED_DATABASE_HASHES
    )

    monetary_passed = (
        monetary_completed
        and len(REPORTS["monetary"]) == 10
        and sum(
            row["Values_Compared"]
            for row in REPORTS["monetary"]
        ) == EXPECTED_MONETARY_COMPARISONS
        and monetary_differences == 0
        and noninteger_values == 0
        and all(
            row["Status"] == "PASS"
            for row in CONTROLS
            if row["Category"] == "Monetary Precision"
        )
    )

    aggregation_passed = (
        aggregation_completed
        and len({
            row["View"]
            for row in REPORTS["aggregation"]
        }) == 8
        and aggregation_differences == 0
        and all(
            row["Status"] == "PASS"
            for row in CONTROLS

            if row["Category"] in {
                "Aggregation",
                "Movement Conservation",
                "Planning Conservation",
                "Performance Conservation",
                "Forecast",
                "Quantity Governance",
            }
        )
    )

    numeric_passed = (
        profiling_completed
        and numeric_invalid == 0
    )

    control(
        "Full monetary precision certification",
        True,
        monetary_passed,
        "Certification",
    )

    control(
        "Final aggregation certification",
        True,
        aggregation_passed,
        "Certification",
    )

    control(
        "Numeric field validation",
        True,
        numeric_passed,
        "Certification",
    )

    control(
        "All six databases preserved",
        True,
        all_databases_unchanged,
        "Certification",
    )

    technical_passed = (
        execution_error is None
        and grain_completed
        and monetary_passed
        and aggregation_passed
        and numeric_passed
        and all_databases_unchanged
        and not failed_controls()
    )

    report_hashes = write_reports()

    summary = {

        "Run_ID": RUN_ID,
        "Script": SCRIPT,
        "Script_Version": VERSION,

        "Previous_Promotion_Run_ID":
            PREVIOUS_RUN_ID,

        "Previous_Promotion_Summary_SHA256":
            PREVIOUS_SUMMARY_SHA256,

        "Previous_Independent_Validation_Run_ID":
            INDEPENDENT_RUN_ID,

        "Historical_Evidence_Files_Verified":
            sum(
                row["Status"] == "PASS"
                for row in REPORTS["evidence"]
            ),

        "Controls_Assessed":
            len(CONTROLS),

        "Controls_Passed":
            sum(
                row["Status"] == "PASS"
                for row in CONTROLS
            ),

        "Controls_Failed":
            len(failed_controls()),

        "Inventory_Views_Assessed":
            len(REPORTS["inventory"]),

        "Inventory_Analytical_Rows":
            sum(
                row["Rows"]
                for row in REPORTS["inventory"]
            ),

        "Inventory_Analytical_Columns":
            sum(
                row["Columns"]
                for row in REPORTS["inventory"]
            ),

        "Inventory_Analytical_Cells":
            sum(
                row["Cells"]
                for row in REPORTS["inventory"]
            ),

        "Analytical_Grains_Validated":
            len(REPORTS["grain"]),

        "Null_Analytical_Key_Rows":
            sum(
                row["Null_Key_Rows"]
                for row in REPORTS["grain"]
            ),

        "Duplicate_Analytical_Key_Rows":
            sum(
                row["Duplicate_Excess_Rows"]
                for row in REPORTS["grain"]
            ),

        "Numeric_Fields_Profiled":
            len(REPORTS["numeric"]),

        "Numeric_Positions_Assessed":
            sum(
                row["Rows"]
                for row in REPORTS["numeric"]
            ),

        "Invalid_Numeric_Values":
            numeric_invalid,

        "Monetary_Fields_Assessed":
            len(REPORTS["monetary"]),

        "Monetary_Values_Compared":
            sum(
                row["Values_Compared"]
                for row in REPORTS["monetary"]
            ),

        "Monetary_Null_Values":
            sum(
                row["Null_Values"]
                for row in REPORTS["monetary"]
            ),

        "Noninteger_Monetary_Values":
            noninteger_values,

        "Monetary_Differences":
            monetary_differences,

        "Aggregation_Views_Assessed":
            len({
                row["View"]
                for row in REPORTS["aggregation"]
            }),

        "Aggregation_Field_Controls":
            len(REPORTS["aggregation"]),

        "Aggregation_Comparisons":
            sum(
                row["Groups_Compared"]
                for row in REPORTS["aggregation"]
            ),

        "Aggregation_Differences":
            aggregation_differences,

        "Derived_Measure_Comparisons":
            derived_comparisons,

        "Numerical_Exceptions":
            len(REPORTS["exceptions"]),

        "Quantity_Absolute_Tolerance":
            str(QUANTITY_ABSOLUTE_TOLERANCE),

        "Quantity_Relative_Tolerance":
            str(QUANTITY_RELATIVE_TOLERANCE),

        "Rate_Absolute_Tolerance":
            str(RATE_TOLERANCE),

        "Monetary_Minor_Unit_Tolerance":
            0,

        "Database_SHA256_Before":
            before,

        "Database_SHA256_After":
            after,

        "All_Databases_Unchanged":
            all_databases_unchanged,

        "Full_Monetary_Precision_Certified":
            monetary_passed,

        "Final_Aggregation_Certification_Completed":
            aggregation_passed,

        "Numerical_Field_Validation_Passed":
            numeric_passed,

        "Analytical_Grain_Validation_Passed":
            grain_completed,

        "Movement_Exclusions_Explained":
            6,

        "Unmatched_Effective_Policies":
            589,

        "Inactive_Effective_Policy_Matches":
            35,

        "Source_Data_Modifications":
            0,

        "SQL_Definitions_Modified":
            False,

        "Production_Database_Modified":
            False,

        "Currency_Confirmed":
            False,

        "Actual_Stock_On_Hand_Confirmed":
            False,

        "Complete_Inventory_Ledger_Confirmed":
            False,

        "Inventory_Valuation_Approved":
            False,

        "Inventory_Turnover_Certified":
            False,

        "Inventory_Ageing_Certified":
            False,

        "Business_KPIs_Certified":
            0,

        "Business_Approval_Completed":
            False,

        "Technical_Numerical_Certification_Passed":
            technical_passed,

        "Ready_For_Script_39":
            technical_passed,

        "Execution_Error":
            execution_error,

        "Execution_Time_Seconds":
            round(
                time.perf_counter() - started,
                2,
            ),

        "Run_Archive":
            str(RUN_ARCHIVE),

        "Report_SHA256":
            report_hashes,
    }

    summary_path = (
        RUN_ARCHIVE / REPORT_NAMES["summary"]
    )

    write_json(
        summary_path,
        summary,
    )

    if technical_passed:

        try:

            publish_reports()

        except Exception as error:

            control(
                "Validation report publication",
                True,
                False,
                "Publication",
            )

            summary["Controls_Assessed"] = len(CONTROLS)

            summary["Controls_Passed"] = sum(
                row["Status"] == "PASS"
                for row in CONTROLS
            )

            summary["Controls_Failed"] = len(
                failed_controls()
            )

            summary["Technical_Numerical_Certification_Passed"] = False
            summary["Ready_For_Script_39"] = False

            summary["Execution_Error"] = (
                f"Publication failed: {error}"
            )

            summary["Report_SHA256"] = write_reports()

            write_json(
                summary_path,
                summary,
            )

    print("\n" + "=" * 75)
    print("INVENTORY NUMERICAL CERTIFICATION COMPLETION")
    print("=" * 75)

    display_fields = [
        ("Run ID", "Run_ID"),
        ("Controls assessed", "Controls_Assessed"),
        ("Controls passed", "Controls_Passed"),
        ("Controls failed", "Controls_Failed"),
        ("Inventory views assessed", "Inventory_Views_Assessed"),
        ("Inventory analytical rows", "Inventory_Analytical_Rows"),
        ("Inventory analytical columns", "Inventory_Analytical_Columns"),
        ("Inventory analytical cells", "Inventory_Analytical_Cells"),
        ("Numeric fields profiled", "Numeric_Fields_Profiled"),
        ("Numeric positions assessed", "Numeric_Positions_Assessed"),
        ("Invalid numeric values", "Invalid_Numeric_Values"),
        ("Monetary fields assessed", "Monetary_Fields_Assessed"),
        ("Monetary values compared", "Monetary_Values_Compared"),
        ("Monetary differences", "Monetary_Differences"),
        ("Noninteger monetary values", "Noninteger_Monetary_Values"),
        ("Aggregation views assessed", "Aggregation_Views_Assessed"),
        ("Aggregation field controls", "Aggregation_Field_Controls"),
        ("Aggregation comparisons", "Aggregation_Comparisons"),
        ("Aggregation differences", "Aggregation_Differences"),
        ("Derived measure comparisons", "Derived_Measure_Comparisons"),
        ("Numerical exceptions", "Numerical_Exceptions"),
        ("All databases unchanged", "All_Databases_Unchanged"),
        ("Full monetary precision certified", "Full_Monetary_Precision_Certified"),
        ("Final aggregation certification completed", "Final_Aggregation_Certification_Completed"),
        ("Technical numerical certification passed", "Technical_Numerical_Certification_Passed"),
        ("Ready for Script 39", "Ready_For_Script_39"),
        ("Business KPIs certified", "Business_KPIs_Certified"),
        ("Execution time", "Execution_Time_Seconds"),
        ("Execution error", "Execution_Error"),
        ("Archive", "Run_Archive"),
    ]

    for label, field in display_fields:

        value = summary[field]

        if type(value) is int:
            value = f"{value:,}"

        print(f"{label}: {value}")

    print("=" * 75)

    print("\nFINAL SUMMARY JSON")

    print(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
        )
    )

    return (
        0
        if summary["Technical_Numerical_Certification_Passed"]
        else 1
    )

# =========================================================================
# 18. SCRIPT ENTRY POINT
# =========================================================================

if __name__ == "__main__":

    sys.exit(main())