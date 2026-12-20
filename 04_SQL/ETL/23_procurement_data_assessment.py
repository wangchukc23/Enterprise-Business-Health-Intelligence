"""
Enterprise Business Health Intelligence
Stage 4.7.4.1: Procurement and Accounts Payable Data Assessment

Script: 23_procurement_data_assessment.py
Version: 1.0

Purpose:
    Assess procurement source tables, attributes, relationships,
    transaction coverage, numerical precision, temporal coverage,
    and candidate KPI feasibility.

Database policy:
    Production SQLite database is accessed in read-only mode.

Governance policy:
    Technical assessment does not constitute business KPI approval.
"""

from pathlib import Path
from datetime import datetime, date
from decimal import Decimal, InvalidOperation, localcontext
from collections import Counter
import csv
import hashlib
import json
import shutil
import sqlite3
import sys
import time
import traceback


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

PROJECT = "Enterprise Business Health Intelligence"
STAGE = "4.7.4.1"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DATABASE = (
    ROOT
    / "04_SQL"
    / "Database"
    / "enterprise_business_health.db"
)

VALIDATION = ROOT / "04_SQL" / "Validation"
DOCUMENTATION = ROOT / "09_Documentation"

ARCHIVE_ROOT = (
    ROOT
    / "04_SQL"
    / "Database"
    / "Backups"
    / "Procurement_Assessment_Runs"
)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

RUN_DIRECTORY = ARCHIVE_ROOT / RUN_ID

EXPECTED_DATABASE_HASH = (
    "A5E569601036852E665055562091165D84"
    "D2B1209F49572C193BE2F50CB64264"
)

PREVIOUS_CERTIFICATE = (
    VALIDATION / "276_sales_final_certificate.json"
)

TYPE_MAPPING = (
    VALIDATION / "06_sqlite_column_type_mapping.csv"
)

SCHEMA_INVENTORY = (
    VALIDATION / "05_enterprise_schema_inventory.csv"
)

FK_REGISTER = (
    VALIDATION / "07_generated_foreign_key_register.csv"
)

EXPECTED_BUSINESS_TABLES = 82
EXPECTED_BUSINESS_RECORDS = 2270230
EXPECTED_BUSINESS_ATTRIBUTES = 922
EXPECTED_FOREIGN_KEYS = 98

EXPECTED_PROCUREMENT_TABLES = 9
EXPECTED_PROCUREMENT_RECORDS = 247407
EXPECTED_PROCUREMENT_ATTRIBUTES = 95

START_TIME = time.perf_counter()


# ============================================================
# 2. PROCUREMENT TABLE CONFIGURATION
# ============================================================

PROCUREMENT_TABLES = {
    "Supplier": {
        "Primary_Key": "SupplierID",
        "Business_Purpose": "Supplier master management"
    },
    "PurchaseRequisition": {
        "Primary_Key": "RequisitionID",
        "Business_Purpose": "Internal purchasing requirements"
    },
    "PurchaseOrder": {
        "Primary_Key": "PurchaseOrderID",
        "Business_Purpose": "Supplier purchasing commitments"
    },
    "PurchaseOrderLine": {
        "Primary_Key": "POLineID",
        "Business_Purpose": "Item-level purchasing activity"
    },
    "GoodsReceipt": {
        "Primary_Key": "GoodsReceiptID",
        "Business_Purpose": "Supplier delivery documentation"
    },
    "GoodsReceiptLine": {
        "Primary_Key": "GoodsReceiptLineID",
        "Business_Purpose": "Received item quantities"
    },
    "PurchaseInvoice": {
        "Primary_Key": "PurchaseInvoiceID",
        "Business_Purpose": "Supplier invoicing and liabilities"
    },
    "PurchaseInvoiceLine": {
        "Primary_Key": "PILineID",
        "Business_Purpose": "Item-level supplier invoice details"
    },
    "DisbursementPayment": {
        "Primary_Key": "DisbursementID",
        "Business_Purpose": "Supplier payment settlement"
    }
}

EXPECTED_AUDIT_TABLES = {
    "audit_project_metadata",
    "audit_data_loading",
    "audit_database_validation"
}


# ============================================================
# 3. OUTPUT FILE CONFIGURATION
# ============================================================

OUTPUT_FILES = {
    "tables": "278_procurement_table_assessment.csv",
    "attributes": "279_procurement_attribute_assessment.csv",
    "keys": "280_procurement_primary_key_assessment.csv",
    "relationships": "281_procurement_relationship_assessment.csv",
    "numeric": "282_procurement_numeric_assessment.csv",
    "temporal": "283_procurement_temporal_assessment.csv",
    "categorical": "284_procurement_categorical_profile.csv",
    "process": "285_procurement_process_linkage.csv",
    "integration": "286_procurement_cross_department_integration.csv",
    "kpis": "287_procurement_kpi_feasibility.csv",
    "reviews": "288_procurement_review_register.csv",
    "controls": "289_procurement_validation_controls.csv",
    "exceptions": "290_procurement_validation_exceptions.csv",
    "summary": "291_procurement_assessment_summary.txt",
    "certificate": "292_procurement_assessment_certificate.json",
    "log": "293_procurement_assessment_execution.log"
}

MODEL_DOCUMENT = (
    DOCUMENTATION / "Procurement_Data_Assessment.md"
)


# ============================================================
# 4. RESULT CONTAINERS
# ============================================================

table_results = []
attribute_results = []
key_results = []
relationship_results = []
numeric_results = []
temporal_results = []
categorical_results = []
process_results = []
integration_results = []
kpi_results = []
review_results = []
controls = []
exceptions = []

table_metadata = {}
column_metadata = {}
table_counts = {}
all_foreign_keys = []

connection = None
database_hash_before = None
database_hash_after = None
previous_run_id = None

technical_passed = False
publication_completed = False


# ============================================================
# 5. GENERAL UTILITIES
# ============================================================

def sha256_file(path):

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


def read_csv(path):

    with Path(path).open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise RuntimeError(
                f"Missing CSV header: {path}"
            )

        return list(reader)


def read_json(path):

    return json.loads(
        Path(path).read_text(encoding="utf-8-sig")
    )


def write_csv(path, rows, fieldnames):

    with Path(path).open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
            extrasaction="raise"
        )

        writer.writeheader()
        writer.writerows(rows)


def write_json(path, data):

    Path(path).write_text(
        json.dumps(
            data,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )


def is_missing(value):

    return (
        value is None
        or (
            isinstance(value, str)
            and not value.strip()
        )
    )


def log(message):

    timestamp = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    line = f"[{timestamp}] {message}"

    print(line, flush=True)

    if RUN_DIRECTORY.exists():

        with (
            RUN_DIRECTORY / OUTPUT_FILES["log"]
        ).open("a", encoding="utf-8") as file:

            file.write(line + "\n")


def heading(title):

    log("=" * 78)
    log(title)
    log("=" * 78)


def require(control, condition, details=""):

    passed = bool(condition)

    controls.append({
        "Run_ID": RUN_ID,
        "Control": control,
        "Status": "PASS" if passed else "FAIL",
        "Details": str(details)
    })

    log(
        f"{'PASS' if passed else 'FAIL'}: "
        f"{control}"
    )

    if not passed:

        exceptions.append({
            "Run_ID": RUN_ID,
            "Severity": "CRITICAL",
            "Category": "Validation control",
            "Description": control,
            "Details": str(details)
        })

        raise RuntimeError(
            f"Validation failed: {control}. {details}"
        )


def add_review(category, table, description, action):

    review_results.append({
        "Run_ID": RUN_ID,
        "Review_ID": f"PRC-R{len(review_results) + 1:03d}",
        "Category": category,
        "Table_Name": table,
        "Description": description,
        "Required_Action": action,
        "Status": "OPEN"
    })


def fetch_scalar(sql, parameters=()):

    return connection.execute(
        sql,
        parameters
    ).fetchone()[0]


def fetch_rows(sql, parameters=()):

    return connection.execute(
        sql,
        parameters
    ).fetchall()


def get_table_columns(table):

    return {
        row["name"]: dict(row)
        for row in connection.execute(
            f"PRAGMA table_info({quote_identifier(table)})"
        )
    }


def get_column_values(table, column):

    sql = (
        f"SELECT {quote_identifier(column)} "
        f"FROM {quote_identifier(table)}"
    )

    return [
        row[0]
        for row in connection.execute(sql)
    ]


# ============================================================
# 6. PREVIOUS EVIDENCE VALIDATION
# ============================================================

def verify_previous_evidence():

    global previous_run_id

    heading("PREVIOUS CERTIFICATION VERIFICATION")

    certificate = read_json(PREVIOUS_CERTIFICATE)

    previous_run_id = certificate.get("Run_ID")

    require(
        "Previous sales certificate has a run identifier",
        bool(previous_run_id)
    )

    require(
        "Previous sales certificate status is successful",
        str(
            certificate.get("Status", "")
        ).upper().startswith("PASSED")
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
        "Previous sales control counts are valid",
        isinstance(assessed, int)
        and assessed > 0
        and assessed == passed
        and failed == 0
    )

    require(
        "Previous sales certification has no critical exceptions",
        certificate.get("Critical_Exceptions") == 0
    )

    require(
        "Previous sales certification preserved production",
        certificate.get("Production_Unchanged") is True
    )

    previous_hash = certificate.get(
        "Production_SHA256_After"
    )

    require(
        "Previous sales database checksum agrees with baseline",
        str(previous_hash).upper()
        == EXPECTED_DATABASE_HASH
    )

    # Discover checksum registers without assuming
    # one historical register name.

    report_registers = [
        (key, value)
        for key, value in certificate.items()
        if isinstance(value, dict)
        and "SHA256" in key.upper()
        and "REPORT" in key.upper()
    ]

    require(
        "Previous certification contains report checksum evidence",
        bool(report_registers)
    )

    verified_reports = 0

    for register_name, register in report_registers:

        require(
            f"{register_name}: nonempty checksum register",
            bool(register)
        )

        for filename, expected_hash in register.items():

            filename = str(filename).replace("\\", "/")

            path = VALIDATION / Path(filename).name

            require(
                f"Previous evidence exists: {path.name}",
                path.is_file()
            )

            require(
                f"Previous evidence checksum: {path.name}",
                sha256_file(path)
                == str(expected_hash).upper()
            )

            verified_reports += 1

    log(
        f"Previous certification reports verified: "
        f"{verified_reports}"
    )

    # Verify historical control report schema explicitly.

    previous_controls_path = (
        VALIDATION
        / "273_sales_final_validation_controls.csv"
    )

    require(
        "Previous sales control report exists",
        previous_controls_path.is_file()
    )

    historical_controls = read_csv(
        previous_controls_path
    )

    require(
        "Previous sales control report is nonempty",
        bool(historical_controls)
    )

    require(
        "Previous sales control report schema is valid",
        all(
            {"Run_ID", "Control", "Status"}
            <= set(row)
            for row in historical_controls
        )
    )

    require(
        "Previous sales control report count reconciles",
        len(historical_controls) == assessed
    )

    require(
        "All previous sales controls passed",
        all(
            row["Status"].strip().upper() == "PASS"
            for row in historical_controls
        )
    )

    require(
        "Previous sales control run lineage reconciles",
        all(
            row["Run_ID"] == previous_run_id
            for row in historical_controls
        )
    )


# ============================================================
# 7. PREREQUISITE VALIDATION
# ============================================================

def validate_prerequisites():

    global database_hash_before

    heading("PREREQUISITE VALIDATION")

    for path in [
        ROOT,
        DATABASE,
        VALIDATION,
        PREVIOUS_CERTIFICATE,
        TYPE_MAPPING,
        SCHEMA_INVENTORY,
        FK_REGISTER
    ]:

        require(
            f"Required path exists: {path.name}",
            path.exists()
        )

    database_hash_before = sha256_file(DATABASE)

    require(
        "Production database matches certified baseline",
        database_hash_before == EXPECTED_DATABASE_HASH
    )

    for suffix in ["-wal", "-journal", "-shm"]:

        sidecar = Path(str(DATABASE) + suffix)

        require(
            f"No active SQLite sidecar: {suffix}",
            not sidecar.exists()
        )

    verify_previous_evidence()


# ============================================================
# 8. DATABASE CONNECTION AND ENTERPRISE BASELINE
# ============================================================

def open_database():

    global connection

    heading("READ-ONLY DATABASE CONNECTION")

    database_uri = (
        DATABASE.resolve().as_uri() + "?mode=ro"
    )

    connection = sqlite3.connect(
        database_uri,
        uri=True,
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA foreign_keys = ON")

    require(
        "SQLite query-only mode enabled",
        fetch_scalar("PRAGMA query_only") == 1
    )

    require(
        "SQLite foreign key checking enabled",
        fetch_scalar("PRAGMA foreign_keys") == 1
    )

    integrity = fetch_rows("PRAGMA integrity_check")

    require(
        "SQLite database integrity",
        len(integrity) == 1
        and integrity[0][0] == "ok"
    )

    require(
        "No enforced foreign key violations",
        len(fetch_rows("PRAGMA foreign_key_check")) == 0
    )


def assess_enterprise_baseline():

    heading("ENTERPRISE BASELINE VERIFICATION")

    database_tables = {
        row["name"]
        for row in fetch_rows(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            """
        )
    }

    require(
        "All audit tables are preserved",
        EXPECTED_AUDIT_TABLES <= database_tables
    )

    business_tables = (
        database_tables - EXPECTED_AUDIT_TABLES
    )

    require(
        "Enterprise business table count",
        len(business_tables)
        == EXPECTED_BUSINESS_TABLES
    )

    require(
        "All procurement tables exist",
        set(PROCUREMENT_TABLES) <= business_tables
    )

    inventory = read_csv(SCHEMA_INVENTORY)

    require(
        "Schema inventory is nonempty",
        bool(inventory)
    )

    require(
        "Schema inventory contains required columns",
        all(
            {
                "Table_Name",
                "Expected_Records",
                "Column_Count",
                "Business_Process"
            } <= set(row)
            for row in inventory
        )
    )

    inventory_map = {
        row["Table_Name"]: row
        for row in inventory
    }

    require(
        "Schema inventory table identifiers are unique",
        len(inventory_map) == len(inventory)
    )

    require(
        "Schema inventory matches business tables",
        set(inventory_map) == business_tables
    )

    total_records = 0
    total_attributes = 0
    total_primary_keys = 0

    for table in sorted(business_tables):

        count = fetch_scalar(
            f"SELECT COUNT(*) "
            f"FROM {quote_identifier(table)}"
        )

        columns = get_table_columns(table)

        table_counts[table] = count
        table_metadata[table] = columns

        total_records += count
        total_attributes += len(columns)

        primary_keys = [
            name
            for name, metadata in columns.items()
            if metadata["pk"] > 0
        ]

        if primary_keys:
            total_primary_keys += 1

        require(
            f"{table}: source record count",
            count == int(
                inventory_map[table]["Expected_Records"]
            )
        )

        require(
            f"{table}: source attribute count",
            len(columns) == int(
                inventory_map[table]["Column_Count"]
            )
        )

        for foreign_key in fetch_rows(
            f"PRAGMA foreign_key_list("
            f"{quote_identifier(table)})"
        ):

            all_foreign_keys.append({
                "Child_Table": table,
                "Foreign_Key": foreign_key["from"],
                "Parent_Table": foreign_key["table"],
                "Parent_Key": foreign_key["to"],
                "On_Update": foreign_key["on_update"],
                "On_Delete": foreign_key["on_delete"],
                "Constraint_ID": foreign_key["id"],
                "Sequence": foreign_key["seq"]
            })

    require(
        "Enterprise record count",
        total_records == EXPECTED_BUSINESS_RECORDS
    )

    require(
        "Enterprise attribute count",
        total_attributes == EXPECTED_BUSINESS_ATTRIBUTES
    )

    require(
        "Enterprise primary key table count",
        total_primary_keys == EXPECTED_BUSINESS_TABLES
    )

    require(
        "Enterprise enforced foreign key count",
        len(all_foreign_keys) == EXPECTED_FOREIGN_KEYS
    )

    # Verify declared foreign key register.

    register = read_csv(FK_REGISTER)

    required_columns = {
        "Parent_Table",
        "Parent_Key",
        "Child_Table",
        "Foreign_Key"
    }

    require(
        "Foreign key register schema",
        bool(register)
        and all(
            required_columns <= set(row)
            for row in register
        )
    )

    expected_relationships = {
        (
            row["Parent_Table"],
            row["Parent_Key"],
            row["Child_Table"],
            row["Foreign_Key"]
        )
        for row in register
    }

    actual_relationships = {
        (
            row["Parent_Table"],
            row["Parent_Key"],
            row["Child_Table"],
            row["Foreign_Key"]
        )
        for row in all_foreign_keys
    }

    require(
        "Foreign key register matches implemented schema",
        expected_relationships == actual_relationships
        and len(register) == len(all_foreign_keys)
    )

    views = [
        row["name"]
        for row in fetch_rows(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
            """
        )
    ]

    finance_views = [
        view for view in views
        if view.startswith("vw_fin_")
    ]

    sales_views = [
        view for view in views
        if view.startswith("vw_sales_")
    ]

    require(
        "Eight Finance analytical views preserved",
        len(finance_views) == 8
    )

    require(
        "Twenty Sales analytical views preserved",
        len(sales_views) == 20
    )

    require(
        "Total procurement record count",
        sum(
            table_counts[table]
            for table in PROCUREMENT_TABLES
        ) == EXPECTED_PROCUREMENT_RECORDS
    )

    require(
        "Total procurement attribute count",
        sum(
            len(table_metadata[table])
            for table in PROCUREMENT_TABLES
        ) == EXPECTED_PROCUREMENT_ATTRIBUTES
    )

    return inventory_map


# ============================================================
# 9. SOURCE TYPE MAPPING
# ============================================================

def load_type_mapping():

    heading("SOURCE TYPE MAPPING")

    rows = read_csv(TYPE_MAPPING)

    required_columns = {
        "Table_Name",
        "Column_Name",
        "Validated_Source_Type",
        "SQLite_Type"
    }

    require(
        "Source type mapping schema is valid",
        bool(rows)
        and all(
            required_columns <= set(row)
            for row in rows
        )
    )

    mapping = {
        (
            row["Table_Name"],
            row["Column_Name"]
        ): row
        for row in rows
    }

    require(
        "Source type mapping keys are unique",
        len(mapping) == len(rows)
    )

    require(
        "Source type mapping covers enterprise attributes",
        len(mapping) == EXPECTED_BUSINESS_ATTRIBUTES
    )

    for table in PROCUREMENT_TABLES:

        for column in table_metadata[table]:

            key = (table, column)

            require(
                f"{table}.{column}: source type available",
                key in mapping
            )

            metadata = mapping[key]

            require(
                f"{table}.{column}: SQLite type reconciles",
                str(
                    metadata["SQLite_Type"]
                ).upper()
                == str(
                    table_metadata[table][column]["type"]
                ).upper()
            )

            column_metadata[key] = metadata

    return mapping


# ============================================================
# 10. PROCUREMENT TABLE AND ATTRIBUTE ASSESSMENT
# ============================================================

def classify_attribute(table, column, source_type):

    name = column.lower()
    source_type = source_type.upper()

    if table_metadata[table][column]["pk"] > 0:
        return "Primary key"

    if any(
        row["Child_Table"] == table
        and row["Foreign_Key"] == column
        for row in all_foreign_keys
    ):
        return "Declared foreign key"

    if (
        name.endswith("id")
        or name.endswith("number")
        or name.endswith("code")
    ):
        return "Identifier or reference"

    if source_type.startswith(
        ("DATE", "TIMESTAMP", "DATETIME")
    ):
        return "Temporal attribute"

    if source_type.startswith(
        ("DECIMAL", "NUMERIC", "BIGINT", "INTEGER")
    ):

        if any(
            token in name
            for token in [
                "amount", "cost", "price",
                "total", "tax", "freight",
                "balance", "payment"
            ]
        ):
            return "Potential monetary measure"

        if any(
            token in name
            for token in ["quantity", "qty"]
        ):
            return "Potential quantity measure"

        return "Potential numerical measure"

    if any(
        token in name
        for token in [
            "status", "type", "category",
            "method", "currency", "terms"
        ]
    ):
        return "Potential categorical attribute"

    return "Descriptive attribute"


def assess_procurement_tables(inventory_map):

    heading("PROCUREMENT TABLE AND ATTRIBUTE ASSESSMENT")

    for table, configuration in PROCUREMENT_TABLES.items():

        log(f"Assessing table: {table}")

        columns = table_metadata[table]
        record_count = table_counts[table]

        actual_primary_keys = [
            name
            for name, metadata in columns.items()
            if metadata["pk"] > 0
        ]

        require(
            f"{table}: expected primary key",
            actual_primary_keys
            == [configuration["Primary_Key"]],
            f"Observed: {actual_primary_keys}"
        )

        missing_cells = 0
        empty_columns = 0

        for column, metadata in columns.items():

            values = get_column_values(table, column)

            null_count = sum(
                value is None
                for value in values
            )

            blank_count = sum(
                isinstance(value, str)
                and not value.strip()
                for value in values
            )

            populated = [
                value
                for value in values
                if not is_missing(value)
            ]

            missing_count = null_count + blank_count

            missing_cells += missing_count

            entirely_empty = len(populated) == 0

            if entirely_empty:
                empty_columns += 1

            source_type = column_metadata[
                (table, column)
            ]["Validated_Source_Type"]

            analytical_role = classify_attribute(
                table,
                column,
                source_type
            )

            attribute_results.append({
                "Run_ID": RUN_ID,
                "Table_Name": table,
                "Column_Name": column,
                "Business_Process": inventory_map[
                    table
                ]["Business_Process"],
                "Column_Position": metadata["cid"] + 1,
                "Validated_Source_Type": source_type,
                "SQLite_Storage_Type": metadata["type"],
                "Primary_Key": metadata["pk"] > 0,
                "Declared_Foreign_Key": any(
                    row["Child_Table"] == table
                    and row["Foreign_Key"] == column
                    for row in all_foreign_keys
                ),
                "Record_Count": record_count,
                "Null_Records": null_count,
                "Blank_Text_Records": blank_count,
                "Missing_Records": missing_count,
                "Missing_Percentage": round(
                    missing_count / record_count * 100,
                    6
                ) if record_count else 0,
                "Populated_Records": len(populated),
                "Distinct_Populated_Values": len(
                    set(populated)
                ),
                "Entirely_Empty": entirely_empty,
                "Proposed_Analytical_Role": analytical_role,
                "Business_Semantics_Approved": False
            })

            require(
                f"{table}.{column}: attribute coverage",
                len(values) == record_count
                and len(populated) + missing_count
                == record_count
            )

            if entirely_empty:

                add_review(
                    "Missing information",
                    table,
                    f"Attribute {column} is entirely empty.",
                    "Exclude from KPI calculations unless "
                    "additional source information is available."
                )

        total_cells = record_count * len(columns)

        table_results.append({
            "Run_ID": RUN_ID,
            "Table_Name": table,
            "Business_Process": inventory_map[
                table
            ]["Business_Process"],
            "Business_Purpose": configuration[
                "Business_Purpose"
            ],
            "Record_Count": record_count,
            "Column_Count": len(columns),
            "Primary_Key": configuration["Primary_Key"],
            "Total_Cells": total_cells,
            "Missing_Cells": missing_cells,
            "Missing_Percentage": round(
                missing_cells / total_cells * 100,
                6
            ) if total_cells else 0,
            "Entirely_Empty_Columns": empty_columns,
            "Technical_Status": "ASSESSED",
            "Business_Approved": False
        })

    require(
        "All nine procurement tables assessed",
        len(table_results) == 9
    )

    require(
        "All procurement attributes assessed",
        len(attribute_results)
        == EXPECTED_PROCUREMENT_ATTRIBUTES
    )


# ============================================================
# 11. PRIMARY KEY VALIDATION
# ============================================================

def assess_primary_keys():

    heading("PROCUREMENT PRIMARY KEY VALIDATION")

    for table, configuration in PROCUREMENT_TABLES.items():

        primary_key = configuration["Primary_Key"]

        values = get_column_values(
            table,
            primary_key
        )

        populated = [
            value
            for value in values
            if not is_missing(value)
        ]

        missing = len(values) - len(populated)

        duplicates = (
            len(populated) - len(set(populated))
        )

        valid = missing == 0 and duplicates == 0

        key_results.append({
            "Run_ID": RUN_ID,
            "Table_Name": table,
            "Primary_Key": primary_key,
            "Record_Count": len(values),
            "Distinct_Populated_Keys": len(set(populated)),
            "Missing_Keys": missing,
            "Duplicate_Keys": duplicates,
            "Primary_Key_Valid": valid
        })

        require(
            f"{table}: primary key integrity",
            valid
        )


# ============================================================
# 12. RELATIONSHIP AND CROSS-DEPARTMENT ASSESSMENT
# ============================================================

def assess_relationships(inventory_map):

    heading("PROCUREMENT RELATIONSHIP ASSESSMENT")

    for relationship in all_foreign_keys:

        parent = relationship["Parent_Table"]
        parent_key = relationship["Parent_Key"]

        child = relationship["Child_Table"]
        child_key = relationship["Foreign_Key"]

        if (
            parent not in PROCUREMENT_TABLES
            and child not in PROCUREMENT_TABLES
        ):
            continue

        parent_values = get_column_values(
            parent,
            parent_key
        )

        parent_set = {
            value
            for value in parent_values
            if not is_missing(value)
        }

        child_values = get_column_values(
            child,
            child_key
        )

        populated = [
            value
            for value in child_values
            if not is_missing(value)
        ]

        missing = len(child_values) - len(populated)

        matched = sum(
            value in parent_set
            for value in populated
        )

        orphans = len(populated) - matched

        child_frequency = Counter(populated)

        maximum_children = max(
            child_frequency.values(),
            default=0
        )

        scope = (
            "Internal procurement"
            if parent in PROCUREMENT_TABLES
            and child in PROCUREMENT_TABLES
            else "Cross-department"
        )

        result = {
            "Run_ID": RUN_ID,
            "Parent_Table": parent,
            "Parent_Key": parent_key,
            "Child_Table": child,
            "Foreign_Key": child_key,
            "Relationship_Scope": scope,
            "Parent_Records": len(parent_values),
            "Child_Records": len(child_values),
            "Populated_Child_Keys": len(populated),
            "Missing_Child_Keys": missing,
            "Matched_Child_Keys": matched,
            "Orphan_Records": orphans,
            "Maximum_Children_Per_Parent": maximum_children,
            "Observed_Cardinality": (
                "One-to-many"
                if maximum_children > 1
                else "At most one observed child per parent"
            ),
            "Database_Enforced": True,
            "Business_Semantics_Approved": False
        }

        relationship_results.append(result)

        require(
            f"{child}.{child_key}: parent key uniqueness",
            len(parent_values) == len(parent_set)
        )

        require(
            f"{child}.{child_key}: relationship integrity",
            orphans == 0
        )

        require(
            f"{child}.{child_key}: relationship counts reconcile",
            matched + missing + orphans
            == len(child_values)
        )

        if scope == "Cross-department":

            integration_results.append({
                "Run_ID": RUN_ID,
                "Parent_Table": parent,
                "Parent_Business_Process": inventory_map[
                    parent
                ]["Business_Process"],
                "Parent_Key": parent_key,
                "Child_Table": child,
                "Child_Business_Process": inventory_map[
                    child
                ]["Business_Process"],
                "Foreign_Key": child_key,
                "Matched_Records": matched,
                "Orphan_Records": orphans,
                "Integration_Status": "TECHNICALLY VALIDATED",
                "Business_Approved": False
            })

    require(
        "Procurement relationship assessment is nonempty",
        bool(relationship_results)
    )


# ============================================================
# 13. EXACT NUMERICAL PROFILING
# ============================================================

def assess_numeric_attributes():

    heading("PROCUREMENT NUMERICAL PRECISION ASSESSMENT")

    numeric_prefixes = (
        "DECIMAL",
        "NUMERIC",
        "BIGINT",
        "INTEGER",
        "SMALLINT",
        "REAL",
        "FLOAT",
        "DOUBLE"
    )

    for attribute in attribute_results:

        table = attribute["Table_Name"]
        column = attribute["Column_Name"]

        source_type = str(
            attribute["Validated_Source_Type"]
        ).upper()

        if not source_type.startswith(numeric_prefixes):
            continue

        raw_values = get_column_values(table, column)

        decimals = []
        invalid = 0

        for value in raw_values:

            if is_missing(value):
                continue

            try:

                number = Decimal(str(value))

                if not number.is_finite():
                    raise InvalidOperation

                decimals.append(number)

            except (
                InvalidOperation,
                ValueError,
                TypeError
            ):

                invalid += 1

        with localcontext() as context:

            context.prec = 100

            total = sum(
                decimals,
                Decimal("0")
            )

            maximum_scale = max(
                (
                    max(
                        0,
                        -number.as_tuple().exponent
                    )
                    for number in decimals
                ),
                default=0
            )

            exact_minor_compatible = sum(
                number * 100
                == (number * 100).to_integral_value()
                and abs(number * 100)
                <= 9223372036854775807
                for number in decimals
            )

            minimum = min(
                decimals,
                default=None
            )

            maximum = max(
                decimals,
                default=None
            )

        monetary_candidate = (
            attribute["Proposed_Analytical_Role"]
            == "Potential monetary measure"
        )

        numeric_results.append({
            "Run_ID": RUN_ID,
            "Table_Name": table,
            "Column_Name": column,
            "Validated_Source_Type": source_type,
            "Potential_Monetary_Measure": monetary_candidate,
            "Populated_Records": len(decimals),
            "Invalid_Numeric_Records": invalid,
            "Negative_Records": sum(
                number < 0
                for number in decimals
            ),
            "Zero_Records": sum(
                number == 0
                for number in decimals
            ),
            "Positive_Records": sum(
                number > 0
                for number in decimals
            ),
            "Minimum": (
                str(minimum)
                if minimum is not None
                else ""
            ),
            "Maximum": (
                str(maximum)
                if maximum is not None
                else ""
            ),
            "Exact_Diagnostic_Sum": str(total),
            "Maximum_Observed_Decimal_Scale": maximum_scale,
            "Exact_Two_Decimal_Integer_Compatible": (
                exact_minor_compatible
            ),
            "Two_Decimal_Compatibility_Complete": (
                bool(decimals)
                and exact_minor_compatible == len(decimals)
            ),
            "Aggregation_Approved": False,
            "Currency_Confirmed": False
        })

        require(
            f"{table}.{column}: numerical parsing",
            invalid == 0
        )

        require(
            f"{table}.{column}: numerical coverage",
            len(decimals)
            == attribute["Populated_Records"]
        )

        if monetary_candidate:

            if exact_minor_compatible != len(decimals):

                add_review(
                    "Monetary precision",
                    table,
                    f"{column} cannot be universally represented "
                    "using two-decimal integer units.",
                    "Establish an appropriate exact storage scale "
                    "before SQL analytical implementation."
                )

            if any(
                number < 0
                for number in decimals
            ):

                add_review(
                    "Monetary sign convention",
                    table,
                    f"{column} contains negative values.",
                    "Confirm whether negative values represent "
                    "credits, corrections or another business event."
                )

    require(
        "Numerical assessment covers candidate numeric attributes",
        len(numeric_results)
        == sum(
            str(
                attribute["Validated_Source_Type"]
            ).upper().startswith(numeric_prefixes)
            for attribute in attribute_results
        )
    )


# ============================================================
# 14. TEMPORAL ATTRIBUTE PROFILING
# ============================================================

def assess_temporal_attributes():

    heading("PROCUREMENT TEMPORAL COVERAGE")

    for attribute in attribute_results:

        table = attribute["Table_Name"]
        column = attribute["Column_Name"]

        source_type = str(
            attribute["Validated_Source_Type"]
        ).upper()

        if not source_type.startswith(
            ("DATE", "TIMESTAMP", "DATETIME")
        ):
            continue

        values = get_column_values(
            table,
            column
        )

        valid_dates = []
        invalid = 0

        for value in values:

            if is_missing(value):
                continue

            text = str(value)

            try:

                if source_type == "DATE":

                    parsed = date.fromisoformat(text)

                    if parsed.isoformat() != text:
                        raise ValueError

                else:

                    parsed = datetime.fromisoformat(
                        text.replace("Z", "+00:00")
                    ).date()

                valid_dates.append(parsed)

            except (
                ValueError,
                TypeError
            ):

                invalid += 1

        periods = Counter(
            value.strftime("%Y-%m")
            for value in valid_dates
        )

        temporal_results.append({
            "Run_ID": RUN_ID,
            "Table_Name": table,
            "Column_Name": column,
            "Validated_Source_Type": source_type,
            "Valid_Temporal_Records": len(valid_dates),
            "Invalid_Temporal_Records": invalid,
            "Missing_Records": attribute["Missing_Records"],
            "Earliest_Date": (
                min(valid_dates).isoformat()
                if valid_dates else ""
            ),
            "Latest_Date": (
                max(valid_dates).isoformat()
                if valid_dates else ""
            ),
            "Observed_Months": len(periods),
            "Observed_Years": len({
                value.year
                for value in valid_dates
            }),
            "Monthly_Distribution_JSON": json.dumps(
                dict(sorted(periods.items()))
            ),
            "Reporting_Period_Approved": False
        })

        require(
            f"{table}.{column}: temporal parsing",
            invalid == 0
        )

        require(
            f"{table}.{column}: temporal coverage",
            len(valid_dates)
            == attribute["Populated_Records"]
        )


# ============================================================
# 15. CATEGORICAL ATTRIBUTE PROFILING
# ============================================================

def assess_categorical_attributes():

    heading("PROCUREMENT CATEGORICAL PROFILING")

    for attribute in attribute_results:

        if (
            attribute["Proposed_Analytical_Role"]
            != "Potential categorical attribute"
        ):
            continue

        table = attribute["Table_Name"]
        column = attribute["Column_Name"]

        values = get_column_values(
            table,
            column
        )

        frequencies = Counter(
            str(value)
            for value in values
            if not is_missing(value)
        )

        # Avoid publishing high-cardinality reference values.

        if len(frequencies) > 100:

            add_review(
                "Categorical interpretation",
                table,
                f"{column} has more than 100 distinct values.",
                "Review whether the field is categorical "
                "or a transaction-level reference."
            )

            continue

        for category, count in sorted(
            frequencies.items()
        ):

            categorical_results.append({
                "Run_ID": RUN_ID,
                "Table_Name": table,
                "Column_Name": column,
                "Category_Value": category,
                "Record_Count": count,
                "Percentage_Of_Populated": round(
                    count / sum(frequencies.values()) * 100,
                    6
                ),
                "Business_Inclusion_Rule_Approved": False
            })

        require(
            f"{table}.{column}: categorical coverage",
            sum(frequencies.values())
            == attribute["Populated_Records"]
        )


# ============================================================
# 16. PROCUREMENT PROCESS LINKAGE
# ============================================================

def assess_process_linkage():

    heading("PROCURE-TO-PAY PROCESS LINKAGE")

    process_pairs = [
        ("Supplier", "PurchaseOrder"),
        ("PurchaseRequisition", "PurchaseOrder"),
        ("PurchaseOrder", "PurchaseOrderLine"),
        ("PurchaseOrder", "GoodsReceipt"),
        ("PurchaseOrderLine", "GoodsReceiptLine"),
        ("GoodsReceipt", "GoodsReceiptLine"),
        ("PurchaseOrder", "PurchaseInvoice"),
        ("PurchaseInvoice", "PurchaseInvoiceLine"),
        ("PurchaseOrderLine", "PurchaseInvoiceLine"),
        ("GoodsReceiptLine", "PurchaseInvoiceLine"),
        ("PurchaseInvoice", "DisbursementPayment"),
        ("Supplier", "DisbursementPayment")
    ]

    for parent, child in process_pairs:

        direct_relationships = [
            row
            for row in relationship_results
            if row["Parent_Table"] == parent
            and row["Child_Table"] == child
        ]

        if direct_relationships:

            for relationship in direct_relationships:

                process_results.append({
                    "Run_ID": RUN_ID,
                    "Parent_Process_Table": parent,
                    "Child_Process_Table": child,
                    "Parent_Key": relationship["Parent_Key"],
                    "Child_Key": relationship["Foreign_Key"],
                    "Linkage_Type": "Declared direct foreign key",
                    "Matched_Records": relationship[
                        "Matched_Child_Keys"
                    ],
                    "Missing_Child_Keys": relationship[
                        "Missing_Child_Keys"
                    ],
                    "Orphan_Records": relationship[
                        "Orphan_Records"
                    ],
                    "Technical_Status": "VALIDATED",
                    "Business_Semantics_Approved": False
                })

        else:

            process_results.append({
                "Run_ID": RUN_ID,
                "Parent_Process_Table": parent,
                "Child_Process_Table": child,
                "Parent_Key": "",
                "Child_Key": "",
                "Linkage_Type": "No declared direct foreign key",
                "Matched_Records": "",
                "Missing_Child_Keys": "",
                "Orphan_Records": "",
                "Technical_Status": "REVIEW REQUIRED",
                "Business_Semantics_Approved": False
            })

            add_review(
                "Process linkage",
                child,
                f"No declared direct foreign key from "
                f"{child} to {parent}.",
                "Investigate indirect or reference-based "
                "linkage before constructing analytical joins."
            )

    require(
        "All conceptual procurement process pairs assessed",
        {
            (
                row["Parent_Process_Table"],
                row["Child_Process_Table"]
            )
            for row in process_results
        } == set(process_pairs)
    )


# ============================================================
# 17. CANDIDATE KPI FEASIBILITY
# ============================================================

def find_candidates(table, tokens):

    if table not in table_metadata:
        return []

    return [
        column
        for column in table_metadata[table]
        if any(
            token.lower() in column.lower()
            for token in tokens
        )
    ]


def assess_kpi_feasibility():

    heading("PROCUREMENT KPI FEASIBILITY ASSESSMENT")

    specifications = [
        (
            "PRC01",
            "Total procurement expenditure",
            "Cost efficiency",
            [
                ("PurchaseInvoice", ["total", "amount"]),
                ("PurchaseInvoiceLine", ["total", "amount", "cost"])
            ],
            "Distinguish invoiced expenditure, purchase "
            "commitments and recognised accounting costs."
        ),
        (
            "PRC02",
            "Purchase order volume",
            "Purchasing activity",
            [
                ("PurchaseOrder", ["PurchaseOrderID"])
            ],
            "Confirm order status inclusion and reporting date."
        ),
        (
            "PRC03",
            "Supplier on-time delivery rate",
            "Supplier reliability",
            [
                ("PurchaseOrder", ["expected", "required", "promised", "delivery"]),
                ("GoodsReceipt", ["date"]),
                ("PurchaseOrderLine", ["expected", "required", "promised", "delivery"])
            ],
            "Establish the contractual delivery date, actual "
            "receipt date and partial-delivery treatment."
        ),
        (
            "PRC04",
            "Purchase order fulfilment rate",
            "Supply reliability",
            [
                ("PurchaseOrderLine", ["quantity", "qty"]),
                ("GoodsReceiptLine", ["quantity", "qty"])
            ],
            "Confirm comparable units, receipt signs and "
            "treatment of cancelled or open orders."
        ),
        (
            "PRC05",
            "Average procurement lead time",
            "Operational efficiency",
            [
                ("PurchaseOrder", ["date"]),
                ("GoodsReceipt", ["date"])
            ],
            "Define first receipt versus complete receipt "
            "and the relevant order date."
        ),
        (
            "PRC06",
            "Supplier concentration",
            "Supply chain risk",
            [
                ("PurchaseInvoice", ["supplier"]),
                ("PurchaseInvoice", ["total", "amount"])
            ],
            "Confirm supplier-level expenditure and "
            "reporting currency."
        ),
        (
            "PRC07",
            "Purchase price variance",
            "Cost control",
            [
                ("PurchaseOrderLine", ["price", "cost"]),
                ("PurchaseInvoiceLine", ["price", "cost"]),
                ("Item", ["standardcost", "standardprice"])
            ],
            "Select an approved price baseline and "
            "comparable item-level quantity."
        ),
        (
            "PRC08",
            "Outstanding accounts payable",
            "Financial health",
            [
                ("PurchaseInvoice", ["total", "amount", "balance"]),
                ("DisbursementPayment", ["amount", "total"]),
                ("PurchaseInvoice", ["date", "status"])
            ],
            "Verify invoice-to-payment allocation, credits, "
            "partial settlements and reporting cutoff."
        ),
        (
            "PRC09",
            "Supplier on-time payment rate",
            "Payment efficiency",
            [
                ("PurchaseInvoice", ["due", "terms"]),
                ("DisbursementPayment", ["date"])
            ],
            "Confirm payment allocation, settlement date "
            "and contractual due date."
        )
    ]

    for (
        kpi_id,
        name,
        dimension,
        requirements,
        limitation
    ) in specifications:

        candidate_fields = []

        for table, tokens in requirements:

            candidates = find_candidates(
                table,
                tokens
            )

            candidate_fields.append({
                "Table": table,
                "Search_Tokens": tokens,
                "Candidate_Columns": candidates
            })

        available_groups = sum(
            bool(group["Candidate_Columns"])
            for group in candidate_fields
        )

        kpi_results.append({
            "Run_ID": RUN_ID,
            "KPI_ID": kpi_id,
            "KPI_Name": name,
            "Business_Health_Dimension": dimension,
            "Required_Field_Groups": len(requirements),
            "Candidate_Field_Groups_Found": available_groups,
            "Candidate_Field_Mapping_JSON": json.dumps(
                candidate_fields
            ),
            "Preliminary_Status": (
                "CANDIDATE FIELDS IDENTIFIED"
                if available_groups == len(requirements)
                else "ADDITIONAL FIELD REVIEW REQUIRED"
            ),
            "Required_Business_Review": limitation,
            "Formula_Validated": False,
            "Business_Approved": False,
            "KPI_Certified": False
        })

    require(
        "Nine procurement KPI candidates assessed",
        len(kpi_results) == 9
    )

    require(
        "No premature procurement KPI certification",
        all(
            row["KPI_Certified"] is False
            and row["Business_Approved"] is False
            for row in kpi_results
        )
    )


# ============================================================
# 18. BUSINESS GOVERNANCE REVIEW
# ============================================================

def establish_governance_reviews():

    heading("PROCUREMENT BUSINESS GOVERNANCE")

    governance = [
        (
            "Reporting currency",
            "PurchaseInvoice",
            "Enterprise reporting currency is not yet confirmed.",
            "Verify transaction currency and conversion policy."
        ),
        (
            "Expenditure definition",
            "PurchaseOrder",
            "Purchase commitments are not automatically "
            "recognised expenditure.",
            "Separate commitments, receipts, invoices "
            "and general ledger recognition."
        ),
        (
            "Transaction status",
            "PurchaseOrder",
            "Business inclusion rules are not approved.",
            "Define treatment of cancelled, draft, open "
            "and completed transactions."
        ),
        (
            "Quantity aggregation",
            "GoodsReceiptLine",
            "Cross-item quantity aggregation may combine "
            "incompatible units of measure.",
            "Validate item-level units and conversion rules."
        ),
        (
            "Three-way matching",
            "PurchaseInvoiceLine",
            "Purchase order, receipt and invoice matching "
            "has not yet been independently reconciled.",
            "Perform quantity, price and monetary reconciliation."
        ),
        (
            "Payment allocation",
            "DisbursementPayment",
            "Invoice settlement allocation has not been "
            "business validated.",
            "Determine whether payments can be reliably "
            "allocated to individual invoices."
        ),
        (
            "Reporting cutoff",
            "PurchaseInvoice",
            "Outstanding liabilities require an explicit "
            "as-of reporting date.",
            "Establish period-specific liability reconstruction."
        ),
        (
            "Supplier performance",
            "Supplier",
            "Supplier reliability thresholds are not approved.",
            "Define delivery, quality and fulfilment benchmarks."
        ),
        (
            "Financial integration",
            "PurchaseInvoice",
            "Procurement expenditure has not been "
            "reconciled to general ledger postings.",
            "Validate source document mappings and accounting signs."
        ),
        (
            "Privacy and governance",
            "Supplier",
            "Supplier master information may contain "
            "contact or banking attributes.",
            "Review and exclude unnecessary sensitive "
            "attributes from analytical exports."
        ),
        (
            "Business KPI approval",
            "All procurement tables",
            "Technical assessment does not establish "
            "business approval.",
            "Approve KPI definitions before health scoring."
        )
    ]

    for category, table, description, action in governance:

        add_review(
            category,
            table,
            description,
            action
        )


# ============================================================
# 19. OUTPUT REPORT GENERATION
# ============================================================

REPORT_SCHEMAS = {
    "tables": [
        "Run_ID", "Table_Name", "Business_Process",
        "Business_Purpose", "Record_Count", "Column_Count",
        "Primary_Key", "Total_Cells", "Missing_Cells",
        "Missing_Percentage", "Entirely_Empty_Columns",
        "Technical_Status", "Business_Approved"
    ],
    "attributes": [
        "Run_ID", "Table_Name", "Column_Name",
        "Business_Process", "Column_Position",
        "Validated_Source_Type", "SQLite_Storage_Type",
        "Primary_Key", "Declared_Foreign_Key",
        "Record_Count", "Null_Records", "Blank_Text_Records",
        "Missing_Records", "Missing_Percentage",
        "Populated_Records", "Distinct_Populated_Values",
        "Entirely_Empty", "Proposed_Analytical_Role",
        "Business_Semantics_Approved"
    ],
    "keys": [
        "Run_ID", "Table_Name", "Primary_Key",
        "Record_Count", "Distinct_Populated_Keys",
        "Missing_Keys", "Duplicate_Keys",
        "Primary_Key_Valid"
    ],
    "relationships": [
        "Run_ID", "Parent_Table", "Parent_Key",
        "Child_Table", "Foreign_Key", "Relationship_Scope",
        "Parent_Records", "Child_Records",
        "Populated_Child_Keys", "Missing_Child_Keys",
        "Matched_Child_Keys", "Orphan_Records",
        "Maximum_Children_Per_Parent", "Observed_Cardinality",
        "Database_Enforced", "Business_Semantics_Approved"
    ],
    "numeric": [
        "Run_ID", "Table_Name", "Column_Name",
        "Validated_Source_Type", "Potential_Monetary_Measure",
        "Populated_Records", "Invalid_Numeric_Records",
        "Negative_Records", "Zero_Records", "Positive_Records",
        "Minimum", "Maximum", "Exact_Diagnostic_Sum",
        "Maximum_Observed_Decimal_Scale",
        "Exact_Two_Decimal_Integer_Compatible",
        "Two_Decimal_Compatibility_Complete",
        "Aggregation_Approved", "Currency_Confirmed"
    ],
    "temporal": [
        "Run_ID", "Table_Name", "Column_Name",
        "Validated_Source_Type", "Valid_Temporal_Records",
        "Invalid_Temporal_Records", "Missing_Records",
        "Earliest_Date", "Latest_Date", "Observed_Months",
        "Observed_Years", "Monthly_Distribution_JSON",
        "Reporting_Period_Approved"
    ],
    "categorical": [
        "Run_ID", "Table_Name", "Column_Name",
        "Category_Value", "Record_Count",
        "Percentage_Of_Populated",
        "Business_Inclusion_Rule_Approved"
    ],
    "process": [
        "Run_ID", "Parent_Process_Table",
        "Child_Process_Table", "Parent_Key", "Child_Key",
        "Linkage_Type", "Matched_Records",
        "Missing_Child_Keys", "Orphan_Records",
        "Technical_Status", "Business_Semantics_Approved"
    ],
    "integration": [
        "Run_ID", "Parent_Table", "Parent_Business_Process",
        "Parent_Key", "Child_Table", "Child_Business_Process",
        "Foreign_Key", "Matched_Records", "Orphan_Records",
        "Integration_Status", "Business_Approved"
    ],
    "kpis": [
        "Run_ID", "KPI_ID", "KPI_Name",
        "Business_Health_Dimension", "Required_Field_Groups",
        "Candidate_Field_Groups_Found",
        "Candidate_Field_Mapping_JSON",
        "Preliminary_Status", "Required_Business_Review",
        "Formula_Validated", "Business_Approved",
        "KPI_Certified"
    ],
    "reviews": [
        "Run_ID", "Review_ID", "Category",
        "Table_Name", "Description",
        "Required_Action", "Status"
    ],
    "controls": [
        "Run_ID", "Control", "Status", "Details"
    ],
    "exceptions": [
        "Run_ID", "Severity", "Category",
        "Description", "Details"
    ]
}


def generate_reports():

    report_data = {
        "tables": table_results,
        "attributes": attribute_results,
        "keys": key_results,
        "relationships": relationship_results,
        "numeric": numeric_results,
        "temporal": temporal_results,
        "categorical": categorical_results,
        "process": process_results,
        "integration": integration_results,
        "kpis": kpi_results,
        "reviews": review_results,
        "controls": controls,
        "exceptions": exceptions
    }

    for name, rows in report_data.items():

        write_csv(
            RUN_DIRECTORY / OUTPUT_FILES[name],
            rows,
            REPORT_SCHEMAS[name]
        )


def generate_documentation():

    lines = [
        "# Procurement and Accounts Payable Data Assessment",
        "",
        f"**Project:** {PROJECT}",
        f"**Stage:** {STAGE}",
        f"**Run ID:** {RUN_ID}",
        "",
        "## 1. Assessment purpose",
        "",
        "Establish the technical foundation for procurement "
        "and accounts payable analytical modelling.",
        "",
        "## 2. Source table inventory",
        "",
        "| Table | Records | Attributes | Missing cells |",
        "|---|---:|---:|---:|"
    ]

    for row in table_results:

        lines.append(
            f"| {row['Table_Name']} "
            f"| {row['Record_Count']:,} "
            f"| {row['Column_Count']} "
            f"| {row['Missing_Cells']:,} |"
        )

    lines.extend([
        "",
        "## 3. Technical assessment",
        "",
        f"- Procurement tables assessed: {len(table_results)}",
        f"- Attributes assessed: {len(attribute_results)}",
        f"- Primary keys assessed: {len(key_results)}",
        f"- Relationships assessed: {len(relationship_results)}",
        f"- Cross-department integrations: {len(integration_results)}",
        f"- Numerical attributes: {len(numeric_results)}",
        f"- Temporal attributes: {len(temporal_results)}",
        "",
        "## 4. Candidate procurement KPIs",
        "",
        "| KPI | Name | Preliminary status |",
        "|---|---|---|"
    ])

    for row in kpi_results:

        lines.append(
            f"| {row['KPI_ID']} "
            f"| {row['KPI_Name']} "
            f"| {row['Preliminary_Status']} |"
        )

    lines.extend([
        "",
        "## 5. Outstanding governance requirements",
        "",
        "No procurement KPI is business approved or certified.",
        "Monetary profiling totals are diagnostic only.",
        "Enterprise reporting currency remains unconfirmed.",
        "Three-way matching and financial integration "
        "require subsequent validation.",
        "",
        "## 6. Next stage",
        "",
        "Stage 4.7.4.2 — Procurement Metric Definition.",
        ""
    ])

    document_path = (
        RUN_DIRECTORY / MODEL_DOCUMENT.name
    )

    document_path.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    return document_path


# ============================================================
# 20. SUMMARY AND CERTIFICATE
# ============================================================

def build_certificate():

    passed = sum(
        row["Status"] == "PASS"
        for row in controls
    )

    failed = sum(
        row["Status"] == "FAIL"
        for row in controls
    )

    critical = sum(
        row["Severity"] == "CRITICAL"
        for row in exceptions
    )

    database_unchanged = (
        database_hash_before is not None
        and database_hash_after is not None
        and database_hash_before == database_hash_after
        and database_hash_after == EXPECTED_DATABASE_HASH
    )

    status = (
        "PASSED - PROCUREMENT DATA ASSESSMENT COMPLETED"
        if technical_passed
        and publication_completed
        and database_unchanged
        and failed == 0
        and critical == 0
        else "FAILED - REVIEW REQUIRED"
    )

    report_hashes = {}

    for name in REPORT_SCHEMAS:

        path = RUN_DIRECTORY / OUTPUT_FILES[name]

        if path.exists():

            report_hashes[path.name] = sha256_file(path)

    document_path = (
        RUN_DIRECTORY / MODEL_DOCUMENT.name
    )

    return {
        "Project": PROJECT,
        "Stage": STAGE,
        "Script": Path(__file__).name,
        "Version": VERSION,
        "Run_ID": RUN_ID,
        "Previous_Sales_Certification_Run_ID": previous_run_id,
        "Status": status,
        "Production_Database": str(DATABASE),
        "Production_SHA256_Before": database_hash_before,
        "Production_SHA256_After": database_hash_after,
        "Production_Unchanged": database_unchanged,
        "Procurement_Tables_Assessed": len(table_results),
        "Procurement_Records": sum(
            row["Record_Count"]
            for row in table_results
        ),
        "Procurement_Attributes": len(attribute_results),
        "Procurement_Cells": sum(
            row["Total_Cells"]
            for row in table_results
        ),
        "Missing_Cells": sum(
            row["Missing_Cells"]
            for row in table_results
        ),
        "Primary_Keys_Assessed": len(key_results),
        "Valid_Primary_Keys": sum(
            row["Primary_Key_Valid"]
            for row in key_results
        ),
        "Relationships_Assessed": len(relationship_results),
        "Internal_Procurement_Relationships": sum(
            row["Relationship_Scope"] == "Internal procurement"
            for row in relationship_results
        ),
        "Cross_Department_Relationships": len(
            integration_results
        ),
        "Relationship_Orphans": sum(
            row["Orphan_Records"]
            for row in relationship_results
        ),
        "Numeric_Attributes_Assessed": len(numeric_results),
        "Potential_Monetary_Attributes": sum(
            row["Potential_Monetary_Measure"]
            for row in numeric_results
        ),
        "Invalid_Numeric_Records": sum(
            row["Invalid_Numeric_Records"]
            for row in numeric_results
        ),
        "Temporal_Attributes_Assessed": len(temporal_results),
        "Invalid_Temporal_Records": sum(
            row["Invalid_Temporal_Records"]
            for row in temporal_results
        ),
        "Categorical_Profile_Records": len(categorical_results),
        "Process_Linkage_Records": len(process_results),
        "Candidate_KPIs_Assessed": len(kpi_results),
        "Procurement_KPIs_Certified": 0,
        "Business_Metric_Approval_Completed": False,
        "Enterprise_Reporting_Currency_Confirmed": False,
        "Validation_Controls_Assessed": len(controls),
        "Validation_Controls_Passed": passed,
        "Validation_Controls_Failed": failed,
        "Critical_Exceptions": critical,
        "Review_Exceptions": len(review_results),
        "Technical_Validation_Passed": (
            technical_passed
            and database_unchanged
            and failed == 0
            and critical == 0
        ),
        "Evidence_Publication_Completed": publication_completed,
        "Stage_4_7_4_1_Technically_Completed": (
            status.startswith("PASSED")
        ),
        "Ready_For_Procurement_Metric_Definition": (
            status.startswith("PASSED")
        ),
        "Validation_Report_SHA256": report_hashes,
        "Assessment_Document_SHA256": (
            sha256_file(document_path)
            if document_path.exists()
            else None
        ),
        "Run_Archive": str(RUN_DIRECTORY),
        "Execution_Time_Seconds": round(
            time.perf_counter() - START_TIME,
            2
        ),
        "Completion_Date": datetime.now().isoformat(
            timespec="seconds"
        )
    }


def generate_summary(certificate):

    lines = [
        "=" * 78,
        "PROCUREMENT AND ACCOUNTS PAYABLE DATA ASSESSMENT",
        "=" * 78,
        f"Project: {PROJECT}",
        f"Stage: {STAGE}",
        f"Run ID: {RUN_ID}",
        ""
    ]

    excluded = {
        "Project",
        "Stage",
        "Run_ID",
        "Validation_Report_SHA256",
        "Assessment_Document_SHA256"
    }

    for key, value in certificate.items():

        if key not in excluded:

            label = key.replace("_", " ")

            lines.append(f"{label}: {value}")

    lines.append("=" * 78)

    summary = "\n".join(lines)

    (
        RUN_DIRECTORY / OUTPUT_FILES["summary"]
    ).write_text(
        summary,
        encoding="utf-8"
    )

    return summary


# ============================================================
# 21. CERTIFICATE OVERWRITE PROTECTION
# ============================================================

def protect_existing_success():

    existing_certificate = (
        VALIDATION / OUTPUT_FILES["certificate"]
    )

    if not existing_certificate.exists():
        return

    try:

        existing = read_json(existing_certificate)

    except Exception as error:

        raise RuntimeError(
            "Existing procurement certificate cannot be read. "
            "Manual review is required before another execution."
        ) from error

    if (
        existing.get("Technical_Validation_Passed") is True
        or str(
            existing.get("Status", "")
        ).upper().startswith("PASSED")
    ):

        print(
            "\nA successful procurement assessment certificate "
            "already exists."
        )

        print(
            f"Existing run ID: {existing.get('Run_ID')}"
        )

        print(
            "Execution stopped to protect successful evidence."
        )

        print(
            "Review the existing certificate instead of "
            "rerunning this script."
        )

        sys.exit(2)


# ============================================================
# 22. CONTROLLED EVIDENCE PUBLICATION
# ============================================================

def publish_evidence(document_path):

    global publication_completed

    VALIDATION.mkdir(
        parents=True,
        exist_ok=True
    )

    DOCUMENTATION.mkdir(
        parents=True,
        exist_ok=True
    )

    certificate_destination = (
        VALIDATION / OUTPUT_FILES["certificate"]
    )

    # Recheck successful evidence immediately before publication.

    if certificate_destination.exists():

        existing = read_json(certificate_destination)

        if (
            existing.get("Technical_Validation_Passed") is True
            or str(
                existing.get("Status", "")
            ).upper().startswith("PASSED")
        ):

            raise RuntimeError(
                "Successful procurement evidence appeared "
                "during execution. Publication stopped."
            )

    prior_directory = (
        RUN_DIRECTORY / "Previous_Canonical_Evidence"
    )

    prior_directory.mkdir(exist_ok=True)

    destinations = []

    for name in REPORT_SCHEMAS:

        source = RUN_DIRECTORY / OUTPUT_FILES[name]
        destination = VALIDATION / OUTPUT_FILES[name]

        destinations.append(
            (source, destination)
        )

    destinations.append(
        (document_path, MODEL_DOCUMENT)
    )

    # Preserve any previous canonical reports.

    for _, destination in destinations:

        if destination.exists():

            shutil.copy2(
                destination,
                prior_directory / destination.name
            )

    for name in ["summary", "certificate", "log"]:

        destination = VALIDATION / OUTPUT_FILES[name]

        if destination.exists():

            shutil.copy2(
                destination,
                prior_directory / destination.name
            )

    # Publish reports through temporary files.

    published = []

    try:

        for source, destination in destinations:

            temporary = destination.with_name(
                destination.name + f".{RUN_ID}.tmp"
            )

            shutil.copy2(source, temporary)

            if sha256_file(source) != sha256_file(temporary):

                raise RuntimeError(
                    f"Publication checksum mismatch: "
                    f"{destination.name}"
                )

            temporary.replace(destination)

            published.append(destination)

        publication_completed = True

        certificate = build_certificate()

        summary = generate_summary(certificate)

        write_json(
            RUN_DIRECTORY / OUTPUT_FILES["certificate"],
            certificate
        )

        log("Procurement assessment publication completed")

        # Certificate is published last.

        for name in ["summary", "log", "certificate"]:

            source = RUN_DIRECTORY / OUTPUT_FILES[name]
            destination = VALIDATION / OUTPUT_FILES[name]

            temporary = destination.with_name(
                destination.name + f".{RUN_ID}.tmp"
            )

            shutil.copy2(source, temporary)

            if sha256_file(source) != sha256_file(temporary):

                raise RuntimeError(
                    f"Final evidence checksum mismatch: "
                    f"{destination.name}"
                )

            temporary.replace(destination)

            published.append(destination)

        print("\n" + summary)

    except Exception:

        publication_completed = False

        # Restore previous canonical evidence where available.
        # Newly generated evidence remains in the run archive.

        for destination in reversed(published):

            previous = (
                prior_directory / destination.name
            )

            if previous.exists():

                shutil.copy2(previous, destination)

            elif destination.exists():

                destination.unlink()

        raise


# ============================================================
# 23. MAIN EXECUTION
# ============================================================

def main():

    global connection
    global technical_passed
    global database_hash_after
    global publication_completed

    protect_existing_success()

    RUN_DIRECTORY.mkdir(
        parents=True,
        exist_ok=False
    )

    try:

        heading(
            "STAGE 4.7.4.1 - PROCUREMENT DATA ASSESSMENT"
        )

        log(f"Run ID: {RUN_ID}")
        log(f"Project root: {ROOT}")

        validate_prerequisites()

        open_database()

        inventory_map = assess_enterprise_baseline()

        load_type_mapping()

        assess_procurement_tables(inventory_map)

        assess_primary_keys()

        assess_relationships(inventory_map)

        assess_numeric_attributes()

        assess_temporal_attributes()

        assess_categorical_attributes()

        assess_process_linkage()

        assess_kpi_feasibility()

        establish_governance_reviews()

        heading("FINAL TECHNICAL RECONCILIATION")

        require(
            "Procurement table records reconcile",
            sum(
                row["Record_Count"]
                for row in table_results
            ) == EXPECTED_PROCUREMENT_RECORDS
        )

        require(
            "Procurement attribute inventory reconciles",
            len(attribute_results)
            == EXPECTED_PROCUREMENT_ATTRIBUTES
        )

        require(
            "All procurement primary keys are valid",
            len(key_results) == EXPECTED_PROCUREMENT_TABLES
            and all(
                row["Primary_Key_Valid"]
                for row in key_results
            )
        )

        require(
            "No procurement relationship orphans",
            sum(
                row["Orphan_Records"]
                for row in relationship_results
            ) == 0
        )

        require(
            "No invalid procurement numeric values",
            sum(
                row["Invalid_Numeric_Records"]
                for row in numeric_results
            ) == 0
        )

        require(
            "No invalid procurement temporal values",
            sum(
                row["Invalid_Temporal_Records"]
                for row in temporal_results
            ) == 0
        )

        connection.close()
        connection = None

        database_hash_after = sha256_file(DATABASE)

        require(
            "Production database remains byte-for-byte unchanged",
            database_hash_before
            == database_hash_after
            == EXPECTED_DATABASE_HASH
        )

        require(
            "All validation controls passed",
            all(
                row["Status"] == "PASS"
                for row in controls
            )
        )

        technical_passed = True

        generate_reports()

        document_path = generate_documentation()

        publish_evidence(document_path)

        return 0

    except Exception as error:

        technical_passed = False
        publication_completed = False

        if connection is not None:

            connection.close()
            connection = None

        if DATABASE.exists():

            database_hash_after = sha256_file(DATABASE)

        exceptions.append({
            "Run_ID": RUN_ID,
            "Severity": "CRITICAL",
            "Category": "Runtime exception",
            "Description": str(error),
            "Details": traceback.format_exc()
        })

        log(f"CRITICAL ERROR: {error}")
        log(traceback.format_exc())

        # Failed evidence is retained only in the run archive.
        # It does not overwrite canonical successful reports.

        generate_reports()

        certificate = build_certificate()

        write_json(
            RUN_DIRECTORY / OUTPUT_FILES["certificate"],
            certificate
        )

        summary = generate_summary(certificate)

        print("\n" + summary)

        print(
            "\nFailed execution evidence retained at:"
        )

        print(RUN_DIRECTORY)

        return 1


# ============================================================
# 24. SCRIPT ENTRY POINT
# ============================================================

if __name__ == "__main__":

    sys.exit(main())