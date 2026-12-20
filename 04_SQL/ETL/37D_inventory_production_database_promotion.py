
"""
===========================================================================
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
===========================================================================

Script: 37D_inventory_production_database_promotion.py
Version: 1.0
Department: Inventory and Warehouse Management
Stage: Controlled Production Database Promotion

Prerequisite:
    Script 37C2 Version 1.2
    Successful run: 20261212_082042_475560

Purpose:
    Promote the independently validated inventory analytical database
    into the enterprise production environment.

Governance:
    - No source data modification.
    - No SQL definition modification.
    - Preserve all five development databases.
    - Verify existing production tables and analytical views.
    - Create verified production backup.
    - Perform atomic database replacement.
    - Roll back production on post-promotion validation failure.
    - No business KPI certification.
    - No inventory valuation certification.
    - No actual stock-on-hand certification.

Dependencies:
    Python standard library only.

===========================================================================
"""

import csv
import hashlib
import json
import os
import shutil
import sqlite3
import struct
import sys
import time
import traceback

from datetime import datetime
from pathlib import Path


# =========================================================================
# 01. CONFIGURATION
# =========================================================================

SCRIPT = "37D"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_DIR = ROOT / "04_SQL"
DATABASE_DIR = SQL_DIR / "Database"
DEVELOPMENT_DIR = DATABASE_DIR / "Development"
VALIDATION_DIR = SQL_DIR / "Validation"
BACKUP_DIR = DATABASE_DIR / "Backups"

PREVIOUS_RUN_ID = "20261212_082042_475560"

PREVIOUS_ARCHIVE = (
    BACKUP_DIR
    / "Inventory_Independent_Aggregation_Validation_Runs"
    / PREVIOUS_RUN_ID
)

PREVIOUS_SUMMARY_NAME = (
    "721_inventory_consolidated_validation_summary.json"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

RUN_ARCHIVE = (
    BACKUP_DIR
    / "Inventory_Production_Promotion_Runs"
    / RUN_ID
)

DATABASES = {
    "Production": (
        DATABASE_DIR / "enterprise_business_health.db"
    ),
    "Finance Development": (
        DEVELOPMENT_DIR / "enterprise_business_health_dev.db"
    ),
    "Sales Development": (
        DEVELOPMENT_DIR
        / "enterprise_business_health_sales_dev.db"
    ),
    "Procurement Development": (
        DEVELOPMENT_DIR
        / "enterprise_business_health_procurement_dev.db"
    ),
    "Manufacturing Development": (
        DEVELOPMENT_DIR
        / "enterprise_business_health_manufacturing_dev.db"
    ),
    "Inventory Development": (
        DEVELOPMENT_DIR
        / "enterprise_business_health_inventory_dev.db"
    ),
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

    "Inventory Development":
        "7E1C3547B4C6C29EB65BFBE1952024FE76359E3EA86CAACA4F6A1BF33341D998",
}

EXPECTED_REPORT_HASHES = {
    "713_inventory_aggregation_evidence.csv":
        "B42CCB076E1E3DFBAD834A24CD3F04CC5D94E06C8E2DC5B57F41F0424A675B49",

    "714_inventory_aggregation_reconciliation.csv":
        "5D965E80750DFC257AE791B6391DD291344F05B5AB0C2171218AED05D40BDFF6",

    "715_inventory_aggregation_exceptions.csv":
        "E8D79517FFF159250B4CCA609212A498C7B8C015E24B1F47CC259725D60B5A65",

    "716_inventory_aggregation_grain_validation.csv":
        "2213B4A2BB2260F3BC0C3658EE6D5EFC0E58D61AC9E8D04D27BEF29E2C599253",

    "717_inventory_consolidated_benchmarks.csv":
        "257991E0B45E69E1F47B5C21DF206E3B99E7FED9FC9C69D69499354A3836DA55",

    "718_inventory_consolidated_column_coverage.csv":
        "B063FD546BEB3E03B2ACA7BA2EC83F425B7A7B3499EBAFD5109C9D1786A0143D",

    "719_inventory_aggregation_standards.csv":
        "B986B81CFB05DC5AE2F77834F6A5B355B644572F85E5832F3C8EF90009A2FC24",

    "720_inventory_aggregation_controls.csv":
        "0E46C286D610FFBFA2BECDC961E4C6019B4ECFB639E2388EDB2E8036393DEE15",
}

PRODUCTION = DATABASES["Production"]
INVENTORY_DEVELOPMENT = DATABASES["Inventory Development"]

PRODUCTION_BACKUP = (
    RUN_ARCHIVE / "enterprise_business_health_pre_inventory.db"
)

STAGED_DATABASE = (
    DATABASE_DIR
    / f".enterprise_inventory_promotion_{RUN_ID}.tmp"
)

ROLLBACK_DATABASE = (
    DATABASE_DIR
    / f".enterprise_inventory_rollback_{RUN_ID}.tmp"
)

LOCK_FILE = DATABASE_DIR / ".inventory_production_promotion.lock"

EXPECTED_TABLES = 85
EXPECTED_SOURCE_ROWS = 2270350

EXPECTED_EXISTING_VIEWS = 72
EXPECTED_EXISTING_VIEW_ROWS = 1894178
EXPECTED_EXISTING_VIEW_CELLS = 41182533

EXPECTED_INVENTORY_VIEWS = 25
EXPECTED_INVENTORY_ROWS = 689847
EXPECTED_INVENTORY_COLUMNS = 348
EXPECTED_INVENTORY_CELLS = 10489746

EXPECTED_TOTAL_VIEWS = 97
EXPECTED_TOTAL_VIEW_ROWS = 2584025
EXPECTED_TOTAL_VIEW_CELLS = 51672279

EXPECTED_INDEPENDENT_CONTROLS = 20615
EXPECTED_INDEPENDENT_BENCHMARKS = 41

FETCH_SIZE = 10000


# =========================================================================
# 02. EXPECTED INVENTORY VIEW DEFINITIONS
# =========================================================================

# Format:
#     view name: (expected rows, expected columns, analytical key)

INVENTORY_VIEWS = {

    "vw_inv_item": (
        266, 15,
        ("ItemID",)
    ),

    "vw_inv_warehouse": (
        2, 6,
        ("WarehouseID",)
    ),

    "vw_inv_policy": (
        478, 19,
        ("InventoryPolicyID",)
    ),

    "vw_inv_policy_coverage": (
        532, 10,
        ("ItemID", "WarehouseID")
    ),

    "vw_inv_demand_forecast": (
        66496, 18,
        ("DemandForecastID",)
    ),

    "vw_inv_forecast_weekly": (
        66496, 9,
        ("ItemID", "WarehouseID", "ForecastWeekStartDate")
    ),

    "vw_inv_material_requirement": (
        53852, 14,
        ("MaterialRequirementPlanID",)
    ),

    "vw_inv_supply_recommendation": (
        18732, 25,
        ("SupplyPlanRecommendationID",)
    ),

    "vw_inv_projected_shortage": (
        18732, 12,
        ("SupplyPlanRecommendationID",)
    ),

    "vw_inv_replenishment_priority": (
        18732, 15,
        ("SupplyPlanRecommendationID",)
    ),

    "vw_inv_recommendation_conversion": (
        18732, 13,
        ("SupplyPlanRecommendationID",)
    ),

    "vw_inv_goods_receipt": (
        27683, 8,
        ("GoodsReceiptID",)
    ),

    "vw_inv_goods_receipt_line": (
        29597, 16,
        ("SourceLineID",)
    ),

    "vw_inv_production_receipt": (
        17352, 16,
        ("SourceLineID",)
    ),

    "vw_inv_material_issue": (
        70126, 16,
        ("SourceLineID",)
    ),

    "vw_inv_shipment": (
        27503, 16,
        ("SourceLineID",)
    ),

    "vw_inv_sales_return": (
        637, 16,
        ("SourceLineID",)
    ),

    "vw_inv_recorded_movement": (
        145215, 20,
        ("MovementEventID",)
    ),

    "vw_inv_monthly_movement": (
        21610, 12,
        (
            "MovementMonth",
            "ItemID",
            "WarehouseID",
            "UnitOfMeasure",
            "MovementType",
        )
    ),

    "vw_inv_item_warehouse_movement": (
        462, 10,
        ("ItemID", "WarehouseID", "UnitOfMeasure")
    ),

    "vw_inv_policy_risk": (
        18732, 13,
        ("SupplyPlanRecommendationID",)
    ),

    "vw_inv_planning_performance": (
        67574, 11,
        ("ItemID", "WarehouseID", "PlanningWeek", "UnitOfMeasure")
    ),

    "vw_inv_warehouse_performance": (
        2, 11,
        ("WarehouseID",)
    ),

    "vw_inv_item_performance": (
        266, 15,
        ("ItemID",)
    ),

    "vw_inv_monthly_performance": (
        38, 12,
        ("ReportingMonth",)
    ),
}


# =========================================================================
# 03. REPORT DEFINITIONS
# =========================================================================

REPORT_NAMES = {
    "evidence": "722_inventory_promotion_evidence.csv",
    "tables": "723_inventory_source_table_preservation.csv",
    "existing_views": "724_inventory_existing_view_preservation.csv",
    "inventory_views": "725_inventory_promoted_view_inventory.csv",
    "keys": "726_inventory_promoted_key_validation.csv",
    "databases": "727_inventory_database_fingerprints.csv",
    "governance": "728_inventory_promotion_governance.csv",
    "controls": "729_inventory_promotion_controls.csv",
    "events": "730_inventory_promotion_events.csv",
    "summary": "731_inventory_production_promotion_summary.json",
}

REPORT_FIELDS = {
    "evidence": [
        "Evidence",
        "Path",
        "Expected_SHA256",
        "Actual_SHA256",
        "Status",
    ],

    "tables": [
        "Table",
        "Production_Rows",
        "Candidate_Rows",
        "Columns",
        "Cells",
        "Schema_Match",
        "Production_SHA256",
        "Candidate_SHA256",
        "Status",
    ],

    "existing_views": [
        "View",
        "Production_Rows",
        "Candidate_Rows",
        "Columns",
        "Cells",
        "Schema_Match",
        "Production_SHA256",
        "Candidate_SHA256",
        "Status",
    ],

    "inventory_views": [
        "View",
        "Expected_Rows",
        "Actual_Rows",
        "Expected_Columns",
        "Actual_Columns",
        "Cells",
        "Analytical_Key",
        "Content_SHA256",
        "Status",
    ],

    "keys": [
        "View",
        "Analytical_Key",
        "Rows",
        "Null_Key_Rows",
        "Unique_Keys",
        "Duplicate_Excess_Rows",
        "Status",
    ],

    "databases": [
        "Database",
        "Path",
        "SHA256_Before",
        "SHA256_After",
        "Expected_SHA256_After",
        "Status",
    ],

    "governance": [
        "Rule",
        "Status",
        "Description",
    ],

    "controls": [
        "Control_ID",
        "Category",
        "Control",
        "Expected",
        "Actual",
        "Status",
    ],

    "events": [
        "Timestamp",
        "Event",
        "Details",
    ],
}

REPORTS = {
    name: []
    for name in REPORT_FIELDS
}

CONTROLS = REPORTS["controls"]


# =========================================================================
# 04. GENERAL UTILITIES
# =========================================================================

def timestamp():
    return datetime.now().isoformat(timespec="seconds")


def event(name, details=""):

    REPORTS["events"].append({
        "Timestamp": timestamp(),
        "Event": name,
        "Details": str(details),
    })


def sha256_file(path):

    path = Path(path)

    digest = hashlib.sha256()

    with path.open("rb") as handle:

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
            f"Control failed: {name}. "
            f"Expected={expected!r}; Actual={actual!r}"
        )


def failed_controls():

    return [
        row for row in CONTROLS
        if row["Status"] == "FAIL"
    ]


def require_all_controls():

    failures = failed_controls()

    if failures:

        raise RuntimeError(
            f"{len(failures)} validation controls failed."
        )


def quote_identifier(value):

    return '"' + str(value).replace('"', '""') + '"'


def write_csv(path, rows, fields):

    with Path(path).open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=fields,
            extrasaction="raise",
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


def read_json(path):

    with Path(path).open(
        "r",
        encoding="utf-8-sig"
    ) as handle:

        return json.load(handle)


def sync_file(path):

    with Path(path).open("r+b") as handle:

        handle.flush()
        os.fsync(handle.fileno())


def verified_copy(source, destination, expected_hash):

    source = Path(source)
    destination = Path(destination)

    if destination.exists():

        raise FileExistsError(
            f"Destination already exists: {destination}"
        )

    shutil.copy2(source, destination)

    sync_file(destination)

    actual_hash = sha256_file(destination)

    if actual_hash != expected_hash:

        raise RuntimeError(
            f"Copied file fingerprint mismatch: {destination}"
        )

    return actual_hash


def database_hashes():

    return {
        name: sha256_file(path)
        for name, path in DATABASES.items()
    }


def database_sidecars(path):

    path = Path(path)

    return [
        str(candidate)
        for candidate in (
            Path(str(path) + "-wal"),
            Path(str(path) + "-shm"),
            Path(str(path) + "-journal"),
        )
        if candidate.exists()
    ]


def verify_no_sidecars():

    for name, path in DATABASES.items():

        require(
            f"{name}: SQLite sidecar files",
            [],
            database_sidecars(path),
            "Database Safety",
        )


def open_readonly(path):

    uri = Path(path).resolve().as_uri() + "?mode=ro"

    connection = sqlite3.connect(
        uri,
        uri=True,
        timeout=30,
    )

    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA busy_timeout = 30000")

    return connection


# =========================================================================
# 05. HISTORICAL EVIDENCE VERIFICATION
# =========================================================================

def verify_previous_validation():

    summary_path = (
        PREVIOUS_ARCHIVE / PREVIOUS_SUMMARY_NAME
    )

    require(
        "Previous validation summary exists",
        True,
        summary_path.is_file(),
        "Historical Evidence",
    )

    summary = read_json(summary_path)

    expected_values = {
        "Run_ID": PREVIOUS_RUN_ID,
        "Script": "37C2",
        "Script_Version": "1.2",
        "Historical_Evidence_Files_Verified": 8,
        "Controls_Assessed": 1366,
        "Controls_Passed": 1366,
        "Controls_Failed": 0,
        "Combined_Controls_Passed": 20615,
        "Combined_Views_Assessed": 25,
        "Combined_Independently_Reconciled_Fields": 348,
        "Supplementary_Aggregate_Rows": 156980,
        "Combined_Independent_Cell_Comparisons": 10489746,
        "Combined_Independent_Cell_Differences": 0,
        "Combined_Monetary_Fields": 10,
        "Combined_Monetary_Comparisons": 313034,
        "Combined_Monetary_Differences": 0,
        "Combined_Benchmarks_Passed": 41,
        "Movement_Exclusions_Explained": 6,
        "Unmatched_Effective_Policies": 589,
        "Inactive_Effective_Policy_Matches": 35,
        "All_Databases_Unchanged": True,
        "Full_Independent_Column_Coverage": True,
        "Independent_Aggregation_Validation_Passed": True,
        "Independent_Monetary_Reconciliation_Passed": True,
        "Technical_Independent_Validation_Passed": True,
        "Ready_For_Script_37D": True,
        "Production_Database_Promoted": False,
        "Source_Data_Modifications": 0,
        "SQL_Definitions_Modified": False,
        "Business_KPIs_Certified": 0,
        "Execution_Error": None,
    }

    for field, expected in expected_values.items():

        require(
            f"37C2 summary: {field}",
            expected,
            summary.get(field),
            "Historical Evidence",
        )

    require(
        "Historical database fingerprints before validation",
        EXPECTED_DATABASE_HASHES,
        summary.get("Database_SHA256_Before"),
        "Historical Evidence",
    )

    require(
        "Historical database fingerprints after validation",
        EXPECTED_DATABASE_HASHES,
        summary.get("Database_SHA256_After"),
        "Historical Evidence",
    )

    require(
        "Historical report fingerprint manifest",
        EXPECTED_REPORT_HASHES,
        summary.get("Report_SHA256"),
        "Historical Evidence",
    )

    summary_hash = sha256_file(summary_path)

    REPORTS["evidence"].append({
        "Evidence": PREVIOUS_SUMMARY_NAME,
        "Path": str(summary_path),
        "Expected_SHA256": "Not independently supplied",
        "Actual_SHA256": summary_hash,
        "Status": "CONTENT_VERIFIED",
    })

    for name, expected_hash in EXPECTED_REPORT_HASHES.items():

        path = PREVIOUS_ARCHIVE / name

        require(
            f"Historical evidence exists: {name}",
            True,
            path.is_file(),
            "Historical Evidence",
        )

        actual_hash = sha256_file(path)

        passed = control(
            f"Historical evidence fingerprint: {name}",
            expected_hash,
            actual_hash,
            "Historical Evidence",
        )

        REPORTS["evidence"].append({
            "Evidence": name,
            "Path": str(path),
            "Expected_SHA256": expected_hash,
            "Actual_SHA256": actual_hash,
            "Status": "PASS" if passed else "FAIL",
        })

    require_all_controls()

    return summary_hash


# =========================================================================
# 06. SQLITE SCHEMA UTILITIES
# =========================================================================

def get_objects(connection, object_type):

    rows = connection.execute(
        """
        SELECT name, sql
        FROM sqlite_master
        WHERE type = ?
          AND name NOT LIKE 'sqlite_%'
        ORDER BY name
        """,
        (object_type,),
    ).fetchall()

    return {
        name: sql
        for name, sql in rows
    }


def get_full_schema(connection):

    return {
        (object_type, name): (table_name, sql)

        for object_type, name, table_name, sql

        in connection.execute(
            """
            SELECT type, name, tbl_name, sql
            FROM sqlite_master
            ORDER BY type, name
            """
        )
    }


def get_columns(connection, object_name):

    return connection.execute(
        f"PRAGMA table_xinfo({quote_identifier(object_name)})"
    ).fetchall()


def get_column_names(connection, object_name):

    cursor = connection.execute(
        f"SELECT * FROM {quote_identifier(object_name)} LIMIT 0"
    )

    return tuple(
        item[0] for item in cursor.description
    )


def verify_integrity(connection, label):

    results = connection.execute(
        "PRAGMA integrity_check"
    ).fetchall()

    require(
        f"{label}: SQLite integrity check",
        [("ok",)],
        results,
        "Database Integrity",
    )


def foreign_key_violations(connection):

    rows = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    return sorted(
        rows,
        key=repr,
    )


# =========================================================================
# 07. TYPE-PRESERVING CONTENT FINGERPRINTS
# =========================================================================

def encode_value(value):

    if value is None:

        tag = b"N"
        payload = b""

    elif isinstance(value, int):

        tag = b"I"
        payload = str(value).encode("ascii")

    elif isinstance(value, float):

        tag = b"F"
        payload = struct.pack(">d", value)

    elif isinstance(value, str):

        tag = b"T"
        payload = value.encode("utf-8")

    elif isinstance(value, bytes):

        tag = b"B"
        payload = value

    else:

        raise TypeError(
            f"Unsupported SQLite value type: {type(value)}"
        )

    return (
        tag
        + struct.pack(">Q", len(payload))
        + payload
    )


def encode_row(row):

    return (
        struct.pack(">I", len(row))
        + b"".join(
            encode_value(value)
            for value in row
        )
    )


def content_fingerprint(connection, object_name):

    """
    Fingerprint a complete result set as a multiset of typed rows.

    Row ordering does not affect the result.
    Duplicate rows remain represented in the digest.
    NULL, integer, floating-point, text and BLOB values are distinct.

    Memory usage is proportional to the number of rows in the
    largest individual table or view.
    """

    cursor = connection.execute(
        f"SELECT * FROM {quote_identifier(object_name)}"
    )

    columns = tuple(
        item[0] for item in cursor.description
    )

    row_hashes = []

    row_count = 0

    while True:

        batch = cursor.fetchmany(FETCH_SIZE)

        if not batch:
            break

        for row in batch:

            row_hashes.append(
                hashlib.sha256(
                    encode_row(row)
                ).digest()
            )

            row_count += 1

    row_hashes.sort()

    digest = hashlib.sha256()

    digest.update(
        encode_row(columns)
    )

    digest.update(
        struct.pack(">Q", row_count)
    )

    for row_hash in row_hashes:

        digest.update(row_hash)

    return {
        "Rows": row_count,
        "Columns": len(columns),
        "Cells": row_count * len(columns),
        "Column_Names": columns,
        "SHA256": digest.hexdigest().upper(),
    }


# =========================================================================
# 08. SOURCE TABLE PRESERVATION
# =========================================================================

def verify_source_tables(production, candidate):

    production_tables = get_objects(
        production,
        "table",
    )

    candidate_tables = get_objects(
        candidate,
        "table",
    )

    require(
        "Production table count",
        EXPECTED_TABLES,
        len(production_tables),
        "Source Preservation",
    )

    require(
        "Candidate table count",
        EXPECTED_TABLES,
        len(candidate_tables),
        "Source Preservation",
    )

    require(
        "Source table names preserved",
        sorted(production_tables),
        sorted(candidate_tables),
        "Source Preservation",
    )

    total_rows = 0
    total_columns = 0
    total_cells = 0

    for index, name in enumerate(
        sorted(production_tables),
        start=1
    ):

        print(
            f"    [{index}/{EXPECTED_TABLES}] "
            f"Checking table: {name}",
            flush=True,
        )

        sql_match = (
            production_tables[name]
            == candidate_tables[name]
        )

        columns_match = (
            get_columns(production, name)
            == get_columns(candidate, name)
        )

        schema_match = sql_match and columns_match

        require(
            f"{name}: table schema",
            True,
            schema_match,
            "Source Preservation",
        )

        original = content_fingerprint(
            production,
            name,
        )

        proposed = content_fingerprint(
            candidate,
            name,
        )

        for field in (
            "Rows",
            "Columns",
            "Cells",
            "Column_Names",
            "SHA256",
        ):

            require(
                f"{name}: {field} preservation",
                original[field],
                proposed[field],
                "Source Preservation",
            )

        REPORTS["tables"].append({
            "Table": name,
            "Production_Rows": original["Rows"],
            "Candidate_Rows": proposed["Rows"],
            "Columns": original["Columns"],
            "Cells": original["Cells"],
            "Schema_Match": schema_match,
            "Production_SHA256": original["SHA256"],
            "Candidate_SHA256": proposed["SHA256"],
            "Status": "PASS",
        })

        total_rows += original["Rows"]
        total_columns += original["Columns"]
        total_cells += original["Cells"]

    require(
        "Total source and audit rows preserved",
        EXPECTED_SOURCE_ROWS,
        total_rows,
        "Source Preservation",
    )

    return {
        "Tables": len(production_tables),
        "Rows": total_rows,
        "Columns": total_columns,
        "Cells": total_cells,
    }


# =========================================================================
# 09. EXISTING ANALYTICAL VIEW PRESERVATION
# =========================================================================

def verify_existing_views(production, candidate):

    original_views = get_objects(
        production,
        "view",
    )

    proposed_views = get_objects(
        candidate,
        "view",
    )

    require(
        "Existing production analytical views",
        EXPECTED_EXISTING_VIEWS,
        len(original_views),
        "View Preservation",
    )

    require(
        "Candidate analytical views",
        EXPECTED_TOTAL_VIEWS,
        len(proposed_views),
        "View Preservation",
    )

    require(
        "All existing views retained",
        [],
        sorted(
            set(original_views)
            - set(proposed_views)
        ),
        "View Preservation",
    )

    require(
        "Only expected inventory views added",
        sorted(INVENTORY_VIEWS),
        sorted(
            set(proposed_views)
            - set(original_views)
        ),
        "View Preservation",
    )

    total_rows = 0
    total_columns = 0
    total_cells = 0

    for index, name in enumerate(
        sorted(original_views),
        start=1
    ):

        print(
            f"    [{index}/{EXPECTED_EXISTING_VIEWS}] "
            f"Checking view: {name}",
            flush=True,
        )

        schema_match = (
            original_views[name] == proposed_views[name]
            and
            get_columns(production, name)
            == get_columns(candidate, name)
        )

        require(
            f"{name}: existing view schema",
            True,
            schema_match,
            "View Preservation",
        )

        original = content_fingerprint(
            production,
            name,
        )

        proposed = content_fingerprint(
            candidate,
            name,
        )

        for field in (
            "Rows",
            "Columns",
            "Cells",
            "Column_Names",
            "SHA256",
        ):

            require(
                f"{name}: existing view {field}",
                original[field],
                proposed[field],
                "View Preservation",
            )

        REPORTS["existing_views"].append({
            "View": name,
            "Production_Rows": original["Rows"],
            "Candidate_Rows": proposed["Rows"],
            "Columns": original["Columns"],
            "Cells": original["Cells"],
            "Schema_Match": schema_match,
            "Production_SHA256": original["SHA256"],
            "Candidate_SHA256": proposed["SHA256"],
            "Status": "PASS",
        })

        total_rows += original["Rows"]
        total_columns += original["Columns"]
        total_cells += original["Cells"]

    require(
        "Existing analytical rows preserved",
        EXPECTED_EXISTING_VIEW_ROWS,
        total_rows,
        "View Preservation",
    )

    require(
        "Existing analytical cells preserved",
        EXPECTED_EXISTING_VIEW_CELLS,
        total_cells,
        "View Preservation",
    )

    return {
        "Views": len(original_views),
        "Rows": total_rows,
        "Columns": total_columns,
        "Cells": total_cells,
    }


# =========================================================================
# 10. COMPLETE SCHEMA PRESERVATION
# =========================================================================

def verify_complete_schema(production, candidate):

    original = get_full_schema(production)
    proposed = get_full_schema(candidate)

    expected_additions = {
        ("view", name)
        for name in INVENTORY_VIEWS
    }

    require(
        "Existing SQLite schema objects removed",
        [],
        sorted(set(original) - set(proposed)),
        "Schema Preservation",
    )

    require(
        "New SQLite schema objects",
        sorted(expected_additions),
        sorted(set(proposed) - set(original)),
        "Schema Preservation",
    )

    for key, definition in original.items():

        require(
            f"Existing schema object preserved: {key}",
            definition,
            proposed.get(key),
            "Schema Preservation",
        )

    original_fk = foreign_key_violations(production)
    proposed_fk = foreign_key_violations(candidate)

    require(
        "Foreign key violation population unchanged",
        original_fk,
        proposed_fk,
        "Schema Preservation",
    )

    return len(original_fk)


# =========================================================================
# 11. ANALYTICAL KEY VALIDATION
# =========================================================================

def validate_analytical_key(connection, view_name, key):

    columns = get_column_names(
        connection,
        view_name,
    )

    require(
        f"{view_name}: analytical key columns present",
        True,
        all(column in columns for column in key),
        "Analytical Keys",
    )

    quoted_view = quote_identifier(view_name)

    key_sql = ", ".join(
        quote_identifier(column)
        for column in key
    )

    null_sql = " OR ".join(
        f"{quote_identifier(column)} IS NULL"
        for column in key
    )

    row_count = connection.execute(
        f"SELECT COUNT(*) FROM {quoted_view}"
    ).fetchone()[0]

    null_count = connection.execute(
        f"""
        SELECT COUNT(*)
        FROM {quoted_view}
        WHERE {null_sql}
        """
    ).fetchone()[0]

    unique_count = connection.execute(
        f"""
        SELECT COUNT(*)
        FROM (
            SELECT {key_sql}
            FROM {quoted_view}
            GROUP BY {key_sql}
        )
        """
    ).fetchone()[0]

    duplicate_excess = row_count - unique_count

    require(
        f"{view_name}: null analytical keys",
        0,
        null_count,
        "Analytical Keys",
    )

    require(
        f"{view_name}: duplicate analytical keys",
        0,
        duplicate_excess,
        "Analytical Keys",
    )

    REPORTS["keys"].append({
        "View": view_name,
        "Analytical_Key": "|".join(key),
        "Rows": row_count,
        "Null_Key_Rows": null_count,
        "Unique_Keys": unique_count,
        "Duplicate_Excess_Rows": duplicate_excess,
        "Status": "PASS",
    })


# =========================================================================
# 12. NEW INVENTORY ANALYTICAL VIEW VALIDATION
# =========================================================================

def verify_inventory_views(candidate):

    candidate_views = get_objects(
        candidate,
        "view",
    )

    total_rows = 0
    total_columns = 0
    total_cells = 0

    for index, (name, specification) in enumerate(
        INVENTORY_VIEWS.items(),
        start=1
    ):

        expected_rows, expected_columns, key = specification

        print(
            f"    [{index}/{EXPECTED_INVENTORY_VIEWS}] "
            f"Checking inventory view: {name}",
            flush=True,
        )

        require(
            f"{name}: view exists",
            True,
            name in candidate_views,
            "Inventory Views",
        )

        result = content_fingerprint(
            candidate,
            name,
        )

        require(
            f"{name}: expected rows",
            expected_rows,
            result["Rows"],
            "Inventory Views",
        )

        require(
            f"{name}: expected columns",
            expected_columns,
            result["Columns"],
            "Inventory Views",
        )

        require(
            f"{name}: expected cells",
            expected_rows * expected_columns,
            result["Cells"],
            "Inventory Views",
        )

        validate_analytical_key(
            candidate,
            name,
            key,
        )

        REPORTS["inventory_views"].append({
            "View": name,
            "Expected_Rows": expected_rows,
            "Actual_Rows": result["Rows"],
            "Expected_Columns": expected_columns,
            "Actual_Columns": result["Columns"],
            "Cells": result["Cells"],
            "Analytical_Key": "|".join(key),
            "Content_SHA256": result["SHA256"],
            "Status": "PASS",
        })

        total_rows += result["Rows"]
        total_columns += result["Columns"]
        total_cells += result["Cells"]

    require(
        "Inventory analytical view count",
        EXPECTED_INVENTORY_VIEWS,
        len(REPORTS["inventory_views"]),
        "Inventory Views",
    )

    require(
        "Inventory analytical rows",
        EXPECTED_INVENTORY_ROWS,
        total_rows,
        "Inventory Views",
    )

    require(
        "Inventory analytical columns",
        EXPECTED_INVENTORY_COLUMNS,
        total_columns,
        "Inventory Views",
    )

    require(
        "Inventory analytical cells",
        EXPECTED_INVENTORY_CELLS,
        total_cells,
        "Inventory Views",
    )

    return {
        "Views": len(REPORTS["inventory_views"]),
        "Rows": total_rows,
        "Columns": total_columns,
        "Cells": total_cells,
    }


# =========================================================================
# 13. GOVERNANCE
# =========================================================================

def prepare_governance():

    rules = [

        (
            "Source data modification",
            "PROHIBITED",
            "All existing source and audit table content must be preserved."
        ),

        (
            "Existing SQL modification",
            "PROHIBITED",
            "Existing SQLite schema definitions must remain unchanged."
        ),

        (
            "Production replacement",
            "CONDITIONAL",
            "Permitted only after all pre-promotion controls pass."
        ),

        (
            "Development database modification",
            "PROHIBITED",
            "All five development databases must retain their fingerprints."
        ),

        (
            "Business KPI certification",
            "PENDING",
            "Technical promotion does not establish business approval."
        ),

        (
            "Currency confirmation",
            "UNCONFIRMED",
            "Monetary amounts must not be assigned an assumed currency."
        ),

        (
            "Monetary precision certification",
            "PENDING",
            "Final monetary certification is reserved for Script 38."
        ),

        (
            "Aggregation certification",
            "PENDING",
            "Final aggregation certification is reserved for Script 38."
        ),

        (
            "Actual stock on hand",
            "UNCONFIRMED",
            "Recorded movements and projected availability are not actual stock."
        ),

        (
            "Complete inventory ledger",
            "UNCONFIRMED",
            "A complete opening balance and movement ledger is unavailable."
        ),

        (
            "Inventory valuation",
            "NOT_APPROVED",
            "Recorded standard movement costs are not certified inventory values."
        ),

        (
            "Inventory turnover",
            "NOT_CERTIFIED",
            "Actual average inventory balances are not established."
        ),

        (
            "Inventory ageing",
            "NOT_CERTIFIED",
            "Complete inventory lot and balance history is not established."
        ),

        (
            "Customer return disposition",
            "UNCONFIRMED",
            "Recorded returns must not automatically be treated as restocked."
        ),

        (
            "Movement exclusions",
            "DOCUMENTED",
            "Six movement exclusions remain in the validation evidence."
        ),

        (
            "Unmatched effective policies",
            "DOCUMENTED",
            "589 recommendations lack a date-effective policy match."
        ),

        (
            "Inactive effective policy matches",
            "DOCUMENTED",
            "35 recommendations match inactive date-effective policies."
        ),

        (
            "Quantity aggregation",
            "RESTRICTED",
            "Do not combine incompatible items or units of measure."
        ),

        (
            "Forecast approval",
            "UNCONFIRMED",
            "Recorded forecast selection is not formal business approval."
        ),

        (
            "Rollback protection",
            "REQUIRED",
            "Verified pre-promotion backup must be retained."
        ),
    ]

    for rule, status, description in rules:

        REPORTS["governance"].append({
            "Rule": rule,
            "Status": status,
            "Description": description,
        })


# =========================================================================
# 14. REPORT PUBLICATION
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

            if temporary.exists():

                raise FileExistsError(temporary)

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

    return published


# =========================================================================
# 15. PRODUCTION ROLLBACK
# =========================================================================

def rollback_production():

    expected_hash = EXPECTED_DATABASE_HASHES["Production"]

    if not PRODUCTION_BACKUP.is_file():

        raise RuntimeError(
            "Verified production backup is unavailable."
        )

    if sha256_file(PRODUCTION_BACKUP) != expected_hash:

        raise RuntimeError(
            "Production backup fingerprint is invalid."
        )

    if database_sidecars(PRODUCTION):

        raise RuntimeError(
            "SQLite sidecar files detected during rollback. "
            "Close all database applications and restore manually."
        )

    verified_copy(
        PRODUCTION_BACKUP,
        ROLLBACK_DATABASE,
        expected_hash,
    )

    os.replace(
        ROLLBACK_DATABASE,
        PRODUCTION,
    )

    restored_hash = sha256_file(PRODUCTION)

    if restored_hash != expected_hash:

        raise RuntimeError(
            "Restored production fingerprint mismatch."
        )

    event(
        "ROLLBACK_COMPLETED",
        restored_hash,
    )

    return True


# =========================================================================
# 16. MAIN EXECUTION
# =========================================================================

def main():

    started = time.perf_counter()

    database_before = {}
    database_after = {}

    source_stats = {}
    existing_stats = {}
    inventory_stats = {}

    historical_summary_hash = None
    backup_hash = None
    staged_hash = None

    existing_fk_violations = None

    production_replaced = False
    promotion_passed = False

    rollback_attempted = False
    rollback_completed = False

    lock_acquired = False

    execution_error = None
    rollback_error = None

    production_connection = None
    candidate_connection = None
    final_connection = None

    published_reports = []

    RUN_ARCHIVE.mkdir(
        parents=True,
        exist_ok=False,
    )

    print("=" * 75)
    print("INVENTORY PRODUCTION DATABASE PROMOTION")
    print("=" * 75)
    print(f"Script: {SCRIPT}")
    print(f"Version: {VERSION}")
    print(f"Run ID: {RUN_ID}")
    print(f"Previous validation run: {PREVIOUS_RUN_ID}")

    event(
        "RUN_STARTED",
        RUN_ID,
    )

    prepare_governance()

    try:

        # -------------------------------------------------------------
        # STEP 1: Acquire cooperative deployment lock
        # -------------------------------------------------------------

        print("\n[1/15] Acquiring production deployment lock")

        with LOCK_FILE.open(
            "x",
            encoding="utf-8"
        ) as handle:

            lock_acquired = True

            handle.write(
                json.dumps({
                    "Run_ID": RUN_ID,
                    "PID": os.getpid(),
                    "Timestamp": timestamp(),
                })
            )

        event(
            "DEPLOYMENT_LOCK_ACQUIRED",
            str(LOCK_FILE),
        )

        # -------------------------------------------------------------
        # STEP 2: Verify database files and fingerprints
        # -------------------------------------------------------------

        print("\n[2/15] Verifying six database fingerprints")

        for name, path in DATABASES.items():

            require(
                f"{name}: database exists",
                True,
                path.is_file(),
                "Database Safety",
            )

        require(
            "Distinct database file paths",
            6,
            len({
                path.resolve()
                for path in DATABASES.values()
            }),
            "Database Safety",
        )

        verify_no_sidecars()

        database_before.update(
            database_hashes()
        )

        for name, expected in EXPECTED_DATABASE_HASHES.items():

            require(
                f"{name}: initial fingerprint",
                expected,
                database_before[name],
                "Database Fingerprints",
            )

        # -------------------------------------------------------------
        # STEP 3: Verify historical independent validation
        # -------------------------------------------------------------

        print("\n[3/15] Verifying independent validation evidence")

        historical_summary_hash = (
            verify_previous_validation()
        )

        event(
            "HISTORICAL_EVIDENCE_VERIFIED",
            historical_summary_hash,
        )

        # -------------------------------------------------------------
        # STEP 4: Verify configuration benchmarks
        # -------------------------------------------------------------

        print("\n[4/15] Verifying deployment configuration")

        require(
            "Configured inventory view count",
            EXPECTED_INVENTORY_VIEWS,
            len(INVENTORY_VIEWS),
            "Configuration",
        )

        require(
            "Configured inventory row count",
            EXPECTED_INVENTORY_ROWS,
            sum(
                specification[0]
                for specification in INVENTORY_VIEWS.values()
            ),
            "Configuration",
        )

        require(
            "Configured inventory column count",
            EXPECTED_INVENTORY_COLUMNS,
            sum(
                specification[1]
                for specification in INVENTORY_VIEWS.values()
            ),
            "Configuration",
        )

        require(
            "Configured inventory cell count",
            EXPECTED_INVENTORY_CELLS,
            sum(
                specification[0] * specification[1]
                for specification in INVENTORY_VIEWS.values()
            ),
            "Configuration",
        )

        # -------------------------------------------------------------
        # STEP 5: Create verified production backup
        # -------------------------------------------------------------

        print("\n[5/15] Creating verified production backup")

        required_space = (
            PRODUCTION.stat().st_size * 2
            + INVENTORY_DEVELOPMENT.stat().st_size
            + 100 * 1024 * 1024
        )

        free_space = shutil.disk_usage(
            DATABASE_DIR
        ).free

        require(
            "Sufficient deployment and rollback disk space",
            True,
            free_space >= required_space,
            "Database Safety",
        )

        backup_hash = verified_copy(
            PRODUCTION,
            PRODUCTION_BACKUP,
            EXPECTED_DATABASE_HASHES["Production"],
        )

        require(
            "Production backup fingerprint",
            EXPECTED_DATABASE_HASHES["Production"],
            backup_hash,
            "Backup Verification",
        )

        event(
            "PRODUCTION_BACKUP_VERIFIED",
            str(PRODUCTION_BACKUP),
        )

        # -------------------------------------------------------------
        # STEP 6: Stage exact inventory database copy
        # -------------------------------------------------------------

        print("\n[6/15] Creating staged production candidate")

        staged_hash = verified_copy(
            INVENTORY_DEVELOPMENT,
            STAGED_DATABASE,
            EXPECTED_DATABASE_HASHES["Inventory Development"],
        )

        require(
            "Staged candidate fingerprint",
            EXPECTED_DATABASE_HASHES["Inventory Development"],
            staged_hash,
            "Candidate Verification",
        )

        event(
            "CANDIDATE_STAGED",
            str(STAGED_DATABASE),
        )

        # -------------------------------------------------------------
        # STEP 7: Read-only database integrity validation
        # -------------------------------------------------------------

        print("\n[7/15] Checking SQLite database integrity")

        production_connection = open_readonly(
            PRODUCTION
        )

        candidate_connection = open_readonly(
            STAGED_DATABASE
        )

        verify_integrity(
            production_connection,
            "Current Production",
        )

        verify_integrity(
            candidate_connection,
            "Staged Candidate",
        )

        # -------------------------------------------------------------
        # STEP 8: Verify complete SQLite schema
        # -------------------------------------------------------------

        print("\n[8/15] Verifying complete schema preservation")

        existing_fk_violations = verify_complete_schema(
            production_connection,
            candidate_connection,
        )

        # -------------------------------------------------------------
        # STEP 9: Compare all source and audit tables
        # -------------------------------------------------------------

        print("\n[9/15] Reconciling all 85 existing tables")

        source_stats = verify_source_tables(
            production_connection,
            candidate_connection,
        )

        # -------------------------------------------------------------
        # STEP 10: Compare all existing analytical views
        # -------------------------------------------------------------

        print("\n[10/15] Reconciling all 72 existing views")

        existing_stats = verify_existing_views(
            production_connection,
            candidate_connection,
        )

        # -------------------------------------------------------------
        # STEP 11: Validate all new inventory views
        # -------------------------------------------------------------

        print("\n[11/15] Validating 25 inventory analytical views")

        inventory_stats = verify_inventory_views(
            candidate_connection
        )

        # -------------------------------------------------------------
        # STEP 12: Verify enterprise analytical totals
        # -------------------------------------------------------------

        print("\n[12/15] Verifying enterprise analytical totals")

        require(
            "Enterprise analytical views",
            EXPECTED_TOTAL_VIEWS,
            existing_stats["Views"]
            + inventory_stats["Views"],
            "Enterprise Totals",
        )

        require(
            "Enterprise analytical rows",
            EXPECTED_TOTAL_VIEW_ROWS,
            existing_stats["Rows"]
            + inventory_stats["Rows"],
            "Enterprise Totals",
        )

        require(
            "Enterprise analytical cells",
            EXPECTED_TOTAL_VIEW_CELLS,
            existing_stats["Cells"]
            + inventory_stats["Cells"],
            "Enterprise Totals",
        )

        production_connection.close()
        production_connection = None

        candidate_connection.close()
        candidate_connection = None

        # -------------------------------------------------------------
        # STEP 13: Final pre-promotion safety gate
        # -------------------------------------------------------------

        print("\n[13/15] Applying final pre-promotion safety gate")

        verify_no_sidecars()

        require(
            "Staged database sidecar files",
            [],
            database_sidecars(STAGED_DATABASE),
            "Database Safety",
        )

        current_hashes = database_hashes()

        require(
            "All six databases unchanged before promotion",
            database_before,
            current_hashes,
            "Database Safety",
        )

        require(
            "Production backup unchanged",
            EXPECTED_DATABASE_HASHES["Production"],
            sha256_file(PRODUCTION_BACKUP),
            "Backup Verification",
        )

        require(
            "Staged database unchanged",
            EXPECTED_DATABASE_HASHES["Inventory Development"],
            sha256_file(STAGED_DATABASE),
            "Candidate Verification",
        )

        require_all_controls()

        event(
            "PRE_PROMOTION_GATE_PASSED",
            f"{len(CONTROLS)} controls assessed",
        )

        # Save pre-promotion evidence before replacing production.

        write_reports()

        # -------------------------------------------------------------
        # STEP 14: Atomic production replacement
        # -------------------------------------------------------------

        print("\n[14/15] Promoting inventory database to production")

        require(
            "Final production fingerprint before replacement",
            EXPECTED_DATABASE_HASHES["Production"],
            sha256_file(PRODUCTION),
            "Production Promotion",
        )

        require(
            "Final production sidecar check",
            [],
            database_sidecars(PRODUCTION),
            "Production Promotion",
        )

        require(
            "Final staged candidate fingerprint",
            EXPECTED_DATABASE_HASHES["Inventory Development"],
            sha256_file(STAGED_DATABASE),
            "Production Promotion",
        )

        require_all_controls()

        event(
            "PRODUCTION_REPLACEMENT_STARTED",
            str(PRODUCTION),
        )

        os.replace(
            STAGED_DATABASE,
            PRODUCTION,
        )

        production_replaced = True

        event(
            "PRODUCTION_REPLACED",
            str(PRODUCTION),
        )

        # -------------------------------------------------------------
        # STEP 15: Post-promotion validation
        # -------------------------------------------------------------

        print("\n[15/15] Performing post-promotion validation")

        expected_promoted_hash = (
            EXPECTED_DATABASE_HASHES["Inventory Development"]
        )

        require(
            "Promoted production database fingerprint",
            expected_promoted_hash,
            sha256_file(PRODUCTION),
            "Post-Promotion",
        )

        final_connection = open_readonly(
            PRODUCTION
        )

        verify_integrity(
            final_connection,
            "Promoted Production",
        )

        final_tables = get_objects(
            final_connection,
            "table",
        )

        final_views = get_objects(
            final_connection,
            "view",
        )

        require(
            "Promoted production tables",
            EXPECTED_TABLES,
            len(final_tables),
            "Post-Promotion",
        )

        require(
            "Promoted production analytical views",
            EXPECTED_TOTAL_VIEWS,
            len(final_views),
            "Post-Promotion",
        )

        require(
            "Promoted inventory analytical views",
            sorted(INVENTORY_VIEWS),
            sorted(
                name
                for name in final_views
                if name.startswith("vw_inv_")
            ),
            "Post-Promotion",
        )

        for name in INVENTORY_VIEWS:

            cursor = final_connection.execute(
                f"SELECT * FROM {quote_identifier(name)} LIMIT 1"
            )

            cursor.fetchone()

            require(
                f"{name}: post-promotion accessibility",
                INVENTORY_VIEWS[name][1],
                len(cursor.description),
                "Post-Promotion",
            )

        final_connection.close()
        final_connection = None

        verify_no_sidecars()

        database_after.update(
            database_hashes()
        )

        for name in DATABASES:

            expected_hash = (
                expected_promoted_hash
                if name == "Production"
                else database_before[name]
            )

            require(
                f"{name}: final database fingerprint",
                expected_hash,
                database_after[name],
                "Post-Promotion",
            )

        require(
            "Production backup retained",
            EXPECTED_DATABASE_HASHES["Production"],
            sha256_file(PRODUCTION_BACKUP),
            "Post-Promotion",
        )

        require_all_controls()

        promotion_passed = True

        event(
            "POST_PROMOTION_VALIDATION_PASSED",
            database_after["Production"],
        )

    except BaseException as error:

        execution_error = (
            f"{type(error).__name__}: {error}"
        )

        promotion_passed = False

        control(
            "Execution completed without error",
            True,
            False,
            "Execution",
        )

        event(
            "EXECUTION_FAILED",
            execution_error,
        )

        print("\nEXECUTION ERROR:")
        traceback.print_exc()

    finally:

        for connection in (
            production_connection,
            candidate_connection,
            final_connection,
        ):

            if connection is not None:

                try:
                    connection.close()
                except Exception:
                    pass

    # =====================================================================
    # 17. FINALIZATION AND ROLLBACK
    # =====================================================================

    def perform_rollback():

        nonlocal rollback_attempted
        nonlocal rollback_completed
        nonlocal rollback_error
        nonlocal production_replaced
        nonlocal promotion_passed

        promotion_passed = False

        if production_replaced:

            rollback_attempted = True

            print("\nAttempting production rollback...")

            try:

                rollback_completed = rollback_production()

                production_replaced = False

                control(
                    "Production rollback fingerprint verified",
                    True,
                    rollback_completed,
                    "Rollback",
                )

                print("Production rollback completed.")

            except BaseException as error:

                rollback_error = (
                    f"{type(error).__name__}: {error}"
                )

                event(
                    "ROLLBACK_FAILED",
                    rollback_error,
                )

                control(
                    "Production rollback completed",
                    True,
                    False,
                    "Rollback",
                )

                print(
                    "CRITICAL: Automatic rollback failed."
                )

                print(
                    "Verified backup:",
                    PRODUCTION_BACKUP,
                )

                print(
                    "Do not use the production database "
                    "until the database state is reviewed."
                )

    def build_summary():

        database_after.clear()

        for name, path in DATABASES.items():

            try:

                database_after[name] = sha256_file(path)

            except Exception:

                database_after[name] = None

        development_unchanged = (
            len(database_before) == len(DATABASES)
            and all(
                database_after.get(name)
                == database_before.get(name)

                for name in DATABASES
                if name != "Production"
            )
        )

        final_production_hash = database_after.get(
            "Production"
        )

        production_matches_candidate = (
            final_production_hash
            == EXPECTED_DATABASE_HASHES["Inventory Development"]
        )

        production_matches_original = (
            final_production_hash
            == EXPECTED_DATABASE_HASHES["Production"]
        )

        successful = (
            promotion_passed
            and production_matches_candidate
            and development_unchanged
            and not failed_controls()
            and execution_error is None
            and rollback_error is None
        )

        REPORTS["databases"].clear()

        for name, path in DATABASES.items():

            expected_after = (
                EXPECTED_DATABASE_HASHES["Inventory Development"]
                if name == "Production" and successful
                else EXPECTED_DATABASE_HASHES[name]
            )

            actual_after = database_after.get(name)

            REPORTS["databases"].append({
                "Database": name,
                "Path": str(path),
                "SHA256_Before": database_before.get(name),
                "SHA256_After": actual_after,
                "Expected_SHA256_After": expected_after,
                "Status": (
                    "PASS"
                    if actual_after == expected_after
                    else "FAIL"
                ),
            })

        report_hashes = write_reports()

        summary = {

            "Run_ID": RUN_ID,
            "Script": SCRIPT,
            "Script_Version": VERSION,

            "Previous_Validation_Run_ID":
                PREVIOUS_RUN_ID,

            "Previous_Validation_Summary_SHA256":
                historical_summary_hash,

            "Historical_Evidence_Files_Verified":
                sum(
                    row["Status"] == "PASS"
                    for row in REPORTS["evidence"]
                ),

            "Previous_Independent_Controls_Passed":
                EXPECTED_INDEPENDENT_CONTROLS
                if historical_summary_hash else 0,

            "Previous_Independent_Benchmarks_Passed":
                EXPECTED_INDEPENDENT_BENCHMARKS
                if historical_summary_hash else 0,

            "Controls_Assessed":
                len(CONTROLS),

            "Controls_Passed":
                sum(
                    row["Status"] == "PASS"
                    for row in CONTROLS
                ),

            "Controls_Failed":
                len(failed_controls()),

            "Source_And_Audit_Tables_Preserved":
                source_stats.get("Tables", 0),

            "Source_And_Audit_Rows_Preserved":
                source_stats.get("Rows", 0),

            "Source_And_Audit_Columns_Preserved":
                source_stats.get("Columns", 0),

            "Source_And_Audit_Cells_Preserved":
                source_stats.get("Cells", 0),

            "Existing_Analytical_Views_Preserved":
                existing_stats.get("Views", 0),

            "Existing_Analytical_Rows_Preserved":
                existing_stats.get("Rows", 0),

            "Existing_Analytical_Cells_Preserved":
                existing_stats.get("Cells", 0),

            "Inventory_Views_Validated":
                inventory_stats.get("Views", 0),

            "Inventory_Analytical_Rows_Validated":
                inventory_stats.get("Rows", 0),

            "Inventory_Analytical_Columns_Validated":
                inventory_stats.get("Columns", 0),

            "Inventory_Analytical_Cells_Validated":
                inventory_stats.get("Cells", 0),

            "Inventory_Views_Promoted":
                inventory_stats.get("Views", 0)
                if successful else 0,

            "Inventory_Analytical_Rows_Promoted":
                inventory_stats.get("Rows", 0)
                if successful else 0,

            "Inventory_Analytical_Columns_Promoted":
                inventory_stats.get("Columns", 0)
                if successful else 0,

            "Inventory_Analytical_Cells_Promoted":
                inventory_stats.get("Cells", 0)
                if successful else 0,

            "Enterprise_Analytical_Views":
                EXPECTED_TOTAL_VIEWS
                if successful
                else (
                    EXPECTED_EXISTING_VIEWS
                    if production_matches_original else None
                ),

            "Enterprise_Analytical_Rows":
                EXPECTED_TOTAL_VIEW_ROWS
                if successful
                else (
                    EXPECTED_EXISTING_VIEW_ROWS
                    if production_matches_original else None
                ),

            "Enterprise_Analytical_Cells":
                EXPECTED_TOTAL_VIEW_CELLS
                if successful
                else (
                    EXPECTED_EXISTING_VIEW_CELLS
                    if production_matches_original else None
                ),

            "Existing_Foreign_Key_Violations":
                existing_fk_violations,

            "New_Foreign_Keys_Created": 0,

            "Database_SHA256_Before":
                database_before,

            "Database_SHA256_After":
                database_after,

            "All_Development_Databases_Unchanged":
                development_unchanged,

            "Production_Backup":
                str(PRODUCTION_BACKUP)
                if PRODUCTION_BACKUP.exists() else None,

            "Production_Backup_SHA256":
                backup_hash,

            "Staged_Candidate_SHA256":
                staged_hash,

            "Production_Matches_Validated_Candidate":
                production_matches_candidate,

            "Production_Matches_Original":
                production_matches_original,

            "Production_Database_Promoted":
                successful,

            "Rollback_Attempted":
                rollback_attempted,

            "Rollback_Completed":
                rollback_completed,

            "Rollback_Error":
                rollback_error,

            "Source_Data_Modifications": 0,

            "Existing_SQL_Definitions_Modified": False,

            "Full_Monetary_Precision_Certified": False,

            "Final_Aggregation_Certification_Completed": False,

            "Currency_Confirmed": False,

            "Actual_Stock_On_Hand_Confirmed": False,

            "Complete_Inventory_Ledger_Confirmed": False,

            "Inventory_Valuation_Approved": False,

            "Inventory_Turnover_Certified": False,

            "Inventory_Ageing_Certified": False,

            "Business_KPIs_Certified": 0,

            "Business_Approval_Completed": False,

            "Movement_Exclusions_Explained": 6,

            "Unmatched_Effective_Policies": 589,

            "Inactive_Effective_Policy_Matches": 35,

            "Technical_Production_Promotion_Passed":
                successful,

            "Ready_For_Script_38":
                successful,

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

        write_json(
            RUN_ARCHIVE / REPORT_NAMES["summary"],
            summary,
        )

        return summary

    try:

        if not promotion_passed:

            perform_rollback()

        if promotion_passed:

            control(
                "Execution completed without error",
                True,
                True,
                "Execution",
            )

        event(
            "RUN_FINALIZATION",
            "Preparing final promotion evidence",
        )

        summary = build_summary()

        if promotion_passed and not summary[
            "Technical_Production_Promotion_Passed"
        ]:

            execution_error = (
                "Final database fingerprint gate failed."
            )

            control(
                "Final database fingerprint gate",
                True,
                False,
                "Finalization",
            )

            perform_rollback()

            summary = build_summary()

        if summary["Technical_Production_Promotion_Passed"]:

            try:

                published_reports = publish_reports()

            except BaseException as error:

                execution_error = (
                    f"Evidence publication failed: {error}"
                )

                control(
                    "Evidence publication completed",
                    True,
                    False,
                    "Finalization",
                )

                event(
                    "EVIDENCE_PUBLICATION_FAILED",
                    execution_error,
                )

                perform_rollback()

                summary = build_summary()

    except BaseException as error:

        execution_error = (
            f"Finalization failed: {type(error).__name__}: {error}"
        )

        perform_rollback()

        for path in published_reports:

            try:

                if path.exists():
                    path.unlink()

            except Exception:
                pass

        try:

            summary = build_summary()

        except Exception:

            print(
                "CRITICAL: Final summary could not be written."
            )

            print("Execution error:", execution_error)
            print("Rollback completed:", rollback_completed)
            print("Backup:", PRODUCTION_BACKUP)

            raise

    finally:

        for path in (
            STAGED_DATABASE,
            ROLLBACK_DATABASE,
        ):

            if path.exists():

                try:
                    path.unlink()
                except OSError as error:
                    print("Temporary file cleanup warning:", error)

        if lock_acquired and LOCK_FILE.exists():

            try:
                LOCK_FILE.unlink()
            except OSError as error:
                print("Deployment lock cleanup warning:", error)

    # =====================================================================
    # 18. FINAL CONSOLE OUTPUT
    # =====================================================================

    print("\n" + "=" * 75)
    print("INVENTORY PRODUCTION PROMOTION COMPLETION")
    print("=" * 75)

    print(f"Run ID: {RUN_ID}")

    print(
        "Controls assessed:",
        f"{summary['Controls_Assessed']:,}"
    )

    print(
        "Controls passed:",
        f"{summary['Controls_Passed']:,}"
    )

    print(
        "Controls failed:",
        f"{summary['Controls_Failed']:,}"
    )

    print(
        "Historical evidence files verified:",
        summary["Historical_Evidence_Files_Verified"]
    )

    print(
        "Source and audit tables preserved:",
        summary["Source_And_Audit_Tables_Preserved"]
    )

    print(
        "Source and audit rows preserved:",
        f"{summary['Source_And_Audit_Rows_Preserved']:,}"
    )

    print(
        "Existing analytical views preserved:",
        summary["Existing_Analytical_Views_Preserved"]
    )

    print(
        "Existing analytical rows preserved:",
        f"{summary['Existing_Analytical_Rows_Preserved']:,}"
    )

    print(
        "Existing analytical cells preserved:",
        f"{summary['Existing_Analytical_Cells_Preserved']:,}"
    )

    print(
        "Inventory analytical views promoted:",
        summary["Inventory_Views_Promoted"]
    )

    print(
        "Inventory analytical rows promoted:",
        f"{summary['Inventory_Analytical_Rows_Promoted']:,}"
    )

    print(
        "Inventory analytical columns promoted:",
        summary["Inventory_Analytical_Columns_Promoted"]
    )

    print(
        "Inventory analytical cells promoted:",
        f"{summary['Inventory_Analytical_Cells_Promoted']:,}"
    )

    print(
        "Enterprise analytical views:",
        summary["Enterprise_Analytical_Views"]
    )

    print(
        "Enterprise analytical rows:",
        summary["Enterprise_Analytical_Rows"]
    )

    print(
        "Enterprise analytical cells:",
        summary["Enterprise_Analytical_Cells"]
    )

    print(
        "All development databases unchanged:",
        summary["All_Development_Databases_Unchanged"]
    )

    print(
        "Production database promoted:",
        summary["Production_Database_Promoted"]
    )

    print(
        "Rollback attempted:",
        summary["Rollback_Attempted"]
    )

    print(
        "Rollback completed:",
        summary["Rollback_Completed"]
    )

    print(
        "Technical production promotion passed:",
        summary["Technical_Production_Promotion_Passed"]
    )

    print(
        "Ready for Script 38:",
        summary["Ready_For_Script_38"]
    )

    print(
        "Source data modifications:",
        summary["Source_Data_Modifications"]
    )

    print(
        "Business KPIs certified:",
        summary["Business_KPIs_Certified"]
    )

    print(
        "Execution time:",
        summary["Execution_Time_Seconds"],
        "seconds"
    )

    print(
        "Execution error:",
        summary["Execution_Error"]
    )

    print(
        "Archive:",
        RUN_ARCHIVE
    )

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
        if summary["Technical_Production_Promotion_Passed"]
        else 1
    )


# =========================================================================
# 19. SCRIPT ENTRY POINT
# =========================================================================

if __name__ == "__main__":

    sys.exit(main())
