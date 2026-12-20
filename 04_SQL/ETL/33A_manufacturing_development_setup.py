
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
============================================================

Stage 4.7.5.4
Script 33A: Manufacturing SQL Development Environment Setup

Version: 1.0
Author: Cheki Wangchuk

Purpose
-------
Establish a controlled manufacturing development database
using the technically validated enterprise production database.

The script does not implement manufacturing SQL views,
modify source records, or introduce new foreign keys.

Prerequisite
------------
Script 32: Manufacturing SQL Preimplementation Validation

Expected architecture
---------------------
85 database tables
82 business tables
2,270,230 business records
922 business attributes
82 primary keys
98 foreign keys
48 existing analytical views
24 proposed manufacturing analytical views

Python dependencies
-------------------
Python standard library only.
"""

from pathlib import Path
from datetime import datetime
from decimal import Decimal
from collections import Counter
import csv
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import time
import traceback


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_DIR = ROOT / "04_SQL"
DATABASE_DIR = SQL_DIR / "Database"
DEVELOPMENT_DIR = DATABASE_DIR / "Development"
VALIDATION_DIR = SQL_DIR / "Validation"
REFERENCE_DIR = ROOT / "02_Data" / "Reference"
DOCUMENTATION_DIR = ROOT / "09_Documentation"

PRODUCTION_DB = (
    DATABASE_DIR /
    "enterprise_business_health.db"
)

FINANCE_DB = (
    DEVELOPMENT_DIR /
    "enterprise_business_health_dev.db"
)

SALES_DB = (
    DEVELOPMENT_DIR /
    "enterprise_business_health_sales_dev.db"
)

PROCUREMENT_DB = (
    DEVELOPMENT_DIR /
    "enterprise_business_health_procurement_dev.db"
)

MANUFACTURING_DB = (
    DEVELOPMENT_DIR /
    "enterprise_business_health_manufacturing_dev.db"
)

DATABASES = {
    "Production": PRODUCTION_DB,
    "Finance Development": FINANCE_DB,
    "Sales Development": SALES_DB,
    "Procurement Development": PROCUREMENT_DB
}

PREREQUISITE_CERTIFICATE = (
    VALIDATION_DIR /
    "537_manufacturing_preimplementation_certificate.json"
)

VIEW_SPECIFICATION_FILE = (
    VALIDATION_DIR /
    "529_manufacturing_view_specifications.csv"
)

VIEW_DEPENDENCY_FILE = (
    VALIDATION_DIR /
    "530_manufacturing_view_dependencies.csv"
)

AGGREGATION_FILE = (
    VALIDATION_DIR /
    "531_manufacturing_aggregation_standards.csv"
)

IMPLEMENTATION_CONTRACT = (
    DOCUMENTATION_DIR /
    "Manufacturing_SQL_Implementation_Contract.md"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE_DIR = (
    DATABASE_DIR /
    "Backups" /
    "Manufacturing_Development_Setup_Runs" /
    RUN_ID
)

CANDIDATE_DB = (
    ARCHIVE_DIR /
    "manufacturing_development_candidate.db"
)

LOG_FILE = (
    ARCHIVE_DIR /
    "548_manufacturing_development_execution.log"
)

START_TIME = time.perf_counter()


# ============================================================
# 2. EXPECTED VALIDATION BENCHMARKS
# ============================================================

EXPECTED_TABLES = 85
EXPECTED_BUSINESS_TABLES = 82
EXPECTED_BUSINESS_RECORDS = 2270230
EXPECTED_BUSINESS_ATTRIBUTES = 922
EXPECTED_PRIMARY_KEYS = 82
EXPECTED_FOREIGN_KEYS = 98
EXPECTED_EXISTING_VIEWS = 48

EXPECTED_MANUFACTURING_TABLES = 15
EXPECTED_MANUFACTURING_RECORDS = 329249

EXPECTED_PROPOSED_VIEWS = 24
EXPECTED_DEPENDENCIES = 40
EXPECTED_MANUFACTURING_VIEW_ROWS = 444252
EXPECTED_ENTERPRISE_VIEWS = 72
EXPECTED_AGGREGATION_STANDARDS = 28

EXPECTED_MANUFACTURING_POPULATIONS = {
    "BillOfMaterial": 83,
    "BillOfMaterialLine": 300,
    "LaborTimeEntry": 68859,
    "MaterialIssue": 19240,
    "MaterialIssueLine": 70126,
    "ProductionCompletion": 17352,
    "ProductionCompletionLine": 17352,
    "Routing": 83,
    "RoutingOperation": 310,
    "WorkCenter": 5,
    "WorkCenterCalendar": 5900,
    "WorkOrder": 13668,
    "WorkOrderClose": 12998,
    "WorkOrderOperation": 50969,
    "WorkOrderOperationSchedule": 52004
}

EXPECTED_VIEW_POPULATIONS = {
    "vw_mfg_work_center": 5,
    "vw_mfg_bom_header": 83,
    "vw_mfg_bom_component": 300,
    "vw_mfg_routing": 83,
    "vw_mfg_routing_operation": 310,
    "vw_mfg_work_order": 13668,
    "vw_mfg_completion_header": 17352,
    "vw_mfg_completion_line": 17352,
    "vw_mfg_production_attainment": 13668,
    "vw_mfg_schedule_performance": 13668,
    "vw_mfg_labor_entry": 68859,
    "vw_mfg_labor_order": 13023,
    "vw_mfg_operation": 50969,
    "vw_mfg_operation_schedule": 52004,
    "vw_mfg_daily_capacity": 5900,
    "vw_mfg_material_issue_header": 19240,
    "vw_mfg_material_issue_line": 70126,
    "vw_mfg_material_component": 47854,
    "vw_mfg_work_order_close": 12998,
    "vw_mfg_standard_cost": 13668,
    "vw_mfg_cost_variance": 12998,
    "vw_mfg_item_performance": 83,
    "vw_mfg_monthly_performance": 36,
    "vw_mfg_work_center_performance": 5
}

AUDIT_TABLES = {
    "audit_project_metadata",
    "audit_data_loading",
    "audit_database_validation"
}


# ============================================================
# 3. OUTPUT REGISTER
# ============================================================

OUTPUTS = {
    "prerequisites":
        "538_manufacturing_development_prerequisites.csv",

    "copy_register":
        "539_manufacturing_database_copy_register.csv",

    "table_validation":
        "540_manufacturing_development_table_validation.csv",

    "schema_validation":
        "541_manufacturing_development_schema_validation.csv",

    "view_validation":
        "542_manufacturing_development_existing_view_validation.csv",

    "view_plan":
        "543_manufacturing_development_view_plan.csv",

    "preservation":
        "544_manufacturing_development_database_preservation.csv",

    "controls":
        "545_manufacturing_development_validation_controls.csv",

    "exceptions":
        "546_manufacturing_development_validation_exceptions.csv",

    "summary":
        "547_manufacturing_development_setup_summary.txt",

    "log":
        "548_manufacturing_development_execution.log",

    "certificate":
        "549_manufacturing_development_setup_certificate.json"
}

CONTROLS = []
EXCEPTIONS = []
METRICS = {}
INPUT_HASHES = {}
DATABASE_HASHES_BEFORE = {}
DATABASE_HASHES_AFTER = {}
REPORTS = {}
PUBLISHED_FILES = []

DEVELOPMENT_PUBLISHED = False
EVIDENCE_PUBLISHED = False
PRESERVATION_VERIFIED = False

PREVIOUS_RUN_ID = None


# ============================================================
# 4. GENERAL UTILITIES
# ============================================================

def log(message=""):

    message = str(message)

    print(message, flush=True)

    with LOG_FILE.open(
        "a",
        encoding="utf-8"
    ) as file:

        file.write(message + "\n")


def section(title):

    log()
    log("=" * 78)
    log(title)
    log("=" * 78)


def require(description, condition, details=""):

    passed = bool(condition)

    CONTROLS.append({
        "Control_ID": f"CTRL-{len(CONTROLS) + 1:05d}",
        "Control": description,
        "Status": "PASS" if passed else "FAIL",
        "Details": str(details)
    })

    log(
        f"{'PASS' if passed else 'FAIL'}: "
        f"{description}"
    )

    if details:
        log(f"    {details}")

    if not passed:

        EXCEPTIONS.append({
            "Severity": "CRITICAL",
            "Area": "Technical validation",
            "Description": description,
            "Details": str(details)
        })

        raise RuntimeError(description)


def review(area, description, details=""):

    EXCEPTIONS.append({
        "Severity": "REVIEW",
        "Area": area,
        "Description": description,
        "Details": str(details)
    })

    log(f"REVIEW: {area}: {description}")

    if details:
        log(f"    {details}")


def metric(name, value):

    METRICS[name] = value

    log(f"{name}: {value}")


def sha256(path):

    digest = hashlib.sha256()

    with Path(path).open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()


def quote_identifier(value):

    return '"' + str(value).replace('"', '""') + '"'


def sidecars(path):

    return [
        str(path) + suffix
        for suffix in (
            "-wal",
            "-shm",
            "-journal"
        )
        if Path(str(path) + suffix).exists()
    ]


def connect_readonly(path):

    connection = sqlite3.connect(
        Path(path).resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=60
    )

    connection.execute(
        "PRAGMA query_only = ON"
    )

    return connection


def read_json(path):

    return json.loads(
        Path(path).read_text(
            encoding="utf-8-sig"
        )
    )


def read_csv(path):

    with Path(path).open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:

            raise RuntimeError(
                f"CSV has no header: {path}"
            )

        return list(reader)


def save_report(name, rows, fields=None):

    filename = OUTPUTS.get(name, name)

    destination = ARCHIVE_DIR / filename

    rows = list(rows)

    if fields is None:

        fields = list(
            dict.fromkeys(
                key
                for row in rows
                for key in row
            )
        )

    if not fields:
        fields = ["Status"]

    with destination.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields
        )

        writer.writeheader()
        writer.writerows(rows)

    REPORTS[filename] = destination

    log(
        f"Prepared report: {filename} "
        f"({len(rows):,} rows)"
    )

    return destination


def normalize(value):

    return "".join(
        character.lower()
        for character in str(value)
        if character.isalnum()
    )


def get_field(row, aliases, required=True):

    normalized = {
        normalize(key): value
        for key, value in row.items()
    }

    for alias in aliases:

        key = normalize(alias)

        if key in normalized:

            value = normalized[key]

            if value is not None and str(value).strip():

                return str(value).strip()

    if required:

        raise RuntimeError(
            f"Required field not found. "
            f"Aliases={aliases}; "
            f"Available fields={list(row)}"
        )

    return ""


def integer_value(value):

    number = Decimal(
        str(value).replace(",", "").strip()
    )

    if number != number.to_integral_value():

        raise RuntimeError(
            f"Expected integer value: {value}"
        )

    return int(number)


def resolve_evidence_path(reference):

    reference = str(reference)

    path = Path(reference)

    candidates = []

    if path.is_absolute():

        candidates.append(path)

    else:

        candidates.extend([
            ROOT / path,
            VALIDATION_DIR / path,
            REFERENCE_DIR / path,
            DOCUMENTATION_DIR / path,
            SQL_DIR / path,
            SQL_DIR / "ETL" / path
        ])

    existing = {}

    for candidate in candidates:

        if candidate.is_file():

            resolved = candidate.resolve()

            existing[str(resolved)] = resolved

    if len(existing) != 1:

        raise RuntimeError(
            f"Evidence path cannot be uniquely resolved: "
            f"{reference}; Matches={list(existing)}"
        )

    return next(iter(existing.values()))


def register_input(path, expected_hash=None):

    path = Path(path).resolve()

    require(
        f"Input exists: {path.name}",
        path.is_file()
    )

    actual_hash = sha256(path)

    if expected_hash is not None:

        require(
            f"Input checksum verified: {path.name}",
            actual_hash == str(expected_hash).upper()
        )

    if path in INPUT_HASHES:

        require(
            f"Repeated input checksum consistent: {path.name}",
            INPUT_HASHES[path] == actual_hash
        )

    INPUT_HASHES[path] = actual_hash

    return actual_hash


def critical_count():

    return sum(
        row["Severity"] == "CRITICAL"
        for row in EXCEPTIONS
    )


def review_count():

    return sum(
        row["Severity"] == "REVIEW"
        for row in EXCEPTIONS
    )


# ============================================================
# 5. PROJECT AND PUBLICATION PREFLIGHT
# ============================================================

def validate_environment():

    section("PROJECT ENVIRONMENT AND PUBLICATION PREFLIGHT")

    require(
        "Project root exists",
        ROOT.is_dir()
    )

    require(
        "Validation directory exists",
        VALIDATION_DIR.is_dir()
    )

    require(
        "Development directory exists",
        DEVELOPMENT_DIR.is_dir()
    )

    require(
        "Manufacturing development database does not exist",
        not MANUFACTURING_DB.exists()
    )

    require(
        "No manufacturing development SQLite sidecars",
        not sidecars(MANUFACTURING_DB)
    )

    for filename in OUTPUTS.values():

        require(
            f"No existing output collision: {filename}",
            not (VALIDATION_DIR / filename).exists()
        )

    required_space = (
        PRODUCTION_DB.stat().st_size * 2
        + 100 * 1024 * 1024
    )

    free_space = shutil.disk_usage(
        DATABASE_DIR
    ).free

    require(
        "Sufficient available disk space",
        free_space >= required_space,
        f"Available={free_space:,}; "
        f"Required={required_space:,} bytes"
    )


# ============================================================
# 6. HISTORICAL PREREQUISITE VALIDATION
# ============================================================

def validate_prerequisites():

    global PREVIOUS_RUN_ID

    section("SCRIPT 32 PREREQUISITE VALIDATION")

    register_input(
        PREREQUISITE_CERTIFICATE
    )

    certificate = read_json(
        PREREQUISITE_CERTIFICATE
    )

    PREVIOUS_RUN_ID = certificate.get("Run_ID")

    require(
        "Previous run identifier available",
        bool(PREVIOUS_RUN_ID)
    )

    log(f"Previous run ID: {PREVIOUS_RUN_ID}")

    required_flags = [
        "Technical_Validation_Passed",
        "Evidence_Publication_Completed",
        "All_Databases_Unchanged",
        "Ready_For_Script_33A"
    ]

    for flag in required_flags:

        require(
            f"Script 32: {flag}",
            certificate.get(flag) is True
        )

    require(
        "Script 32 has zero critical exceptions",
        certificate.get("Critical_Exceptions") == 0
    )

    assessed = certificate.get(
        "Validation_Controls_Assessed"
    )

    passed = certificate.get(
        "Validation_Controls_Passed"
    )

    failed = certificate.get(
        "Validation_Controls_Failed"
    )

    require(
        "All Script 32 technical controls passed",
        type(assessed) is int
        and assessed > 0
        and assessed == passed
        and failed == 0
    )

    prerequisite_rows = []

    for register_name in (
        "Input_Evidence_SHA256",
        "Validation_Report_SHA256"
    ):

        register = certificate.get(register_name)

        require(
            f"Historical checksum register available: "
            f"{register_name}",
            isinstance(register, dict)
            and bool(register)
        )

        for reference, expected_hash in register.items():

            require(
                f"Valid historical checksum: {reference}",
                isinstance(expected_hash, str)
                and len(expected_hash) == 64
                and all(
                    character in "0123456789abcdefABCDEF"
                    for character in expected_hash
                )
            )

            path = resolve_evidence_path(reference)

            actual_hash = register_input(
                path,
                expected_hash
            )

            prerequisite_rows.append({
                "Previous_Run_ID": PREVIOUS_RUN_ID,
                "Evidence_Register": register_name,
                "Evidence_File": path.name,
                "Evidence_Path": str(path),
                "Expected_SHA256": expected_hash.upper(),
                "Actual_SHA256": actual_hash,
                "Status": "PASS"
            })

    contract_hash = certificate.get(
        "Implementation_Contract_Document_SHA256"
    )

    if not contract_hash:

        contract_hash = certificate.get(
            "Implementation_Contract_SHA256"
        )

    if contract_hash:

        register_input(
            IMPLEMENTATION_CONTRACT,
            contract_hash
        )

    else:

        require(
            "Implementation contract covered by certified evidence",
            IMPLEMENTATION_CONTRACT.resolve()
            in INPUT_HASHES
        )

    for path in (
        VIEW_SPECIFICATION_FILE,
        VIEW_DEPENDENCY_FILE,
        AGGREGATION_FILE
    ):

        require(
            f"Required implementation evidence certified: "
            f"{path.name}",
            path.resolve() in INPUT_HASHES
        )

    expected_hashes = certificate.get(
        "Database_SHA256_After"
    )

    require(
        "Historical database checksum register available",
        isinstance(expected_hashes, dict)
    )

    for name, path in DATABASES.items():

        require(
            f"{name}: historical checksum available",
            name in expected_hashes
        )

        require(
            f"{name}: database exists",
            path.is_file()
        )

        require(
            f"{name}: no SQLite sidecars",
            not sidecars(path)
        )

        actual_hash = sha256(path)

        require(
            f"{name}: certified checksum preserved",
            actual_hash ==
            str(expected_hashes[name]).upper()
        )

        DATABASE_HASHES_BEFORE[name] = actual_hash

    save_report(
        "prerequisites",
        prerequisite_rows
    )

    metric(
        "Previous_Preimplementation_Run_ID",
        PREVIOUS_RUN_ID
    )

    metric(
        "Historical_Evidence_Files_Verified",
        len(INPUT_HASHES)
    )

    return certificate


# ============================================================
# 7. CONTROLLED DATABASE COPY
# ============================================================

def create_development_candidate():

    section("CONTROLLED DEVELOPMENT DATABASE COPY")

    require(
        "Candidate database does not exist",
        not CANDIDATE_DB.exists()
    )

    source_size = PRODUCTION_DB.stat().st_size

    source_hash = sha256(PRODUCTION_DB)

    require(
        "Production database unchanged before copy",
        source_hash ==
        DATABASE_HASHES_BEFORE["Production"]
    )

    shutil.copy2(
        PRODUCTION_DB,
        CANDIDATE_DB
    )

    candidate_size = CANDIDATE_DB.stat().st_size
    candidate_hash = sha256(CANDIDATE_DB)

    require(
        "Candidate database size reconciled",
        source_size == candidate_size
    )

    require(
        "Candidate database is byte-identical to production",
        candidate_hash == source_hash
    )

    require(
        "Production database unchanged after copy",
        sha256(PRODUCTION_DB) == source_hash
    )

    require(
        "Candidate database has no SQLite sidecars",
        not sidecars(CANDIDATE_DB)
    )

    save_report(
        "copy_register",
        [{
            "Run_ID": RUN_ID,
            "Source_Database": str(PRODUCTION_DB),
            "Candidate_Database": str(CANDIDATE_DB),
            "Target_Database": str(MANUFACTURING_DB),
            "Source_Size_Bytes": source_size,
            "Candidate_Size_Bytes": candidate_size,
            "Source_SHA256": source_hash,
            "Candidate_SHA256": candidate_hash,
            "Byte_Identical": True,
            "Copy_Method": "Verified filesystem copy",
            "Status": "PASS"
        }]
    )

    metric(
        "Development_Database_Size_Bytes",
        candidate_size
    )

    metric(
        "Candidate_Byte_Identical_To_Production",
        True
    )

    return candidate_hash


# ============================================================
# 8. DATABASE INVENTORY UTILITIES
# ============================================================

def schema_inventory(connection):

    return connection.execute("""
        SELECT
            type,
            name,
            tbl_name,
            sql
        FROM sqlite_master
        WHERE name NOT LIKE 'sqlite_%'
        ORDER BY
            type,
            name
    """).fetchall()


def table_names(connection):

    return [
        row[0]
        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """)
    ]


def view_names(connection):

    return [
        row[0]
        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
            ORDER BY name
        """)
    ]


def table_info(connection, table):

    return connection.execute(
        f"PRAGMA table_info("
        f"{quote_identifier(table)})"
    ).fetchall()


def foreign_keys(connection, table):

    return connection.execute(
        f"PRAGMA foreign_key_list("
        f"{quote_identifier(table)})"
    ).fetchall()


def index_inventory(connection, table):

    indexes = connection.execute(
        f"PRAGMA index_list("
        f"{quote_identifier(table)})"
    ).fetchall()

    result = []

    for index in indexes:

        index_name = index[1]

        columns = connection.execute(
            f"PRAGMA index_xinfo("
            f"{quote_identifier(index_name)})"
        ).fetchall()

        result.append(
            (index, columns)
        )

    return result


def count_rows(connection, name):

    return connection.execute(
        f"SELECT COUNT(*) "
        f"FROM {quote_identifier(name)}"
    ).fetchone()[0]


# ============================================================
# 9. DATABASE INTEGRITY VALIDATION
# ============================================================

def validate_integrity(connection, label):

    require(
        f"{label}: read-only query protection enabled",
        connection.execute(
            "PRAGMA query_only"
        ).fetchone()[0] == 1
    )

    integrity = connection.execute(
        "PRAGMA integrity_check"
    ).fetchall()

    require(
        f"{label}: SQLite integrity check passed",
        integrity == [("ok",)]
    )

    violations = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    require(
        f"{label}: no foreign key violations",
        len(violations) == 0
    )


# ============================================================
# 10. TABLE AND SOURCE POPULATION VALIDATION
# ============================================================

def validate_tables(source, candidate):

    section("ENTERPRISE TABLE AND SOURCE VALIDATION")

    source_tables = table_names(source)
    candidate_tables = table_names(candidate)

    require(
        "Production contains 85 database tables",
        len(source_tables) == EXPECTED_TABLES
    )

    require(
        "Candidate table inventory identical to production",
        source_tables == candidate_tables
    )

    require(
        "All three audit tables preserved",
        AUDIT_TABLES.issubset(
            set(candidate_tables)
        )
    )

    business_tables = [
        table
        for table in source_tables
        if table not in AUDIT_TABLES
    ]

    require(
        "82 business tables preserved",
        len(business_tables) ==
        EXPECTED_BUSINESS_TABLES
    )

    rows = []

    business_records = 0
    business_attributes = 0
    manufacturing_records = 0
    primary_key_count = 0
    foreign_key_count = 0
    audit_records = 0

    for table in source_tables:

        source_count = count_rows(
            source,
            table
        )

        candidate_count = count_rows(
            candidate,
            table
        )

        source_columns = table_info(
            source,
            table
        )

        candidate_columns = table_info(
            candidate,
            table
        )

        source_fks = foreign_keys(
            source,
            table
        )

        candidate_fks = foreign_keys(
            candidate,
            table
        )

        require(
            f"{table}: row population preserved",
            source_count == candidate_count
        )

        require(
            f"{table}: complete column metadata preserved",
            source_columns == candidate_columns
        )

        require(
            f"{table}: foreign key metadata preserved",
            source_fks == candidate_fks
        )

        primary_keys = [
            row[1]
            for row in sorted(
                source_columns,
                key=lambda row: row[5]
            )
            if row[5] > 0
        ]

        fk_constraints = len({
            row[0]
            for row in source_fks
        })

        is_business = table not in AUDIT_TABLES

        is_manufacturing = (
            table in EXPECTED_MANUFACTURING_POPULATIONS
        )

        if is_business:

            business_records += candidate_count
            business_attributes += len(candidate_columns)

            require(
                f"{table}: business primary key preserved",
                bool(primary_keys)
            )

            primary_key_count += int(
                bool(primary_keys)
            )

            foreign_key_count += fk_constraints

        else:

            audit_records += candidate_count

        if is_manufacturing:

            require(
                f"{table}: manufacturing benchmark reconciled",
                candidate_count ==
                EXPECTED_MANUFACTURING_POPULATIONS[table]
            )

            manufacturing_records += candidate_count

        rows.append({
            "Table_Name": table,
            "Table_Category":
                "Business" if is_business else "Audit",
            "Manufacturing_Table": is_manufacturing,
            "Production_Rows": source_count,
            "Development_Rows": candidate_count,
            "Row_Difference":
                candidate_count - source_count,
            "Production_Columns": len(source_columns),
            "Development_Columns": len(candidate_columns),
            "Primary_Key_Columns": "|".join(primary_keys),
            "Foreign_Key_Constraints": fk_constraints,
            "Status": "PASS"
        })

    require(
        "Enterprise business records reconciled",
        business_records ==
        EXPECTED_BUSINESS_RECORDS
    )

    require(
        "Enterprise business attributes reconciled",
        business_attributes ==
        EXPECTED_BUSINESS_ATTRIBUTES
    )

    require(
        "Enterprise primary key count reconciled",
        primary_key_count ==
        EXPECTED_PRIMARY_KEYS
    )

    require(
        "Enterprise foreign key count reconciled",
        foreign_key_count ==
        EXPECTED_FOREIGN_KEYS
    )

    require(
        "All 15 manufacturing source tables preserved",
        len(
            set(candidate_tables).intersection(
                EXPECTED_MANUFACTURING_POPULATIONS
            )
        ) == EXPECTED_MANUFACTURING_TABLES
    )

    require(
        "Manufacturing source population reconciled",
        manufacturing_records ==
        EXPECTED_MANUFACTURING_RECORDS
    )

    save_report(
        "table_validation",
        rows
    )

    metric(
        "Enterprise_Tables",
        len(candidate_tables)
    )

    metric(
        "Enterprise_Business_Tables",
        len(business_tables)
    )

    metric(
        "Enterprise_Business_Records",
        business_records
    )

    metric(
        "Enterprise_Business_Attributes",
        business_attributes
    )

    metric(
        "Enterprise_Primary_Keys",
        primary_key_count
    )

    metric(
        "Enterprise_Foreign_Keys",
        foreign_key_count
    )

    metric(
        "Audit_Records_Preserved",
        audit_records
    )

    metric(
        "Manufacturing_Tables",
        EXPECTED_MANUFACTURING_TABLES
    )

    metric(
        "Manufacturing_Records",
        manufacturing_records
    )

    return candidate_tables


# ============================================================
# 11. COMPLETE SCHEMA RECONCILIATION
# ============================================================

def validate_schema(source, candidate, tables):

    section("COMPLETE DATABASE SCHEMA RECONCILIATION")

    source_schema = schema_inventory(source)

    candidate_schema = schema_inventory(candidate)

    require(
        "All explicit database schema objects preserved",
        source_schema == candidate_schema
    )

    rows = []

    for source_object, candidate_object in zip(
        source_schema,
        candidate_schema
    ):

        object_type, name, parent, sql = source_object

        require(
            f"Schema object preserved: {object_type}.{name}",
            source_object == candidate_object
        )

        definition_hash = hashlib.sha256(
            (sql or "").encode("utf-8")
        ).hexdigest().upper()

        rows.append({
            "Object_Type": object_type,
            "Object_Name": name,
            "Parent_Table": parent,
            "Definition_SHA256": definition_hash,
            "Definition_Preserved": True,
            "Status": "PASS"
        })

    index_count = 0

    for table in tables:

        source_indexes = index_inventory(
            source,
            table
        )

        candidate_indexes = index_inventory(
            candidate,
            table
        )

        require(
            f"{table}: index definitions preserved",
            source_indexes == candidate_indexes
        )

        index_count += len(candidate_indexes)

    save_report(
        "schema_validation",
        rows
    )

    metric(
        "Schema_Objects_Preserved",
        len(candidate_schema)
    )

    metric(
        "Table_Index_Entries_Preserved",
        index_count
    )


# ============================================================
# 12. EXISTING ANALYTICAL VIEW PRESERVATION
# ============================================================

def validate_existing_views(source, candidate):

    section("EXISTING ANALYTICAL VIEW PRESERVATION")

    source_views = view_names(source)
    candidate_views = view_names(candidate)

    require(
        "Production contains 48 existing analytical views",
        len(source_views) ==
        EXPECTED_EXISTING_VIEWS
    )

    require(
        "Candidate view inventory identical to production",
        source_views == candidate_views
    )

    require(
        "No manufacturing SQL views created",
        not any(
            name.startswith("vw_mfg_")
            for name in candidate_views
        )
    )

    rows = []
    total_view_rows = 0

    for name in source_views:

        source_definition = source.execute("""
            SELECT sql
            FROM sqlite_master
            WHERE type = 'view'
              AND name = ?
        """, (name,)).fetchone()[0]

        candidate_definition = candidate.execute("""
            SELECT sql
            FROM sqlite_master
            WHERE type = 'view'
              AND name = ?
        """, (name,)).fetchone()[0]

        require(
            f"{name}: SQL definition preserved",
            source_definition ==
            candidate_definition
        )

        source_columns = table_info(
            source,
            name
        )

        candidate_columns = table_info(
            candidate,
            name
        )

        require(
            f"{name}: output column metadata preserved",
            source_columns == candidate_columns
        )

        source_count = count_rows(
            source,
            name
        )

        candidate_count = count_rows(
            candidate,
            name
        )

        require(
            f"{name}: analytical row count preserved",
            source_count == candidate_count
        )

        total_view_rows += candidate_count

        rows.append({
            "View_Name": name,
            "Production_Rows": source_count,
            "Development_Rows": candidate_count,
            "Row_Difference":
                candidate_count - source_count,
            "Output_Columns": len(candidate_columns),
            "SQL_Definition_SHA256":
                hashlib.sha256(
                    source_definition.encode("utf-8")
                ).hexdigest().upper(),
            "Definition_Preserved": True,
            "Column_Metadata_Preserved": True,
            "Status": "PASS"
        })

    require(
        "Existing analytical view population reconciled",
        total_view_rows == 1449926
    )

    save_report(
        "view_validation",
        rows
    )

    metric(
        "Existing_SQL_Views_Preserved",
        len(candidate_views)
    )

    metric(
        "Existing_Analytical_View_Rows_Preserved",
        total_view_rows
    )

    return candidate_views


# ============================================================
# 13. MANUFACTURING IMPLEMENTATION PLAN
# ============================================================

def validate_view_plan(tables, existing_views):

    section("MANUFACTURING SQL IMPLEMENTATION PLAN")

    specifications = read_csv(
        VIEW_SPECIFICATION_FILE
    )

    dependencies = read_csv(
        VIEW_DEPENDENCY_FILE
    )

    aggregation_standards = read_csv(
        AGGREGATION_FILE
    )

    require(
        "24 proposed manufacturing specifications available",
        len(specifications) ==
        EXPECTED_PROPOSED_VIEWS
    )

    require(
        "40 proposed manufacturing dependencies available",
        len(dependencies) ==
        EXPECTED_DEPENDENCIES
    )

    require(
        "28 manufacturing aggregation standards available",
        len(aggregation_standards) ==
        EXPECTED_AGGREGATION_STANDARDS
    )

    normalized_specs = {}

    for row in specifications:

        name = get_field(
            row,
            [
                "View_Name",
                "SQL_View_Name",
                "Proposed_View"
            ]
        )

        expected_rows = integer_value(
            get_field(
                row,
                [
                    "Expected_Rows",
                    "Expected_Row_Count"
                ]
            )
        )

        require(
            f"{name}: specification name unique",
            name not in normalized_specs
        )

        require(
            f"{name}: approved preimplementation name",
            name in EXPECTED_VIEW_POPULATIONS
        )

        require(
            f"{name}: expected population reconciled",
            expected_rows ==
            EXPECTED_VIEW_POPULATIONS[name]
        )

        normalized_specs[name] = {
            "Original_Specification": row,
            "Expected_Rows": expected_rows
        }

    require(
        "All 24 expected manufacturing view names recovered",
        set(normalized_specs) ==
        set(EXPECTED_VIEW_POPULATIONS)
    )

    require(
        "No manufacturing view name collisions",
        not set(normalized_specs).intersection(
            set(tables) | set(existing_views)
        )
    )

    dependency_pairs = []

    for row in dependencies:

        view = get_field(
            row,
            [
                "View_Name",
                "Dependent_View",
                "Target_View",
                "View"
            ]
        )

        dependency = get_field(
            row,
            [
                "Dependency",
                "Dependency_Name",
                "Dependency_Object",
                "Source_Object",
                "Source_Name",
                "Depends_On",
                "Depends_On_Object",
                "Source_Table_Or_View",
                "Dependency_Table_Or_View"
            ]
        )

        require(
            f"{view}: registered dependent view exists",
            view in normalized_specs
        )

        require(
            f"{view}: dependency object exists: {dependency}",
            dependency in (
                set(tables)
                | set(existing_views)
                | set(normalized_specs)
            )
        )

        dependency_pairs.append(
            (view, dependency)
        )

    require(
        "All 40 dependency pairs are unique",
        len(set(dependency_pairs)) ==
        EXPECTED_DEPENDENCIES
    )

    dependency_map = {
        name: []
        for name in normalized_specs
    }

    for view, dependency in dependency_pairs:

        dependency_map[view].append(
            dependency
        )

    available = set(tables) | set(existing_views)

    remaining = list(normalized_specs)

    ordered = []

    while remaining:

        eligible = [
            name
            for name in remaining
            if set(dependency_map[name]).issubset(
                available
            )
        ]

        require(
            "Dependency graph permits further implementation",
            bool(eligible),
            f"Remaining views: {remaining}"
        )

        for name in eligible:

            ordered.append(name)

            available.add(name)

            remaining.remove(name)

    require(
        "All 24 views topologically ordered",
        len(ordered) ==
        EXPECTED_PROPOSED_VIEWS
    )

    plan = []

    for sequence, name in enumerate(
        ordered,
        start=1
    ):

        specification = normalized_specs[name]

        original = specification[
            "Original_Specification"
        ]

        # Preserve every original specification field.
        # No original analytical grain or key is overwritten.

        plan_row = dict(original)

        plan_row.update({
            "Implementation_Sequence": sequence,
            "View_Name": name,
            "Expected_Rows":
                specification["Expected_Rows"],
            "Validated_Dependencies":
                ";".join(dependency_map[name]),
            "Dependency_Count":
                len(dependency_map[name]),
            "Development_Database":
                MANUFACTURING_DB.name,
            "Implementation_Status":
                "NOT_IMPLEMENTED",
            "Exact_SQL_Expression_Approved":
                False,
            "Business_Metric_Approved":
                False,
            "Preflight_Required":
                True
        })

        plan.append(plan_row)

        log(
            f"{sequence:02d}. {name}: "
            f"{specification['Expected_Rows']:,} "
            f"expected rows"
        )

    expected_total = sum(
        row["Expected_Rows"]
        for row in plan
    )

    require(
        "Expected manufacturing view rows reconciled",
        expected_total ==
        EXPECTED_MANUFACTURING_VIEW_ROWS
    )

    require(
        "Expected enterprise view count reconciled",
        len(existing_views) + len(plan) ==
        EXPECTED_ENTERPRISE_VIEWS
    )

    save_report(
        "view_plan",
        plan
    )

    metric(
        "Proposed_Manufacturing_SQL_Views",
        len(plan)
    )

    metric(
        "Proposed_View_Dependencies",
        len(dependency_pairs)
    )

    metric(
        "Expected_Manufacturing_View_Rows",
        expected_total
    )

    metric(
        "Expected_Enterprise_SQL_Views",
        len(existing_views) + len(plan)
    )

    metric(
        "Manufacturing_Aggregation_Standards",
        len(aggregation_standards)
    )

    return plan


# ============================================================
# 14. BUSINESS GOVERNANCE CONTINUITY
# ============================================================

def preserve_governance():

    section("MANUFACTURING GOVERNANCE CONTINUITY")

    review(
        "Labour-operation relationship",
        "Operation-level labour linkage remains unapproved.",
        "Preserve the 51,114 reported orphan observations "
        "for further relationship investigation."
    )

    review(
        "Unassigned labour",
        "Unassigned labour must remain separately identifiable.",
        "17,742 labour entries were identified as unassigned."
    )

    review(
        "Production date sequence",
        "Invalid production cycle must remain excluded "
        "from eligible cycle-time calculations.",
        "One negative production cycle."
    )

    review(
        "BOM methodology",
        "Standard consumption and scrap-factor formulas "
        "remain unapproved."
    )

    review(
        "Financial integration",
        "Manufacturing cost streams must remain separate "
        "until accounting reconciliation is completed."
    )

    review(
        "KPI continuity",
        "Original and candidate manufacturing KPI identifiers "
        "must remain separately traceable."
    )

    review(
        "Business governance",
        "Reporting currency, variance signs and status "
        "eligibility remain subject to approval."
    )

    review(
        "Implementation preflight",
        "Exact SQL expressions, output columns, nullable "
        "keys and aggregation safety require validation "
        "before manufacturing view implementation."
    )

    metric(
        "Business_Metric_Approval_Completed",
        False
    )

    metric(
        "Manufacturing_KPIs_Certified",
        0
    )

    metric(
        "Original_Enterprise_KPI_Mapping_Approved",
        False
    )

    metric(
        "Enterprise_Reporting_Currency_Confirmed",
        False
    )

    metric(
        "Financial_Integration_Approved",
        False
    )


# ============================================================
# 15. DATABASE AND EVIDENCE PRESERVATION
# ============================================================

def validate_preservation(candidate_hash):

    global PRESERVATION_VERIFIED

    section("DATABASE AND HISTORICAL EVIDENCE PRESERVATION")

    rows = []

    for name, path in DATABASES.items():

        actual_hash = sha256(path)

        expected_hash = DATABASE_HASHES_BEFORE[name]

        require(
            f"{name}: original database unchanged",
            actual_hash == expected_hash
        )

        require(
            f"{name}: no SQLite sidecars created",
            not sidecars(path)
        )

        DATABASE_HASHES_AFTER[name] = actual_hash

        rows.append({
            "Database_Name": name,
            "Database_Path": str(path),
            "SHA256_Before": expected_hash,
            "SHA256_After": actual_hash,
            "Unchanged": True,
            "Status": "PASS"
        })

    require(
        "Candidate database unchanged during validation",
        sha256(CANDIDATE_DB) == candidate_hash
    )

    require(
        "Candidate database remains identical to production",
        sha256(CANDIDATE_DB) ==
        DATABASE_HASHES_BEFORE["Production"]
    )

    require(
        "Candidate database has no SQLite sidecars",
        not sidecars(CANDIDATE_DB)
    )

    for path, expected_hash in INPUT_HASHES.items():

        require(
            f"Historical evidence preserved: {path.name}",
            path.is_file()
            and sha256(path) == expected_hash
        )

    save_report(
        "preservation",
        rows
    )

    PRESERVATION_VERIFIED = True

    metric(
        "Original_Operational_Databases_Preserved",
        len(DATABASE_HASHES_AFTER)
    )

    metric(
        "Historical_Evidence_Files_Preserved",
        len(INPUT_HASHES)
    )


# ============================================================
# 16. EXCLUSIVE FILE PUBLICATION
# ============================================================

def exclusive_copy(source, destination):

    """
    Publish without overwriting an existing file.

    Remove only the file created by this function if the
    copy or subsequent checksum verification fails.
    """

    source = Path(source)
    destination = Path(destination)

    created = False

    try:

        with destination.open("xb") as target:

            created = True

            with source.open("rb") as original:

                shutil.copyfileobj(
                    original,
                    target,
                    length=1024 * 1024
                )

            target.flush()

            os.fsync(target.fileno())

        if sha256(source) != sha256(destination):

            raise RuntimeError(
                f"Publication checksum mismatch: "
                f"{destination}"
            )

    except Exception:

        if created and destination.exists():

            destination.unlink()

        raise


# ============================================================
# 17. SUMMARY AND CERTIFICATE GENERATION
# ============================================================

def create_summary(status):

    passed = sum(
        row["Status"] == "PASS"
        for row in CONTROLS
    )

    failed = sum(
        row["Status"] == "FAIL"
        for row in CONTROLS
    )

    lines = [
        "=" * 78,
        "MANUFACTURING SQL DEVELOPMENT ENVIRONMENT SETUP",
        "STAGE 4.7.5.4 — SCRIPT 33A",
        "=" * 78,
        f"Run ID: {RUN_ID}",
        f"Previous Run ID: {PREVIOUS_RUN_ID}",
        "",
        f"Status: {status}",
        "",
        f"Validation Controls Assessed: {len(CONTROLS)}",
        f"Validation Controls Passed: {passed}",
        f"Validation Controls Failed: {failed}",
        f"Critical Exceptions: {critical_count()}",
        f"Review Exceptions: {review_count()}",
        "",
        "DEVELOPMENT SETUP METRICS",
        "-" * 78
    ]

    for name, value in METRICS.items():

        lines.append(
            f"{name.replace('_', ' ')}: {value}"
        )

    lines.extend([
        "",
        "GOVERNANCE AND REVIEW REGISTER",
        "-" * 78
    ])

    for exception in EXCEPTIONS:

        lines.append(
            f"[{exception['Severity']}] "
            f"{exception['Area']}: "
            f"{exception['Description']}"
        )

        if exception["Details"]:

            lines.append(
                f"    {exception['Details']}"
            )

    successful = status == "PASSED"

    lines.extend([
        "",
        "FINAL TECHNICAL STATUS",
        "-" * 78,
        f"Technical Validation Passed: {successful}",
        f"Stage 4.7.5.4 Technically Completed: {successful}",
        f"Development Database Published: "
        f"{DEVELOPMENT_PUBLISHED}",
        f"Evidence Publication Completed: "
        f"{EVIDENCE_PUBLISHED}",
        f"Original Database Preservation Verified: "
        f"{PRESERVATION_VERIFIED}",
        "Source Data Modifications: 0",
        "Manufacturing SQL Views Created: 0",
        "New Database Foreign Keys Created: 0",
        "Business Metric Approval Completed: False",
        "Original Enterprise KPI Mapping Approved: False",
        "Manufacturing KPIs Certified: 0",
        "Enterprise Reporting Currency Confirmed: False",
        "Financial Integration Approved: False",
        "Unrestricted SQL Implementation Approved: False",
        f"Ready For Script 33B Preflight: {successful}",
        "Ready For Unrestricted View Implementation: False",
        f"Execution Time Seconds: "
        f"{time.perf_counter() - START_TIME:.2f}",
        f"Development Database: {MANUFACTURING_DB}",
        f"Run Archive: {ARCHIVE_DIR}",
        "=" * 78
    ])

    summary = "\n".join(lines) + "\n"

    path = ARCHIVE_DIR / OUTPUTS["summary"]

    path.write_text(
        summary,
        encoding="utf-8"
    )

    REPORTS[path.name] = path

    return summary


def save_control_reports():

    save_report(
        "controls",
        CONTROLS,
        [
            "Control_ID",
            "Control",
            "Status",
            "Details"
        ]
    )

    save_report(
        "exceptions",
        EXCEPTIONS,
        [
            "Severity",
            "Area",
            "Description",
            "Details"
        ]
    )


def create_certificate(status):

    successful = status == "PASSED"

    report_hashes = {
        filename: sha256(path)
        for filename, path in REPORTS.items()
        if path.is_file()
        and filename != OUTPUTS["certificate"]
    }

    certificate = {
        "Run_ID": RUN_ID,

        "Script":
            "33A_manufacturing_development_setup.py",

        "Script_Version": "1.0",

        "Stage": "4.7.5.4",

        "Status": status,

        "Previous_Preimplementation_Run_ID":
            PREVIOUS_RUN_ID,

        "Technical_Validation_Passed":
            successful,

        "Stage_Technically_Completed":
            successful,

        "Evidence_Publication_Completed":
            EVIDENCE_PUBLISHED,

        "Development_Database_Published":
            DEVELOPMENT_PUBLISHED,

        "All_Databases_Unchanged":
            PRESERVATION_VERIFIED,

        "Original_Database_Preservation_Verified":
            PRESERVATION_VERIFIED,

        "Validation_Controls_Assessed":
            len(CONTROLS),

        "Validation_Controls_Passed":
            sum(
                row["Status"] == "PASS"
                for row in CONTROLS
            ),

        "Validation_Controls_Failed":
            sum(
                row["Status"] == "FAIL"
                for row in CONTROLS
            ),

        "Critical_Exceptions":
            critical_count(),

        "Review_Exceptions":
            review_count(),

        "Database_SHA256_Before":
            DATABASE_HASHES_BEFORE,

        "Database_SHA256_After":
            DATABASE_HASHES_AFTER,

        "Manufacturing_Development_Database":
            str(MANUFACTURING_DB),

        "Manufacturing_Development_Database_SHA256":
            sha256(MANUFACTURING_DB)
            if DEVELOPMENT_PUBLISHED
            and MANUFACTURING_DB.is_file()
            else None,

        "Input_Evidence_SHA256": {
            str(path): checksum
            for path, checksum in INPUT_HASHES.items()
        },

        "Validation_Report_SHA256":
            report_hashes,

        "Manufacturing_Development_Metrics":
            METRICS,

        "Source_Data_Modifications": 0,

        "Manufacturing_SQL_Views_Created": 0,

        "New_Database_Foreign_Keys_Created": 0,

        "Business_Metric_Approval_Completed": False,

        "Original_Enterprise_KPI_Mapping_Approved": False,

        "Manufacturing_KPIs_Certified": 0,

        "Enterprise_Reporting_Currency_Confirmed": False,

        "Financial_Integration_Approved": False,

        "Unrestricted_SQL_Implementation_Approved": False,

        "Ready_For_Script_33B":
            successful,

        "Ready_For_Script_33B_Preflight":
            successful,

        "Ready_For_Unrestricted_View_Implementation":
            False,

        "Execution_Time_Seconds":
            round(
                time.perf_counter() - START_TIME,
                2
            ),

        "Run_Archive":
            str(ARCHIVE_DIR)
    }

    path = ARCHIVE_DIR / OUTPUTS["certificate"]

    path.write_text(
        json.dumps(
            certificate,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    return path


# ============================================================
# 18. CONTROLLED DEVELOPMENT PUBLICATION
# ============================================================

def publish_development(candidate_hash):

    global DEVELOPMENT_PUBLISHED
    global EVIDENCE_PUBLISHED

    section("CONTROLLED DEVELOPMENT AND EVIDENCE PUBLICATION")

    require(
        "All assessed technical controls passed",
        all(
            row["Status"] == "PASS"
            for row in CONTROLS
        )
    )

    require(
        "No critical exceptions",
        critical_count() == 0
    )

    require(
        "Original database preservation verified",
        PRESERVATION_VERIFIED
    )

    require(
        "No development database publication collision",
        not MANUFACTURING_DB.exists()
    )

    for filename in OUTPUTS.values():

        require(
            f"No evidence publication collision: {filename}",
            not (VALIDATION_DIR / filename).exists()
        )

    exclusive_copy(
        CANDIDATE_DB,
        MANUFACTURING_DB
    )

    DEVELOPMENT_PUBLISHED = True

    require(
        "Published manufacturing database checksum verified",
        sha256(MANUFACTURING_DB) == candidate_hash
    )

    require(
        "Published development database identical to production",
        sha256(MANUFACTURING_DB) ==
        DATABASE_HASHES_BEFORE["Production"]
    )

    connection = connect_readonly(
        MANUFACTURING_DB
    )

    try:

        validate_integrity(
            connection,
            "Published manufacturing development"
        )

        require(
            "Published development database contains 85 tables",
            len(table_names(connection)) ==
            EXPECTED_TABLES
        )

        require(
            "Published development database contains 48 views",
            len(view_names(connection)) ==
            EXPECTED_EXISTING_VIEWS
        )

    finally:

        connection.close()

    require(
        "Published development database has no sidecars",
        not sidecars(MANUFACTURING_DB)
    )

    for name, path in DATABASES.items():

        require(
            f"{name}: final database checksum preserved",
            sha256(path) ==
            DATABASE_HASHES_BEFORE[name]
        )

        require(
            f"{name}: final SQLite sidecar check passed",
            not sidecars(path)
        )

    for path, expected_hash in INPUT_HASHES.items():

        require(
            f"Final historical evidence preserved: {path.name}",
            sha256(path) == expected_hash
        )

    metric(
        "Manufacturing_Development_Database_Created",
        True
    )

    metric(
        "Manufacturing_Development_Database_SHA256",
        candidate_hash
    )

    metric(
        "Source_Data_Modifications",
        0
    )

    metric(
        "Manufacturing_SQL_Views_Created",
        0
    )

    metric(
        "New_Database_Foreign_Keys_Created",
        0
    )

    save_control_reports()

    # Publish ordinary validation reports first.
    # The final certificate is always published last.

    for filename, path in list(REPORTS.items()):

        destination = VALIDATION_DIR / filename

        exclusive_copy(
            path,
            destination
        )

        PUBLISHED_FILES.append(destination)

    # Finalize the log before calculating its checksum.

    log("Development database publication verified.")
    log("Ordinary validation reports published.")
    log("Preparing final summary and certificate.")

    REPORTS[LOG_FILE.name] = LOG_FILE

    exclusive_copy(
        LOG_FILE,
        VALIDATION_DIR / LOG_FILE.name
    )

    PUBLISHED_FILES.append(
        VALIDATION_DIR / LOG_FILE.name
    )

    EVIDENCE_PUBLISHED = True

    summary = create_summary("PASSED")

    summary_path = (
        ARCHIVE_DIR / OUTPUTS["summary"]
    )

    exclusive_copy(
        summary_path,
        VALIDATION_DIR / summary_path.name
    )

    PUBLISHED_FILES.append(
        VALIDATION_DIR / summary_path.name
    )

    certificate_path = create_certificate("PASSED")

    exclusive_copy(
        certificate_path,
        VALIDATION_DIR / certificate_path.name
    )

    PUBLISHED_FILES.append(
        VALIDATION_DIR / certificate_path.name
    )

    # No further log modifications after certificate hashing.

    print()
    print(summary)

    print(
        "Manufacturing development database "
        "created successfully."
    )

    print(
        "Ready for controlled Script 33B preflight."
    )


# ============================================================
# 19. FAILURE HANDLING AND ROLLBACK
# ============================================================

def handle_failure(error):

    global DEVELOPMENT_PUBLISHED
    global EVIDENCE_PUBLISHED
    global PRESERVATION_VERIFIED

    if not critical_count():

        EXCEPTIONS.append({
            "Severity": "CRITICAL",
            "Area": "Script execution",
            "Description": str(error),
            "Details": traceback.format_exc()
        })

    log()
    log("CRITICAL EXECUTION FAILURE")
    log(traceback.format_exc())

    # Remove only files published by this execution.

    for path in reversed(PUBLISHED_FILES):

        if path.exists():

            path.unlink()

            log(
                f"Rolled back published evidence: "
                f"{path.name}"
            )

    if DEVELOPMENT_PUBLISHED:

        if MANUFACTURING_DB.exists():

            MANUFACTURING_DB.unlink()

            log(
                "Rolled back manufacturing "
                "development database."
            )

        DEVELOPMENT_PUBLISHED = False

    EVIDENCE_PUBLISHED = False

    # Independently reassess preservation where the original
    # database checksums were successfully captured.

    if len(DATABASE_HASHES_BEFORE) == len(DATABASES):

        preservation_results = []

        for name, path in DATABASES.items():

            try:

                actual = sha256(path)

                DATABASE_HASHES_AFTER[name] = actual

                preserved = (
                    actual ==
                    DATABASE_HASHES_BEFORE[name]
                    and not sidecars(path)
                )

                preservation_results.append(preserved)

                log(
                    f"Failure preservation check: "
                    f"{name}: {preserved}"
                )

            except Exception:

                preservation_results.append(False)

        PRESERVATION_VERIFIED = all(
            preservation_results
        )

    else:

        PRESERVATION_VERIFIED = False

        log(
            "Original database preservation could not "
            "be fully assessed."
        )

    save_control_reports()

    REPORTS[LOG_FILE.name] = LOG_FILE

    summary = create_summary("FAILED")

    create_certificate("FAILED")

    print()
    print(summary)

    print(
        "Failed-run evidence retained in:"
    )

    print(ARCHIVE_DIR)

    print(
        "Do not proceed to Script 33B."
    )


# ============================================================
# 20. MAIN EXECUTION
# ============================================================

def main():

    ARCHIVE_DIR.mkdir(
        parents=True,
        exist_ok=False
    )

    section(
        "ENTERPRISE BUSINESS HEALTH INTELLIGENCE"
    )

    log(
        "Stage 4.7.5.4 — Manufacturing Development Setup"
    )

    log("Script: 33A")
    log("Version: 1.0")
    log(f"Run ID: {RUN_ID}")
    log(f"Python version: {sys.version.split()[0]}")
    log(f"SQLite version: {sqlite3.sqlite_version}")
    log(f"Project root: {ROOT}")

    source = None
    candidate = None

    try:

        validate_environment()

        validate_prerequisites()

        candidate_hash = (
            create_development_candidate()
        )

        source = connect_readonly(
            PRODUCTION_DB
        )

        candidate = connect_readonly(
            CANDIDATE_DB
        )

        try:

            section("DATABASE INTEGRITY VALIDATION")

            validate_integrity(
                source,
                "Production"
            )

            validate_integrity(
                candidate,
                "Manufacturing candidate"
            )

            tables = validate_tables(
                source,
                candidate
            )

            validate_schema(
                source,
                candidate,
                tables
            )

            existing_views = (
                validate_existing_views(
                    source,
                    candidate
                )
            )

            validate_view_plan(
                tables,
                existing_views
            )

        finally:

            if candidate is not None:

                candidate.close()

                candidate = None

            if source is not None:

                source.close()

                source = None

        preserve_governance()

        validate_preservation(
            candidate_hash
        )

        publish_development(
            candidate_hash
        )

        return 0

    except Exception as error:

        if candidate is not None:

            candidate.close()

        if source is not None:

            source.close()

        handle_failure(error)

        return 1


if __name__ == "__main__":

    sys.exit(main())
