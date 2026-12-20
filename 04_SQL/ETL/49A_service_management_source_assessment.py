
"""
========================================================================
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
========================================================================

Script: 49A_service_management_source_assessment.py
Version: 1.0
Department: Service Management
Stage: Source Assessment and Analytical Readiness

Objectives:
    1. Authenticate the completed payroll certification.
    2. Verify production and protected database fingerprints.
    3. Discover service management source tables.
    4. Profile source columns, keys and relationships.
    5. Assess numerical and temporal data quality.
    6. Review existing service-related analytical views.
    7. Establish controlled analytical development requirements.

Restrictions:
    - Read-only database access.
    - No source data modifications.
    - No SQL view creation.
    - No foreign key creation.
    - No employee-level or customer-level record exports.
    - No business KPI certification.

Dependencies:
    Python standard library only.

========================================================================
"""

from pathlib import Path
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from collections import Counter
import sqlite3
import hashlib
import json
import csv
import re
import time
import traceback
import os


# ======================================================================
# 1. PROJECT CONFIGURATION
# ======================================================================

SCRIPT = "49A"
VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"
DATABASE_ROOT = SQL_ROOT / "Database"
DEVELOPMENT_ROOT = DATABASE_ROOT / "Development"
BACKUP_ROOT = DATABASE_ROOT / "Backups"

PRODUCTION = (
    DATABASE_ROOT / "enterprise_business_health.db"
)

PRODUCTION_SHA256 = (
    "2267A169252079702BE02C02DAF7230C5"
    "B66EC13FF7CA65580AA2C8BC6638A81"
)

PREVIOUS_RUN = "20261213_123228_644282"

PREVIOUS_ARCHIVE = (
    BACKUP_ROOT
    / "Payroll_Final_Certification_Runs"
    / PREVIOUS_RUN
)

PREVIOUS_SUMMARY = (
    PREVIOUS_ARCHIVE
    / "1022_payroll_final_certification_summary.json"
)

PREVIOUS_PUBLICATION = (
    ROOT
    / "03_Processed_Data"
    / "Payroll"
    / "Certification"
    / PREVIOUS_RUN
)

CERTIFICATE_SHA256 = (
    "086B4947755AE24B3E439CFF529E2E7AD"
    "A6D43992ECE48A6BC7EB92DCB177EFC"
)

CERTIFICATION_MANIFEST_SHA256 = (
    "A66639E29D4CA7D241157D8B7F87339D"
    "AC7759E4DE0FF7B57EA0BA23A3248BC0"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    BACKUP_ROOT
    / "Service_Management_Source_Assessment_Runs"
    / RUN_ID
)

LOCK = (
    BACKUP_ROOT
    / "49A_service_management_assessment.lock"
)

EXPECTED_TABLES = 85
EXPECTED_BUSINESS_TABLES = 82
EXPECTED_RECORDS = 2270350
EXPECTED_VIEWS = 148

EXPECTED_SERVICE_TABLES = {
    "ServiceEngagement": 239,
    "ServiceEngagementAssignment": 561,
    "ServiceTimeEntry": 2872,
    "ServiceBillingLine": 439,
}

EXPECTED_SERVICE_VIEWS = {
    "vw_hr_service_assignment": 561,
    "vw_hr_service_labor": 2872,
    "vw_sales_service_billing": 439,
    "vw_sales_service_engagement_summary": 239,
    "vw_sales_service_time": 2872,
}

PROTECTED_DATABASES = {

    PRODUCTION: PRODUCTION_SHA256,

    DEVELOPMENT_ROOT
    / "enterprise_business_health_dev.db":
        "794BCDD9B343EC053C5C9E93867D4696189"
        "E071962FD3255E2AAF14FEB3C53B0",

    DEVELOPMENT_ROOT
    / "enterprise_business_health_sales_dev.db":
        "A5E569601036852E665055562091165D84"
        "D2B1209F49572C193BE2F50CB64264",

    DEVELOPMENT_ROOT
    / "enterprise_business_health_procurement_dev.db":
        "E2D785C29B4205FBAD7D4F8521F68DFDA"
        "F3723031C245AD96A0D5181FB350B11",

    DEVELOPMENT_ROOT
    / "enterprise_business_health_manufacturing_dev.db":
        "DAEE3DECD67A864EF13D3F6343680FD1"
        "EF9B25E8B1C42D21FA3A47D2FB55E2A2",

    DEVELOPMENT_ROOT
    / "enterprise_business_health_inventory_dev.db":
        "7E1C3547B4C6C29EB65BFBE1952024FE"
        "76359E3EA86CAACA4F6A1BF33341D998",

    DEVELOPMENT_ROOT
    / "enterprise_business_health_hr_dev.db":
        "737345E8B2F1A6685F23FF4D57F574AC"
        "5841D01B719162131EBF794A8634E0E1",

    DEVELOPMENT_ROOT
    / "enterprise_business_health_payroll_dev.db":
        "20EB1A40AA7FAD59B426A76AFD5AFCC0"
        "FB29C4F1929983937E1DA484C0108330",

    BACKUP_ROOT
    / "Payroll_Production_Promotion_Runs"
    / "20261213_081948_283143"
    / "enterprise_business_health_before_payroll.db":
        "737345E8B2F1A6685F23FF4D57F574AC"
        "5841D01B719162131EBF794A8634E0E1",

    BACKUP_ROOT
    / "Payroll_SQL_Design_Review_Runs"
    / "20261213_064246_607109"
    / "enterprise_business_health_payroll_remediated.db":
        "5C917598BEF76C1843D493A463AAD2D"
        "011C3BD9D85E431CF87EC28274D78A675",
}


# ======================================================================
# 2. EXECUTION REGISTRIES
# ======================================================================

START = time.perf_counter()

PHASE = "Initialization"

CONTROLS = []
EVENTS = []
EVIDENCE = []

DATABASE_BEFORE = {}
DATABASE_PRESERVATION = []

TABLE_INVENTORY = []
SERVICE_INVENTORY = []
COLUMN_PROFILE = []
KEY_PROFILE = []
RELATIONSHIPS = []
NUMERICAL_PROFILE = []
DATE_PROFILE = []
STATUS_PROFILE = []
VIEW_INVENTORY = []
DEPENDENCIES = []
QUALITY_FINDINGS = []
REQUIREMENTS = []
GOVERNANCE = []
FILE_PRESERVATION = []

PROTECTED_FILES = {}

REPORT_HASHES = {}

ERROR = None

LOCK_ACQUIRED = False

SCHEMA_BEFORE = None
SCHEMA_AFTER = None

CERTIFICATE_AUTHENTICATED = False
MANIFEST_AUTHENTICATED = False

ASSESSMENT_COMPLETED = False


# ======================================================================
# 3. GENERAL UTILITIES
# ======================================================================

def elapsed():

    return round(
        time.perf_counter() - START,
        2
    )


def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as handle:

        for block in iter(
            lambda: handle.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()


def qi(value):

    return '"' + str(value).replace(
        '"', '""'
    ) + '"'


def log(message):

    message = str(message)

    row = {
        "Timestamp": datetime.now().isoformat(),
        "Elapsed_Seconds": elapsed(),
        "Phase": PHASE,
        "Message": message,
    }

    EVENTS.append(row)

    print(
        f"[{elapsed():.2f}s] {message}",
        flush=True
    )

    if ARCHIVE.exists():

        with (
            ARCHIVE / "events.jsonl"
        ).open("a", encoding="utf-8") as handle:

            handle.write(
                json.dumps(
                    row,
                    ensure_ascii=False
                ) + "\n"
            )


def phase(name):

    global PHASE

    PHASE = name

    log("=" * 70)
    log(name)


def control(name, expected, actual):

    passed = expected == actual

    row = {
        "Control_ID": len(CONTROLS) + 1,
        "Phase": PHASE,
        "Control": name,
        "Expected": str(expected),
        "Actual": str(actual),
        "Status": "PASS" if passed else "FAIL",
    }

    CONTROLS.append(row)

    with (
        ARCHIVE / "controls.jsonl"
    ).open("a", encoding="utf-8") as handle:

        handle.write(
            json.dumps(
                row,
                ensure_ascii=False
            ) + "\n"
        )

    if not passed:

        raise RuntimeError(
            f"Control failed: {name}; "
            f"expected={expected}; actual={actual}"
        )


def read_json(path):

    with path.open(
        "r",
        encoding="utf-8-sig"
    ) as handle:

        return json.load(handle)


def write_json(filename, data):

    path = ARCHIVE / filename

    with path.open(
        "w",
        encoding="utf-8"
    ) as handle:

        json.dump(
            data,
            handle,
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        )

        handle.write("\n")

    REPORT_HASHES[filename] = sha256(path)

    return path


def write_csv(filename, rows):

    path = ARCHIVE / filename

    fields = list(
        dict.fromkeys(
            key
            for row in rows
            for key in row
        )
    )

    with path.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as handle:

        if fields:

            writer = csv.DictWriter(
                handle,
                fieldnames=fields
            )

            writer.writeheader()

            for row in rows:

                writer.writerow(row)

    REPORT_HASHES[filename] = sha256(path)

    return path


def authenticate(path, expected_hash):

    control(
        f"Evidence exists: {path.name}",
        True,
        path.is_file()
    )

    actual_hash = sha256(path)

    control(
        f"Evidence fingerprint: {path.name}",
        expected_hash.upper(),
        actual_hash
    )

    PROTECTED_FILES[path] = actual_hash

    EVIDENCE.append({
        "File": str(path),
        "SHA256": actual_hash,
        "Verified": True,
    })


def finding(
    category,
    source,
    description,
    affected,
    severity="REVIEW"
):

    QUALITY_FINDINGS.append({
        "Category": category,
        "Source": source,
        "Description": description,
        "Affected_Count": affected,
        "Severity": severity,
        "Source_Modified": False,
    })


def connect_readonly():

    connection = sqlite3.connect(
        PRODUCTION.resolve().as_uri()
        + "?mode=ro",
        uri=True,
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA query_only = ON"
    )

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    return connection


def scalar(connection, sql, parameters=()):

    row = connection.execute(
        sql,
        parameters
    ).fetchone()

    return row[0]


def table_columns(connection, table):

    return [
        dict(row)
        for row in connection.execute(
            f"PRAGMA table_info({qi(table)})"
        )
    ]


def schema_snapshot(connection):

    rows = connection.execute("""
        SELECT
            type,
            name,
            tbl_name,
            sql
        FROM sqlite_master
        ORDER BY type, name
    """).fetchall()

    return [
        tuple(row)
        for row in rows
    ]


def normalized_name(value):

    return re.sub(
        r"[^a-z0-9]",
        "",
        value.lower()
    )


def assert_no_sidecars():

    for database in PROTECTED_DATABASES:

        for suffix in (
            "-journal",
            "-wal",
            "-shm"
        ):

            sidecar = Path(
                str(database) + suffix
            )

            control(
                f"Inactive sidecar: "
                f"{database.name}{suffix}",
                False,
                sidecar.exists()
            )


# ======================================================================
# 4. EXECUTION PROTECTION
# ======================================================================

def preflight():

    global LOCK_ACQUIRED

    phase(
        "1. Execution protection and preflight"
    )

    control(
        "Production database exists",
        True,
        PRODUCTION.is_file()
    )

    control(
        "Previous certification archive exists",
        True,
        PREVIOUS_ARCHIVE.is_dir()
    )

    control(
        "Previous publication exists",
        True,
        PREVIOUS_PUBLICATION.is_dir()
    )

    control(
        "Protected database registry",
        10,
        len(PROTECTED_DATABASES)
    )

    descriptor = os.open(
        str(LOCK),
        os.O_CREAT
        | os.O_EXCL
        | os.O_WRONLY
    )

    LOCK_ACQUIRED = True

    with os.fdopen(
        descriptor,
        "w",
        encoding="utf-8"
    ) as handle:

        handle.write(
            json.dumps({
                "Run_ID": RUN_ID,
                "PID": os.getpid(),
                "Started": datetime.now().isoformat(),
            })
        )

    assert_no_sidecars()


# ======================================================================
# 5. HISTORICAL CERTIFICATION AUTHENTICATION
# ======================================================================

def authenticate_previous():

    global CERTIFICATE_AUTHENTICATED
    global MANIFEST_AUTHENTICATED

    phase(
        "2. Payroll certification authentication"
    )

    control(
        "Previous summary exists",
        True,
        PREVIOUS_SUMMARY.is_file()
    )

    summary_hash = sha256(
        PREVIOUS_SUMMARY
    )

    PROTECTED_FILES[
        PREVIOUS_SUMMARY
    ] = summary_hash

    summary = read_json(
        PREVIOUS_SUMMARY
    )

    expected_fields = {

        "Run_ID": PREVIOUS_RUN,

        "Script": "48",

        "Version": "1.1",

        "Production_SHA256":
            PRODUCTION_SHA256,

        "Controls_Assessed": 4393,

        "Controls_Passed": 4393,

        "Controls_Failed": 0,

        "Datasets_Certified": 26,

        "Analytical_Columns_Certified": 278,

        "Records_Per_Format": 471887,

        "Physical_Export_Files_Verified": 52,

        "Total_Export_Cell_Comparisons":
            10474278,

        "CSV_Cell_Differences": 0,

        "JSONL_Cell_Differences": 0,

        "CSV_Serialization_Differences": 0,

        "Protected_Databases": 10,

        "All_Databases_Unchanged": True,

        "Protected_Files": 107,

        "All_Protected_Files_Unchanged": True,

        "Enterprise_Tables": 85,

        "Enterprise_SQL_Views": 148,

        "Certificate_Published": True,

        "Certificate_SHA256":
            CERTIFICATE_SHA256,

        "Certification_Manifest_SHA256":
            CERTIFICATION_MANIFEST_SHA256,

        "Final_Payroll_Technical_Certification_Passed":
            True,

        "Ready_For_Script_49A": True,

        "Business_KPIs_Certified": 0,

        "Public_Release_Approved": False,

        "Execution_Error": None,
    }

    for key, expected in expected_fields.items():

        control(
            f"Previous certification: {key}",
            expected,
            summary.get(key)
        )

    report_hashes = summary[
        "Report_SHA256"
    ]

    control(
        "Previous registered supporting reports",
        11,
        len(report_hashes)
    )

    for filename, expected_hash in (
        report_hashes.items()
    ):

        control(
            f"Safe historical filename: {filename}",
            filename,
            Path(filename).name
        )

        authenticate(
            PREVIOUS_ARCHIVE / filename,
            expected_hash
        )

    historical_controls = read_json(
        PREVIOUS_ARCHIVE
        / "1020_payroll_final_controls.json"
    )

    control(
        "Historical control count",
        4393,
        len(historical_controls)
    )

    control(
        "Historical failed controls",
        0,
        sum(
            row["Status"] != "PASS"
            for row in historical_controls
        )
    )

    control(
        "Historical control ID uniqueness",
        4393,
        len({
            row["Control_ID"]
            for row in historical_controls
        })
    )

    for filename, reference in [

        (
            "controls.jsonl",
            "1020_payroll_final_controls.json"
        ),

        (
            "events.jsonl",
            "1021_payroll_final_events.json"
        ),
    ]:

        path = PREVIOUS_ARCHIVE / filename

        control(
            f"Historical incremental log exists: "
            f"{filename}",
            True,
            path.is_file()
        )

        with path.open(
            "r",
            encoding="utf-8-sig"
        ) as handle:

            incremental = [
                json.loads(line)
                for line in handle
                if line.strip()
            ]

        reference_rows = read_json(
            PREVIOUS_ARCHIVE / reference
        )

        control(
            f"Historical incremental log consistency: "
            f"{filename}",
            True,
            incremental == reference_rows
        )

        PROTECTED_FILES[path] = sha256(path)

    # Discover the published certificate and manifest
    # using their independently registered fingerprints.
    # No filename assumption is required.

    published_hashes = {}

    for path in PREVIOUS_PUBLICATION.rglob("*"):

        if path.is_file():

            if path.suffix.lower() in {
                ".json", ".txt", ".md"
            }:

                published_hashes[path] = sha256(path)

    certificate_matches = [

        path

        for path, digest in (
            published_hashes.items()
        )

        if digest == CERTIFICATE_SHA256
    ]

    manifest_matches = [

        path

        for path, digest in (
            published_hashes.items()
        )

        if digest == CERTIFICATION_MANIFEST_SHA256
    ]

    control(
        "Published payroll certificate fingerprint matches",
        1,
        len(certificate_matches)
    )

    control(
        "Published payroll manifest fingerprint matches",
        1,
        len(manifest_matches)
    )

    authenticate(
        certificate_matches[0],
        CERTIFICATE_SHA256
    )

    authenticate(
        manifest_matches[0],
        CERTIFICATION_MANIFEST_SHA256
    )

    CERTIFICATE_AUTHENTICATED = True
    MANIFEST_AUTHENTICATED = True

    EVIDENCE.append({
        "File": str(PREVIOUS_SUMMARY),
        "SHA256": summary_hash,
        "Verified": True,
        "Verification":
            "Current fingerprint and registered "
            "historical acceptance fields",
    })

    log(
        "Previous payroll certification authenticated."
    )

    log(
        "Published certificate and manifest verified."
    )


# ======================================================================
# 6. DATABASE FINGERPRINT PROTECTION
# ======================================================================

def protect_databases():

    phase(
        "3. Database fingerprint protection"
    )

    for path, expected_hash in (
        PROTECTED_DATABASES.items()
    ):

        control(
            f"Protected database exists: {path.name}",
            True,
            path.is_file()
        )

        actual_hash = sha256(path)

        DATABASE_BEFORE[path] = actual_hash

        control(
            f"Protected database fingerprint: {path.name}",
            expected_hash,
            actual_hash
        )

        log(
            f"Protected: {path.name}"
        )


# ======================================================================
# 7. ENTERPRISE DATABASE INVENTORY
# ======================================================================

def inventory_database(connection):

    global SCHEMA_BEFORE

    phase(
        "4. Enterprise database inventory"
    )

    SCHEMA_BEFORE = schema_snapshot(
        connection
    )

    control(
        "Read-only query protection",
        1,
        scalar(
            connection,
            "PRAGMA query_only"
        )
    )

    integrity = [
        row[0]
        for row in connection.execute(
            "PRAGMA integrity_check"
        )
    ]

    control(
        "Database integrity",
        ["ok"],
        integrity
    )

    foreign_key_violations = list(
        connection.execute(
            "PRAGMA foreign_key_check"
        )
    )

    control(
        "Declared foreign key violations",
        0,
        len(foreign_key_violations)
    )

    tables = [

        row["name"]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """)
    ]

    views = [

        row["name"]

        for row in connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
            ORDER BY name
        """)
    ]

    control(
        "Enterprise table count",
        EXPECTED_TABLES,
        len(tables)
    )

    control(
        "Enterprise business table count",
        EXPECTED_BUSINESS_TABLES,
        sum(
            not table.startswith("audit_")
            for table in tables
        )
    )

    control(
        "Enterprise SQL view count",
        EXPECTED_VIEWS,
        len(views)
    )

    total_records = 0

    for table in tables:

        rows = scalar(
            connection,
            f"SELECT COUNT(*) FROM {qi(table)}"
        )

        columns = table_columns(
            connection,
            table
        )

        total_records += rows

        TABLE_INVENTORY.append({
            "Table": table,
            "Rows": rows,
            "Columns": len(columns),
            "Declared_Primary_Key_Columns":
                sum(
                    bool(column["pk"])
                    for column in columns
                ),
            "Classification":
                "AUDIT"
                if table.startswith("audit_")
                else "BUSINESS",
        })

    control(
        "Enterprise source and audit records",
        EXPECTED_RECORDS,
        total_records
    )

    log(
        f"Enterprise tables: {len(tables):,}"
    )

    log(
        f"Enterprise records: {total_records:,}"
    )

    log(
        f"Enterprise views: {len(views):,}"
    )

    return tables, views


# ======================================================================
# 8. SERVICE SOURCE DISCOVERY
# ======================================================================

def discover_service_tables(
    connection,
    tables
):

    phase(
        "5. Service management source discovery"
    )

    table_lookup = {
        row["Table"]: row
        for row in TABLE_INVENTORY
    }

    discovered = [

        table

        for table in tables

        if "service" in table.lower()
    ]

    for table, expected_rows in (
        EXPECTED_SERVICE_TABLES.items()
    ):

        control(
            f"Required service table: {table}",
            True,
            table in tables
        )

        actual_rows = table_lookup[
            table
        ]["Rows"]

        control(
            f"Service source records: {table}",
            expected_rows,
            actual_rows
        )

    service_tables = sorted(
        set(discovered)
        | set(EXPECTED_SERVICE_TABLES)
    )

    for table in service_tables:

        columns = table_columns(
            connection,
            table
        )

        SERVICE_INVENTORY.append({
            "Table": table,
            "Rows": table_lookup[table]["Rows"],
            "Columns": len(columns),
            "Dedicated_Service_Source":
                table in EXPECTED_SERVICE_TABLES,
            "Classification":
                "RESTRICTED_INTERNAL",
            "Source_Records_Exported": 0,
        })

        log(
            f"Service source: {table}; "
            f"{table_lookup[table]['Rows']:,} rows; "
            f"{len(columns)} columns"
        )

    additional_candidates = [

        table

        for table in service_tables

        if table not in EXPECTED_SERVICE_TABLES
    ]

    for table in additional_candidates:

        finding(
            "Source scope",
            table,
            "Additional service-named source "
            "requires business interpretation.",
            table_lookup[table]["Rows"]
        )

    return service_tables


# ======================================================================
# 9. SOURCE COLUMN PROFILING
# ======================================================================

def classify_column(name):

    normalized = normalized_name(name)

    if normalized.endswith("id"):

        return "IDENTIFIER"

    if any(
        word in normalized
        for word in (
            "date",
            "timestamp",
            "datetime"
        )
    ):

        return "DATE_CANDIDATE"

    if any(
        word in normalized
        for word in (
            "status",
            "category",
            "type",
            "method"
        )
    ):

        return "CATEGORY_CANDIDATE"

    if any(
        word in normalized
        for word in (
            "amount",
            "cost",
            "price",
            "revenue",
            "charge",
            "fee",
            "rate",
            "discount",
            "tax",
            "total",
            "balance",
            "margin",
            "profit"
        )
    ):

        return "NUMERICAL_CANDIDATE"

    if any(
        word in normalized
        for word in (
            "hour",
            "minute",
            "duration",
            "quantity",
            "qty",
            "percent",
            "count",
            "units"
        )
    ):

        return "NUMERICAL_CANDIDATE"

    return "OTHER"


def profile_columns(
    connection,
    service_tables
):

    phase(
        "6. Source column profiling"
    )

    for table in service_tables:

        columns = table_columns(
            connection,
            table
        )

        expected_rows = scalar(
            connection,
            f"SELECT COUNT(*) FROM {qi(table)}"
        )

        for column in columns:

            name = column["name"]

            identifier = qi(name)

            result = connection.execute(f"""
                SELECT
                    COUNT(*) AS Total_Rows,

                    COALESCE(SUM(
                        CASE WHEN {identifier} IS NULL
                        THEN 1 ELSE 0 END
                    ), 0) AS NULLs,

                    COALESCE(SUM(
                        CASE
                        WHEN typeof({identifier}) = 'text'
                         AND TRIM({identifier}) = ''
                        THEN 1 ELSE 0 END
                    ), 0) AS Blanks,

                    COUNT(DISTINCT {identifier})
                        AS Distinct_Non_NULL,

                    COALESCE(SUM(
                        typeof({identifier}) = 'integer'
                    ), 0) AS Integer_Count,

                    COALESCE(SUM(
                        typeof({identifier}) = 'real'
                    ), 0) AS Real_Count,

                    COALESCE(SUM(
                        typeof({identifier}) = 'text'
                    ), 0) AS Text_Count,

                    COALESCE(SUM(
                        typeof({identifier}) = 'blob'
                    ), 0) AS Blob_Count

                FROM {qi(table)}
            """).fetchone()

            result = dict(result)

            classification = classify_column(
                name
            )

            control(
                f"Column row coverage: {table}.{name}",
                expected_rows,
                result["Total_Rows"]
            )

            control(
                f"SQLite type accounting: {table}.{name}",
                expected_rows,
                sum(
                    result[key]
                    for key in (
                        "NULLs",
                        "Integer_Count",
                        "Real_Count",
                        "Text_Count",
                        "Blob_Count"
                    )
                )
            )

            COLUMN_PROFILE.append({

                "Table": table,

                "Column": name,

                "Declared_Type": column["type"],

                "Ordinal": column["cid"] + 1,

                "Declared_Not_Null":
                    bool(column["notnull"]),

                "Primary_Key_Position":
                    column["pk"],

                "Classification":
                    classification,

                **result,

                "Missing_Percent": round(
                    (
                        result["NULLs"]
                        + result["Blanks"]
                    )
                    / expected_rows * 100,
                    4
                ) if expected_rows else None,
            })

            if result["NULLs"]:

                finding(
                    "Missing values",
                    f"{table}.{name}",
                    "SQL NULL values observed. "
                    "Business interpretation required.",
                    result["NULLs"]
                )

            if result["Blanks"]:

                finding(
                    "Blank values",
                    f"{table}.{name}",
                    "Blank text values observed.",
                    result["Blanks"]
                )

    log(
        f"Service columns profiled: "
        f"{len(COLUMN_PROFILE):,}"
    )


# ======================================================================
# 10. PRIMARY KEY AND GRAIN ASSESSMENT
# ======================================================================

def assess_key(
    connection,
    table,
    columns,
    key_type
):

    quoted = ", ".join(
        qi(column)
        for column in columns
    )

    missing_condition = " OR ".join(

        f"({qi(column)} IS NULL OR "
        f"(typeof({qi(column)}) = 'text' "
        f"AND TRIM({qi(column)}) = ''))"

        for column in columns
    )

    rows = scalar(
        connection,
        f"SELECT COUNT(*) FROM {qi(table)}"
    )

    missing = scalar(
        connection,
        f"""
        SELECT COUNT(*)
        FROM {qi(table)}
        WHERE {missing_condition}
        """
    )

    duplicate_groups = scalar(
        connection,
        f"""
        SELECT COUNT(*)
        FROM (
            SELECT {quoted}
            FROM {qi(table)}
            WHERE NOT ({missing_condition})
            GROUP BY {quoted}
            HAVING COUNT(*) > 1
        )
        """
    )

    excess_rows = scalar(
        connection,
        f"""
        SELECT COALESCE(SUM(n - 1), 0)
        FROM (
            SELECT COUNT(*) AS n
            FROM {qi(table)}
            WHERE NOT ({missing_condition})
            GROUP BY {quoted}
            HAVING COUNT(*) > 1
        )
        """
    )

    valid = (
        missing == 0
        and duplicate_groups == 0
        and rows > 0
    )

    KEY_PROFILE.append({
        "Table": table,
        "Key_Columns": "|".join(columns),
        "Key_Type": key_type,
        "Rows": rows,
        "Missing_Key_Rows": missing,
        "Duplicate_Key_Groups": duplicate_groups,
        "Excess_Duplicate_Rows": excess_rows,
        "Technically_Valid": valid,
        "Business_Grain_Approved": False,
    })

    if not valid:

        finding(
            "Key integrity",
            table,
            f"Candidate key {'|'.join(columns)} "
            "is incomplete, duplicated or empty.",
            missing + excess_rows,
            "HIGH"
        )

    return valid


def assess_keys(
    connection,
    service_tables
):

    phase(
        "7. Primary key and grain assessment"
    )

    for table in service_tables:

        columns = table_columns(
            connection,
            table
        )

        declared = sorted(

            [
                column
                for column in columns
                if column["pk"]
            ],

            key=lambda column: column["pk"]
        )

        if declared:

            key_columns = [
                column["name"]
                for column in declared
            ]

            assess_key(
                connection,
                table,
                key_columns,
                "DECLARED_PRIMARY_KEY"
            )

        else:

            candidates = [

                column["name"]

                for column in columns

                if normalized_name(column["name"])
                == normalized_name(table) + "id"
            ]

            if candidates:

                for candidate in candidates:

                    assess_key(
                        connection,
                        table,
                        [candidate],
                        "INFERRED_PRIMARY_KEY"
                    )

            else:

                finding(
                    "Key discovery",
                    table,
                    "No declared or canonical primary "
                    "key identified.",
                    1,
                    "HIGH"
                )

    log(
        f"Key candidates assessed: "
        f"{len(KEY_PROFILE):,}"
    )


# ======================================================================
# 11. RELATIONSHIP ASSESSMENT
# ======================================================================

def assess_relationship(
    connection,
    child_table,
    child_columns,
    parent_table,
    parent_columns,
    relationship_type
):

    populated_condition = " AND ".join(

        f"c.{qi(column)} IS NOT NULL "
        f"AND NOT ("
        f"typeof(c.{qi(column)}) = 'text' "
        f"AND TRIM(c.{qi(column)}) = '')"

        for column in child_columns
    )

    join_condition = " AND ".join(

        f"p.{qi(parent)} = c.{qi(child)}"

        for child, parent in zip(
            child_columns,
            parent_columns
        )
    )

    parent_keys = ", ".join(
        qi(column)
        for column in parent_columns
    )

    child_rows = scalar(
        connection,
        f"SELECT COUNT(*) FROM {qi(child_table)}"
    )

    populated = scalar(
        connection,
        f"""
        SELECT COUNT(*)
        FROM {qi(child_table)} c
        WHERE {populated_condition}
        """
    )

    matched = scalar(
        connection,
        f"""
        SELECT COUNT(*)
        FROM {qi(child_table)} c
        WHERE {populated_condition}
          AND EXISTS (
              SELECT 1
              FROM {qi(parent_table)} p
              WHERE {join_condition}
          )
        """
    )

    parent_duplicate_groups = scalar(
        connection,
        f"""
        SELECT COUNT(*)
        FROM (
            SELECT {parent_keys}
            FROM {qi(parent_table)}
            GROUP BY {parent_keys}
            HAVING COUNT(*) > 1
        )
        """
    )

    parent_missing_condition = " OR ".join(

        f"{qi(column)} IS NULL OR "
        f"(typeof({qi(column)}) = 'text' "
        f"AND TRIM({qi(column)}) = '')"

        for column in parent_columns
    )

    parent_missing = scalar(
        connection,
        f"""
        SELECT COUNT(*)
        FROM {qi(parent_table)}
        WHERE {parent_missing_condition}
        """
    )

    unmatched = populated - matched

    missing = child_rows - populated

    control(
        f"Relationship row accounting: "
        f"{child_table}.{','.join(child_columns)}"
        f"->{parent_table}",
        child_rows,
        matched + unmatched + missing
    )

    RELATIONSHIPS.append({

        "Child_Table": child_table,

        "Child_Columns":
            "|".join(child_columns),

        "Parent_Table": parent_table,

        "Parent_Columns":
            "|".join(parent_columns),

        "Relationship_Type":
            relationship_type,

        "Child_Rows": child_rows,

        "Populated_References": populated,

        "Missing_References": missing,

        "Matched_References": matched,

        "Unmatched_References": unmatched,

        "Match_Percent": round(
            matched / populated * 100,
            6
        ) if populated else None,

        "Parent_Duplicate_Key_Groups":
            parent_duplicate_groups,

        "Parent_Missing_Keys":
            parent_missing,

        "Complete_Observed_Match":
            populated > 0
            and unmatched == 0,

        "Parent_Key_Technically_Unique":
            parent_duplicate_groups == 0
            and parent_missing == 0,

        "Business_Relationship_Approved": False,

        "New_Foreign_Key_Created": False,
    })

    if unmatched:

        finding(
            "Unmatched relationship",
            f"{child_table}->{parent_table}",
            "Unmatched populated reference "
            "occurrences require investigation.",
            unmatched,
            "HIGH"
        )


def assess_relationships(
    connection,
    tables,
    service_tables
):

    phase(
        "8. Relationship discovery and assessment"
    )

    schemas = {
        table: table_columns(
            connection,
            table
        )
        for table in tables
    }

    parent_registry = {}

    for table, columns in schemas.items():

        declared = [
            column
            for column in columns
            if column["pk"]
        ]

        if len(declared) == 1:

            column = declared[0]["name"]

            parent_registry.setdefault(
                normalized_name(column),
                []
            ).append(
                (table, column)
            )

        elif not declared:

            canonical = [

                column["name"]

                for column in columns

                if normalized_name(column["name"])
                == normalized_name(table) + "id"
            ]

            if len(canonical) == 1:

                parent_registry.setdefault(
                    normalized_name(canonical[0]),
                    []
                ).append(
                    (table, canonical[0])
                )

    registered = set()

    service_set = set(service_tables)

    # Declared foreign keys, including composite keys.

    for child_table in tables:

        grouped = {}

        for row in connection.execute(
            f"PRAGMA foreign_key_list({qi(child_table)})"
        ):

            grouped.setdefault(
                row["id"],
                []
            ).append(dict(row))

        for rows in grouped.values():

            rows.sort(
                key=lambda row: row["seq"]
            )

            parent_table = rows[0]["table"]

            if (
                child_table not in service_set
                and parent_table not in service_set
            ):

                continue

            child_columns = [
                row["from"]
                for row in rows
            ]

            parent_columns = [
                row["to"]
                for row in rows
            ]

            if any(
                column is None
                for column in parent_columns
            ):

                parent_columns = [

                    column["name"]

                    for column in sorted(
                        [
                            item
                            for item in schemas[parent_table]
                            if item["pk"]
                        ],
                        key=lambda item: item["pk"]
                    )
                ]

            if (
                not parent_columns
                or len(child_columns)
                != len(parent_columns)
            ):

                finding(
                    "Relationship metadata",
                    child_table,
                    "Declared relationship requires "
                    "manual key mapping.",
                    1,
                    "HIGH"
                )

                continue

            signature = (
                child_table,
                tuple(child_columns),
                parent_table,
                tuple(parent_columns)
            )

            if signature not in registered:

                assess_relationship(
                    connection,
                    child_table,
                    child_columns,
                    parent_table,
                    parent_columns,
                    "DECLARED_FOREIGN_KEY"
                )

                registered.add(signature)

    # Inferred exact-name relationships.
    # A matching name is not proof of business validity.

    for child_table, columns in schemas.items():

        for column in columns:

            child_column = column["name"]

            normalized = normalized_name(
                child_column
            )

            if not normalized.endswith("id"):

                continue

            for parent_table, parent_column in (
                parent_registry.get(
                    normalized,
                    []
                )
            ):

                if child_table == parent_table:

                    continue

                if (
                    child_table not in service_set
                    and parent_table not in service_set
                ):

                    continue

                signature = (
                    child_table,
                    (child_column,),
                    parent_table,
                    (parent_column,)
                )

                if signature in registered:

                    continue

                assess_relationship(
                    connection,
                    child_table,
                    [child_column],
                    parent_table,
                    [parent_column],
                    "EXACT_NAME_CANDIDATE"
                )

                registered.add(signature)

    log(
        f"Relationship candidates assessed: "
        f"{len(RELATIONSHIPS):,}"
    )

    log(
        f"Unmatched relationship candidates: "
        f"{sum(row['Unmatched_References'] > 0 for row in RELATIONSHIPS):,}"
    )


# ======================================================================
# 12. NUMERICAL FIELD ASSESSMENT
# ======================================================================

def numerical_role(column):

    name = normalized_name(column)

    if any(
        word in name
        for word in (
            "percent",
            "pct",
            "percentage"
        )
    ):

        return "PERCENTAGE_CANDIDATE"

    if any(
        word in name
        for word in (
            "hour",
            "minute",
            "duration"
        )
    ):

        return "TIME_QUANTITY_CANDIDATE"

    if "rate" in name:

        return "RATE_SEMANTICS_UNCONFIRMED"

    if any(
        word in name
        for word in (
            "amount",
            "cost",
            "price",
            "revenue",
            "charge",
            "fee",
            "discount",
            "tax",
            "balance",
            "profit"
        )
    ):

        return "MONETARY_CANDIDATE"

    return "OTHER_NUMERICAL_CANDIDATE"


def assess_numerical_fields(connection):

    phase(
        "9. Numerical field assessment"
    )

    candidates = [

        row

        for row in COLUMN_PROFILE

        if row["Classification"]
        == "NUMERICAL_CANDIDATE"

        or (

            row["Classification"] == "OTHER"

            and (
                row["Integer_Count"]
                + row["Real_Count"]
            ) > 0
        )
    ]

    for row in candidates:

        table = row["Table"]
        column = row["Column"]

        total = 0
        nulls = 0
        blanks = 0
        invalid = 0
        valid = 0
        negatives = 0
        zeros = 0

        exact_s100 = 0
        exact_s1000 = 0

        overflow_s100 = 0
        overflow_s1000 = 0

        minimum = None
        maximum = None

        absolute_s100 = 0
        absolute_s1000 = 0

        for record in connection.execute(
            f"SELECT {qi(column)} "
            f"FROM {qi(table)}"
        ):

            total += 1

            value = record[0]

            if value is None:

                nulls += 1
                continue

            if (
                isinstance(value, str)
                and not value.strip()
            ):

                blanks += 1
                continue

            try:

                number = Decimal(
                    str(value).strip()
                )

                if not number.is_finite():

                    raise InvalidOperation

            except (
                InvalidOperation,
                ValueError,
                TypeError
            ):

                invalid += 1
                continue

            valid += 1

            if number < 0:

                negatives += 1

            if number == 0:

                zeros += 1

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

            for scale in (100, 1000):

                scaled = number * scale

                exact = (
                    scaled
                    == scaled.to_integral_value()
                )

                if not exact:

                    continue

                integer = int(scaled)

                overflow = not (
                    -(2 ** 63)
                    <= integer
                    <= (2 ** 63 - 1)
                )

                if scale == 100:

                    exact_s100 += 1

                    absolute_s100 += abs(integer)

                    overflow_s100 += int(
                        overflow
                    )

                else:

                    exact_s1000 += 1

                    absolute_s1000 += abs(integer)

                    overflow_s1000 += int(
                        overflow
                    )

        control(
            f"Numerical row accounting: "
            f"{table}.{column}",
            total,
            nulls + blanks + invalid + valid
        )

        control(
            f"Numerical source coverage: "
            f"{table}.{column}",
            row["Total_Rows"],
            total
        )

        NUMERICAL_PROFILE.append({

            "Table": table,

            "Column": column,

            "Numerical_Role":
                numerical_role(column),

            "Positions": total,

            "NULLs": nulls,

            "Blanks": blanks,

            "Valid_Numerical_Values": valid,

            "Invalid_Numerical_Values": invalid,

            "Negative_Values": negatives,

            "Zero_Values": zeros,

            "Minimum":
                str(minimum)
                if minimum is not None
                else None,

            "Maximum":
                str(maximum)
                if maximum is not None
                else None,

            "Exact_Scale_100_Values":
                exact_s100,

            "Exact_Scale_1000_Values":
                exact_s1000,

            "Scale_100_Overflow":
                overflow_s100,

            "Scale_1000_Overflow":
                overflow_s1000,

            "Scale_100_Absolute_Integer_Sum":
                str(absolute_s100),

            "Scale_1000_Absolute_Integer_Sum":
                str(absolute_s1000),

            "Scale_100_Observed_Eligible":
                valid > 0
                and invalid == 0
                and blanks == 0
                and exact_s100 == valid
                and overflow_s100 == 0
                and absolute_s100 <= 2 ** 63 - 1,

            "Scale_1000_Observed_Eligible":
                valid > 0
                and invalid == 0
                and blanks == 0
                and exact_s1000 == valid
                and overflow_s1000 == 0
                and absolute_s1000 <= 2 ** 63 - 1,

            "Currency_Confirmed": False,

            "Monetary_Unit_Confirmed": False,

            "Numerical_Semantics_Approved": False,
        })

        if invalid:

            finding(
                "Numerical candidate exception",
                f"{table}.{column}",
                "Non-numerical values detected in "
                "a candidate numerical field. "
                "Classification requires review.",
                invalid
            )

    log(
        f"Numerical candidate fields assessed: "
        f"{len(NUMERICAL_PROFILE):,}"
    )


# ======================================================================
# 13. DATE AND TEMPORAL ASSESSMENT
# ======================================================================

def parse_temporal(value):

    text = str(value).strip()

    try:

        return date.fromisoformat(text)

    except ValueError:

        pass

    try:

        return datetime.fromisoformat(
            text.replace("Z", "+00:00")
        ).date()

    except ValueError:

        return None


def assess_dates(connection):

    phase(
        "10. Temporal and category assessment"
    )

    candidates = [

        row

        for row in COLUMN_PROFILE

        if row["Classification"]
        == "DATE_CANDIDATE"
    ]

    for row in candidates:

        table = row["Table"]
        column = row["Column"]

        valid = 0
        invalid = 0
        nulls = 0
        blanks = 0

        earliest = None
        latest = None

        for record in connection.execute(
            f"SELECT {qi(column)} "
            f"FROM {qi(table)}"
        ):

            value = record[0]

            if value is None:

                nulls += 1
                continue

            if not str(value).strip():

                blanks += 1
                continue

            parsed = parse_temporal(value)

            if parsed is None:

                invalid += 1
                continue

            valid += 1

            earliest = (
                parsed
                if earliest is None
                else min(earliest, parsed)
            )

            latest = (
                parsed
                if latest is None
                else max(latest, parsed)
            )

        control(
            f"Temporal row accounting: "
            f"{table}.{column}",
            row["Total_Rows"],
            valid + invalid + nulls + blanks
        )

        DATE_PROFILE.append({

            "Table": table,

            "Column": column,

            "Positions": row["Total_Rows"],

            "Valid_ISO_Dates": valid,

            "Invalid_Or_Unsupported_Dates":
                invalid,

            "NULLs": nulls,

            "Blanks": blanks,

            "Earliest_Date":
                earliest.isoformat()
                if earliest
                else None,

            "Latest_Date":
                latest.isoformat()
                if latest
                else None,

            "Observed_Calendar_Span_Days":
                (latest - earliest).days
                if earliest and latest
                else None,

            "Business_Date_Semantics_Approved":
                False,
        })

        if invalid:

            finding(
                "Temporal candidate exception",
                f"{table}.{column}",
                "Non-ISO or unsupported temporal "
                "values require interpretation.",
                invalid
            )

    # Profile category frequency without exporting
    # the actual category values.

    for row in COLUMN_PROFILE:

        if row["Classification"] != (
            "CATEGORY_CANDIDATE"
        ):

            continue

        table = row["Table"]
        column = row["Column"]

        frequencies = [

            result[0]

            for result in connection.execute(f"""
                SELECT COUNT(*)
                FROM {qi(table)}
                WHERE {qi(column)} IS NOT NULL
                GROUP BY {qi(column)}
                ORDER BY COUNT(*) DESC
            """)
        ]

        control(
            f"Category frequency accounting: "
            f"{table}.{column}",
            row["Total_Rows"] - row["NULLs"],
            sum(frequencies)
        )

        STATUS_PROFILE.append({

            "Table": table,

            "Column": column,

            "Distinct_Non_NULL_Categories":
                len(frequencies),

            "Non_NULL_Positions":
                sum(frequencies),

            "Largest_Category_Count":
                max(frequencies)
                if frequencies
                else 0,

            "Smallest_Category_Count":
                min(frequencies)
                if frequencies
                else 0,

            "Singleton_Categories":
                sum(
                    count == 1
                    for count in frequencies
                ),

            "Category_Labels_Exported":
                False,

            "Business_Status_Mapping_Approved":
                False,
        })

    log(
        f"Temporal fields assessed: "
        f"{len(DATE_PROFILE):,}"
    )

    log(
        f"Category fields assessed: "
        f"{len(STATUS_PROFILE):,}"
    )


# ======================================================================
# 14. EXISTING ANALYTICAL VIEW ASSESSMENT
# ======================================================================

def assess_existing_views(
    connection,
    views,
    tables,
    service_tables
):

    phase(
        "11. Existing analytical views and dependencies"
    )

    for view in EXPECTED_SERVICE_VIEWS:

        control(
            f"Existing service view: {view}",
            True,
            view in views
        )

    objects = tables + views

    object_lookup = {
        name.lower(): name
        for name in objects
    }

    service_set = set(service_tables)

    for view in views:

        definition = scalar(
            connection,
            """
            SELECT sql
            FROM sqlite_master
            WHERE type = 'view'
              AND name = ?
            """,
            (view,)
        )

        if not definition:

            continue

        tokens = re.findall(
            r"\b(?:FROM|JOIN)\s+"
            r'(?:"([^"]+)"|'
            r"\[([^\]]+)\]|"
            r"`([^`]+)`|"
            r"([A-Za-z_][A-Za-z0-9_]*))",
            definition,
            flags=re.IGNORECASE
        )

        references = set()

        for token in tokens:

            name = next(
                (
                    value
                    for value in token
                    if value
                ),
                ""
            )

            if name.lower() in object_lookup:

                references.add(
                    object_lookup[name.lower()]
                )

        direct_service_dependencies = (
            references & service_set
        )

        relevant = (

            view in EXPECTED_SERVICE_VIEWS

            or "service" in view.lower()

            or bool(direct_service_dependencies)
        )

        if not relevant:

            continue

        rows = scalar(
            connection,
            f"SELECT COUNT(*) FROM {qi(view)}"
        )

        columns = table_columns(
            connection,
            view
        )

        if view in EXPECTED_SERVICE_VIEWS:

            control(
                f"Existing service view rows: {view}",
                EXPECTED_SERVICE_VIEWS[view],
                rows
            )

        VIEW_INVENTORY.append({

            "View": view,

            "Rows": rows,

            "Columns": len(columns),

            "Column_Names": "|".join(
                column["name"]
                for column in columns
            ),

            "Definition_SHA256":
                hashlib.sha256(
                    definition.encode("utf-8")
                ).hexdigest().upper(),

            "Direct_Service_Dependencies":
                len(direct_service_dependencies),

            "Previously_Registered_Service_View":
                view in EXPECTED_SERVICE_VIEWS,

            "Existing_View_Modified": False,

            "Reuse_Assessment_Required": True,
        })

        for dependency in sorted(references):

            DEPENDENCIES.append({

                "View": view,

                "Referenced_Object": dependency,

                "Object_Type":
                    "TABLE"
                    if dependency in tables
                    else "VIEW",

                "Dedicated_Service_Source":
                    dependency in service_set,

                "Discovery_Method":
                    "STATIC_FROM_JOIN_SCAN",

                "Dependency_Completeness_Certified":
                    False,
            })

    log(
        f"Relevant existing views: "
        f"{len(VIEW_INVENTORY):,}"
    )

    log(
        f"Direct dependency candidates: "
        f"{len(DEPENDENCIES):,}"
    )


# ======================================================================
# 15. ANALYTICAL DEVELOPMENT REQUIREMENTS
# ======================================================================

def establish_requirements():

    phase(
        "12. Analytical requirements and governance"
    )

    proposed = [

        (
            "SRV-01",
            "Service engagement analytical grain",
            "Validate engagement identifier, customer "
            "reference, service type and lifecycle fields."
        ),

        (
            "SRV-02",
            "Service engagement lifecycle",
            "Determine available start, completion, "
            "closure and cancellation semantics."
        ),

        (
            "SRV-03",
            "Service workforce allocation",
            "Validate engagement assignments and "
            "employee relationships."
        ),

        (
            "SRV-04",
            "Service labor hours",
            "Validate recorded time quantities, units "
            "and aggregation grain."
        ),

        (
            "SRV-05",
            "Billable and non-billable labor",
            "Establish whether a supported billable "
            "classification exists."
        ),

        (
            "SRV-06",
            "Service billing completeness",
            "Investigate billing coverage without "
            "assuming every engagement is billable."
        ),

        (
            "SRV-07",
            "Service billing monetary precision",
            "Validate numerical semantics and "
            "appropriate fixed-point scales."
        ),

        (
            "SRV-08",
            "Service revenue recognition",
            "Distinguish recorded billing from "
            "recognized revenue and cash receipts."
        ),

        (
            "SRV-09",
            "Service labor cost",
            "Identify supported historical labor cost "
            "inputs without assuming current pay rates."
        ),

        (
            "SRV-10",
            "Service profitability",
            "Assess availability of complete attributable "
            "revenue and cost components."
        ),

        (
            "SRV-11",
            "Service financial reconciliation",
            "Investigate invoice and ledger relationships "
            "before claiming financial reconciliation."
        ),

        (
            "SRV-12",
            "Customer service performance",
            "Assess available customer-level engagement "
            "and billing information."
        ),

        (
            "SRV-13",
            "Service employee utilization",
            "Require validated available-capacity "
            "denominators before utilization KPIs."
        ),

        (
            "SRV-14",
            "Service engagement duration",
            "Validate chronological consistency and "
            "business date definitions."
        ),

        (
            "SRV-15",
            "Service backlog",
            "Require approved open-status definitions "
            "and an explicit reporting date."
        ),

        (
            "SRV-16",
            "Service SLA performance",
            "Require documented SLA targets and "
            "eligible response or completion timestamps."
        ),

        (
            "SRV-17",
            "Customer satisfaction",
            "Require actual survey or satisfaction "
            "measurements; do not infer from billing."
        ),

        (
            "SRV-18",
            "Warranty and maintenance",
            "Establish whether dedicated records or "
            "supported service classifications exist."
        ),

        (
            "SRV-19",
            "Existing SQL view reuse",
            "Review HR and Sales service views before "
            "creating additional analytical definitions."
        ),

        (
            "SRV-20",
            "Cross-department integration",
            "Prevent fan-out and double counting across "
            "service, sales, HR, payroll and finance."
        ),

        (
            "SRV-21",
            "Service analytical grain validation",
            "Require complete and unique analytical keys."
        ),

        (
            "SRV-22",
            "Service confidentiality",
            "Restrict employee-level and customer-level "
            "analytical information."
        ),

        (
            "SRV-23",
            "Independent analytical validation",
            "Reconcile future SQL outputs against "
            "independent source calculations."
        ),

        (
            "SRV-24",
            "Controlled production promotion",
            "Require accepted regression evidence "
            "before modifying production views."
        ),

        (
            "SRV-25",
            "Business KPI certification",
            "Require approved definitions, denominators, "
            "accounting semantics and governance."
        ),
    ]

    for requirement_id, title, description in proposed:

        REQUIREMENTS.append({

            "Requirement_ID": requirement_id,

            "Requirement": title,

            "Description": description,

            "Status":
                "PENDING_SOURCE_INTERPRETATION",

            "SQL_Development_Approved": False,

            "Business_KPI_Approved": False,
        })

    rules = {

        "Read-only source assessment": True,

        "Source data modifications permitted": False,

        "SQL view modifications permitted": False,

        "New foreign keys permitted": False,

        "Source record exports permitted": False,

        "Employee-level exports permitted": False,

        "Customer-level exports permitted": False,

        "Historical payroll certificate authenticated":
            CERTIFICATE_AUTHENTICATED,

        "Historical payroll manifest authenticated":
            MANIFEST_AUTHENTICATED,

        "Service business grain approved": False,

        "Inferred relationships approved": False,

        "Currency confirmed": False,

        "Monetary unit confirmed": False,

        "Service labor time unit confirmed": False,

        "Service billing completeness certified": False,

        "Service revenue recognition certified": False,

        "Service labor cost certified": False,

        "Service profitability certified": False,

        "Service-to-finance reconciliation certified":
            False,

        "Service utilization denominator approved":
            False,

        "Service SLA definitions approved": False,

        "Customer satisfaction availability certified":
            False,

        "Warranty coverage certified": False,

        "Historical service completeness certified":
            False,

        "Operating system permissions verified": False,

        "Anonymization certified": False,

        "Business KPI certification completed": False,

        "Unconditional SQL development approved": False,

        "Public release approved": False,
    }

    for rule, status in rules.items():

        GOVERNANCE.append({
            "Rule": rule,
            "Status": status,
        })

    log(
        f"Analytical requirements registered: "
        f"{len(REQUIREMENTS):,}"
    )

    log(
        f"Governance rules registered: "
        f"{len(GOVERNANCE):,}"
    )


# ======================================================================
# 16. FINAL DATABASE AND EVIDENCE PRESERVATION
# ======================================================================

def verify_preservation():

    phase(
        "13. Final database and evidence preservation"
    )

    for path, before in (
        DATABASE_BEFORE.items()
    ):

        after = (
            sha256(path)
            if path.is_file()
            else None
        )

        DATABASE_PRESERVATION.append({

            "Database": str(path),

            "Before_SHA256": before,

            "After_SHA256": after,

            "Unchanged": before == after,
        })

    for path, before in (
        PROTECTED_FILES.items()
    ):

        after = (
            sha256(path)
            if path.is_file()
            else None
        )

        FILE_PRESERVATION.append({

            "File": str(path),

            "Before_SHA256": before,

            "After_SHA256": after,

            "Unchanged": before == after,
        })

    control(
        "Protected database preservation coverage",
        len(DATABASE_BEFORE),
        len(DATABASE_PRESERVATION)
    )

    control(
        "Changed protected databases",
        0,
        sum(
            not row["Unchanged"]
            for row in DATABASE_PRESERVATION
        )
    )

    control(
        "Changed historical evidence files",
        0,
        sum(
            not row["Unchanged"]
            for row in FILE_PRESERVATION
        )
    )

    if SCHEMA_BEFORE is not None:

        control(
            "Database schema unchanged",
            True,
            SCHEMA_BEFORE == SCHEMA_AFTER
        )

    if ASSESSMENT_COMPLETED:

        control(
            "All protected databases assessed",
            10,
            len(DATABASE_PRESERVATION)
        )

        assert_no_sidecars()


# ======================================================================
# 17. REPORT GENERATION
# ======================================================================

def generate_reports():

    phase(
        "14. Assessment report generation"
    )

    reports = {

        "1023_service_assessment_evidence.csv":
            EVIDENCE,

        "1024_service_enterprise_inventory.csv":
            TABLE_INVENTORY,

        "1025_service_source_inventory.csv":
            SERVICE_INVENTORY,

        "1026_service_column_profile.csv":
            COLUMN_PROFILE,

        "1027_service_key_assessment.csv":
            KEY_PROFILE,

        "1028_service_relationship_assessment.csv":
            RELATIONSHIPS,

        "1029_service_numerical_assessment.csv":
            NUMERICAL_PROFILE,

        "1030_service_temporal_assessment.csv":
            DATE_PROFILE,

        "1031_service_category_assessment.csv":
            STATUS_PROFILE,

        "1032_service_existing_view_inventory.csv":
            VIEW_INVENTORY,

        "1033_service_dependency_candidates.csv":
            DEPENDENCIES,

        "1034_service_data_quality_findings.csv":
            QUALITY_FINDINGS,

        "1035_service_analytical_requirements.csv":
            REQUIREMENTS,

        "1036_service_governance.csv":
            GOVERNANCE,

        "1037_service_database_preservation.csv":
            DATABASE_PRESERVATION,

        "1038_service_file_preservation.csv":
            FILE_PRESERVATION,
    }

    for filename, rows in reports.items():

        write_csv(
            filename,
            rows
        )

    log(
        f"Supporting assessment reports written: "
        f"{len(reports)}"
    )

    write_json(
        "1039_service_assessment_controls.json",
        CONTROLS
    )

    write_json(
        "1040_service_assessment_events.json",
        EVENTS
    )


# ======================================================================
# 18. FINAL SUMMARY
# ======================================================================

def generate_summary():

    failed = sum(

        row["Status"] == "FAIL"

        for row in CONTROLS
    )

    all_databases_unchanged = (

        len(DATABASE_PRESERVATION) == 10

        and all(
            row["Unchanged"]
            for row in DATABASE_PRESERVATION
        )
    )

    all_files_unchanged = (

        bool(FILE_PRESERVATION)

        and len(FILE_PRESERVATION)
        == len(PROTECTED_FILES)

        and all(
            row["Unchanged"]
            for row in FILE_PRESERVATION
        )
    )

    technical_passed = (

        ERROR is None

        and ASSESSMENT_COMPLETED

        and failed == 0

        and all_databases_unchanged

        and all_files_unchanged

        and CERTIFICATE_AUTHENTICATED

        and MANIFEST_AUTHENTICATED

        and SCHEMA_BEFORE is not None

        and SCHEMA_BEFORE == SCHEMA_AFTER
    )

    summary = {

        "Run_ID": RUN_ID,

        "Script": SCRIPT,

        "Version": VERSION,

        "Previous_Run_ID": PREVIOUS_RUN,

        "Production_SHA256":
            PRODUCTION_SHA256,

        "Controls_Assessed":
            len(CONTROLS),

        "Controls_Passed":
            len(CONTROLS) - failed,

        "Controls_Failed": failed,

        "Historical_Evidence_Files":
            len(PROTECTED_FILES),

        "Payroll_Certificate_Authenticated":
            CERTIFICATE_AUTHENTICATED,

        "Payroll_Certification_Manifest_Authenticated":
            MANIFEST_AUTHENTICATED,

        "Enterprise_Tables":
            len(TABLE_INVENTORY),

        "Enterprise_Source_And_Audit_Records":
            sum(
                row["Rows"]
                for row in TABLE_INVENTORY
            ),

        "Enterprise_SQL_Views":
            sum(
                row[0] == "view"
                for row in SCHEMA_BEFORE
            ) if SCHEMA_BEFORE else 0,

        "Dedicated_Service_Tables":
            sum(
                row["Dedicated_Service_Source"]
                for row in SERVICE_INVENTORY
            ),

        "Dedicated_Service_Records":
            sum(
                row["Rows"]
                for row in SERVICE_INVENTORY
                if row["Dedicated_Service_Source"]
            ),

        "Service_Candidate_Tables":
            len(SERVICE_INVENTORY),

        "Service_Candidate_Records":
            sum(
                row["Rows"]
                for row in SERVICE_INVENTORY
            ),

        "Service_Columns_Profiled":
            len(COLUMN_PROFILE),

        "Key_Candidates_Assessed":
            len(KEY_PROFILE),

        "Technically_Valid_Key_Candidates":
            sum(
                row["Technically_Valid"]
                for row in KEY_PROFILE
            ),

        "Relationship_Candidates_Assessed":
            len(RELATIONSHIPS),

        "Complete_Observed_Relationship_Matches":
            sum(
                row["Complete_Observed_Match"]
                for row in RELATIONSHIPS
            ),

        "Relationships_With_Unmatched_References":
            sum(
                row["Unmatched_References"] > 0
                for row in RELATIONSHIPS
            ),

        "Unmatched_Reference_Occurrences":
            sum(
                row["Unmatched_References"]
                for row in RELATIONSHIPS
            ),

        "Numerical_Candidate_Fields":
            len(NUMERICAL_PROFILE),

        "Numerical_Candidate_Positions":
            sum(
                row["Positions"]
                for row in NUMERICAL_PROFILE
            ),

        "Invalid_Numerical_Candidate_Values":
            sum(
                row["Invalid_Numerical_Values"]
                for row in NUMERICAL_PROFILE
            ),

        "Temporal_Candidate_Fields":
            len(DATE_PROFILE),

        "Invalid_Or_Unsupported_Temporal_Values":
            sum(
                row["Invalid_Or_Unsupported_Dates"]
                for row in DATE_PROFILE
            ),

        "Category_Candidate_Fields":
            len(STATUS_PROFILE),

        "Relevant_Existing_SQL_Views":
            len(VIEW_INVENTORY),

        "Direct_Dependency_Candidates":
            len(DEPENDENCIES),

        "Data_Quality_Findings":
            len(QUALITY_FINDINGS),

        "High_Priority_Findings":
            sum(
                row["Severity"] == "HIGH"
                for row in QUALITY_FINDINGS
            ),

        "Analytical_Requirements":
            len(REQUIREMENTS),

        "Governance_Rules":
            len(GOVERNANCE),

        "Protected_Databases":
            len(DATABASE_PRESERVATION),

        "All_Databases_Unchanged":
            all_databases_unchanged,

        "Protected_Files":
            len(FILE_PRESERVATION),

        "All_Protected_Files_Unchanged":
            all_files_unchanged,

        "Database_Schema_Unchanged":
            SCHEMA_BEFORE is not None
            and SCHEMA_BEFORE == SCHEMA_AFTER,

        "Source_Data_Modifications": 0,

        "SQL_Views_Created": 0,

        "SQL_Views_Modified": 0,

        "New_Foreign_Keys": 0,

        "Employee_Level_Records_Exported": 0,

        "Customer_Level_Records_Exported": 0,

        "Source_Record_Exports": 0,

        "Business_Relationships_Approved": 0,

        "Business_KPIs_Certified": 0,

        "Currency_Confirmed": False,

        "Monetary_Unit_Confirmed": False,

        "Service_Profitability_Certified": False,

        "Business_Approval_Completed": False,

        "Public_Release_Approved": False,

        "Service_Source_Assessment_Passed":
            technical_passed,

        "Ready_For_Script_49A2":
            technical_passed,

        "Ready_For_Unconditional_SQL_Development":
            False,

        "Production_Database_Promoted": False,

        "Execution_Error": ERROR,

        "Execution_Time_Seconds":
            elapsed(),

        "Archive": str(ARCHIVE),

        "Report_SHA256":
            dict(REPORT_HASHES),
    }

    path = ARCHIVE / (
        "1041_service_source_assessment_summary.json"
    )

    with path.open(
        "w",
        encoding="utf-8"
    ) as handle:

        json.dump(
            summary,
            handle,
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        )

        handle.write("\n")

    print("\n" + "=" * 75)

    print(
        "SERVICE MANAGEMENT SOURCE "
        "ASSESSMENT COMPLETION"
    )

    print("=" * 75)

    display_fields = [

        "Run_ID",

        "Controls_Assessed",

        "Controls_Passed",

        "Controls_Failed",

        "Historical_Evidence_Files",

        "Payroll_Certificate_Authenticated",

        "Payroll_Certification_Manifest_Authenticated",

        "Enterprise_Tables",

        "Enterprise_Source_And_Audit_Records",

        "Enterprise_SQL_Views",

        "Dedicated_Service_Tables",

        "Dedicated_Service_Records",

        "Service_Columns_Profiled",

        "Key_Candidates_Assessed",

        "Technically_Valid_Key_Candidates",

        "Relationship_Candidates_Assessed",

        "Relationships_With_Unmatched_References",

        "Unmatched_Reference_Occurrences",

        "Numerical_Candidate_Fields",

        "Invalid_Numerical_Candidate_Values",

        "Temporal_Candidate_Fields",

        "Invalid_Or_Unsupported_Temporal_Values",

        "Relevant_Existing_SQL_Views",

        "Data_Quality_Findings",

        "High_Priority_Findings",

        "Analytical_Requirements",

        "Governance_Rules",

        "Protected_Databases",

        "All_Databases_Unchanged",

        "All_Protected_Files_Unchanged",

        "Database_Schema_Unchanged",

        "Service_Source_Assessment_Passed",

        "Ready_For_Script_49A2",

        "Ready_For_Unconditional_SQL_Development",

        "Execution_Time_Seconds",

        "Execution_Error",

        "Archive",
    ]

    for field in display_fields:

        print(
            f"{field}: {summary[field]}"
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
        sha256(path)
    )

    print("=" * 75)

    return technical_passed


# ======================================================================
# 19. MAIN EXECUTION
# ======================================================================

def main():

    global ERROR
    global SCHEMA_AFTER
    global ASSESSMENT_COMPLETED

    connection = None

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False
    )

    try:

        preflight()

        authenticate_previous()

        protect_databases()

        connection = connect_readonly()

        connection.execute("BEGIN")

        tables, views = inventory_database(
            connection
        )

        service_tables = discover_service_tables(
            connection,
            tables
        )

        profile_columns(
            connection,
            service_tables
        )

        assess_keys(
            connection,
            service_tables
        )

        assess_relationships(
            connection,
            tables,
            service_tables
        )

        assess_numerical_fields(
            connection
        )

        assess_dates(
            connection
        )

        assess_existing_views(
            connection,
            views,
            tables,
            service_tables
        )

        establish_requirements()

        SCHEMA_AFTER = schema_snapshot(
            connection
        )

        connection.rollback()

        connection.close()

        connection = None

        ASSESSMENT_COMPLETED = True

    except Exception as exception:

        ERROR = (
            f"{type(exception).__name__}: "
            f"{exception}"
        )

        log(ERROR)

        with (
            ARCHIVE / "execution_error.txt"
        ).open(
            "w",
            encoding="utf-8"
        ) as handle:

            handle.write(
                traceback.format_exc()
            )

    finally:

        if connection is not None:

            try:

                SCHEMA_AFTER = schema_snapshot(
                    connection
                )

                connection.rollback()

            finally:

                connection.close()

        try:

            verify_preservation()

        except Exception as exception:

            preservation_error = (
                f"{type(exception).__name__}: "
                f"{exception}"
            )

            ERROR = (

                f"{ERROR}; {preservation_error}"

                if ERROR

                else preservation_error
            )

            log(preservation_error)

        try:

            generate_reports()

            passed = generate_summary()

        finally:

            if LOCK_ACQUIRED:

                LOCK.unlink(
                    missing_ok=True
                )

    if not passed:

        raise SystemExit(1)


if __name__ == "__main__":

    main()
