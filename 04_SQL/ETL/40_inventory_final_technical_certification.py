
"""
===========================================================================
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
===========================================================================

Script: 40_inventory_final_technical_certification.py
Version: 1.0
Department: Inventory and Warehouse Management
Stage: Final Technical Certification

Execution mode: Read-only database access

Technical certification does not constitute business KPI approval.

===========================================================================
"""

import csv
import hashlib
import json
import math
import os
import re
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

SCRIPT = "40"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_DIR = ROOT / "04_SQL"
DATABASE_DIR = SQL_DIR / "Database"
DEVELOPMENT_DIR = DATABASE_DIR / "Development"
BACKUP_DIR = DATABASE_DIR / "Backups"
VALIDATION_DIR = SQL_DIR / "Validation"

INVENTORY_DIR = (
    ROOT
    / "03_Processed_Data"
    / "Inventory"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

PREVIOUS_RUN_ID = "20261212_091957_887353"

NUMERICAL_RUN_ID = "20261212_085747_984870"

PREVIOUS_ARCHIVE = (
    BACKUP_DIR
    / "Inventory_Analytical_Export_Runs"
    / PREVIOUS_RUN_ID
)

NUMERICAL_ARCHIVE = (
    BACKUP_DIR
    / "Inventory_Numerical_Certification_Runs"
    / NUMERICAL_RUN_ID
)

EXPORT_DIR = (
    INVENTORY_DIR
    / "Runs"
    / PREVIOUS_RUN_ID
)

RUN_ARCHIVE = (
    BACKUP_DIR
    / "Inventory_Final_Certification_Runs"
    / RUN_ID
)

CERTIFICATION_DIR = (
    INVENTORY_DIR
    / "Certification"
    / RUN_ID
)

LATEST_POINTER = (
    INVENTORY_DIR
    / "Latest_Certified_Run.json"
)

PREVIOUS_SUMMARY_NAME = (
    "751_inventory_export_summary.json"
)

PREVIOUS_SUMMARY_SHA256 = (
    "F13069782CE9EA0996BB7674DE855D0B761BF9077C9417D820CBDE8BF18FF3B4"
)

NUMERICAL_SUMMARY_NAME = (
    "742_inventory_numerical_certification_summary.json"
)

NUMERICAL_SUMMARY_SHA256 = (
    "03399A3ACCBD4D6016B2A200FBE3543E276876D1724F4C055F085A51F372FBDE"
)

EXPORT_MANIFEST_SHA256 = (
    "EE6291E3A404F83B94172EF3F8CC57B8354B682F19C0BD8DCBED2809C80BA246"
)

EXPECTED_VIEWS = 25
EXPECTED_ROWS = 689847
EXPECTED_COLUMNS = 348
EXPECTED_CELLS = 10489746

EXPECTED_NULLS = 57624
EXPECTED_MONETARY_FIELDS = 10
EXPECTED_MONETARY_POSITIONS = 313034
EXPECTED_MONETARY_NULLS = 43

EXPECTED_RELATIONSHIPS = 48
EXPECTED_GOVERNANCE_RULES = 31

EXPECTED_MANIFEST_FILES = 33
EXPECTED_MANIFEST_BYTES = 68315299
EXPECTED_DATASET_BYTES = 68193922

EXPECTED_ENTERPRISE_VIEWS = 97
EXPECTED_ENTERPRISE_VIEW_ROWS = 2584025
EXPECTED_ENTERPRISE_VIEW_CELLS = 51672279

EXPECTED_PREVIOUS_VIEWS = 72
EXPECTED_PREVIOUS_VIEW_ROWS = 1894178
EXPECTED_PREVIOUS_VIEW_CELLS = 41182533

EXPECTED_SOURCE_TABLES = 85
EXPECTED_SOURCE_ROWS = 2270350

NULL_TOKEN = r"\N"
FETCH_SIZE = 10000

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

EXPECTED_EXPORT_REPORT_HASHES = {

    "743_inventory_export_evidence.csv":
        "E391BB9C52A78A36509C1D409EBF5C71E09E6555A208665D981894B132E2D517",

    "744_inventory_dataset_inventory.csv":
        "BED144D5C15969752FCF9EBEAA6B85679B0BEB796F5FD7877F8C6D96D8B70A0F",

    "745_inventory_export_reconciliation.csv":
        "902023F8F3519AF66DB813CE884ABF7DE9737416E551F82AA6A4D845A6B18FA6",

    "746_inventory_data_dictionary.csv":
        "F831B26BDF1390E5B488DB501F50C8BE5E7E7FE165CB69222593EB598EA24CBA",

    "747_inventory_relationship_catalog.csv":
        "46E6ED97BDA3AD70C3F4254D62D03E3620898F98F0D7192FCCBD8F66D0F02333",

    "748_inventory_export_governance.csv":
        "2088203957190FE42609651B17736EFBBA22C5C97127FFDF793E832E1C7148F3",

    "749_inventory_export_controls.csv":
        "A5205F7CB4E01F3D3E0F8CB49A136BC8839D831D93430FD69F08555C9BAF2FB7",

    "750_inventory_export_manifest.json":
        EXPORT_MANIFEST_SHA256,
}

VIEW_SPECS = {

    "vw_inv_item": (266, 15),

    "vw_inv_warehouse": (2, 6),

    "vw_inv_policy": (478, 19),

    "vw_inv_policy_coverage": (532, 10),

    "vw_inv_demand_forecast": (66496, 18),

    "vw_inv_forecast_weekly": (66496, 9),

    "vw_inv_material_requirement": (53852, 14),

    "vw_inv_supply_recommendation": (18732, 25),

    "vw_inv_projected_shortage": (18732, 12),

    "vw_inv_replenishment_priority": (18732, 15),

    "vw_inv_recommendation_conversion": (18732, 13),

    "vw_inv_goods_receipt": (27683, 8),

    "vw_inv_goods_receipt_line": (29597, 16),

    "vw_inv_production_receipt": (17352, 16),

    "vw_inv_material_issue": (70126, 16),

    "vw_inv_shipment": (27503, 16),

    "vw_inv_sales_return": (637, 16),

    "vw_inv_recorded_movement": (145215, 20),

    "vw_inv_monthly_movement": (21610, 12),

    "vw_inv_item_warehouse_movement": (462, 10),

    "vw_inv_policy_risk": (18732, 13),

    "vw_inv_planning_performance": (67574, 11),

    "vw_inv_warehouse_performance": (2, 11),

    "vw_inv_item_performance": (266, 15),

    "vw_inv_monthly_performance": (38, 12),
}

# Increase CSV field limit for historical control reports.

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
        "752_inventory_final_evidence.csv",

    "files":
        "753_inventory_final_file_verification.csv",

    "datasets":
        "754_inventory_final_dataset_certification.csv",

    "columns":
        "755_inventory_final_column_certification.csv",

    "monetary":
        "756_inventory_final_monetary_certification.csv",

    "grains":
        "757_inventory_final_grain_certification.csv",

    "relationships":
        "758_inventory_final_relationship_certification.csv",

    "enterprise":
        "759_inventory_enterprise_continuity.csv",

    "governance":
        "760_inventory_final_governance_register.csv",

    "preservation":
        "761_inventory_final_database_preservation.csv",

    "controls":
        "762_inventory_final_certification_controls.csv",

    "certificate":
        "763_inventory_final_technical_certificate.json",

    "summary":
        "764_inventory_final_certification_summary.json",

    "manifest":
        "765_inventory_final_certification_manifest.json",
}

REPORT_FIELDS = {

    "evidence": [

        "Stage",
        "File",
        "Expected_SHA256",
        "Actual_SHA256",
        "Status",
    ],

    "files": [

        "Relative_Path",
        "Expected_Bytes",
        "Actual_Bytes",
        "Expected_SHA256",
        "Actual_SHA256",
        "Status",
    ],

    "datasets": [

        "View",
        "Dataset",
        "Rows",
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
        "SHA256",
        "Status",
    ],

    "columns": [

        "View",
        "Column",
        "Column_Position",
        "Rows_Assessed",
        "Null_Values",
        "Nonnull_Values",
        "Observed_SQLite_Types",
        "Cell_Differences",
        "Dictionary_Match",
        "Status",
    ],

    "monetary": [

        "View",
        "Column",
        "Positions_Assessed",
        "Null_Values",
        "Nonnull_Values",
        "Noninteger_Values",
        "Differences",
        "Status",
    ],

    "grains": [

        "View",
        "Analytical_Key",
        "Rows",
        "Unique_Keys",
        "Null_Key_Rows",
        "Duplicate_Excess_Rows",
        "Status",
    ],

    "relationships": [

        "Parent_Dataset",
        "Parent_Column",
        "Child_Dataset",
        "Child_Column",
        "Parent_Rows",
        "Parent_Unique_Keys",
        "Child_Rows",
        "Child_Null_Keys",
        "Matched_Child_Keys",
        "Unmatched_Child_Keys",
        "Cardinality_Candidate",
        "Activation_Approved",
        "Status",
    ],

    "enterprise": [

        "Object_Type",
        "Object_Name",
        "Department",
        "Rows",
        "Columns",
        "Cells",
        "Schema_Match",
        "Content_Match",
        "Status",
    ],

    "governance": [

        "Rule",
        "Status",
        "Description",
    ],

    "preservation": [

        "Database",
        "Expected_SHA256",
        "Before_SHA256",
        "After_SHA256",
        "Unchanged",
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

HISTORICAL_FILES = {}

EXPORT_FILES = {}

DATASET_INVENTORY = {}

DICTIONARY = {}

RELATIONSHIPS = []

HISTORICAL_RECONCILIATION = {}

HISTORICAL_SUMMARY = {}

EXPORT_MANIFEST = {}


# =========================================================================
# 03. GENERAL UTILITIES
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

    return (
        "inventory_"
        + view[len("vw_inv_"):]
        + ".csv"
    )


def view_name(dataset):

    if not (
        dataset.startswith("inventory_")
        and dataset.endswith(".csv")
    ):

        raise ValueError(
            f"Invalid dataset name: {dataset}"
        )

    return (
        "vw_inv_"
        + dataset[len("inventory_"):-4]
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


def get_columns(connection, name):

    cursor = connection.execute(
        f"SELECT * FROM {qi(name)} LIMIT 0"
    )

    return [

        field[0]

        for field in cursor.description
    ]


def get_count(connection, name):

    return connection.execute(

        f"SELECT COUNT(*) FROM {qi(name)}"

    ).fetchone()[0]


def ordered_query(name, fields):

    order_sql = ", ".join(

        qi(field)

        for field in fields
    )

    return (
        f"SELECT * FROM {qi(name)} "
        f"ORDER BY {order_sql}"
    )


def safe_child(directory, relative_path):

    directory = Path(directory).resolve()

    path = (
        directory / relative_path
    ).resolve()

    if not path.is_relative_to(directory):

        raise RuntimeError(
            f"Unsafe relative path: {relative_path}"
        )

    return path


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


def valid_sha256(value):

    return bool(

        re.fullmatch(
            r"[A-Fa-f0-9]{64}",
            str(value),
        )
    )


# =========================================================================
# 04. HISTORICAL EVIDENCE CONTINUITY
# =========================================================================

def verify_evidence(stage, path, expected_hash):

    path = Path(path)

    require(
        f"{stage}: evidence exists: {path.name}",
        True,
        path.is_file(),
        "Historical Evidence",
    )

    require(
        f"{stage}: valid SHA256 format: {path.name}",
        True,
        valid_sha256(expected_hash),
        "Historical Evidence",
    )

    actual_hash = sha256_file(path)

    passed = control(

        f"{stage}: evidence SHA256: {path.name}",

        expected_hash.upper(),

        actual_hash,

        "Historical Evidence",
    )

    REPORTS["evidence"].append({

        "Stage":
            stage,

        "File":
            str(path),

        "Expected_SHA256":
            expected_hash.upper(),

        "Actual_SHA256":
            actual_hash,

        "Status":
            "PASS" if passed else "FAIL",
    })

    if not passed:

        raise RuntimeError(
            f"Historical evidence mismatch: {path}"
        )

    HISTORICAL_FILES[path] = actual_hash


def verify_summary_fields(
    stage,
    summary,
    expected_fields,
):

    for field, expected in (
        expected_fields.items()
    ):

        require(

            f"{stage}: {field}",

            expected,

            summary.get(field),

            "Historical Evidence",
        )


def verify_export_history():

    summary_path = (
        PREVIOUS_ARCHIVE
        / PREVIOUS_SUMMARY_NAME
    )

    verify_evidence(

        "39",

        summary_path,

        PREVIOUS_SUMMARY_SHA256,
    )

    summary = read_json(summary_path)

    HISTORICAL_SUMMARY.update(summary)

    expected_fields = {

        "Run_ID": PREVIOUS_RUN_ID,

        "Script": "39",

        "Script_Version": "1.0",

        "Previous_Certification_Run_ID":
            NUMERICAL_RUN_ID,

        "Previous_Certification_Summary_SHA256":
            NUMERICAL_SUMMARY_SHA256,

        "Historical_Evidence_Files_Verified": 11,

        "Historical_Evidence_Preserved": True,

        "Controls_Assessed": 1490,

        "Controls_Passed": 1490,

        "Controls_Failed": 0,

        "Datasets_Exported": 25,

        "Exported_Rows": 689847,

        "Exported_Columns": 348,

        "Exported_Cells": 10489746,

        "Datasets_Reconciled": 25,

        "Exported_Cells_Compared": 10489746,

        "Exported_Cell_Differences": 0,

        "Missing_Exported_Rows": 0,

        "Unexpected_Exported_Rows": 0,

        "Exported_Null_Values": 57624,

        "Monetary_Fields_Exported": 10,

        "Monetary_Positions_Reconciled": 313034,

        "Monetary_Nulls_Preserved": 43,

        "Monetary_Export_Differences": 0,

        "Data_Dictionary_Fields": 348,

        "Relationship_Candidates_Assessed": 48,

        "Technically_Matched_Relationship_Candidates": 48,

        "Relationship_Candidates_Requiring_Review": 0,

        "Relationship_Candidates_Approved": 0,

        "Governance_Rules_Documented": 31,

        "Dataset_Total_Bytes": EXPECTED_DATASET_BYTES,

        "Manifest_File_Count": 33,

        "Manifest_Total_Bytes": EXPECTED_MANIFEST_BYTES,

        "Export_Manifest_SHA256":
            EXPORT_MANIFEST_SHA256,

        "All_Databases_Unchanged": True,

        "Dataset_Export_Completed": True,

        "Complete_Export_Reconciliation_Passed": True,

        "Metadata_Generation_Completed": True,

        "Export_Manifest_Completed": True,

        "Analytical_Datasets_Published": True,

        "Full_Monetary_Precision_Certified": True,

        "Final_Aggregation_Certification_Completed": True,

        "Movement_Exclusions_Explained": 6,

        "Unmatched_Effective_Policies": 589,

        "Inactive_Effective_Policy_Matches": 35,

        "Source_Data_Modifications": 0,

        "SQL_Definitions_Modified": False,

        "Production_Database_Modified": False,

        "Currency_Confirmed": False,

        "Actual_Stock_On_Hand_Confirmed": False,

        "Complete_Inventory_Ledger_Confirmed": False,

        "Inventory_Valuation_Approved": False,

        "Inventory_Turnover_Certified": False,

        "Inventory_Ageing_Certified": False,

        "Business_KPIs_Certified": 0,

        "Business_Approval_Completed": False,

        "Final_Inventory_Technical_Certification_Completed":
            False,

        "Technical_Export_Validation_Passed": True,

        "Ready_For_Script_40": True,

        "Execution_Error": None,

        "Database_SHA256_Before":
            EXPECTED_DATABASE_HASHES,

        "Database_SHA256_After":
            EXPECTED_DATABASE_HASHES,

        "Report_SHA256":
            EXPECTED_EXPORT_REPORT_HASHES,
    }

    verify_summary_fields(

        "39",

        summary,

        expected_fields,
    )

    for filename, fingerprint in (
        EXPECTED_EXPORT_REPORT_HASHES.items()
    ):

        verify_evidence(

            "39",

            PREVIOUS_ARCHIVE / filename,

            fingerprint,
        )

    controls = read_csv(

        PREVIOUS_ARCHIVE

        / "749_inventory_export_controls.csv"
    )

    require(
        "Script 39 control records",
        1490,
        len(controls),
        "Historical Evidence",
    )

    require(
        "Script 39 failed controls",
        0,
        sum(
            row["Status"] != "PASS"
            for row in controls
        ),
        "Historical Evidence",
    )


def verify_numerical_history():

    summary_path = (

        NUMERICAL_ARCHIVE

        / NUMERICAL_SUMMARY_NAME
    )

    verify_evidence(

        "38",

        summary_path,

        NUMERICAL_SUMMARY_SHA256,
    )

    summary = read_json(summary_path)

    verify_summary_fields(

        "38",

        summary,

        {

            "Run_ID": NUMERICAL_RUN_ID,

            "Script": "38",

            "Controls_Assessed": 490,

            "Controls_Passed": 490,

            "Controls_Failed": 0,

            "All_Databases_Unchanged": True,

            "Full_Monetary_Precision_Certified": True,

            "Final_Aggregation_Certification_Completed":
                True,

            "Technical_Numerical_Certification_Passed":
                True,

            "Ready_For_Script_39": True,

            "Business_KPIs_Certified": 0,

            "Execution_Error": None,

            "Database_SHA256_Before":
                EXPECTED_DATABASE_HASHES,

            "Database_SHA256_After":
                EXPECTED_DATABASE_HASHES,
        },
    )

    reports = summary["Report_SHA256"]

    require(
        "Script 38 report manifest count",
        10,
        len(reports),
        "Historical Evidence",
    )

    for filename, fingerprint in reports.items():

        require(
            f"Script 38 safe report filename: {filename}",
            filename,
            Path(filename).name,
            "Historical Evidence",
        )

        verify_evidence(

            "38",

            NUMERICAL_ARCHIVE / filename,

            fingerprint,
        )

    controls = read_csv(

        NUMERICAL_ARCHIVE

        / "741_inventory_numerical_controls.csv"
    )

    require(
        "Script 38 control records",
        490,
        len(controls),
        "Historical Evidence",
    )

    require(
        "Script 38 failed controls",
        0,
        sum(
            row["Status"] != "PASS"
            for row in controls
        ),
        "Historical Evidence",
    )


def verify_earlier_inventory_history():

    # Earlier stages are located using their known run IDs
    # and archived summary filenames.

    stage_specs = [

        (
            "37A",

            "Inventory_Source_Assessment_Runs",

            "20261212_060247_287814",

            "679_inventory_source_assessment_summary.json",

            "A55FCE8F0901B52C35B9E10D967B5E04EA82E49B3757D13495CD80C8FFAF200D",

            961,
        ),

        (
            "37A2",

            "Inventory_Supplementary_Validation_Runs",

            "20261212_062117_617168",

            "693_inventory_supplementary_validation_summary.json",

            "483049293D5CADF64561644F50888EC769F16BFE4440BF93A49E98E0712E861F",

            417,
        ),

        (
            "37B",

            "Inventory_SQL_Development_Runs",

            "20261212_064555_613372",

            "703_inventory_development_summary.json",

            "86297C5238A154B74128C88ACC56938941660574D07B1FD951D02DBB1C54FFAE",

            990,
        ),

        (
            "37C1",

            "Inventory_Independent_Source_Validation_Runs",

            "20261212_074431_123562",

            "712_inventory_independent_source_validation_summary.json",

            "47EDD4FD7E21BD6682F7B5F6FFE5AD7516EE729D634153A25B8FF798BC5F707E",

            19249,
        ),
    ]

    for (
        stage,
        folder,
        run_id,
        filename,
        fingerprint,
        expected_controls,
    ) in stage_specs:

        directory = (

            BACKUP_DIR

            / folder

            / run_id
        )

        require(
            f"{stage}: archive exists",
            True,
            directory.is_dir(),
            "Historical Evidence",
        )

        # Resolve historical naming differences by fingerprint,
        # not by accepting an unverified alternative file.

        path = directory / filename

        if (
            not path.is_file()
            or sha256_file(path) != fingerprint
        ):

            matches = [

                candidate

                for candidate in directory.glob("*.json")

                if sha256_file(candidate) == fingerprint
            ]

            require(
                f"{stage}: uniquely identified summary",
                1,
                len(matches),
                "Historical Evidence",
            )

            path = matches[0]

        verify_evidence(

            stage,

            path,

            fingerprint,
        )

        summary = read_json(path)

        verify_summary_fields(

            stage,

            summary,

            {

                "Run_ID": run_id,

                "Controls_Passed":
                    expected_controls,

                "Controls_Failed": 0,

                "Execution_Error": None,
            },
        )

        reports = summary.get(
            "Report_SHA256"
        )

        require(
            f"{stage}: historical report manifest available",
            True,
            isinstance(reports, dict)
            and bool(reports),
            "Historical Evidence",
        )

        for name, expected_hash in reports.items():

            require(
                f"{stage}: safe report name: {name}",
                name,
                Path(name).name,
                "Historical Evidence",
            )

            verify_evidence(

                stage,

                directory / name,

                expected_hash,
            )

    # Verify successful 37C2 run using the known report
    # fingerprints and exact successful-run identifiers.

    c2_run = "20261212_082042_475560"

    c2_directory = (

        BACKUP_DIR

        / "Inventory_Independent_Aggregation_Validation_Runs"

        / c2_run
    )

    c2_summary_path = (

        c2_directory

        / "721_inventory_consolidated_validation_summary.json"
    )

    c2_summary = read_json(
        c2_summary_path
    )

    c2_reports = {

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

    verify_summary_fields(

        "37C2",

        c2_summary,

        {

            "Run_ID": c2_run,

            "Script": "37C2",

            "Script_Version": "1.2",

            "Controls_Passed": 1366,

            "Controls_Failed": 0,

            "Combined_Independently_Reconciled_Fields":
                348,

            "Combined_Independent_Cell_Comparisons":
                10489746,

            "Combined_Independent_Cell_Differences":
                0,

            "Combined_Monetary_Comparisons":
                313034,

            "Combined_Monetary_Differences":
                0,

            "Full_Independent_Column_Coverage":
                True,

            "Technical_Independent_Validation_Passed":
                True,

            "Ready_For_Script_37D":
                True,

            "Execution_Error":
                None,

            "Report_SHA256":
                c2_reports,
        },
    )

    for name, fingerprint in c2_reports.items():

        verify_evidence(

            "37C2",

            c2_directory / name,

            fingerprint,
        )

    # Script 38's authenticated evidence report must provide
    # the historical promotion and 37C2 summary fingerprints.

    numerical_evidence = read_csv(

        NUMERICAL_ARCHIVE

        / "732_inventory_numerical_evidence.csv"
    )

    require(
        "Script 38 historical evidence records",
        19,
        len(numerical_evidence),
        "Historical Evidence",
    )

    def locate_authenticated_hash(filename):

        candidates = set()

        for record in numerical_evidence:

            values = [

                str(value)

                for value in record.values()

                if value is not None
            ]

            if not any(

                filename.lower() in value.lower()

                for value in values
            ):

                continue

            for field, value in record.items():

                if (

                    "sha256" in field.lower()

                    and valid_sha256(value)
                ):

                    candidates.add(
                        value.upper()
                    )

        require(
            f"Authenticated historical hash: {filename}",
            1,
            len(candidates),
            "Historical Evidence",
        )

        return next(iter(candidates))

    c2_hash = locate_authenticated_hash(
        c2_summary_path.name
    )

    verify_evidence(

        "37C2",

        c2_summary_path,

        c2_hash,
    )

    # Locate Script 37D's authenticated summary.
    # The filename is identified from Script 38 evidence.

    promotion_names = set()

    for record in numerical_evidence:

        for value in record.values():

            if value is None:
                continue

            matches = re.findall(

                r"731_[A-Za-z0-9_]+\.json",

                str(value),
            )

            promotion_names.update(matches)

    require(
        "Authenticated promotion summary filename",
        1,
        len(promotion_names),
        "Historical Evidence",
    )

    promotion_name = next(
        iter(promotion_names)
    )

    promotion_hash = locate_authenticated_hash(
        promotion_name
    )

    promotion_matches = [

        path

        for path in BACKUP_DIR.rglob(
            promotion_name
        )

        if sha256_file(path) == promotion_hash
    ]

    require(
        "Authenticated promotion summary found",
        True,
        bool(promotion_matches),
        "Historical Evidence",
    )

    promotion_path = sorted(
        promotion_matches
    )[0]

    verify_evidence(

        "37D",

        promotion_path,

        promotion_hash,
    )

    promotion = read_json(
        promotion_path
    )

    verify_summary_fields(

        "37D",

        promotion,

        {

            "Controls_Failed": 0,

            "Production_Database_Promoted": True,

            "Source_Data_Modifications": 0,

            "Execution_Error": None,
        },
    )

    promotion_reports = promotion.get(
        "Report_SHA256"
    )

    require(
        "Promotion report manifest available",
        True,
        isinstance(promotion_reports, dict)
        and bool(promotion_reports),
        "Historical Evidence",
    )

    for name, fingerprint in (
        promotion_reports.items()
    ):

        require(
            f"Promotion safe report filename: {name}",
            name,
            Path(name).name,
            "Historical Evidence",
        )

        verify_evidence(

            "37D",

            promotion_path.parent / name,

            fingerprint,
        )


# =========================================================================
# 05. EXPORT MANIFEST VERIFICATION
# =========================================================================

def verify_export_manifest():

    manifest_path = (

        EXPORT_DIR

        / "Manifests"

        / "Inventory_Export_Manifest.json"
    )

    require(
        "Published export manifest fingerprint",
        EXPORT_MANIFEST_SHA256,
        sha256_file(manifest_path),
        "Export Manifest",
    )

    manifest = read_json(
        manifest_path
    )

    EXPORT_MANIFEST.update(manifest)

    expected_fields = {

        "Run_ID": PREVIOUS_RUN_ID,

        "Dataset_Count": 25,

        "Dataset_Rows": 689847,

        "Dataset_Columns": 348,

        "Dataset_Cells": 10489746,

        "CSV_Encoding": "utf-8-sig",

        "CSV_Delimiter": ",",

        "Null_Token": NULL_TOKEN,

        "Monetary_Representation":
            "Integer minor units",

        "Manifest_File_Count": 33,

        "Manifest_Total_Bytes":
            EXPECTED_MANIFEST_BYTES,

        "Production_Database_SHA256":
            EXPECTED_DATABASE_HASHES["Production"],

        "Business_KPIs_Certified": 0,

        "Currency_Confirmed": False,

        "Actual_Stock_On_Hand_Confirmed": False,

        "Inventory_Valuation_Approved": False,

        "Final_Inventory_Certification": False,
    }

    for field, expected in (
        expected_fields.items()
    ):

        require(

            f"Export manifest: {field}",

            expected,

            manifest.get(field),

            "Export Manifest",
        )

    entries = manifest["Files"]

    require(
        "Manifest entries",
        EXPECTED_MANIFEST_FILES,
        len(entries),
        "Export Manifest",
    )

    relative_paths = {

        row["Relative_Path"]

        for row in entries
    }

    require(
        "Unique manifest paths",
        EXPECTED_MANIFEST_FILES,
        len(relative_paths),
        "Export Manifest",
    )

    actual_paths = {

        path.relative_to(
            EXPORT_DIR
        ).as_posix()

        for path in EXPORT_DIR.rglob("*")

        if path.is_file()
    }

    require(
        "Published file population",
        sorted(
            relative_paths
            | {
                "Manifests/Inventory_Export_Manifest.json"
            }
        ),
        sorted(actual_paths),
        "Export Manifest",
    )

    for record in entries:

        relative = record["Relative_Path"]

        path = safe_child(
            EXPORT_DIR,
            relative,
        )

        require(
            f"Export file exists: {relative}",
            True,
            path.is_file(),
            "Export Manifest",
        )

        actual_size = path.stat().st_size

        actual_hash = sha256_file(path)

        size_pass = control(

            f"Export file size: {relative}",

            record["Size_Bytes"],

            actual_size,

            "Export Manifest",
        )

        hash_pass = control(

            f"Export file SHA256: {relative}",

            record["SHA256"],

            actual_hash,

            "Export Manifest",
        )

        passed = size_pass and hash_pass

        REPORTS["files"].append({

            "Relative_Path":
                relative,

            "Expected_Bytes":
                record["Size_Bytes"],

            "Actual_Bytes":
                actual_size,

            "Expected_SHA256":
                record["SHA256"],

            "Actual_SHA256":
                actual_hash,

            "Status":
                "PASS" if passed else "FAIL",
        })

        if not passed:

            raise RuntimeError(
                f"Published file verification failed: {relative}"
            )

        EXPORT_FILES[path] = actual_hash

    EXPORT_FILES[manifest_path] = (
        EXPORT_MANIFEST_SHA256
    )

    require(
        "Manifest-listed bytes",
        EXPECTED_MANIFEST_BYTES,
        sum(
            row["Actual_Bytes"]
            for row in REPORTS["files"]
        ),
        "Export Manifest",
    )


# =========================================================================
# 06. METADATA VERIFICATION
# =========================================================================

def load_metadata():

    inventory = read_csv(

        PREVIOUS_ARCHIVE

        / "744_inventory_dataset_inventory.csv"
    )

    reconciliation = read_csv(

        PREVIOUS_ARCHIVE

        / "745_inventory_export_reconciliation.csv"
    )

    dictionary = read_csv(

        PREVIOUS_ARCHIVE

        / "746_inventory_data_dictionary.csv"
    )

    relationships = read_csv(

        PREVIOUS_ARCHIVE

        / "747_inventory_relationship_catalog.csv"
    )

    governance = read_csv(

        PREVIOUS_ARCHIVE

        / "748_inventory_export_governance.csv"
    )

    require(
        "Dataset inventory records",
        25,
        len(inventory),
        "Metadata",
    )

    require(
        "Historical reconciliation records",
        25,
        len(reconciliation),
        "Metadata",
    )

    require(
        "Data dictionary records",
        348,
        len(dictionary),
        "Metadata",
    )

    require(
        "Relationship records",
        48,
        len(relationships),
        "Metadata",
    )

    require(
        "Governance records",
        31,
        len(governance),
        "Metadata",
    )

    DATASET_INVENTORY.update({

        row["View"]: row

        for row in inventory
    })

    HISTORICAL_RECONCILIATION.update({

        row["View"]: row

        for row in reconciliation
    })

    DICTIONARY.update({

        (
            row["Source_View"],
            row["Column"],
        ): row

        for row in dictionary
    })

    RELATIONSHIPS.extend(
        relationships
    )

    REPORTS["governance"].extend(
        governance
    )

    require(
        "Unique dataset inventory records",
        25,
        len(DATASET_INVENTORY),
        "Metadata",
    )

    require(
        "Unique dictionary records",
        348,
        len(DICTIONARY),
        "Metadata",
    )

    require(
        "Unique reconciliation records",
        25,
        len(HISTORICAL_RECONCILIATION),
        "Metadata",
    )

    require(
        "Inventory view population",
        sorted(VIEW_SPECS),
        sorted(DATASET_INVENTORY),
        "Metadata",
    )

    manifest_entries = {

        row["Relative_Path"]: row

        for row in EXPORT_MANIFEST["Files"]
    }

    for view, spec in VIEW_SPECS.items():

        row = DATASET_INVENTORY[view]

        require(
            f"{view}: inventory row count",
            spec[0],
            int(row["Rows"]),
            "Metadata",
        )

        require(
            f"{view}: inventory column count",
            spec[1],
            int(row["Columns"]),
            "Metadata",
        )

        require(
            f"{view}: inventory cell count",
            spec[0] * spec[1],
            int(row["Cells"]),
            "Metadata",
        )

        require(
            f"{view}: dataset filename",
            dataset_name(view),
            row["Dataset"],
            "Metadata",
        )

        require(
            f"{view}: historical export status",
            "PASS",
            row["Status"],
            "Metadata",
        )

        require(
            f"{view}: business approval",
            "False",
            row["Business_KPI_Approved"],
            "Governance",
        )

        relative = (
            "Analytical_Datasets/"
            + row["Dataset"]
        )

        entry = manifest_entries[relative]

        require(
            f"{view}: inventory-manifest fingerprint",
            row["SHA256"],
            entry["SHA256"],
            "Metadata",
        )

        require(
            f"{view}: inventory-manifest size",
            int(row["File_Size_Bytes"]),
            entry["Size_Bytes"],
            "Metadata",
        )

    require(
        "Total analytical dataset bytes",
        EXPECTED_DATASET_BYTES,
        sum(
            int(row["File_Size_Bytes"])
            for row in inventory
        ),
        "Metadata",
    )

    metadata_pairs = {

        "744_inventory_dataset_inventory.csv":
            "Manifests/Inventory_Dataset_Inventory.csv",

        "745_inventory_export_reconciliation.csv":
            "Manifests/Inventory_Export_Reconciliation.csv",

        "746_inventory_data_dictionary.csv":
            "Data_Dictionary/Inventory_Data_Dictionary.csv",

        "747_inventory_relationship_catalog.csv":
            "Data_Model/Inventory_Relationship_Catalog.csv",

        "748_inventory_export_governance.csv":
            "Governance/Inventory_Governance_Register.csv",
    }

    for archived_name, published_name in (
        metadata_pairs.items()
    ):

        require(
            f"Metadata copy: {published_name}",
            sha256_file(
                PREVIOUS_ARCHIVE / archived_name
            ),
            sha256_file(
                EXPORT_DIR / published_name
            ),
            "Metadata",
        )


# =========================================================================
# 07. PRODUCTION DATABASE VALIDATION
# =========================================================================

def get_objects(connection, object_type):

    return {

        name: sql

        for name, sql in connection.execute(

            """
            SELECT name, sql
            FROM sqlite_master
            WHERE type = ?
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """,

            (object_type,),
        )
    }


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

    violations = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    require(
        "Production foreign key violations",
        0,
        len(violations),
        "Database Integrity",
    )

    tables = get_objects(
        connection,
        "table",
    )

    views = get_objects(
        connection,
        "view",
    )

    require(
        "Production source and audit tables",
        EXPECTED_SOURCE_TABLES,
        len(tables),
        "Database Structure",
    )

    require(
        "Enterprise analytical views",
        EXPECTED_ENTERPRISE_VIEWS,
        len(views),
        "Database Structure",
    )

    inventory_views = {

        name

        for name in views

        if name.startswith("vw_inv_")
    }

    require(
        "Inventory analytical views",
        sorted(VIEW_SPECS),
        sorted(inventory_views),
        "Database Structure",
    )


# =========================================================================
# 08. PREVIOUS DEPARTMENTAL CONTINUITY
# =========================================================================

def canonical_value(value):

    if value is None:

        return ["NULL", None]

    if type(value) is int:

        return ["INTEGER", str(value)]

    if type(value) is float:

        if not math.isfinite(value):

            raise ValueError(
                "Nonfinite SQLite value"
            )

        return ["REAL", value.hex()]

    if isinstance(value, str):

        return ["TEXT", value]

    if isinstance(value, bytes):

        return ["BLOB", value.hex()]

    raise TypeError(
        f"Unsupported SQLite type: {type(value)}"
    )


def content_digest(connection, name, fields):

    # A typed canonical row digest preserves NULL,
    # text, integer and floating-point distinctions.

    # Row digests are sorted to compare multisets,
    # independent of SQLite row-return order.

    digests = []

    count = 0

    for row in iter_rows(

        connection,

        f"SELECT * FROM {qi(name)}",
    ):

        canonical = [

            canonical_value(value)

            for value in row
        ]

        payload = json.dumps(

            canonical,

            ensure_ascii=False,

            separators=(",", ":"),

            allow_nan=False,
        ).encode("utf-8")

        digests.append(
            hashlib.sha256(payload).digest()
        )

        count += 1

    digests.sort()

    digest = hashlib.sha256()

    for row_digest in digests:

        digest.update(row_digest)

    return (

        count,

        digest.hexdigest().upper(),
    )


def department_name(view):

    if view.startswith("vw_fin_"):

        return "Finance"

    if view.startswith("vw_sales_"):

        return "Sales"

    if view.startswith("vw_prc_"):

        return "Procurement"

    if view.startswith("vw_mfg_"):

        return "Manufacturing"

    if view.startswith("vw_inv_"):

        return "Inventory"

    return "Previous Enterprise Layer"


def verify_enterprise_continuity(
    production,
    baseline,
):

    production_tables = get_objects(
        production,
        "table",
    )

    baseline_tables = get_objects(
        baseline,
        "table",
    )

    production_views = get_objects(
        production,
        "view",
    )

    baseline_views = get_objects(
        baseline,
        "view",
    )

    require(
        "Baseline table population",
        sorted(baseline_tables),
        sorted(production_tables),
        "Enterprise Continuity",
    )

    require(
        "Previous analytical view population",
        EXPECTED_PREVIOUS_VIEWS,
        len(baseline_views),
        "Enterprise Continuity",
    )

    require(
        "Preserved previous analytical views",
        sorted(baseline_views),
        sorted(

            view

            for view in production_views

            if not view.startswith("vw_inv_")
        ),
        "Enterprise Continuity",
    )

    # The manufacturing development database is the
    # pinned pre-inventory production baseline.

    source_rows = 0

    previous_rows = 0

    previous_cells = 0

    for object_type, baseline_objects, current_objects in (

        (
            "table",
            baseline_tables,
            production_tables,
        ),

        (
            "view",
            baseline_views,
            production_views,
        ),
    ):

        for name, original_sql in (
            baseline_objects.items()
        ):

            require(
                f"{name}: preserved SQL definition",
                original_sql,
                current_objects[name],
                "Enterprise Continuity",
            )

            original_fields = get_columns(
                baseline,
                name,
            )

            current_fields = get_columns(
                production,
                name,
            )

            require(
                f"{name}: preserved column definitions",
                original_fields,
                current_fields,
                "Enterprise Continuity",
            )

            original_count, original_hash = (
                content_digest(

                    baseline,

                    name,

                    original_fields,
                )
            )

            current_count, current_hash = (
                content_digest(

                    production,

                    name,

                    current_fields,
                )
            )

            require(
                f"{name}: preserved row count",
                original_count,
                current_count,
                "Enterprise Continuity",
            )

            require(
                f"{name}: preserved content digest",
                original_hash,
                current_hash,
                "Enterprise Continuity",
            )

            cells = (

                current_count

                * len(current_fields)
            )

            if object_type == "table":

                source_rows += current_count

                department = "Source and Audit"

            else:

                previous_rows += current_count

                previous_cells += cells

                department = department_name(name)

            REPORTS["enterprise"].append({

                "Object_Type":
                    object_type,

                "Object_Name":
                    name,

                "Department":
                    department,

                "Rows":
                    current_count,

                "Columns":
                    len(current_fields),

                "Cells":
                    cells,

                "Schema_Match":
                    True,

                "Content_Match":
                    True,

                "Status":
                    "PASS",
            })

            print(

                f"    Preserved {object_type}: "
                f"{name} ({current_count:,} rows)",

                flush=True,
            )

    require(
        "Preserved source and audit rows",
        EXPECTED_SOURCE_ROWS,
        source_rows,
        "Enterprise Continuity",
    )

    require(
        "Preserved previous analytical rows",
        EXPECTED_PREVIOUS_VIEW_ROWS,
        previous_rows,
        "Enterprise Continuity",
    )

    require(
        "Preserved previous analytical cells",
        EXPECTED_PREVIOUS_VIEW_CELLS,
        previous_cells,
        "Enterprise Continuity",
    )


# =========================================================================
# 09. INDEPENDENT CSV DECODING
# =========================================================================

def cell_matches(source_value, exported_value):

    if source_value is None:

        return exported_value == NULL_TOKEN

    if exported_value == NULL_TOKEN:

        return False

    if type(source_value) is int:

        try:

            decoded = int(exported_value)

            return (

                decoded == source_value

                and str(decoded) == exported_value
            )

        except ValueError:

            return False

    if type(source_value) is float:

        try:

            decoded = float(exported_value)

            return (

                math.isfinite(decoded)

                and decoded.hex()
                == source_value.hex()
            )

        except ValueError:

            return False

    if isinstance(source_value, str):

        decoded = (

            exported_value[1:]

            if exported_value.startswith("\\\\")

            else exported_value
        )

        return decoded == source_value

    return False


# =========================================================================
# 10. FINAL DATASET CERTIFICATION
# =========================================================================

def certify_dataset(connection, view):

    record = DATASET_INVENTORY[view]

    expected_rows, expected_columns = (
        VIEW_SPECS[view]
    )

    path = (

        EXPORT_DIR

        / "Analytical_Datasets"

        / record["Dataset"]
    )

    fields = get_columns(
        connection,
        view,
    )

    key = tuple(

        field.strip()

        for field in
        record["Analytical_Key"].split("|")
    )

    require(
        f"{view}: column count",
        expected_columns,
        len(fields),
        "Dataset Certification",
    )

    require(
        f"{view}: analytical key fields",
        True,
        all(
            field in fields
            for field in key
        ),
        "Analytical Grain",
    )

    require(
        f"{view}: analytical key unique components",
        len(key),
        len(set(key)),
        "Analytical Grain",
    )

    key_indices = [

        fields.index(field)

        for field in key
    ]

    monetary_indices = {

        index

        for index, field in enumerate(fields)

        if field.endswith("Minor")
    }

    profiles = [

        {

            "nulls": 0,

            "nonnulls": 0,

            "types": Counter(),

            "differences": 0,

            "noninteger": 0,
        }

        for field in fields
    ]

    observed_keys = set()

    null_keys = 0

    duplicate_keys = 0

    source_rows = 0

    export_rows = 0

    compared_cells = 0

    cell_differences = 0

    missing_rows = 0

    unexpected_rows = 0

    exceptions = []

    sentinel = object()

    with path.open(

        "r",

        encoding="utf-8-sig",

        newline="",
    ) as handle:

        reader = csv.reader(handle)

        header = next(reader, None)

        require(
            f"{view}: CSV header",
            fields,
            header,
            "Dataset Certification",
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

            source_row, export_row = pair

            if source_row is not sentinel:

                source_rows += 1

            if export_row is not sentinel:

                export_rows += 1

            if source_row is sentinel:

                unexpected_rows += 1
                continue

            if export_row is sentinel:

                missing_rows += 1
                continue

            if len(export_row) != len(fields):

                cell_differences += 1
                continue

            analytical_key = tuple(

                source_row[index]

                for index in key_indices
            )

            if any(

                value is None

                for value in analytical_key
            ):

                null_keys += 1

            if analytical_key in observed_keys:

                duplicate_keys += 1

            observed_keys.add(
                analytical_key
            )

            for index, source_value in enumerate(
                source_row
            ):

                profile = profiles[index]

                profile["types"][
                    sqlite_type(source_value)
                ] += 1

                if source_value is None:

                    profile["nulls"] += 1

                else:

                    profile["nonnulls"] += 1

                if (

                    index in monetary_indices

                    and source_value is not None

                    and type(source_value) is not int
                ):

                    profile["noninteger"] += 1

                compared_cells += 1

                if not cell_matches(

                    source_value,

                    export_row[index],
                ):

                    cell_differences += 1

                    profile["differences"] += 1

                    if len(exceptions) < 20:

                        exceptions.append({

                            "Row":
                                position,

                            "Column":
                                fields[index],

                            "Source":
                                repr(source_value),

                            "Export":
                                repr(export_row[index]),
                        })

    if exceptions:

        write_json(

            RUN_ARCHIVE

            / f"{view}_exceptions.json",

            exceptions,
        )

    require(
        f"{view}: database row count",
        expected_rows,
        source_rows,
        "Dataset Certification",
    )

    require(
        f"{view}: exported row count",
        expected_rows,
        export_rows,
        "Dataset Certification",
    )

    require(
        f"{view}: compared cells",
        expected_rows * expected_columns,
        compared_cells,
        "Dataset Certification",
    )

    require(
        f"{view}: missing rows",
        0,
        missing_rows,
        "Dataset Certification",
    )

    require(
        f"{view}: unexpected rows",
        0,
        unexpected_rows,
        "Dataset Certification",
    )

    require(
        f"{view}: cell differences",
        0,
        cell_differences,
        "Dataset Certification",
    )

    require(
        f"{view}: null analytical keys",
        0,
        null_keys,
        "Analytical Grain",
    )

    require(
        f"{view}: duplicate analytical keys",
        0,
        duplicate_keys,
        "Analytical Grain",
    )

    require(
        f"{view}: unique analytical keys",
        expected_rows,
        len(observed_keys),
        "Analytical Grain",
    )

    REPORTS["grains"].append({

        "View":
            view,

        "Analytical_Key":
            "|".join(key),

        "Rows":
            source_rows,

        "Unique_Keys":
            len(observed_keys),

        "Null_Key_Rows":
            null_keys,

        "Duplicate_Excess_Rows":
            duplicate_keys,

        "Status":
            "PASS",
    })

    for index, field in enumerate(fields):

        profile = profiles[index]

        dictionary = DICTIONARY[
            (view, field)
        ]

        observed_types = "|".join(

            sorted(profile["types"])
        )

        expected_dictionary = {

            "Dataset":
                record["Dataset"],

            "Column_Position":
                str(index + 1),

            "Observed_SQLite_Types":
                observed_types,

            "Null_Values":
                str(profile["nulls"]),

            "Nonnull_Values":
                str(profile["nonnulls"]),

            "Analytical_Key_Component":
                str(field in key),

            "Null_Representation":
                NULL_TOKEN,
        }

        for name, expected in (
            expected_dictionary.items()
        ):

            require(

                f"{view}.{field}: dictionary {name}",

                expected,

                dictionary[name],

                "Column Certification",
            )

        require(
            f"{view}.{field}: column population",
            expected_rows,
            profile["nulls"]
            + profile["nonnulls"],
            "Column Certification",
        )

        require(
            f"{view}.{field}: column differences",
            0,
            profile["differences"],
            "Column Certification",
        )

        REPORTS["columns"].append({

            "View":
                view,

            "Column":
                field,

            "Column_Position":
                index + 1,

            "Rows_Assessed":
                expected_rows,

            "Null_Values":
                profile["nulls"],

            "Nonnull_Values":
                profile["nonnulls"],

            "Observed_SQLite_Types":
                observed_types,

            "Cell_Differences":
                profile["differences"],

            "Dictionary_Match":
                True,

            "Status":
                "PASS",
        })

        if index in monetary_indices:

            require(
                f"{view}.{field}: noninteger monetary values",
                0,
                profile["noninteger"],
                "Monetary Certification",
            )

            require(
                f"{view}.{field}: monetary differences",
                0,
                profile["differences"],
                "Monetary Certification",
            )

            REPORTS["monetary"].append({

                "View":
                    view,

                "Column":
                    field,

                "Positions_Assessed":
                    expected_rows,

                "Null_Values":
                    profile["nulls"],

                "Nonnull_Values":
                    profile["nonnulls"],

                "Noninteger_Values":
                    profile["noninteger"],

                "Differences":
                    profile["differences"],

                "Status":
                    "PASS",
            })

    null_values = sum(

        profile["nulls"]

        for profile in profiles
    )

    monetary_positions = (

        expected_rows

        * len(monetary_indices)
    )

    monetary_nulls = sum(

        profiles[index]["nulls"]

        for index in monetary_indices
    )

    monetary_differences = sum(

        profiles[index]["differences"]

        for index in monetary_indices
    )

    historical = HISTORICAL_RECONCILIATION[view]

    for field, actual in {

        "Database_Rows": source_rows,

        "Exported_Rows": export_rows,

        "Columns": len(fields),

        "Cells_Compared": compared_cells,

        "Cell_Differences": cell_differences,

        "Missing_Rows": missing_rows,

        "Unexpected_Rows": unexpected_rows,

        "Null_Values": null_values,

        "Monetary_Fields": len(monetary_indices),

        "Monetary_Positions": monetary_positions,

        "Monetary_Nulls": monetary_nulls,

        "Monetary_Differences": monetary_differences,

    }.items():

        require(

            f"{view}: historical reconciliation {field}",

            int(historical[field]),

            actual,

            "Historical Reconciliation",
        )

    actual_hash = sha256_file(path)

    require(
        f"{view}: final dataset fingerprint",
        record["SHA256"],
        actual_hash,
        "Dataset Certification",
    )

    REPORTS["datasets"].append({

        "View":
            view,

        "Dataset":
            record["Dataset"],

        "Rows":
            export_rows,

        "Columns":
            len(fields),

        "Cells_Compared":
            compared_cells,

        "Cell_Differences":
            cell_differences,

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

        "SHA256":
            actual_hash,

        "Status":
            "PASS",
    })

    print(

        f"    Certified {view}: "
        f"{export_rows:,} rows, "
        f"{compared_cells:,} cells, "
        f"{cell_differences:,} differences",

        flush=True,
    )


# =========================================================================
# 11. RELATIONSHIP CERTIFICATION
# =========================================================================

def certify_relationships(connection):

    seen = set()

    for record in RELATIONSHIPS:

        parent = view_name(
            record["Parent_Dataset"]
        )

        child = view_name(
            record["Child_Dataset"]
        )

        parent_field = record["Parent_Column"]

        child_field = record["Child_Column"]

        signature = (

            parent,

            parent_field,

            child,

            child_field,
        )

        require(
            f"Unique relationship: {signature}",
            False,
            signature in seen,
            "Relationship Certification",
        )

        seen.add(signature)

        parent_values = [

            row[0]

            for row in iter_rows(

                connection,

                f"""
                SELECT {qi(parent_field)}
                FROM {qi(parent)}
                """,
            )
        ]

        parent_keys = {

            value

            for value in parent_values

            if value is not None
        }

        require(
            f"{signature}: parent uniqueness",
            len(parent_values),
            len(parent_keys),
            "Relationship Certification",
        )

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

        child_nonnull = (

            child_rows - child_nulls
        )

        cardinality = (

            "1:1 candidate"

            if len(child_keys) == child_nonnull

            else "1:* candidate"
        )

        comparisons = {

            "Parent_Rows":
                len(parent_values),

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
        }

        for field, actual in comparisons.items():

            require(

                f"{signature}: {field}",

                int(record[field]),

                actual,

                "Relationship Certification",
            )

        require(
            f"{signature}: unmatched keys",
            0,
            unmatched,
            "Relationship Certification",
        )

        require(
            f"{signature}: population conservation",
            child_rows,
            matched + unmatched + child_nulls,
            "Relationship Certification",
        )

        require(
            f"{signature}: cardinality",
            record["Cardinality_Candidate"],
            cardinality,
            "Relationship Certification",
        )

        require(
            f"{signature}: activation approval",
            "False",
            record["Activation_Approved"],
            "Relationship Governance",
        )

        REPORTS["relationships"].append({

            "Parent_Dataset":
                record["Parent_Dataset"],

            "Parent_Column":
                parent_field,

            "Child_Dataset":
                record["Child_Dataset"],

            "Child_Column":
                child_field,

            "Parent_Rows":
                len(parent_values),

            "Parent_Unique_Keys":
                len(parent_keys),

            "Child_Rows":
                child_rows,

            "Child_Null_Keys":
                child_nulls,

            "Matched_Child_Keys":
                matched,

            "Unmatched_Child_Keys":
                unmatched,

            "Cardinality_Candidate":
                cardinality,

            "Activation_Approved":
                False,

            "Status":
                "PASS",
        })


# =========================================================================
# 12. GOVERNANCE CERTIFICATION
# =========================================================================

def certify_governance(connection):

    governance = {

        row["Rule"]: row

        for row in REPORTS["governance"]
    }

    require(
        "Unique governance rules",
        EXPECTED_GOVERNANCE_RULES,
        len(governance),
        "Governance",
    )

    required_statuses = {

        "Business KPI certification":
            "PENDING",

        "Currency":
            "UNCONFIRMED",

        "Actual stock on hand":
            "UNCONFIRMED",

        "Complete inventory ledger":
            "UNCONFIRMED",

        "Inventory valuation":
            "NOT_APPROVED",

        "Inventory turnover":
            "NOT_CERTIFIED",

        "Inventory ageing":
            "NOT_CERTIFIED",

        "Actual stockout":
            "NOT_CERTIFIED",

        "Movement eligibility":
            "TECHNICAL_ONLY",

        "Customer return disposition":
            "UNCONFIRMED",

        "Relationship activation":
            "PENDING",

        "Quantity aggregation":
            "RESTRICTED",

        "Movement fact duplication":
            "PROHIBITED",

        "Aggregate fact duplication":
            "PROHIBITED",

        "Recommendation fact duplication":
            "PROHIBITED",
    }

    for rule, expected in (
        required_statuses.items()
    ):

        require(

            f"Governance status: {rule}",

            expected,

            governance[rule]["Status"],

            "Governance",
        )

    diagnostics = [

        (

            "Missing item list prices",

            43,

            """
            SELECT COUNT(*)
            FROM vw_inv_item
            WHERE ListPriceMinor IS NULL
            """,
        ),

        (

            "Movement exclusions",

            6,

            """
            SELECT COUNT(*)
            FROM vw_inv_recorded_movement
            WHERE ProposedMovementEligibleFlag = 0
            """,
        ),

        (

            "Eligible recorded movements",

            145209,

            """
            SELECT COUNT(*)
            FROM vw_inv_recorded_movement
            WHERE ProposedMovementEligibleFlag = 1
            """,
        ),

        (

            "Unmatched effective policies",

            589,

            """
            SELECT COUNT(*)
            FROM vw_inv_policy_risk
            WHERE EffectivePolicyMatchFlag = 0
            """,
        ),

        (

            "Inactive effective policy matches",

            35,

            """
            SELECT COUNT(*)
            FROM vw_inv_policy_risk AS r
            JOIN vw_inv_policy AS p
              ON p.InventoryPolicyID =
                 r.InventoryPolicyID
            WHERE r.EffectivePolicyMatchFlag = 1
              AND CAST(p.IsActive AS INTEGER) = 0
            """,
        ),

        (

            "Current forecasts without approval date",

            3,

            """
            SELECT COUNT(*)
            FROM vw_inv_demand_forecast
            WHERE CAST(IsCurrent AS INTEGER) = 1
              AND ApprovalDateRecordedFlag = 0
            """,
        ),

        (

            "Customer returns counted as inbound",

            0,

            """
            SELECT COUNT(*)
            FROM vw_inv_recorded_movement
            WHERE MovementType = 'CUSTOMER_RETURN'
              AND ProposedInboundQuantity <> 0
            """,
        ),

        (

            "Nonphysical movements marked eligible",

            0,

            """
            SELECT COUNT(*)
            FROM vw_inv_recorded_movement
            WHERE PhysicalInventoryCandidateFlag = 0
              AND ProposedMovementEligibleFlag = 1
            """,
        ),

        (

            "Negative projected shortage magnitude",

            0,

            """
            SELECT COUNT(*)
            FROM vw_inv_projected_shortage
            WHERE ProjectedShortageQuantity < 0
            """,
        ),

        (

            "Recorded converted recommendations",

            17583,

            """
            SELECT COUNT(*)
            FROM vw_inv_recommendation_conversion
            WHERE RecordedConvertedFlag = 1
            """,
        ),

        (

            "Technically linked conversions",

            17583,

            """
            SELECT COUNT(*)
            FROM vw_inv_recommendation_conversion
            WHERE TechnicallyLinkedConversionFlag = 1
            """,
        ),
    ]

    for name, expected, sql in diagnostics:

        actual = connection.execute(
            sql
        ).fetchone()[0]

        require(

            name,

            expected,

            actual,

            "Governance Diagnostics",
        )


# =========================================================================
# 13. CONSOLIDATED CERTIFICATION CONTROLS
# =========================================================================

def certify_totals():

    datasets = REPORTS["datasets"]

    columns = REPORTS["columns"]

    monetary = REPORTS["monetary"]

    grains = REPORTS["grains"]

    relationships = REPORTS["relationships"]

    enterprise = REPORTS["enterprise"]

    previous_views = [

        row

        for row in enterprise

        if row["Object_Type"] == "view"
    ]

    source_tables = [

        row

        for row in enterprise

        if row["Object_Type"] == "table"
    ]

    checks = [

        (
            "Certified datasets",
            25,
            len(datasets),
        ),

        (
            "Certified dataset rows",
            EXPECTED_ROWS,
            sum(
                row["Rows"]
                for row in datasets
            ),
        ),

        (
            "Certified dataset columns",
            EXPECTED_COLUMNS,
            sum(
                row["Columns"]
                for row in datasets
            ),
        ),

        (
            "Final cell comparisons",
            EXPECTED_CELLS,
            sum(
                row["Cells_Compared"]
                for row in datasets
            ),
        ),

        (
            "Final cell differences",
            0,
            sum(
                row["Cell_Differences"]
                for row in datasets
            ),
        ),

        (
            "Missing dataset rows",
            0,
            sum(
                row["Missing_Rows"]
                for row in datasets
            ),
        ),

        (
            "Unexpected dataset rows",
            0,
            sum(
                row["Unexpected_Rows"]
                for row in datasets
            ),
        ),

        (
            "Certified null values",
            EXPECTED_NULLS,
            sum(
                row["Null_Values"]
                for row in datasets
            ),
        ),

        (
            "Certified column records",
            EXPECTED_COLUMNS,
            len(columns),
        ),

        (
            "Certified column population",
            EXPECTED_CELLS,
            sum(
                row["Rows_Assessed"]
                for row in columns
            ),
        ),

        (
            "Certified column null values",
            EXPECTED_NULLS,
            sum(
                row["Null_Values"]
                for row in columns
            ),
        ),

        (
            "Certified monetary fields",
            EXPECTED_MONETARY_FIELDS,
            len(monetary),
        ),

        (
            "Certified monetary positions",
            EXPECTED_MONETARY_POSITIONS,
            sum(
                row["Positions_Assessed"]
                for row in monetary
            ),
        ),

        (
            "Certified monetary nulls",
            EXPECTED_MONETARY_NULLS,
            sum(
                row["Null_Values"]
                for row in monetary
            ),
        ),

        (
            "Noninteger monetary values",
            0,
            sum(
                row["Noninteger_Values"]
                for row in monetary
            ),
        ),

        (
            "Final monetary differences",
            0,
            sum(
                row["Differences"]
                for row in monetary
            ),
        ),

        (
            "Certified analytical grains",
            25,
            len(grains),
        ),

        (
            "Null analytical key rows",
            0,
            sum(
                row["Null_Key_Rows"]
                for row in grains
            ),
        ),

        (
            "Duplicate analytical key rows",
            0,
            sum(
                row["Duplicate_Excess_Rows"]
                for row in grains
            ),
        ),

        (
            "Relationship candidates certified technically",
            EXPECTED_RELATIONSHIPS,
            len(relationships),
        ),

        (
            "Unmatched relationship keys",
            0,
            sum(
                row["Unmatched_Child_Keys"]
                for row in relationships
            ),
        ),

        (
            "Relationship activation approvals",
            0,
            sum(
                row["Activation_Approved"]
                for row in relationships
            ),
        ),

        (
            "Preserved governance rules",
            EXPECTED_GOVERNANCE_RULES,
            len(REPORTS["governance"]),
        ),

        (
            "Verified manifest-listed files",
            EXPECTED_MANIFEST_FILES,
            len(REPORTS["files"]),
        ),

        (
            "Preserved source tables",
            EXPECTED_SOURCE_TABLES,
            len(source_tables),
        ),

        (
            "Preserved previous analytical views",
            EXPECTED_PREVIOUS_VIEWS,
            len(previous_views),
        ),

        (
            "Enterprise analytical views",
            EXPECTED_ENTERPRISE_VIEWS,
            len(previous_views) + len(datasets),
        ),

        (
            "Enterprise analytical rows",
            EXPECTED_ENTERPRISE_VIEW_ROWS,
            sum(
                row["Rows"]
                for row in previous_views
            )
            + sum(
                row["Rows"]
                for row in datasets
            ),
        ),

        (
            "Enterprise analytical cells",
            EXPECTED_ENTERPRISE_VIEW_CELLS,
            sum(
                row["Cells"]
                for row in previous_views
            )
            + sum(
                row["Cells_Compared"]
                for row in datasets
            ),
        ),
    ]

    for name, expected, actual in checks:

        require(

            name,

            expected,

            actual,

            "Consolidated Certification",
        )


# =========================================================================
# 14. PRESERVATION VERIFICATION
# =========================================================================

def verify_preservation(before):

    verify_sidecars()

    after = database_hashes()

    for name in DATABASES:

        expected = EXPECTED_DATABASE_HASHES[name]

        original = before.get(name)

        current = after[name]

        unchanged = (

            original == current

            and current == expected
        )

        control(

            f"{name}: final database preservation",

            True,

            unchanged,

            "Database Preservation",
        )

        REPORTS["preservation"].append({

            "Database":
                name,

            "Expected_SHA256":
                expected,

            "Before_SHA256":
                original,

            "After_SHA256":
                current,

            "Unchanged":
                unchanged,

            "Status":
                "PASS" if unchanged else "FAIL",
        })

    for path, fingerprint in (
        HISTORICAL_FILES.items()
    ):

        require(

            f"Historical evidence preserved: {path.name}",

            fingerprint,

            sha256_file(path),

            "Evidence Preservation",
        )

    for path, fingerprint in (
        EXPORT_FILES.items()
    ):

        require(

            f"Published export preserved: {path.name}",

            fingerprint,

            sha256_file(path),

            "Export Preservation",
        )

    return after


# =========================================================================
# 15. CERTIFICATE GENERATION
# =========================================================================

def create_certificate():

    certificate = {

        "Certificate_ID":
            f"EBHI-INV-{RUN_ID}",

        "Project":
            "Enterprise Business Health Intelligence",

        "Department":
            "Inventory and Warehouse Management",

        "Certification_Type":
            "Final Technical Certification",

        "Certification_Status":
            "TECHNICALLY_CERTIFIED",

        "Run_ID":
            RUN_ID,

        "Script":
            SCRIPT,

        "Script_Version":
            VERSION,

        "Certified_At_Local_Time":
            datetime.now().astimezone().isoformat(),

        "Production_Database_SHA256":
            EXPECTED_DATABASE_HASHES["Production"],

        "Certified_Export_Run_ID":
            PREVIOUS_RUN_ID,

        "Certified_Export_Directory":
            str(EXPORT_DIR),

        "Export_Summary_SHA256":
            PREVIOUS_SUMMARY_SHA256,

        "Export_Manifest_SHA256":
            EXPORT_MANIFEST_SHA256,

        "Numerical_Certification_Summary_SHA256":
            NUMERICAL_SUMMARY_SHA256,

        "Inventory_Analytical_Views":
            25,

        "Inventory_Analytical_Rows":
            689847,

        "Inventory_Analytical_Columns":
            348,

        "Inventory_Analytical_Cells":
            10489746,

        "Monetary_Fields_Certified":
            10,

        "Monetary_Positions_Reconciled":
            313034,

        "Monetary_Nulls_Preserved":
            43,

        "Total_Null_Values_Preserved":
            57624,

        "Analytical_Grains_Certified":
            25,

        "Technically_Matched_Relationship_Candidates":
            48,

        "Relationship_Activation_Approvals":
            0,

        "Previous_Departmental_Views_Preserved":
            72,

        "Enterprise_Analytical_Views":
            97,

        "Enterprise_Analytical_Rows":
            2584025,

        "Enterprise_Analytical_Cells":
            51672279,

        "Technical_Certification_Scope": [

            "Historical evidence continuity",

            "Database integrity and preservation",

            "Source and audit table preservation",

            "Previous departmental analytical continuity",

            "Complete exported dataset reconciliation",

            "Analytical grain validation",

            "Monetary minor-unit precision",

            "Null-value preservation",

            "Data dictionary completeness",

            "Technical relationship matching",

            "Aggregation certification continuity",

            "Export manifest integrity",

            "Governance restriction preservation",
        ],

        "Full_Monetary_Precision_Certified":
            True,

        "Final_Aggregation_Certification_Completed":
            True,

        "Final_Inventory_Technical_Certification_Completed":
            True,

        "Ready_For_Enterprise_Integration":
            True,

        "Ready_For_Semantic_Model_Development":
            True,

        "Ready_For_Business_KPI_Certification":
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

        "Actual_Stockout_Certified":
            False,

        "Business_KPIs_Certified":
            0,

        "Business_Approval_Completed":
            False,

        "Known_Governance_Limitations": {

            "Missing_Item_List_Prices":
                43,

            "Excluded_Nonphysical_Movements":
                6,

            "Unmatched_Effective_Policies":
                589,

            "Inactive_Effective_Policy_Matches":
                35,

            "Current_Forecasts_Without_Approval_Date":
                3,

            "Customer_Return_Disposition":
                "Unconfirmed",

            "Quantity_Aggregation":
                "Same item and compatible UOM only",

            "Recorded_Net_Flow":
                "Not actual stock on hand",

            "Projected_Availability":
                "Not observed inventory balance",

            "Recorded_Standard_Cost":
                "Not approved inventory valuation",
        },

        "Certification_Statement": (

            "The inventory analytical layer and associated "
            "exports satisfy the defined technical certification "
            "controls for this project and database snapshot. "
            "This certificate does not establish business KPI "
            "approval, financial statement assurance, actual "
            "inventory valuation, or external audit certification."
        ),
    }

    write_json(

        RUN_ARCHIVE

        / REPORT_NAMES["certificate"],

        certificate,
    )

    return certificate


# =========================================================================
# 16. REPORT AND SUMMARY GENERATION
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

    certificate_path = (

        RUN_ARCHIVE

        / REPORT_NAMES["certificate"]
    )

    if certificate_path.is_file():

        hashes[
            certificate_path.name
        ] = sha256_file(
            certificate_path
        )

    return hashes


def create_summary(
    started,
    before,
    after,
    passed,
    execution_error,
):

    datasets = REPORTS["datasets"]

    monetary = REPORTS["monetary"]

    previous_views = [

        row

        for row in REPORTS["enterprise"]

        if row["Object_Type"] == "view"
    ]

    source_tables = [

        row

        for row in REPORTS["enterprise"]

        if row["Object_Type"] == "table"
    ]

    hashes = write_reports()

    summary = {

        "Run_ID":
            RUN_ID,

        "Script":
            SCRIPT,

        "Script_Version":
            VERSION,

        "Previous_Export_Run_ID":
            PREVIOUS_RUN_ID,

        "Previous_Export_Summary_SHA256":
            PREVIOUS_SUMMARY_SHA256,

        "Previous_Numerical_Run_ID":
            NUMERICAL_RUN_ID,

        "Previous_Numerical_Summary_SHA256":
            NUMERICAL_SUMMARY_SHA256,

        "Export_Manifest_SHA256":
            EXPORT_MANIFEST_SHA256,

        "Historical_Evidence_Files_Verified":
            len(HISTORICAL_FILES),

        "Historical_Stages_Verified":
            sorted({

                row["Stage"]

                for row in REPORTS["evidence"]

                if row["Status"] == "PASS"
            }),

        "Controls_Assessed":
            len(CONTROLS),

        "Controls_Passed":
            sum(
                row["Status"] == "PASS"
                for row in CONTROLS
            ),

        "Controls_Failed":
            len(failed_controls()),

        "Manifest_Files_Verified":
            len(REPORTS["files"]),

        "Export_Files_Including_Manifest":
            len(EXPORT_FILES),

        "Datasets_Certified":
            len(datasets),

        "Analytical_Rows_Certified":
            sum(
                row["Rows"]
                for row in datasets
            ),

        "Analytical_Columns_Certified":
            len(REPORTS["columns"]),

        "Analytical_Cells_Compared":
            sum(
                row["Cells_Compared"]
                for row in datasets
            ),

        "Analytical_Cell_Differences":
            sum(
                row["Cell_Differences"]
                for row in datasets
            ),

        "Missing_Exported_Rows":
            sum(
                row["Missing_Rows"]
                for row in datasets
            ),

        "Unexpected_Exported_Rows":
            sum(
                row["Unexpected_Rows"]
                for row in datasets
            ),

        "Null_Values_Preserved":
            sum(
                row["Null_Values"]
                for row in datasets
            ),

        "Monetary_Fields_Certified":
            len(monetary),

        "Monetary_Positions_Reconciled":
            sum(
                row["Positions_Assessed"]
                for row in monetary
            ),

        "Monetary_Nulls_Preserved":
            sum(
                row["Null_Values"]
                for row in monetary
            ),

        "Monetary_Differences":
            sum(
                row["Differences"]
                for row in monetary
            ),

        "Noninteger_Monetary_Values":
            sum(
                row["Noninteger_Values"]
                for row in monetary
            ),

        "Analytical_Grains_Certified":
            len(REPORTS["grains"]),

        "Null_Analytical_Key_Rows":
            sum(
                row["Null_Key_Rows"]
                for row in REPORTS["grains"]
            ),

        "Duplicate_Analytical_Key_Rows":
            sum(
                row["Duplicate_Excess_Rows"]
                for row in REPORTS["grains"]
            ),

        "Relationship_Candidates_Assessed":
            len(REPORTS["relationships"]),

        "Relationship_Candidates_Approved":
            0,

        "Governance_Rules_Preserved":
            len(REPORTS["governance"]),

        "Source_And_Audit_Tables_Preserved":
            len(source_tables),

        "Source_And_Audit_Rows_Preserved":
            sum(
                row["Rows"]
                for row in source_tables
            ),

        "Previous_Departmental_Views_Preserved":
            len(previous_views),

        "Previous_Departmental_Rows_Preserved":
            sum(
                row["Rows"]
                for row in previous_views
            ),

        "Previous_Departmental_Cells_Preserved":
            sum(
                row["Cells"]
                for row in previous_views
            ),

        "Enterprise_Analytical_Views":
            len(previous_views)
            + len(datasets),

        "Enterprise_Analytical_Rows":
            sum(
                row["Rows"]
                for row in previous_views
            )
            + sum(
                row["Rows"]
                for row in datasets
            ),

        "Enterprise_Analytical_Cells":
            sum(
                row["Cells"]
                for row in previous_views
            )
            + sum(
                row["Cells_Compared"]
                for row in datasets
            ),

        "Database_SHA256_Before":
            before,

        "Database_SHA256_After":
            after,

        "All_Databases_Unchanged":

            len(before) == 6

            and before == after

            and after == EXPECTED_DATABASE_HASHES,

        "Full_Monetary_Precision_Certified":
            passed,

        "Final_Aggregation_Certification_Completed":
            passed,

        "Final_Inventory_Technical_Certification_Completed":
            passed,

        "Ready_For_Enterprise_Integration":
            passed,

        "Ready_For_Semantic_Model_Development":
            passed,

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

        "Actual_Stockout_Certified":
            False,

        "Business_KPIs_Certified":
            0,

        "Business_Approval_Completed":
            False,

        "Source_Data_Modifications":
            0,

        "SQL_Definitions_Modified":
            False,

        "Production_Database_Modified":
            False,

        "Execution_Error":
            execution_error,

        "Execution_Time_Seconds":
            round(
                time.perf_counter() - started,
                2,
            ),

        "Certified_Export_Directory":
            str(EXPORT_DIR),

        "Certification_Directory":
            str(CERTIFICATION_DIR)
            if passed else None,

        "Run_Archive":
            str(RUN_ARCHIVE),

        "Certificate_SHA256":
            hashes.get(
                REPORT_NAMES["certificate"]
            ),

        "Report_SHA256":
            hashes,
    }

    write_json(

        RUN_ARCHIVE

        / REPORT_NAMES["summary"],

        summary,
    )

    return summary


def create_certification_manifest():

    entries = []

    for name, filename in (
        REPORT_NAMES.items()
    ):

        if name == "manifest":

            continue

        path = RUN_ARCHIVE / filename

        if not path.is_file():

            raise FileNotFoundError(path)

        entries.append({

            "File":
                filename,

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

        "File_Count":
            len(entries),

        "Files":
            entries,
    }

    write_json(

        RUN_ARCHIVE

        / REPORT_NAMES["manifest"],

        manifest,
    )

    return manifest


# =========================================================================
# 17. CONTROLLED CERTIFICATION PUBLICATION
# =========================================================================

def atomic_copy(source, destination):

    source = Path(source)

    destination = Path(destination)

    destination.parent.mkdir(

        parents=True,

        exist_ok=True,
    )

    if destination.exists():

        raise FileExistsError(
            destination
        )

    temporary = destination.with_name(

        destination.name

        + f".{RUN_ID}.tmp"
    )

    try:

        shutil.copy2(

            source,

            temporary,
        )

        if sha256_file(source) != sha256_file(
            temporary
        ):

            raise RuntimeError(
                f"Copy verification failed: {destination}"
            )

        os.replace(

            temporary,

            destination,
        )

    finally:

        if temporary.exists():

            temporary.unlink()


def publish_certification(manifest):

    published_validation = []

    created_certification_dir = False

    pointer_temporary = LATEST_POINTER.with_name(

        LATEST_POINTER.name

        + f".{RUN_ID}.tmp"
    )

    pointer_backup = None

    try:

        CERTIFICATION_DIR.mkdir(

            parents=True,

            exist_ok=False,
        )

        created_certification_dir = True

        for filename in REPORT_NAMES.values():

            source = RUN_ARCHIVE / filename

            destination = (

                CERTIFICATION_DIR

                / filename
            )

            atomic_copy(

                source,

                destination,
            )

            validation_destination = (

                VALIDATION_DIR

                / f"{RUN_ID}_{filename}"
            )

            atomic_copy(

                source,

                validation_destination,
            )

            published_validation.append(
                validation_destination
            )

        for record in manifest["Files"]:

            path = (

                CERTIFICATION_DIR

                / record["File"]
            )

            if (

                path.stat().st_size
                != record["Size_Bytes"]

                or sha256_file(path)
                != record["SHA256"]
            ):

                raise RuntimeError(
                    f"Certification publication mismatch: {path}"
                )

        manifest_path = (

            CERTIFICATION_DIR

            / REPORT_NAMES["manifest"]
        )

        if sha256_file(manifest_path) != sha256_file(

            RUN_ARCHIVE

            / REPORT_NAMES["manifest"]
        ):

            raise RuntimeError(
                "Published certification manifest mismatch."
            )

        # Preserve an existing pointer before replacement.

        if LATEST_POINTER.exists():

            pointer_backup = (

                RUN_ARCHIVE

                / "Previous_Latest_Certified_Run.json"
            )

            shutil.copy2(

                LATEST_POINTER,

                pointer_backup,
            )

            if sha256_file(pointer_backup) != sha256_file(
                LATEST_POINTER
            ):

                raise RuntimeError(
                    "Previous certification pointer backup mismatch."
                )

        # Final database and export checks before
        # publishing the latest-certified-run pointer.

        if database_hashes() != EXPECTED_DATABASE_HASHES:

            raise RuntimeError(
                "Database changed before certification publication."
            )

        for path, expected in EXPORT_FILES.items():

            if sha256_file(path) != expected:

                raise RuntimeError(
                    f"Export changed before publication: {path}"
                )

        pointer = {

            "Department":
                "Inventory and Warehouse Management",

            "Certification_Status":
                "TECHNICALLY_CERTIFIED",

            "Certification_Run_ID":
                RUN_ID,

            "Export_Run_ID":
                PREVIOUS_RUN_ID,

            "Export_Directory":
                str(EXPORT_DIR),

            "Certification_Directory":
                str(CERTIFICATION_DIR),

            "Certificate_File":
                str(

                    CERTIFICATION_DIR

                    / REPORT_NAMES["certificate"]
                ),

            "Certificate_SHA256":
                sha256_file(

                    CERTIFICATION_DIR

                    / REPORT_NAMES["certificate"]
                ),

            "Certification_Summary_File":
                str(

                    CERTIFICATION_DIR

                    / REPORT_NAMES["summary"]
                ),

            "Certification_Summary_SHA256":
                sha256_file(

                    CERTIFICATION_DIR

                    / REPORT_NAMES["summary"]
                ),

            "Certification_Manifest_File":
                str(manifest_path),

            "Certification_Manifest_SHA256":
                sha256_file(manifest_path),

            "Export_Manifest_SHA256":
                EXPORT_MANIFEST_SHA256,

            "Production_Database_SHA256":
                EXPECTED_DATABASE_HASHES["Production"],

            "Business_KPIs_Certified":
                0,

            "Business_Approval_Completed":
                False,

            "Ready_For_Enterprise_Integration":
                True,
        }

        write_json(

            pointer_temporary,

            pointer,
        )

        if read_json(pointer_temporary) != pointer:

            raise RuntimeError(
                "Certification pointer serialization failed."
            )

        # This is the final publication operation.

        os.replace(

            pointer_temporary,

            LATEST_POINTER,
        )

        return pointer

    except BaseException:

        for path in published_validation:

            if path.exists():

                path.unlink()

        if created_certification_dir:

            shutil.rmtree(
                CERTIFICATION_DIR
            )

        raise

    finally:

        if pointer_temporary.exists():

            pointer_temporary.unlink()


# =========================================================================
# 18. MAIN EXECUTION
# =========================================================================

def main():

    started = time.perf_counter()

    before = {}

    after = {}

    production = None

    baseline = None

    execution_error = None

    validation_completed = False

    certification_published = False

    RUN_ARCHIVE.mkdir(

        parents=True,

        exist_ok=False,
    )

    print("=" * 75)

    print(
        "INVENTORY FINAL TECHNICAL CERTIFICATION"
    )

    print("=" * 75)

    print("Script:", SCRIPT)

    print("Version:", VERSION)

    print("Run ID:", RUN_ID)

    print("Export run:", PREVIOUS_RUN_ID)

    try:

        print(
            "\n[1/12] Verifying six database fingerprints"
        )

        before.update(
            database_hashes()
        )

        require(
            "Initial database fingerprints",
            EXPECTED_DATABASE_HASHES,
            before,
            "Database Preservation",
        )

        verify_sidecars()

        print(
            "\n[2/12] Verifying Script 39 export evidence"
        )

        verify_export_history()

        print(
            "\n[3/12] Verifying numerical and historical evidence"
        )

        verify_numerical_history()

        verify_earlier_inventory_history()

        print(
            "\n[4/12] Verifying published export manifest"
        )

        verify_export_manifest()

        print(
            "\n[5/12] Verifying metadata and governance documentation"
        )

        load_metadata()

        print(
            "\n[6/12] Opening read-only databases"
        )

        production = open_readonly(

            DATABASES["Production"]
        )

        baseline = open_readonly(

            DATABASES["Manufacturing Development"]
        )

        verify_database_structure(
            production
        )

        print(
            "\n[7/12] Certifying previous departmental continuity"
        )

        verify_enterprise_continuity(

            production,

            baseline,
        )

        print(
            "\n[8/12] Independently certifying 25 exported datasets"
        )

        for view in VIEW_SPECS:

            certify_dataset(

                production,

                view,
            )

        print(
            "\n[9/12] Reassessing 48 relationship candidates"
        )

        certify_relationships(
            production
        )

        print(
            "\n[10/12] Certifying governance and consolidated totals"
        )

        certify_governance(
            production
        )

        certify_totals()

        validation_completed = True

    except BaseException as error:

        execution_error = (

            f"{type(error).__name__}: {error}"
        )

        control(
            "Certification execution completed",
            True,
            False,
            "Execution",
        )

        traceback.print_exc()

    finally:

        if production is not None:

            production.close()

        if baseline is not None:

            baseline.close()

    print(
        "\n[11/12] Verifying final database and evidence preservation"
    )

    try:

        after = verify_preservation(
            before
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
            "Preservation",
        )

        traceback.print_exc()

    require_preservation = (

        len(before) == 6

        and before == after

        and after == EXPECTED_DATABASE_HASHES
    )

    control(
        "All six databases unchanged",
        True,
        require_preservation,
        "Final Certification",
    )

    control(
        "Complete certification validation",
        True,
        validation_completed,
        "Final Certification",
    )

    passed = (

        validation_completed

        and require_preservation

        and execution_error is None

        and not failed_controls()
    )

    print(
        "\n[12/12] Generating final technical certification"
    )

    if passed:

        try:

            create_certificate()

            summary = create_summary(

                started,

                before,

                after,

                True,

                None,
            )

            manifest = (
                create_certification_manifest()
            )

            publish_certification(
                manifest
            )

            certification_published = True

        except BaseException as error:

            execution_error = (

                f"Certification publication failed: {error}"
            )

            control(
                "Certification publication",
                True,
                False,
                "Publication",
            )

            passed = False

            certificate_path = (

                RUN_ARCHIVE

                / REPORT_NAMES["certificate"]
            )

            if certificate_path.exists():

                certificate_path.rename(

                    RUN_ARCHIVE

                    / "UNPUBLISHED_technical_certificate.json"
                )

            manifest_path = (

                RUN_ARCHIVE

                / REPORT_NAMES["manifest"]
            )

            if manifest_path.exists():

                manifest_path.rename(

                    RUN_ARCHIVE

                    / "UNPUBLISHED_certification_manifest.json"
                )

            traceback.print_exc()

    if not passed:

        summary = create_summary(

            started,

            before,

            after,

            False,

            execution_error,
        )

    print("\n" + "=" * 75)

    print(
        "INVENTORY FINAL TECHNICAL CERTIFICATION COMPLETION"
    )

    print("=" * 75)

    display_fields = [

        (
            "Run ID",
            "Run_ID",
        ),

        (
            "Historical evidence files verified",
            "Historical_Evidence_Files_Verified",
        ),

        (
            "Controls assessed",
            "Controls_Assessed",
        ),

        (
            "Controls passed",
            "Controls_Passed",
        ),

        (
            "Controls failed",
            "Controls_Failed",
        ),

        (
            "Manifest files verified",
            "Manifest_Files_Verified",
        ),

        (
            "Datasets certified",
            "Datasets_Certified",
        ),

        (
            "Analytical rows certified",
            "Analytical_Rows_Certified",
        ),

        (
            "Analytical columns certified",
            "Analytical_Columns_Certified",
        ),

        (
            "Analytical cells compared",
            "Analytical_Cells_Compared",
        ),

        (
            "Analytical cell differences",
            "Analytical_Cell_Differences",
        ),

        (
            "Null values preserved",
            "Null_Values_Preserved",
        ),

        (
            "Monetary fields certified",
            "Monetary_Fields_Certified",
        ),

        (
            "Monetary positions reconciled",
            "Monetary_Positions_Reconciled",
        ),

        (
            "Monetary nulls preserved",
            "Monetary_Nulls_Preserved",
        ),

        (
            "Monetary differences",
            "Monetary_Differences",
        ),

        (
            "Analytical grains certified",
            "Analytical_Grains_Certified",
        ),

        (
            "Relationship candidates assessed",
            "Relationship_Candidates_Assessed",
        ),

        (
            "Relationship candidates approved",
            "Relationship_Candidates_Approved",
        ),

        (
            "Governance rules preserved",
            "Governance_Rules_Preserved",
        ),

        (
            "Source and audit tables preserved",
            "Source_And_Audit_Tables_Preserved",
        ),

        (
            "Previous departmental views preserved",
            "Previous_Departmental_Views_Preserved",
        ),

        (
            "Enterprise analytical views",
            "Enterprise_Analytical_Views",
        ),

        (
            "Enterprise analytical rows",
            "Enterprise_Analytical_Rows",
        ),

        (
            "Enterprise analytical cells",
            "Enterprise_Analytical_Cells",
        ),

        (
            "All databases unchanged",
            "All_Databases_Unchanged",
        ),

        (
            "Final inventory technical certification",
            "Final_Inventory_Technical_Certification_Completed",
        ),

        (
            "Ready for enterprise integration",
            "Ready_For_Enterprise_Integration",
        ),

        (
            "Business KPIs certified",
            "Business_KPIs_Certified",
        ),

        (
            "Execution time",
            "Execution_Time_Seconds",
        ),

        (
            "Execution error",
            "Execution_Error",
        ),

        (
            "Certification directory",
            "Certification_Directory",
        ),

        (
            "Archive",
            "Run_Archive",
        ),
    ]

    for label, field in display_fields:

        value = summary[field]

        if type(value) is int:

            value = f"{value:,}"

        print(
            f"{label}: {value}"
        )

    print(

        "Certification published:",

        certification_published,
    )

    print(

        "Latest certified pointer:",

        str(LATEST_POINTER)

        if certification_published

        else "Not published",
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

        if passed and certification_published

        else 1
    )


# =========================================================================
# 19. SCRIPT ENTRY POINT
# =========================================================================

if __name__ == "__main__":

    sys.exit(main())
