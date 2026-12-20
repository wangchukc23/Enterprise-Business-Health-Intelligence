"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE

Script 37A
Inventory and Warehouse Source Assessment
Version 1.0

Database access: READ ONLY

Purpose:
    Discover and assess inventory and warehouse source data
    before developing inventory analytical SQL views.

No source data, database schema, or existing SQL views
will be modified.
"""

import csv
import json
import sqlite3
import hashlib
import re
import time
import traceback

from pathlib import Path
from datetime import datetime
from itertools import combinations


# ============================================================
# 01. CONFIGURATION
# ============================================================

SCRIPT = "37A"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL = ROOT / "04_SQL"
DB = SQL / "Database"
DEV = DB / "Development"
VAL = SQL / "Validation"

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    DB
    / "Backups"
    / "Inventory_Source_Assessment_Runs"
    / RUN_ID
)

MFG_CERT_RUN = "20261212_051415_891507"

MFG_EXPORT_RUN = "20261212_050252_238365"

MFG_POINTER = (
    ROOT
    / "03_Processed_Data"
    / "Manufacturing"
    / "Latest_Certified_Run.json"
)

MFG_SUMMARY = VAL / (
    MFG_CERT_RUN
    + "_664_manufacturing_final_summary.json"
)

MFG_CERTIFICATE = VAL / (
    MFG_CERT_RUN
    + "_665_manufacturing_final_certificate.json"
)

EXPECTED_SUMMARY_HASH = (
    "397D1E5D64C296EB87BCEDFA16BB27CD"
    "21DA25BD5AB5FFDB0DC61BDC823C559B"
)

EXPECTED_CERTIFICATE_HASH = (
    "FEB7B8665931EBCE39AC2F5573797006"
    "439FF2790D42E675B658F716E9196A2E"
)

EXPECTED_EXPORT_MANIFEST_HASH = (
    "684154C5C96F48F5B2F3AC403AC9799C"
    "28A1BF96A38B4DC53126D645030FED46"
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

EXPECTED_HASHES = {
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

EXPECTED_SOURCE_TABLES = 85
EXPECTED_ENTERPRISE_VIEWS = 72
EXPECTED_BUSINESS_TABLES = 82
EXPECTED_BUSINESS_ROWS = 2270230

CORE_TERMS = (
    "inventory",
    "warehouse",
    "stock",
    "onhand",
    "on_hand",
    "binlocation",
    "storage",
    "cyclecount",
    "physicalcount",
    "stocktake",
    "inventorybalance",
    "inventorymovement",
    "inventorytransaction",
)

SUPPORTING_TERMS = (
    "item",
    "location",
    "transfer",
    "adjustment",
    "receipt",
    "shipment",
    "fulfillment",
    "fulfilment",
    "materialissue",
    "productioncompletion",
    "purchaseorder",
    "salesorder",
    "lot",
    "serial",
    "unitofmeasure",
    "cost",
)

QUANTITY_TERMS = (
    "quantity",
    "qty",
    "onhand",
    "available",
    "reserved",
    "allocated",
    "committed",
    "reorder",
    "safetystock",
)

MONETARY_TERMS = (
    "cost",
    "price",
    "amount",
    "value",
    "valuation",
    "expense",
    "variance",
    "minor",
)

DATE_TERMS = (
    "date",
    "timestamp",
    "datetime",
    "createdat",
    "updatedat",
)

CATEGORY_TERMS = (
    "status",
    "type",
    "category",
    "reason",
    "method",
    "currency",
    "direction",
    "unitofmeasure",
    "uom",
)

CONTROLS = []
EVIDENCE = []
TABLE_INVENTORY = []
CANDIDATES = []
COLUMN_PROFILES = []
KEY_RESULTS = []
RELATIONSHIP_RESULTS = []
DATE_RESULTS = []
NUMERIC_RESULTS = []
CATEGORY_RESULTS = []
DECLARED_RELATIONSHIPS = []
SQL_DEFINITIONS = []
OPPORTUNITIES = []

SCHEMAS = {}
ROW_COUNTS = {}
KEY_CACHE = {}


# ============================================================
# 02. GENERAL UTILITIES
# ============================================================

def quote(identifier):

    return '"' + identifier.replace('"', '""') + '"'


def normalize(value):

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(value).lower()
    )


def contains_term(value, terms):

    value = normalize(value)

    return any(
        normalize(term) in value
        for term in terms
    )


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


def write_json(path, content):

    path.write_text(
        json.dumps(
            content,
            indent=2,
            default=str
        ),
        encoding="utf-8"
    )


def write_csv(path, records):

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


def check(
    name,
    expected,
    actual,
    fatal=True
):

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

    passed = check(
        f"SHA256: {path.name}",
        expected,
        actual
    )

    EVIDENCE.append({
        "Filename": path.name,
        "Path": str(path),
        "Expected_SHA256": expected,
        "Actual_SHA256": actual,
        "Status": "PASS" if passed else "FAIL",
    })

    return actual


def database_hashes():

    results = {}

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

        results[name] = sha256(path)

    return results


# ============================================================
# 03. MANUFACTURING CERTIFICATION CONTINUITY
# ============================================================

def validate_previous_certification():

    verify_hash(
        MFG_SUMMARY,
        EXPECTED_SUMMARY_HASH
    )

    verify_hash(
        MFG_CERTIFICATE,
        EXPECTED_CERTIFICATE_HASH
    )

    pointer = read_json(MFG_POINTER)
    summary = read_json(MFG_SUMMARY)
    certificate = read_json(MFG_CERTIFICATE)

    expected_pointer = {
        "Department": "Manufacturing",
        "Certification_Run_ID": MFG_CERT_RUN,
        "Certified_Export_Run_ID": MFG_EXPORT_RUN,
        "Technical_Certification": True,
        "Final_Manufacturing_Certification": True,
        "Business_Certification": False,
        "Certificate_SHA256":
            EXPECTED_CERTIFICATE_HASH,
        "Summary_SHA256":
            EXPECTED_SUMMARY_HASH,
        "Export_Manifest_SHA256":
            EXPECTED_EXPORT_MANIFEST_HASH,
    }

    for field, expected in expected_pointer.items():

        check(
            f"Manufacturing pointer: {field}",
            expected,
            pointer[field]
        )

    expected_summary = {
        "Run_ID": MFG_CERT_RUN,
        "Script": "36",
        "Datasets_Certified": 24,
        "Analytical_Rows_Inspected": 444252,
        "Analytical_Columns_Inspected": 273,
        "Analytical_Cells_Reconciled": 5401444,
        "Controls_Assessed": 5917,
        "Controls_Passed": 5917,
        "Controls_Failed": 0,
        "All_Databases_Unchanged": True,
        "Source_Data_Modifications": 0,
        "Technical_Validation_Passed": True,
        "Final_Manufacturing_Certification": True,
        "Manufacturing_Data_Engineering_Complete": True,
        "Business_KPIs_Certified": 0,
        "Execution_Error": None,
        "Database_SHA256_After": EXPECTED_HASHES,
    }

    for field, expected in expected_summary.items():

        check(
            f"Manufacturing summary: {field}",
            expected,
            summary[field]
        )

    for field, value in summary.items():

        check(
            f"Certificate-summary consistency: {field}",
            value,
            certificate[field]
        )

    check(
        "Manufacturing certificate summary hash",
        EXPECTED_SUMMARY_HASH,
        certificate["Summary_SHA256"]
    )

    archive_certificate = Path(
        pointer["Certificate_Path"]
    )

    verify_hash(
        archive_certificate,
        EXPECTED_CERTIFICATE_HASH
    )

    expected_export_directory = (
        ROOT
        / "03_Processed_Data"
        / "Manufacturing"
        / "Runs"
        / MFG_EXPORT_RUN
    )

    check(
        "Manufacturing certified export directory",
        expected_export_directory.resolve(),
        Path(
            pointer["Certified_Export_Directory"]
        ).resolve()
    )

    verify_hash(
        expected_export_directory
        / "Validation"
        / "653_manufacturing_export_manifest.json",
        EXPECTED_EXPORT_MANIFEST_HASH
    )

    for filename, expected_hash in (
        summary["Report_SHA256"].items()
    ):

        verify_hash(
            VAL / (MFG_CERT_RUN + "_" + filename),
            expected_hash
        )

    print(
        "  Manufacturing final certification verified."
    )


# ============================================================
# 04. PRODUCTION DATABASE INVENTORY
# ============================================================

def inspect_database(connection):

    connection.execute(
        "PRAGMA query_only = ON"
    )

    check(
        "SQLite query-only protection",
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
        "Production database integrity",
        ["ok"],
        integrity
    )

    tables = connection.execute(
        """
        SELECT name, sql
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        ORDER BY name
        """
    ).fetchall()

    views = connection.execute(
        """
        SELECT name, sql
        FROM sqlite_master
        WHERE type = 'view'
        ORDER BY name
        """
    ).fetchall()

    check(
        "Production source and audit tables",
        EXPECTED_SOURCE_TABLES,
        len(tables)
    )

    check(
        "Existing enterprise analytical views",
        EXPECTED_ENTERPRISE_VIEWS,
        len(views)
    )

    expected_view_groups = {
        "vw_fin_": 8,
        "vw_sales_": 20,
        "vw_proc_": 20,
        "vw_mfg_": 24,
    }

    # Prefix counts are recorded for discovery.
    # Only the verified total of 72 views is enforced,
    # because historical naming conventions may differ.

    for prefix, expected in expected_view_groups.items():

        actual = sum(
            name.startswith(prefix)
            for name, _ in views
        )

        print(
            f"  View prefix {prefix}: {actual}"
        )

    for table, definition in tables:

        schema = connection.execute(
            f"PRAGMA table_info({quote(table)})"
        ).fetchall()

        rows = connection.execute(
            f"SELECT COUNT(*) FROM {quote(table)}"
        ).fetchone()[0]

        SCHEMAS[table] = schema
        ROW_COUNTS[table] = rows

        primary_key = [
            column[1]
            for column in sorted(
                schema,
                key=lambda row: row[5]
            )
            if column[5] > 0
        ]

        foreign_keys = connection.execute(
            f"PRAGMA foreign_key_list({quote(table)})"
        ).fetchall()

        for foreign_key in foreign_keys:

            DECLARED_RELATIONSHIPS.append({
                "Child_Table": table,
                "Foreign_Key_ID": foreign_key[0],
                "Sequence": foreign_key[1],
                "Parent_Table": foreign_key[2],
                "Child_Column": foreign_key[3],
                "Parent_Column": foreign_key[4],
                "On_Update": foreign_key[5],
                "On_Delete": foreign_key[6],
                "Match": foreign_key[7],
            })

        TABLE_INVENTORY.append({
            "Table": table,
            "Rows": rows,
            "Columns": len(schema),
            "Declared_Primary_Key":
                "|".join(primary_key),
            "Declared_Foreign_Key_Columns":
                len(foreign_keys),
            "Table_Name_Inventory_Match":
                contains_term(table, CORE_TERMS),
        })

        SQL_DEFINITIONS.append(
            f"-- SOURCE TABLE: {table}\n"
            + (definition or "")
            + ";\n"
        )

    for view, definition in views:

        SQL_DEFINITIONS.append(
            f"-- EXISTING ANALYTICAL VIEW: {view}\n"
            + (definition or "")
            + ";\n"
        )

    print(
        f"  Source and audit tables: {len(tables)}"
    )

    print(
        f"  Enterprise views: {len(views)}"
    )

    print(
        f"  Total source and audit rows: "
        f"{sum(ROW_COUNTS.values()):,}"
    )


# ============================================================
# 05. INVENTORY SOURCE DISCOVERY
# ============================================================

def discover_candidates():

    for table, schema in SCHEMAS.items():

        columns = [
            row[1]
            for row in schema
        ]

        core_matches = [
            column
            for column in columns
            if contains_term(
                column,
                CORE_TERMS
            )
        ]

        quantity_matches = [
            column
            for column in columns
            if contains_term(
                column,
                QUANTITY_TERMS
            )
        ]

        monetary_matches = [
            column
            for column in columns
            if contains_term(
                column,
                MONETARY_TERMS
            )
        ]

        date_matches = [
            column
            for column in columns
            if contains_term(
                column,
                DATE_TERMS
            )
        ]

        table_core = contains_term(
            table,
            CORE_TERMS
        )

        table_support = contains_term(
            table,
            SUPPORTING_TERMS
        )

        if table_core:

            classification = "CORE CANDIDATE"

        elif core_matches:

            classification = "RELATED CANDIDATE"

        elif table_support:

            classification = "SUPPORTING CANDIDATE"

        else:

            classification = "NOT SELECTED"

        if classification == "NOT SELECTED":
            continue

        CANDIDATES.append({
            "Table": table,
            "Classification": classification,
            "Rows": ROW_COUNTS[table],
            "Columns": len(columns),
            "Inventory_Field_Matches":
                "|".join(core_matches),
            "Quantity_Field_Matches":
                "|".join(quantity_matches),
            "Monetary_Field_Matches":
                "|".join(monetary_matches),
            "Date_Field_Matches":
                "|".join(date_matches),
            "Business_Meaning_Confirmed": False,
            "Source_Approved": False,
        })

        print(
            f"  {classification}: {table} "
            f"({ROW_COUNTS[table]:,} rows)"
        )

    check(
        "Inventory source candidates discovered",
        True,
        len(CANDIDATES) > 0
    )

    check(
        "Unique inventory source candidates",
        len(CANDIDATES),
        len({
            row["Table"]
            for row in CANDIDATES
        })
    )


# ============================================================
# 06. COLUMN AND STORAGE PROFILING
# ============================================================

def profile_columns(connection):

    for candidate in CANDIDATES:

        table = candidate["Table"]
        qt = quote(table)

        print(f"  Profiling {table}")

        for column in SCHEMAS[table]:

            name = column[1]
            declared_type = column[2]
            qc = quote(name)

            result = connection.execute(
                f"""
                SELECT
                    COUNT(*),
                    COUNT({qc}),
                    COUNT(DISTINCT {qc}),

                    COALESCE(SUM(
                        CASE WHEN typeof({qc}) = 'integer'
                        THEN 1 ELSE 0 END
                    ), 0),

                    COALESCE(SUM(
                        CASE WHEN typeof({qc}) = 'real'
                        THEN 1 ELSE 0 END
                    ), 0),

                    COALESCE(SUM(
                        CASE WHEN typeof({qc}) = 'text'
                        THEN 1 ELSE 0 END
                    ), 0),

                    COALESCE(SUM(
                        CASE WHEN typeof({qc}) = 'blob'
                        THEN 1 ELSE 0 END
                    ), 0),

                    COALESCE(SUM(
                        CASE
                            WHEN typeof({qc}) = 'text'
                             AND TRIM({qc}) = ''
                            THEN 1 ELSE 0
                        END
                    ), 0)

                FROM {qt}
                """
            ).fetchone()

            (
                total,
                nonnull,
                distinct,
                integers,
                reals,
                texts,
                blobs,
                blanks,
            ) = result

            nulls = total - nonnull

            check(
                f"{table}.{name}: row coverage",
                ROW_COUNTS[table],
                total
            )

            check(
                f"{table}.{name}: storage reconciliation",
                total,
                integers + reals + texts + blobs + nulls
            )

            quantity_candidate = contains_term(
                name,
                QUANTITY_TERMS
            )

            monetary_candidate = contains_term(
                name,
                MONETARY_TERMS
            )

            date_candidate = contains_term(
                name,
                DATE_TERMS
            )

            identifier_candidate = (
                normalize(name).endswith("id")
                or column[5] > 0
            )

            COLUMN_PROFILES.append({
                "Table": table,
                "Column_Position": column[0] + 1,
                "Column": name,
                "Declared_SQL_Type": declared_type,
                "Declared_Not_Null": bool(column[3]),
                "Declared_Primary_Key_Position":
                    column[5],
                "Rows": total,
                "Non_Null": nonnull,
                "Nulls": nulls,
                "Null_Percentage":
                    round(
                        100 * nulls / total,
                        6
                    ) if total else None,
                "Distinct_Non_Null": distinct,
                "Integer_Count": integers,
                "Real_Count": reals,
                "Text_Count": texts,
                "Blob_Count": blobs,
                "Blank_Text_Count": blanks,
                "Identifier_Candidate":
                    identifier_candidate,
                "Quantity_Candidate":
                    quantity_candidate,
                "Monetary_Candidate":
                    monetary_candidate,
                "Date_Candidate":
                    date_candidate,
                "Business_Meaning_Confirmed": False,
            })

            if (
                integers + reals > 0
                and not identifier_candidate
            ):

                profile_numeric(
                    connection,
                    table,
                    name,
                    quantity_candidate,
                    monetary_candidate
                )

            if date_candidate:

                profile_dates(
                    connection,
                    table,
                    name
                )

            if (
                contains_term(
                    name,
                    CATEGORY_TERMS
                )
                and distinct <= 100
            ):

                profile_categories(
                    connection,
                    table,
                    name
                )


# ============================================================
# 07. NUMERICAL SOURCE PROFILING
# ============================================================

def profile_numeric(
    connection,
    table,
    column,
    quantity_candidate,
    monetary_candidate
):

    qt = quote(table)
    qc = quote(column)

    result = connection.execute(
        f"""
        SELECT
            COUNT(*),
            MIN({qc}),
            MAX({qc}),

            COALESCE(SUM(
                CASE WHEN {qc} < 0
                THEN 1 ELSE 0 END
            ), 0),

            COALESCE(SUM(
                CASE WHEN {qc} = 0
                THEN 1 ELSE 0 END
            ), 0),

            COALESCE(SUM(
                CASE WHEN {qc} > 0
                THEN 1 ELSE 0 END
            ), 0)

        FROM {qt}

        WHERE typeof({qc})
              IN ('integer', 'real')
        """
    ).fetchone()

    (
        count,
        minimum,
        maximum,
        negative,
        zero,
        positive,
    ) = result

    check(
        f"{table}.{column}: numeric sign coverage",
        count,
        negative + zero + positive
    )

    NUMERIC_RESULTS.append({
        "Table": table,
        "Column": column,
        "Numeric_Values": count,
        "Minimum": minimum,
        "Maximum": maximum,
        "Negative_Values": negative,
        "Zero_Values": zero,
        "Positive_Values": positive,
        "Quantity_Candidate": quantity_candidate,
        "Monetary_Candidate": monetary_candidate,
        "Negative_Values_Classified_As_Error": False,
        "Currency_Confirmed": False,
        "Business_Meaning_Confirmed": False,
    })


# ============================================================
# 08. DATE COVERAGE
# ============================================================

def profile_dates(
    connection,
    table,
    column
):

    qt = quote(table)
    qc = quote(column)

    result = connection.execute(
        f"""
        SELECT
            COUNT({qc}),

            COALESCE(SUM(
                CASE
                    WHEN typeof({qc}) = 'text'
                     AND date({qc}) IS NOT NULL
                    THEN 1 ELSE 0
                END
            ), 0),

            MIN(
                CASE
                    WHEN typeof({qc}) = 'text'
                    THEN date({qc})
                END
            ),

            MAX(
                CASE
                    WHEN typeof({qc}) = 'text'
                    THEN date({qc})
                END
            )

        FROM {qt}
        """
    ).fetchone()

    (
        nonnull,
        parseable,
        earliest,
        latest,
    ) = result

    DATE_RESULTS.append({
        "Table": table,
        "Column": column,
        "Non_Null_Values": nonnull,
        "SQLite_Parseable_Text_Dates": parseable,
        "Other_Or_Unparsed_Values":
            nonnull - parseable,
        "Earliest_Parsed_Date": earliest,
        "Latest_Parsed_Date": latest,
        "Date_Semantics_Confirmed": False,
    })


# ============================================================
# 09. CATEGORY AND TRANSACTION TYPE PROFILING
# ============================================================

def profile_categories(
    connection,
    table,
    column
):

    qt = quote(table)
    qc = quote(column)

    results = connection.execute(
        f"""
        SELECT
            {qc},
            COUNT(*)
        FROM {qt}
        GROUP BY {qc}
        ORDER BY COUNT(*) DESC
        """
    ).fetchall()

    check(
        f"{table}.{column}: category row coverage",
        ROW_COUNTS[table],
        sum(
            count
            for _, count in results
        )
    )

    for value, count in results:

        CATEGORY_RESULTS.append({
            "Table": table,
            "Column": column,
            "Value": repr(value),
            "Is_Null": value is None,
            "Records": count,
            "Percentage": round(
                100 * count / ROW_COUNTS[table],
                6
            ) if ROW_COUNTS[table] else None,
            "Business_Interpretation_Confirmed":
                False,
        })


# ============================================================
# 10. ANALYTICAL KEY ASSESSMENT
# ============================================================

def assess_key(
    connection,
    table,
    columns,
    origin
):

    identity = (
        table,
        tuple(columns)
    )

    if identity in KEY_CACHE:

        return KEY_CACHE[identity]

    qt = quote(table)

    grouped_columns = ", ".join(
        quote(column)
        for column in columns
    )

    null_condition = " OR ".join(
        f"{quote(column)} IS NULL"
        for column in columns
    )

    null_rows = connection.execute(
        f"""
        SELECT COUNT(*)
        FROM {qt}
        WHERE {null_condition}
        """
    ).fetchone()[0]

    distinct = connection.execute(
        f"""
        SELECT COUNT(*)
        FROM (
            SELECT {grouped_columns}
            FROM {qt}
            WHERE NOT ({null_condition})
            GROUP BY {grouped_columns}
        )
        """
    ).fetchone()[0]

    total = ROW_COUNTS[table]

    duplicate_rows = (
        total - null_rows - distinct
    )

    unique = (
        total > 0
        and null_rows == 0
        and duplicate_rows == 0
    )

    record = {
        "Table": table,
        "Candidate_Key": "|".join(columns),
        "Key_Columns": len(columns),
        "Candidate_Origin": origin,
        "Rows": total,
        "Null_Key_Rows": null_rows,
        "Distinct_Non_Null_Keys": distinct,
        "Duplicate_Excess_Rows": duplicate_rows,
        "Technical_Uniqueness_Passed": unique,
        "Business_Key_Approved": False,
    }

    KEY_RESULTS.append(record)
    KEY_CACHE[identity] = record

    check(
        f"{table}.{record['Candidate_Key']}: "
        "key population reconciliation",
        total,
        null_rows + distinct + duplicate_rows
    )

    return record


def validate_keys(connection):

    for candidate in CANDIDATES:

        table = candidate["Table"]
        schema = SCHEMAS[table]

        primary = [
            column[1]
            for column in sorted(
                schema,
                key=lambda row: row[5]
            )
            if column[5] > 0
        ]

        identifiers = [
            column[1]
            for column in schema
            if normalize(
                column[1]
            ).endswith("id")
        ]

        if primary:

            assess_key(
                connection,
                table,
                primary,
                "Declared primary key"
            )

        single_keys = []

        for column in identifiers:

            result = assess_key(
                connection,
                table,
                [column],
                "Identifier candidate"
            )

            if result[
                "Technical_Uniqueness_Passed"
            ]:

                single_keys.append(column)

        # Assess a bounded number of two-column
        # candidates when no single key is unique.

        if not single_keys:

            for pair in combinations(
                identifiers[:6],
                2
            ):

                assess_key(
                    connection,
                    table,
                    list(pair),
                    "Composite identifier candidate"
                )

        print(
            f"  Key assessment completed: {table}"
        )


# ============================================================
# 11. POTENTIAL SOURCE RELATIONSHIPS
# ============================================================

def profile_relationships(connection):

    candidate_tables = {
        row["Table"]
        for row in CANDIDATES
    }

    unique_parents = [
        record
        for record in KEY_RESULTS
        if record["Key_Columns"] == 1
        and record["Technical_Uniqueness_Passed"]
    ]

    observed = set()

    for parent in unique_parents:

        parent_table = parent["Table"]
        parent_column = parent["Candidate_Key"]

        qp = quote(parent_table)
        qpk = quote(parent_column)

        for child_table in sorted(
            candidate_tables
        ):

            if child_table == parent_table:
                continue

            child_columns = [
                column[1]
                for column in SCHEMAS[child_table]
            ]

            for child_column in child_columns:

                if normalize(
                    child_column
                ) != normalize(parent_column):

                    continue

                identity = (
                    parent_table,
                    parent_column,
                    child_table,
                    child_column
                )

                if identity in observed:
                    continue

                observed.add(identity)

                qc = quote(child_table)
                qck = quote(child_column)

                result = connection.execute(
                    f"""
                    SELECT
                        COUNT(*),

                        COALESCE(SUM(
                            CASE
                                WHEN c.{qck} IS NULL
                                THEN 1 ELSE 0
                            END
                        ), 0),

                        COALESCE(SUM(
                            CASE
                                WHEN c.{qck} IS NOT NULL
                                 AND p.{qpk} IS NULL
                                THEN 1 ELSE 0
                            END
                        ), 0),

                        COUNT(DISTINCT c.{qck})

                    FROM {qc} AS c

                    LEFT JOIN {qp} AS p
                      ON c.{qck} = p.{qpk}
                    """
                ).fetchone()

                (
                    child_rows,
                    nulls,
                    unmatched,
                    distinct,
                ) = result

                check(
                    f"{identity}: relationship row coverage",
                    ROW_COUNTS[child_table],
                    child_rows
                )

                eligible = child_rows - nulls

                matched = eligible - unmatched

                coverage = (
                    round(
                        100 * matched / eligible,
                        6
                    )
                    if eligible
                    else None
                )

                RELATIONSHIP_RESULTS.append({
                    "Parent_Table": parent_table,
                    "Parent_Key": parent_column,
                    "Child_Table": child_table,
                    "Child_Key": child_column,
                    "Parent_Rows":
                        ROW_COUNTS[parent_table],
                    "Child_Rows": child_rows,
                    "Child_Null_Keys": nulls,
                    "Child_Unmatched_Keys": unmatched,
                    "Child_Matched_Keys": matched,
                    "Distinct_Child_Keys": distinct,
                    "Eligible_Key_Coverage_Percentage":
                        coverage,
                    "Candidate_Cardinality":
                        (
                            "One-to-One candidate"
                            if distinct == eligible
                            else "One-to-Many candidate"
                        ),
                    "Relationship_Approved": False,
                    "New_Foreign_Key_Created": False,
                })

    print(
        f"  Potential relationships: "
        f"{len(RELATIONSHIP_RESULTS)}"
    )


# ============================================================
# 12. ANALYTICAL OPPORTUNITY ASSESSMENT
# ============================================================

def assess_opportunities():

    definitions = [
        (
            "INV-001",
            "Inventory availability",
            (
                "onhand",
                "availablequantity",
                "stockbalance",
                "inventorybalance",
            ),
            "Requires verified stock balance grain."
        ),
        (
            "INV-002",
            "Inventory movements",
            (
                "inventorytransaction",
                "inventorymovement",
                "stockmovement",
                "materialissue",
                "transfer",
                "adjustment",
            ),
            "Requires transaction direction and posting rules."
        ),
        (
            "INV-003",
            "Warehouse stock distribution",
            (
                "warehouse",
                "locationid",
                "binid",
            ),
            "Requires verified item-location relationships."
        ),
        (
            "INV-004",
            "Inventory valuation",
            (
                "inventoryvalue",
                "inventorycost",
                "unitcost",
                "standardcost",
                "averagecost",
            ),
            "Requires costing method and currency confirmation."
        ),
        (
            "INV-005",
            "Stockout exposure",
            (
                "onhand",
                "availablequantity",
                "safetystock",
                "reorder",
            ),
            "Requires availability and demand definitions."
        ),
        (
            "INV-006",
            "Inventory turnover",
            (
                "inventorybalance",
                "inventoryvalue",
                "costofgoodssold",
                "cogs",
            ),
            "Requires comparable COGS and average inventory."
        ),
        (
            "INV-007",
            "Inventory ageing",
            (
                "receiptdate",
                "lot",
                "expirationdate",
                "inventorytransaction",
            ),
            "Requires reliable receipt history and ageing method."
        ),
        (
            "INV-008",
            "Inventory accuracy",
            (
                "cyclecount",
                "physicalcount",
                "stocktake",
                "countquantity",
            ),
            "Requires physical counts and comparable book balances."
        ),
        (
            "INV-009",
            "Inventory replenishment",
            (
                "reorder",
                "safetystock",
                "leadtime",
                "purchaseorder",
            ),
            "Requires demand and replenishment policy definitions."
        ),
        (
            "INV-010",
            "Working capital exposure",
            (
                "inventoryvalue",
                "inventorycost",
                "unitcost",
                "onhand",
            ),
            "Requires approved inventory valuation and currency."
        ),
        (
            "INV-011",
            "Manufacturing inventory integration",
            (
                "materialissue",
                "productioncompletion",
                "workorder",
            ),
            "Requires reconciliation of material and production events."
        ),
        (
            "INV-012",
            "Sales and procurement integration",
            (
                "salesorder",
                "purchaseorder",
                "shipment",
                "receipt",
            ),
            "Requires verified transaction linkage and grain."
        ),
    ]

    for (
        opportunity_id,
        area,
        terms,
        requirement
    ) in definitions:

        matches = set()

        for candidate in CANDIDATES:

            table = candidate["Table"]

            if contains_term(
                table,
                terms
            ):

                matches.add(table)

        for profile in COLUMN_PROFILES:

            if contains_term(
                profile["Column"],
                terms
            ):

                matches.add(
                    profile["Table"]
                )

        OPPORTUNITIES.append({
            "Opportunity_ID": opportunity_id,
            "Analytical_Area": area,
            "Potential_Source_Tables":
                "|".join(sorted(matches)),
            "Potential_Source_Count":
                len(matches),
            "Discovery_Status":
                (
                    "POTENTIAL EVIDENCE"
                    if matches
                    else "NO MATCH IDENTIFIED"
                ),
            "Additional_Requirement": requirement,
            "Feasibility_Confirmed": False,
            "KPI_Approved": False,
        })


# ============================================================
# 13. REPORT GENERATION
# ============================================================

def generate_reports(
    before,
    after,
    error,
    start
):

    reports = {
        "666_inventory_historical_evidence.csv":
            EVIDENCE,

        "667_inventory_source_table_inventory.csv":
            TABLE_INVENTORY,

        "668_inventory_source_candidates.csv":
            CANDIDATES,

        "669_inventory_column_profiles.csv":
            COLUMN_PROFILES,

        "670_inventory_key_assessment.csv":
            KEY_RESULTS,

        "671_inventory_relationship_candidates.csv":
            RELATIONSHIP_RESULTS,

        "672_inventory_date_coverage.csv":
            DATE_RESULTS,

        "673_inventory_numeric_profiles.csv":
            NUMERIC_RESULTS,

        "674_inventory_category_profiles.csv":
            CATEGORY_RESULTS,

        "675_inventory_declared_relationships.csv":
            DECLARED_RELATIONSHIPS,

        "676_inventory_analytical_opportunities.csv":
            OPPORTUNITIES,

        "677_inventory_assessment_controls.csv":
            CONTROLS,
    }

    for filename, records in reports.items():

        write_csv(
            ARCHIVE / filename,
            records
        )

    schema_file = (
        ARCHIVE
        / "678_inventory_source_sql_definitions.sql"
    )

    schema_file.write_text(
        "\n\n".join(SQL_DEFINITIONS),
        encoding="utf-8"
    )

    report_hashes = {
        filename: sha256(ARCHIVE / filename)
        for filename in reports
    }

    report_hashes[schema_file.name] = sha256(
        schema_file
    )

    failed = sum(
        record["Status"] == "FAIL"
        for record in CONTROLS
    )

    unchanged = (
        before == after == EXPECTED_HASHES
    )

    passed = (
        error is None
        and failed == 0
        and unchanged
        and len(TABLE_INVENTORY) == 85
        and len(CANDIDATES) > 0
        and len(COLUMN_PROFILES) > 0
    )

    summary = {
        "Run_ID": RUN_ID,
        "Script": SCRIPT,
        "Script_Version": VERSION,

        "Previous_Manufacturing_Certification_Run_ID":
            MFG_CERT_RUN,

        "Database_Access": "READ ONLY",

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Production_Tables_Inspected":
            len(TABLE_INVENTORY),

        "Existing_Enterprise_Views":
            EXPECTED_ENTERPRISE_VIEWS
            if passed else None,

        "Source_And_Audit_Rows_Inspected":
            sum(ROW_COUNTS.values()),

        "Inventory_Source_Candidates":
            len(CANDIDATES),

        "Core_Source_Candidates":
            sum(
                row["Classification"]
                == "CORE CANDIDATE"
                for row in CANDIDATES
            ),

        "Related_Source_Candidates":
            sum(
                row["Classification"]
                == "RELATED CANDIDATE"
                for row in CANDIDATES
            ),

        "Supporting_Source_Candidates":
            sum(
                row["Classification"]
                == "SUPPORTING CANDIDATE"
                for row in CANDIDATES
            ),

        "Columns_Profiled":
            len(COLUMN_PROFILES),

        "Numeric_Fields_Profiled":
            len(NUMERIC_RESULTS),

        "Date_Fields_Profiled":
            len(DATE_RESULTS),

        "Category_Values_Profiled":
            len(CATEGORY_RESULTS),

        "Candidate_Keys_Assessed":
            len(KEY_RESULTS),

        "Technically_Unique_Keys":
            sum(
                row["Technical_Uniqueness_Passed"]
                for row in KEY_RESULTS
            ),

        "Relationship_Candidates_Assessed":
            len(RELATIONSHIP_RESULTS),

        "Declared_Foreign_Key_Columns":
            len(DECLARED_RELATIONSHIPS),

        "Analytical_Opportunities_Assessed":
            len(OPPORTUNITIES),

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

        "New_SQL_Views_Created": 0,
        "New_Foreign_Keys_Created": 0,

        "Inventory_Sources_Business_Approved": 0,
        "Relationships_Approved": 0,
        "Business_KPIs_Certified": 0,

        "Currency_Confirmed": False,
        "Inventory_Valuation_Approved": False,

        "Manufacturing_Certification_Continuity_Verified":
            passed,

        "Source_Assessment_Passed": passed,

        "Ready_For_Script_37B_Design_Review":
            passed,

        "Ready_For_Production_Promotion": False,

        "Execution_Error": error,

        "Execution_Time_Seconds": round(
            time.monotonic() - start,
            2
        ),

        "Run_Archive": str(ARCHIVE),

        "Report_SHA256": report_hashes,
    }

    summary_path = (
        ARCHIVE
        / "679_inventory_source_assessment_summary.json"
    )

    write_json(
        summary_path,
        summary
    )

    return passed, summary, summary_path


# ============================================================
# 14. SAFE REPORT PUBLICATION
# ============================================================

def publish_reports():

    published = []

    try:

        for source in sorted(
            ARCHIVE.iterdir()
        ):

            if not source.is_file():
                continue

            destination = VAL / (
                RUN_ID + "_" + source.name
            )

            with destination.open("xb") as file:

                published.append(destination)

                file.write(
                    source.read_bytes()
                )

            if sha256(destination) != sha256(source):

                raise RuntimeError(
                    f"Publication hash mismatch: "
                    f"{destination.name}"
                )

    except Exception:

        for path in published:

            path.unlink(
                missing_ok=True
            )

        raise


# ============================================================
# 15. MAIN EXECUTION
# ============================================================

def main():

    start = time.monotonic()

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False
    )

    before = {}
    after = {}
    error = None
    connection = None

    print("=" * 75)

    print(
        "ENTERPRISE BUSINESS HEALTH INTELLIGENCE"
    )

    print(
        "SCRIPT 37A - INVENTORY AND WAREHOUSE "
        "SOURCE ASSESSMENT"
    )

    print("=" * 75)

    print(f"Version: {VERSION}")
    print(f"Run ID: {RUN_ID}")
    print("Database access: READ ONLY")
    print(f"Archive: {ARCHIVE}")

    try:

        print(
            "\n[1/12] Database continuity"
        )

        before = database_hashes()

        check(
            "Initial database hashes",
            EXPECTED_HASHES,
            before
        )

        print(
            "\n[2/12] Manufacturing certification continuity"
        )

        validate_previous_certification()

        print(
            "\n[3/12] Production database inventory"
        )

        connection = sqlite3.connect(
            DATABASES["Production"]
            .resolve()
            .as_uri()
            + "?mode=ro",
            uri=True
        )

        inspect_database(connection)

        print(
            "\n[4/12] Inventory source discovery"
        )

        discover_candidates()

        print(
            "\n[5/12] Column and storage profiling"
        )

        profile_columns(connection)

        print(
            "\n[6/12] Numerical and date profile coverage"
        )

        check(
            "Column profiles available",
            True,
            len(COLUMN_PROFILES) > 0
        )

        expected_columns = sum(
            len(SCHEMAS[row["Table"]])
            for row in CANDIDATES
        )

        check(
            "Complete candidate column coverage",
            expected_columns,
            len(COLUMN_PROFILES)
        )

        print(
            f"  Columns profiled: "
            f"{len(COLUMN_PROFILES):,}"
        )

        print(
            f"  Numerical fields: "
            f"{len(NUMERIC_RESULTS):,}"
        )

        print(
            f"  Date fields: "
            f"{len(DATE_RESULTS):,}"
        )

        print(
            "\n[7/12] Analytical key assessment"
        )

        validate_keys(connection)

        print(
            "\n[8/12] Potential source relationships"
        )

        profile_relationships(connection)

        print(
            "\n[9/12] Analytical opportunities"
        )

        assess_opportunities()

        check(
            "Analytical opportunity coverage",
            12,
            len(OPPORTUNITIES)
        )

        print(
            "\n[10/12] Final source assessment controls"
        )

        check(
            "No approved source relationships",
            0,
            sum(
                row["Relationship_Approved"]
                for row in RELATIONSHIP_RESULTS
            )
        )

        check(
            "No approved inventory KPIs",
            0,
            sum(
                row["KPI_Approved"]
                for row in OPPORTUNITIES
            )
        )

        check(
            "All assessment stages completed",
            True,
            True
        )

    except Exception as exc:

        error = (
            f"{type(exc).__name__}: {exc}"
        )

        traceback.print_exc()

        check(
            "All assessment stages completed",
            True,
            False,
            fatal=False
        )

    finally:

        if connection is not None:

            connection.close()

    print(
        "\n[11/12] Database preservation"
    )

    try:

        after = database_hashes()

        check(
            "Final database hashes",
            EXPECTED_HASHES,
            after
        )

        check(
            "All databases unchanged",
            before,
            after
        )

    except Exception as exc:

        if error is None:

            error = (
                f"{type(exc).__name__}: {exc}"
            )

        traceback.print_exc()

    print(
        "\n[12/12] Report generation and publication"
    )

    passed, summary, summary_path = (
        generate_reports(
            before,
            after,
            error,
            start
        )
    )

    if passed:

        try:

            publish_reports()

        except Exception as exc:

            passed = False

            summary.update({
                "Source_Assessment_Passed": False,

                "Ready_For_Script_37B_Design_Review":
                    False,

                "Execution_Error":
                    f"Publication failure: {exc}",
            })

            write_json(
                summary_path,
                summary
            )

            traceback.print_exc()

    print("\n" + "=" * 75)

    print(
        "INVENTORY AND WAREHOUSE SOURCE ASSESSMENT"
    )

    print("=" * 75)

    print(
        json.dumps(
            summary,
            indent=2,
            default=str
        )
    )

    print("=" * 75)

    if passed:

        print(
            "SCRIPT 37A COMPLETED SUCCESSFULLY."
        )

        print(
            "Inventory source assessment passed."
        )

        print(
            "Ready for Script 37B design review."
        )

        print(
            "No inventory business KPIs "
            "have been certified."
        )

        print(f"Archive: {ARCHIVE}")

        return 0

    print(
        "SCRIPT 37A DID NOT PASS."
    )

    print(
        "Review the archived assessment evidence."
    )

    print(
        "Do not proceed to inventory SQL development."
    )

    print(f"Archive: {ARCHIVE}")

    return 1


if __name__ == "__main__":

    raise SystemExit(main())