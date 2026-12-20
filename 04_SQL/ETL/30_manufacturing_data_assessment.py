"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
======================================================================
Stage 4.7.5.1
Script 30: Manufacturing and Production Data Assessment
Version: 1.1

Objectives:
    1. Verify previous procurement technical certification.
    2. Preserve production and development databases.
    3. Identify manufacturing tables from enterprise metadata.
    4. Validate manufacturing source records and schema.
    5. Assess primary keys and foreign-key relationships.
    6. Profile missing values and categorical attributes.
    7. Assess exact numeric and monetary precision.
    8. Assess temporal attributes and chronological coverage.
    9. Identify potential manufacturing analytical capabilities.
   10. Establish readiness for manufacturing metric definition.

Database access: Read-only
Dependencies: Python standard library
======================================================================
"""

from pathlib import Path
from datetime import datetime, date
from decimal import Decimal, InvalidOperation, localcontext
from collections import Counter
from contextlib import closing

import sqlite3
import hashlib
import csv
import json
import time
import traceback
import shutil
import re


# =====================================================================
# 1. CONFIGURATION
# =====================================================================

START_TIME = time.perf_counter()

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"

DATABASE_ROOT = SQL_ROOT / "Database"

DEVELOPMENT = DATABASE_ROOT / "Development"

VALIDATION = SQL_ROOT / "Validation"

REFERENCE = ROOT / "02_Data" / "Reference"

DOCUMENTATION = ROOT / "09_Documentation"

PRODUCTION = (
    DATABASE_ROOT / "enterprise_business_health.db"
)

DATABASES = {
    "Production": PRODUCTION,

    "Finance Development":
        DEVELOPMENT / "enterprise_business_health_dev.db",

    "Sales Development":
        DEVELOPMENT / "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DEVELOPMENT / "enterprise_business_health_procurement_dev.db"
}

PREVIOUS_CERTIFICATE = (
    VALIDATION
    / "468_procurement_final_technical_certificate.json"
)

PREVIOUS_RUN_ID = "20261211_063753_705990"

TABLE_DICTIONARY = (
    REFERENCE / "33_enterprise_table_dictionary.csv"
)

COLUMN_DICTIONARY = (
    REFERENCE / "34_enterprise_column_dictionary.csv"
)

ASSESSMENT_DOCUMENT = (
    DOCUMENTATION / "Manufacturing_Data_Assessment.md"
)

ARCHIVE = (
    DATABASE_ROOT
    / "Backups"
    / "Manufacturing_Assessment_Runs"
    / RUN_ID
)

ARCHIVE.mkdir(
    parents=True,
    exist_ok=False
)

EXPECTED = {
    "Enterprise_Tables": 85,
    "Business_Tables": 82,
    "Audit_Tables": 3,
    "Enterprise_Records": 2270230,
    "Enterprise_Attributes": 922,
    "Enterprise_Primary_Keys": 82,
    "Enterprise_Foreign_Keys": 98,
    "Production_Views": 48,
    "Manufacturing_Tables": 15,
    "Manufacturing_Records": 329249,
    "Manufacturing_Attributes": 131
}

REPORTS = {
    "prerequisites":
        "470_manufacturing_assessment_prerequisites.csv",

    "tables":
        "471_manufacturing_table_inventory.csv",

    "columns":
        "472_manufacturing_column_profile.csv",

    "keys":
        "473_manufacturing_primary_key_validation.csv",

    "relationships":
        "474_manufacturing_relationship_assessment.csv",

    "missing":
        "475_manufacturing_missing_value_profile.csv",

    "numeric":
        "476_manufacturing_numeric_precision.csv",

    "monetary":
        "477_manufacturing_monetary_assessment.csv",

    "temporal":
        "478_manufacturing_temporal_assessment.csv",

    "categorical":
        "479_manufacturing_categorical_profile.csv",

    "candidates":
        "480_manufacturing_analytical_candidates.csv",

    "governance":
        "481_manufacturing_assessment_review_register.csv",

    "preservation":
        "482_manufacturing_database_preservation.csv",

    "controls":
        "483_manufacturing_assessment_validation_controls.csv",

    "exceptions":
        "484_manufacturing_assessment_validation_exceptions.csv",

    "summary":
        "485_manufacturing_data_assessment_summary.txt",

    "certificate":
        "486_manufacturing_data_assessment_certificate.json",

    "log":
        "487_manufacturing_data_assessment_execution.log"
}

CONTROLS = []
EXCEPTIONS = []
LOG_LINES = []

PREREQUISITES = []
TABLE_REGISTER = []
COLUMN_REGISTER = []
KEY_REGISTER = []
RELATIONSHIP_REGISTER = []
MISSING_REGISTER = []
NUMERIC_REGISTER = []
MONETARY_REGISTER = []
TEMPORAL_REGISTER = []
CATEGORICAL_REGISTER = []
CANDIDATE_REGISTER = []
GOVERNANCE_REGISTER = []
PRESERVATION_REGISTER = []

METRICS = {}

HASHES_BEFORE = {}
HASHES_AFTER = {}

INPUT_HASHES = {}

MANUFACTURING_TABLES = []

TABLE_METADATA = {}
COLUMN_METADATA = {}

SCHEMAS = {}

PREVIOUS = {}


# =====================================================================
# 2. SUPPORT FUNCTIONS
# =====================================================================

def log(message):

    message = str(message)

    LOG_LINES.append(message)

    print(message, flush=True)


def section(title):

    log("\n" + "=" * 78)

    log(title)

    log("=" * 78)


def control(name, passed, details=""):

    passed = bool(passed)

    CONTROLS.append({
        "Run_ID": RUN_ID,
        "Control": name,
        "Status": "PASS" if passed else "FAIL",
        "Details": str(details)
    })

    log(
        f"{'PASS' if passed else 'FAIL'}: {name}"
    )

    if details:

        log(f"    {details}")

    if not passed:

        EXCEPTIONS.append({
            "Run_ID": RUN_ID,
            "Severity": "CRITICAL",
            "Category": "Technical validation",
            "Description": name,
            "Details": str(details)
        })

    return passed


def require(name, passed, details=""):

    if not control(name, passed, details):

        raise RuntimeError(
            f"Required validation failed: {name}"
        )


def review(category, description, details=""):

    record = {
        "Run_ID": RUN_ID,
        "Severity": "REVIEW",
        "Category": category,
        "Description": description,
        "Details": str(details)
    }

    EXCEPTIONS.append(record)

    GOVERNANCE_REGISTER.append(dict(record))

    log(f"REVIEW: {description}")


def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()


def quote(identifier):

    return '"' + identifier.replace('"', '""') + '"'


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


def write_csv(path, records):

    fields = []

    for row in records:

        for field in row:

            if field not in fields:

                fields.append(field)

    if not fields:

        fields = ["Run_ID", "Status"]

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


def scalar(connection, sql, parameters=()):

    return connection.execute(
        sql,
        parameters
    ).fetchone()[0]


def normalize(value):

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(value).lower()
    )


def get_field(row, aliases, required=True):

    lookup = {
        normalize(key): value
        for key, value in row.items()
    }

    for alias in aliases:

        key = normalize(alias)

        if key in lookup:

            return lookup[key]

    if required:

        raise KeyError(
            f"None of the expected metadata fields exist: "
            f"{aliases}. Available fields: {list(row)}"
        )

    return ""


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


def readonly_connection(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=30
    )

    connection.execute(
        "PRAGMA query_only = ON"
    )

    return connection


def expected_metric(name, actual):

    require(
        f"Baseline reconciliation: {name}",
        actual == EXPECTED[name],
        f"Actual={actual}; Expected={EXPECTED[name]}"
    )

    METRICS[name] = actual


def safe_path(path):

    path = path.resolve()

    if not path.is_relative_to(ROOT.resolve()):

        raise ValueError(
            f"Path outside project directory: {path}"
        )

    return path


def verify_input(path, expected_hash=None):

    path = safe_path(path)

    require(
        f"Input evidence exists: {path.name}",
        path.is_file()
    )

    actual = sha256(path)

    if expected_hash is not None:

        require(
            f"Input evidence checksum: {path.name}",
            actual == str(expected_hash).upper()
        )

    INPUT_HASHES[str(path)] = actual

    PREREQUISITES.append({
        "Run_ID": RUN_ID,
        "Artifact": path.name,
        "Path": str(path),
        "SHA256": actual,
        "Historical_Hash_Verified":
            expected_hash is not None,
        "Status": "PASS"
    })

    return actual


def resolve_evidence_path(filename):

    path = Path(filename)

    if path.is_absolute():

        return safe_path(path)

    candidates = [
        VALIDATION / path,
        REFERENCE / path,
        DOCUMENTATION / path,
        ROOT / path
    ]

    existing = list(dict.fromkeys(
        candidate.resolve()
        for candidate in candidates
        if candidate.is_file()
    ))

    if len(existing) != 1:

        raise RuntimeError(
            f"Cannot uniquely resolve evidence: {filename}"
        )

    return safe_path(existing[0])


def parse_decimal(value):

    result = Decimal(str(value).strip())

    if not result.is_finite():

        raise ValueError(
            f"Nonfinite numeric value: {value}"
        )

    return result


def is_blank(value):

    return (
        isinstance(value, str)
        and not value.strip()
    )


# =====================================================================
# 3. PREREQUISITE CERTIFICATION
# =====================================================================

def validate_prerequisites():

    section("PREVIOUS DEPARTMENTAL CERTIFICATION")

    verify_input(PREVIOUS_CERTIFICATE)

    PREVIOUS.update(
        read_json(PREVIOUS_CERTIFICATE)
    )

    expected_fields = {
        "Run_ID": PREVIOUS_RUN_ID,

        "Technical_Validation_Passed": True,

        "Stage_4_7_4_Technically_Completed": True,

        "Procurement_Technical_Certification_Completed": True,

        "Ready_For_Manufacturing_And_Production": True,

        "Ready_For_Stage_4_7_5": True,

        "Validation_Controls_Assessed": 3931,

        "Validation_Controls_Passed": 3931,

        "Validation_Controls_Failed": 0,

        "Critical_Exceptions": 0,

        "All_Databases_Unchanged": True,

        "Evidence_Publication_Completed": True,

        "Final_Certification_Publication_Completed": True,

        "Source_Data_Modifications": 0,

        "New_Database_Foreign_Keys_Created": 0
    }

    for field, expected in expected_fields.items():

        require(
            f"Previous certificate: {field}",
            PREVIOUS.get(field) == expected
        )

    report_hashes = PREVIOUS.get(
        "Validation_Report_SHA256"
    )

    require(
        "Previous validation checksum register available",
        isinstance(report_hashes, dict)
        and bool(report_hashes)
    )

    for filename, checksum in report_hashes.items():

        verify_input(
            resolve_evidence_path(filename),
            checksum
        )

    inherited = PREVIOUS.get(
        "Input_Evidence_SHA256",
        {}
    )

    require(
        "Inherited evidence register available",
        isinstance(inherited, dict)
        and bool(inherited)
    )

    for filename, checksum in inherited.items():

        verify_input(
            resolve_evidence_path(filename),
            checksum
        )

    final_document = (
        DOCUMENTATION
        / PREVIOUS["Technical_Certification_Document"]
    )

    verify_input(
        final_document,
        PREVIOUS[
            "Technical_Certification_Document_SHA256"
        ]
    )

    verify_input(TABLE_DICTIONARY)

    verify_input(COLUMN_DICTIONARY)

    require(
        "No existing manufacturing assessment reports",
        not any(
            (VALIDATION / filename).exists()
            for filename in REPORTS.values()
        )
    )

    require(
        "Manufacturing assessment document does not exist",
        not ASSESSMENT_DOCUMENT.exists()
    )

    for name, path in DATABASES.items():

        require(
            f"{name}: database exists",
            path.is_file()
        )

        require(
            f"{name}: no SQLite sidecars",
            not sidecars(path)
        )

        checksum = sha256(path)

        HASHES_BEFORE[name] = checksum

        require(
            f"{name}: previous certified checksum preserved",
            checksum
            == PREVIOUS["Database_SHA256_After"][name]
        )


# =====================================================================
# 4. METADATA DISCOVERY
# =====================================================================

def discover_manufacturing_tables():

    section("MANUFACTURING SOURCE METADATA DISCOVERY")

    table_rows = read_csv(TABLE_DICTIONARY)

    column_rows = read_csv(COLUMN_DICTIONARY)

    require(
        "Enterprise table metadata coverage",
        len(table_rows) == 82
    )

    require(
        "Enterprise column metadata coverage",
        len(column_rows) == 922
    )

    for row in table_rows:

        table = get_field(
            row,
            [
                "Table_Name",
                "Table",
                "Source_Table",
                "File_Name"
            ]
        )

        if table.lower().endswith(".csv"):

            table = Path(table).stem

        department = get_field(
            row,
            [
                "Business_Process",
                "Business_Area",
                "Department",
                "Business_Domain",
                "Process_Area"
            ]
        )

        require(
            f"Unique table metadata: {table}",
            table not in TABLE_METADATA
        )

        TABLE_METADATA[table] = {
            "Department": department,
            "Original_Metadata": row
        }

        if "manufactur" in department.lower():

            MANUFACTURING_TABLES.append(table)

    MANUFACTURING_TABLES.sort()

    expected_metric(
        "Manufacturing_Tables",
        len(MANUFACTURING_TABLES)
    )

    for row in column_rows:

        table = get_field(
            row,
            [
                "Table_Name",
                "Table",
                "Source_Table"
            ]
        )

        if table.lower().endswith(".csv"):

            table = Path(table).stem

        column = get_field(
            row,
            [
                "Column_Name",
                "Column",
                "Attribute_Name",
                "Field_Name"
            ]
        )

        key = (table, column)

        require(
            f"Unique column metadata: {table}.{column}",
            key not in COLUMN_METADATA
        )

        COLUMN_METADATA[key] = row

    manufacturing_columns = sum(
        table in MANUFACTURING_TABLES
        for table, column in COLUMN_METADATA
    )

    expected_metric(
        "Manufacturing_Attributes",
        manufacturing_columns
    )

    log("\nManufacturing tables discovered:")

    for index, table in enumerate(
        MANUFACTURING_TABLES,
        start=1
    ):

        log(f"{index:02d}. {table}")


# =====================================================================
# 5. DATABASE INTEGRITY
# =====================================================================

def validate_database_integrity():

    section("DATABASE INTEGRITY AND PRESERVATION")

    for name, path in DATABASES.items():

        with closing(
            readonly_connection(path)
        ) as connection:

            integrity = connection.execute(
                "PRAGMA integrity_check"
            ).fetchall()

            violations = connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()

        require(
            f"{name}: database integrity passed",
            integrity == [("ok",)]
        )

        require(
            f"{name}: zero foreign-key violations",
            not violations
        )


# =====================================================================
# 6. ENTERPRISE SCHEMA RECONCILIATION
# =====================================================================

def validate_enterprise_schema(connection):

    section("ENTERPRISE SCHEMA BASELINE RECONCILIATION")

    tables = [
        row[0]

        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        )
    ]

    business_tables = [
        table
        for table in tables
        if not table.startswith("audit_")
    ]

    audit_tables = [
        table
        for table in tables
        if table.startswith("audit_")
    ]

    expected_metric(
        "Enterprise_Tables",
        len(tables)
    )

    expected_metric(
        "Business_Tables",
        len(business_tables)
    )

    expected_metric(
        "Audit_Tables",
        len(audit_tables)
    )

    require(
        "Exact enterprise metadata table coverage",
        set(business_tables) == set(TABLE_METADATA)
    )

    total_records = 0

    total_attributes = 0

    total_primary_keys = 0

    total_foreign_keys = 0

    for table in business_tables:

        schema = connection.execute(
            f"PRAGMA table_info({quote(table)})"
        ).fetchall()

        foreign_keys = connection.execute(
            f"PRAGMA foreign_key_list({quote(table)})"
        ).fetchall()

        SCHEMAS[table] = schema

        total_records += scalar(
            connection,
            f"SELECT COUNT(*) FROM {quote(table)}"
        )

        total_attributes += len(schema)

        total_primary_keys += int(
            any(row[5] > 0 for row in schema)
        )

        total_foreign_keys += len({
            row[0]
            for row in foreign_keys
        })

        require(
            f"{table}: column metadata reconciled",
            {
                row[1]
                for row in schema
            }
            == {
                column

                for source_table, column
                in COLUMN_METADATA

                if source_table == table
            }
        )

    expected_metric(
        "Enterprise_Records",
        total_records
    )

    expected_metric(
        "Enterprise_Attributes",
        total_attributes
    )

    expected_metric(
        "Enterprise_Primary_Keys",
        total_primary_keys
    )

    expected_metric(
        "Enterprise_Foreign_Keys",
        total_foreign_keys
    )

    view_count = scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM sqlite_master
        WHERE type = 'view'
        """
    )

    expected_metric(
        "Production_Views",
        view_count
    )


# =====================================================================
# 7. MANUFACTURING TABLE INVENTORY
# =====================================================================

def assess_table_inventory(connection):

    section("MANUFACTURING TABLE INVENTORY")

    total_records = 0

    total_columns = 0

    for table in MANUFACTURING_TABLES:

        schema = SCHEMAS[table]

        records = scalar(
            connection,
            f"SELECT COUNT(*) FROM {quote(table)}"
        )

        primary_keys = [
            row[1]

            for row in sorted(
                schema,
                key=lambda row: row[5]
            )

            if row[5] > 0
        ]

        foreign_keys = connection.execute(
            f"PRAGMA foreign_key_list({quote(table)})"
        ).fetchall()

        metadata = TABLE_METADATA[table][
            "Original_Metadata"
        ]

        original_count = get_field(
            metadata,
            [
                "Record_Count",
                "Records",
                "Row_Count",
                "Total_Records",
                "Rows"
            ],
            required=False
        )

        if str(original_count).strip():

            expected_count = int(
                Decimal(
                    str(original_count).replace(",", "")
                )
            )

            require(
                f"{table}: original record count preserved",
                records == expected_count
            )

        else:

            review(
                "Metadata compatibility",
                f"{table}: individual metadata count unavailable",
                "Department-level record totals are still "
                "reconciled against the established baseline."
            )

        require(
            f"{table}: declared primary key available",
            bool(primary_keys)
        )

        TABLE_REGISTER.append({
            "Run_ID": RUN_ID,
            "Table": table,
            "Department": TABLE_METADATA[table]["Department"],
            "Records": records,
            "Columns": len(schema),
            "Cells": records * len(schema),
            "Primary_Key": "|".join(primary_keys),
            "Declared_Foreign_Keys":
                len({row[0] for row in foreign_keys}),
            "Status": "PASS"
        })

        total_records += records

        total_columns += len(schema)

        log(
            f"{table}: {records:,} records; "
            f"{len(schema)} attributes"
        )

    expected_metric(
        "Manufacturing_Records",
        total_records
    )

    expected_metric(
        "Manufacturing_Attributes",
        total_columns
    )

    METRICS["Manufacturing_Cells"] = sum(
        row["Cells"]
        for row in TABLE_REGISTER
    )


# =====================================================================
# 8. PRIMARY KEY ASSESSMENT
# =====================================================================

def assess_primary_keys(connection):

    section("MANUFACTURING PRIMARY KEY VALIDATION")

    for table in MANUFACTURING_TABLES:

        schema = SCHEMAS[table]

        keys = [
            row[1]

            for row in sorted(
                schema,
                key=lambda row: row[5]
            )

            if row[5] > 0
        ]

        key_sql = ", ".join(
            quote(key)
            for key in keys
        )

        null_condition = " OR ".join(
            f"{quote(key)} IS NULL "
            f"OR TRIM(CAST({quote(key)} AS TEXT)) = ''"

            for key in keys
        )

        records = scalar(
            connection,
            f"SELECT COUNT(*) FROM {quote(table)}"
        )

        null_keys = scalar(
            connection,
            f"""
            SELECT COUNT(*)
            FROM {quote(table)}
            WHERE {null_condition}
            """
        )

        distinct_keys = scalar(
            connection,
            f"""
            SELECT COUNT(*)
            FROM (
                SELECT {key_sql}
                FROM {quote(table)}
                GROUP BY {key_sql}
            )
            """
        )

        duplicates = records - distinct_keys

        require(
            f"{table}: zero null primary keys",
            null_keys == 0
        )

        require(
            f"{table}: zero duplicate primary keys",
            duplicates == 0
        )

        KEY_REGISTER.append({
            "Run_ID": RUN_ID,
            "Table": table,
            "Primary_Key": "|".join(keys),
            "Records": records,
            "Distinct_Keys": distinct_keys,
            "Duplicate_Keys": duplicates,
            "Null_Keys": null_keys,
            "Status": "PASS"
        })

    METRICS["Manufacturing_Primary_Keys"] = len(
        KEY_REGISTER
    )

    METRICS["Duplicate_Primary_Keys"] = sum(
        row["Duplicate_Keys"]
        for row in KEY_REGISTER
    )

    METRICS["Null_Primary_Keys"] = sum(
        row["Null_Keys"]
        for row in KEY_REGISTER
    )


# =====================================================================
# 9. FOREIGN KEY AND RELATIONSHIP ASSESSMENT
# =====================================================================

def assess_relationships(connection):

    section("MANUFACTURING RELATIONSHIP ASSESSMENT")

    for child in sorted(SCHEMAS):

        foreign_keys = connection.execute(
            f"PRAGMA foreign_key_list({quote(child)})"
        ).fetchall()

        grouped = {}

        for row in foreign_keys:

            grouped.setdefault(
                row[0],
                []
            ).append(row)

        for relationship_id, parts in grouped.items():

            parts.sort(
                key=lambda row: row[1]
            )

            parent = parts[0][2]

            if not (
                child in MANUFACTURING_TABLES
                or parent in MANUFACTURING_TABLES
            ):

                continue

            child_columns = [
                row[3]
                for row in parts
            ]

            parent_columns = [
                row[4]
                for row in parts
            ]

            require(
                f"{child}: explicit foreign-key target columns",
                all(parent_columns)
            )

            populated_condition = " AND ".join(
                f"c.{quote(column)} IS NOT NULL"

                for column in child_columns
            )

            join_condition = " AND ".join(
                f"p.{quote(parent_column)} "
                f"= c.{quote(child_column)}"

                for child_column, parent_column

                in zip(
                    child_columns,
                    parent_columns
                )
            )

            total_children = scalar(
                connection,
                f"SELECT COUNT(*) FROM {quote(child)}"
            )

            populated = scalar(
                connection,
                f"""
                SELECT COUNT(*)
                FROM {quote(child)} c
                WHERE {populated_condition}
                """
            )

            orphans = scalar(
                connection,
                f"""
                SELECT COUNT(*)
                FROM {quote(child)} c
                WHERE {populated_condition}
                  AND NOT EXISTS (
                      SELECT 1
                      FROM {quote(parent)} p
                      WHERE {join_condition}
                  )
                """
            )

            child_group = ", ".join(
                f"c.{quote(column)}"

                for column in child_columns
            )

            maximum_children = scalar(
                connection,
                f"""
                SELECT COALESCE(MAX(n), 0)
                FROM (
                    SELECT COUNT(*) AS n
                    FROM {quote(child)} c
                    WHERE {populated_condition}
                    GROUP BY {child_group}
                )
                """
            )

            classification = (
                "Internal manufacturing"

                if (
                    child in MANUFACTURING_TABLES
                    and parent in MANUFACTURING_TABLES
                )

                else "Cross-department"
            )

            require(
                f"{parent} -> {child}: zero relationship orphans",
                orphans == 0
            )

            RELATIONSHIP_REGISTER.append({
                "Run_ID": RUN_ID,
                "Parent_Table": parent,
                "Parent_Columns": "|".join(parent_columns),
                "Parent_Department":
                    TABLE_METADATA[parent]["Department"],
                "Child_Table": child,
                "Child_Columns": "|".join(child_columns),
                "Child_Department":
                    TABLE_METADATA[child]["Department"],
                "Relationship_ID": relationship_id,
                "Relationship_Classification": classification,
                "Child_Records": total_children,
                "Populated_Child_Keys": populated,
                "Null_Child_Keys":
                    total_children - populated,
                "Orphan_Keys": orphans,
                "Maximum_Children_Per_Parent":
                    maximum_children,
                "Observed_Cardinality": (
                    "No populated observations"
                    if populated == 0
                    else "One-to-one"
                    if maximum_children == 1
                    else "One-to-many"
                ),
                "Fanout_Risk":
                    maximum_children > 1,
                "Database_Foreign_Key_Declared": True,
                "Analytical_Join_Approved": False,
                "Status": "PASS"
            })

    METRICS["Manufacturing_Relationships"] = len(
        RELATIONSHIP_REGISTER
    )

    METRICS["Internal_Manufacturing_Relationships"] = sum(
        row["Relationship_Classification"]
        == "Internal manufacturing"

        for row in RELATIONSHIP_REGISTER
    )

    METRICS["Cross_Department_Relationships"] = sum(
        row["Relationship_Classification"]
        == "Cross-department"

        for row in RELATIONSHIP_REGISTER
    )

    METRICS["Relationship_Orphans"] = sum(
        row["Orphan_Keys"]
        for row in RELATIONSHIP_REGISTER
    )

    METRICS["Relationship_Observations"] = sum(
        row["Populated_Child_Keys"]
        for row in RELATIONSHIP_REGISTER
    )

    METRICS["Relationships_With_Fanout_Risk"] = sum(
        row["Fanout_Risk"]
        for row in RELATIONSHIP_REGISTER
    )


# =====================================================================
# 10. ATTRIBUTE CLASSIFICATION
# =====================================================================

def classify_attribute(table, column, declared_type):

    metadata = COLUMN_METADATA[(table, column)]

    inferred_type = get_field(
        metadata,
        [
            "Inferred_Data_Type",
            "Inferred_Type",
            "Logical_Data_Type",
            "Data_Type"
        ],
        required=False
    )

    inferred = str(inferred_type).strip().lower()

    # Remove metadata qualifiers before classification.

    inferred = re.sub(
        r"\bcandidate\b",
        "",
        inferred
    ).strip()

    inferred = re.sub(
        r"\s+",
        " ",
        inferred
    )

    tokens = set(
        re.findall(
            r"[a-z]+",
            inferred
        )
    )

    name = normalize(column)

    sql_type = declared_type.strip().upper()

    if "identifier" in tokens:

        category = "Identifier"

    elif tokens.intersection({
        "decimal",
        "integer",
        "numeric",
        "number",
        "float",
        "real",
        "double",
        "bigint",
        "smallint"
    }):

        category = "Numeric"

    elif tokens.intersection({
        "date",
        "datetime",
        "timestamp"
    }):

        category = "Temporal"

    elif tokens.intersection({
        "categorical",
        "category",
        "boolean",
        "bool"
    }):

        category = "Categorical"

    elif tokens.intersection({
        "text",
        "string"
    }):

        category = "Text"

    elif "undetermined" in tokens:

        category = "Undetermined"

    elif name.endswith("id"):

        category = "Identifier"

    elif sql_type in {
        "INTEGER",
        "REAL",
        "NUMERIC",
        "DECIMAL",
        "FLOAT",
        "BIGINT",
        "SMALLINT",
        "DOUBLE"
    }:

        category = "Numeric"

    elif sql_type in {
        "DATE",
        "DATETIME",
        "TIMESTAMP"
    }:

        category = "Temporal"

    else:

        category = "Unclassified"

    return category, inferred_type


def monetary_candidate(column):

    name = normalize(column)

    return any(
        term in name

        for term in (
            "cost",
            "amount",
            "price",
            "expense",
            "value",
            "wage",
            "salary"
        )
    )


# =====================================================================
# 11. FULL ATTRIBUTE PROFILING
# =====================================================================

def assess_columns(connection):

    section("MANUFACTURING ATTRIBUTE AND MISSING VALUE PROFILING")

    total_nulls = 0

    total_blanks = 0

    total_cells = 0

    empty_columns = 0

    classifications = Counter()

    for table in MANUFACTURING_TABLES:

        records = scalar(
            connection,
            f"SELECT COUNT(*) FROM {quote(table)}"
        )

        for schema_row in SCHEMAS[table]:

            _, column, declared_type, notnull, _, pk = (
                schema_row
            )

            identifier = quote(column)

            category, inferred_type = classify_attribute(
                table,
                column,
                declared_type
            )

            result = connection.execute(
                f"""
                SELECT
                    COUNT(*),

                    COUNT({identifier}),

                    COALESCE(
                        SUM(
                            CASE
                                WHEN typeof({identifier}) = 'text'
                                 AND TRIM({identifier}) = ''
                                THEN 1
                                ELSE 0
                            END
                        ),
                        0
                    ),

                    COUNT(DISTINCT {identifier})

                FROM {quote(table)}
                """
            ).fetchone()

            total, populated, blanks, distinct = result

            nulls = total - populated

            missing = nulls + blanks

            missing_pct = (
                missing / total * 100
                if total else 0
            )

            storage_types = connection.execute(
                f"""
                SELECT
                    typeof({identifier}),
                    COUNT(*)
                FROM {quote(table)}
                GROUP BY typeof({identifier})
                """
            ).fetchall()

            require(
                f"{table}.{column}: record coverage",
                total == records
            )

            require(
                f"{table}.{column}: storage type reconciliation",
                sum(
                    count
                    for _, count in storage_types
                ) == total
            )

            require(
                f"{table}.{column}: missing value reconciliation",
                0 <= missing <= total
            )

            classifications[category] += 1

            entirely_empty = (
                total > 0
                and missing == total
            )

            empty_columns += int(entirely_empty)

            COLUMN_REGISTER.append({
                "Run_ID": RUN_ID,
                "Table": table,
                "Column": column,
                "Declared_SQL_Type": declared_type,
                "Original_Inferred_Type": inferred_type,
                "Assessment_Classification": category,
                "Records": total,
                "Non_Null_Values": populated,
                "Null_Values": nulls,
                "Blank_Values": blanks,
                "Distinct_Non_Null_Values": distinct,
                "Missing_Percentage":
                    round(missing_pct, 6),
                "Entirely_Empty": entirely_empty,
                "Primary_Key": pk > 0,
                "Not_Null_Constraint": bool(notnull),
                "Storage_Types": json.dumps(
                    dict(storage_types)
                ),
                "Monetary_Name_Candidate":
                    category == "Numeric"
                    and monetary_candidate(column),
                "Status": "PASS"
            })

            if missing:

                MISSING_REGISTER.append({
                    "Run_ID": RUN_ID,
                    "Table": table,
                    "Column": column,
                    "Records": total,
                    "Null_Values": nulls,
                    "Blank_Values": blanks,
                    "Missing_Values": missing,
                    "Missing_Percentage":
                        round(missing_pct, 6),
                    "Entirely_Empty": entirely_empty,
                    "Missing_Value_Interpretation":
                        "Business review required",
                    "Imputation_Performed": False
                })

            total_nulls += nulls

            total_blanks += blanks

            total_cells += total

    require(
        "All manufacturing attributes profiled",
        len(COLUMN_REGISTER) == 131
    )

    require(
        "All manufacturing cells covered",
        total_cells == METRICS["Manufacturing_Cells"]
    )

    METRICS.update({
        "Manufacturing_Null_Cells": total_nulls,

        "Manufacturing_Blank_Cells": total_blanks,

        "Manufacturing_Missing_Cells":
            total_nulls + total_blanks,

        "Manufacturing_Missing_Percentage": round(
            (total_nulls + total_blanks)
            / total_cells * 100,
            6
        ) if total_cells else 0,

        "Entirely_Empty_Attributes": empty_columns,

        "Attribute_Classifications":
            dict(classifications)
    })


# =====================================================================
# 12. EXACT NUMERIC PRECISION ASSESSMENT
# =====================================================================

def validate_attribute_classification():

    section("ATTRIBUTE CLASSIFICATION QUALITY CONTROL")

    classifications = Counter(
        row["Assessment_Classification"]
        for row in COLUMN_REGISTER
    )

    require(
        "All 131 manufacturing attributes classified",
        sum(classifications.values()) == 131
    )

    require(
        "No unclassified manufacturing attributes",
        classifications.get("Unclassified", 0) == 0
    )

    require(
        "Manufacturing numeric attributes identified",
        classifications.get("Numeric", 0) > 0
    )

    require(
        "Manufacturing temporal attributes identified",
        classifications.get("Temporal", 0) > 0
    )

    for row in COLUMN_REGISTER:

        inferred = str(
            row["Original_Inferred_Type"]
        ).lower()

        tokens = set(
            re.findall(r"[a-z]+", inferred)
        )

        category = row[
            "Assessment_Classification"
        ]

        if "identifier" in tokens:

            expected = "Identifier"

        elif tokens.intersection({
            "decimal",
            "integer",
            "numeric",
            "number",
            "float",
            "real",
            "double",
            "bigint",
            "smallint"
        }):

            expected = "Numeric"

        elif tokens.intersection({
            "date",
            "datetime",
            "timestamp"
        }):

            expected = "Temporal"

        else:

            continue

        require(
            f"{row['Table']}.{row['Column']}: "
            f"metadata classification reconciled",
            category == expected,
            f"Metadata={inferred}; "
            f"Expected={expected}; "
            f"Actual={category}"
        )

    profiles = {
        (row["Table"], row["Column"]): row
        for row in COLUMN_REGISTER
    }

    batch_quantity = profiles.get(
        ("BillOfMaterial", "StandardBatchQuantity"),
        {}
    )

    require(
        "StandardBatchQuantity classified as numeric",
        batch_quantity.get(
            "Assessment_Classification"
        ) == "Numeric"
    )

    METRICS[
        "Attribute_Classification_Validation_Passed"
    ] = True

    log("\nCorrected attribute classifications:")

    for category, count in sorted(
        classifications.items()
    ):

        log(f"{category}: {count}")

    log(
        "Attribute classification validation completed."
    )


def assess_numeric_attributes(connection):

    section("EXACT MANUFACTURING NUMERIC PRECISION")

    for profile in COLUMN_REGISTER:

        if profile["Assessment_Classification"] != "Numeric":

            continue

        table = profile["Table"]

        column = profile["Column"]

        populated = 0

        nulls = 0

        blanks = 0

        invalid = 0

        negatives = 0

        zeros = 0

        maximum_scale = 0

        minimum = None

        maximum = None

        total = Decimal("0")

        absolute_total = Decimal("0")

        invalid_examples = []

        with localcontext() as context:

            context.prec = 100

            for (value,) in connection.execute(
                f"""
                SELECT {quote(column)}
                FROM {quote(table)}
                """
            ):

                if value is None:

                    nulls += 1

                    continue

                if is_blank(value):

                    blanks += 1

                    continue

                try:

                    number = parse_decimal(value)

                except (
                    InvalidOperation,
                    ValueError,
                    TypeError
                ):

                    invalid += 1

                    if len(invalid_examples) < 5:

                        invalid_examples.append(str(value))

                    continue

                populated += 1

                total += number

                absolute_total += abs(number)

                negatives += int(number < 0)

                zeros += int(number == 0)

                maximum_scale = max(
                    maximum_scale,
                    max(
                        0,
                        -number.as_tuple().exponent
                    )
                )

                minimum = (
                    number
                    if minimum is None
                    else min(minimum, number)
                )

                maximum = (
                    number
                    if maximum is None
                    else max(maximum, number)
                )

        require(
            f"{table}.{column}: numeric coverage",
            populated + nulls + blanks + invalid
            == profile["Records"]
        )

        require(
            f"{table}.{column}: zero invalid numeric values",
            invalid == 0,
            f"Examples={invalid_examples}"
        )

        with localcontext() as context:

            context.prec = 100

            multiplier = 10 ** maximum_scale

            scaled_absolute_total = (
                absolute_total * Decimal(multiplier)
            )

        safe_integer = (
            scaled_absolute_total
            <= Decimal(9223372036854775807)
        )

        record = {
            "Run_ID": RUN_ID,
            "Table": table,
            "Column": column,
            "Populated_Values": populated,
            "Null_Values": nulls,
            "Blank_Values": blanks,
            "Invalid_Values": invalid,
            "Negative_Values": negatives,
            "Zero_Values": zeros,
            "Minimum":
                str(minimum)
                if minimum is not None else "",
            "Maximum":
                str(maximum)
                if maximum is not None else "",
            "Maximum_Observed_Decimal_Scale":
                maximum_scale,
            "Exact_Diagnostic_Total": str(total),
            "Exact_Absolute_Total": str(absolute_total),
            "Candidate_Integer_Multiplier":
                multiplier,
            "Candidate_Integer_Aggregation_Safe":
                safe_integer,
            "Business_Aggregation_Approved": False,
            "Status": "PASS"
        }

        NUMERIC_REGISTER.append(record)

        if not safe_integer:

            review(
                "Numeric precision",
                f"{table}.{column}: scaled integer overflow risk",
                "Use exact decimal calculations or a "
                "separately validated aggregation method."
            )

        if negatives:

            review(
                "Numeric interpretation",
                f"{table}.{column}: negative values observed",
                f"{negatives:,} negative values. "
                "Do not automatically classify as errors."
            )

        if monetary_candidate(column):

            monetary = dict(record)

            monetary.update({
                "Classification":
                    "Potential monetary attribute",
                "Reporting_Currency": "Unconfirmed",
                "Currency_Confirmed": False,
                "Accounting_Recognition_Approved": False,
                "Monetary_Classification_Approved": False,
                "Two_Decimal_Representation_Possible":
                    maximum_scale <= 2
            })

            MONETARY_REGISTER.append(monetary)

    METRICS["Numeric_Attributes_Assessed"] = len(
        NUMERIC_REGISTER
    )

    METRICS["Numeric_Values_Assessed"] = sum(
        row["Populated_Values"]
        for row in NUMERIC_REGISTER
    )

    METRICS["Invalid_Numeric_Values"] = sum(
        row["Invalid_Values"]
        for row in NUMERIC_REGISTER
    )

    METRICS["Potential_Monetary_Attributes"] = len(
        MONETARY_REGISTER
    )

    METRICS["Potential_Monetary_Values"] = sum(
        row["Populated_Values"]
        for row in MONETARY_REGISTER
    )


# =====================================================================
# 13. TEMPORAL ATTRIBUTE ASSESSMENT
# =====================================================================

def parse_temporal(value):

    text = str(value).strip()

    try:

        parsed = date.fromisoformat(text)

        return parsed.isoformat()

    except ValueError:

        pass

    try:

        parsed = datetime.fromisoformat(
            text.replace("Z", "+00:00")
        )

        return parsed.date().isoformat()

    except ValueError:

        raise ValueError(
            f"Unsupported temporal format: {text}"
        )


def assess_temporal_attributes(connection):

    section("MANUFACTURING TEMPORAL ATTRIBUTE ASSESSMENT")

    for profile in COLUMN_REGISTER:

        if profile["Assessment_Classification"] != "Temporal":

            continue

        table = profile["Table"]

        column = profile["Column"]

        valid = 0

        invalid = 0

        missing = 0

        minimum = None

        maximum = None

        years = Counter()

        invalid_examples = []

        for (value,) in connection.execute(
            f"""
            SELECT {quote(column)}
            FROM {quote(table)}
            """
        ):

            if value is None or is_blank(value):

                missing += 1

                continue

            try:

                parsed = parse_temporal(value)

            except ValueError:

                invalid += 1

                if len(invalid_examples) < 5:

                    invalid_examples.append(str(value))

                continue

            valid += 1

            years[parsed[:4]] += 1

            minimum = (
                parsed
                if minimum is None
                else min(minimum, parsed)
            )

            maximum = (
                parsed
                if maximum is None
                else max(maximum, parsed)
            )

        require(
            f"{table}.{column}: temporal coverage",
            valid + invalid + missing
            == profile["Records"]
        )

        require(
            f"{table}.{column}: temporal parsing passed",
            invalid == 0,
            f"Invalid examples={invalid_examples}"
        )

        TEMPORAL_REGISTER.append({
            "Run_ID": RUN_ID,
            "Table": table,
            "Column": column,
            "Records": profile["Records"],
            "Valid_Values": valid,
            "Missing_Values": missing,
            "Invalid_Values": invalid,
            "Earliest_Date": minimum or "",
            "Latest_Date": maximum or "",
            "Year_Distribution": json.dumps(
                dict(sorted(years.items()))
            ),
            "Timezone_Interpretation_Approved": False,
            "Business_Date_Role_Approved": False,
            "Status": "PASS"
        })

    METRICS["Temporal_Attributes_Assessed"] = len(
        TEMPORAL_REGISTER
    )

    METRICS["Temporal_Values_Assessed"] = sum(
        row["Valid_Values"]
        for row in TEMPORAL_REGISTER
    )

    METRICS["Invalid_Temporal_Values"] = sum(
        row["Invalid_Values"]
        for row in TEMPORAL_REGISTER
    )


# =====================================================================
# 14. CATEGORICAL ATTRIBUTE ASSESSMENT
# =====================================================================

def assess_categorical_attributes(connection):

    section("MANUFACTURING CATEGORICAL DISTRIBUTIONS")

    attributes_assessed = 0

    for profile in COLUMN_REGISTER:

        if profile["Assessment_Classification"] != "Categorical":

            continue

        table = profile["Table"]

        column = profile["Column"]

        attributes_assessed += 1

        distribution = connection.execute(
            f"""
            SELECT
                {quote(column)},
                COUNT(*) AS Frequency
            FROM {quote(table)}
            GROUP BY {quote(column)}
            ORDER BY Frequency DESC, {quote(column)}
            """
        ).fetchall()

        require(
            f"{table}.{column}: category counts reconciled",
            sum(
                count
                for _, count in distribution
            ) == profile["Records"]
        )

        # Avoid publishing high-cardinality free-text values.
        # The full distribution is counted but only the
        # leading categories are included in the report.

        limit = 30

        published = distribution[:limit]

        for rank, (value, count) in enumerate(
            published,
            start=1
        ):

            CATEGORICAL_REGISTER.append({
                "Run_ID": RUN_ID,
                "Table": table,
                "Column": column,
                "Category_Rank": rank,
                "Category_Value":
                    "<NULL>"
                    if value is None
                    else str(value),
                "Frequency": count,
                "Percentage": round(
                    count / profile["Records"] * 100,
                    6
                ) if profile["Records"] else 0,
                "Total_Distinct_Groups":
                    len(distribution),
                "Distribution_Truncated":
                    len(distribution) > limit,
                "Business_Interpretation_Approved":
                    False
            })

        if len(distribution) > limit:

            remaining = sum(
                count

                for _, count

                in distribution[limit:]
            )

            CATEGORICAL_REGISTER.append({
                "Run_ID": RUN_ID,
                "Table": table,
                "Column": column,
                "Category_Rank": "Remaining",
                "Category_Value": "<OTHER GROUPS>",
                "Frequency": remaining,
                "Percentage": round(
                    remaining
                    / profile["Records"] * 100,
                    6
                ) if profile["Records"] else 0,
                "Total_Distinct_Groups":
                    len(distribution),
                "Distribution_Truncated": True,
                "Business_Interpretation_Approved":
                    False
            })

    METRICS["Categorical_Attributes_Assessed"] = (
        attributes_assessed
    )

    METRICS["Categorical_Profile_Records"] = len(
        CATEGORICAL_REGISTER
    )


# =====================================================================
# 15. MANUFACTURING ANALYTICAL CAPABILITY SCREENING
# =====================================================================

def assess_analytical_candidates():

    section("MANUFACTURING ANALYTICAL CAPABILITY SCREENING")

    # These are exploratory business areas.
    # They are not replacements for the original
    # enterprise MFG01-MFG10 KPI definitions.

    business_areas = {
        "Production volume": [
            "quantity",
            "produced",
            "completed",
            "output"
        ],

        "Production scheduling": [
            "schedule",
            "planned",
            "startdate",
            "enddate",
            "duedate"
        ],

        "Production completion": [
            "completed",
            "closed",
            "finish",
            "status"
        ],

        "Manufacturing costs": [
            "cost",
            "amount",
            "expense"
        ],

        "Material consumption": [
            "material",
            "component",
            "consum",
            "issued",
            "bom"
        ],

        "Labour productivity": [
            "labor",
            "labour",
            "employee",
            "hours",
            "duration"
        ],

        "Capacity and resource utilisation": [
            "capacity",
            "workcenter",
            "machine",
            "available",
            "calendar"
        ],

        "Quality and production losses": [
            "quality",
            "scrap",
            "reject",
            "defect",
            "rework",
            "yield"
        ],

        "Operational bottlenecks": [
            "operation",
            "sequence",
            "duration",
            "delay",
            "queue"
        ],

        "Cross-department integration": [
            "itemid",
            "warehouseid",
            "employeeid",
            "journal",
            "accountid"
        ]
    }

    areas_with_candidates = 0

    for area, terms in business_areas.items():

        matches = []

        for profile in COLUMN_REGISTER:

            table = profile["Table"]

            column = profile["Column"]

            field_name = normalize(column)

            matched_terms = [
                term

                for term in terms

                if normalize(term) in field_name
            ]

            if not matched_terms:

                continue

            if profile["Entirely_Empty"]:

                continue

            matches.append({
                "Run_ID": RUN_ID,
                "Business_Area": area,
                "Candidate_Table": table,
                "Candidate_Column": column,
                "Attribute_Classification":
                    profile["Assessment_Classification"],
                "Matched_Terms": "|".join(matched_terms),
                "Missing_Percentage":
                    profile["Missing_Percentage"],
                "Evidence_Type":
                    "Attribute-name screening",
                "Feasibility_Status":
                    "Candidate - definition review required",
                "Metric_Formula_Confirmed": False,
                "Business_KPI_Certified": False
            })

        if matches:

            areas_with_candidates += 1

            CANDIDATE_REGISTER.extend(matches)

        else:

            CANDIDATE_REGISTER.append({
                "Run_ID": RUN_ID,
                "Business_Area": area,
                "Candidate_Table": "",
                "Candidate_Column": "",
                "Attribute_Classification": "",
                "Matched_Terms": "",
                "Missing_Percentage": "",
                "Evidence_Type":
                    "Attribute-name screening",
                "Feasibility_Status":
                    "No direct attribute-name match",
                "Metric_Formula_Confirmed": False,
                "Business_KPI_Certified": False
            })

            review(
                "Analytical feasibility",
                f"{area}: no direct field-name match",
                "Further schema and relationship review "
                "is required before declaring infeasibility."
            )

    METRICS["Analytical_Business_Areas_Screened"] = len(
        business_areas
    )

    METRICS["Business_Areas_With_Field_Candidates"] = (
        areas_with_candidates
    )

    METRICS["Analytical_Field_Candidates"] = sum(
        bool(row["Candidate_Column"])
        for row in CANDIDATE_REGISTER
    )

    METRICS["Confirmed_Manufacturing_Metric_Formulas"] = 0

    METRICS["Manufacturing_KPIs_Certified"] = 0


# =====================================================================
# 16. BUSINESS GOVERNANCE AND REVIEW REQUIREMENTS
# =====================================================================

def establish_governance():

    section("MANUFACTURING BUSINESS GOVERNANCE")

    items = [
        (
            "KPI continuity",
            "Original enterprise manufacturing KPI register",
            "Preserve the original MFG01-MFG10 identifiers. "
            "Any revised definition must be documented "
            "and reconciled during Script 31."
        ),

        (
            "Currency",
            "Enterprise reporting currency remains unconfirmed",
            "Do not infer a common reporting currency."
        ),

        (
            "Manufacturing costs",
            "Cost recognition and classification require review",
            "Distinguish planned, standard, actual, material, "
            "labour and overhead costs where supported."
        ),

        (
            "Units of measure",
            "Cross-item quantity aggregation not approved",
            "Do not combine incompatible units or items."
        ),

        (
            "Production performance",
            "Production completion definitions require review",
            "Define eligible production orders, completed "
            "quantities and reporting denominators."
        ),

        (
            "Capacity",
            "Capacity utilisation formula not confirmed",
            "Confirm available capacity, calendar coverage, "
            "planned time and actual productive time."
        ),

        (
            "Quality",
            "Quality KPI feasibility remains provisional",
            "Confirm availability of reliable defect, scrap "
            "and inspection observations."
        ),

        (
            "Relationship governance",
            "Analytical joins remain unapproved",
            "Validate join grain and fanout before combining "
            "manufacturing facts."
        ),

        (
            "Financial integration",
            "Manufacturing-to-ledger integration not approved",
            "Do not classify operational cost totals as "
            "recognised accounting expenses."
        ),

        (
            "Temporal governance",
            "Manufacturing reporting cutoff not established",
            "Determine a defensible reporting cutoff from "
            "actual manufacturing source dates."
        ),

        (
            "Data quality",
            "Missing values require business interpretation",
            "Do not impute, delete or replace missing values "
            "during source assessment."
        ),

        (
            "Predictive analytics",
            "Future-information leakage must be prevented",
            "Distinguish planned, actual and post-completion "
            "attributes before predictive modelling."
        ),

        (
            "Publication",
            "Public portfolio disclosure requires review",
            "The dataset is an educational business case. "
            "Confirm redistribution rights before publication."
        )
    ]

    for category, description, details in items:

        review(
            category,
            description,
            details
        )

    METRICS["Governance_Review_Items"] = len(
        GOVERNANCE_REGISTER
    )


# =====================================================================
# 17. FINAL DATABASE AND EVIDENCE PRESERVATION
# =====================================================================

def validate_preservation():

    section("FINAL DATABASE AND EVIDENCE PRESERVATION")

    for name, path in DATABASES.items():

        if name not in HASHES_BEFORE:

            continue

        actual = sha256(path)

        HASHES_AFTER[name] = actual

        unchanged = (
            actual == HASHES_BEFORE[name]
        )

        control(
            f"{name}: database unchanged",
            unchanged
        )

        control(
            f"{name}: no SQLite sidecars after assessment",
            not sidecars(path)
        )

        PRESERVATION_REGISTER.append({
            "Run_ID": RUN_ID,
            "Database": name,
            "Path": str(path),
            "SHA256_Before": HASHES_BEFORE[name],
            "SHA256_After": actual,
            "Unchanged": unchanged,
            "Status":
                "PASS" if unchanged else "FAIL"
        })

    for filename, checksum in INPUT_HASHES.items():

        path = Path(filename)

        control(
            f"Input evidence preserved: {path.name}",
            path.is_file()
            and sha256(path) == checksum
        )

    METRICS["Databases_Preserved"] = sum(
        HASHES_AFTER.get(name) == checksum

        for name, checksum

        in HASHES_BEFORE.items()
    )

    METRICS["Input_Evidence_Files_Verified"] = len(
        INPUT_HASHES
    )


# =====================================================================
# 18. TECHNICAL COMPLETION CRITERIA
# =====================================================================

def technical_status():

    return (
        bool(CONTROLS)

        and all(
            row["Status"] == "PASS"
            for row in CONTROLS
        )

        and not any(
            row["Severity"] == "CRITICAL"
            for row in EXCEPTIONS
        )

        and len(MANUFACTURING_TABLES) == 15

        and len(TABLE_REGISTER) == 15

        and len(COLUMN_REGISTER) == 131

        and len(KEY_REGISTER) == 15

        and METRICS.get("Manufacturing_Records")
        == 329249

        and METRICS.get("Duplicate_Primary_Keys") == 0

        and METRICS.get("Null_Primary_Keys") == 0

        and METRICS.get("Relationship_Orphans") == 0

        and METRICS.get("Invalid_Numeric_Values") == 0

        and METRICS.get("Invalid_Temporal_Values") == 0

        and len(HASHES_AFTER) == 4

        and HASHES_BEFORE == HASHES_AFTER
    )


# =====================================================================
# 19. ASSESSMENT DOCUMENTATION
# =====================================================================

def generate_documentation():

    section("MANUFACTURING ASSESSMENT DOCUMENTATION")

    require(
        "Technical assessment requirements satisfied",
        technical_status()
    )

    path = ARCHIVE / ASSESSMENT_DOCUMENT.name

    lines = [
        "# Manufacturing and Production",
        "## Source Data Assessment",
        "",
        "| Document attribute | Value |",
        "|---|---|",
        "| Project | Enterprise Business Health Intelligence |",
        "| Stage | 4.7.5.1 |",
        "| Version | 1.1 |",
        f"| Assessment run | {RUN_ID} |",
        f"| Assessment date | {datetime.now().date()} |",
        "| Technical status | PASSED |",
        "| Business metric approval | Pending |",
        "",
        "## 1. Executive assessment",
        "",
        "The manufacturing source assessment establishes "
        "the technical foundation for subsequent production "
        "performance analysis, manufacturing metric definition "
        "and SQL analytical modelling.",
        "",
        "The source represents an educational enterprise "
        "dataset rather than verified internal company records.",
        "",
        "## 2. Manufacturing source inventory",
        "",
        "| Table | Records | Attributes | Primary key |",
        "|---|---:|---:|---|"
    ]

    for row in TABLE_REGISTER:

        lines.append(
            f"| {row['Table']} "
            f"| {row['Records']:,} "
            f"| {row['Columns']} "
            f"| {row['Primary_Key']} |"
        )

    lines.extend([
        "",
        "## 3. Source data quality",
        "",
        f"- Source tables: {len(TABLE_REGISTER)}.",
        f"- Source records: "
        f"{METRICS['Manufacturing_Records']:,}.",
        f"- Source attributes: "
        f"{METRICS['Manufacturing_Attributes']}.",
        f"- Source cells: "
        f"{METRICS['Manufacturing_Cells']:,}.",
        f"- Missing cells: "
        f"{METRICS['Manufacturing_Missing_Cells']:,}.",
        f"- Missing percentage: "
        f"{METRICS['Manufacturing_Missing_Percentage']}%.",
        f"- Entirely empty attributes: "
        f"{METRICS['Entirely_Empty_Attributes']}.",
        "",
        "Missing observations have been preserved and "
        "require contextual business interpretation.",
        "",
        "## 4. Relationship assessment",
        "",
        "| Parent | Child | Classification | Cardinality |",
        "|---|---|---|---|"
    ])

    for row in RELATIONSHIP_REGISTER:

        lines.append(
            f"| {row['Parent_Table']} "
            f"| {row['Child_Table']} "
            f"| {row['Relationship_Classification']} "
            f"| {row['Observed_Cardinality']} |"
        )

    lines.extend([
        "",
        "Declared database relationships have been "
        "technically assessed. Analytical joins have "
        "not been approved.",
        "",
        "## 5. Numeric precision",
        "",
        "| Attribute | Populated values | Decimal scale |",
        "|---|---:|---:|"
    ])

    for row in NUMERIC_REGISTER:

        lines.append(
            f"| {row['Table']}.{row['Column']} "
            f"| {row['Populated_Values']:,} "
            f"| {row['Maximum_Observed_Decimal_Scale']} |"
        )

    lines.extend([
        "",
        "Exact diagnostic totals are not automatically "
        "valid business measures. Monetary and quantity "
        "aggregation requires separate approval.",
        "",
        "## 6. Temporal coverage",
        "",
        "| Attribute | Earliest date | Latest date |",
        "|---|---|---|"
    ])

    for row in TEMPORAL_REGISTER:

        lines.append(
            f"| {row['Table']}.{row['Column']} "
            f"| {row['Earliest_Date']} "
            f"| {row['Latest_Date']} |"
        )

    lines.extend([
        "",
        "## 7. Analytical capability screening",
        "",
        "| Business area | Candidate fields |",
        "|---|---:|"
    ])

    candidate_counts = Counter(
        row["Business_Area"]

        for row in CANDIDATE_REGISTER

        if row["Candidate_Column"]
    )

    areas = sorted({
        row["Business_Area"]
        for row in CANDIDATE_REGISTER
    })

    for area in areas:

        lines.append(
            f"| {area} | {candidate_counts[area]} |"
        )

    lines.extend([
        "",
        "Field-name screening is exploratory and does "
        "not establish confirmed KPI feasibility.",
        "",
        "## 8. Governance and review requirements",
        "",
        "| Category | Review requirement |",
        "|---|---|"
    ])

    for row in GOVERNANCE_REGISTER:

        description = str(
            row["Description"]
        ).replace("|", "/")

        lines.append(
            f"| {row['Category']} "
            f"| {description} |"
        )

    lines.extend([
        "",
        "## 9. Assessment limitations",
        "",
        "- No manufacturing business KPIs are certified.",
        "- No manufacturing SQL views have been created.",
        "- No analytical relationships have been activated.",
        "- No source records have been modified.",
        "- Enterprise reporting currency remains unconfirmed.",
        "- Manufacturing cost recognition requires review.",
        "- Production and capacity definitions remain provisional.",
        "- Numeric totals are diagnostic rather than approved KPIs.",
        "",
        "## 10. Next development stage",
        "",
        "Stage 4.7.5.2 — Manufacturing Metric Definition.",
        "",
        "The next stage will establish metric formulas, "
        "analytical grain, reporting denominators, source "
        "relationships and defensible benchmark calculations."
    ])

    path.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    require(
        "Manufacturing assessment document generated",
        path.is_file()
        and path.stat().st_size > 0
    )

    return path


# =====================================================================
# 20. REPORT GENERATION
# =====================================================================

def write_reports():

    registers = {
        "prerequisites": PREREQUISITES,
        "tables": TABLE_REGISTER,
        "columns": COLUMN_REGISTER,
        "keys": KEY_REGISTER,
        "relationships": RELATIONSHIP_REGISTER,
        "missing": MISSING_REGISTER,
        "numeric": NUMERIC_REGISTER,
        "monetary": MONETARY_REGISTER,
        "temporal": TEMPORAL_REGISTER,
        "categorical": CATEGORICAL_REGISTER,
        "candidates": CANDIDATE_REGISTER,
        "governance": GOVERNANCE_REGISTER,
        "preservation": PRESERVATION_REGISTER,
        "controls": CONTROLS,
        "exceptions": EXCEPTIONS
    }

    for key, records in registers.items():

        write_csv(
            ARCHIVE / REPORTS[key],
            records
        )


def generate_summary(passed, published):

    complete = passed and published

    lines = [
        "=" * 78,
        "MANUFACTURING AND PRODUCTION DATA ASSESSMENT",
        "STAGE 4.7.5.1",
        "=" * 78,
        f"Run ID: {RUN_ID}",
        f"Previous Procurement Certification Run: "
        f"{PREVIOUS_RUN_ID}",
        "",
        (
            "Status: PASSED - MANUFACTURING ASSESSMENT COMPLETED"
            if complete
            else "Status: FAILED OR PUBLICATION INCOMPLETE"
        ),
        "",
        f"Validation Controls Assessed: {len(CONTROLS)}",
        f"Validation Controls Passed: "
        f"{sum(row['Status'] == 'PASS' for row in CONTROLS)}",
        f"Validation Controls Failed: "
        f"{sum(row['Status'] == 'FAIL' for row in CONTROLS)}",
        f"Critical Exceptions: "
        f"{sum(row['Severity'] == 'CRITICAL' for row in EXCEPTIONS)}",
        f"Review Exceptions: "
        f"{sum(row['Severity'] == 'REVIEW' for row in EXCEPTIONS)}",
        "",
        "MANUFACTURING SOURCE INVENTORY",
        "-" * 78
    ]

    for row in TABLE_REGISTER:

        lines.append(
            f"{row['Table']}: "
            f"{row['Records']:,} records; "
            f"{row['Columns']} attributes"
        )

    lines.extend([
        "",
        "ASSESSMENT METRICS",
        "-" * 78
    ])

    for key, value in METRICS.items():

        lines.append(
            f"{key.replace('_', ' ')}: {value}"
        )

    lines.extend([
        "",
        "FINAL TECHNICAL STATUS",
        "-" * 78,
        f"Technical Validation Passed: {passed}",
        f"Stage 4.7.5.1 Technically Completed: {complete}",
        f"Evidence Publication Completed: {published}",
        f"All Databases Unchanged: "
        f"{len(HASHES_AFTER) == 4 and HASHES_BEFORE == HASHES_AFTER}",
        "Source Data Modifications: 0",
        "Manufacturing SQL Views Created: 0",
        "New Database Foreign Keys Created: 0",
        "Business Metric Approval Completed: False",
        "Manufacturing KPIs Certified: 0",
        "Enterprise Reporting Currency Confirmed: False",
        "Financial Integration Approved: False",
        f"Ready For Manufacturing Metric Definition: {complete}",
        f"Ready For Script 31: {complete}",
        f"Execution Time Seconds: "
        f"{time.perf_counter() - START_TIME:.2f}",
        f"Assessment Documentation: {ASSESSMENT_DOCUMENT}",
        f"Run Archive: {ARCHIVE}"
    ])

    return "\n".join(lines)


def generate_certificate(passed, published, document):

    complete = passed and published

    report_hashes = {}

    for key, filename in REPORTS.items():

        if key in ("certificate", "log"):

            continue

        path = ARCHIVE / filename

        if path.is_file():

            report_hashes[filename] = sha256(path)

    certificate = {
        "Project":
            "Enterprise Business Health Intelligence",

        "Stage":
            "4.7.5.1",

        "Script":
            "30_manufacturing_data_assessment.py",

        "Version":
            "1.1",

        "Run_ID":
            RUN_ID,

        "Previous_Procurement_Certification_Run_ID":
            PREVIOUS_RUN_ID,

        "Status":
            "PASSED - MANUFACTURING ASSESSMENT COMPLETED"
            if complete
            else "FAILED OR PUBLICATION INCOMPLETE",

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
            sum(
                row["Severity"] == "CRITICAL"
                for row in EXCEPTIONS
            ),

        "Review_Exceptions":
            sum(
                row["Severity"] == "REVIEW"
                for row in EXCEPTIONS
            ),

        "Technical_Validation_Passed":
            passed,

        "Stage_4_7_5_1_Technically_Completed":
            complete,

        "Ready_For_Manufacturing_Metric_Definition":
            complete,

        "Ready_For_Script_31":
            complete,

        "Manufacturing_Source_Tables":
            MANUFACTURING_TABLES,

        "Database_SHA256_Before":
            HASHES_BEFORE,

        "Database_SHA256_After":
            HASHES_AFTER,

        "All_Databases_Unchanged":
            len(HASHES_AFTER) == 4
            and HASHES_BEFORE == HASHES_AFTER,

        "Source_Data_Modifications":
            0,

        "Manufacturing_SQL_Views_Created":
            0,

        "New_Database_Foreign_Keys_Created":
            0,

        "Business_Metric_Approval_Completed":
            False,

        "Manufacturing_KPIs_Certified":
            0,

        "Enterprise_Reporting_Currency_Confirmed":
            False,

        "Financial_Integration_Approved":
            False,

        "Assessment_Metrics":
            METRICS,

        "Input_Evidence_SHA256":
            INPUT_HASHES,

        "Validation_Report_SHA256":
            report_hashes,

        "Assessment_Document":
            document.name
            if document is not None else None,

        "Assessment_Document_SHA256":
            sha256(document)
            if document is not None
            and document.is_file()
            else None,

        "Evidence_Publication_Completed":
            published,

        "Completion_Date":
            datetime.now().isoformat(timespec="seconds")
    }

    (ARCHIVE / REPORTS["certificate"]).write_text(
        json.dumps(
            certificate,
            indent=4,
            default=str
        ),
        encoding="utf-8"
    )


# =====================================================================
# 21. CONTROLLED PUBLICATION
# =====================================================================

def copy_exclusive(source, destination, published):

    expected_hash = sha256(source)

    with source.open("rb") as input_file:

        with destination.open("xb") as output_file:

            published.append(
                (destination, None)
            )

            shutil.copyfileobj(
                input_file,
                output_file
            )

    actual_hash = sha256(destination)

    if actual_hash != expected_hash:

        raise RuntimeError(
            f"Publication checksum mismatch: {destination}"
        )

    published[-1] = (
        destination,
        actual_hash
    )


def publish_assessment(document):

    section("CONTROLLED MANUFACTURING EVIDENCE PUBLICATION")

    require(
        "All assessment controls passed before publication",
        technical_status()
    )

    require(
        "No assessment document collision",
        not ASSESSMENT_DOCUMENT.exists()
    )

    require(
        "No assessment report collision",
        not any(
            (VALIDATION / filename).exists()
            for filename in REPORTS.values()
        )
    )

    published = []

    try:

        for name, path in DATABASES.items():

            require(
                f"{name}: final publication checksum preserved",
                sha256(path) == HASHES_BEFORE[name]
                and not sidecars(path)
            )

        copy_exclusive(
            document,
            ASSESSMENT_DOCUMENT,
            published
        )

        write_reports()

        for key, filename in REPORTS.items():

            if key in (
                "summary",
                "certificate",
                "log"
            ):

                continue

            copy_exclusive(
                ARCHIVE / filename,
                VALIDATION / filename,
                published
            )

        summary = generate_summary(
            True,
            True
        )

        (ARCHIVE / REPORTS["summary"]).write_text(
            summary,
            encoding="utf-8"
        )

        (ARCHIVE / REPORTS["log"]).write_text(
            "\n".join(LOG_LINES)
            + "\n\n"
            + summary,
            encoding="utf-8"
        )

        generate_certificate(
            True,
            True,
            document
        )

        # Publish the machine-readable certificate last.

        for key in (
            "summary",
            "log",
            "certificate"
        ):

            filename = REPORTS[key]

            copy_exclusive(
                ARCHIVE / filename,
                VALIDATION / filename,
                published
            )

        return True

    except Exception:

        for path, checksum in reversed(published):

            try:

                if not path.exists():

                    continue

                if (
                    checksum is not None
                    and sha256(path) == checksum
                ):

                    path.unlink()

                else:

                    log(
                        f"PUBLICATION CLEANUP REVIEW: {path}"
                    )

            except OSError as error:

                log(
                    f"CLEANUP WARNING: {path}: {error}"
                )

        raise


# =====================================================================
# 22. MAIN EXECUTION
# =====================================================================

def main():

    section(
        "MANUFACTURING AND PRODUCTION DATA ASSESSMENT"
    )

    log(f"Run ID: {RUN_ID}")

    log(f"Project Directory: {ROOT}")

    completed = False

    published = False

    document = None

    try:

        validate_prerequisites()

        discover_manufacturing_tables()

        validate_database_integrity()

        with closing(
            readonly_connection(PRODUCTION)
        ) as connection:

            connection.execute("BEGIN")

            validate_enterprise_schema(connection)

            assess_table_inventory(connection)

            assess_primary_keys(connection)

            assess_relationships(connection)

            assess_columns(connection)

            validate_attribute_classification()

            assess_numeric_attributes(connection)

            assess_temporal_attributes(connection)

            assess_categorical_attributes(connection)

            require(
                "Complete numeric attribute assessment",
                METRICS["Numeric_Attributes_Assessed"]
                == sum(
                    row["Assessment_Classification"] == "Numeric"
                    for row in COLUMN_REGISTER
                )
                and METRICS["Numeric_Attributes_Assessed"] > 0
            )

            require(
                "Complete temporal attribute assessment",
                METRICS["Temporal_Attributes_Assessed"]
                == sum(
                    row["Assessment_Classification"] == "Temporal"
                    for row in COLUMN_REGISTER
                )
                and METRICS["Temporal_Attributes_Assessed"] > 0
            )

            connection.rollback()

        assess_analytical_candidates()

        establish_governance()

        completed = True

    except Exception as error:

        control(
            "Manufacturing assessment execution",
            False,
            str(error)
        )

        log(traceback.format_exc())

    finally:

        try:

            validate_preservation()

        except Exception as error:

            control(
                "Final preservation validation",
                False,
                str(error)
            )

            log(traceback.format_exc())

    if completed and technical_status():

        try:

            document = generate_documentation()

            published = publish_assessment(
                document
            )

        except Exception as error:

            control(
                "Manufacturing evidence publication",
                False,
                str(error)
            )

            log(traceback.format_exc())

    passed = (
        completed
        and technical_status()
        and document is not None
    )

    if not published:

        write_reports()

        summary = generate_summary(
            passed,
            False
        )

        (ARCHIVE / REPORTS["summary"]).write_text(
            summary,
            encoding="utf-8"
        )

        (ARCHIVE / REPORTS["log"]).write_text(
            "\n".join(LOG_LINES)
            + "\n\n"
            + summary,
            encoding="utf-8"
        )

        generate_certificate(
            passed,
            False,
            document
        )

    final_summary = (
        ARCHIVE / REPORTS["summary"]
    ).read_text(
        encoding="utf-8"
    )

    print(
        "\n" + final_summary,
        flush=True
    )

    if passed and published:

        print(
            "\nSUCCESS: Manufacturing data assessment completed.",
            flush=True
        )

        print(
            "READY: Script 31 - Manufacturing Metric Definition.",
            flush=True
        )

        return 0

    print(
        "\nSTOP: Review archived manufacturing assessment evidence.",
        flush=True
    )

    return 1


if __name__ == "__main__":

    raise SystemExit(main())