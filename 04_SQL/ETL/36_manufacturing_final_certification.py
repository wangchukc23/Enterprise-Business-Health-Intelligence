"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
Script 36: Manufacturing Final Certification
Version: 1.0

Purpose:
    Independently certify the manufacturing analytical export package.

Database access:
    READ ONLY

Certification scope:
    Technical certification only.
    No business KPI, currency, financial integration,
    or analytical relationship approval is granted.
"""

import csv
import json
import hashlib
import sqlite3
import math
import time
import traceback

from pathlib import Path
from datetime import datetime
from collections import Counter
from itertools import zip_longest


# ============================================================
# 01. CONFIGURATION
# ============================================================

SCRIPT = "36"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL = ROOT / "04_SQL"
DB = SQL / "Database"
DEV = DB / "Development"
VAL = SQL / "Validation"

MFG = ROOT / "03_Processed_Data" / "Manufacturing"

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

EXPORT_RUN_ID = "20261212_050252_238365"
CERT_RUN_ID = "20261212_044752_065561"
AGG_RUN_ID = "20261212_043240_410797"

PACKAGE = MFG / "Runs" / EXPORT_RUN_ID

DATASETS = PACKAGE / "Datasets"
DOCUMENTATION = PACKAGE / "Documentation"
VALIDATION = PACKAGE / "Validation"

ARCHIVE = (
    DB / "Backups"
    / "Manufacturing_Final_Certification_Runs"
    / RUN_ID
)

LATEST_POINTER = MFG / "Latest_Certified_Run.json"

SUMMARY_NAME = "654_manufacturing_export_summary.json"
MANIFEST_NAME = "653_manufacturing_export_manifest.json"
INVENTORY_NAME = "647_manufacturing_dataset_inventory.csv"

SUMMARY_HASH = (
    "B757BE28D9AACBC242D6740D01B3B350A"
    "7E2ACC70115C16CB975068D1DA526AB"
)

MANIFEST_HASH = (
    "684154C5C96F48F5B2F3AC403AC9799C"
    "28A1BF96A38B4DC53126D645030FED46"
)

INVENTORY_HASH = (
    "ACE707D13099BDFC9DF241E58AA8CCEDD"
    "93A033BA329E02F2D58ABBA01C0773F"
)

CERTIFICATE_HASH = (
    "BC9AB88BE7CBB0562243AB47D5A35CA8"
    "BAC56F9372736C0FC677A63FACC42873"
)

GRAIN_HASH = (
    "9F1BC6E6F1B5A44EC883F55236841086"
    "A52F8D634FBC0BEF4136C3AEF38EBDB6"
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
        DEV / "enterprise_business_health_manufacturing_dev.db",
}

EXPECTED_DATABASE_HASHES = {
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
}

EXPECTED_TOTALS = {
    "Datasets": 24,
    "Rows": 444252,
    "Columns": 273,
    "Cells": 5401444,
    "Monetary_Cells": 650661,
    "Null_Cells": 53131,
    "Dictionary_Fields": 273,
    "Relationship_Candidates": 103,
    "Governance_Rules": 14,
    "Manifest_Files": 33,
}

NULL_TOKEN = r"\N"

RATE_FIELD = (
    "vw_mfg_standard_cost",
    "StandardCostPerUnitMinor",
)

CONTROLS = []
EVIDENCE = []
MANIFEST_RESULTS = []
DATASET_RESULTS = []
CELL_RESULTS = []
DICTIONARY_RESULTS = []
RELATIONSHIP_RESULTS = []
GOVERNANCE_RESULTS = []
EXCEPTIONS = []

COLUMN_PROFILES = {}
KEY_COUNTERS = {}
VIEW_COLUMNS = {}

MISSING = object()


# ============================================================
# 02. GENERAL UTILITIES
# ============================================================

def sha256(path):

    with path.open("rb") as file:
        return hashlib.file_digest(
            file,
            "sha256"
        ).hexdigest().upper()


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def read_csv(path):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def write_json(path, content):

    path.write_text(
        json.dumps(content, indent=2),
        encoding="utf-8"
    )


def write_csv(path, records, fields=None):

    if fields is None:

        fields = list(
            dict.fromkeys(
                key
                for record in records
                for key in record
            )
        )

    if not fields:
        fields = ["Status"]

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(records)


def quote(identifier):

    return '"' + identifier.replace('"', '""') + '"'


def check(name, expected, actual, fatal=True):

    passed = expected == actual

    CONTROLS.append({
        "Control": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL",
    })

    if fatal and not passed:

        raise RuntimeError(
            f"{name}: expected {expected!r}; "
            f"actual {actual!r}"
        )

    return passed


def verify_hash(path, expected):

    actual = sha256(path)

    check(
        f"SHA256: {path.name}",
        expected,
        actual
    )

    EVIDENCE.append({
        "Filename": path.name,
        "Expected_SHA256": expected,
        "Actual_SHA256": actual,
        "Status": "PASS",
    })

    return actual


def parse_bool(value):

    value = str(value).strip().lower()

    if value == "true":
        return True

    if value == "false":
        return False

    raise ValueError(
        f"Invalid Boolean value: {value}"
    )


def storage_type(value):

    if value is None:
        return "NULL"

    if type(value) is int:
        return "INTEGER"

    if type(value) is float:
        return "REAL"

    if type(value) is str:
        return "TEXT"

    raise TypeError(
        f"Unsupported SQLite type: {type(value)}"
    )


def database_hashes():

    hashes = {}

    for name, path in DATABASES.items():

        check(
            f"{name}: database exists",
            True,
            path.is_file()
        )

        for suffix in ("-wal", "-journal"):

            check(
                f"{name}: no active {suffix}",
                False,
                Path(str(path) + suffix).exists()
            )

        hashes[name] = sha256(path)

    return hashes


def safe_package_path(relative_path):

    candidate = PACKAGE / relative_path

    resolved = candidate.resolve()

    if not resolved.is_relative_to(
        PACKAGE.resolve()
    ):

        raise RuntimeError(
            f"Unsafe package path: {relative_path}"
        )

    if candidate.is_symlink():

        raise RuntimeError(
            f"Unexpected symbolic link: {candidate}"
        )

    return candidate


# ============================================================
# 03. HISTORICAL CERTIFICATION CONTINUITY
# ============================================================

def validate_prerequisites():

    summary_path = VALIDATION / SUMMARY_NAME
    manifest_path = VALIDATION / MANIFEST_NAME
    inventory_path = VALIDATION / INVENTORY_NAME

    marker_path = PACKAGE / "EXPORT_VALIDATED.json"

    verify_hash(summary_path, SUMMARY_HASH)
    verify_hash(manifest_path, MANIFEST_HASH)
    verify_hash(inventory_path, INVENTORY_HASH)

    summary = read_json(summary_path)
    manifest = read_json(manifest_path)
    marker = read_json(marker_path)

    expected_summary = {
        "Run_ID": EXPORT_RUN_ID,
        "Script": "35",
        "Script_Version": "1.2",
        "Previous_Certification_Run_ID": CERT_RUN_ID,
        "Previous_Certification_SHA256": CERTIFICATE_HASH,
        "Database_Access": "READ ONLY",
        "Historical_Evidence_Files_Verified": 9,
        "Datasets_Exported": 24,
        "Analytical_Rows_Exported": 444252,
        "Analytical_Columns_Exported": 273,
        "Analytical_Cells_Exported": 5401444,
        "Datasets_Reconciled": 24,
        "Export_Cells_Reconciled": 5401444,
        "Export_Differences": 0,
        "Monetary_Cells_Reconciled": 650661,
        "Monetary_Export_Differences": 0,
        "Null_Cells_Exported": 53131,
        "Null_Cells_Reconciled": 53131,
        "Data_Dictionary_Fields": 273,
        "Relationship_Candidates_Profiled": 103,
        "Relationships_Approved": 0,
        "Governance_Rules_Documented": 14,
        "Controls_Assessed": 438,
        "Controls_Passed": 438,
        "Controls_Failed": 0,
        "All_Databases_Unchanged": True,
        "Source_Data_Modifications": 0,
        "Production_SQL_Definitions_Modified": False,
        "Currency_Confirmed": False,
        "Financial_Integration_Approved": False,
        "Business_Approval_Completed": False,
        "Business_KPIs_Certified": 0,
        "Export_Validation_Passed": True,
        "Technical_Validation_Passed": True,
        "Final_Manufacturing_Certification": False,
        "Ready_For_Script_36": True,
        "Execution_Error": None,
        "Manifest_Files": 33,
        "Manifest_SHA256": MANIFEST_HASH,
        "Database_SHA256_Before":
            EXPECTED_DATABASE_HASHES,
        "Database_SHA256_After":
            EXPECTED_DATABASE_HASHES,
    }

    for field, expected in expected_summary.items():

        check(
            f"Script 35: {field}",
            expected,
            summary[field]
        )

    expected_marker = {
        "Run_ID": EXPORT_RUN_ID,
        "Export_Validation_Passed": True,
        "Ready_For_Script_36": True,
        "Final_Certification": False,
        "Summary_SHA256": SUMMARY_HASH,
        "Manifest_SHA256": MANIFEST_HASH,
    }

    for field, expected in expected_marker.items():

        check(
            f"Export marker: {field}",
            expected,
            marker[field]
        )

    check(
        "Manifest run ID",
        EXPORT_RUN_ID,
        manifest["Run_ID"]
    )

    certificate_path = VAL / (
        CERT_RUN_ID
        + "_645_manufacturing_technical_certificate.json"
    )

    verify_hash(
        certificate_path,
        CERTIFICATE_HASH
    )

    certificate = read_json(certificate_path)

    expected_certificate = {
        "Run_ID": CERT_RUN_ID,
        "Technical_Validation_Passed": True,
        "Monetary_Precision_Certified": True,
        "Full_Aggregation_Coverage_Certified": True,
        "Aggregation_Fields_Covered": 94,
        "Outstanding_Aggregation_Fields": 0,
        "Controls_Passed": 331,
        "Controls_Failed": 0,
        "Business_KPIs_Certified": 0,
        "Business_Certification": "NOT APPROVED",
        "Ready_For_Script_35": True,
        "Database_SHA256_After":
            EXPECTED_DATABASE_HASHES,
    }

    for field, expected in expected_certificate.items():

        check(
            f"Script 34D: {field}",
            expected,
            certificate[field]
        )

    for filename, expected_hash in (
        certificate["Report_SHA256"].items()
    ):

        verify_hash(
            VAL / (CERT_RUN_ID + "_" + filename),
            expected_hash
        )

    verify_hash(
        VAL / (
            CERT_RUN_ID
            + "_644_manufacturing_consolidated_summary.json"
        ),
        certificate["Summary_SHA256"]
    )

    grain_path = VAL / (
        AGG_RUN_ID
        + "_634_manufacturing_analytical_grain_validation.csv"
    )

    verify_hash(grain_path, GRAIN_HASH)

    grains = read_csv(grain_path)

    check(
        "Historical analytical grains",
        24,
        len(grains)
    )

    grain_registry = {}

    for record in grains:

        view = record["View"]

        check(
            f"{view}: historical grain status",
            "PASS",
            record["Status"]
        )

        check(
            f"{view}: historical duplicate keys",
            0,
            int(record["Duplicate_Keys"])
        )

        grain_registry[view] = {
            "Rows": int(record["Rows"]),
            "Columns": int(record["Columns"]),
            "Keys": record["Analytical_Key"].split("|"),
        }

    check(
        "Unique historical grain registry",
        24,
        len(grain_registry)
    )

    print("  Historical certification continuity passed.")

    return summary, manifest, grain_registry


# ============================================================
# 04. PACKAGE MANIFEST CERTIFICATION
# ============================================================

def validate_manifest(manifest):

    files = manifest["Files"]

    check(
        "Manifest entry count",
        33,
        len(files)
    )

    actual_files = {
        path.relative_to(PACKAGE).as_posix()
        for path in PACKAGE.rglob("*")
        if path.is_file()
    }

    expected_files = set(files) | {
        "EXPORT_VALIDATED.json",
        f"Validation/{SUMMARY_NAME}",
        f"Validation/{MANIFEST_NAME}",
    }

    check(
        "Exact package file inventory",
        expected_files,
        actual_files
    )

    for relative_path, expected_hash in files.items():

        path = safe_package_path(relative_path)

        check(
            f"Manifest file exists: {relative_path}",
            True,
            path.is_file()
        )

        actual_hash = sha256(path)

        passed = check(
            f"Manifest SHA256: {relative_path}",
            expected_hash,
            actual_hash,
            fatal=False
        )

        MANIFEST_RESULTS.append({
            "Relative_Path": relative_path,
            "Expected_SHA256": expected_hash,
            "Actual_SHA256": actual_hash,
            "File_Size_Bytes": path.stat().st_size,
            "Status": "PASS" if passed else "FAIL",
        })

        if not passed:

            raise RuntimeError(
                f"Manifest mismatch: {relative_path}"
            )

    numbered_files = [
        path
        for path in PACKAGE.rglob("*")
        if path.is_file()
        and path.name[:3].isdigit()
    ]

    check(
        "Published Script 35 report count",
        9,
        len(numbered_files)
    )

    for path in numbered_files:

        published_path = VAL / (
            EXPORT_RUN_ID + "_" + path.name
        )

        verify_hash(
            published_path,
            sha256(path)
        )

    print(
        f"  Manifest files verified: {len(files)}"
    )


# ============================================================
# 05. PRODUCTION DATABASE INSPECTION
# ============================================================

def inspect_database(connection, grains):

    connection.execute("PRAGMA query_only = ON")

    check(
        "SQLite read-only query protection",
        1,
        connection.execute(
            "PRAGMA query_only"
        ).fetchone()[0]
    )

    integrity = [
        row[0]
        for row in connection.execute(
            "PRAGMA integrity_check"
        )
    ]

    check(
        "SQLite integrity check",
        ["ok"],
        integrity
    )

    views = {
        row[0]
        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
            """
        )
    }

    check(
        "Enterprise SQL views",
        72,
        len(views)
    )

    manufacturing_views = {
        view
        for view in views
        if view.startswith("vw_mfg_")
    }

    check(
        "Manufacturing SQL view inventory",
        set(grains),
        manufacturing_views
    )

    tables = connection.execute(
        """
        SELECT COUNT(*)
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        """
    ).fetchone()[0]

    check(
        "Production source and audit tables",
        85,
        tables
    )

    print("  Production database integrity passed.")


# ============================================================
# 06. DATASET INVENTORY CERTIFICATION
# ============================================================

def validate_inventory(grains, manifest):

    records = read_csv(
        VALIDATION / INVENTORY_NAME
    )

    check(
        "Dataset inventory records",
        24,
        len(records)
    )

    inventory = {}

    for record in records:

        view = record["Source_SQL_View"]

        check(
            f"{view}: unique inventory record",
            False,
            view in inventory
        )

        check(
            f"{view}: certified view exists",
            True,
            view in grains
        )

        grain = grains[view]

        filename = record["Filename"]

        check(
            f"{view}: filename",
            view + ".csv",
            filename
        )

        check(
            f"{view}: dataset name",
            view,
            record["Dataset"]
        )

        check(
            f"{view}: certified rows",
            grain["Rows"],
            int(record["Rows"])
        )

        check(
            f"{view}: certified columns",
            grain["Columns"],
            int(record["Columns"])
        )

        check(
            f"{view}: certified analytical key",
            grain["Keys"],
            record["Analytical_Key"].split("|")
        )

        check(
            f"{view}: certified cell count",
            grain["Rows"] * grain["Columns"],
            int(record["Cells"])
        )

        check(
            f"{view}: inventory unique keys",
            grain["Rows"],
            int(record["Unique_Keys"])
        )

        check(
            f"{view}: inventory duplicate keys",
            0,
            int(record["Duplicate_Keys"])
        )

        check(
            f"{view}: technical source certification",
            True,
            parse_bool(
                record["Technical_Source_Certified"]
            )
        )

        check(
            f"{view}: business approval boundary",
            False,
            parse_bool(record["Business_Approved"])
        )

        path = DATASETS / filename

        check(
            f"{view}: file size",
            int(record["File_Size_Bytes"]),
            path.stat().st_size
        )

        check(
            f"{view}: manifest and inventory hash",
            manifest["Files"][f"Datasets/{filename}"],
            record["SHA256"]
        )

        inventory[view] = record

    check(
        "Inventory view coverage",
        set(grains),
        set(inventory)
    )

    for field in ("Rows", "Columns", "Cells"):

        check(
            f"Inventory total {field}",
            EXPECTED_TOTALS[field],
            sum(
                int(record[field])
                for record in records
            )
        )

    check(
        "Inventory total null cells",
        EXPECTED_TOTALS["Null_Cells"],
        sum(
            int(record["Null_Cells"])
            for record in records
        )
    )

    return inventory


# ============================================================
# 07. INDEPENDENT CSV VALUE DECODING
# ============================================================

def decode_text(value):

    output = []
    index = 0

    while index < len(value):

        character = value[index]

        if character == "\\":

            if (
                index + 1 >= len(value)
                or value[index + 1] != "\\"
            ):

                raise ValueError(
                    "Invalid escaped text"
                )

            output.append("\\")
            index += 2

        else:

            output.append(character)
            index += 1

    return "".join(output)


def compare_value(exported, source):

    if source is None:

        return exported == NULL_TOKEN

    if exported == NULL_TOKEN:

        return False

    if type(source) is int:

        try:

            return (
                int(exported) == source
                and exported == str(source)
            )

        except ValueError:

            return False

    if type(source) is float:

        try:

            value = float(exported)

            return (
                math.isfinite(value)
                and math.isfinite(source)
                and value.hex() == source.hex()
                and exported == repr(source)
            )

        except ValueError:

            return False

    if type(source) is str:

        try:

            return decode_text(exported) == source

        except ValueError:

            return False

    return False


# ============================================================
# 08. INDEPENDENT CELL-LEVEL RECONCILIATION
# ============================================================

def reconcile_dataset(
    connection,
    view,
    inventory,
    grain
):

    path = DATASETS / inventory["Filename"]

    schema = connection.execute(
        f"PRAGMA table_info({quote(view)})"
    ).fetchall()

    columns = [row[1] for row in schema]

    VIEW_COLUMNS[view] = columns

    keys = grain["Keys"]

    key_positions = [
        columns.index(key)
        for key in keys
    ]

    check(
        f"{view}: source column count",
        grain["Columns"],
        len(columns)
    )

    profiles = [
        Counter()
        for _ in columns
    ]

    key_values = set()

    identifier_positions = {
        index: column
        for index, column in enumerate(columns)
        if column.endswith("ID")
        or column in keys
    }

    identifier_counters = {
        column: Counter()
        for column in identifier_positions.values()
    }

    query = (
        f"SELECT * FROM {quote(view)} ORDER BY "
        + ", ".join(quote(key) for key in keys)
    )

    source_cursor = connection.execute(query)

    row_count = 0
    cell_count = 0
    null_count = 0
    empty_text_count = 0
    monetary_count = 0
    monetary_differences = 0
    differences = 0
    duplicate_keys = 0
    null_keys = 0

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.reader(file, strict=True)

        header = next(reader)

        check(
            f"{view}: exact CSV header",
            columns,
            header
        )

        for source_row, export_row in zip_longest(
            source_cursor,
            reader,
            fillvalue=MISSING
        ):

            row_count += 1

            if (
                source_row is MISSING
                or export_row is MISSING
            ):

                raise RuntimeError(
                    f"{view}: source/export row count mismatch"
                )

            if len(export_row) != len(columns):

                raise RuntimeError(
                    f"{view}: malformed CSV row "
                    f"{row_count}"
                )

            key = tuple(
                source_row[position]
                for position in key_positions
            )

            if any(value is None for value in key):
                null_keys += 1

            if key in key_values:
                duplicate_keys += 1

            key_values.add(key)

            for index, column in enumerate(columns):

                source_value = source_row[index]
                exported_value = export_row[index]

                kind = storage_type(source_value)

                profiles[index][kind] += 1

                cell_count += 1

                if source_value is None:
                    null_count += 1

                if (
                    type(source_value) is str
                    and source_value == ""
                ):

                    empty_text_count += 1

                if index in identifier_positions:

                    identifier_counters[column][
                        source_value
                    ] += 1

                monetary = column.endswith("Minor")

                if monetary:

                    monetary_count += 1

                    if source_value is not None:

                        if (view, column) == RATE_FIELD:

                            if kind not in {
                                "INTEGER", "REAL"
                            }:

                                raise RuntimeError(
                                    f"{view}.{column}: "
                                    "invalid monetary rate type"
                                )

                        elif kind != "INTEGER":

                            raise RuntimeError(
                                f"{view}.{column}: "
                                "noninteger monetary amount"
                            )

                matched = compare_value(
                    exported_value,
                    source_value
                )

                if not matched:

                    differences += 1

                    if monetary:
                        monetary_differences += 1

                    if len(EXCEPTIONS) < 10000:

                        EXCEPTIONS.append({
                            "Dataset": view,
                            "Row_Number": row_count,
                            "Column": column,
                            "Expected": repr(source_value),
                            "Actual": repr(exported_value),
                        })

    expected_rows = grain["Rows"]
    expected_columns = grain["Columns"]

    checks = [
        ("rows", expected_rows, row_count),
        (
            "cells",
            expected_rows * expected_columns,
            cell_count
        ),
        (
            "null cells",
            int(inventory["Null_Cells"]),
            null_count
        ),
        (
            "empty text cells",
            int(inventory["Empty_Text_Cells"]),
            empty_text_count
        ),
        ("unique keys", expected_rows, len(key_values)),
        ("duplicate keys", 0, duplicate_keys),
        ("null analytical keys", 0, null_keys),
        ("cell differences", 0, differences),
        ("monetary differences", 0, monetary_differences),
    ]

    statuses = []

    for label, expected, actual in checks:

        statuses.append(
            check(
                f"{view}: independent {label}",
                expected,
                actual,
                fatal=False
            )
        )

    for index, column in enumerate(columns):

        COLUMN_PROFILES[(view, column)] = {
            "Position": index + 1,
            "Declared_SQL_Type": schema[index][2],
            "Rows": row_count,
            "Counts": profiles[index],
            "Analytical_Key": column in keys,
        }

    for column, counter in (
        identifier_counters.items()
    ):

        KEY_COUNTERS[(view, column)] = counter

    passed = all(statuses)

    DATASET_RESULTS.append({
        "Dataset": view,
        "Rows": row_count,
        "Columns": len(columns),
        "Cells": cell_count,
        "Analytical_Key": "|".join(keys),
        "Unique_Keys": len(key_values),
        "Duplicate_Keys": duplicate_keys,
        "Null_Keys": null_keys,
        "Null_Cells": null_count,
        "Empty_Text_Cells": empty_text_count,
        "Status": "PASS" if passed else "FAIL",
    })

    CELL_RESULTS.append({
        "Dataset": view,
        "Rows_Reconciled": row_count,
        "Cells_Reconciled": cell_count,
        "Null_Cells_Reconciled": null_count,
        "Monetary_Cells_Reconciled": monetary_count,
        "Monetary_Differences": monetary_differences,
        "Differences": differences,
        "Status": "PASS" if passed else "FAIL",
    })

    print(
        f"  {view}: "
        f"{cell_count:,} cells; "
        f"{differences:,} differences"
    )

    if not passed:

        raise RuntimeError(
            f"{view}: independent reconciliation failed"
        )


# ============================================================
# 09. HISTORICAL RECONCILIATION COMPARISON
# ============================================================

def validate_previous_reconciliation():

    previous = read_csv(
        VALIDATION
        / "649_manufacturing_export_reconciliation.csv"
    )

    check(
        "Historical reconciliation records",
        24,
        len(previous)
    )

    previous_registry = {
        row["Dataset"]: row
        for row in previous
    }

    check(
        "Historical reconciliation unique datasets",
        24,
        len(previous_registry)
    )

    for current in CELL_RESULTS:

        view = current["Dataset"]
        old = previous_registry[view]

        for field in (
            "Rows_Reconciled",
            "Cells_Reconciled",
            "Null_Cells_Reconciled",
            "Monetary_Cells_Reconciled",
            "Monetary_Differences",
            "Differences",
        ):

            check(
                f"{view}: historical {field}",
                int(old[field]),
                current[field]
            )

        check(
            f"{view}: historical reconciliation status",
            "PASS",
            old["Status"]
        )

    exceptions = read_csv(
        VALIDATION
        / "650_manufacturing_export_exceptions.csv"
    )

    check(
        "Historical export exceptions",
        0,
        len(exceptions)
    )

    previous_controls = read_csv(
        VALIDATION
        / "652_manufacturing_export_controls.csv"
    )

    check(
        "Historical export controls",
        438,
        len(previous_controls)
    )

    check(
        "Historical passed export controls",
        438,
        sum(
            row["Status"] == "PASS"
            for row in previous_controls
        )
    )


# ============================================================
# 10. DATA DICTIONARY CERTIFICATION
# ============================================================

def validate_dictionary():

    records = read_csv(
        DOCUMENTATION
        / "648_manufacturing_data_dictionary.csv"
    )

    check(
        "Data dictionary records",
        273,
        len(records)
    )

    observed_fields = set()

    for record in records:

        view = record["Dataset"]
        column = record["Column_Name"]

        field = (view, column)

        check(
            f"{view}.{column}: unique dictionary field",
            False,
            field in observed_fields
        )

        observed_fields.add(field)

        profile = COLUMN_PROFILES[field]
        counts = profile["Counts"]

        prefix = f"{view}.{column}"

        expected_values = {
            "Column_Position": profile["Position"],
            "Rows": profile["Rows"],
            "Null_Count": counts["NULL"],
            "Integer_Count": counts["INTEGER"],
            "Real_Count": counts["REAL"],
            "Text_Count": counts["TEXT"],
        }

        for name, expected in expected_values.items():

            check(
                f"{prefix}: dictionary {name}",
                expected,
                int(record[name])
            )

        check(
            f"{prefix}: declared SQL type",
            profile["Declared_SQL_Type"],
            record["Declared_SQL_Type"]
        )

        check(
            f"{prefix}: analytical key designation",
            profile["Analytical_Key"],
            parse_bool(record["Analytical_Key"])
        )

        check(
            f"{prefix}: currency not confirmed",
            False,
            parse_bool(record["Currency_Confirmed"])
        )

        check(
            f"{prefix}: business KPI not approved",
            False,
            parse_bool(record["Business_KPI_Approved"])
        )

        nonnull_types = {
            kind
            for kind in ("INTEGER", "REAL", "TEXT")
            if counts[kind] > 0
        }

        if field == RATE_FIELD:

            expected_import = "Decimal Number"

        elif column.endswith("Minor"):

            expected_import = "Whole Number"

        elif nonnull_types == {"INTEGER"}:

            expected_import = "Whole Number"

        elif (
            nonnull_types
            and nonnull_types <= {"INTEGER", "REAL"}
        ):

            expected_import = "Decimal Number"

        elif nonnull_types == {"TEXT"}:

            expected_import = "Text"

        elif not nonnull_types:

            expected_import = "Nullable / inspect"

        else:

            expected_import = "Mixed / review"

        check(
            f"{prefix}: recommended import type",
            expected_import,
            record["Recommended_Import_Type"]
        )

        DICTIONARY_RESULTS.append({
            "Dataset": view,
            "Column_Name": column,
            "Rows": profile["Rows"],
            "Null_Count": counts["NULL"],
            "Integer_Count": counts["INTEGER"],
            "Real_Count": counts["REAL"],
            "Text_Count": counts["TEXT"],
            "Recommended_Import_Type": expected_import,
            "Status": "PASS",
        })

    check(
        "Complete dictionary field coverage",
        set(COLUMN_PROFILES),
        observed_fields
    )

    print(
        f"  Data dictionary fields certified: "
        f"{len(records)}"
    )


# ============================================================
# 11. ANALYTICAL RELATIONSHIP CERTIFICATION
# ============================================================

def get_counter(connection, view, column):

    key = (view, column)

    if key not in KEY_COUNTERS:

        check(
            f"{view}.{column}: relationship field exists",
            True,
            column in VIEW_COLUMNS[view]
        )

        query = (
            f"SELECT {quote(column)}, COUNT(*) "
            f"FROM {quote(view)} "
            f"GROUP BY {quote(column)}"
        )

        KEY_COUNTERS[key] = Counter({
            value: count
            for value, count
            in connection.execute(query)
        })

    return KEY_COUNTERS[key]


def validate_relationships(connection, grains):

    records = read_csv(
        DOCUMENTATION
        / "651_manufacturing_relationship_candidates.csv"
    )

    check(
        "Relationship candidate count",
        103,
        len(records)
    )

    observed = set()

    for record in records:

        parent = record["Parent_Dataset"]
        child = record["Child_Dataset"]

        parent_key = record["Parent_Key"]
        child_key = record["Child_Key"]

        identity = (
            parent,
            parent_key,
            child,
            child_key
        )

        check(
            f"{identity}: unique candidate",
            False,
            identity in observed
        )

        observed.add(identity)

        check(
            f"{identity}: distinct datasets",
            True,
            parent != child
        )

        check(
            f"{identity}: certified parent grain",
            [parent_key],
            grains[parent]["Keys"]
        )

        check(
            f"{identity}: matching candidate key name",
            parent_key,
            child_key
        )

        parent_counter = get_counter(
            connection,
            parent,
            parent_key
        )

        child_counter = get_counter(
            connection,
            child,
            child_key
        )

        parent_rows = sum(parent_counter.values())
        child_rows = sum(child_counter.values())

        nulls = child_counter.get(None, 0)

        unmatched = sum(
            count
            for value, count in child_counter.items()
            if value is not None
            and value not in parent_counter
        )

        distinct = sum(
            value is not None
            for value in child_counter
        )

        check(
            f"{identity}: parent key uniqueness",
            parent_rows,
            len(parent_counter)
        )

        check(
            f"{identity}: parent null keys",
            0,
            parent_counter.get(None, 0)
        )

        expected = {
            "Parent_Rows": parent_rows,
            "Child_Rows": child_rows,
            "Child_Null_Keys": nulls,
            "Child_Unmatched_Keys": unmatched,
            "Distinct_Child_Keys": distinct,
        }

        for field, value in expected.items():

            check(
                f"{identity}: {field}",
                value,
                int(record[field])
            )

        cardinality = (
            "One-to-One candidate"
            if distinct == child_rows - nulls
            else "One-to-Many candidate"
        )

        coverage = (
            "COMPLETE"
            if unmatched == 0
            else "PARTIAL"
        )

        check(
            f"{identity}: candidate cardinality",
            cardinality,
            record["Candidate_Cardinality"]
        )

        check(
            f"{identity}: technical key coverage",
            coverage,
            record["Technical_Key_Coverage"]
        )

        check(
            f"{identity}: relationship not approved",
            False,
            parse_bool(record["Relationship_Approved"])
        )

        check(
            f"{identity}: Power BI activation",
            "REQUIRES REVIEW",
            record["Power_BI_Activation"]
        )

        RELATIONSHIP_RESULTS.append({
            "Parent_Dataset": parent,
            "Parent_Key": parent_key,
            "Child_Dataset": child,
            "Child_Key": child_key,
            "Parent_Rows": parent_rows,
            "Child_Rows": child_rows,
            "Child_Null_Keys": nulls,
            "Child_Unmatched_Keys": unmatched,
            "Distinct_Child_Keys": distinct,
            "Candidate_Cardinality": cardinality,
            "Technical_Key_Coverage": coverage,
            "Relationship_Approved": False,
            "Status": "PASS",
        })

    expected_candidates = set()

    for parent, grain in grains.items():

        if len(grain["Keys"]) != 1:
            continue

        key = grain["Keys"][0]

        for child, columns in VIEW_COLUMNS.items():

            if child != parent and key in columns:

                expected_candidates.add(
                    (parent, key, child, key)
                )

    check(
        "Complete relationship candidate coverage",
        expected_candidates,
        observed
    )

    print(
        f"  Relationship candidates verified: "
        f"{len(records)}"
    )


# ============================================================
# 12. GOVERNANCE CERTIFICATION
# ============================================================

def validate_governance():

    records = read_csv(
        DOCUMENTATION
        / "manufacturing_governance_rules.csv"
    )

    check(
        "Governance rule count",
        14,
        len(records)
    )

    expected_areas = {
        "Analytical grain",
        "Monetary precision",
        "Currency",
        "Financial integration",
        "Capacity",
        "Material",
        "Variance",
        "Ratios",
        "Missing values",
        "Relationships",
        "Business certification",
        "Aggregation",
        "CSV import",
        "Quantity",
    }

    check(
        "Governance area coverage",
        expected_areas,
        {row["Area"] for row in records}
    )

    expected_ids = {
        f"MFG-{number:03}"
        for number in range(1, 15)
    }

    check(
        "Governance rule identifiers",
        expected_ids,
        {row["Rule_ID"] for row in records}
    )

    for record in records:

        check(
            f"{record['Rule_ID']}: documented requirement",
            True,
            bool(record["Requirement"].strip())
        )

        GOVERNANCE_RESULTS.append({
            **record,
            "Status": "PASS",
        })

    readme = (
        DOCUMENTATION / "README.md"
    ).read_text(encoding="utf-8")

    required_statements = [
        r"\N",
        "StandardCostPerUnitMinor",
        "Currency is unconfirmed",
        "No financial integration or business KPI approval",
        "Scheduled load is not actual utilization",
        "Material issues are not actual consumption",
        "Relationships are candidates only",
    ]

    for statement in required_statements:

        check(
            f"README governance: {statement}",
            True,
            statement in readme
        )

    print(
        f"  Governance rules verified: {len(records)}"
    )


# ============================================================
# 13. FINAL ACCEPTANCE CONTROLS
# ============================================================

def final_acceptance(before, after):

    totals = {
        "Datasets": len(DATASET_RESULTS),

        "Rows": sum(
            row["Rows"]
            for row in DATASET_RESULTS
        ),

        "Columns": sum(
            row["Columns"]
            for row in DATASET_RESULTS
        ),

        "Cells": sum(
            row["Cells_Reconciled"]
            for row in CELL_RESULTS
        ),

        "Monetary_Cells": sum(
            row["Monetary_Cells_Reconciled"]
            for row in CELL_RESULTS
        ),

        "Null_Cells": sum(
            row["Null_Cells_Reconciled"]
            for row in CELL_RESULTS
        ),

        "Dictionary_Fields":
            len(DICTIONARY_RESULTS),

        "Relationship_Candidates":
            len(RELATIONSHIP_RESULTS),

        "Governance_Rules":
            len(GOVERNANCE_RESULTS),

        "Manifest_Files":
            len(MANIFEST_RESULTS),
    }

    for name, expected in EXPECTED_TOTALS.items():

        check(
            f"Final acceptance: {name}",
            expected,
            totals[name],
            fatal=False
        )

    check(
        "Final acceptance: export differences",
        0,
        sum(
            row["Differences"]
            for row in CELL_RESULTS
        ),
        fatal=False
    )

    check(
        "Final acceptance: monetary differences",
        0,
        sum(
            row["Monetary_Differences"]
            for row in CELL_RESULTS
        ),
        fatal=False
    )

    check(
        "Final acceptance: duplicate analytical keys",
        0,
        sum(
            row["Duplicate_Keys"]
            for row in DATASET_RESULTS
        ),
        fatal=False
    )

    check(
        "Final acceptance: database preservation",
        True,
        before == after == EXPECTED_DATABASE_HASHES,
        fatal=False
    )

    check(
        "Final acceptance: no approved relationships",
        0,
        sum(
            row["Relationship_Approved"]
            for row in RELATIONSHIP_RESULTS
        ),
        fatal=False
    )

    return totals


# ============================================================
# 14. FINAL REPORT GENERATION
# ============================================================

def generate_reports(
    before,
    after,
    totals,
    error,
    start
):

    reports = [
        (
            "655_manufacturing_final_evidence.csv",
            EVIDENCE
        ),
        (
            "656_manufacturing_final_manifest_validation.csv",
            MANIFEST_RESULTS
        ),
        (
            "657_manufacturing_final_dataset_certification.csv",
            DATASET_RESULTS
        ),
        (
            "658_manufacturing_final_cell_reconciliation.csv",
            CELL_RESULTS
        ),
        (
            "659_manufacturing_final_dictionary_certification.csv",
            DICTIONARY_RESULTS
        ),
        (
            "660_manufacturing_final_relationship_review.csv",
            RELATIONSHIP_RESULTS
        ),
        (
            "661_manufacturing_final_governance_review.csv",
            GOVERNANCE_RESULTS
        ),
        (
            "662_manufacturing_final_exceptions.csv",
            EXCEPTIONS
        ),
        (
            "663_manufacturing_final_controls.csv",
            CONTROLS
        ),
    ]

    for filename, records in reports:

        write_csv(
            ARCHIVE / filename,
            records
        )

    report_hashes = {
        filename: sha256(ARCHIVE / filename)
        for filename, _ in reports
    }

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    unchanged = (
        before == after == EXPECTED_DATABASE_HASHES
    )

    passed = (
        error is None
        and failed == 0
        and unchanged
        and totals == EXPECTED_TOTALS
    )

    summary = {
        "Run_ID": RUN_ID,
        "Script": SCRIPT,
        "Script_Version": VERSION,
        "Previous_Export_Run_ID": EXPORT_RUN_ID,
        "Previous_Certification_Run_ID": CERT_RUN_ID,
        "Previous_Export_Summary_SHA256": SUMMARY_HASH,
        "Previous_Export_Manifest_SHA256": MANIFEST_HASH,
        "Database_Access": "READ ONLY",

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Manifest_Files_Verified":
            totals["Manifest_Files"],

        "Datasets_Certified":
            totals["Datasets"] if passed else 0,

        "Analytical_Rows_Inspected":
            totals["Rows"],

        "Analytical_Columns_Inspected":
            totals["Columns"],

        "Analytical_Cells_Reconciled":
            totals["Cells"],

        "Export_Differences": sum(
            row["Differences"]
            for row in CELL_RESULTS
        ),

        "Monetary_Cells_Reconciled":
            totals["Monetary_Cells"],

        "Monetary_Differences": sum(
            row["Monetary_Differences"]
            for row in CELL_RESULTS
        ),

        "Null_Cells_Reconciled":
            totals["Null_Cells"],

        "Duplicate_Analytical_Keys": sum(
            row["Duplicate_Keys"]
            for row in DATASET_RESULTS
        ),

        "Data_Dictionary_Fields_Verified":
            totals["Dictionary_Fields"],

        "Relationship_Candidates_Verified":
            totals["Relationship_Candidates"],

        "Relationships_Approved": 0,

        "Governance_Rules_Verified":
            totals["Governance_Rules"],

        "Controls_Assessed":
            len(CONTROLS),

        "Controls_Passed":
            len(CONTROLS) - failed,

        "Controls_Failed": failed,

        "Database_SHA256_Before": before,
        "Database_SHA256_After": after,
        "All_Databases_Unchanged": unchanged,

        "Source_Data_Modifications":
            0 if unchanged else None,

        "Production_SQL_Definitions_Modified":
            False if unchanged else None,

        "Monetary_Precision_Certified": passed,

        "Defined_Aggregation_Coverage_Certified":
            passed,

        "Analytical_Export_Certified": passed,

        "Currency_Confirmed": False,
        "Financial_Integration_Approved": False,
        "Business_Approval_Completed": False,
        "Business_KPIs_Certified": 0,

        "Technical_Validation_Passed": passed,
        "Final_Manufacturing_Certification": passed,
        "Manufacturing_Data_Engineering_Complete": passed,

        "Business_Certification": "NOT APPROVED",

        "Execution_Error": error,

        "Execution_Time_Seconds": round(
            time.monotonic() - start,
            2
        ),

        "Certified_Export_Directory": str(PACKAGE),
        "Run_Archive": str(ARCHIVE),

        "Report_SHA256": report_hashes,
    }

    summary_path = (
        ARCHIVE
        / "664_manufacturing_final_summary.json"
    )

    write_json(summary_path, summary)

    return passed, summary, summary_path


# ============================================================
# 15. FINAL CERTIFICATE AND SAFE PUBLICATION
# ============================================================

def publish_certificate(summary, summary_path):

    certificate = {
        **summary,

        "Certificate_Type":
            "Manufacturing Final Technical Certification",

        "Certificate_Scope":
            (
                "Manufacturing SQL technical validation, "
                "defined aggregation coverage, "
                "analytical export reconciliation, "
                "metadata and governance verification."
            ),

        "Certification_Limitations": [
            "Currency remains unconfirmed.",
            "Financial integration remains unapproved.",
            "Relationship candidates require semantic review.",
            "Business KPIs remain uncertified.",
            "Scheduled load is not actual utilization.",
            "Recorded material issues are not actual consumption.",
        ],

        "Summary_SHA256": sha256(summary_path),

        "Certified_At":
            datetime.now().astimezone().isoformat(),
    }

    certificate_path = (
        ARCHIVE
        / "665_manufacturing_final_certificate.json"
    )

    write_json(certificate_path, certificate)

    pointer = {
        "Department": "Manufacturing",
        "Certification_Run_ID": RUN_ID,
        "Certified_Export_Run_ID": EXPORT_RUN_ID,
        "Technical_Certification": True,
        "Final_Manufacturing_Certification": True,
        "Business_Certification": False,
        "Certified_Export_Directory": str(PACKAGE),
        "Certificate_Path": str(certificate_path),
        "Certificate_SHA256": sha256(certificate_path),
        "Summary_SHA256": sha256(summary_path),
        "Export_Manifest_SHA256": MANIFEST_HASH,
    }

    published = []

    temporary_pointer = MFG / (
        f".Latest_Certified_Run_{RUN_ID}.tmp"
    )

    try:

        for filename, expected_hash in (
            summary["Report_SHA256"].items()
        ):

            if sha256(
                ARCHIVE / filename
            ) != expected_hash:

                raise RuntimeError(
                    f"Final report changed: {filename}"
                )

        for source in sorted(ARCHIVE.iterdir()):

            if not source.is_file():
                continue

            destination = VAL / (
                RUN_ID + "_" + source.name
            )

            with destination.open("xb") as file:

                published.append(destination)
                file.write(source.read_bytes())

            if sha256(destination) != sha256(source):

                raise RuntimeError(
                    f"Publication mismatch: {destination}"
                )

        write_json(
            temporary_pointer,
            pointer
        )

        if LATEST_POINTER.exists():

            backup = (
                ARCHIVE
                / "Previous_Latest_Certified_Run.json"
            )

            backup.write_bytes(
                LATEST_POINTER.read_bytes()
            )

        temporary_pointer.replace(LATEST_POINTER)

    except Exception:

        for path in published:

            path.unlink(missing_ok=True)

        temporary_pointer.unlink(missing_ok=True)

        certificate_path.unlink(missing_ok=True)

        raise

    return certificate_path


# ============================================================
# 16. MAIN EXECUTION
# ============================================================

def main():

    start = time.monotonic()

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False
    )

    before = {}
    after = {}
    connection = None
    error = None

    print("=" * 75)

    print(
        "ENTERPRISE BUSINESS HEALTH INTELLIGENCE"
    )

    print(
        "SCRIPT 36 - MANUFACTURING FINAL CERTIFICATION"
    )

    print("=" * 75)

    print(f"Version: {VERSION}")
    print(f"Run ID: {RUN_ID}")
    print(f"Export run: {EXPORT_RUN_ID}")
    print("Database access: READ ONLY")
    print(f"Archive: {ARCHIVE}")

    try:

        print(
            "\n[1/12] Historical certification continuity"
        )

        summary, manifest, grains = (
            validate_prerequisites()
        )

        print(
            "\n[2/12] Database continuity"
        )

        before = database_hashes()

        check(
            "Initial database hashes",
            EXPECTED_DATABASE_HASHES,
            before
        )

        print(
            "\n[3/12] Export manifest certification"
        )

        validate_manifest(manifest)

        print(
            "\n[4/12] Production database inspection"
        )

        connection = sqlite3.connect(
            DATABASES["Production"].resolve().as_uri()
            + "?mode=ro",
            uri=True
        )

        inspect_database(
            connection,
            grains
        )

        print(
            "\n[5/12] Dataset inventory certification"
        )

        inventory = validate_inventory(
            grains,
            manifest
        )

        print(
            "\n[6/12] Independent cell reconciliation"
        )

        for view, record in inventory.items():

            reconcile_dataset(
                connection,
                view,
                record,
                grains[view]
            )

        print(
            "\n[7/12] Historical reconciliation comparison"
        )

        validate_previous_reconciliation()

        print(
            "\n[8/12] Data dictionary certification"
        )

        validate_dictionary()

        print(
            "\n[9/12] Analytical relationship review"
        )

        validate_relationships(
            connection,
            grains
        )

        print(
            "\n[10/12] Governance certification"
        )

        validate_governance()

        check(
            "All validation stages completed",
            True,
            True
        )

    except Exception as exc:

        error = (
            f"{type(exc).__name__}: {exc}"
        )

        traceback.print_exc()

        check(
            "All validation stages completed",
            True,
            False,
            fatal=False
        )

    finally:

        if connection is not None:

            connection.close()

    print(
        "\n[11/12] Final database and package preservation"
    )

    try:

        after = database_hashes()

        check(
            "Final database hashes",
            EXPECTED_DATABASE_HASHES,
            after
        )

        check(
            "All databases unchanged",
            before,
            after
        )

        for record in MANIFEST_RESULTS:

            path = safe_package_path(
                record["Relative_Path"]
            )

            check(
                "Final package preservation: "
                + record["Relative_Path"],
                record["Expected_SHA256"],
                sha256(path)
            )

        verify_hash(
            VALIDATION / SUMMARY_NAME,
            SUMMARY_HASH
        )

        verify_hash(
            VALIDATION / MANIFEST_NAME,
            MANIFEST_HASH
        )

    except Exception as exc:

        if error is None:

            error = (
                f"{type(exc).__name__}: {exc}"
            )

        traceback.print_exc()

    totals = final_acceptance(
        before,
        after
    )

    print(
        "\n[12/12] Final certification and publication"
    )

    passed, final_summary, summary_path = (
        generate_reports(
            before,
            after,
            totals,
            error,
            start
        )
    )

    certificate_path = None

    if passed:

        try:

            certificate_path = publish_certificate(
                final_summary,
                summary_path
            )

        except Exception as exc:

            passed = False

            traceback.print_exc()

            final_summary.update({
                "Datasets_Certified": 0,
                "Monetary_Precision_Certified": False,
                "Defined_Aggregation_Coverage_Certified": False,
                "Analytical_Export_Certified": False,
                "Technical_Validation_Passed": False,
                "Final_Manufacturing_Certification": False,
                "Manufacturing_Data_Engineering_Complete": False,
                "Execution_Error":
                    f"Publication failure: {exc}",
            })

            write_json(
                summary_path,
                final_summary
            )

    print("\n" + "=" * 75)

    print(
        "MANUFACTURING FINAL CERTIFICATION"
    )

    print("=" * 75)

    print(
        json.dumps(
            final_summary,
            indent=2
        )
    )

    print("=" * 75)

    if passed:

        print(
            "SCRIPT 36 COMPLETED SUCCESSFULLY."
        )

        print(
            "MANUFACTURING FINAL TECHNICAL "
            "CERTIFICATION PASSED."
        )

        print(
            "Manufacturing data engineering complete."
        )

        print(
            "Business KPI certification remains pending."
        )

        print(
            f"Final certificate: {certificate_path}"
        )

        print(
            f"Certified package pointer: {LATEST_POINTER}"
        )

        print(
            f"Archive: {ARCHIVE}"
        )

        return 0

    print(
        "SCRIPT 36 DID NOT PASS."
    )

    print(
        "Review archived certification evidence."
    )

    print(
        "Do not treat the manufacturing export "
        "as finally certified."
    )

    print(
        f"Archive: {ARCHIVE}"
    )

    return 1


if __name__ == "__main__":

    raise SystemExit(main())