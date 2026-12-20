
"""
===========================================================================
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
===========================================================================

Script: 39_inventory_analytical_dataset_generation.py
Version: 1.0
Department: Inventory and Warehouse Management
Stage: Analytical Dataset Generation

Prerequisite:
    Script 38
    Run ID: 20261212_085747_984870

Objectives:
    1. Verify historical certification evidence.
    2. Verify all six database fingerprints.
    3. Export 25 certified inventory analytical views.
    4. Reconcile every exported analytical cell.
    5. Preserve monetary integer minor units.
    6. Preserve missing values.
    7. Generate data dictionaries.
    8. Document analytical grains and model relationships.
    9. Generate governance documentation.
   10. Generate export manifests and fingerprints.
   11. Preserve all databases and historical evidence.
   12. Prepare evidence for Script 40.

Execution mode:
    Read-only database access.

Business approval:
    Not granted by this script.

===========================================================================
"""

import csv
import hashlib
import json
import math
import os
import shutil
import sqlite3
import sys
import time
import traceback

from collections import Counter
from datetime import datetime
from itertools import zip_longest
from pathlib import Path

# =========================================================================
# 01. CONFIGURATION
# =========================================================================

SCRIPT = "39"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_DIR = ROOT / "04_SQL"
DATABASE_DIR = SQL_DIR / "Database"
DEVELOPMENT_DIR = DATABASE_DIR / "Development"
VALIDATION_DIR = SQL_DIR / "Validation"
BACKUP_DIR = DATABASE_DIR / "Backups"

PROCESSED_DIR = ROOT / "03_Processed_Data"
INVENTORY_DIR = PROCESSED_DIR / "Inventory"

PREVIOUS_RUN_ID = "20261212_085747_984870"

PREVIOUS_ARCHIVE = (
    BACKUP_DIR
    / "Inventory_Numerical_Certification_Runs"
    / PREVIOUS_RUN_ID
)

PREVIOUS_SUMMARY_NAME = (
    "742_inventory_numerical_certification_summary.json"
)

PREVIOUS_SUMMARY_SHA256 = (
    "03399A3ACCBD4D6016B2A200FBE3543E276876D1724F4C055F085A51F372FBDE"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

RUN_ARCHIVE = (
    BACKUP_DIR
    / "Inventory_Analytical_Export_Runs"
    / RUN_ID
)

STAGING_DIR = (
    INVENTORY_DIR
    / f".staging_{RUN_ID}"
)

EXPORT_DIR = (
    INVENTORY_DIR
    / "Runs"
    / RUN_ID
)

DATASET_DIR = (
    STAGING_DIR
    / "Analytical_Datasets"
)

DICTIONARY_DIR = (
    STAGING_DIR
    / "Data_Dictionary"
)

MODEL_DIR = (
    STAGING_DIR
    / "Data_Model"
)

GOVERNANCE_DIR = (
    STAGING_DIR
    / "Governance"
)

MANIFEST_DIR = (
    STAGING_DIR
    / "Manifests"
)

EXPECTED_VIEWS = 25
EXPECTED_ROWS = 689847
EXPECTED_COLUMNS = 348
EXPECTED_CELLS = 10489746

EXPECTED_MONETARY_FIELDS = 10
EXPECTED_MONETARY_POSITIONS = 313034
EXPECTED_MONETARY_NULLS = 43

FETCH_SIZE = 10000

NULL_TOKEN = r"\N"

DATABASES = {

    "Production":
        DATABASE_DIR
        / "enterprise_business_health.db",

    "Finance Development":
        DEVELOPMENT_DIR
        / "enterprise_business_health_dev.db",

    "Sales Development":
        DEVELOPMENT_DIR
        / "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DEVELOPMENT_DIR
        / "enterprise_business_health_procurement_dev.db",

    "Manufacturing Development":
        DEVELOPMENT_DIR
        / "enterprise_business_health_manufacturing_dev.db",

    "Inventory Development":
        DEVELOPMENT_DIR
        / "enterprise_business_health_inventory_dev.db",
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

    "732_inventory_numerical_evidence.csv":
        "D9518FA9D956490027A3BB3EBC3A271A4AE93ACB0C2AB6284E303D02BE1850FB",

    "733_inventory_numerical_view_inventory.csv":
        "F2FF7286CB5C0C2DCA758BAE4FAA4931766BFB6DC1A34C628270D5F1D3863348",

    "734_inventory_numeric_field_profile.csv":
        "199F822AB24BB33AB851EFDD53E12224B34F63162693F498BC37B95FC7FA9BD0",

    "735_inventory_monetary_reconciliation.csv":
        "3BD7A7DCB3C8FF7CECBD501DF4DF08617B9859B979834EADF76C2F768815E788",

    "736_inventory_aggregation_certification.csv":
        "D661AB3C4A18BD74494DF13B05A2DCE662B70CA751892C6D4F012DDBACAD7968",

    "737_inventory_analytical_grain_certification.csv":
        "2ED9DBEE171393B7EB5115067B8EC1B3A71DF35D664E3BE53E99BAFEE15B9F60",

    "738_inventory_numerical_exceptions.csv":
        "35FA235E6A04BA3E9E06867593B8C269A9CFB31ECD4526B4A65956DB4ACD698E",

    "739_inventory_numerical_standards.csv":
        "44DF7619F5F043BBAB322E95365BC6ADF7E496EE4CF84E80353FAD363F0886B5",

    "740_inventory_database_preservation.csv":
        "71E64FD486D47C14F05B895C777085D96F938540A703F6580599E872AFA8C988",

    "741_inventory_numerical_controls.csv":
        "8044E1AAB2379D2148D0388B9B9AF77BA64C43FFF860D23F09AB426FBF555A6B",
}

# Support historical CSV reports containing long control values.

field_limit = sys.maxsize

while True:

    try:

        csv.field_size_limit(field_limit)
        break

    except OverflowError:

        field_limit //= 10

# =========================================================================
# 02. ANALYTICAL DATASET SPECIFICATIONS
# =========================================================================

VIEW_SPECS = {

    "vw_inv_item": {
        "rows": 266,
        "columns": 15,
        "role": "Dimension",
        "purpose": "Item master and inventory classification.",
    },

    "vw_inv_warehouse": {
        "rows": 2,
        "columns": 6,
        "role": "Dimension",
        "purpose": "Warehouse master information.",
    },

    "vw_inv_policy": {
        "rows": 478,
        "columns": 19,
        "role": "Policy Fact",
        "purpose": "Effective-dated inventory planning policies.",
    },

    "vw_inv_policy_coverage": {
        "rows": 532,
        "columns": 10,
        "role": "Coverage Fact",
        "purpose": "Item and warehouse policy coverage.",
    },

    "vw_inv_demand_forecast": {
        "rows": 66496,
        "columns": 18,
        "role": "Planning Fact",
        "purpose": "Detailed demand forecast records.",
    },

    "vw_inv_forecast_weekly": {
        "rows": 66496,
        "columns": 9,
        "role": "Aggregate Fact",
        "purpose": "Current weekly demand forecast.",
    },

    "vw_inv_material_requirement": {
        "rows": 53852,
        "columns": 14,
        "role": "Planning Fact",
        "purpose": "Material requirements and projected availability.",
    },

    "vw_inv_supply_recommendation": {
        "rows": 18732,
        "columns": 25,
        "role": "Planning Fact",
        "purpose": "Supply planning recommendations.",
    },

    "vw_inv_projected_shortage": {
        "rows": 18732,
        "columns": 12,
        "role": "Derived Fact",
        "purpose": "Projected shortage and requirement indicators.",
    },

    "vw_inv_replenishment_priority": {
        "rows": 18732,
        "columns": 15,
        "role": "Derived Fact",
        "purpose": "Replenishment priorities and expedite indicators.",
    },

    "vw_inv_recommendation_conversion": {
        "rows": 18732,
        "columns": 13,
        "role": "Derived Fact",
        "purpose": "Recorded and technically linked conversions.",
    },

    "vw_inv_goods_receipt": {
        "rows": 27683,
        "columns": 8,
        "role": "Header Fact",
        "purpose": "Purchase goods receipt headers.",
    },

    "vw_inv_goods_receipt_line": {
        "rows": 29597,
        "columns": 16,
        "role": "Movement Detail",
        "purpose": "Recorded purchase receipt movements.",
    },

    "vw_inv_production_receipt": {
        "rows": 17352,
        "columns": 16,
        "role": "Movement Detail",
        "purpose": "Recorded production completion movements.",
    },

    "vw_inv_material_issue": {
        "rows": 70126,
        "columns": 16,
        "role": "Movement Detail",
        "purpose": "Recorded manufacturing material issues.",
    },

    "vw_inv_shipment": {
        "rows": 27503,
        "columns": 16,
        "role": "Movement Detail",
        "purpose": "Recorded customer shipment movements.",
    },

    "vw_inv_sales_return": {
        "rows": 637,
        "columns": 16,
        "role": "Movement Detail",
        "purpose": "Recorded customer returns with unconfirmed disposition.",
    },

    "vw_inv_recorded_movement": {
        "rows": 145215,
        "columns": 20,
        "role": "Primary Movement Fact",
        "purpose": "Unified recorded inventory-related movements.",
    },

    "vw_inv_monthly_movement": {
        "rows": 21610,
        "columns": 12,
        "role": "Aggregate Fact",
        "purpose": "Monthly movement by item, warehouse, UOM and type.",
    },

    "vw_inv_item_warehouse_movement": {
        "rows": 462,
        "columns": 10,
        "role": "Aggregate Fact",
        "purpose": "Recorded movement by item and warehouse.",
    },

    "vw_inv_policy_risk": {
        "rows": 18732,
        "columns": 13,
        "role": "Derived Fact",
        "purpose": "Projected availability against effective policy thresholds.",
    },

    "vw_inv_planning_performance": {
        "rows": 67574,
        "columns": 11,
        "role": "Aggregate Fact",
        "purpose": "Weekly forecast and recommendation performance.",
    },

    "vw_inv_warehouse_performance": {
        "rows": 2,
        "columns": 11,
        "role": "Performance Fact",
        "purpose": "Warehouse movement and policy coverage indicators.",
    },

    "vw_inv_item_performance": {
        "rows": 266,
        "columns": 15,
        "role": "Performance Fact",
        "purpose": "Item-level movement and planning indicators.",
    },

    "vw_inv_monthly_performance": {
        "rows": 38,
        "columns": 12,
        "role": "Performance Fact",
        "purpose": "Monthly movement and planning activity.",
    },
}

PRIMARY_MOVEMENT_VIEWS = {

    "vw_inv_goods_receipt_line",
    "vw_inv_production_receipt",
    "vw_inv_material_issue",
    "vw_inv_shipment",
    "vw_inv_sales_return",
}

RECOMMENDATION_DERIVED_VIEWS = {

    "vw_inv_projected_shortage",
    "vw_inv_replenishment_priority",
    "vw_inv_recommendation_conversion",
    "vw_inv_policy_risk",
}

# =========================================================================
# 03. REPORT CONFIGURATION
# =========================================================================

REPORT_NAMES = {

    "evidence":
        "743_inventory_export_evidence.csv",

    "inventory":
        "744_inventory_dataset_inventory.csv",

    "reconciliation":
        "745_inventory_export_reconciliation.csv",

    "dictionary":
        "746_inventory_data_dictionary.csv",

    "relationships":
        "747_inventory_relationship_catalog.csv",

    "governance":
        "748_inventory_export_governance.csv",

    "controls":
        "749_inventory_export_controls.csv",

    "manifest":
        "750_inventory_export_manifest.json",

    "summary":
        "751_inventory_export_summary.json",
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
        "Dataset",
        "Role",
        "Purpose",
        "Rows",
        "Columns",
        "Cells",
        "Analytical_Key",
        "File_Size_Bytes",
        "SHA256",
        "Business_KPI_Approved",
        "Status",
    ],

    "reconciliation": [
        "View",
        "Database_Rows",
        "Exported_Rows",
        "Columns",
        "Cells_Compared",
        "Cell_Differences",
        "Missing_Rows",
        "Unexpected_Rows",
        "Null_Values",
        "Monetary_Fields",
        "Monetary_Positions",
        "Monetary_Nulls",
        "Monetary_Differences",
        "Status",
    ],

    "dictionary": [
        "Dataset",
        "Source_View",
        "Column_Position",
        "Column",
        "Observed_SQLite_Types",
        "Recommended_Power_BI_Type",
        "Analytical_Role",
        "Analytical_Key_Component",
        "Null_Values",
        "Nonnull_Values",
        "Aggregation_Rule",
        "Description",
        "Null_Representation",
    ],

    "relationships": [
        "Parent_Dataset",
        "Parent_Column",
        "Child_Dataset",
        "Child_Column",
        "Parent_Rows",
        "Parent_Unique_Keys",
        "Child_Rows",
        "Child_Nonnull_Keys",
        "Child_Null_Keys",
        "Matched_Child_Keys",
        "Unmatched_Child_Keys",
        "Cardinality_Candidate",
        "Suggested_Filter_Direction",
        "Relationship_Status",
        "Activation_Approved",
        "Notes",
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
}

REPORTS = {
    name: []
    for name in REPORT_FIELDS
}

CONTROLS = REPORTS["controls"]

GRAINS = {}
SCHEMAS = {}
DATASET_FILES = {}

# =========================================================================
# 04. GENERAL UTILITIES
# =========================================================================

def sha256_file(path):

    digest = hashlib.sha256()

    with Path(path).open("rb") as handle:

        while True:

            block = handle.read(
                8 * 1024 * 1024
            )

            if not block:
                break

            digest.update(block)

    return digest.hexdigest().upper()

def control(
    name,
    expected,
    actual,
    category="General",
):

    passed = expected == actual

    CONTROLS.append({

        "Control_ID":
            len(CONTROLS) + 1,

        "Category":
            category,

        "Control":
            name,

        "Expected":
            expected,

        "Actual":
            actual,

        "Status":
            "PASS" if passed else "FAIL",
    })

    return passed

def require(
    name,
    expected,
    actual,
    category="General",
):

    if not control(
        name,
        expected,
        actual,
        category,
    ):

        raise RuntimeError(
            f"{name}: expected {expected!r}, "
            f"actual {actual!r}"
        )

def failed_controls():

    return [
        row
        for row in CONTROLS
        if row["Status"] == "FAIL"
    ]

def read_json(path):

    with Path(path).open(
        "r",
        encoding="utf-8-sig",
    ) as handle:

        return json.load(handle)

def write_json(path, data):

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "w",
        encoding="utf-8",
    ) as handle:

        json.dump(
            data,
            handle,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )

        handle.write("\n")

def read_csv(path):

    with Path(path).open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as handle:

        return list(
            csv.DictReader(handle)
        )

def write_csv(path, rows, fields):

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=fields,
        )

        writer.writeheader()
        writer.writerows(rows)

def qi(value):

    return (
        '"'
        + str(value).replace('"', '""')
        + '"'
    )

def dataset_name(view):

    if not view.startswith("vw_inv_"):

        raise ValueError(
            f"Unexpected inventory view: {view}"
        )

    return (
        "inventory_"
        + view[len("vw_inv_"):]
        + ".csv"
    )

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
            f"{name}: SQLite sidecars",
            [],
            sidecars,
            "Database Safety",
        )

def open_readonly(path):

    connection = sqlite3.connect(

        Path(path).resolve().as_uri()
        + "?mode=ro",

        uri=True,
        timeout=30,
    )

    connection.execute(
        "PRAGMA query_only = ON"
    )

    connection.execute(
        "PRAGMA busy_timeout = 30000"
    )

    return connection

def iter_rows(connection, sql):

    cursor = connection.execute(sql)

    while True:

        batch = cursor.fetchmany(
            FETCH_SIZE
        )

        if not batch:
            break

        yield from batch

def get_columns(connection, view):

    cursor = connection.execute(
        f"SELECT * FROM {qi(view)} LIMIT 0"
    )

    return [
        item[0]
        for item in cursor.description
    ]

def get_count(connection, view):

    return connection.execute(
        f"SELECT COUNT(*) FROM {qi(view)}"
    ).fetchone()[0]

def ordered_query(view, key):

    order_by = ", ".join(
        qi(field)
        for field in key
    )

    return (
        f"SELECT * FROM {qi(view)} "
        f"ORDER BY {order_by}"
    )

# =========================================================================
# 05. HISTORICAL EVIDENCE VERIFICATION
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
        f"Evidence SHA256: {path.name}",
        expected_hash,
        actual_hash,
        "Historical Evidence",
    )

    REPORTS["evidence"].append({

        "Evidence":
            path.name,

        "Expected_SHA256":
            expected_hash,

        "Actual_SHA256":
            actual_hash,

        "Status":
            "PASS" if passed else "FAIL",
    })

    if not passed:

        raise RuntimeError(
            f"Evidence fingerprint mismatch: {path}"
        )

def verify_history():

    summary_path = (
        PREVIOUS_ARCHIVE
        / PREVIOUS_SUMMARY_NAME
    )

    verify_file(
        summary_path,
        PREVIOUS_SUMMARY_SHA256,
    )

    summary = read_json(
        summary_path
    )

    expected_summary = {

        "Run_ID":
            PREVIOUS_RUN_ID,

        "Script":
            "38",

        "Script_Version":
            "1.0",

        "Historical_Evidence_Files_Verified":
            19,

        "Controls_Assessed":
            490,

        "Controls_Passed":
            490,

        "Controls_Failed":
            0,

        "Inventory_Views_Assessed":
            25,

        "Inventory_Analytical_Rows":
            689847,

        "Inventory_Analytical_Columns":
            348,

        "Inventory_Analytical_Cells":
            10489746,

        "Analytical_Grains_Validated":
            25,

        "Null_Analytical_Key_Rows":
            0,

        "Duplicate_Analytical_Key_Rows":
            0,

        "Numeric_Fields_Profiled":
            151,

        "Numeric_Positions_Assessed":
            4170508,

        "Invalid_Numeric_Values":
            0,

        "Monetary_Fields_Assessed":
            10,

        "Monetary_Values_Compared":
            313034,

        "Monetary_Null_Values":
            43,

        "Noninteger_Monetary_Values":
            0,

        "Monetary_Differences":
            0,

        "Aggregation_Views_Assessed":
            8,

        "Aggregation_Field_Controls":
            59,

        "Aggregation_Comparisons":
            964960,

        "Aggregation_Differences":
            0,

        "Derived_Measure_Comparisons":
            122692,

        "Numerical_Exceptions":
            0,

        "All_Databases_Unchanged":
            True,

        "Full_Monetary_Precision_Certified":
            True,

        "Final_Aggregation_Certification_Completed":
            True,

        "Numerical_Field_Validation_Passed":
            True,

        "Analytical_Grain_Validation_Passed":
            True,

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
            True,

        "Ready_For_Script_39":
            True,

        "Execution_Error":
            None,
    }

    for field, expected in expected_summary.items():

        require(
            f"Script 38 summary: {field}",
            expected,
            summary.get(field),
            "Historical Evidence",
        )

    require(
        "Historical database fingerprints before",
        EXPECTED_DATABASE_HASHES,
        summary.get("Database_SHA256_Before"),
        "Historical Evidence",
    )

    require(
        "Historical database fingerprints after",
        EXPECTED_DATABASE_HASHES,
        summary.get("Database_SHA256_After"),
        "Historical Evidence",
    )

    require(
        "Script 38 report manifest",
        EXPECTED_REPORT_HASHES,
        summary.get("Report_SHA256"),
        "Historical Evidence",
    )

    for filename, expected_hash in (
        EXPECTED_REPORT_HASHES.items()
    ):

        verify_file(
            PREVIOUS_ARCHIVE / filename,
            expected_hash,
        )

    historical_inventory = read_csv(
        PREVIOUS_ARCHIVE
        / "733_inventory_numerical_view_inventory.csv"
    )

    historical_grains = read_csv(
        PREVIOUS_ARCHIVE
        / "737_inventory_analytical_grain_certification.csv"
    )

    historical_controls = read_csv(
        PREVIOUS_ARCHIVE
        / "741_inventory_numerical_controls.csv"
    )

    historical_monetary = read_csv(
        PREVIOUS_ARCHIVE
        / "735_inventory_monetary_reconciliation.csv"
    )

    require(
        "Historical inventory report rows",
        25,
        len(historical_inventory),
        "Historical Evidence",
    )

    require(
        "Historical grain report rows",
        25,
        len(historical_grains),
        "Historical Evidence",
    )

    require(
        "Historical controls report rows",
        490,
        len(historical_controls),
        "Historical Evidence",
    )

    require(
        "Historical controls not passed",
        0,
        sum(
            row["Status"] != "PASS"
            for row in historical_controls
        ),
        "Historical Evidence",
    )

    require(
        "Historical monetary fields",
        10,
        len(historical_monetary),
        "Historical Evidence",
    )

    require(
        "Historical monetary comparisons",
        EXPECTED_MONETARY_POSITIONS,
        sum(
            int(row["Values_Compared"])
            for row in historical_monetary
        ),
        "Historical Evidence",
    )

    require(
        "Historical monetary null values",
        EXPECTED_MONETARY_NULLS,
        sum(
            int(row["Null_Values"])
            for row in historical_monetary
        ),
        "Historical Evidence",
    )

    require(
        "Historical monetary differences",
        0,
        sum(
            int(row["Differences"])
            for row in historical_monetary
        ),
        "Historical Evidence",
    )

    historical_views = {

        row["View"]: row

        for row in historical_inventory
    }

    require(
        "Historical inventory view population",
        sorted(VIEW_SPECS),
        sorted(historical_views),
        "Historical Evidence",
    )

    for view, spec in VIEW_SPECS.items():

        record = historical_views[view]

        require(
            f"{view}: historical rows",
            spec["rows"],
            int(record["Rows"]),
            "Historical Evidence",
        )

        require(
            f"{view}: historical columns",
            spec["columns"],
            int(record["Columns"]),
            "Historical Evidence",
        )

        require(
            f"{view}: historical cells",
            spec["rows"] * spec["columns"],
            int(record["Cells"]),
            "Historical Evidence",
        )

        require(
            f"{view}: historical status",
            "PASS",
            record["Status"],
            "Historical Evidence",
        )

    for record in historical_grains:

        view = record["View"]

        require(
            f"{view}: historical grain status",
            "PASS",
            record["Status"],
            "Historical Evidence",
        )

        require(
            f"{view}: historical null keys",
            0,
            int(record["Null_Key_Rows"]),
            "Historical Evidence",
        )

        require(
            f"{view}: historical duplicate keys",
            0,
            int(record["Duplicate_Excess_Rows"]),
            "Historical Evidence",
        )

        GRAINS[view] = tuple(

            field.strip()

            for field in
            record["Analytical_Key"].split("|")
        )

    require(
        "Historical grain population",
        sorted(VIEW_SPECS),
        sorted(GRAINS),
        "Historical Evidence",
    )

# =========================================================================
# 06. DATABASE STRUCTURE VALIDATION
# =========================================================================

def verify_database_structure(connection):

    integrity = [

        row[0]

        for row in connection.execute(
            "PRAGMA integrity_check"
        )
    ]

    require(
        "Production database integrity",
        ["ok"],
        integrity,
        "Database Integrity",
    )

    fk_violations = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    require(
        "Foreign key violations",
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

    require(
        "Production source and audit tables",
        85,
        tables,
        "Database Structure",
    )

    all_views = connection.execute(
        """
        SELECT COUNT(*)
        FROM sqlite_master
        WHERE type = 'view'
        """
    ).fetchone()[0]

    require(
        "Enterprise analytical views",
        97,
        all_views,
        "Database Structure",
    )

    actual_inventory_views = {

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
        "Production inventory view population",
        sorted(VIEW_SPECS),
        sorted(actual_inventory_views),
        "Database Structure",
    )

    for view, spec in VIEW_SPECS.items():

        fields = get_columns(
            connection,
            view,
        )

        SCHEMAS[view] = fields

        require(
            f"{view}: column population",
            spec["columns"],
            len(fields),
            "Database Structure",
        )

        require(
            f"{view}: unique column names",
            len(fields),
            len(set(fields)),
            "Database Structure",
        )

        key = GRAINS[view]

        require(
            f"{view}: analytical key fields exist",
            True,
            all(
                field in fields
                for field in key
            ),
            "Analytical Grain",
        )

        rows = get_count(
            connection,
            view,
        )

        require(
            f"{view}: row population",
            spec["rows"],
            rows,
            "Database Structure",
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

        distinct_keys = connection.execute(
            f"""
            SELECT COUNT(*)
            FROM (
                SELECT {key_sql}
                FROM {qi(view)}
                GROUP BY {key_sql}
            )
            """
        ).fetchone()[0]

        require(
            f"{view}: null analytical keys",
            0,
            null_keys,
            "Analytical Grain",
        )

        require(
            f"{view}: duplicate analytical keys",
            0,
            rows - distinct_keys,
            "Analytical Grain",
        )

# =========================================================================
# 07. LOSSLESS CSV SERIALIZATION
# =========================================================================

def encode_cell(value):

    if value is None:

        return NULL_TOKEN

    if type(value) is int:

        return str(value)

    if type(value) is float:

        if not math.isfinite(value):

            raise ValueError(
                "Nonfinite floating-point value."
            )

        # Python repr preserves binary float round-trip precision.

        return repr(value)

    if isinstance(value, str):

        # Protect the reserved null marker from text collisions.

        if value.startswith("\\"):

            return "\\" + value

        return value

    raise TypeError(
        f"Unsupported SQLite value type: {type(value)}"
    )

def sqlite_type(value):

    if value is None:
        return "NULL"

    if type(value) is int:
        return "INTEGER"

    if type(value) is float:
        return "REAL"

    if isinstance(value, str):
        return "TEXT"

    if isinstance(value, bytes):
        return "BLOB"

    return type(value).__name__

def decoded_cell_matches(value, text):

    if value is None:

        return text == NULL_TOKEN

    if text == NULL_TOKEN:

        return False

    if type(value) is int:

        try:

            return (
                int(text) == value
                and str(int(text)) == text
            )

        except ValueError:

            return False

    if type(value) is float:

        try:

            observed = float(text)

            return (
                math.isfinite(observed)
                and observed.hex() == value.hex()
            )

        except ValueError:

            return False

    if isinstance(value, str):

        decoded = (

            text[1:]

            if text.startswith("\\\\")

            else text
        )

        return decoded == value

    return False

# =========================================================================
# 08. DATA DICTIONARY CLASSIFICATION
# =========================================================================

def recommended_type(field, observed_types):

    nonnull_types = (
        set(observed_types)
        - {"NULL"}
    )

    if field.endswith("Minor"):

        return "Whole Number"

    if field.endswith("ID"):

        if nonnull_types == {"INTEGER"}:

            return "Whole Number"

        return "Text"

    if field.endswith("Date"):

        return "Date"

    if field in {

        "PlanningWeek",
        "ForecastWeekStartDate",
        "BucketWeekStartDate",
    }:

        return "Date"

    if field.endswith("Month"):

        return "Text (YYYY-MM)"

    if nonnull_types == {"INTEGER"}:

        return "Whole Number"

    if nonnull_types and nonnull_types <= {
        "INTEGER",
        "REAL",
    }:

        return "Decimal Number"

    if nonnull_types == {"TEXT"}:

        return "Text"

    if not nonnull_types:

        return "Review All-Null Field"

    return "Review Mixed Types"

def analytical_role(field, key):

    if field in key:

        return "Analytical Key"

    if field.endswith("ID"):

        return "Identifier"

    if field.endswith("Minor"):

        return "Monetary Minor Units"

    if field.endswith("Quantity"):

        return "Quantity Measure"

    if field.endswith("Rate"):

        return "Rate Measure"

    if field.endswith("Flag"):

        return "Binary Indicator"

    if field.startswith("Is"):

        return "Status Indicator"

    if field.endswith((
        "Records",
        "Lines",
        "Groups",
        "Combinations",
    )):

        return "Count Measure"

    if field.endswith("Days"):

        return "Duration Measure"

    if field.endswith(("Date", "Month")):

        return "Time Attribute"

    return "Descriptive Attribute"

def aggregation_rule(view, field, key):

    if field in key or field.endswith("ID"):

        return "Do not summarize"

    if field.endswith("Rate"):

        return (
            "Recalculate from numerator and denominator; "
            "do not sum or average stored rates"
        )

    if field in {
        "StandardCostMinor",
        "ListPriceMinor",
    }:

        return (
            "Unit-level amount; do not sum across items"
        )

    if field.endswith("Minor"):

        return (
            "Sum only within a compatible monetary scope; "
            "currency remains unconfirmed"
        )

    if (
        "ProjectedAvailable" in field
        or "SafetyStock" in field
        or "ReorderPoint" in field
        or field == "ReorderQuantity"
        or field == "TargetDaysSupply"
    ):

        return (
            "Nonadditive or semi-additive planning value; "
            "review grain and time scope"
        )

    if field.endswith("Quantity"):

        return (
            "Aggregate only for the same item and compatible UOM; "
            "respect source and time grain"
        )

    if field.endswith("Flag") or field.startswith("Is"):

        return (
            "Count qualifying records at the declared grain"
        )

    if field == "DistinctMovementItems":

        return (
            "Nonadditive distinct count; "
            "recalculate for combined groups"
        )

    if field.endswith((
        "Records",
        "Lines",
        "Groups",
        "Combinations",
    )):

        return (
            "Sum only across disjoint groups "
            "at compatible analytical grains"
        )

    if field.endswith("Days"):

        return "Do not sum durations by default"

    return "Do not summarize by default"

def field_description(view, field):

    descriptions = {

        "ItemID":
            "Identifier of the item master record.",

        "WarehouseID":
            "Identifier of the warehouse master record.",

        "UnitOfMeasure":
            "Recorded unit of measure associated with the item.",

        "MovementEventID":
            "Movement type and source line identifier.",

        "RecordedQuantity":
            "Quantity recorded by the source movement document.",

        "RecordedStandardCostMinor":
            "Recorded standard cost expressed in integer minor units.",

        "StandardCostMinor":
            "Item standard cost expressed in integer minor units.",

        "ListPriceMinor":
            "Item list price expressed in integer minor units.",

        "GrossRecordedMovementCostMinor":
            "Gross recorded movement cost, not inventory valuation.",

        "ProposedInboundQuantity":
            "Proposed eligible inbound quantity; excludes customer returns.",

        "ProposedOutboundQuantity":
            "Proposed eligible outbound quantity.",

        "RecordedReturnQuantity":
            "Recorded eligible return quantity with unconfirmed disposition.",

        "RecordedNetFlowExcludingReturns":
            "Proposed inbound less outbound quantity; not stock on hand.",

        "ProjectedAvailableQuantity":
            "Planning projection; not an observed inventory balance.",

        "ProjectedShortageQuantity":
            "Magnitude of negative projected availability.",

        "RecordedConversionRate":
            "Recorded converted recommendations divided by recommendation records.",

        "ProposedPolicyCoverageRate":
            "Covered candidate combinations divided by candidate combinations.",

        "PhysicalInventoryCandidateFlag":
            "Proposed physical inventory item classification.",

        "ProposedMovementEligibleFlag":
            "Technical movement eligibility indicator; not business approved.",

        "ReturnDispositionUnconfirmedFlag":
            "Customer return disposition has not been established.",

        "EffectivePolicyMatchFlag":
            "Recommendation matches a date-effective inventory policy.",

        "IsCurrent":
            "Source-designated current forecast indicator.",

        "ApprovalDateRecordedFlag":
            "Indicates that a forecast approval date is recorded.",
    }

    if field in descriptions:

        return descriptions[field]

    return (
        f"{field} as defined by certified SQL view {view}; "
        "business interpretation remains subject to approval."
    )

# =========================================================================
# 09. DATASET EXPORT
# =========================================================================

def export_dataset(connection, view):

    spec = VIEW_SPECS[view]
    fields = SCHEMAS[view]
    key = GRAINS[view]

    filename = dataset_name(view)

    path = DATASET_DIR / filename

    profiles = {

        field: {
            "types": Counter(),
            "nulls": 0,
            "nonnulls": 0,
        }

        for field in fields
    }

    rows_written = 0

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as handle:

        writer = csv.writer(handle)

        writer.writerow(fields)

        for row in iter_rows(
            connection,
            ordered_query(view, key),
        ):

            encoded = []

            for field, value in zip(
                fields,
                row,
            ):

                profile = profiles[field]

                profile["types"][
                    sqlite_type(value)
                ] += 1

                if value is None:

                    profile["nulls"] += 1

                else:

                    profile["nonnulls"] += 1

                if (
                    field.endswith("Minor")
                    and value is not None
                    and type(value) is not int
                ):

                    raise RuntimeError(
                        f"Noninteger monetary value: "
                        f"{view}.{field}"
                    )

                encoded.append(
                    encode_cell(value)
                )

            writer.writerow(encoded)

            rows_written += 1

    require(
        f"{view}: exported rows",
        spec["rows"],
        rows_written,
        "Dataset Export",
    )

    require(
        f"{view}: exported file exists",
        True,
        path.is_file(),
        "Dataset Export",
    )

    require(
        f"{view}: exported file nonempty",
        True,
        path.stat().st_size > 0,
        "Dataset Export",
    )

    DATASET_FILES[view] = path

    REPORTS["inventory"].append({

        "View":
            view,

        "Dataset":
            filename,

        "Role":
            spec["role"],

        "Purpose":
            spec["purpose"],

        "Rows":
            rows_written,

        "Columns":
            len(fields),

        "Cells":
            rows_written * len(fields),

        "Analytical_Key":
            "|".join(key),

        "File_Size_Bytes":
            path.stat().st_size,

        "SHA256":
            sha256_file(path),

        "Business_KPI_Approved":
            False,

        "Status":
            "EXPORTED",
    })

    for position, field in enumerate(
        fields,
        start=1,
    ):

        profile = profiles[field]

        require(
            f"{view}.{field}: profile population",
            rows_written,
            profile["nulls"] + profile["nonnulls"],
            "Data Dictionary",
        )

        REPORTS["dictionary"].append({

            "Dataset":
                filename,

            "Source_View":
                view,

            "Column_Position":
                position,

            "Column":
                field,

            "Observed_SQLite_Types":
                "|".join(
                    sorted(profile["types"])
                ),

            "Recommended_Power_BI_Type":
                recommended_type(
                    field,
                    profile["types"],
                ),

            "Analytical_Role":
                analytical_role(
                    field,
                    key,
                ),

            "Analytical_Key_Component":
                field in key,

            "Null_Values":
                profile["nulls"],

            "Nonnull_Values":
                profile["nonnulls"],

            "Aggregation_Rule":
                aggregation_rule(
                    view,
                    field,
                    key,
                ),

            "Description":
                field_description(
                    view,
                    field,
                ),

            "Null_Representation":
                NULL_TOKEN,
        })

    print(
        f"    Exported {filename}: "
        f"{rows_written:,} rows, "
        f"{len(fields)} columns",
        flush=True,
    )

# =========================================================================
# 10. INDEPENDENT DATABASE-TO-CSV RECONCILIATION
# =========================================================================

def reconcile_dataset(connection, view):

    path = DATASET_FILES[view]

    fields = SCHEMAS[view]
    key = GRAINS[view]

    monetary_indices = {

        index

        for index, field in enumerate(fields)

        if field.endswith("Minor")
    }

    database_rows = 0
    exported_rows = 0

    compared_cells = 0
    differences = 0

    missing_rows = 0
    unexpected_rows = 0

    null_values = 0

    monetary_positions = 0
    monetary_nulls = 0
    monetary_differences = 0

    mismatch_samples = []

    sentinel = object()

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as handle:

        reader = csv.reader(handle)

        header = next(
            reader,
            None,
        )

        require(
            f"{view}: exported header",
            fields,
            header,
            "Export Reconciliation",
        )

        database_iterator = iter_rows(

            connection,

            ordered_query(
                view,
                key,
            ),
        )

        for position, pair in enumerate(

            zip_longest(
                database_iterator,
                reader,
                fillvalue=sentinel,
            ),

            start=1,
        ):

            source_row, exported_row = pair

            if source_row is not sentinel:

                database_rows += 1

            if exported_row is not sentinel:

                exported_rows += 1

            if source_row is sentinel:

                unexpected_rows += 1
                continue

            if exported_row is sentinel:

                missing_rows += 1
                continue

            if len(exported_row) != len(fields):

                differences += 1

                if len(mismatch_samples) < 20:

                    mismatch_samples.append({
                        "Row": position,
                        "Reason": "Column count mismatch",
                        "Expected": len(fields),
                        "Actual": len(exported_row),
                    })

                continue

            for index, value in enumerate(
                source_row
            ):

                observed = exported_row[index]

                compared_cells += 1

                if value is None:

                    null_values += 1

                if index in monetary_indices:

                    monetary_positions += 1

                    if value is None:

                        monetary_nulls += 1

                matches = decoded_cell_matches(
                    value,
                    observed,
                )

                if not matches:

                    differences += 1

                    if index in monetary_indices:

                        monetary_differences += 1

                    if len(mismatch_samples) < 20:

                        mismatch_samples.append({

                            "Row":
                                position,

                            "Field":
                                fields[index],

                            "Expected":
                                repr(value),

                            "Actual":
                                repr(observed),
                        })

    expected_rows = VIEW_SPECS[view]["rows"]

    checks = [

        control(
            f"{view}: database rows reconciled",
            expected_rows,
            database_rows,
            "Export Reconciliation",
        ),

        control(
            f"{view}: CSV rows reconciled",
            expected_rows,
            exported_rows,
            "Export Reconciliation",
        ),

        control(
            f"{view}: cells reconciled",
            expected_rows * len(fields),
            compared_cells,
            "Export Reconciliation",
        ),

        control(
            f"{view}: missing exported rows",
            0,
            missing_rows,
            "Export Reconciliation",
        ),

        control(
            f"{view}: unexpected exported rows",
            0,
            unexpected_rows,
            "Export Reconciliation",
        ),

        control(
            f"{view}: cell differences",
            0,
            differences,
            "Export Reconciliation",
        ),

        control(
            f"{view}: monetary differences",
            0,
            monetary_differences,
            "Export Reconciliation",
        ),
    ]

    passed = all(checks)

    REPORTS["reconciliation"].append({

        "View":
            view,

        "Database_Rows":
            database_rows,

        "Exported_Rows":
            exported_rows,

        "Columns":
            len(fields),

        "Cells_Compared":
            compared_cells,

        "Cell_Differences":
            differences,

        "Missing_Rows":
            missing_rows,

        "Unexpected_Rows":
            unexpected_rows,

        "Null_Values":
            null_values,

        "Monetary_Fields":
            len(monetary_indices),

        "Monetary_Positions":
            monetary_positions,

        "Monetary_Nulls":
            monetary_nulls,

        "Monetary_Differences":
            monetary_differences,

        "Status":
            "PASS" if passed else "FAIL",
    })

    if mismatch_samples:

        write_json(

            RUN_ARCHIVE
            / f"{view}_reconciliation_exceptions.json",

            mismatch_samples,
        )

    if not passed:

        raise RuntimeError(
            f"Export reconciliation failed: {view}"
        )

    for record in REPORTS["inventory"]:

        if record["View"] == view:

            require(
                f"{view}: file unchanged during reconciliation",
                record["SHA256"],
                sha256_file(path),
                "Export Fingerprint",
            )

            record["Status"] = "PASS"

            break

    print(
        f"    Reconciled {view}: "
        f"{compared_cells:,} cells, "
        f"{differences:,} differences",
        flush=True,
    )

# =========================================================================
# 11. RELATIONSHIP CANDIDATE ASSESSMENT
# =========================================================================

def assess_relationship(
    connection,
    parent,
    parent_field,
    child,
    child_field,
    notes,
):

    parent_rows = get_count(
        connection,
        parent,
    )

    parent_keys = set()

    parent_nulls = 0

    for row in iter_rows(
        connection,
        f"""
        SELECT {qi(parent_field)}
        FROM {qi(parent)}
        """,
    ):

        value = row[0]

        if value is None:

            parent_nulls += 1

        else:

            parent_keys.add(value)

    child_rows = 0
    child_nulls = 0

    matched = 0
    unmatched = 0

    child_keys = set()

    for row in iter_rows(
        connection,
        f"""
        SELECT {qi(child_field)}
        FROM {qi(child)}
        """,
    ):

        child_rows += 1

        value = row[0]

        if value is None:

            child_nulls += 1
            continue

        child_keys.add(value)

        if value in parent_keys:

            matched += 1

        else:

            unmatched += 1

    parent_unique = (
        parent_nulls == 0
        and len(parent_keys) == parent_rows
    )

    child_nonnull = (
        child_rows - child_nulls
    )

    child_unique = (
        len(child_keys) == child_nonnull
    )

    if parent_unique:

        cardinality = (

            "1:1 candidate"

            if child_unique

            else "1:* candidate"
        )

    else:

        cardinality = (
            "Not suitable as unique parent"
        )

    status = (

        "TECHNICALLY_MATCHED"

        if parent_unique
        and unmatched == 0

        else "REVIEW_REQUIRED"
    )

    require(
        f"{parent}.{parent_field} -> "
        f"{child}.{child_field}: population conservation",
        child_rows,
        matched + unmatched + child_nulls,
        "Relationship Assessment",
    )

    REPORTS["relationships"].append({

        "Parent_Dataset":
            dataset_name(parent),

        "Parent_Column":
            parent_field,

        "Child_Dataset":
            dataset_name(child),

        "Child_Column":
            child_field,

        "Parent_Rows":
            parent_rows,

        "Parent_Unique_Keys":
            len(parent_keys),

        "Child_Rows":
            child_rows,

        "Child_Nonnull_Keys":
            child_nonnull,

        "Child_Null_Keys":
            child_nulls,

        "Matched_Child_Keys":
            matched,

        "Unmatched_Child_Keys":
            unmatched,

        "Cardinality_Candidate":
            cardinality,

        "Suggested_Filter_Direction":
            "Single direction where supported",

        "Relationship_Status":
            status,

        "Activation_Approved":
            False,

        "Notes":
            notes,
    })

def generate_relationship_catalog(connection):

    candidates = []

    for view, fields in SCHEMAS.items():

        if (
            view != "vw_inv_item"
            and "ItemID" in fields
        ):

            candidates.append((

                "vw_inv_item",
                "ItemID",
                view,
                "ItemID",

                "Item dimension relationship candidate. "
                "Review model grain before activation.",
            ))

        if (
            view != "vw_inv_warehouse"
            and "WarehouseID" in fields
        ):

            candidates.append((

                "vw_inv_warehouse",
                "WarehouseID",
                view,
                "WarehouseID",

                "Warehouse dimension relationship candidate. "
                "Review model grain before activation.",
            ))

    for child_field in (
        "ParentItemID",
        "ComponentItemID",
    ):

        candidates.append((

            "vw_inv_item",
            "ItemID",
            "vw_inv_material_requirement",
            child_field,

            "Role-playing item relationship. "
            "Use separate parent and component dimensions "
            "or explicitly managed inactive relationships.",
        ))

    candidates.append((

        "vw_inv_goods_receipt",
        "GoodsReceiptID",
        "vw_inv_goods_receipt_line",
        "SourceHeaderID",

        "Header-to-line relationship candidate. "
        "Avoid ambiguous paths through warehouse dimensions.",
    ))

    candidates.append((

        "vw_inv_supply_recommendation",
        "SupplyPlanRecommendationID",
        "vw_inv_material_requirement",
        "SupplyPlanRecommendationID",

        "Planning reference relationship candidate. "
        "Do not multiply recommendation quantities "
        "through component-level requirements.",
    ))

    for view in sorted(
        RECOMMENDATION_DERIVED_VIEWS
    ):

        candidates.append((

            "vw_inv_supply_recommendation",
            "SupplyPlanRecommendationID",
            view,
            "SupplyPlanRecommendationID",

            "Derived recommendation extension. "
            "Prefer validated one-to-one enrichment "
            "rather than combining additive fact totals.",
        ))

    seen = set()

    for (
        parent,
        parent_field,
        child,
        child_field,
        notes,
    ) in candidates:

        signature = (
            parent,
            parent_field,
            child,
            child_field,
        )

        if signature in seen:

            raise RuntimeError(
                f"Duplicate relationship candidate: "
                f"{signature}"
            )

        seen.add(signature)

        require(
            f"Relationship parent field: "
            f"{parent}.{parent_field}",
            True,
            parent_field in SCHEMAS[parent],
            "Relationship Assessment",
        )

        require(
            f"Relationship child field: "
            f"{child}.{child_field}",
            True,
            child_field in SCHEMAS[child],
            "Relationship Assessment",
        )

        assess_relationship(

            connection,
            parent,
            parent_field,
            child,
            child_field,
            notes,
        )

    require(
        "Relationship candidates assessed",
        len(candidates),
        len(REPORTS["relationships"]),
        "Relationship Assessment",
    )

    require(
        "Relationships approved for activation",
        0,
        sum(
            row["Activation_Approved"]
            for row in REPORTS["relationships"]
        ),
        "Relationship Governance",
    )

# =========================================================================
# 12. GOVERNANCE DOCUMENTATION
# =========================================================================

def prepare_governance():

    rules = [

        (
            "Technical certification",
            "CERTIFIED",
            "Exports originate from the technically certified "
            "inventory analytical SQL layer.",
        ),

        (
            "Business KPI certification",
            "PENDING",
            "Dataset generation does not approve business KPIs.",
        ),

        (
            "Currency",
            "UNCONFIRMED",
            "Do not assign a currency symbol or currency code.",
        ),

        (
            "Monetary representation",
            "REQUIRED",
            "Preserve monetary amounts as integer minor units.",
        ),

        (
            "Monetary null values",
            "DOCUMENTED",
            "Preserve 43 missing item list prices.",
        ),

        (
            "Monetary interpretation",
            "RESTRICTED",
            "Recorded standard costs are not actual inventory valuation.",
        ),

        (
            "Actual stock on hand",
            "UNCONFIRMED",
            "Recorded movement net flow is not an actual stock balance.",
        ),

        (
            "Complete inventory ledger",
            "UNCONFIRMED",
            "Opening balances and complete stock movement coverage "
            "have not been established.",
        ),

        (
            "Inventory valuation",
            "NOT_APPROVED",
            "Do not calculate certified carrying value.",
        ),

        (
            "Inventory turnover",
            "NOT_CERTIFIED",
            "Actual average inventory balances are unavailable.",
        ),

        (
            "Inventory ageing",
            "NOT_CERTIFIED",
            "Complete stock and lot history is unavailable.",
        ),

        (
            "Actual stockout",
            "NOT_CERTIFIED",
            "Projected shortage does not establish an actual stockout.",
        ),

        (
            "Quantity aggregation",
            "RESTRICTED",
            "Do not aggregate quantities across incompatible items or UOMs.",
        ),

        (
            "Movement eligibility",
            "TECHNICAL_ONLY",
            "Movement eligibility is proposed and not business approved.",
        ),

        (
            "Movement exclusions",
            "DOCUMENTED",
            "Six nonphysical movement records remain excluded "
            "from proposed eligible quantities.",
        ),

        (
            "Customer return disposition",
            "UNCONFIRMED",
            "Customer returns are not automatically restocked.",
        ),

        (
            "Forecast selection",
            "TECHNICAL_ONLY",
            "Source-designated current forecasts are not "
            "automatically business approved.",
        ),

        (
            "Forecast approval dates",
            "DOCUMENTED",
            "Three current forecasts have no recorded approval date.",
        ),

        (
            "Effective policy gaps",
            "DOCUMENTED",
            "589 recommendations lack a date-effective policy match.",
        ),

        (
            "Inactive effective policies",
            "DOCUMENTED",
            "35 recommendations match inactive effective policies.",
        ),

        (
            "Rate aggregation",
            "RESTRICTED",
            "Recalculate rates from their component counts.",
        ),

        (
            "Distinct counts",
            "NONADDITIVE",
            "Do not sum distinct item counts across warehouses or periods.",
        ),

        (
            "Movement fact duplication",
            "PROHIBITED",
            "Do not combine unified movement totals with totals "
            "from the five constituent movement datasets.",
        ),

        (
            "Aggregate fact duplication",
            "PROHIBITED",
            "Do not sum detail and aggregate datasets together.",
        ),

        (
            "Recommendation fact duplication",
            "PROHIBITED",
            "Derived recommendation datasets repeat the "
            "recommendation analytical grain.",
        ),

        (
            "Null representation",
            "REQUIRED",
            "The reserved CSV token is backslash-N. "
            "Convert this token to null before applying data types.",
        ),

        (
            "Text escaping",
            "REQUIRED",
            "Text beginning with a backslash is escaped "
            "with one additional leading backslash.",
        ),

        (
            "Relationship activation",
            "PENDING",
            "Technically matched relationships require model review.",
        ),

        (
            "Spreadsheet formula interpretation",
            "RESTRICTED",
            "Import descriptive text as text. "
            "Do not open raw CSVs as trusted executable formulas.",
        ),

        (
            "Database preservation",
            "REQUIRED",
            "All six database fingerprints must remain unchanged.",
        ),

        (
            "Final technical certification",
            "PENDING_SCRIPT_40",
            "Export completion does not replace final inventory certification.",
        ),
    ]

    for rule, status, description in rules:

        REPORTS["governance"].append({

            "Rule":
                rule,

            "Status":
                status,

            "Description":
                description,
        })

# =========================================================================
# 13. POWER BI AND EXCEL IMPORT DOCUMENTATION
# =========================================================================

def write_import_documentation():

    readme = r"""
# Inventory Analytical Datasets

## Certification status

These datasets originate from the inventory SQL layer
that passed independent analytical validation, production
promotion, and numerical and aggregation certification.

Final inventory technical certification remains pending
Script 40.

No business KPI approval is granted.

## Dataset structure

The Analytical_Datasets directory contains 25 CSV files.

The Data_Dictionary directory contains column definitions,
observed SQLite storage types, proposed Power BI data types,
null counts and aggregation restrictions.

The Data_Model directory contains relationship candidates.

The Governance directory contains mandatory interpretation
and aggregation restrictions.

## CSV import settings

Encoding: UTF-8 with BOM
Delimiter: comma
First row: column headers
Null marker: \N

Import all fields as text initially.

Convert the exact reserved token \N to null.

A nonnull source text value beginning with a backslash
has been escaped with an additional leading backslash.
Remove one leading backslash from these escaped values
after identifying the null marker.

Apply data types using the data dictionary.

Preserve identifier columns and monetary minor units.

Do not use automatic type detection without review.

## Power BI model recommendations

Primary dimensions:

- inventory_item.csv
- inventory_warehouse.csv

Primary movement fact:

- inventory_recorded_movement.csv

Primary planning facts:

- inventory_demand_forecast.csv
- inventory_supply_recommendation.csv
- inventory_material_requirement.csv

Use aggregate datasets as alternative reporting grains,
not additional movement or planning populations.

Review relationship candidates before activation.

Avoid automatic bidirectional filtering and ambiguous
fact-to-fact relationships.

A separate enterprise calendar dimension may be introduced
during enterprise integration.

## Monetary values

Monetary fields ending in Minor are stored as integers.

Do not convert them to floating-point values for
certified reconciliation.

A display amount may be calculated by dividing by 100,
but the underlying currency remains unconfirmed.

## Inventory limitations

Recorded net flow is not actual stock on hand.

Projected availability is not an observed inventory balance.

Projected shortage is not an actual stockout.

Recorded movement cost is not inventory valuation.

Customer returns must not automatically be restocked.

Do not calculate certified inventory turnover or ageing.

## Excel

Use Data > Get Data > From Text/CSV or Power Query.

Do not double-click raw CSV files when importing
identifier fields or potentially formula-like text.

Apply the data dictionary before loading the data.

## Final certification

Do not treat this export as the final inventory certificate.

Script 40 will verify the exported files and publish
the final technical certification evidence.
"""

    path = STAGING_DIR / "README.md"

    path.write_text(
        readme.strip() + "\n",
        encoding="utf-8",
    )

    # Power Query function.
    # Import as text, decode nulls and escaped text.
    # Apply dataset-specific types separately.

    power_query = r'''
(FilePath as text) as table =>
let
    Source = Csv.Document(
        File.Contents(FilePath),
        [
            Delimiter = ",",
            Encoding = 65001,
            QuoteStyle = QuoteStyle.Csv
        ]
    ),

    Headers = Table.PromoteHeaders(
        Source,
        [PromoteAllScalars = true]
    ),

    Backslash = Character.FromNumber(92),

    NullMarker = Backslash & "N",

    DecodeValue = (Value as nullable text) as nullable text =>
        if Value = null then
            null
        else if Value = NullMarker then
            null
        else if Text.StartsWith(
            Value,
            Backslash & Backslash
        ) then
            Text.Range(Value, 1)
        else
            Value,

    Decoded = Table.TransformColumns(
        Headers,
        List.Transform(
            Table.ColumnNames(Headers),
            each {_, DecodeValue, type nullable text}
        )
    )

in
    Decoded
'''

    (
        MODEL_DIR
        / "Power_Query_CSV_Import_Function.pq"
    ).write_text(

        power_query.strip() + "\n",

        encoding="utf-8",
    )

    model_guide = {

        "Model_Status":
            "PROPOSED_NOT_ACTIVATED",

        "Primary_Dimensions": [

            dataset_name("vw_inv_item"),

            dataset_name("vw_inv_warehouse"),
        ],

        "Primary_Movement_Fact":
            dataset_name(
                "vw_inv_recorded_movement"
            ),

        "Primary_Planning_Facts": [

            dataset_name(
                "vw_inv_demand_forecast"
            ),

            dataset_name(
                "vw_inv_supply_recommendation"
            ),

            dataset_name(
                "vw_inv_material_requirement"
            ),
        ],

        "Movement_Detail_Datasets": [

            dataset_name(view)

            for view in sorted(
                PRIMARY_MOVEMENT_VIEWS
            )
        ],

        "Recommendation_Derived_Datasets": [

            dataset_name(view)

            for view in sorted(
                RECOMMENDATION_DERIVED_VIEWS
            )
        ],

        "Calendar_Dimension":
            "Pending enterprise integration",

        "Automatic_Relationship_Activation":
            False,

        "Business_KPI_Approval":
            False,

        "Quantity_Aggregation":
            "Same item and compatible UOM only",

        "Currency":
            "Unconfirmed",

        "Warnings": [

            "Do not combine unified and constituent movement totals.",

            "Do not combine detail and aggregate fact totals.",

            "Do not sum stored rates.",

            "Do not treat projected availability as actual stock.",

            "Do not treat recorded movement cost as inventory valuation.",

            "Do not automatically activate all relationship candidates.",
        ],
    }

    write_json(

        MODEL_DIR
        / "Inventory_Model_Guide.json",

        model_guide,
    )

# =========================================================================
# 14. CONSOLIDATED EXPORT VALIDATION
# =========================================================================

def verify_export_totals():

    inventory = REPORTS["inventory"]

    reconciliation = REPORTS["reconciliation"]

    dictionary = REPORTS["dictionary"]

    expected_checks = [

        (
            "Datasets exported",
            EXPECTED_VIEWS,
            len(inventory),
        ),

        (
            "Exported analytical rows",
            EXPECTED_ROWS,
            sum(
                row["Rows"]
                for row in inventory
            ),
        ),

        (
            "Exported analytical columns",
            EXPECTED_COLUMNS,
            sum(
                row["Columns"]
                for row in inventory
            ),
        ),

        (
            "Exported analytical cells",
            EXPECTED_CELLS,
            sum(
                row["Cells"]
                for row in inventory
            ),
        ),

        (
            "Reconciled datasets",
            EXPECTED_VIEWS,
            len(reconciliation),
        ),

        (
            "Reconciled analytical cells",
            EXPECTED_CELLS,
            sum(
                row["Cells_Compared"]
                for row in reconciliation
            ),
        ),

        (
            "Exported cell differences",
            0,
            sum(
                row["Cell_Differences"]
                for row in reconciliation
            ),
        ),

        (
            "Missing exported rows",
            0,
            sum(
                row["Missing_Rows"]
                for row in reconciliation
            ),
        ),

        (
            "Unexpected exported rows",
            0,
            sum(
                row["Unexpected_Rows"]
                for row in reconciliation
            ),
        ),

        (
            "Exported monetary fields",
            EXPECTED_MONETARY_FIELDS,
            sum(
                row["Monetary_Fields"]
                for row in reconciliation
            ),
        ),

        (
            "Exported monetary positions",
            EXPECTED_MONETARY_POSITIONS,
            sum(
                row["Monetary_Positions"]
                for row in reconciliation
            ),
        ),

        (
            "Exported monetary nulls",
            EXPECTED_MONETARY_NULLS,
            sum(
                row["Monetary_Nulls"]
                for row in reconciliation
            ),
        ),

        (
            "Exported monetary differences",
            0,
            sum(
                row["Monetary_Differences"]
                for row in reconciliation
            ),
        ),

        (
            "Data dictionary fields",
            EXPECTED_COLUMNS,
            len(dictionary),
        ),

        (
            "Data dictionary unique fields",
            EXPECTED_COLUMNS,
            len({

                (
                    row["Source_View"],
                    row["Column"],
                )

                for row in dictionary
            }),
        ),

        (
            "Dictionary cell population",
            EXPECTED_CELLS,
            sum(

                row["Null_Values"]
                + row["Nonnull_Values"]

                for row in dictionary
            ),
        ),

        (
            "Dictionary and reconciliation null conservation",

            sum(
                row["Null_Values"]
                for row in reconciliation
            ),

            sum(
                row["Null_Values"]
                for row in dictionary
            ),
        ),

        (
            "Datasets not reconciled successfully",
            0,
            sum(
                row["Status"] != "PASS"
                for row in inventory
            ),
        ),

        (
            "Dataset files",
            EXPECTED_VIEWS,
            len(
                list(
                    DATASET_DIR.glob("*.csv")
                )
            ),
        ),
    ]

    for name, expected, actual in expected_checks:

        require(
            name,
            expected,
            actual,
            "Consolidated Export",
        )

# =========================================================================
# 15. METADATA AND MANIFEST GENERATION
# =========================================================================

def write_metadata():

    write_csv(

        DICTIONARY_DIR
        / "Inventory_Data_Dictionary.csv",

        REPORTS["dictionary"],

        REPORT_FIELDS["dictionary"],
    )

    write_csv(

        MODEL_DIR
        / "Inventory_Relationship_Catalog.csv",

        REPORTS["relationships"],

        REPORT_FIELDS["relationships"],
    )

    write_csv(

        GOVERNANCE_DIR
        / "Inventory_Governance_Register.csv",

        REPORTS["governance"],

        REPORT_FIELDS["governance"],
    )

    write_csv(

        MANIFEST_DIR
        / "Inventory_Dataset_Inventory.csv",

        REPORTS["inventory"],

        REPORT_FIELDS["inventory"],
    )

    write_csv(

        MANIFEST_DIR
        / "Inventory_Export_Reconciliation.csv",

        REPORTS["reconciliation"],

        REPORT_FIELDS["reconciliation"],
    )

    write_import_documentation()

def create_export_manifest():

    files = []

    for path in sorted(
        STAGING_DIR.rglob("*")
    ):

        if not path.is_file():

            continue

        relative = path.relative_to(
            STAGING_DIR
        ).as_posix()

        files.append({

            "Relative_Path":
                relative,

            "Size_Bytes":
                path.stat().st_size,

            "SHA256":
                sha256_file(path),
        })

    manifest = {

        "Run_ID":
            RUN_ID,

        "Script":
            SCRIPT,

        "Script_Version":
            VERSION,

        "Previous_Certification_Run_ID":
            PREVIOUS_RUN_ID,

        "Previous_Certification_Summary_SHA256":
            PREVIOUS_SUMMARY_SHA256,

        "Production_Database_SHA256":
            EXPECTED_DATABASE_HASHES["Production"],

        "Dataset_Count":
            len(REPORTS["inventory"]),

        "Dataset_Rows":
            EXPECTED_ROWS,

        "Dataset_Columns":
            EXPECTED_COLUMNS,

        "Dataset_Cells":
            EXPECTED_CELLS,

        "CSV_Encoding":
            "utf-8-sig",

        "CSV_Delimiter":
            ",",

        "Null_Token":
            NULL_TOKEN,

        "Text_Escape_Rule":
            "Double an initial backslash in nonnull text.",

        "Monetary_Representation":
            "Integer minor units",

        "Business_KPIs_Certified":
            0,

        "Currency_Confirmed":
            False,

        "Actual_Stock_On_Hand_Confirmed":
            False,

        "Inventory_Valuation_Approved":
            False,

        "Final_Inventory_Certification":
            False,

        "Manifest_File_Count":
            len(files),

        "Manifest_Total_Bytes":
            sum(
                row["Size_Bytes"]
                for row in files
            ),

        "Files":
            files,
    }

    manifest_path = (

        MANIFEST_DIR
        / "Inventory_Export_Manifest.json"
    )

    write_json(
        manifest_path,
        manifest,
    )

    shutil.copy2(

        manifest_path,

        RUN_ARCHIVE
        / REPORT_NAMES["manifest"],
    )

    require(
        "Archived export manifest fingerprint",
        sha256_file(manifest_path),
        sha256_file(
            RUN_ARCHIVE
            / REPORT_NAMES["manifest"]
        ),
        "Manifest",
    )

    return manifest

def verify_manifest(directory, manifest):

    directory = Path(directory)

    expected_paths = {

        record["Relative_Path"]

        for record in manifest["Files"]
    }

    manifest_relative_path = (
        "Manifests/Inventory_Export_Manifest.json"
    )

    require(
        "Manifest path uniqueness",
        len(manifest["Files"]),
        len(expected_paths),
        "Manifest",
    )

    actual_paths = {

        path.relative_to(
            directory
        ).as_posix()

        for path in directory.rglob("*")

        if path.is_file()
    }

    require(
        "Manifest file population",
        sorted(
            expected_paths
            | {manifest_relative_path}
        ),
        sorted(actual_paths),
        "Manifest",
    )

    for record in manifest["Files"]:

        path = directory / record["Relative_Path"]

        require(
            f"Manifest file exists: "
            f"{record['Relative_Path']}",
            True,
            path.is_file(),
            "Manifest",
        )

        require(
            f"Manifest file size: "
            f"{record['Relative_Path']}",
            record["Size_Bytes"],
            path.stat().st_size,
            "Manifest",
        )

        require(
            f"Manifest SHA256: "
            f"{record['Relative_Path']}",
            record["SHA256"],
            sha256_file(path),
            "Manifest",
        )

    require(
        "Manifest self-copy fingerprint",
        sha256_file(
            RUN_ARCHIVE
            / REPORT_NAMES["manifest"]
        ),
        sha256_file(
            directory
            / manifest_relative_path
        ),
        "Manifest",
    )

# =========================================================================
# 16. REPORT PUBLICATION
# =========================================================================

def write_reports():

    hashes = {}

    for name, fields in REPORT_FIELDS.items():

        path = (
            RUN_ARCHIVE
            / REPORT_NAMES[name]
        )

        write_csv(

            path,

            REPORTS[name],

            fields,
        )

        hashes[path.name] = sha256_file(path)

    manifest_path = (
        RUN_ARCHIVE
        / REPORT_NAMES["manifest"]
    )

    if manifest_path.is_file():

        hashes[
            manifest_path.name
        ] = sha256_file(
            manifest_path
        )

    return hashes

def publish_reports():

    VALIDATION_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    published = []

    try:

        for filename in REPORT_NAMES.values():

            source = (
                RUN_ARCHIVE
                / filename
            )

            destination = (

                VALIDATION_DIR

                / f"{RUN_ID}_{filename}"
            )

            if destination.exists():

                raise FileExistsError(
                    destination
                )

            temporary = destination.with_suffix(

                destination.suffix + ".tmp"
            )

            try:

                shutil.copy2(
                    source,
                    temporary,
                )

                if (
                    sha256_file(source)
                    != sha256_file(temporary)
                ):

                    raise RuntimeError(
                        f"Report publication fingerprint mismatch: "
                        f"{filename}"
                    )

                os.replace(
                    temporary,
                    destination,
                )

                published.append(
                    destination
                )

            finally:

                if temporary.exists():

                    temporary.unlink()

        return published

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

    export_completed = False
    reconciliation_completed = False
    metadata_completed = False
    manifest_completed = False
    export_published = False

    manifest = None

    RUN_ARCHIVE.mkdir(
        parents=True,
        exist_ok=False,
    )

    prepare_governance()

    print("=" * 75)
    print("INVENTORY ANALYTICAL DATASET GENERATION")
    print("=" * 75)
    print("Script:", SCRIPT)
    print("Version:", VERSION)
    print("Run ID:", RUN_ID)
    print("Previous certification:", PREVIOUS_RUN_ID)

    try:

        print(
            "\n[1/12] Verifying six database fingerprints"
        )

        before.update(
            database_hashes()
        )

        for name, expected in (
            EXPECTED_DATABASE_HASHES.items()
        ):

            require(
                f"{name}: initial fingerprint",
                expected,
                before[name],
                "Database Preservation",
            )

        verify_sidecars()

        print(
            "\n[2/12] Verifying historical certification evidence"
        )

        verify_history()

        print(
            "\n[3/12] Preparing isolated export directories"
        )

        require(
            "Export staging directory absent",
            False,
            STAGING_DIR.exists(),
            "Export Safety",
        )

        require(
            "Final run directory absent",
            False,
            EXPORT_DIR.exists(),
            "Export Safety",
        )

        for directory in (

            DATASET_DIR,

            DICTIONARY_DIR,

            MODEL_DIR,

            GOVERNANCE_DIR,

            MANIFEST_DIR,
        ):

            directory.mkdir(
                parents=True,
                exist_ok=False,
            )

        print(
            "\n[4/12] Opening read-only production database"
        )

        connection = open_readonly(
            DATABASES["Production"]
        )

        verify_database_structure(
            connection
        )

        print(
            "\n[5/12] Exporting 25 analytical datasets"
        )

        for view in VIEW_SPECS:

            export_dataset(
                connection,
                view,
            )

        export_completed = True

        print(
            "\n[6/12] Reconciling every exported analytical cell"
        )

        for view in VIEW_SPECS:

            reconcile_dataset(
                connection,
                view,
            )

        reconciliation_completed = True

        print(
            "\n[7/12] Assessing relationship candidates"
        )

        generate_relationship_catalog(
            connection
        )

        print(
            "\n[8/12] Validating consolidated export totals"
        )

        verify_export_totals()

        print(
            "\n[9/12] Generating data dictionaries and model documentation"
        )

        write_metadata()

        metadata_completed = True

        print(
            "\n[10/12] Creating and verifying export manifest"
        )

        manifest = create_export_manifest()

        verify_manifest(
            STAGING_DIR,
            manifest,
        )

        manifest_completed = True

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

    print(
        "\n[11/12] Verifying database and evidence preservation"
    )

    try:

        verify_sidecars()

        after.update(
            database_hashes()
        )

        for name in DATABASES:

            control(
                f"{name}: final fingerprint",
                EXPECTED_DATABASE_HASHES[name],
                after.get(name),
                "Database Preservation",
            )

            control(
                f"{name}: unchanged",
                before.get(name),
                after.get(name),
                "Database Preservation",
            )

        for record in REPORTS["evidence"]:

            path = (
                PREVIOUS_ARCHIVE
                / record["Evidence"]
            )

            control(
                f"Historical evidence preserved: "
                f"{path.name}",
                record["Actual_SHA256"],
                sha256_file(path),
                "Evidence Preservation",
            )

    except BaseException as error:

        if execution_error is None:

            execution_error = (
                f"{type(error).__name__}: {error}"
            )

        control(
            "Final preservation verification",
            True,
            False,
            "Database Preservation",
        )

    all_databases_unchanged = (

        len(before) == 6

        and len(after) == 6

        and before == after

        and after == EXPECTED_DATABASE_HASHES
    )

    evidence_preserved = (

        len(REPORTS["evidence"]) == 11

        and all(

            row["Status"] == "PASS"

            for row in CONTROLS

            if row["Category"]
            == "Evidence Preservation"
        )

        and sum(

            row["Category"]
            == "Evidence Preservation"

            for row in CONTROLS

        ) == 11
    )

    control(
        "All six databases preserved",
        True,
        all_databases_unchanged,
        "Certification",
    )

    control(
        "Historical certification evidence preserved",
        True,
        evidence_preserved,
        "Certification",
    )

    control(
        "Dataset export completed",
        True,
        export_completed,
        "Certification",
    )

    control(
        "Complete cell reconciliation",
        True,
        reconciliation_completed,
        "Certification",
    )

    control(
        "Metadata generation completed",
        True,
        metadata_completed,
        "Certification",
    )

    control(
        "Export manifest completed",
        True,
        manifest_completed,
        "Certification",
    )

    preliminary_pass = (

        execution_error is None

        and export_completed

        and reconciliation_completed

        and metadata_completed

        and manifest_completed

        and all_databases_unchanged

        and evidence_preserved

        and not failed_controls()
    )

    print(
        "\n[12/12] Publishing validated analytical datasets"
    )

    if preliminary_pass:

        try:

            EXPORT_DIR.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            if EXPORT_DIR.exists():

                raise FileExistsError(
                    EXPORT_DIR
                )

            # Publish the isolated run directory.
            # Existing export runs are never overwritten.

            os.rename(
                STAGING_DIR,
                EXPORT_DIR,
            )

            export_published = True

            verify_manifest(
                EXPORT_DIR,
                manifest,
            )

            require(
                "Final export publication",
                True,
                EXPORT_DIR.is_dir(),
                "Publication",
            )

            verify_sidecars()

            final_hashes = database_hashes()

            require(
                "Post-publication database preservation",
                EXPECTED_DATABASE_HASHES,
                final_hashes,
                "Database Preservation",
            )

        except BaseException as error:

            execution_error = (
                f"Publication failed: {error}"
            )

            control(
                "Validated export publication",
                True,
                False,
                "Publication",
            )

            if export_published:

                quarantine = (

                    INVENTORY_DIR

                    / f".failed_{RUN_ID}"
                )

                if not quarantine.exists():

                    os.rename(
                        EXPORT_DIR,
                        quarantine,
                    )

                export_published = False

    technical_passed = (

        preliminary_pass

        and export_published

        and execution_error is None

        and not failed_controls()
    )

    inventory = REPORTS["inventory"]

    reconciliation = REPORTS["reconciliation"]

    relationship_candidates = (
        REPORTS["relationships"]
    )

    report_hashes = write_reports()

    summary = {

        "Run_ID":
            RUN_ID,

        "Script":
            SCRIPT,

        "Script_Version":
            VERSION,

        "Previous_Certification_Run_ID":
            PREVIOUS_RUN_ID,

        "Previous_Certification_Summary_SHA256":
            PREVIOUS_SUMMARY_SHA256,

        "Historical_Evidence_Files_Verified":
            sum(
                row["Status"] == "PASS"
                for row in REPORTS["evidence"]
            ),

        "Historical_Evidence_Preserved":
            evidence_preserved,

        "Controls_Assessed":
            len(CONTROLS),

        "Controls_Passed":
            sum(
                row["Status"] == "PASS"
                for row in CONTROLS
            ),

        "Controls_Failed":
            len(failed_controls()),

        "Datasets_Exported":
            len(inventory),

        "Exported_Rows":
            sum(
                row["Rows"]
                for row in inventory
            ),

        "Exported_Columns":
            sum(
                row["Columns"]
                for row in inventory
            ),

        "Exported_Cells":
            sum(
                row["Cells"]
                for row in inventory
            ),

        "Datasets_Reconciled":
            len(reconciliation),

        "Exported_Cells_Compared":
            sum(
                row["Cells_Compared"]
                for row in reconciliation
            ),

        "Exported_Cell_Differences":
            sum(
                row["Cell_Differences"]
                for row in reconciliation
            ),

        "Missing_Exported_Rows":
            sum(
                row["Missing_Rows"]
                for row in reconciliation
            ),

        "Unexpected_Exported_Rows":
            sum(
                row["Unexpected_Rows"]
                for row in reconciliation
            ),

        "Exported_Null_Values":
            sum(
                row["Null_Values"]
                for row in reconciliation
            ),

        "Monetary_Fields_Exported":
            sum(
                row["Monetary_Fields"]
                for row in reconciliation
            ),

        "Monetary_Positions_Reconciled":
            sum(
                row["Monetary_Positions"]
                for row in reconciliation
            ),

        "Monetary_Nulls_Preserved":
            sum(
                row["Monetary_Nulls"]
                for row in reconciliation
            ),

        "Monetary_Export_Differences":
            sum(
                row["Monetary_Differences"]
                for row in reconciliation
            ),

        "Data_Dictionary_Fields":
            len(REPORTS["dictionary"]),

        "Relationship_Candidates_Assessed":
            len(relationship_candidates),

        "Technically_Matched_Relationship_Candidates":
            sum(

                row["Relationship_Status"]
                == "TECHNICALLY_MATCHED"

                for row in relationship_candidates
            ),

        "Relationship_Candidates_Requiring_Review":
            sum(

                row["Relationship_Status"]
                == "REVIEW_REQUIRED"

                for row in relationship_candidates
            ),

        "Relationship_Candidates_Approved":
            0,

        "Governance_Rules_Documented":
            len(REPORTS["governance"]),

        "Dataset_Total_Bytes":
            sum(
                row["File_Size_Bytes"]
                for row in inventory
            ),

        "Manifest_File_Count":
            manifest["Manifest_File_Count"]
            if manifest is not None
            else 0,

        "Manifest_Total_Bytes":
            manifest["Manifest_Total_Bytes"]
            if manifest is not None
            else 0,

        "Export_Manifest_SHA256":
            report_hashes.get(
                REPORT_NAMES["manifest"]
            ),

        "Database_SHA256_Before":
            before,

        "Database_SHA256_After":
            after,

        "All_Databases_Unchanged":
            all_databases_unchanged,

        "Dataset_Export_Completed":
            export_completed,

        "Complete_Export_Reconciliation_Passed":
            reconciliation_completed
            and len(reconciliation) == EXPECTED_VIEWS
            and all(
                row["Status"] == "PASS"
                for row in reconciliation
            ),

        "Metadata_Generation_Completed":
            metadata_completed,

        "Export_Manifest_Completed":
            manifest_completed,

        "Analytical_Datasets_Published":
            export_published,

        "Full_Monetary_Precision_Certified":
            True,

        "Final_Aggregation_Certification_Completed":
            True,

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

        "Final_Inventory_Technical_Certification_Completed":
            False,

        "Technical_Export_Validation_Passed":
            technical_passed,

        "Ready_For_Script_40":
            technical_passed,

        "Execution_Error":
            execution_error,

        "Execution_Time_Seconds":
            round(
                time.perf_counter() - started,
                2,
            ),

        "Export_Directory":
            str(EXPORT_DIR)
            if export_published
            else None,

        "Run_Archive":
            str(RUN_ARCHIVE),

        "Report_SHA256":
            report_hashes,
    }

    summary_path = (

        RUN_ARCHIVE
        / REPORT_NAMES["summary"]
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

            summary["Controls_Assessed"] = (
                len(CONTROLS)
            )

            summary["Controls_Passed"] = sum(

                row["Status"] == "PASS"

                for row in CONTROLS
            )

            summary["Controls_Failed"] = (
                len(failed_controls())
            )

            summary[
                "Technical_Export_Validation_Passed"
            ] = False

            summary[
                "Ready_For_Script_40"
            ] = False

            summary["Execution_Error"] = (
                f"Report publication failed: {error}"
            )

            # Withdraw the export from the published run directory.

            if EXPORT_DIR.exists():

                quarantine = (

                    INVENTORY_DIR

                    / f".failed_{RUN_ID}"
                )

                try:

                    os.rename(
                        EXPORT_DIR,
                        quarantine,
                    )

                    summary[
                        "Analytical_Datasets_Published"
                    ] = False

                    summary[
                        "Export_Directory"
                    ] = None

                except OSError as quarantine_error:

                    summary["Execution_Error"] += (
                        f"; export quarantine failed: "
                        f"{quarantine_error}"
                    )

            summary["Report_SHA256"] = (
                write_reports()
            )

            write_json(
                summary_path,
                summary,
            )

    print("\n" + "=" * 75)
    print("INVENTORY ANALYTICAL EXPORT COMPLETION")
    print("=" * 75)

    display_fields = [

        ("Run ID", "Run_ID"),

        ("Historical evidence files verified",
         "Historical_Evidence_Files_Verified"),

        ("Controls assessed", "Controls_Assessed"),

        ("Controls passed", "Controls_Passed"),

        ("Controls failed", "Controls_Failed"),

        ("Datasets exported", "Datasets_Exported"),

        ("Exported rows", "Exported_Rows"),

        ("Exported columns", "Exported_Columns"),

        ("Exported cells", "Exported_Cells"),

        ("Datasets reconciled", "Datasets_Reconciled"),

        ("Exported cells compared",
         "Exported_Cells_Compared"),

        ("Exported cell differences",
         "Exported_Cell_Differences"),

        ("Missing exported rows",
         "Missing_Exported_Rows"),

        ("Unexpected exported rows",
         "Unexpected_Exported_Rows"),

        ("Exported null values",
         "Exported_Null_Values"),

        ("Monetary fields exported",
         "Monetary_Fields_Exported"),

        ("Monetary positions reconciled",
         "Monetary_Positions_Reconciled"),

        ("Monetary nulls preserved",
         "Monetary_Nulls_Preserved"),

        ("Monetary export differences",
         "Monetary_Export_Differences"),

        ("Data dictionary fields",
         "Data_Dictionary_Fields"),

        ("Relationship candidates assessed",
         "Relationship_Candidates_Assessed"),

        ("Technically matched relationship candidates",
         "Technically_Matched_Relationship_Candidates"),

        ("Relationship candidates requiring review",
         "Relationship_Candidates_Requiring_Review"),

        ("Relationship candidates approved",
         "Relationship_Candidates_Approved"),

        ("Governance rules documented",
         "Governance_Rules_Documented"),

        ("Manifest files",
         "Manifest_File_Count"),

        ("All databases unchanged",
         "All_Databases_Unchanged"),

        ("Historical evidence preserved",
         "Historical_Evidence_Preserved"),

        ("Analytical datasets published",
         "Analytical_Datasets_Published"),

        ("Technical export validation passed",
         "Technical_Export_Validation_Passed"),

        ("Ready for Script 40",
         "Ready_For_Script_40"),

        ("Business KPIs certified",
         "Business_KPIs_Certified"),

        ("Execution time",
         "Execution_Time_Seconds"),

        ("Execution error",
         "Execution_Error"),

        ("Export directory",
         "Export_Directory"),

        ("Archive",
         "Run_Archive"),
    ]

    for label, field in display_fields:

        value = summary[field]

        if type(value) is int:

            value = f"{value:,}"

        print(
            f"{label}: {value}"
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

        if summary[
            "Technical_Export_Validation_Passed"
        ]

        else 1
    )

# =========================================================================
# 18. SCRIPT ENTRY POINT
# =========================================================================

if __name__ == "__main__":

    sys.exit(main())