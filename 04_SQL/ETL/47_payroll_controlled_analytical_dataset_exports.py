
"""
Enterprise Business Health Intelligence
Script 47: Payroll Controlled Analytical Dataset Exports
Version: 1.0

Purpose:
    Export certified payroll analytical datasets.
    Validate every exported cell against production.
    Preserve numerical precision, NULLs and analytical grains.
    Maintain database and historical evidence preservation.

Dependencies:
    Python standard library only.

Confidentiality:
    All payroll datasets are restricted.
    Public release is prohibited.
"""

from pathlib import Path
from datetime import datetime
from collections import Counter
from itertools import zip_longest

import csv
import json
import hashlib
import sqlite3
import math
import os
import time
import re


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL = ROOT / "04_SQL"
DATABASE = SQL / "Database"
BACKUPS = DATABASE / "Backups"

PRODUCTION = (
    DATABASE / "enterprise_business_health.db"
)

PREVIOUS = (
    BACKUPS
    / "Payroll_Numerical_Certification_Runs"
    / "20261213_103048_127010"
)

PROMOTION = (
    BACKUPS
    / "Payroll_Production_Promotion_Runs"
    / "20261213_081948_283143"
)

DEVELOPMENT = (
    BACKUPS
    / "Payroll_SQL_Development_Runs"
    / "20261213_052601_926870"
)

DESIGN = (
    BACKUPS
    / "Payroll_SQL_Design_Review_Runs"
    / "20261213_064246_607109"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    BACKUPS
    / "Payroll_Analytical_Export_Runs"
    / RUN_ID
)

EXPORT_ROOT = (
    ROOT
    / "03_Processed_Data"
    / "Payroll"
    / "Exports"
)

STAGING = EXPORT_ROOT / ("_staging_" + RUN_ID)

PUBLISHED = EXPORT_ROOT / RUN_ID

LOCK = BACKUPS / "47_payroll_export.lock"

NULL_TOKEN = "__EBHI_SQL_NULL__"

CLASSIFICATION = "RESTRICTED_PAYROLL"

VERSION = "1.0"

csv.field_size_limit(64 * 1024 * 1024)


# ============================================================
# 2. REGISTERED HISTORICAL FINGERPRINTS
# ============================================================

PREVIOUS_SUMMARY_SHA = (
    "12355EC11EE07183F9A607A2C55D28808"
    "A952D342C7AE65A155D87D4515F53D3"
)

PROMOTION_SUMMARY_SHA = (
    "3D655AF7F9F5BBBF70427E6366D518FF"
    "8EF059D3026A86B5065A47D86AFBC9B8"
)

PRODUCTION_SHA = (
    "2267A169252079702BE02C02DAF7230C"
    "5B66EC13FF7CA65580AA2C8BC6638A81"
)

GRAIN_SHA = (
    "4BEA60989E2830B01B28DEFF41219BF2"
    "C29733E50900667B83FE2C5FC470A8D9"
)

DESIGN_SQL_SHA = (
    "B3FDCE7B89671D5E56C14A9A161E2F39"
    "D3507D62E105068E262707ABAEB55703"
)


# ============================================================
# 3. EXPECTED CERTIFIED INVENTORY
# ============================================================

EXPECTED_VIEWS = 26
EXPECTED_COLUMNS = 278
EXPECTED_ROWS = 471887
EXPECTED_CELLS = 5237139
EXPECTED_NULLS = 467537

EXPECTED_FILES = 52

EXPECTED_DATABASES = 10
EXPECTED_TABLES = 85
EXPECTED_SOURCE_ROWS = 2270350
EXPECTED_ENTERPRISE_VIEWS = 148


# ============================================================
# 4. GENERAL UTILITIES
# ============================================================

def sha256(path):

    with path.open("rb") as f:

        return hashlib.file_digest(
            f,
            "sha256"
        ).hexdigest().upper()


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def write_json(path, data):

    path.write_text(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        ),
        encoding="utf-8"
    )


def read_csv(path):

    with path.open(
        encoding="utf-8-sig",
        newline=""
    ) as f:

        return list(csv.DictReader(f))


def write_csv(path, records, fields):

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=fields,
            quoting=csv.QUOTE_ALL
        )

        writer.writeheader()
        writer.writerows(records)


def quote_identifier(value):

    return '"' + value.replace('"', '""') + '"'


def normalized_sql(value):

    return " ".join(
        value.strip().rstrip(";").split()
    )


def sidecars(path):

    return [
        suffix
        for suffix in (
            "-journal",
            "-wal",
            "-shm"
        )
        if Path(str(path) + suffix).exists()
    ]


def sqlite_type(value):

    if value is None:
        return "NULL"

    if type(value) is int:
        return "INTEGER"

    if type(value) is float:
        return "REAL"

    if type(value) is str:
        return "TEXT"

    raise TypeError(
        "Unsupported SQLite export value type"
    )


def exact_equal(a, b):

    if type(a) is not type(b):
        return False

    if type(a) is float:

        return (
            math.isfinite(a)
            and math.isfinite(b)
            and a.hex() == b.hex()
        )

    return a == b


def validate_value(value):

    sqlite_type(value)

    if type(value) is float:

        if not math.isfinite(value):

            raise ValueError(
                "Nonfinite numerical value detected"
            )

    if type(value) is str:

        if value == NULL_TOKEN:

            raise ValueError(
                "Reserved NULL token collision"
            )


# ============================================================
# 5. CSV SERIALIZATION
# ============================================================

def csv_encode(value):

    validate_value(value)

    if value is None:

        return NULL_TOKEN

    if type(value) is float:

        return repr(value)

    return str(value)


def csv_decode(value, expected):

    if value == NULL_TOKEN:

        return None

    if expected is None:

        raise ValueError(
            "CSV NULL preservation failure"
        )

    if type(expected) is int:

        return int(value)

    if type(expected) is float:

        return float(value)

    if type(expected) is str:

        return value

    raise TypeError(
        "Unsupported CSV decoding type"
    )


# ============================================================
# 6. JSONL SERIALIZATION
# ============================================================

def reject_duplicate_json_keys(pairs):

    result = {}

    for key, value in pairs:

        if key in result:

            raise ValueError(
                "Duplicate JSON object key"
            )

        result[key] = value

    return result


def reject_json_constant(value):

    raise ValueError(
        "Nonstandard JSON numeric constant"
    )


def parse_json_line(line):

    return json.loads(
        line,
        object_pairs_hook=reject_duplicate_json_keys,
        parse_constant=reject_json_constant
    )


# ============================================================
# 7. DATA CONFIDENTIALITY CONTROLS
# ============================================================

DIRECT_IDENTIFIER_NAMES = {
    "firstname",
    "lastname",
    "fullname",
    "middlename",
    "employeename",
    "email",
    "emailaddress",
    "personalemail",
    "workemail",
    "phone",
    "phonenumber",
    "mobilephone",
    "homeaddress",
    "streetaddress",
    "addressline1",
    "addressline2",
    "dateofbirth",
    "birthdate",
    "socialsecuritynumber",
    "ssn",
    "nationalid",
    "passportnumber",
    "bankaccount",
    "bankaccountnumber",
    "routingnumber",
    "taxidentificationnumber",
    "password"
}


def normalize_column(name):

    return re.sub(
        r"[^a-z0-9]",
        "",
        name.lower()
    )


def direct_identifier_columns(columns):

    return [
        column
        for column in columns
        if normalize_column(column)
        in DIRECT_IDENTIFIER_NAMES
    ]


def formula_like(value):

    if type(value) is not str:

        return False

    return (
        value.lstrip().startswith(
            ("=", "+", "-", "@")
        )
        or value.startswith(
            ("\t", "\r", "\n")
        )
    )


# ============================================================
# 8. MAIN EXECUTION
# ============================================================

def main():

    started = time.monotonic()

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False
    )

    controls = []
    events = []
    evidence = {}
    before = {}

    inventory = []
    schemas = []
    validations = []
    manifests = []
    preservation = []
    governance = []

    conn = None
    lock_fd = None

    error = None
    published = False

    current_phase = "Initialization"

    # --------------------------------------------------------
    # Validation control recorder
    # --------------------------------------------------------

    def check(name, expected, actual):

        passed = expected == actual

        record = {
            "Control_ID": len(controls) + 1,
            "Phase": current_phase,
            "Control": name,
            "Expected": str(expected),
            "Actual": str(actual),
            "Status": (
                "PASS" if passed else "FAIL"
            )
        }

        controls.append(record)

        with (
            ARCHIVE / "controls.jsonl"
        ).open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(
                json.dumps(
                    record,
                    ensure_ascii=False
                ) + "\n"
            )

        if not passed:

            raise RuntimeError(
                "Control failed: " + name
            )

    # --------------------------------------------------------
    # Progress reporting
    # --------------------------------------------------------

    def event(message):

        elapsed = round(
            time.monotonic() - started,
            2
        )

        record = {
            "Timestamp": datetime.now().isoformat(),
            "Elapsed_Seconds": elapsed,
            "Phase": current_phase,
            "Message": message
        }

        events.append(record)

        print(
            f"[{elapsed:,.2f}s] {message}",
            flush=True
        )

        with (
            ARCHIVE / "events.jsonl"
        ).open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(
                json.dumps(record) + "\n"
            )

    def phase(name):

        nonlocal current_phase

        current_phase = name

        event(
            "=" * 65
        )

        event(name)

    # --------------------------------------------------------
    # Evidence authentication
    # --------------------------------------------------------

    def authenticate(path, expected):

        check(
            "Evidence exists: " + path.name,
            True,
            path.is_file()
        )

        actual = sha256(path)

        check(
            "Evidence fingerprint: " + path.name,
            expected,
            actual
        )

        evidence[path] = expected

    # --------------------------------------------------------
    # Ordered production query
    # --------------------------------------------------------

    def ordered_query(view, keys):

        return (
            "SELECT * FROM "
            + quote_identifier(view)
            + " ORDER BY "
            + ", ".join(
                quote_identifier(k)
                for k in keys
            )
        )

    try:

        # ====================================================
        # PHASE 1: EXECUTION PROTECTION
        # ====================================================

        phase("1. Execution protection")

        lock_fd = os.open(
            LOCK,
            os.O_CREAT
            | os.O_EXCL
            | os.O_WRONLY
        )

        os.write(
            lock_fd,
            str(os.getpid()).encode()
        )

        check(
            "Export destination unused",
            False,
            PUBLISHED.exists()
        )

        check(
            "Staging destination unused",
            False,
            STAGING.exists()
        )

        # ====================================================
        # PHASE 2: HISTORICAL AUTHENTICATION
        # ====================================================

        phase("2. Historical evidence authentication")

        previous_path = (
            PREVIOUS
            / "1000_payroll_numerical_certification_summary.json"
        )

        authenticate(
            previous_path,
            PREVIOUS_SUMMARY_SHA
        )

        previous = read_json(
            previous_path
        )

        expected_previous = {

            "Run_ID":
                "20261213_103048_127010",

            "Controls_Assessed": 227,
            "Controls_Passed": 227,
            "Controls_Failed": 0,

            "Registered_Fields_Validated": 19,
            "Views_Profiled": 26,

            "Independent_Reconciliation_Views": 10,

            "Independent_Reconciliation_Cells":
                151519,

            "All_Databases_Unchanged": True,

            "Registered_Monetary_Precision_Certified":
                True,

            "Registered_Aggregation_Certified":
                True,

            "Business_KPIs_Certified": 0,

            "Public_Release_Approved": False,

            "Ready_For_Script_47": True,

            "Execution_Error": None
        }

        for key, expected in expected_previous.items():

            check(
                "Script 46: " + key,
                expected,
                previous[key]
            )

        check(
            "Script 46 registered report count",
            5,
            len(previous["Report_SHA256"])
        )

        for name, expected in (
            previous["Report_SHA256"].items()
        ):

            authenticate(
                PREVIOUS / name,
                expected
            )

        historical_controls = read_json(
            PREVIOUS
            / "995_payroll_numerical_controls.json"
        )

        check(
            "Historical control count",
            227,
            len(historical_controls)
        )

        check(
            "Historical failed controls",
            0,
            sum(
                row["Status"] != "PASS"
                or row["Expected"] != row["Actual"]
                for row in historical_controls
            )
        )

        incremental_path = (
            PREVIOUS / "controls.jsonl"
        )

        with incremental_path.open(
            encoding="utf-8"
        ) as f:

            incremental = [
                json.loads(line)
                for line in f
            ]

        check(
            "Historical incremental control consistency",
            True,
            incremental == historical_controls
        )

        evidence[incremental_path] = sha256(
            incremental_path
        )

        promotion_path = (
            PROMOTION
            / "994_payroll_production_promotion_summary.json"
        )

        authenticate(
            promotion_path,
            PROMOTION_SUMMARY_SHA
        )

        promotion = read_json(
            promotion_path
        )

        check(
            "Historical production baseline",
            PRODUCTION_SHA,
            promotion["Production_After_SHA256"]
        )

        check(
            "Historical production commitment",
            True,
            promotion["Production_Transaction_Committed"]
        )

        check(
            "Historical postcommit verification",
            True,
            promotion["Postcommit_Verification_Passed"]
        )

        for name, expected in (
            promotion["Report_SHA256"].items()
        ):

            authenticate(
                PROMOTION / name,
                expected
            )

        grain_path = (
            DEVELOPMENT
            / "944_payroll_development_grains.csv"
        )

        authenticate(
            grain_path,
            GRAIN_SHA
        )

        sql_path = (
            DESIGN
            / "973_payroll_remediated_sql_definitions.sql"
        )

        authenticate(
            sql_path,
            DESIGN_SQL_SHA
        )

        # ====================================================
        # PHASE 3: DATABASE FINGERPRINT PROTECTION
        # ====================================================

        phase("3. Database fingerprint protection")

        registered_databases = read_json(
            PREVIOUS
            / "999_payroll_numerical_preservation.json"
        )

        check(
            "Registered database count",
            EXPECTED_DATABASES,
            len(registered_databases)
        )

        registry = {}

        for row in registered_databases:

            path = Path(
                row["Database"]
            ).resolve()

            check(
                "Registered database inside project",
                True,
                path.is_relative_to(
                    DATABASE.resolve()
                )
            )

            check(
                "Historical database unchanged: "
                + path.name,
                True,
                (
                    row["Unchanged"]
                    and row["Before"] == row["After"]
                )
            )

            registry[path] = row["After"]

        check(
            "Unique protected databases",
            EXPECTED_DATABASES,
            len(registry)
        )

        check(
            "Registered production fingerprint",
            PRODUCTION_SHA,
            registry[PRODUCTION.resolve()]
        )

        for path, expected in registry.items():

            check(
                "Database exists: " + path.name,
                True,
                path.is_file()
            )

            check(
                "Database sidecars: " + path.name,
                [],
                sidecars(path)
            )

            before[path] = sha256(path)

            check(
                "Database fingerprint: " + path.name,
                expected,
                before[path]
            )

        # ====================================================
        # PHASE 4: PRODUCTION DATABASE VALIDATION
        # ====================================================

        phase("4. Production database validation")

        conn = sqlite3.connect(
            PRODUCTION.as_uri() + "?mode=ro",
            uri=True,
            timeout=5
        )

        conn.execute(
            "PRAGMA query_only=ON"
        )

        check(
            "Read-only query protection",
            1,
            conn.execute(
                "PRAGMA query_only"
            ).fetchone()[0]
        )

        conn.execute("BEGIN")

        check(
            "Production integrity",
            ["ok"],
            [
                row[0]
                for row in conn.execute(
                    "PRAGMA integrity_check"
                )
            ]
        )

        check(
            "Foreign key violations",
            0,
            len(
                list(
                    conn.execute(
                        "PRAGMA foreign_key_check"
                    )
                )
            )
        )

        tables = [
            row[0]
            for row in conn.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                AND name NOT LIKE 'sqlite_%'
                """
            )
        ]

        check(
            "Production table count",
            EXPECTED_TABLES,
            len(tables)
        )

        source_rows = sum(

            conn.execute(
                "SELECT COUNT(*) FROM "
                + quote_identifier(table)
            ).fetchone()[0]

            for table in tables
        )

        check(
            "Production source and audit records",
            EXPECTED_SOURCE_ROWS,
            source_rows
        )

        production_views = dict(
            conn.execute(
                """
                SELECT name, sql
                FROM sqlite_master
                WHERE type = 'view'
                """
            )
        )

        check(
            "Enterprise analytical views",
            EXPECTED_ENTERPRISE_VIEWS,
            len(production_views)
        )

        historical_inventory = read_json(
            PREVIOUS
            / "998_payroll_numerical_inventory.json"
        )

        registered_views = {
            row["View"]: row
            for row in historical_inventory
        }

        check(
            "Certified payroll inventory",
            EXPECTED_VIEWS,
            len(registered_views)
        )

        actual_payroll_views = {
            name
            for name in production_views
            if name.startswith("vw_payroll_")
        }

        check(
            "Exact payroll view coverage",
            True,
            actual_payroll_views
            == set(registered_views)
        )

        definitions = re.split(
            r'(?=CREATE VIEW ")',
            sql_path.read_text(
                encoding="utf-8-sig"
            )
        )

        registered_definitions = {

            re.match(
                r'CREATE VIEW "([^"]+)"',
                value
            )[1]: value

            for value in definitions
            if value.strip()
        }

        check(
            "Registered SQL definition coverage",
            True,
            set(registered_definitions)
            == actual_payroll_views
        )

        for name, definition in (
            registered_definitions.items()
        ):

            check(
                "SQL definition: " + name,
                True,
                normalized_sql(definition)
                == normalized_sql(
                    production_views[name]
                )
            )

        grains = {

            row["View"]: row["Grain"].split("|")

            for row in read_csv(
                grain_path
            )
        }

        check(
            "Registered analytical grain coverage",
            True,
            set(grains)
            == actual_payroll_views
        )

        # ====================================================
        # PHASE 5: CONFIDENTIALITY AND EXPORT PREPARATION
        # ====================================================

        phase("5. Confidentiality and export preparation")

        csv_directory = STAGING / "Restricted" / "CSV"

        json_directory = STAGING / "Restricted" / "JSONL"

        csv_directory.mkdir(
            parents=True,
            exist_ok=False
        )

        json_directory.mkdir(
            parents=True,
            exist_ok=False
        )

        for view in registered_views:

            cursor = conn.execute(
                "SELECT * FROM "
                + quote_identifier(view)
                + " LIMIT 0"
            )

            columns = [
                item[0]
                for item in cursor.description
            ]

            check(
                "Unique column names: " + view,
                len(columns),
                len(set(columns))
            )

            check(
                "Certified column count: " + view,
                registered_views[view]["Columns"],
                len(columns)
            )

            check(
                "Grain columns available: " + view,
                True,
                set(grains[view]).issubset(
                    columns
                )
            )

            check(
                "Direct identifier name screening: " + view,
                [],
                direct_identifier_columns(
                    columns
                )
            )

        event(
            "All payroll datasets classified as restricted."
        )

        # ====================================================
        # PHASE 6: EXPORT ALL CERTIFIED PAYROLL VIEWS
        # ====================================================

        phase("6. Controlled CSV and JSONL exports")

        for number, (view, expected) in enumerate(
            registered_views.items(),
            start=1
        ):

            view_started = time.monotonic()

            event(
                f"[{number:02d}/{EXPECTED_VIEWS}] "
                f"Exporting {view}"
            )

            query = ordered_query(
                view,
                grains[view]
            )

            cursor = conn.execute(query)

            columns = [
                item[0]
                for item in cursor.description
            ]

            key_positions = [
                columns.index(key)
                for key in grains[view]
            ]

            csv_path = (
                csv_directory / (view + ".csv")
            )

            json_path = (
                json_directory / (view + ".jsonl")
            )

            row_count = 0
            null_count = 0
            formula_count = 0

            seen_keys = set()

            null_keys = 0
            duplicate_keys = 0

            type_counts = {
                column: Counter()
                for column in columns
            }

            with csv_path.open(
                "w",
                encoding="utf-8-sig",
                newline=""
            ) as csv_file, json_path.open(
                "w",
                encoding="utf-8",
                newline="\n"
            ) as json_file:

                writer = csv.writer(
                    csv_file,
                    quoting=csv.QUOTE_ALL
                )

                writer.writerow(columns)

                for row in cursor:

                    row_count += 1

                    key = tuple(
                        row[position]
                        for position in key_positions
                    )

                    null_keys += None in key

                    duplicate_keys += (
                        key in seen_keys
                    )

                    seen_keys.add(key)

                    for column, value in zip(
                        columns,
                        row
                    ):

                        validate_value(value)

                        type_counts[column][
                            sqlite_type(value)
                        ] += 1

                        null_count += value is None

                        formula_count += formula_like(
                            value
                        )

                    writer.writerow(
                        [
                            csv_encode(value)
                            for value in row
                        ]
                    )

                    json_file.write(
                        json.dumps(
                            dict(
                                zip(columns, row)
                            ),
                            ensure_ascii=False,
                            allow_nan=False,
                            separators=(",", ":")
                        )
                        + "\n"
                    )

                    if row_count % 25000 == 0:

                        event(
                            f"{view}: "
                            f"{row_count:,} rows exported"
                        )

            cell_count = (
                row_count * len(columns)
            )

            check(
                "Export row count: " + view,
                expected["Rows"],
                row_count
            )

            check(
                "Export cell count: " + view,
                expected["Cells"],
                cell_count
            )

            check(
                "Source NULL count: " + view,
                expected["NULLs"],
                null_count
            )

            check(
                "NULL analytical keys: " + view,
                0,
                null_keys
            )

            check(
                "Duplicate analytical keys: " + view,
                0,
                duplicate_keys
            )

            inventory.append({

                "View": view,

                "Classification":
                    CLASSIFICATION,

                "Rows": row_count,

                "Columns": len(columns),

                "Cells": cell_count,

                "NULLs": null_count,

                "Grain": "|".join(
                    grains[view]
                ),

                "Null_Keys": null_keys,

                "Duplicate_Keys":
                    duplicate_keys,

                "Formula_Like_Text_Cells":
                    formula_count,

                "Public_Release_Approved":
                    False,

                "Export_Seconds":
                    round(
                        time.monotonic()
                        - view_started,
                        2
                    )
            })

            for column in columns:

                counts = type_counts[column]

                schemas.append({

                    "View": view,

                    "Column": column,

                    "Ordinal":
                        columns.index(column) + 1,

                    "Grain_Column":
                        column in grains[view],

                    "SQLite_Types":
                        "|".join(sorted(counts)),

                    "Integer_Count":
                        counts["INTEGER"],

                    "Real_Count":
                        counts["REAL"],

                    "Text_Count":
                        counts["TEXT"],

                    "NULL_Count":
                        counts["NULL"],

                    "Scale":
                        1000
                        if column.endswith("_S1000")
                        else 100
                        if column.endswith("_S100")
                        else "",

                    "Classification":
                        CLASSIFICATION
                })

            for path, fmt in [
                (csv_path, "CSV"),
                (json_path, "JSONL")
            ]:

                manifests.append({

                    "View": view,

                    "Format": fmt,

                    "Relative_Path":
                        path.relative_to(
                            STAGING
                        ).as_posix(),

                    "Rows": row_count,

                    "Columns": len(columns),

                    "Cells": cell_count,

                    "NULLs": null_count,

                    "Bytes":
                        path.stat().st_size,

                    "SHA256":
                        sha256(path),

                    "Classification":
                        CLASSIFICATION,

                    "Public_Release_Approved":
                        False
                })

            event(
                f"Export completed: {view}; "
                f"{row_count:,} rows; "
                f"{cell_count:,} cells"
            )

        # ====================================================
        # PHASE 7: INDEPENDENT EXPORT VALIDATION
        # ====================================================

        phase("7. Independent cell-by-cell export validation")

        sentinel = object()

        for number, (view, expected) in enumerate(
            registered_views.items(),
            start=1
        ):

            validation_started = time.monotonic()

            event(
                f"[{number:02d}/{EXPECTED_VIEWS}] "
                f"Validating {view}"
            )

            cursor = conn.execute(
                ordered_query(
                    view,
                    grains[view]
                )
            )

            columns = [
                item[0]
                for item in cursor.description
            ]

            csv_path = (
                csv_directory / (view + ".csv")
            )

            json_path = (
                json_directory / (view + ".jsonl")
            )

            rows_checked = 0

            csv_cells = 0
            json_cells = 0

            csv_differences = 0
            json_differences = 0

            source_nulls = 0
            csv_nulls = 0
            json_nulls = 0

            csv_serialization_differences = 0

            csv_keys = set()
            json_keys = set()

            csv_null_keys = 0
            json_null_keys = 0

            csv_duplicate_keys = 0
            json_duplicate_keys = 0

            key_positions = [
                columns.index(key)
                for key in grains[view]
            ]

            with csv_path.open(
                encoding="utf-8-sig",
                newline=""
            ) as csv_file, json_path.open(
                encoding="utf-8"
            ) as json_file:

                reader = csv.reader(
                    csv_file,
                    strict=True
                )

                check(
                    "CSV header: " + view,
                    columns,
                    next(reader)
                )

                for source, csv_row, json_line in (
                    zip_longest(
                        cursor,
                        reader,
                        json_file,
                        fillvalue=sentinel
                    )
                ):

                    if any(
                        item is sentinel
                        for item in (
                            source,
                            csv_row,
                            json_line
                        )
                    ):

                        raise RuntimeError(
                            "Export row coverage mismatch: "
                            + view
                        )

                    if len(csv_row) != len(columns):

                        raise RuntimeError(
                            "CSV column coverage mismatch: "
                            + view
                        )

                    json_row = parse_json_line(
                        json_line
                    )

                    if (
                        not isinstance(json_row, dict)
                        or list(json_row) != columns
                    ):

                        raise RuntimeError(
                            "JSONL schema mismatch: "
                            + view
                        )

                    decoded_csv = []

                    for index, column in enumerate(
                        columns
                    ):

                        expected_value = source[index]

                        csv_value = csv_decode(
                            csv_row[index],
                            expected_value
                        )

                        json_value = json_row[column]

                        decoded_csv.append(csv_value)

                        csv_cells += 1
                        json_cells += 1

                        source_nulls += (
                            expected_value is None
                        )

                        csv_nulls += (
                            csv_value is None
                        )

                        json_nulls += (
                            json_value is None
                        )

                        csv_differences += not exact_equal(
                            expected_value,
                            csv_value
                        )

                        json_differences += not exact_equal(
                            expected_value,
                            json_value
                        )

                        csv_serialization_differences += (
                            csv_row[index]
                            != csv_encode(
                                expected_value
                            )
                        )

                    csv_key = tuple(
                        decoded_csv[position]
                        for position in key_positions
                    )

                    json_key = tuple(
                        json_row[key]
                        for key in grains[view]
                    )

                    csv_null_keys += (
                        None in csv_key
                    )

                    json_null_keys += (
                        None in json_key
                    )

                    csv_duplicate_keys += (
                        csv_key in csv_keys
                    )

                    json_duplicate_keys += (
                        json_key in json_keys
                    )

                    csv_keys.add(csv_key)
                    json_keys.add(json_key)

                    rows_checked += 1

                    if rows_checked % 25000 == 0:

                        event(
                            f"{view}: "
                            f"{rows_checked:,} rows verified"
                        )

            check(
                "Validated rows: " + view,
                expected["Rows"],
                rows_checked
            )

            check(
                "CSV cell comparisons: " + view,
                expected["Cells"],
                csv_cells
            )

            check(
                "JSONL cell comparisons: " + view,
                expected["Cells"],
                json_cells
            )

            check(
                "CSV differences: " + view,
                0,
                csv_differences
            )

            check(
                "JSONL differences: " + view,
                0,
                json_differences
            )

            check(
                "CSV serialization differences: " + view,
                0,
                csv_serialization_differences
            )

            check(
                "NULL preservation: " + view,
                (
                    expected["NULLs"],
                    expected["NULLs"],
                    expected["NULLs"]
                ),
                (
                    source_nulls,
                    csv_nulls,
                    json_nulls
                )
            )

            check(
                "Export analytical grain integrity: " + view,
                (0, 0, 0, 0),
                (
                    csv_null_keys,
                    json_null_keys,
                    csv_duplicate_keys,
                    json_duplicate_keys
                )
            )

            validations.append({

                "View": view,

                "Rows_Compared":
                    rows_checked,

                "CSV_Cells_Compared":
                    csv_cells,

                "JSONL_Cells_Compared":
                    json_cells,

                "CSV_Differences":
                    csv_differences,

                "JSONL_Differences":
                    json_differences,

                "CSV_Serialization_Differences":
                    csv_serialization_differences,

                "Source_NULLs":
                    source_nulls,

                "CSV_NULLs":
                    csv_nulls,

                "JSONL_NULLs":
                    json_nulls,

                "CSV_Null_Keys":
                    csv_null_keys,

                "JSONL_Null_Keys":
                    json_null_keys,

                "CSV_Duplicate_Keys":
                    csv_duplicate_keys,

                "JSONL_Duplicate_Keys":
                    json_duplicate_keys,

                "Validation_Seconds":
                    round(
                        time.monotonic()
                        - validation_started,
                        2
                    ),

                "Status": "PASS"
            })

            event(
                f"Validation passed: {view}"
            )

        # ====================================================
        # PHASE 8: CONSOLIDATED EXPORT CERTIFICATION
        # ====================================================

        phase("8. Consolidated export certification")

        check(
            "Total exported views",
            EXPECTED_VIEWS,
            len(inventory)
        )

        check(
            "Total analytical columns",
            EXPECTED_COLUMNS,
            sum(
                row["Columns"]
                for row in inventory
            )
        )

        check(
            "Total column schema records",
            EXPECTED_COLUMNS,
            len(schemas)
        )

        check(
            "Total exported rows per format",
            EXPECTED_ROWS,
            sum(
                row["Rows"]
                for row in inventory
            )
        )

        check(
            "Total exported cells per format",
            EXPECTED_CELLS,
            sum(
                row["Cells"]
                for row in inventory
            )
        )

        check(
            "Total NULLs per format",
            EXPECTED_NULLS,
            sum(
                row["NULLs"]
                for row in inventory
            )
        )

        check(
            "Physical dataset files",
            EXPECTED_FILES,
            len(manifests)
        )

        check(
            "CSV file count",
            EXPECTED_VIEWS,
            len(list(csv_directory.glob("*.csv")))
        )

        check(
            "JSONL file count",
            EXPECTED_VIEWS,
            len(list(json_directory.glob("*.jsonl")))
        )

        check(
            "Validated datasets",
            EXPECTED_VIEWS,
            len(validations)
        )

        check(
            "Total independent CSV comparisons",
            EXPECTED_CELLS,
            sum(
                row["CSV_Cells_Compared"]
                for row in validations
            )
        )

        check(
            "Total independent JSONL comparisons",
            EXPECTED_CELLS,
            sum(
                row["JSONL_Cells_Compared"]
                for row in validations
            )
        )

        check(
            "Combined export differences",
            0,
            sum(
                row["CSV_Differences"]
                + row["JSONL_Differences"]
                + row["CSV_Serialization_Differences"]
                for row in validations
            )
        )

        check(
            "Restricted dataset coverage",
            EXPECTED_FILES,
            sum(
                row["Classification"]
                == CLASSIFICATION
                and not row["Public_Release_Approved"]
                for row in manifests
            )
        )

        for row in manifests:

            path = (
                STAGING / row["Relative_Path"]
            )

            check(
                "Export fingerprint: "
                + row["Relative_Path"],
                row["SHA256"],
                sha256(path)
            )

            check(
                "Export file size: "
                + row["Relative_Path"],
                row["Bytes"],
                path.stat().st_size
            )

        # ====================================================
        # PHASE 9: GOVERNANCE
        # ====================================================

        phase("9. Payroll export governance")

        governance = [

            {
                "Rule":
                    "Technical numerical certification",
                "Status": True
            },

            {
                "Rule":
                    "Restricted local analytical exports",
                "Status": True
            },

            {
                "Rule":
                    "All datasets restricted",
                "Status": True
            },

            {
                "Rule":
                    "Direct identifier name screening passed",
                "Status": True
            },

            {
                "Rule":
                    "Employee-level compensation present",
                "Status": True
            },

            {
                "Rule":
                    "CSV formula-safe spreadsheet import verified",
                "Status": False
            },

            {
                "Rule":
                    "Operating system permissions verified",
                "Status": False
            },

            {
                "Rule":
                    "Anonymization certified",
                "Status": False
            },

            {
                "Rule":
                    "Currency confirmed",
                "Status": False
            },

            {
                "Rule":
                    "Monetary unit confirmed",
                "Status": False
            },

            {
                "Rule":
                    "Actual payments certified",
                "Status": False
            },

            {
                "Rule":
                    "Payroll-to-finance reconciliation",
                "Status": False
            },

            {
                "Rule":
                    "Payroll rounding policy approved",
                "Status": False
            },

            {
                "Rule":
                    "Overtime policy approved",
                "Status": False
            },

            {
                "Rule":
                    "Commission overlap resolved",
                "Status": False
            },

            {
                "Rule":
                    "Historical commission algorithm confirmed",
                "Status": False
            },

            {
                "Rule":
                    "Historical payroll completeness confirmed",
                "Status": False
            },

            {
                "Rule":
                    "Monthly accounting basis approved",
                "Status": False
            },

            {
                "Rule":
                    "Statutory payroll compliance certified",
                "Status": False
            },

            {
                "Rule":
                    "Business approval completed",
                "Status": False
            },

            {
                "Rule":
                    "Unrestricted semantic model approved",
                "Status": False
            },

            {
                "Rule":
                    "Public release approved",
                "Status": False
            },

            {
                "Rule":
                    "GitHub publication of payroll datasets approved",
                "Status": False
            }
        ]

        check(
            "Governance rule count",
            23,
            len(governance)
        )

        # ====================================================
        # PHASE 10: DATABASE AND EVIDENCE PRESERVATION
        # ====================================================

        phase("10. Database and evidence preservation")

        conn.close()
        conn = None

        for path, expected in before.items():

            actual = sha256(path)

            preservation.append({

                "Database": str(path),

                "Before_SHA256": expected,

                "After_SHA256": actual,

                "Unchanged":
                    actual == expected
            })

            check(
                "Database unchanged: " + path.name,
                expected,
                actual
            )

            check(
                "Final database sidecars: " + path.name,
                [],
                sidecars(path)
            )

        check(
            "All protected databases assessed",
            EXPECTED_DATABASES,
            len(preservation)
        )

        for path, expected in evidence.items():

            check(
                "Historical evidence preserved: "
                + path.name,
                expected,
                sha256(path)
            )

        # ====================================================
        # PHASE 11: CONTROLLED DATASET PUBLICATION
        # ====================================================

        phase("11. Controlled local dataset publication")

        manifest_document = {

            "Run_ID": RUN_ID,

            "Script": "47",

            "Version": VERSION,

            "Classification":
                CLASSIFICATION,

            "Production_SHA256":
                PRODUCTION_SHA,

            "Previous_Certification_SHA256":
                PREVIOUS_SUMMARY_SHA,

            "CSV_Encoding":
                "UTF-8 with BOM",

            "CSV_Quoting":
                "QUOTE_ALL",

            "CSV_NULL_Token":
                NULL_TOKEN,

            "CSV_Type_Preservation":
                "Requires schema-guided import",

            "JSONL_Encoding":
                "UTF-8",

            "JSONL_NULL_Representation":
                "JSON null",

            "Floating_Point_Validation":
                "Exact Python float.hex equality",

            "Public_Release_Approved":
                False,

            "OS_Permissions_Verified":
                False,

            "Files": manifests
        }

        write_json(
            STAGING / "export_manifest.json",
            manifest_document
        )

        write_csv(
            STAGING / "column_schema.csv",
            schemas,
            list(schemas[0])
        )

        notice = """
RESTRICTED PAYROLL ANALYTICAL DATASETS

These datasets contain confidential payroll and compensation
information and may include employee-level identifiers.

This is a controlled local analytical export, not authorization
for public release, external sharing or unrestricted reporting.

Do not upload these datasets, database backups or employee-level
compensation records to GitHub.

CSV files preserve the original textual representation of values.
Import them using the registered column schema. Do not open CSV
files directly in spreadsheet software because automatic type
conversion or formula interpretation may change their meaning.

SQL NULL values use the reserved token:
__EBHI_SQL_NULL__

JSONL files preserve JSON null and numerical types.

Monetary fields ending in _S100 are scaled by 100.
Registered percentage fields ending in _S1000 are scaled by 1000.
Some diagnostic expressions may be noninteger; consult the schema.

Currency, monetary units, actual payments, statutory compliance
and business approval remain unconfirmed.

Operating system access permissions have not been verified.
Restrict access to authorized users before using these files.
"""

        (
            STAGING / "RESTRICTED_DATA_NOTICE.txt"
        ).write_text(
            notice.strip() + "\n",
            encoding="utf-8"
        )

        check(
            "Publication destination remains unused",
            False,
            PUBLISHED.exists()
        )

        STAGING.rename(PUBLISHED)

        published = True

        for row in manifests:

            path = (
                PUBLISHED / row["Relative_Path"]
            )

            check(
                "Published file fingerprint: "
                + row["Relative_Path"],
                row["SHA256"],
                sha256(path)
            )

        check(
            "Staging directory removed by publication",
            False,
            STAGING.exists()
        )

        event(
            "Controlled local dataset publication completed."
        )

    except Exception as exc:

        error = (
            f"{type(exc).__name__}: {exc}"
        )

        event(error)

    finally:

        if conn is not None:

            conn.close()

        # ----------------------------------------------------
        # Final protection checks, including failure paths
        # ----------------------------------------------------

        current_phase = "Final protection"

        final_preservation = []

        for path, expected in before.items():

            try:

                actual = sha256(path)

                unchanged = (
                    actual == expected
                )

                final_preservation.append({

                    "Database": str(path),

                    "Before_SHA256":
                        expected,

                    "After_SHA256":
                        actual,

                    "Unchanged":
                        unchanged
                })

                check(
                    "Final fingerprint: " + path.name,
                    expected,
                    actual
                )

                check(
                    "Final sidecars: " + path.name,
                    [],
                    sidecars(path)
                )

            except Exception as exc:

                error = (
                    (error + "; " if error else "")
                    + str(exc)
                )

        preservation = final_preservation

        for path, expected in evidence.items():

            try:

                check(
                    "Final evidence fingerprint: "
                    + path.name,
                    expected,
                    sha256(path)
                )

            except Exception as exc:

                error = (
                    (error + "; " if error else "")
                    + str(exc)
                )

        if lock_fd is not None:

            try:

                os.close(lock_fd)

                LOCK.unlink()

            except Exception as exc:

                error = (
                    (error + "; " if error else "")
                    + str(exc)
                )

    # ========================================================
    # 9. FINAL ACCEPTANCE DECISION
    # ========================================================

    failed_controls = sum(
        row["Status"] != "PASS"
        for row in controls
    )

    all_databases_unchanged = (

        len(preservation)
        == EXPECTED_DATABASES

        and all(
            row["Unchanged"]
            for row in preservation
        )
    )

    passed = (

        error is None

        and failed_controls == 0

        and published

        and all_databases_unchanged

        and len(inventory)
        == EXPECTED_VIEWS

        and len(validations)
        == EXPECTED_VIEWS

        and len(manifests)
        == EXPECTED_FILES

        and len(schemas)
        == EXPECTED_COLUMNS

        and sum(
            row["CSV_Cells_Compared"]
            + row["JSONL_Cells_Compared"]
            for row in validations
        ) == EXPECTED_CELLS * 2
    )

    # ========================================================
    # 10. FINAL VALIDATION REPORTS
    # ========================================================

    report_data = {

        "1001_payroll_export_evidence.json": [

            {
                "File": str(path),
                "SHA256": expected
            }

            for path, expected in evidence.items()
        ],

        "1002_payroll_export_inventory.json":
            inventory,

        "1003_payroll_export_column_schema.json":
            schemas,

        "1004_payroll_export_cell_validation.json":
            validations,

        "1005_payroll_export_file_manifest.json":
            manifests,

        "1006_payroll_export_database_preservation.json":
            preservation,

        "1007_payroll_export_governance.json":
            governance,

        "1008_payroll_export_controls.json":
            controls,

        "1009_payroll_export_events.json":
            events
    }

    for name, records in report_data.items():

        write_json(
            ARCHIVE / name,
            records
        )

    # ========================================================
    # 11. FINAL CERTIFICATION SUMMARY
    # ========================================================

    summary = {

        "Run_ID": RUN_ID,

        "Script": "47",

        "Version": VERSION,

        "Previous_Run_ID":
            "20261213_103048_127010",

        "Previous_Summary_SHA256":
            PREVIOUS_SUMMARY_SHA,

        "Production_SHA256":
            PRODUCTION_SHA,

        "Controls_Assessed":
            len(controls),

        "Controls_Passed":
            sum(
                row["Status"] == "PASS"
                for row in controls
            ),

        "Controls_Failed":
            failed_controls,

        "Historical_Evidence_Files":
            len(evidence),

        "Datasets_Exported":
            len(inventory),

        "Datasets_Validated":
            len(validations),

        "Analytical_Columns":
            sum(
                row["Columns"]
                for row in inventory
            ),

        "Records_Per_Format":
            sum(
                row["Rows"]
                for row in inventory
            ),

        "Cells_Per_Format":
            sum(
                row["Cells"]
                for row in inventory
            ),

        "CSV_Files":
            sum(
                row["Format"] == "CSV"
                for row in manifests
            ),

        "JSONL_Files":
            sum(
                row["Format"] == "JSONL"
                for row in manifests
            ),

        "Physical_Dataset_Files":
            len(manifests),

        "CSV_Cell_Comparisons":
            sum(
                row["CSV_Cells_Compared"]
                for row in validations
            ),

        "JSONL_Cell_Comparisons":
            sum(
                row["JSONL_Cells_Compared"]
                for row in validations
            ),

        "Total_Export_Cell_Comparisons":
            sum(
                row["CSV_Cells_Compared"]
                + row["JSONL_Cells_Compared"]
                for row in validations
            ),

        "CSV_Cell_Differences":
            sum(
                row["CSV_Differences"]
                for row in validations
            ),

        "JSONL_Cell_Differences":
            sum(
                row["JSONL_Differences"]
                for row in validations
            ),

        "CSV_Serialization_Differences":
            sum(
                row["CSV_Serialization_Differences"]
                for row in validations
            ),

        "Source_NULLs":
            sum(
                row["Source_NULLs"]
                for row in validations
            ),

        "CSV_NULLs":
            sum(
                row["CSV_NULLs"]
                for row in validations
            ),

        "JSONL_NULLs":
            sum(
                row["JSONL_NULLs"]
                for row in validations
            ),

        "Source_Null_Keys":
            sum(
                row["Null_Keys"]
                for row in inventory
            ),

        "Source_Duplicate_Keys":
            sum(
                row["Duplicate_Keys"]
                for row in inventory
            ),

        "Export_Null_Keys":
            sum(
                row["CSV_Null_Keys"]
                + row["JSONL_Null_Keys"]
                for row in validations
            ),

        "Export_Duplicate_Keys":
            sum(
                row["CSV_Duplicate_Keys"]
                + row["JSONL_Duplicate_Keys"]
                for row in validations
            ),

        "Restricted_Datasets":
            len(inventory),

        "Internal_Unrestricted_Datasets":
            0,

        "Formula_Like_Text_Cells":
            sum(
                row["Formula_Like_Text_Cells"]
                for row in inventory
            ),

        "Export_Total_Bytes":
            sum(
                row["Bytes"]
                for row in manifests
            ),

        "Governance_Rules":
            len(governance),

        "Protected_Databases":
            len(preservation),

        "All_Databases_Unchanged":
            all_databases_unchanged,

        "Source_Data_Modifications_By_Script":
            0,

        "SQL_View_Modifications_By_Script":
            0,

        "New_Foreign_Keys":
            0,

        "Employee_Level_Compensation_Exports":
            bool(manifests),

        "Employee_Level_Validation_Evidence_Exported":
            False,

        "Operating_System_Permissions_Verified":
            False,

        "Anonymization_Certified":
            False,

        "Currency_Confirmed":
            False,

        "Monetary_Unit_Confirmed":
            False,

        "Actual_Payment_Amount_Certified":
            False,

        "Payroll_To_Finance_Reconciled":
            False,

        "Payroll_Rounding_Policy_Approved":
            False,

        "Overtime_Policy_Approved":
            False,

        "Commission_Payroll_Overlap_Resolved":
            False,

        "Historical_Commission_Algorithm_Confirmed":
            False,

        "Historical_Payroll_Completeness_Confirmed":
            False,

        "Monthly_Accounting_Basis_Approved":
            False,

        "Statutory_Payroll_Compliance_Certified":
            False,

        "Business_KPIs_Certified":
            0,

        "Business_Approval_Completed":
            False,

        "Public_Release_Approved":
            False,

        "Local_Export_Published":
            published,

        "Payroll_Export_Validation_Passed":
            passed,

        "Ready_For_Script_48":
            passed,

        "Execution_Error":
            error,

        "Execution_Time_Seconds":
            round(
                time.monotonic() - started,
                2
            ),

        "Archive":
            str(ARCHIVE),

        "Published_Export_Directory":
            str(PUBLISHED)
            if published
            else None,

        "Unaccepted_Staging_Directory":
            str(STAGING)
            if STAGING.exists()
            else None,

        "Published_Manifest_SHA256":
            sha256(
                PUBLISHED / "export_manifest.json"
            )
            if published
            else None,

        "Published_Schema_SHA256":
            sha256(
                PUBLISHED / "column_schema.csv"
            )
            if published
            else None,

        "Report_SHA256": {

            name: sha256(ARCHIVE / name)

            for name in report_data
        }
    }

    summary_path = (
        ARCHIVE
        / "1010_payroll_export_summary.json"
    )

    write_json(
        summary_path,
        summary
    )

    # ========================================================
    # 12. TERMINAL COMPLETION REPORT
    # ========================================================

    print("\n" + "=" * 75)

    print(
        "PAYROLL CONTROLLED ANALYTICAL EXPORT COMPLETION"
    )

    print("=" * 75)

    print(f"Run ID: {RUN_ID}")

    print(
        "Controls assessed:",
        summary["Controls_Assessed"]
    )

    print(
        "Controls passed:",
        summary["Controls_Passed"]
    )

    print(
        "Controls failed:",
        summary["Controls_Failed"]
    )

    print(
        "Datasets exported:",
        summary["Datasets_Exported"]
    )

    print(
        "Datasets validated:",
        summary["Datasets_Validated"]
    )

    print(
        "Physical dataset files:",
        summary["Physical_Dataset_Files"]
    )

    print(
        "Records per format:",
        summary["Records_Per_Format"]
    )

    print(
        "Total export cell comparisons:",
        summary["Total_Export_Cell_Comparisons"]
    )

    print(
        "CSV differences:",
        summary["CSV_Cell_Differences"]
    )

    print(
        "JSONL differences:",
        summary["JSONL_Cell_Differences"]
    )

    print(
        "Source NULLs:",
        summary["Source_NULLs"]
    )

    print(
        "CSV NULLs:",
        summary["CSV_NULLs"]
    )

    print(
        "JSONL NULLs:",
        summary["JSONL_NULLs"]
    )

    print(
        "All databases unchanged:",
        all_databases_unchanged
    )

    print(
        "Export validation passed:",
        passed
    )

    print(
        "Ready for Script 48:",
        passed
    )

    print(
        "Public release approved:",
        False
    )

    print(
        "Execution time:",
        summary["Execution_Time_Seconds"],
        "seconds"
    )

    print(
        "Execution error:",
        error
    )

    print(
        "Archive:",
        ARCHIVE
    )

    print(
        "Published directory:",
        summary["Published_Export_Directory"]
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
        sha256(summary_path)
    )

    print("=" * 75)

    return 0 if passed else 1


# ============================================================
# 13. SCRIPT ENTRY POINT
# ============================================================

if __name__ == "__main__":

    raise SystemExit(main())
