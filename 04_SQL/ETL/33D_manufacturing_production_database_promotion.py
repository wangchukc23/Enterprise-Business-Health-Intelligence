"""
Enterprise Business Health Intelligence
Script 33D - Manufacturing Production Database Promotion
Version 1.0

Promotes the certified manufacturing development database
into production using controlled validation, verified
backups, atomic replacement and rollback protection.

Standard library only.
"""

import csv
import hashlib
import json
import os
import shutil
import sqlite3
import struct
import traceback

from collections import Counter
from contextlib import closing
from datetime import datetime
from pathlib import Path
from time import perf_counter


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project"
    r"\Enterprise_Business_Health_Intelligence"
)

SQL = ROOT / "04_SQL"
DATABASE_DIR = SQL / "Database"
DEVELOPMENT = DATABASE_DIR / "Development"
VALIDATION = SQL / "Validation"
BACKUPS = DATABASE_DIR / "Backups"

SCRIPT_VERSION = "1.1"

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

PREVIOUS_RUN = "20261211_203100_915076"
INDEPENDENT_RUN = "20261211_201644_923161"
IMPLEMENTATION_RUN = "20261211_194251_221434"

ARCHIVE = (
    BACKUPS
    / "Manufacturing_Production_Promotion_Runs"
    / RUN_ID
)

ARCHIVE.mkdir(parents=True, exist_ok=False)

PRODUCTION = (
    DATABASE_DIR
    / "enterprise_business_health.db"
)

MANUFACTURING = (
    DEVELOPMENT
    / "enterprise_business_health_manufacturing_dev.db"
)

DATABASES = {
    "Production": PRODUCTION,

    "Finance Development":
        DEVELOPMENT
        / "enterprise_business_health_dev.db",

    "Sales Development":
        DEVELOPMENT
        / "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DEVELOPMENT
        / "enterprise_business_health_procurement_dev.db",

    "Manufacturing Development":
        MANUFACTURING
}

PREVIOUS_ARCHIVE = (
    BACKUPS
    / "Manufacturing_Independent_Completion_Runs"
    / PREVIOUS_RUN
)

PREVIOUS_CERTIFICATE = (
    PREVIOUS_ARCHIVE
    / "607_manufacturing_completion_certificate.json"
)

INDEPENDENT_ARCHIVE = (
    BACKUPS
    / "Manufacturing_Independent_Validation_Runs"
    / INDEPENDENT_RUN
)

INDEPENDENT_CERTIFICATE = (
    INDEPENDENT_ARCHIVE
    / "598_manufacturing_independent_certificate.json"
)

IMPLEMENTATION_CERTIFICATE = (
    VALIDATION
    / "580_manufacturing_implementation_certificate.json"
)

ORIGINAL_BACKUP = (
    ARCHIVE
    / "enterprise_business_health_before_manufacturing.db"
)

CANDIDATE = (
    ARCHIVE
    / "manufacturing_production_candidate.db"
)

PROMOTION_TEMP = (
    DATABASE_DIR
    / f".manufacturing_promotion_{RUN_ID}.db"
)

ROLLBACK_TEMP = (
    DATABASE_DIR
    / f".manufacturing_rollback_{RUN_ID}.db"
)

EXPECTED_PRODUCTION_HASH = (
    "E2D785C29B4205FBAD7D4F8521F68DFDA"
    "F3723031C245AD96A0D5181FB350B11"
)

EXPECTED_MANUFACTURING_HASH = (
    "DAEE3DECD67A864EF13D3F6343680FD1EF"
    "9B25E8B1C42D21FA3A47D2FB55E2A2"
)

START = perf_counter()

CONTROLS = []
EXCEPTIONS = []
PREREQUISITES = []
TABLE_RESULTS = []
SCHEMA_RESULTS = []
VIEW_RESULTS = []
KEY_RESULTS = []
DATABASE_RESULTS = []
EVIDENCE_RESULTS = []

HASHES_BEFORE = {}
HASHES_AFTER = {}
EVIDENCE_HASHES = {}

STATE = {
    "Backup_Created": False,
    "Backup_Verified": False,
    "Candidate_Created": False,
    "Candidate_Validated": False,
    "Replacement_Performed": False,
    "Production_Promoted": False,
    "Post_Promotion_Validation_Passed": False,
    "Rollback_Required": False,
    "Rollback_Completed": False,
    "Evidence_Publication_Completed": False
}

METRICS = {
    "Source_Tables": 0,
    "Business_Tables": 0,
    "Audit_Tables": 0,
    "Business_Source_Rows": 0,
    "Business_Source_Columns": 0,
    "Business_Source_Cells": 0,
    "Audit_Records": 0,
    "Existing_Views_Preserved": 0,
    "Existing_View_Rows": 0,
    "Existing_View_Cells": 0,
    "Manufacturing_Views_Validated": 0,
    "Manufacturing_View_Rows": 0,
    "Manufacturing_View_Columns": 0,
    "Manufacturing_View_Cells": 0,
    "Manufacturing_Keys_Validated": 0,
    "Enterprise_Views": 0,
    "Enterprise_View_Rows": 0
}


# ============================================================
# 2. MANUFACTURING VIEW REGISTER
# ============================================================

VIEW_REGISTER = {
    "vw_mfg_work_center": (
        5, ["WorkCenterID"]
    ),

    "vw_mfg_bom_header": (
        83, ["BOMID"]
    ),

    "vw_mfg_bom_component": (
        300, ["BOMLineID"]
    ),

    "vw_mfg_routing": (
        83, ["RoutingID"]
    ),

    "vw_mfg_routing_operation": (
        310, ["RoutingOperationID"]
    ),

    "vw_mfg_work_order": (
        13668, ["WorkOrderID"]
    ),

    "vw_mfg_completion_header": (
        17352, ["ProductionCompletionID"]
    ),

    "vw_mfg_completion_line": (
        17352, ["ProductionCompletionLineID"]
    ),

    "vw_mfg_production_attainment": (
        13668, ["WorkOrderID"]
    ),

    "vw_mfg_schedule_performance": (
        13668, ["WorkOrderID"]
    ),

    "vw_mfg_labor_entry": (
        68859, ["LaborTimeEntryID"]
    ),

    "vw_mfg_labor_order": (
        13023, ["WorkOrderID"]
    ),

    "vw_mfg_operation": (
        50969, ["WorkOrderOperationID"]
    ),

    "vw_mfg_operation_schedule": (
        52004, ["WorkOrderOperationScheduleID"]
    ),

    "vw_mfg_daily_capacity": (
        5900, ["WorkCenterID", "CalendarDate"]
    ),

    "vw_mfg_material_issue_header": (
        19240, ["MaterialIssueID"]
    ),

    "vw_mfg_material_issue_line": (
        70126, ["MaterialIssueLineID"]
    ),

    "vw_mfg_material_component": (
        47854,
        ["WorkOrderID", "ItemID", "BOMLineID"]
    ),

    "vw_mfg_work_order_close": (
        12998, ["WorkOrderCloseID"]
    ),

    "vw_mfg_standard_cost": (
        13668, ["WorkOrderID"]
    ),

    "vw_mfg_cost_variance": (
        12998, ["WorkOrderCloseID"]
    ),

    "vw_mfg_item_performance": (
        83, ["ItemID"]
    ),

    "vw_mfg_monthly_performance": (
        36, ["CalendarYear", "CalendarMonth"]
    ),

    "vw_mfg_work_center_performance": (
        5, ["WorkCenterID"]
    )
}

AUDIT_TABLES = {
    "audit_project_metadata",
    "audit_data_loading",
    "audit_database_validation"
}


# ============================================================
# 3. GENERAL UTILITIES
# ============================================================

def log(message):
    print(message, flush=True)


def quote(identifier):
    return '"' + identifier.replace('"', '""') + '"'


def sha256(path):

    digest = hashlib.sha256()

    with Path(path).open("rb") as handle:

        for block in iter(
            lambda: handle.read(8 * 1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def read_json(path):

    return json.loads(
        Path(path).read_text(
            encoding="utf-8-sig"
        )
    )


def control(name, expected, actual, passed=None):

    if passed is None:
        passed = expected == actual

    CONTROLS.append({
        "Run_ID": RUN_ID,
        "Control": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL"
    })

    if not passed:

        EXCEPTIONS.append({
            "Run_ID": RUN_ID,
            "Severity": "CRITICAL",
            "Control": name,
            "Expected": expected,
            "Actual": actual
        })

    return passed


def require(name, expected, actual):

    if not control(name, expected, actual):

        raise RuntimeError(
            f"{name}: expected {expected}; "
            f"actual {actual}"
        )


def prerequisite(name, expected, actual):

    passed = control(
        name,
        expected,
        actual
    )

    PREREQUISITES.append({
        "Run_ID": RUN_ID,
        "Requirement": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL"
    })

    if not passed:
        raise RuntimeError(name)


def open_read_only(path):

    connection = sqlite3.connect(
        Path(path).as_uri() + "?mode=ro",
        uri=True,
        timeout=30
    )

    connection.execute(
        "PRAGMA query_only = ON"
    )

    return connection


def write_csv(filename, records):

    path = ARCHIVE / filename

    if not records:

        path.write_text(
            "Run_ID,Status\n"
            + RUN_ID
            + ",NO_RECORDS\n",
            encoding="utf-8"
        )

        return path

    fields = list(dict.fromkeys(
        key
        for record in records
        for key in record
    ))

    with path.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(records)

    return path


def verified_copy(source, destination):

    source = Path(source)
    destination = Path(destination)

    if destination.exists():
        raise FileExistsError(destination)

    original_hash = sha256(source)

    shutil.copy2(
        source,
        destination
    )

    with destination.open("r+b") as handle:

        handle.flush()
        os.fsync(handle.fileno())

    copied_hash = sha256(destination)

    require(
        "Verified copy: " + destination.name,
        original_hash,
        copied_hash
    )

    require(
        "Copy source preserved: " + source.name,
        original_hash,
        sha256(source)
    )

    return copied_hash


def check_sidecars(path):

    sidecars = [
        str(path) + "-wal",
        str(path) + "-shm",
        str(path) + "-journal"
    ]

    existing = [
        filename
        for filename in sidecars
        if Path(filename).exists()
    ]

    require(
        "No active SQLite sidecars: " + path.name,
        [],
        existing
    )


# ============================================================
# 4. CERTIFICATE AND EVIDENCE VERIFICATION
# ============================================================

def resolve_evidence(filename, base):

    path = Path(filename)

    candidates = [
        path,
        base / path,
        ROOT / path,
        VALIDATION / path
    ]

    for candidate in candidates:

        if candidate.is_file():
            return candidate.resolve()

    raise FileNotFoundError(
        f"Certified evidence unavailable: {filename}"
    )


def verify_manifest(manifest, base):

    require(
        "Evidence manifest populated: " + str(base),
        True,
        isinstance(manifest, dict)
        and bool(manifest)
    )

    for filename, expected_hash in manifest.items():

        path = resolve_evidence(
            filename,
            base
        )

        expected_hash = str(expected_hash).upper()
        actual_hash = sha256(path)

        require(
            "Certified evidence hash: " + str(path),
            expected_hash,
            actual_hash
        )

        EVIDENCE_HASHES[str(path)] = actual_hash

        EVIDENCE_RESULTS.append({
            "Run_ID": RUN_ID,
            "File": str(path),
            "Expected_SHA256": expected_hash,
            "Actual_SHA256": actual_hash,
            "Status": "PASS"
        })


def validate_prerequisites():

    log("\n[1/11] Verifying promotion prerequisites")

    for name, path in DATABASES.items():

        prerequisite(
            name + " database exists",
            True,
            path.is_file()
        )

        check_sidecars(path)

        HASHES_BEFORE[name] = sha256(path)

    prerequisite(
        "Original production SHA256",
        EXPECTED_PRODUCTION_HASH,
        HASHES_BEFORE["Production"]
    )

    prerequisite(
        "Certified manufacturing SHA256",
        EXPECTED_MANUFACTURING_HASH,
        HASHES_BEFORE["Manufacturing Development"]
    )

    previous = read_json(
        PREVIOUS_CERTIFICATE
    )

    independent = read_json(
        INDEPENDENT_CERTIFICATE
    )

    implementation = read_json(
        IMPLEMENTATION_CERTIFICATE
    )

    prerequisite(
        "Completion certificate run",
        PREVIOUS_RUN,
        previous["Run_ID"]
    )

    prerequisite(
        "Independent validation run",
        INDEPENDENT_RUN,
        independent["Run_ID"]
    )

    prerequisite(
        "Implementation run",
        IMPLEMENTATION_RUN,
        implementation["Run_ID"]
    )

    prerequisite(
        "Independent validation continuity",
        INDEPENDENT_RUN,
        previous[
            "Previous_Independent_Validation_Run_ID"
        ]
    )

    prerequisite(
        "Implementation continuity",
        IMPLEMENTATION_RUN,
        previous["Previous_Implementation_Run_ID"]
    )

    expected_flags = {
        "Technical_Validation_Passed": True,
        "Full_Independent_Column_Coverage": True,
        "All_Operational_Databases_Unchanged": True,
        "Evidence_Publication_Completed": True,
        "Ready_For_Script_33D": True,
        "Ready_For_Production_Promotion": True,
        "Production_Database_Promoted": False,
        "Business_Approval_Completed": False,
        "Currency_Confirmed": False,
        "Financial_Integration_Approved": False
    }

    for field, expected in expected_flags.items():

        prerequisite(
            "Completion certificate: " + field,
            expected,
            previous[field]
        )

    expected_metrics = {
        "Previous_Controls_Passed": 520,
        "Previous_Benchmarks_Passed": 38,
        "Previous_Validated_Columns": 221,
        "Supplementary_Validated_Columns": 52,
        "Combined_Validated_Columns": 273,
        "Supplementary_Cell_Comparisons": 1906453,
        "Validation_Controls_Assessed": 1691,
        "Validation_Controls_Passed": 1691,
        "Validation_Controls_Failed": 0,
        "Manufacturing_Views": 24,
        "Manufacturing_View_Rows": 444252,
        "Manufacturing_View_Columns": 273,
        "Monetary_Fields_Assessed": 14,
        "Monetary_Values_Assessed": 376946,
        "Monetary_Differences": 0,
        "Aggregation_Controls": 16,
        "Dependencies_Assessed": 40,
        "Historical_Evidence_Files_Verified": 312,
        "Source_Data_Modifications": 0,
        "New_Foreign_Keys_Created": 0,
        "Manufacturing_KPIs_Certified": 0
    }

    for field, expected in expected_metrics.items():

        prerequisite(
            "Completion metric: " + field,
            expected,
            previous[field]
        )

    prerequisite(
        "Previous principal validation passed",
        True,
        independent["Principal_Validation_Passed"]
    )

    prerequisite(
        "Previous independent controls passed",
        520,
        independent["Validation_Controls_Passed"]
    )

    prerequisite(
        "Implementation validation passed",
        True,
        implementation["Technical_Validation_Passed"]
    )

    prerequisite(
        "Implementation development published",
        True,
        implementation["Development_Database_Published"]
    )

    prerequisite(
        "Current database hash continuity",
        previous["Database_SHA256_After"],
        HASHES_BEFORE
    )

    prerequisite(
        "Certified manufacturing database continuity",
        previous[
            "Manufacturing_Development_Database_SHA256"
        ],
        HASHES_BEFORE["Manufacturing Development"]
    )

    verify_manifest(
        previous["Validation_Report_SHA256"],
        PREVIOUS_ARCHIVE
    )

    verify_manifest(
        previous["Input_Evidence_SHA256"],
        ROOT
    )

    verify_manifest(
        independent["Validation_Report_SHA256"],
        INDEPENDENT_ARCHIVE
    )

    verify_manifest(
        implementation["Validation_Report_SHA256"],
        VALIDATION
    )

    for path in (
        PREVIOUS_CERTIFICATE,
        INDEPENDENT_CERTIFICATE,
        IMPLEMENTATION_CERTIFICATE
    ):

        EVIDENCE_HASHES[str(path.resolve())] = (
            sha256(path)
        )

    log(
        f"  Historical evidence files verified: "
        f"{len(EVIDENCE_HASHES):,}"
    )


# ============================================================
# 5. DATABASE STRUCTURE UTILITIES
# ============================================================

def schema_register(connection):

    return {
        (object_type, name): (
            table_name,
            definition
        )

        for object_type, name, table_name, definition
        in connection.execute(
            """
            SELECT type, name, tbl_name, sql
            FROM sqlite_schema
            ORDER BY type, name
            """
        )
    }


def object_names(connection, object_type):

    return {
        row[0]

        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_schema
            WHERE type = ?
              AND name NOT LIKE 'sqlite_%'
            """,
            (object_type,)
        )
    }


def object_columns(connection, name):

    cursor = connection.execute(
        f"SELECT * FROM {quote(name)} LIMIT 0"
    )

    return [
        column[0]
        for column in cursor.description
    ]


def table_structure(connection, name):

    return connection.execute(
        f"PRAGMA table_xinfo({quote(name)})"
    ).fetchall()


def foreign_keys(connection, name):

    return connection.execute(
        f"PRAGMA foreign_key_list({quote(name)})"
    ).fetchall()


def validate_integrity(connection, label):

    integrity = [
        row[0]
        for row in connection.execute(
            "PRAGMA integrity_check"
        )
    ]

    require(
        label + " integrity check",
        ["ok"],
        integrity
    )

    violations = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    require(
        label + " foreign key violations",
        0,
        len(violations)
    )


# ============================================================
# 6. TYPE-SENSITIVE CONTENT FINGERPRINTING
# ============================================================

def encode_value(value):

    if value is None:
        return b"N"

    if isinstance(value, int):

        data = str(value).encode("ascii")
        marker = b"I"

    elif isinstance(value, float):

        data = struct.pack(">d", value)
        marker = b"F"

    elif isinstance(value, str):

        data = value.encode("utf-8")
        marker = b"T"

    elif isinstance(value, bytes):

        data = value
        marker = b"B"

    else:

        raise TypeError(
            f"Unsupported SQLite value: {type(value)}"
        )

    return (
        marker
        + len(data).to_bytes(8, "big")
        + data
    )


def fingerprint(connection, name):

    columns = object_columns(
        connection,
        name
    )

    row_hashes = Counter()

    row_count = 0
    null_count = 0

    cursor = connection.execute(
        f"SELECT * FROM {quote(name)}"
    )

    while True:

        batch = cursor.fetchmany(5000)

        if not batch:
            break

        for row in batch:

            digest = hashlib.sha256()

            for value in row:

                digest.update(
                    encode_value(value)
                )

                if value is None:
                    null_count += 1

            row_hashes[digest.digest()] += 1

            row_count += 1

    # Order-independent fingerprint that preserves
    # duplicate-row multiplicity and SQLite value types.

    final_digest = hashlib.sha256()

    final_digest.update(
        json.dumps(
            columns,
            ensure_ascii=False
        ).encode("utf-8")
    )

    for row_hash, frequency in sorted(
        row_hashes.items()
    ):

        final_digest.update(row_hash)

        final_digest.update(
            frequency.to_bytes(8, "big")
        )

    return {
        "Columns": columns,
        "Column_Count": len(columns),
        "Row_Count": row_count,
        "Cell_Count": row_count * len(columns),
        "Null_Count": null_count,
        "SHA256": final_digest.hexdigest().upper()
    }


def compare_fingerprints(
    original,
    candidate,
    label
):

    for field in (
        "Columns",
        "Column_Count",
        "Row_Count",
        "Cell_Count",
        "Null_Count",
        "SHA256"
    ):

        require(
            label + ": " + field,
            original[field],
            candidate[field]
        )


# ============================================================
# 7. BACKUP AND PROMOTION CANDIDATE
# ============================================================

def prepare_candidate():

    log("\n[2/11] Creating verified production backup")

    check_sidecars(PRODUCTION)
    check_sidecars(MANUFACTURING)

    backup_hash = verified_copy(
        PRODUCTION,
        ORIGINAL_BACKUP
    )

    STATE["Backup_Created"] = True

    require(
        "Production backup hash",
        HASHES_BEFORE["Production"],
        backup_hash
    )

    with closing(
        open_read_only(ORIGINAL_BACKUP)
    ) as connection:

        validate_integrity(
            connection,
            "Production backup"
        )

    STATE["Backup_Verified"] = True

    log("\n[3/11] Preparing manufacturing promotion candidate")

    candidate_hash = verified_copy(
        MANUFACTURING,
        CANDIDATE
    )

    STATE["Candidate_Created"] = True

    require(
        "Candidate certified database hash",
        HASHES_BEFORE["Manufacturing Development"],
        candidate_hash
    )

    log("  Backup and candidate successfully verified.")


# ============================================================
# 8. SCHEMA AND TABLE PRESERVATION
# ============================================================

def validate_schema(original, candidate):

    log("\n[4/11] Validating enterprise schema preservation")

    original_schema = schema_register(
        original
    )

    candidate_schema = schema_register(
        candidate
    )

    expected_additions = {
        ("view", name)
        for name in VIEW_REGISTER
    }

    original_objects = set(original_schema)
    candidate_objects = set(candidate_schema)

    require(
        "Removed schema objects",
        [],
        sorted(
            original_objects - candidate_objects
        )
    )

    require(
        "Added schema objects",
        sorted(expected_additions),
        sorted(
            candidate_objects - original_objects
        )
    )

    for key, definition in original_schema.items():

        actual = candidate_schema[key]

        require(
            "Preserved schema object: " + str(key),
            definition,
            actual
        )

        SCHEMA_RESULTS.append({
            "Run_ID": RUN_ID,
            "Object_Type": key[0],
            "Object_Name": key[1],
            "Classification": "EXISTING",
            "Definition_Preserved": True,
            "Status": "PASS"
        })

    for key in sorted(expected_additions):

        SCHEMA_RESULTS.append({
            "Run_ID": RUN_ID,
            "Object_Type": key[0],
            "Object_Name": key[1],
            "Classification": "NEW_MANUFACTURING_VIEW",
            "Definition_Preserved": "NOT_APPLICABLE",
            "Status": "PASS"
        })

    original_tables = object_names(
        original,
        "table"
    )

    candidate_tables = object_names(
        candidate,
        "table"
    )

    require(
        "Production source table count",
        85,
        len(original_tables)
    )

    require(
        "Candidate source table inventory",
        sorted(original_tables),
        sorted(candidate_tables)
    )

    require(
        "Audit table inventory",
        sorted(AUDIT_TABLES),
        sorted(
            original_tables & AUDIT_TABLES
        )
    )

    for name in sorted(original_tables):

        require(
            "Table structure: " + name,
            table_structure(original, name),
            table_structure(candidate, name)
        )

        require(
            "Foreign key structure: " + name,
            foreign_keys(original, name),
            foreign_keys(candidate, name)
        )

    return original_tables


def validate_tables(original, candidate, tables):

    log("\n[5/11] Reconciling all enterprise source tables")

    for position, name in enumerate(
        sorted(tables),
        start=1
    ):

        log(
            f"  [{position}/{len(tables)}] {name}"
        )

        before = fingerprint(
            original,
            name
        )

        after = fingerprint(
            candidate,
            name
        )

        compare_fingerprints(
            before,
            after,
            "Source table " + name
        )

        audit = name in AUDIT_TABLES

        METRICS["Source_Tables"] += 1

        if audit:

            METRICS["Audit_Tables"] += 1

            METRICS["Audit_Records"] += (
                before["Row_Count"]
            )

        else:

            METRICS["Business_Tables"] += 1

            METRICS["Business_Source_Rows"] += (
                before["Row_Count"]
            )

            METRICS["Business_Source_Columns"] += (
                before["Column_Count"]
            )

            METRICS["Business_Source_Cells"] += (
                before["Cell_Count"]
            )

        TABLE_RESULTS.append({
            "Run_ID": RUN_ID,
            "Table": name,

            "Classification":
                "AUDIT" if audit else "BUSINESS",

            "Rows": before["Row_Count"],
            "Columns": before["Column_Count"],
            "Cells": before["Cell_Count"],
            "Null_Values": before["Null_Count"],

            "Production_SHA256":
                before["SHA256"],

            "Candidate_SHA256":
                after["SHA256"],

            "Content_Preserved": True,
            "Status": "PASS"
        })

    expected = {
        "Source_Tables": 85,
        "Business_Tables": 82,
        "Audit_Tables": 3,
        "Business_Source_Rows": 2270230,
        "Business_Source_Columns": 922,
        "Business_Source_Cells": 28842985,
        "Audit_Records": 120
    }

    for field, value in expected.items():

        require(
            "Source inventory: " + field,
            value,
            METRICS[field]
        )


# ============================================================
# 9. EXISTING VIEW PRESERVATION
# ============================================================

def validate_existing_views(original, candidate):

    log("\n[6/11] Preserving existing analytical views")

    existing_views = object_names(
        original,
        "view"
    )

    candidate_views = object_names(
        candidate,
        "view"
    )

    require(
        "Existing analytical view count",
        48,
        len(existing_views)
    )

    require(
        "Candidate enterprise view inventory",
        sorted(
            existing_views | set(VIEW_REGISTER)
        ),
        sorted(candidate_views)
    )

    require(
        "Candidate enterprise view count",
        72,
        len(candidate_views)
    )

    for position, name in enumerate(
        sorted(existing_views),
        start=1
    ):

        log(
            f"  [{position}/48] {name}"
        )

        before = fingerprint(
            original,
            name
        )

        after = fingerprint(
            candidate,
            name
        )

        compare_fingerprints(
            before,
            after,
            "Existing analytical view " + name
        )

        METRICS["Existing_Views_Preserved"] += 1

        METRICS["Existing_View_Rows"] += (
            before["Row_Count"]
        )

        METRICS["Existing_View_Cells"] += (
            before["Cell_Count"]
        )

        VIEW_RESULTS.append({
            "Run_ID": RUN_ID,
            "View": name,
            "Classification": "EXISTING",

            "Rows": before["Row_Count"],
            "Columns": before["Column_Count"],
            "Cells": before["Cell_Count"],

            "Reference_SHA256":
                before["SHA256"],

            "Candidate_SHA256":
                after["SHA256"],

            "Output_Matched": True,
            "Status": "PASS"
        })

    require(
        "Existing views preserved",
        48,
        METRICS["Existing_Views_Preserved"]
    )

    require(
        "Existing analytical rows preserved",
        1449926,
        METRICS["Existing_View_Rows"]
    )

    require(
    "Existing analytical cells preserved",
    35781089,
    METRICS["Existing_View_Cells"]
)

# ============================================================
# 10. ANALYTICAL KEY VALIDATION
# ============================================================

def validate_key(connection, view, keys):

    key_expression = ", ".join(
        quote(column)
        for column in keys
    )

    invalid_conditions = []

    for column in keys:

        identifier = quote(column)

        invalid_conditions.append(
            f"({identifier} IS NULL "
            f"OR TRIM(CAST({identifier} AS TEXT)) = '')"
        )

    invalid_where = " OR ".join(
        invalid_conditions
    )

    invalid_count = connection.execute(
        f"""
        SELECT COUNT(*)
        FROM {quote(view)}
        WHERE {invalid_where}
        """
    ).fetchone()[0]

    duplicate_groups = connection.execute(
        f"""
        SELECT COUNT(*)
        FROM (
            SELECT {key_expression}
            FROM {quote(view)}
            GROUP BY {key_expression}
            HAVING COUNT(*) > 1
        )
        """
    ).fetchone()[0]

    require(
        view + " null or blank analytical keys",
        0,
        invalid_count
    )

    require(
        view + " duplicate analytical keys",
        0,
        duplicate_groups
    )

    KEY_RESULTS.append({
        "Run_ID": RUN_ID,
        "View": view,
        "Analytical_Key": "|".join(keys),
        "Null_Or_Blank_Keys": invalid_count,
        "Duplicate_Key_Groups": duplicate_groups,
        "Status": "PASS"
    })

    METRICS["Manufacturing_Keys_Validated"] += 1


# ============================================================
# 11. MANUFACTURING VIEW VALIDATION
# ============================================================

def validate_manufacturing_views(
    development,
    candidate
):

    log("\n[7/11] Validating manufacturing analytical views")

    development_schema = schema_register(
        development
    )

    candidate_schema = schema_register(
        candidate
    )

    require(
        "Candidate schema equals certified development",
        development_schema,
        candidate_schema
    )

    for position, (name, specification) in enumerate(
        VIEW_REGISTER.items(),
        start=1
    ):

        expected_rows, keys = specification

        log(
            f"  [{position}/24] {name}"
        )

        reference = fingerprint(
            development,
            name
        )

        actual = fingerprint(
            candidate,
            name
        )

        compare_fingerprints(
            reference,
            actual,
            "Manufacturing analytical view " + name
        )

        require(
            name + " certified row count",
            expected_rows,
            actual["Row_Count"]
        )

        validate_key(
            candidate,
            name,
            keys
        )

        METRICS["Manufacturing_Views_Validated"] += 1

        METRICS["Manufacturing_View_Rows"] += (
            actual["Row_Count"]
        )

        METRICS["Manufacturing_View_Columns"] += (
            actual["Column_Count"]
        )

        METRICS["Manufacturing_View_Cells"] += (
            actual["Cell_Count"]
        )

        VIEW_RESULTS.append({
            "Run_ID": RUN_ID,
            "View": name,
            "Classification": "MANUFACTURING",

            "Rows": actual["Row_Count"],
            "Columns": actual["Column_Count"],
            "Cells": actual["Cell_Count"],

            "Reference_SHA256":
                reference["SHA256"],

            "Candidate_SHA256":
                actual["SHA256"],

            "Output_Matched": True,
            "Status": "PASS"
        })

    expected = {
        "Manufacturing_Views_Validated": 24,
        "Manufacturing_View_Rows": 444252,
        "Manufacturing_View_Columns": 273,
        "Manufacturing_View_Cells": 5401444,
        "Manufacturing_Keys_Validated": 24
    }

    for field, value in expected.items():

        require(
            "Manufacturing inventory: " + field,
            value,
            METRICS[field]
        )

    METRICS["Enterprise_Views"] = (
        METRICS["Existing_Views_Preserved"]
        + METRICS["Manufacturing_Views_Validated"]
    )

    METRICS["Enterprise_View_Rows"] = (
        METRICS["Existing_View_Rows"]
        + METRICS["Manufacturing_View_Rows"]
    )

    require(
        "Combined enterprise views",
        72,
        METRICS["Enterprise_Views"]
    )

    require(
        "Combined enterprise analytical rows",
        1894178,
        METRICS["Enterprise_View_Rows"]
    )


# ============================================================
# 12. COMPLETE CANDIDATE VALIDATION
# ============================================================

def validate_candidate():

    with closing(
        open_read_only(PRODUCTION)
    ) as original:

        with closing(
            open_read_only(CANDIDATE)
        ) as candidate:

            with closing(
                open_read_only(MANUFACTURING)
            ) as development:

                for label, connection in (
                    ("Production", original),
                    ("Candidate", candidate),
                    ("Manufacturing development", development)
                ):

                    require(
                        label + " read-only query mode",
                        1,
                        connection.execute(
                            "PRAGMA query_only"
                        ).fetchone()[0]
                    )

                    validate_integrity(
                        connection,
                        label
                    )

                tables = validate_schema(
                    original,
                    candidate
                )

                validate_tables(
                    original,
                    candidate,
                    tables
                )

                validate_existing_views(
                    original,
                    candidate
                )

                validate_manufacturing_views(
                    development,
                    candidate
                )

    require(
        "Candidate remains byte-identical to development",
        HASHES_BEFORE["Manufacturing Development"],
        sha256(CANDIDATE)
    )

    STATE["Candidate_Validated"] = True


# ============================================================
# 13. PRE-PROMOTION PRESERVATION
# ============================================================

def verify_evidence_preservation():

    for filename, expected_hash in EVIDENCE_HASHES.items():

        path = Path(filename)

        require(
            "Historical evidence preserved: " + filename,
            expected_hash,
            sha256(path)
        )


def verify_pre_promotion():

    log("\n[8/11] Performing final pre-promotion checks")

    require(
        "Backup verified",
        True,
        STATE["Backup_Verified"]
    )

    require(
        "Candidate validated",
        True,
        STATE["Candidate_Validated"]
    )

    for name, path in DATABASES.items():

        check_sidecars(path)

        require(
            "Pre-promotion database preservation: " + name,
            HASHES_BEFORE[name],
            sha256(path)
        )

    require(
        "Original backup preserved",
        HASHES_BEFORE["Production"],
        sha256(ORIGINAL_BACKUP)
    )

    require(
        "Validated candidate preserved",
        HASHES_BEFORE["Manufacturing Development"],
        sha256(CANDIDATE)
    )

    verify_evidence_preservation()

    require(
        "Critical validation failures before promotion",
        0,
        sum(
            record["Status"] == "FAIL"
            for record in CONTROLS
        )
    )


# ============================================================
# 14. CONTROLLED PRODUCTION PROMOTION
# ============================================================

def promote_production():

    log("\n[9/11] Promoting validated manufacturing database")

    require(
        "Production promotion authorized",
        True,
        STATE["Candidate_Validated"]
        and STATE["Backup_Verified"]
    )

    temporary_hash = verified_copy(
        CANDIDATE,
        PROMOTION_TEMP
    )

    require(
        "Promotion temporary database hash",
        HASHES_BEFORE["Manufacturing Development"],
        temporary_hash
    )

    check_sidecars(PRODUCTION)

    require(
        "Production unchanged immediately before replacement",
        HASHES_BEFORE["Production"],
        sha256(PRODUCTION)
    )

    # Both files are in the production database directory.
    # os.replace performs a same-filesystem replacement.

    os.replace(
        PROMOTION_TEMP,
        PRODUCTION
    )

    STATE["Replacement_Performed"] = True

    require(
        "Promoted production database SHA256",
        HASHES_BEFORE["Manufacturing Development"],
        sha256(PRODUCTION)
    )

    log("  Production replacement completed.")


# ============================================================
# 15. POST-PROMOTION VALIDATION
# ============================================================

def validate_promoted_production():

    log("\n[10/11] Validating promoted production database")

    with closing(
        open_read_only(PRODUCTION)
    ) as connection:

        validate_integrity(
            connection,
            "Promoted production"
        )

        require(
            "Promoted production table inventory",
            85,
            len(
                object_names(connection, "table")
            )
        )

        views = object_names(
            connection,
            "view"
        )

        require(
            "Promoted production enterprise views",
            72,
            len(views)
        )

        require(
            "Promoted manufacturing view inventory",
            sorted(VIEW_REGISTER),
            sorted(
                name
                for name in views
                if name.startswith("vw_mfg_")
            )
        )

        total_rows = 0

        for name in sorted(views):

            count = connection.execute(
                f"SELECT COUNT(*) FROM {quote(name)}"
            ).fetchone()[0]

            total_rows += count

            if name in VIEW_REGISTER:

                require(
                    "Promoted view rows: " + name,
                    VIEW_REGISTER[name][0],
                    count
                )

        require(
            "Promoted enterprise analytical rows",
            1894178,
            total_rows
        )

    require(
        "Promoted production equals validated candidate",
        sha256(CANDIDATE),
        sha256(PRODUCTION)
    )

    require(
        "Promoted production equals certified development",
        HASHES_BEFORE["Manufacturing Development"],
        sha256(PRODUCTION)
    )

    STATE["Post_Promotion_Validation_Passed"] = True
    STATE["Production_Promoted"] = True


# ============================================================
# 16. FINAL DATABASE PRESERVATION
# ============================================================

def validate_final_preservation():

    log("\n[11/11] Verifying final database preservation")

    DATABASE_RESULTS.clear()

    for name, path in DATABASES.items():

        actual_hash = sha256(path)

        HASHES_AFTER[name] = actual_hash

        if name == "Production":

            expected_hash = (
                HASHES_BEFORE["Manufacturing Development"]
                if STATE["Production_Promoted"]
                else HASHES_BEFORE["Production"]
            )

        else:

            expected_hash = HASHES_BEFORE[name]

        require(
            "Final database fingerprint: " + name,
            expected_hash,
            actual_hash
        )

        DATABASE_RESULTS.append({
            "Run_ID": RUN_ID,
            "Database": name,
            "Path": str(path),

            "SHA256_Before":
                HASHES_BEFORE[name],

            "SHA256_After":
                actual_hash,

            "Expected_SHA256":
                expected_hash,

            "Unchanged":
                HASHES_BEFORE[name] == actual_hash,

            "Authorized_Change":
                name == "Production"
                and STATE["Production_Promoted"],

            "Status": "PASS"
        })

    require(
        "Verified production backup preserved",
        HASHES_BEFORE["Production"],
        sha256(ORIGINAL_BACKUP)
    )

    require(
        "Validated promotion candidate preserved",
        HASHES_BEFORE["Manufacturing Development"],
        sha256(CANDIDATE)
    )

    verify_evidence_preservation()

    require(
        "Final critical control failures",
        0,
        sum(
            record["Status"] == "FAIL"
            for record in CONTROLS
        )
    )


# ============================================================
# 17. AUTOMATIC ROLLBACK
# ============================================================

def rollback_production():

    if not STATE["Replacement_Performed"]:
        return

    STATE["Rollback_Required"] = True

    log("\nWARNING: Production rollback initiated.")

    if not ORIGINAL_BACKUP.is_file():

        raise RuntimeError(
            "Rollback blocked: verified backup unavailable."
        )

    backup_hash = sha256(
        ORIGINAL_BACKUP
    )

    if backup_hash != HASHES_BEFORE["Production"]:

        raise RuntimeError(
            "Rollback blocked: backup hash mismatch."
        )

    check_sidecars(PRODUCTION)

    verified_copy(
        ORIGINAL_BACKUP,
        ROLLBACK_TEMP
    )

    os.replace(
        ROLLBACK_TEMP,
        PRODUCTION
    )

    restored_hash = sha256(
        PRODUCTION
    )

    require(
        "Rollback restored original production SHA256",
        HASHES_BEFORE["Production"],
        restored_hash
    )

    with closing(
        open_read_only(PRODUCTION)
    ) as connection:

        validate_integrity(
            connection,
            "Restored production"
        )

        require(
            "Restored production view count",
            48,
            len(
                object_names(connection, "view")
            )
        )

    STATE["Rollback_Completed"] = True
    STATE["Production_Promoted"] = False
    STATE["Post_Promotion_Validation_Passed"] = False

    log(
        "  Original production database restored successfully."
    )


def collect_final_hashes():

    for name, path in DATABASES.items():

        if path.is_file():

            HASHES_AFTER[name] = sha256(path)


def cleanup_temporary_files():

    for path in (
        PROMOTION_TEMP,
        ROLLBACK_TEMP
    ):

        if path.exists():

            try:
                path.unlink()

            except OSError as exc:

                EXCEPTIONS.append({
                    "Run_ID": RUN_ID,
                    "Severity": "REVIEW",
                    "Control": "Temporary file cleanup",
                    "Expected": "Removed",
                    "Actual": str(exc)
                })


# ============================================================
# 18. REPORT GENERATION
# ============================================================

def build_certificate(error):

    failed = sum(
        record["Status"] == "FAIL"
        for record in CONTROLS
    )

    development_preserved = all(
        HASHES_BEFORE.get(name) is not None
        and HASHES_BEFORE.get(name)
        == HASHES_AFTER.get(name)

        for name in DATABASES
        if name != "Production"
    )

    technical_pass = (
        error is None
        and failed == 0
        and STATE["Backup_Verified"]
        and STATE["Candidate_Validated"]
        and STATE["Production_Promoted"]
        and STATE["Post_Promotion_Validation_Passed"]
        and development_preserved
        and not STATE["Rollback_Required"]
        and HASHES_AFTER.get("Production")
        == EXPECTED_MANUFACTURING_HASH
    )

    return {
        "Run_ID": RUN_ID,
        "Script": "33D",
        "Script_Version": SCRIPT_VERSION,

        "Stage":
            "Manufacturing Production Database Promotion",

        "Previous_Completion_Run_ID":
            PREVIOUS_RUN,

        "Previous_Independent_Validation_Run_ID":
            INDEPENDENT_RUN,

        "Previous_Implementation_Run_ID":
            IMPLEMENTATION_RUN,

        "Technical_Validation_Passed":
            technical_pass,

        "Validation_Controls_Assessed":
            len(CONTROLS),

        "Validation_Controls_Passed":
            len(CONTROLS) - failed,

        "Validation_Controls_Failed":
            failed,

        "Critical_Exceptions": sum(
            record["Severity"] == "CRITICAL"
            for record in EXCEPTIONS
        ),

        "Review_Exceptions": sum(
            record["Severity"] == "REVIEW"
            for record in EXCEPTIONS
        ),

        "Manufacturing_Promotion_Metrics":
            METRICS,

        "Database_SHA256_Before":
            HASHES_BEFORE,

        "Database_SHA256_After":
            HASHES_AFTER,

        "Production_Database":
            str(PRODUCTION),

        "Production_Database_SHA256":
            HASHES_AFTER.get("Production"),

        "Original_Production_Backup":
            str(ORIGINAL_BACKUP),

        "Original_Production_Backup_SHA256":
            sha256(ORIGINAL_BACKUP)
            if ORIGINAL_BACKUP.is_file()
            else None,

        "Promotion_Candidate":
            str(CANDIDATE),

        "Promotion_Candidate_SHA256":
            sha256(CANDIDATE)
            if CANDIDATE.is_file()
            else None,

        "Manufacturing_Development_Database":
            str(MANUFACTURING),

        "Manufacturing_Development_Database_SHA256":
            HASHES_AFTER.get(
                "Manufacturing Development"
            ),

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE_HASHES),

        "Input_Evidence_SHA256":
            EVIDENCE_HASHES,

        "All_Development_Databases_Unchanged":
            development_preserved,

        "All_Operational_Databases_Unchanged":
            len(HASHES_BEFORE) == 5
            and HASHES_BEFORE == HASHES_AFTER,

        **STATE,

        "Source_Data_Modifications":
            0 if STATE["Candidate_Validated"] else None,

        "New_Foreign_Keys_Created":
            0 if STATE["Candidate_Validated"] else None,

        "Manufacturing_SQL_Views_Promoted":
            24 if STATE["Production_Promoted"] else 0,

        "Manufacturing_KPIs_Certified": 0,

        "Business_Approval_Completed": False,
        "Currency_Confirmed": False,
        "Financial_Integration_Approved": False,

        "Ready_For_Script_34":
            technical_pass,

        "Ready_For_Analytical_Dataset_Generation":
            False,

        "Ready_For_Manufacturing_Final_Certification":
            False,

        "Ready_For_Excel_Implementation": False,
        "Ready_For_PowerBI_Implementation": False,
        "Ready_For_Machine_Learning": False,

        "Execution_Error":
            error,

        "Execution_Time_Seconds":
            round(perf_counter() - START, 2),

        "Run_Archive":
            str(ARCHIVE)
    }


def build_summary(certificate):

    return "\n".join([
        "=" * 75,
        "MANUFACTURING PRODUCTION DATABASE PROMOTION",
        "=" * 75,

        f"Run ID: {RUN_ID}",

        f"Previous completion run: {PREVIOUS_RUN}",

        "Controls assessed: "
        f"{certificate['Validation_Controls_Assessed']:,}",

        "Controls passed: "
        f"{certificate['Validation_Controls_Passed']:,}",

        "Controls failed: "
        f"{certificate['Validation_Controls_Failed']:,}",

        "Critical exceptions: "
        f"{certificate['Critical_Exceptions']:,}",

        "Historical evidence files verified: "
        f"{len(EVIDENCE_HASHES):,}",

        "Source tables preserved: "
        f"{METRICS['Source_Tables']:,}",

        "Business source tables preserved: "
        f"{METRICS['Business_Tables']:,}",

        "Business source rows preserved: "
        f"{METRICS['Business_Source_Rows']:,}",

        "Business source columns preserved: "
        f"{METRICS['Business_Source_Columns']:,}",

        "Business source cells preserved: "
        f"{METRICS['Business_Source_Cells']:,}",

        "Audit records preserved: "
        f"{METRICS['Audit_Records']:,}",

        "Existing analytical views preserved: "
        f"{METRICS['Existing_Views_Preserved']:,}",

        "Existing analytical rows preserved: "
        f"{METRICS['Existing_View_Rows']:,}",

        "Existing analytical cells preserved: "
        f"{METRICS['Existing_View_Cells']:,}",

        "Manufacturing views validated: "
        f"{METRICS['Manufacturing_Views_Validated']:,}",

        "Manufacturing analytical rows: "
        f"{METRICS['Manufacturing_View_Rows']:,}",

        "Manufacturing analytical columns: "
        f"{METRICS['Manufacturing_View_Columns']:,}",

        "Manufacturing analytical cells: "
        f"{METRICS['Manufacturing_View_Cells']:,}",

        "Manufacturing analytical keys validated: "
        f"{METRICS['Manufacturing_Keys_Validated']:,}",

        "Enterprise analytical views: "
        f"{METRICS['Enterprise_Views']:,}",

        "Enterprise analytical rows: "
        f"{METRICS['Enterprise_View_Rows']:,}",

        "Production backup verified: "
        f"{STATE['Backup_Verified']}",

        "Promotion candidate validated: "
        f"{STATE['Candidate_Validated']}",

        "Production database promoted: "
        f"{STATE['Production_Promoted']}",

        "Post-promotion validation passed: "
        f"{STATE['Post_Promotion_Validation_Passed']}",

        "All development databases unchanged: "
        f"{certificate['All_Development_Databases_Unchanged']}",

        "Rollback required: "
        f"{STATE['Rollback_Required']}",

        "Rollback completed: "
        f"{STATE['Rollback_Completed']}",

        "Source data modifications: "
        f"{certificate['Source_Data_Modifications']}",

        "New foreign keys created: "
        f"{certificate['New_Foreign_Keys_Created']}",

        "Business KPIs certified: 0",

        "Technical validation passed: "
        f"{certificate['Technical_Validation_Passed']}",

        "Ready for Script 34: "
        f"{certificate['Ready_For_Script_34']}",

        "Execution time: "
        f"{certificate['Execution_Time_Seconds']} seconds",

        f"Execution error: {certificate['Execution_Error']}",

        f"Archive: {ARCHIVE}",

        "=" * 75
    ])


def publish_reports(error):

    certificate = build_certificate(error)

    files = [
        write_csv(
            "608_manufacturing_promotion_prerequisites.csv",
            PREREQUISITES
        ),

        write_csv(
            "609_manufacturing_promotion_table_preservation.csv",
            TABLE_RESULTS
        ),

        write_csv(
            "610_manufacturing_promotion_schema_validation.csv",
            SCHEMA_RESULTS
        ),

        write_csv(
            "611_manufacturing_promotion_view_validation.csv",
            VIEW_RESULTS
        ),

        write_csv(
            "612_manufacturing_promotion_key_validation.csv",
            KEY_RESULTS
        ),

        write_csv(
            "613_manufacturing_promotion_database_preservation.csv",
            DATABASE_RESULTS
        ),

        write_csv(
            "614_manufacturing_promotion_evidence_validation.csv",
            EVIDENCE_RESULTS
        ),

        write_csv(
            "615_manufacturing_promotion_controls.csv",
            CONTROLS
        ),

        write_csv(
            "616_manufacturing_promotion_exceptions.csv",
            EXCEPTIONS
        )
    ]

    summary = build_summary(
        certificate
    )

    summary_path = (
        ARCHIVE
        / "617_manufacturing_promotion_summary.txt"
    )

    summary_path.write_text(
        summary,
        encoding="utf-8"
    )

    files.append(summary_path)

    certificate["Validation_Report_SHA256"] = {
        path.name: sha256(path)
        for path in files
    }

    published = []

    try:

        for path in files:

            destination = (
                VALIDATION
                / f"{RUN_ID}_{path.name}"
            )

            with destination.open("xb") as handle:

                published.append(destination)

                handle.write(
                    path.read_bytes()
                )

                handle.flush()
                os.fsync(handle.fileno())

            if sha256(destination) != sha256(path):

                raise RuntimeError(
                    "Published report hash mismatch: "
                    + str(destination)
                )

        certificate[
            "Evidence_Publication_Completed"
        ] = True

        certificate_path = (
            ARCHIVE
            / "618_manufacturing_promotion_certificate.json"
        )

        certificate_path.write_text(
            json.dumps(
                certificate,
                indent=4,
                default=str
            ),
            encoding="utf-8"
        )

        destination = (
            VALIDATION
            / f"{RUN_ID}_{certificate_path.name}"
        )

        with destination.open("xb") as handle:

            published.append(destination)

            handle.write(
                certificate_path.read_bytes()
            )

            handle.flush()
            os.fsync(handle.fileno())

        if sha256(destination) != sha256(certificate_path):

            raise RuntimeError(
                "Published certificate hash mismatch."
            )

        STATE["Evidence_Publication_Completed"] = True

    except Exception:

        STATE["Evidence_Publication_Completed"] = False

        for path in published:

            if path.exists():
                path.unlink()

        certificate_path = (
            ARCHIVE
            / "618_manufacturing_promotion_certificate.json"
        )

        if certificate_path.exists():
            certificate_path.unlink()

        raise

    log("\n" + summary)

    log(
        "\nCertificate generated:\n"
        + str(destination)
    )

    return certificate[
        "Technical_Validation_Passed"
    ]


# ============================================================
# 19. EMERGENCY FAILURE EVIDENCE
# ============================================================

def save_failure_evidence(error):

    collect_final_hashes()

    certificate = build_certificate(error)

    certificate["Technical_Validation_Passed"] = False
    certificate["Ready_For_Script_34"] = False

    certificate[
        "Evidence_Publication_Completed"
    ] = False

    path = (
        ARCHIVE
        / "618_manufacturing_promotion_certificate.json"
    )

    path.write_text(
        json.dumps(
            certificate,
            indent=4,
            default=str
        ),
        encoding="utf-8"
    )

    summary = build_summary(
        certificate
    )

    (
        ARCHIVE
        / "617_manufacturing_promotion_summary.txt"
    ).write_text(
        summary,
        encoding="utf-8"
    )

    write_csv(
        "615_manufacturing_promotion_controls.csv",
        CONTROLS
    )

    write_csv(
        "616_manufacturing_promotion_exceptions.csv",
        EXCEPTIONS
    )

    log("\n" + summary)


# ============================================================
# 20. MAIN EXECUTION
# ============================================================

def main():

    log("=" * 75)
    log("ENTERPRISE BUSINESS HEALTH INTELLIGENCE")
    log("SCRIPT 33D - MANUFACTURING PRODUCTION PROMOTION")
    log("=" * 75)

    log(f"Run ID: {RUN_ID}")
    log(f"Production: {PRODUCTION}")
    log(f"Development: {MANUFACTURING}")
    log(f"Archive: {ARCHIVE}")

    error = None

    try:

        validate_prerequisites()

        prepare_candidate()

        validate_candidate()

        verify_pre_promotion()

        promote_production()

        validate_promoted_production()

        validate_final_preservation()

        cleanup_temporary_files()

        passed = publish_reports(None)

        if not passed:

            raise RuntimeError(
                "Final promotion certificate did not pass."
            )

        log("\nSCRIPT 33D COMPLETED SUCCESSFULLY.")

        log(
            "Production database is ready for Script 34."
        )

    except BaseException as exc:

        error = (
            f"{type(exc).__name__}: {exc}"
        )

        control(
            "Production promotion execution",
            "Successful",
            error,
            False
        )

        log("\nPROMOTION EXECUTION FAILED.")

        log(traceback.format_exc())

        (
            ARCHIVE / "execution_error.txt"
        ).write_text(
            traceback.format_exc(),
            encoding="utf-8"
        )

        if STATE["Replacement_Performed"]:

            try:

                rollback_production()

            except BaseException as rollback_error:

                error += (
                    "\nROLLBACK FAILURE: "
                    + str(rollback_error)
                )

                control(
                    "Automatic rollback",
                    "Successful",
                    str(rollback_error),
                    False
                )

                log(
                    "\nCRITICAL: Automatic rollback failed."
                )

                log(
                    "Do not use the production database."
                )

                log(
                    "Verified original backup:\n"
                    + str(ORIGINAL_BACKUP)
                )

        # Retain any rollback temporary file if rollback
        # failed, so recovery evidence remains available.

        if (
            not STATE["Rollback_Required"]
            or STATE["Rollback_Completed"]
        ):

            cleanup_temporary_files()

        save_failure_evidence(error)

        raise SystemExit(1)


if __name__ == "__main__":
    main()
    
