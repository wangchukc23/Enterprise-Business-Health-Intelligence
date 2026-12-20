
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
======================================

Script: 45A
Title: Payroll and Compensation Source Assessment
Version: 1.0

Purpose:
    Establish the source-data foundation for payroll,
    compensation, labor cost and financial reconciliation.

Predecessor:
    Script 44 version 1.1
    HR Final Technical Certification

Database access:
    READ ONLY

Restrictions:
    No source-data modifications.
    No SQL view creation.
    No employee-level record exports.
    No business KPI certification.
    No currency assumptions.
    No compensation approval.
"""

from pathlib import Path
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from collections import Counter, defaultdict
import sqlite3
import hashlib
import csv
import json
import re
import time


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

SCRIPT = "45A"
SCRIPT_VERSION = "1.0"

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_DIR = ROOT / "04_SQL"
DB_DIR = SQL_DIR / "Database"
DEV_DIR = DB_DIR / "Development"
BACKUP_DIR = DB_DIR / "Backups"

PRODUCTION_DB = (
    DB_DIR / "enterprise_business_health.db"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

RUN_ARCHIVE = (
    BACKUP_DIR
    / "Payroll_Source_Assessment_Runs"
    / RUN_ID
)

HR_RUN_ID = "20261212_225116_074865"

HR_ARCHIVE = (
    BACKUP_DIR
    / "HR_Final_Certification_Runs"
    / HR_RUN_ID
)

HR_CERTIFICATION_DIR = (
    ROOT
    / "03_Processed_Data"
    / "HR"
    / "Certification"
    / HR_RUN_ID
)

HR_SUMMARY_SHA256 = (
    "975842020217B7ECEDE2CC7C54FD90658EE61FA5312877AB59CC8069127F169B"
)

HR_CERTIFICATE_SHA256 = (
    "3D13BD927F0534EE52BD23DDE478D76C1D5E8B84281D8DED13BC387EEF50D77C"
)

HR_MANIFEST_SHA256 = (
    "63E4A56DEB72B3C9ADEBCDA05C4E29AF013424DEAEEF7F2B29993F3B8E68B3F7"
)

EXPECTED_TABLES = 85
EXPECTED_SOURCE_ROWS = 2270350
EXPECTED_VIEWS = 122
EXPECTED_VIEW_ROWS = 3107244
EXPECTED_VIEW_CELLS = 57508607

EXPECTED_HR_VIEWS = 25

DATABASES = {

    "Production": (
        PRODUCTION_DB,
        "737345E8B2F1A6685F23FF4D57F574AC5841D01B719162131EBF794A8634E0E1"
    ),

    "Finance Development": (
        DEV_DIR / "enterprise_business_health_dev.db",
        "794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0"
    ),

    "Sales Development": (
        DEV_DIR / "enterprise_business_health_sales_dev.db",
        "A5E569601036852E665055562091165D84D2B1209F49572C193BE2F50CB64264"
    ),

    "Procurement Development": (
        DEV_DIR / "enterprise_business_health_procurement_dev.db",
        "E2D785C29B4205FBAD7D4F8521F68DFDAF3723031C245AD96A0D5181FB350B11"
    ),

    "Manufacturing Development": (
        DEV_DIR / "enterprise_business_health_manufacturing_dev.db",
        "DAEE3DECD67A864EF13D3F6343680FD1EF9B25E8B1C42D21FA3A47D2FB55E2A2"
    ),

    "Inventory Development": (
        DEV_DIR / "enterprise_business_health_inventory_dev.db",
        "7E1C3547B4C6C29EB65BFBE1952024FE76359E3EA86CAACA4F6A1BF33341D998"
    ),

    "HR Development": (
        DEV_DIR / "enterprise_business_health_hr_dev.db",
        "737345E8B2F1A6685F23FF4D57F574AC5841D01B719162131EBF794A8634E0E1"
    )
}


# ============================================================
# 2. DISCOVERY REGISTRIES
# ============================================================

CORE_PAYROLL_TERMS = (

    "payroll",
    "paycheck",
    "payslip",
    "compensation",
    "salary",
    "wage",
    "earning",
    "deduction",
    "withholding",
    "benefit",
    "commission",
    "bonus",
    "reimbursement",
    "employertax",
    "payrate",
    "paycode"
)

WORKFORCE_TERMS = (

    "employee",
    "costcenter",
    "timeclock",
    "overtime",
    "attendance",
    "absence",
    "shift",
    "labor",
    "labour",
    "workforce"
)

FINANCE_TERMS = (

    "generalledger",
    "journal",
    "account",
    "currency",
    "exchangerate",
    "fiscalperiod",
    "financialperiod",
    "payment",
    "tax"
)

OPERATIONS_TERMS = (

    "workorder",
    "workcenter",
    "serviceengagement",
    "servicetime",
    "production",
    "manufacturing",
    "project"
)

MONETARY_TERMS = (

    "amount",
    "salary",
    "wage",
    "grosspay",
    "netpay",
    "basepay",
    "totalpay",
    "hourlyrate",
    "payrate",
    "cost",
    "earning",
    "deduction",
    "contribution",
    "withholding",
    "commission",
    "bonus",
    "premium",
    "reimbursement",
    "debit",
    "credit",
    "balance",
    "tax"
)

SENSITIVE_TERMS = (

    "firstname",
    "lastname",
    "middlename",
    "fullname",
    "employeename",
    "birthdate",
    "dateofbirth",
    "socialsecurity",
    "ssn",
    "taxidentifier",
    "taxid",
    "nationalid",
    "passport",
    "bankaccount",
    "routingnumber",
    "bankrouting",
    "address",
    "email",
    "phone",
    "medical",
    "disability",
    "emergencycontact",
    "password"
)

NUMERIC_TERMS = (

    "hours",
    "minutes",
    "quantity",
    "percent",
    "percentage",
    "rate",
    "multiplier",
    "count",
    "days",
    "units"
)


# ============================================================
# 3. EXECUTION STATE
# ============================================================

START_TIME = time.perf_counter()

CONTROLS = []
EVENTS = []
EVIDENCE = []

INVENTORY = []
CANDIDATES = []
COLUMN_PROFILES = []
KEY_PROFILES = []
RELATIONSHIPS = []

MONETARY_PROFILES = []
NUMERIC_PROFILES = []
TEMPORAL_PROFILES = []
CURRENCY_PROFILES = []

PAYROLL_DIAGNOSTICS = []
OPPORTUNITIES = []
GOVERNANCE = []
PRESERVATION = []

DB_HASHES_BEFORE = {}
DB_HASHES_AFTER = {}

TABLE_METADATA = {}
TABLE_COUNTS = {}

PROTECTED_EVIDENCE = {}

EXECUTION_ERROR = None

CONNECTION = None


# ============================================================
# 4. GENERAL UTILITIES
# ============================================================

def log(message):

    timestamp = datetime.now().strftime(
        "%H:%M:%S"
    )

    EVENTS.append({

        "Timestamp": datetime.now().isoformat(),

        "Event": message
    })

    print(
        f"[{timestamp}] {message}",
        flush=True
    )


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()


def normalize(value):

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(value).lower()
    )


def quote_identifier(value):

    return '"' + str(value).replace(
        '"',
        '""'
    ) + '"'


def control(category, description, expected, actual):

    passed = expected == actual

    CONTROLS.append({

        "Control_ID": (
            f"PAY45A_{len(CONTROLS) + 1:06d}"
        ),

        "Category": category,

        "Description": description,

        "Expected": expected,

        "Actual": actual,

        "Status": "PASS" if passed else "FAIL"
    })

    return passed


def require(category, description, expected, actual):

    if not control(
        category,
        description,
        expected,
        actual
    ):

        raise RuntimeError(
            f"{description}: "
            f"expected={expected!r}; "
            f"actual={actual!r}"
        )


def scalar(connection, sql, parameters=()):

    return connection.execute(
        sql,
        parameters
    ).fetchone()[0]


def write_csv(filename, records):

    path = RUN_ARCHIVE / filename

    if not records:

        with path.open(
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            csv.writer(file).writerow(
                ["No_Records"]
            )

        return path

    fields = list(
        dict.fromkeys(
            field
            for row in records
            for field in row
        )
    )

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(

            file,

            fieldnames=fields,

            quoting=csv.QUOTE_ALL
        )

        writer.writeheader()

        writer.writerows(records)

    return path


def write_json(filename, content):

    path = RUN_ARCHIVE / filename

    with path.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(

            content,

            file,

            indent=2,

            ensure_ascii=False,

            default=str
        )

    return path


def sidecars_absent(path):

    return not any(

        Path(
            str(path) + suffix
        ).exists()

        for suffix in (
            "-wal",
            "-shm",
            "-journal"
        )
    )


def column_names(table):

    return [

        column["Column"]

        for column in TABLE_METADATA[table]
    ]


def contains_any(value, terms):

    return any(

        term in value

        for term in terms
    )


# ============================================================
# 5. DATABASE FINGERPRINT VERIFICATION
# ============================================================

def verify_databases_before():

    log(
        "[1/13] Verifying protected databases"
    )

    for name, (path, expected) in DATABASES.items():

        require(
            "Database Preservation",
            f"{name}: database exists",
            True,
            path.is_file()
        )

        require(
            "Database Preservation",
            f"{name}: sidecars absent",
            True,
            sidecars_absent(path)
        )

        actual = sha256_file(path)

        DB_HASHES_BEFORE[name] = actual

        require(
            "Database Preservation",
            f"{name}: initial SHA256",
            expected,
            actual
        )

        log(
            f"{name}: fingerprint PASS"
        )


def verify_databases_after():

    log(
        "[12/13] Verifying final database preservation"
    )

    for name, (path, expected) in DATABASES.items():

        try:

            actual = (
                sha256_file(path)
                if path.is_file()
                else None
            )

            sidecars = sidecars_absent(path)

        except OSError:

            actual = None
            sidecars = False

        DB_HASHES_AFTER[name] = actual

        before = DB_HASHES_BEFORE.get(name)

        unchanged = (

            before is not None

            and before == actual

            and actual == expected

            and sidecars
        )

        PRESERVATION.append({

            "Database": name,

            "Expected_SHA256": expected,

            "SHA256_Before": before,

            "SHA256_After": actual,

            "Sidecars_Absent": sidecars,

            "Unchanged": unchanged
        })

        control(
            "Database Preservation",
            f"{name}: final preservation",
            True,
            unchanged
        )


# ============================================================
# 6. HISTORICAL CERTIFICATION VERIFICATION
# ============================================================

def verify_evidence_file(path, expected):

    require(
        "Historical Evidence",
        f"{path.name}: exists",
        True,
        path.is_file()
    )

    actual = sha256_file(path)

    require(
        "Historical Evidence",
        f"{path.name}: SHA256",
        expected,
        actual
    )

    PROTECTED_EVIDENCE[path] = actual

    EVIDENCE.append({

        "File": path.name,

        "Path": str(path),

        "Expected_SHA256": expected,

        "Actual_SHA256": actual,

        "Status": "PASS"
    })


def locate_pinned_file(directory, expected_hash):

    require(
        "Historical Evidence",
        f"{directory.name}: directory exists",
        True,
        directory.is_dir()
    )

    matches = []

    for path in sorted(
        directory.rglob("*.json")
    ):

        if (
            path.is_file()
            and sha256_file(path) == expected_hash
        ):

            matches.append(path)

    require(
        "Historical Evidence",
        f"Pinned JSON located in {directory.name}",
        True,
        bool(matches)
    )

    return matches[0]


def verify_hr_certification():

    log(
        "[2/13] Verifying successful HR certification"
    )

    summary_path = locate_pinned_file(

        HR_ARCHIVE,

        HR_SUMMARY_SHA256
    )

    verify_evidence_file(
        summary_path,
        HR_SUMMARY_SHA256
    )

    summary = json.loads(
        summary_path.read_text(
            encoding="utf-8-sig"
        )
    )

    expected_fields = {

        "Run_ID": HR_RUN_ID,

        "Script": "44",

        "Script_Version": "1.1",

        "Controls_Assessed": 2677,

        "Controls_Passed": 2677,

        "Controls_Failed": 0,

        "HR_Datasets_Reconciled": 25,

        "Validated_Columns": 220,

        "HR_Analytical_Rows": 523219,

        "HR_Analytical_Cells": 5836328,

        "CSV_Cell_Differences": 0,

        "JSONL_Cell_Differences": 0,

        "CSV_Null_Values": 309353,

        "JSONL_Null_Values": 309353,

        "All_Databases_Unchanged": True,

        "Source_Data_Modifications": 0,

        "Final_HR_Technical_Certification_Completed": True,

        "HR_Final_Technical_Certification_Passed": True,

        "Ready_For_Script_45A": True,

        "Business_KPIs_Certified": 0,

        "Public_Release_Approved": False,

        "Execution_Error": None
    }

    for field, expected in expected_fields.items():

        require(
            "Historical Certification",
            f"Script 44: {field}",
            expected,
            summary.get(field)
        )

    reports = summary.get(
        "Report_SHA256",
        {}
    )

    require(
        "Historical Evidence",
        "Script 44 supporting reports",
        10,
        len(reports)
    )

    for filename, expected in reports.items():

        require(
            "Historical Evidence",
            "Safe evidence filename",
            filename,
            Path(filename).name
        )

        verify_evidence_file(

            HR_ARCHIVE / filename,

            expected
        )

    certificate = locate_pinned_file(

        HR_CERTIFICATION_DIR,

        HR_CERTIFICATE_SHA256
    )

    verify_evidence_file(

        certificate,

        HR_CERTIFICATE_SHA256
    )

    manifest = locate_pinned_file(

        HR_ARCHIVE,

        HR_MANIFEST_SHA256
    )

    verify_evidence_file(

        manifest,

        HR_MANIFEST_SHA256
    )

    require(
        "Historical Certification",
        "HR evidence files verified",
        13,
        len(EVIDENCE)
    )

    log(
        "HR final certificate and supporting evidence: PASS"
    )


# ============================================================
# 7. READ-ONLY DATABASE CONNECTION
# ============================================================

def connect_read_only():

    log(
        "[3/13] Opening production database in read-only mode"
    )

    connection = sqlite3.connect(

        PRODUCTION_DB.resolve().as_uri()
        + "?mode=ro",

        uri=True,

        timeout=60
    )

    try:

        connection.execute(
            "PRAGMA query_only = ON"
        )

        connection.execute(
            "PRAGMA temp_store = MEMORY"
        )

        require(
            "Database Access",
            "SQLite query-only mode",
            1,
            scalar(
                connection,
                "PRAGMA query_only"
            )
        )

        connection.execute("BEGIN")

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchall()

        require(
            "Database Integrity",
            "SQLite integrity check",
            [("ok",)],
            integrity
        )

        foreign_key_violations = sum(

            1

            for _ in connection.execute(
                "PRAGMA foreign_key_check"
            )
        )

        require(
            "Database Integrity",
            "Declared foreign-key violations",
            0,
            foreign_key_violations
        )

        return connection

    except Exception:

        connection.close()

        raise


# ============================================================
# 8. ENTERPRISE INVENTORY
# ============================================================

def assess_enterprise_inventory(connection):

    log(
        "[4/13] Validating enterprise database inventory"
    )

    objects = connection.execute("""

        SELECT name, type

        FROM sqlite_master

        WHERE type IN ('table', 'view')

        AND name NOT LIKE 'sqlite_%'

        ORDER BY type, name

    """).fetchall()

    total_tables = 0
    total_source_rows = 0

    total_views = 0
    total_view_rows = 0
    total_view_cells = 0

    hr_views = 0

    for name, object_type in objects:

        quoted = quote_identifier(name)

        rows = scalar(

            connection,

            f"SELECT COUNT(*) FROM {quoted}"
        )

        metadata = connection.execute(

            f"PRAGMA table_info({quoted})"

        ).fetchall()

        columns = len(metadata)

        INVENTORY.append({

            "Object": name,

            "Object_Type": object_type,

            "Rows": rows,

            "Columns": columns,

            "Cells": rows * columns
        })

        if object_type == "table":

            total_tables += 1
            total_source_rows += rows

            TABLE_COUNTS[name] = rows

            TABLE_METADATA[name] = [

                {

                    "Position": column[0],

                    "Column": column[1],

                    "Declared_Type": column[2],

                    "Not_Null": column[3],

                    "Primary_Key_Position": column[5]
                }

                for column in metadata
            ]

        else:

            total_views += 1
            total_view_rows += rows
            total_view_cells += rows * columns

            if name.lower().startswith("vw_hr_"):

                hr_views += 1

    checks = [

        ("Source and audit tables",
         EXPECTED_TABLES, total_tables),

        ("Source and audit rows",
         EXPECTED_SOURCE_ROWS, total_source_rows),

        ("Enterprise analytical views",
         EXPECTED_VIEWS, total_views),

        ("Enterprise analytical rows",
         EXPECTED_VIEW_ROWS, total_view_rows),

        ("Enterprise analytical cells",
         EXPECTED_VIEW_CELLS, total_view_cells),

        ("Certified HR analytical views",
         EXPECTED_HR_VIEWS, hr_views)
    ]

    for description, expected, actual in checks:

        require(
            "Enterprise Inventory",
            description,
            expected,
            actual
        )

    log(
        f"Enterprise inventory: "
        f"{total_tables} tables; "
        f"{total_views} views"
    )


# ============================================================
# 9. PAYROLL TABLE DISCOVERY
# ============================================================

def discover_payroll_tables():

    log(
        "[5/13] Discovering payroll-related source tables"
    )

    for table, metadata in TABLE_METADATA.items():

        normalized_table = normalize(table)

        columns = [

            normalize(column["Column"])

            for column in metadata
        ]

        payroll_columns = [

            column

            for column in columns

            if contains_any(
                column,
                CORE_PAYROLL_TERMS
            )
        ]

        if contains_any(
            normalized_table,
            CORE_PAYROLL_TERMS
        ):

            classification = "CORE_PAYROLL"

            reason = "Payroll-related table name"

        elif payroll_columns:

            classification = "PAYROLL_SUPPORT"

            reason = "Payroll-related column names"

        elif contains_any(
            normalized_table,
            WORKFORCE_TERMS
        ):

            classification = "WORKFORCE_SUPPORT"

            reason = "Workforce or labor relationship"

        elif contains_any(
            normalized_table,
            FINANCE_TERMS
        ):

            classification = "FINANCE_INTEGRATION"

            reason = "Financial reconciliation candidate"

        elif contains_any(
            normalized_table,
            OPERATIONS_TERMS
        ):

            classification = "OPERATIONS_INTEGRATION"

            reason = "Operational labor cost candidate"

        else:

            continue

        CANDIDATES.append({

            "Table": table,

            "Classification": classification,

            "Discovery_Reason": reason,

            "Rows": TABLE_COUNTS[table],

            "Columns": len(metadata),

            "Payroll_Column_Matches": len(
                payroll_columns
            ),

            "Source_Approved": False,

            "Business_Grain_Approved": False
        })

        log(
            f"{table}: "
            f"{classification}; "
            f"{TABLE_COUNTS[table]:,} rows"
        )

    core_tables = [

        row

        for row in CANDIDATES

        if row["Classification"] == "CORE_PAYROLL"
    ]

    require(
        "Source Discovery",
        "At least one core payroll candidate",
        True,
        bool(core_tables)
    )

    log(
        f"Payroll-related candidates: {len(CANDIDATES)}"
    )


# ============================================================
# 10. COLUMN CLASSIFICATION
# ============================================================

def classify_column(column):

    name = normalize(column)

    if contains_any(
        name,
        SENSITIVE_TERMS
    ):

        return "DIRECT_SENSITIVE"

    if (
        name.endswith("id")
        or name.endswith("key")
        or name.endswith("code")
        or name.endswith("number")
    ):

        return "IDENTIFIER_OR_CODE"

    if (
        "currency" in name
        or "exchangerate" in name
    ):

        return "CURRENCY"

    if (
        "date" in name
        or name.endswith("timestamp")
        or name.endswith("datetime")
        or name in (
            "createdat",
            "updatedat",
            "postedat",
            "paidat"
        )
    ):

        return "TEMPORAL"

    if contains_any(
        name,
        (
            "percent",
            "percentage",
            "multiplier",
            "hours",
            "minutes"
        )
    ):

        return "NUMERIC"

    if contains_any(
        name,
        MONETARY_TERMS
    ):

        return "MONETARY_CANDIDATE"

    if contains_any(
        name,
        NUMERIC_TERMS
    ):

        return "NUMERIC"

    return "GENERAL"


# ============================================================
# 11. COLUMN PROFILING
# ============================================================

def profile_columns(connection):

    log(
        "[6/13] Profiling candidate table columns"
    )

    for candidate in CANDIDATES:

        table = candidate["Table"]

        qt = quote_identifier(table)

        rows = TABLE_COUNTS[table]

        for metadata in TABLE_METADATA[table]:

            column = metadata["Column"]

            qc = quote_identifier(column)

            classification = classify_column(
                column
            )

            nulls, blanks, distinct_values = (
                connection.execute(f"""

                    SELECT

                        COALESCE(
                            SUM(
                                CASE
                                    WHEN {qc} IS NULL
                                    THEN 1 ELSE 0
                                END
                            ), 0
                        ),

                        COALESCE(
                            SUM(
                                CASE
                                    WHEN typeof({qc}) = 'text'
                                    AND TRIM({qc}) = ''
                                    THEN 1 ELSE 0
                                END
                            ), 0
                        ),

                        COUNT(DISTINCT {qc})

                    FROM {qt}

                """).fetchone()
            )

            storage = dict(

                connection.execute(f"""

                    SELECT typeof({qc}), COUNT(*)

                    FROM {qt}

                    GROUP BY typeof({qc})

                """).fetchall()
            )

            require(
                "Column Profiling",
                f"{table}.{column}: storage counts",
                rows,
                sum(storage.values())
            )

            require(
                "Column Profiling",
                f"{table}.{column}: null count",
                nulls,
                storage.get("null", 0)
            )

            COLUMN_PROFILES.append({

                "Table": table,

                "Table_Classification":
                    candidate["Classification"],

                "Column": column,

                "Declared_Type":
                    metadata["Declared_Type"],

                "Column_Classification":
                    classification,

                "Rows": rows,

                "Null_Values": nulls,

                "Blank_Text_Values": blanks,

                "Non_Null_Values": rows - nulls,

                "Distinct_Non_Null_Values":
                    distinct_values,

                "Observed_Storage_Types":
                    json.dumps(storage, sort_keys=True),

                "Null_Percentage":
                    round(nulls / rows * 100, 6)
                    if rows else None,

                "Primary_Key_Position":
                    metadata["Primary_Key_Position"],

                "Restricted_Handling_Required":
                    True,

                "Source_Approved": False
            })

        log(
            f"{table}: "
            f"{len(TABLE_METADATA[table])} columns profiled"
        )


# ============================================================
# 12. CANDIDATE KEY ASSESSMENT
# ============================================================

def assess_candidate_keys(connection):

    log(
        "[7/13] Assessing candidate keys and relationships"
    )

    for candidate in CANDIDATES:

        table = candidate["Table"]

        qt = quote_identifier(table)

        metadata = TABLE_METADATA[table]

        primary_key = sorted(

            [

                column

                for column in metadata

                if column["Primary_Key_Position"] > 0
            ],

            key=lambda x: x["Primary_Key_Position"]
        )

        key_sets = []

        if primary_key:

            key_sets.append((

                tuple(
                    column["Column"]
                    for column in primary_key
                ),

                "DECLARED_PRIMARY_KEY"
            ))

        for column in metadata:

            name = column["Column"]

            normalized_name = normalize(name)

            if normalized_name in (

                normalize(table) + "id",

                normalize(table) + "key",

                "id"
            ):

                if not any(

                    keys == (name,)

                    for keys, _ in key_sets
                ):

                    key_sets.append((

                        (name,),

                        "NAME_BASED_CANDIDATE"
                    ))

        for keys, basis in key_sets:

            expressions = ", ".join(

                quote_identifier(key)

                for key in keys
            )

            missing_condition = " OR ".join(

                f"{quote_identifier(key)} IS NULL "
                f"OR (typeof({quote_identifier(key)}) = 'text' "
                f"AND TRIM({quote_identifier(key)}) = '')"

                for key in keys
            )

            missing = scalar(

                connection,

                f"""

                    SELECT COUNT(*)

                    FROM {qt}

                    WHERE {missing_condition}

                """
            )

            distinct_keys = scalar(

                connection,

                f"""

                    SELECT COUNT(*)

                    FROM (

                        SELECT {expressions}

                        FROM {qt}

                        WHERE NOT ({missing_condition})

                        GROUP BY {expressions}
                    )

                """
            )

            total = TABLE_COUNTS[table]

            duplicate_excess = (
                total - missing - distinct_keys
            )

            require(
                "Key Assessment",
                f"{table}: key accounting",
                True,
                duplicate_excess >= 0
            )

            KEY_PROFILES.append({

                "Table": table,

                "Candidate_Key": "|".join(keys),

                "Basis": basis,

                "Rows": total,

                "Missing_Key_Rows": missing,

                "Distinct_Complete_Keys":
                    distinct_keys,

                "Duplicate_Excess_Rows":
                    duplicate_excess,

                "Technically_Unique_And_Complete":
                    total > 0
                    and missing == 0
                    and duplicate_excess == 0,

                "Business_Grain_Approved": False
            })


# ============================================================
# 13. RELATIONSHIP ASSESSMENT
# ============================================================

def assess_relationships(connection):

    parent_registry = defaultdict(list)

    for key in KEY_PROFILES:

        if (
            key["Technically_Unique_And_Complete"]
            and "|" not in key["Candidate_Key"]
        ):

            parent_registry[

                normalize(key["Candidate_Key"])

            ].append((

                key["Table"],

                key["Candidate_Key"]
            ))

    processed = set()

    for candidate in CANDIDATES:

        child_table = candidate["Table"]

        child_columns = column_names(child_table)

        possible_links = []

        for child_column in child_columns:

            normalized = normalize(child_column)

            if normalized in ("id", "key"):

                continue

            for parent_table, parent_column in (
                parent_registry.get(normalized, [])
            ):

                if parent_table != child_table:

                    possible_links.append((

                        child_column,

                        parent_table,

                        parent_column,

                        "SHARED_IDENTIFIER_NAME"
                    ))

        # Discover declared single-column foreign keys.

        declared = connection.execute(

            "PRAGMA foreign_key_list("
            + quote_identifier(child_table)
            + ")"

        ).fetchall()

        grouped = defaultdict(list)

        for fk in declared:

            grouped[fk[0]].append(fk)

        for fk_rows in grouped.values():

            if len(fk_rows) != 1:

                continue

            fk = fk_rows[0]

            parent_table = fk[2]

            child_column = fk[3]

            parent_column = fk[4]

            if (
                parent_table in TABLE_METADATA
                and parent_column
                and parent_column in column_names(
                    parent_table
                )
            ):

                possible_links.append((

                    child_column,

                    parent_table,

                    parent_column,

                    "DECLARED_FOREIGN_KEY"
                ))

        for (
            child_column,
            parent_table,
            parent_column,
            basis
        ) in possible_links:

            identity = (

                child_table,

                child_column,

                parent_table,

                parent_column
            )

            if identity in processed:

                continue

            processed.add(identity)

            ct = quote_identifier(child_table)

            cc = quote_identifier(child_column)

            pt = quote_identifier(parent_table)

            pc = quote_identifier(parent_column)

            missing = scalar(

                connection,

                f"""

                    SELECT COUNT(*)

                    FROM {ct}

                    WHERE {cc} IS NULL

                    OR (
                        typeof({cc}) = 'text'
                        AND TRIM({cc}) = ''
                    )

                """
            )

            result = connection.execute(f"""

                WITH parent_keys AS (

                    SELECT

                        typeof({pc}) AS storage_type,

                        {pc} COLLATE BINARY AS key_value,

                        COUNT(*) AS parent_count

                    FROM {pt}

                    WHERE {pc} IS NOT NULL

                    GROUP BY

                        typeof({pc}),

                        {pc} COLLATE BINARY
                ),

                child_keys AS (

                    SELECT

                        typeof({cc}) AS storage_type,

                        {cc} COLLATE BINARY AS key_value,

                        COUNT(*) AS child_count

                    FROM {ct}

                    WHERE {cc} IS NOT NULL

                    AND NOT (

                        typeof({cc}) = 'text'

                        AND TRIM({cc}) = ''
                    )

                    GROUP BY

                        typeof({cc}),

                        {cc} COLLATE BINARY
                )

                SELECT

                    COALESCE(
                        SUM(
                            CASE
                                WHEN p.parent_count = 1
                                THEN c.child_count
                                ELSE 0
                            END
                        ), 0
                    ),

                    COALESCE(
                        SUM(
                            CASE
                                WHEN p.parent_count IS NULL
                                THEN c.child_count
                                ELSE 0
                            END
                        ), 0
                    ),

                    COALESCE(
                        SUM(
                            CASE
                                WHEN p.parent_count > 1
                                THEN c.child_count
                                ELSE 0
                            END
                        ), 0
                    )

                FROM child_keys c

                LEFT JOIN parent_keys p

                    ON c.storage_type = p.storage_type

                    AND c.key_value COLLATE BINARY
                        = p.key_value COLLATE BINARY

            """).fetchone()

            matched, unmatched, ambiguous = result

            total = TABLE_COUNTS[child_table]

            require(
                "Relationship Assessment",
                f"{child_table}.{child_column} "
                f"to {parent_table}.{parent_column}: "
                "row accounting",
                total,
                missing + matched + unmatched + ambiguous
            )

            eligible = total - missing

            RELATIONSHIPS.append({

                "Child_Table": child_table,

                "Child_Column": child_column,

                "Parent_Table": parent_table,

                "Parent_Column": parent_column,

                "Discovery_Basis": basis,

                "Child_Rows": total,

                "Missing_References": missing,

                "Eligible_References": eligible,

                "Exact_Unique_Matches": matched,

                "Exact_Unmatched_References": unmatched,

                "Ambiguous_References": ambiguous,

                "Exact_Match_Percentage":
                    round(
                        matched / eligible * 100,
                        6
                    )
                    if eligible else None,

                "Full_Exact_Coverage":
                    eligible > 0
                    and unmatched == 0
                    and ambiguous == 0,

                "Relationship_Approved": False,

                "Foreign_Key_Created": False
            })

    log(
        f"Candidate keys: {len(KEY_PROFILES)}"
    )

    log(
        f"Candidate relationships: {len(RELATIONSHIPS)}"
    )


# ============================================================
# 14. NUMERICAL AND MONETARY PROFILING
# ============================================================

def parse_decimal(value):

    if value is None:

        return None

    if isinstance(value, bytes):

        raise ValueError(
            "Binary value is not numeric"
        )

    number = Decimal(
        str(value).strip()
    )

    if not number.is_finite():

        raise ValueError(
            "Non-finite numeric value"
        )

    return number


def profile_numeric_fields(connection):

    log(
        "[8/13] Assessing numerical and monetary fields"
    )

    for profile in COLUMN_PROFILES:

        classification = profile[
            "Column_Classification"
        ]

        if classification not in (

            "NUMERIC",

            "MONETARY_CANDIDATE"
        ):

            continue

        table = profile["Table"]

        column = profile["Column"]

        qt = quote_identifier(table)

        qc = quote_identifier(column)

        nulls = 0
        blanks = 0
        invalid = 0
        valid = 0

        negative = 0
        zero = 0
        positive = 0

        integer_values = 0

        decimal_scales = Counter()

        minimum = None
        maximum = None

        for (value,) in connection.execute(

            f"SELECT {qc} FROM {qt}"
        ):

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

                number = parse_decimal(value)

            except (

                InvalidOperation,

                ValueError,

                TypeError
            ):

                invalid += 1

                continue

            valid += 1

            if number < 0:

                negative += 1

            elif number == 0:

                zero += 1

            else:

                positive += 1

            if number == number.to_integral_value():

                integer_values += 1

            scale = max(

                0,

                -number.as_tuple().exponent
            )

            decimal_scales[scale] += 1

            if minimum is None or number < minimum:

                minimum = number

            if maximum is None or number > maximum:

                maximum = number

        rows = TABLE_COUNTS[table]

        require(
            "Numerical Profiling",
            f"{table}.{column}: value accounting",
            rows,
            nulls + blanks + invalid + valid
        )

        require(
            "Numerical Profiling",
            f"{table}.{column}: sign accounting",
            valid,
            negative + zero + positive
        )

        require(
            "Numerical Profiling",
            f"{table}.{column}: scale accounting",
            valid,
            sum(decimal_scales.values())
        )

        record = {

            "Table": table,

            "Column": column,

            "Classification": classification,

            "Rows": rows,

            "Null_Values": nulls,

            "Blank_Values": blanks,

            "Valid_Numeric_Values": valid,

            "Invalid_Numeric_Values": invalid,

            "Negative_Values": negative,

            "Zero_Values": zero,

            "Positive_Values": positive,

            "Integer_Valued_Numbers": integer_values,

            "Noninteger_Values":
                valid - integer_values,

            "Observed_Decimal_Scales":
                json.dumps(
                    dict(decimal_scales),
                    sort_keys=True
                ),

            "Maximum_Observed_Decimal_Scale":
                max(decimal_scales)
                if decimal_scales else None,

            "Minimum":
                str(minimum)
                if (
                    minimum is not None
                    and classification == "NUMERIC"
                )
                else None,

            "Maximum":
                str(maximum)
                if (
                    maximum is not None
                    and classification == "NUMERIC"
                )
                else None,

            "Monetary_Unit_Confirmed": False,

            "Currency_Confirmed": False,

            "Monetary_Precision_Certified": False
        }

        if classification == "MONETARY_CANDIDATE":

            MONETARY_PROFILES.append(record)

        else:

            NUMERIC_PROFILES.append(record)

    log(
        f"Monetary candidate fields: "
        f"{len(MONETARY_PROFILES)}"
    )

    log(
        f"Other numerical fields: "
        f"{len(NUMERIC_PROFILES)}"
    )


# ============================================================
# 15. TEMPORAL ASSESSMENT
# ============================================================

def parse_temporal(value):

    if not isinstance(value, str):

        return None, "NON_TEXT"

    text = value.strip()

    if not text:

        return None, "BLANK"

    try:

        parsed = date.fromisoformat(text)

        return parsed, "ISO_DATE"

    except ValueError:

        pass

    try:

        parsed = datetime.fromisoformat(

            text.replace("Z", "+00:00")
        )

        return parsed.date(), "ISO_DATETIME"

    except ValueError:

        pass

    candidates = set()

    for fmt in (

        "%m/%d/%Y",

        "%d/%m/%Y",

        "%Y/%m/%d",

        "%m-%d-%Y",

        "%d-%m-%Y"
    ):

        try:

            candidates.add(

                datetime.strptime(
                    text,
                    fmt
                ).date()
            )

        except ValueError:

            pass

    if len(candidates) == 1:

        return (
            next(iter(candidates)),
            "ALTERNATIVE_UNAMBIGUOUS"
        )

    if len(candidates) > 1:

        return None, "AMBIGUOUS"

    return None, "UNPARSEABLE"


def assess_temporal_fields(connection):

    log(
        "[9/13] Assessing payroll dates and currency evidence"
    )

    for profile in COLUMN_PROFILES:

        if profile["Column_Classification"] != "TEMPORAL":

            continue

        table = profile["Table"]

        column = profile["Column"]

        qt = quote_identifier(table)

        qc = quote_identifier(column)

        counts = Counter()

        earliest = None
        latest = None

        for (value,) in connection.execute(

            f"SELECT {qc} FROM {qt}"
        ):

            if value is None:

                counts["NULL"] += 1

                continue

            parsed, status = parse_temporal(value)

            counts[status] += 1

            if parsed is not None:

                if earliest is None or parsed < earliest:

                    earliest = parsed

                if latest is None or parsed > latest:

                    latest = parsed

        require(
            "Temporal Assessment",
            f"{table}.{column}: value accounting",
            TABLE_COUNTS[table],
            sum(counts.values())
        )

        TEMPORAL_PROFILES.append({

            "Table": table,

            "Column": column,

            "Rows": TABLE_COUNTS[table],

            "Null_Values": counts["NULL"],

            "Blank_Values": counts["BLANK"],

            "ISO_Date_Values": counts["ISO_DATE"],

            "ISO_Datetime_Values":
                counts["ISO_DATETIME"],

            "Alternative_Unambiguous_Values":
                counts["ALTERNATIVE_UNAMBIGUOUS"],

            "Ambiguous_Values": counts["AMBIGUOUS"],

            "Unparseable_Values":
                counts["UNPARSEABLE"],

            "Non_Text_Values": counts["NON_TEXT"],

            "Earliest_Parsed_Date":
                earliest.isoformat()
                if earliest else None,

            "Latest_Parsed_Date":
                latest.isoformat()
                if latest else None,

            "Date_Semantics_Approved": False
        })


# ============================================================
# 16. CURRENCY EVIDENCE
# ============================================================

def assess_currency_fields(connection):

    for profile in COLUMN_PROFILES:

        table = profile["Table"]

        column = profile["Column"]

        name = normalize(column)

        if (
            "currency" not in name
            and "exchangerate" not in name
            and name != "fxrate"
        ):

            continue

        qt = quote_identifier(table)

        qc = quote_identifier(column)

        values = connection.execute(f"""

            SELECT {qc}, COUNT(*)

            FROM {qt}

            GROUP BY {qc}

        """)

        code_like_values = 0

        other_values = 0

        missing_values = 0

        for value, count in values:

            if value is None:

                missing_values += count

            elif (
                isinstance(value, str)
                and not value.strip()
            ):

                missing_values += count

            elif (

                isinstance(value, str)

                and re.fullmatch(
                    r"[A-Z]{3}",
                    value.strip()
                )
            ):

                code_like_values += count

            else:

                other_values += count

        require(
            "Currency Assessment",
            f"{table}.{column}: value accounting",
            TABLE_COUNTS[table],
            code_like_values
            + other_values
            + missing_values
        )

        CURRENCY_PROFILES.append({

            "Table": table,

            "Column": column,

            "Rows": TABLE_COUNTS[table],

            "Missing_Values": missing_values,

            "Three_Letter_Code_Like_Values":
                code_like_values,

            "Other_Nonmissing_Values":
                other_values,

            "Distinct_Non_Null_Values":
                profile["Distinct_Non_Null_Values"],

            "Currency_Code_Validity_Confirmed": False,

            "Currency_Confirmed": False,

            "Monetary_Unit_Confirmed": False
        })


# ============================================================
# 17. PAYROLL STRUCTURAL DIAGNOSTICS
# ============================================================

def assess_payroll_diagnostics(connection):

    log(
        "[10/13] Assessing payroll reconciliation opportunities"
    )

    for candidate in CANDIDATES:

        table = candidate["Table"]

        qt = quote_identifier(table)

        columns = column_names(table)

        lookup = {

            normalize(column): column

            for column in columns
        }

        # Assess potential employee/payroll-period grain.
        # Multiple records may be legitimate.

        employee_column = lookup.get("employeeid")

        period_column = lookup.get("payrollperiodid")

        if employee_column and period_column:

            ec = quote_identifier(employee_column)

            pc = quote_identifier(period_column)

            missing = scalar(

                connection,

                f"""

                    SELECT COUNT(*)

                    FROM {qt}

                    WHERE {ec} IS NULL

                    OR {pc} IS NULL

                    OR TRIM(CAST({ec} AS TEXT)) = ''

                    OR TRIM(CAST({pc} AS TEXT)) = ''

                """
            )

            groups, multiple_groups, excess = (
                connection.execute(f"""

                    SELECT

                        COUNT(*),

                        COALESCE(
                            SUM(
                                CASE
                                    WHEN n > 1
                                    THEN 1 ELSE 0
                                END
                            ), 0
                        ),

                        COALESCE(
                            SUM(n - 1), 0
                        )

                    FROM (

                        SELECT

                            {ec},

                            {pc},

                            COUNT(*) AS n

                        FROM {qt}

                        WHERE {ec} IS NOT NULL

                        AND {pc} IS NOT NULL

                        AND TRIM(CAST({ec} AS TEXT)) <> ''

                        AND TRIM(CAST({pc} AS TEXT)) <> ''

                        GROUP BY {ec}, {pc}
                    )

                """).fetchone()
            )

            require(
                "Payroll Diagnostics",
                f"{table}: employee-period accounting",
                TABLE_COUNTS[table],
                missing + groups + excess
            )

            PAYROLL_DIAGNOSTICS.append({

                "Table": table,

                "Diagnostic":
                    "EMPLOYEE_PERIOD_MULTIPLICITY",

                "Rows": TABLE_COUNTS[table],

                "Missing_Reference_Rows": missing,

                "Distinct_Employee_Period_Groups":
                    groups,

                "Groups_With_Multiple_Rows":
                    multiple_groups,

                "Excess_Rows_At_Candidate_Grain":
                    excess,

                "Interpretation":
                    "Multiplicity is diagnostic, "
                    "not evidence of duplicate payroll.",

                "Business_Grain_Approved": False
            })

        # Assess candidate start/end date pairs.

        temporal_pairs = [

            ("startdate", "enddate"),

            ("periodstartdate", "periodenddate"),

            ("payrollstartdate", "payrollenddate"),

            ("effectivestartdate", "effectiveenddate"),

            ("periodstart", "periodend")
        ]

        for start_name, end_name in temporal_pairs:

            if (
                start_name not in lookup
                or end_name not in lookup
            ):

                continue

            sc = quote_identifier(
                lookup[start_name]
            )

            ec = quote_identifier(
                lookup[end_name]
            )

            valid = 0
            missing = 0
            invalid = 0
            reversed_intervals = 0

            for start, end in connection.execute(

                f"SELECT {sc}, {ec} FROM {qt}"
            ):

                if (
                    start is None
                    or end is None
                    or str(start).strip() == ""
                    or str(end).strip() == ""
                ):

                    missing += 1

                    continue

                start_date, _ = parse_temporal(start)

                end_date, _ = parse_temporal(end)

                if (
                    start_date is None
                    or end_date is None
                ):

                    invalid += 1

                    continue

                valid += 1

                if end_date < start_date:

                    reversed_intervals += 1

            require(
                "Payroll Diagnostics",
                f"{table}: temporal interval accounting",
                TABLE_COUNTS[table],
                valid + missing + invalid
            )

            PAYROLL_DIAGNOSTICS.append({

                "Table": table,

                "Diagnostic": "TEMPORAL_INTERVAL",

                "Start_Column": lookup[start_name],

                "End_Column": lookup[end_name],

                "Rows": TABLE_COUNTS[table],

                "Valid_Intervals": valid,

                "Missing_Boundaries": missing,

                "Invalid_Boundaries": invalid,

                "Reversed_Intervals":
                    reversed_intervals,

                "Interpretation":
                    "Open-ended intervals may be legitimate.",

                "Business_Grain_Approved": False
            })

        # Discover gross-to-net formula candidates.
        # Do not assume deduction or tax semantics.

        gross = [

            column

            for column in columns

            if normalize(column) in (

                "grosspay",

                "grossamount",

                "grossearnings",

                "grosswages"
            )
        ]

        net = [

            column

            for column in columns

            if normalize(column) in (

                "netpay",

                "netamount",

                "netearnings",

                "netwages"
            )
        ]

        deductions = [

            column

            for column in columns

            if normalize(column) in (

                "totaldeductions",

                "deductionamount",

                "totaldeductionamount",

                "totaltax",

                "taxamount",

                "withholdingamount"
            )
        ]

        if gross and net:

            PAYROLL_DIAGNOSTICS.append({

                "Table": table,

                "Diagnostic":
                    "GROSS_TO_NET_FORMULA_CANDIDATE",

                "Gross_Columns": "|".join(gross),

                "Net_Columns": "|".join(net),

                "Deduction_And_Tax_Columns":
                    "|".join(deductions),

                "Formula_Executed": False,

                "Interpretation":
                    "Deduction, tax, reimbursement "
                    "and sign conventions require "
                    "supplementary assessment.",

                "Business_Grain_Approved": False
            })


# ============================================================
# 18. ANALYTICAL OPPORTUNITY REGISTER
# ============================================================

def build_opportunity_register():

    definitions = [

        (
            "PAY_OPP_001",
            "Recorded payroll expenditure",
            "payroll|grosspay|grossearnings",
            "Validate payroll grain and monetary units."
        ),

        (
            "PAY_OPP_002",
            "Recorded net payroll",
            "netpay|netamount|netearnings",
            "Validate gross-to-net composition."
        ),

        (
            "PAY_OPP_003",
            "Base compensation",
            "salary|basepay|wage|payrate",
            "Validate compensation basis and effective dates."
        ),

        (
            "PAY_OPP_004",
            "Overtime compensation",
            "overtime",
            "Distinguish overtime hours from overtime pay."
        ),

        (
            "PAY_OPP_005",
            "Employee deductions",
            "deduction",
            "Validate deduction classifications and signs."
        ),

        (
            "PAY_OPP_006",
            "Payroll withholding",
            "withholding|tax",
            "Separate employee and employer obligations."
        ),

        (
            "PAY_OPP_007",
            "Employer contributions",
            "contribution|employertax",
            "Confirm employer contribution scope."
        ),

        (
            "PAY_OPP_008",
            "Benefits expenditure",
            "benefit",
            "Validate employee and employer benefit portions."
        ),

        (
            "PAY_OPP_009",
            "Payroll period trends",
            "payrollperiod|paydate",
            "Confirm period boundaries and completeness."
        ),

        (
            "PAY_OPP_010",
            "Payroll cost by cost center",
            "costcenter",
            "Confirm historical allocation and join grain."
        ),

        (
            "PAY_OPP_011",
            "Manufacturing labor cost",
            "labortime|workorder|laborcost",
            "Prevent overlap with payroll and time-clock hours."
        ),

        (
            "PAY_OPP_012",
            "Service labor cost",
            "servicetime|serviceengagement",
            "Confirm service allocation and cost basis."
        ),

        (
            "PAY_OPP_013",
            "Payroll-to-finance reconciliation",
            "generalledger|journal|account",
            "Validate posting references and account mappings."
        ),

        (
            "PAY_OPP_014",
            "Payroll-to-attendance reconciliation",
            "timeclock|attendance",
            "Validate employee-period alignment."
        ),

        (
            "PAY_OPP_015",
            "Commission and incentive compensation",
            "commission|bonus",
            "Distinguish accruals from actual payments."
        ),

        (
            "PAY_OPP_016",
            "Reimbursement assessment",
            "reimbursement",
            "Separate expense reimbursement from earnings."
        ),

        (
            "PAY_OPP_017",
            "Payroll processing exceptions",
            "payroll|exception",
            "Validate status and processing semantics."
        ),

        (
            "PAY_OPP_018",
            "Compensation cost efficiency",
            "salary|laborcost|payroll",
            "Requires approved output and cost denominators."
        ),

        (
            "PAY_OPP_019",
            "Payroll data quality",
            "payroll|employee",
            "Use verified missingness and relationship diagnostics."
        ),

        (
            "PAY_OPP_020",
            "Total employer labor cost",
            "grosspay|benefit|contribution|employertax",
            "Avoid double counting employer cost components."
        )
    ]

    for code, title, terms, requirement in definitions:

        keywords = terms.split("|")

        matching_tables = set()

        matching_fields = 0

        for profile in COLUMN_PROFILES:

            field = normalize(

                profile["Table"]
                + profile["Column"]
            )

            if contains_any(field, keywords):

                matching_tables.add(
                    profile["Table"]
                )

                matching_fields += 1

        OPPORTUNITIES.append({

            "Opportunity_ID": code,

            "Analytical_Opportunity": title,

            "Candidate_Tables":
                "|".join(sorted(matching_tables)),

            "Candidate_Table_Count":
                len(matching_tables),

            "Candidate_Field_Count":
                matching_fields,

            "Evidence_Status":
                "NAME_BASED_CANDIDATE"
                if matching_tables
                else "NOT_IDENTIFIED",

            "Validation_Requirement": requirement,

            "KPI_Feasibility_Confirmed": False,

            "KPI_Certified": False
        })


# ============================================================
# 19. GOVERNANCE REGISTER
# ============================================================

def build_governance_register():

    rules = [

        ("Database",
         "Production access must remain read-only."),

        ("Database",
         "Preserve all seven database fingerprints."),

        ("Evidence",
         "Preserve the successful HR certification chain."),

        ("Source",
         "No original source records may be modified."),

        ("Source",
         "Name-based discovery does not approve a source."),

        ("Privacy",
         "Do not export employee-level compensation records."),

        ("Privacy",
         "Do not export direct personal identifiers."),

        ("Privacy",
         "Payroll assessment reports remain internal."),

        ("Privacy",
         "Operating system permissions are not verified."),

        ("Privacy",
         "Restricted records must not be uploaded to GitHub."),

        ("Privacy",
         "Employee identifiers are not anonymous identifiers."),

        ("Monetary",
         "Do not assume currency from geographical context."),

        ("Monetary",
         "Do not assume integer amounts represent minor units."),

        ("Monetary",
         "Decimal profiling does not certify original precision."),

        ("Monetary",
         "Do not round monetary values during assessment."),

        ("Monetary",
         "Do not aggregate across unconfirmed currencies."),

        ("Monetary",
         "Confirm negative-value and reversal conventions."),

        ("Payroll",
         "Do not assume one record per employee per period."),

        ("Payroll",
         "Distinguish payroll accruals from actual payments."),

        ("Payroll",
         "Distinguish gross pay from total employer cost."),

        ("Payroll",
         "Confirm gross-to-net calculation components."),

        ("Payroll",
         "Separate employee and employer tax obligations."),

        ("Payroll",
         "Distinguish benefits from payroll deductions."),

        ("Payroll",
         "Distinguish compensation rates from actual earnings."),

        ("Payroll",
         "Validate payroll period boundaries and completeness."),

        ("Payroll",
         "Confirm compensation effective-date semantics."),

        ("Integration",
         "Do not approve relationships from match coverage alone."),

        ("Integration",
         "Prevent many-to-many join multiplication."),

        ("Integration",
         "Do not create foreign keys during assessment."),

        ("Integration",
         "Validate payroll-to-ledger posting grain."),

        ("Integration",
         "Do not combine overlapping labor-hour measures."),

        ("Integration",
         "Confirm historical cost center assignments."),

        ("Business",
         "No compensation policy approval is granted."),

        ("Business",
         "No statutory payroll compliance certification is granted."),

        ("Business",
         "No business KPI certification is granted."),

        ("Business",
         "No public release approval is granted.")
    ]

    for index, (area, rule) in enumerate(
        rules,
        start=1
    ):

        GOVERNANCE.append({

            "Rule_ID": f"PAY_GOV_{index:03d}",

            "Area": area,

            "Rule": rule,

            "Business_Approval_Completed": False,

            "Public_Release_Approved": False
        })


# ============================================================
# 20. CONSOLIDATED ASSESSMENT
# ============================================================

def consolidate_assessment():

    log(
        "[11/13] Consolidating payroll source assessment"
    )

    require(
        "Assessment Coverage",
        "Candidate table column coverage",
        sum(
            candidate["Columns"]
            for candidate in CANDIDATES
        ),
        len(COLUMN_PROFILES)
    )

    require(
        "Assessment Coverage",
        "Monetary candidate coverage",
        sum(
            profile["Column_Classification"]
            == "MONETARY_CANDIDATE"
            for profile in COLUMN_PROFILES
        ),
        len(MONETARY_PROFILES)
    )

    require(
        "Assessment Coverage",
        "Numerical field coverage",
        sum(
            profile["Column_Classification"]
            == "NUMERIC"
            for profile in COLUMN_PROFILES
        ),
        len(NUMERIC_PROFILES)
    )

    require(
        "Assessment Coverage",
        "Temporal field coverage",
        sum(
            profile["Column_Classification"]
            == "TEMPORAL"
            for profile in COLUMN_PROFILES
        ),
        len(TEMPORAL_PROFILES)
    )

    require(
        "Assessment Coverage",
        "Candidate analytical opportunities",
        20,
        len(OPPORTUNITIES)
    )

    require(
        "Governance",
        "Governance rules documented",
        36,
        len(GOVERNANCE)
    )

    require(
        "Governance",
        "Approved candidate sources",
        0,
        sum(
            row["Source_Approved"]
            for row in CANDIDATES
        )
    )

    require(
        "Governance",
        "Approved candidate relationships",
        0,
        sum(
            row["Relationship_Approved"]
            for row in RELATIONSHIPS
        )
    )

    require(
        "Governance",
        "Certified business KPIs",
        0,
        sum(
            row["KPI_Certified"]
            for row in OPPORTUNITIES
        )
    )


# ============================================================
# 21. FINAL EVIDENCE PRESERVATION
# ============================================================

def verify_historical_preservation():

    for path, expected in PROTECTED_EVIDENCE.items():

        try:

            actual = (

                sha256_file(path)

                if path.is_file()

                else None
            )

        except OSError:

            actual = None

        control(
            "Historical Preservation",
            f"{path.name}: unchanged",
            expected,
            actual
        )


# ============================================================
# 22. REPORT GENERATION
# ============================================================

def generate_reports():

    log(
        "[13/13] Generating payroll assessment reports"
    )

    report_registry = {

        "874_payroll_historical_evidence.csv":
            EVIDENCE,

        "875_payroll_enterprise_inventory.csv":
            INVENTORY,

        "876_payroll_candidate_tables.csv":
            CANDIDATES,

        "877_payroll_column_profiles.csv":
            COLUMN_PROFILES,

        "878_payroll_candidate_keys.csv":
            KEY_PROFILES,

        "879_payroll_relationship_candidates.csv":
            RELATIONSHIPS,

        "880_payroll_monetary_profiles.csv":
            MONETARY_PROFILES,

        "881_payroll_numeric_profiles.csv":
            NUMERIC_PROFILES,

        "882_payroll_temporal_profiles.csv":
            TEMPORAL_PROFILES,

        "883_payroll_currency_evidence.csv":
            CURRENCY_PROFILES,

        "884_payroll_structural_diagnostics.csv":
            PAYROLL_DIAGNOSTICS,

        "885_payroll_analytical_opportunities.csv":
            OPPORTUNITIES,

        "886_payroll_governance.csv":
            GOVERNANCE,

        "887_payroll_database_preservation.csv":
            PRESERVATION,

        "888_payroll_validation_controls.csv":
            CONTROLS,

        "889_payroll_execution_events.csv":
            EVENTS
    }

    hashes = {}

    for filename, records in report_registry.items():

        path = write_csv(
            filename,
            records
        )

        hashes[filename] = sha256_file(path)

    return hashes


# ============================================================
# 23. FINAL SUMMARY
# ============================================================

def build_summary(report_hashes):

    passed = sum(

        row["Status"] == "PASS"

        for row in CONTROLS
    )

    failed = sum(

        row["Status"] == "FAIL"

        for row in CONTROLS
    )

    databases_unchanged = (

        len(PRESERVATION) == len(DATABASES)

        and all(

            row["Unchanged"]

            for row in PRESERVATION
        )
    )

    classifications = Counter(

        row["Classification"]

        for row in CANDIDATES
    )

    historical_preservation_controls = [

        row

        for row in CONTROLS

        if row["Category"] == "Historical Preservation"
    ]

    evidence_preserved = (

        len(EVIDENCE) == 13

        and len(
            historical_preservation_controls
        ) == 13

        and all(

            row["Status"] == "PASS"

            for row in historical_preservation_controls
        )
    )

    assessment_passed = (

        EXECUTION_ERROR is None

        and failed == 0

        and databases_unchanged

        and evidence_preserved

        and bool(CANDIDATES)

        and classifications["CORE_PAYROLL"] > 0

        and bool(COLUMN_PROFILES)

        and len(report_hashes) == 16
    )

    return {

        "Run_ID": RUN_ID,

        "Script": SCRIPT,

        "Script_Version": SCRIPT_VERSION,

        "Previous_HR_Certification_Run_ID":
            HR_RUN_ID,

        "Previous_HR_Summary_SHA256":
            HR_SUMMARY_SHA256,

        "Previous_HR_Certificate_SHA256":
            HR_CERTIFICATE_SHA256,

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Historical_Evidence_Preserved":
            evidence_preserved,

        "Source_And_Audit_Tables":
            sum(
                row["Object_Type"] == "table"
                for row in INVENTORY
            ),

        "Source_And_Audit_Rows":
            sum(
                row["Rows"]
                for row in INVENTORY
                if row["Object_Type"] == "table"
            ),

        "Enterprise_Analytical_Views":
            sum(
                row["Object_Type"] == "view"
                for row in INVENTORY
            ),

        "Enterprise_Analytical_Rows":
            sum(
                row["Rows"]
                for row in INVENTORY
                if row["Object_Type"] == "view"
            ),

        "Enterprise_Analytical_Cells":
            sum(
                row["Cells"]
                for row in INVENTORY
                if row["Object_Type"] == "view"
            ),

        "Payroll_Candidate_Tables":
            len(CANDIDATES),

        "Candidate_Table_Classifications":
            dict(classifications),

        "Core_Payroll_Tables":
            classifications["CORE_PAYROLL"],

        "Payroll_Candidate_Rows":
            sum(
                row["Rows"]
                for row in CANDIDATES
            ),

        "Candidate_Columns_Profiled":
            len(COLUMN_PROFILES),

        "Direct_Sensitive_Columns_Identified":
            sum(
                row["Column_Classification"]
                == "DIRECT_SENSITIVE"
                for row in COLUMN_PROFILES
            ),

        "Candidate_Keys_Assessed":
            len(KEY_PROFILES),

        "Technically_Unique_Complete_Keys":
            sum(
                row["Technically_Unique_And_Complete"]
                for row in KEY_PROFILES
            ),

        "Candidate_Relationships_Assessed":
            len(RELATIONSHIPS),

        "Relationships_With_Full_Exact_Coverage":
            sum(
                row["Full_Exact_Coverage"]
                for row in RELATIONSHIPS
            ),

        "Relationships_With_Unmatched_References":
            sum(
                row["Exact_Unmatched_References"] > 0
                for row in RELATIONSHIPS
            ),

        "Relationships_With_Ambiguous_References":
            sum(
                row["Ambiguous_References"] > 0
                for row in RELATIONSHIPS
            ),

        "Monetary_Candidate_Fields":
            len(MONETARY_PROFILES),

        "Monetary_Value_Positions_Assessed":
            sum(
                row["Rows"]
                for row in MONETARY_PROFILES
            ),

        "Invalid_Monetary_Candidate_Values":
            sum(
                row["Invalid_Numeric_Values"]
                for row in MONETARY_PROFILES
            ),

        "Other_Numerical_Fields_Assessed":
            len(NUMERIC_PROFILES),

        "Invalid_Other_Numerical_Values":
            sum(
                row["Invalid_Numeric_Values"]
                for row in NUMERIC_PROFILES
            ),

        "Temporal_Fields_Assessed":
            len(TEMPORAL_PROFILES),

        "Ambiguous_Temporal_Values":
            sum(
                row["Ambiguous_Values"]
                for row in TEMPORAL_PROFILES
            ),

        "Unparseable_Temporal_Values":
            sum(
                row["Unparseable_Values"]
                for row in TEMPORAL_PROFILES
            ),

        "Currency_Evidence_Fields":
            len(CURRENCY_PROFILES),

        "Payroll_Structural_Diagnostics":
            len(PAYROLL_DIAGNOSTICS),

        "Analytical_Opportunities":
            len(OPPORTUNITIES),

        "Governance_Rules":
            len(GOVERNANCE),

        "Controls_Assessed":
            len(CONTROLS),

        "Controls_Passed": passed,

        "Controls_Failed": failed,

        "Database_SHA256_Before":
            DB_HASHES_BEFORE,

        "Database_SHA256_After":
            DB_HASHES_AFTER,

        "All_Databases_Unchanged":
            databases_unchanged,

        "Source_Data_Modifications": 0,

        "SQL_Views_Created": 0,

        "SQL_Definitions_Modified": False,

        "New_Foreign_Keys_Created": 0,

        "Employee_Level_Personal_Records_Exported": 0,

        "Employee_Level_Compensation_Records_Exported": 0,

        "Approved_Payroll_Sources": 0,

        "Approved_Payroll_Relationships": 0,

        "Business_KPIs_Certified": 0,

        "Currency_Confirmed": False,

        "Monetary_Unit_Confirmed": False,

        "Full_Monetary_Precision_Certified": False,

        "Gross_To_Net_Reconciliation_Certified": False,

        "Payroll_To_Finance_Reconciliation_Certified": False,

        "Historical_Compensation_Completeness_Confirmed": False,

        "Payroll_Period_Completeness_Confirmed": False,

        "Employer_Labor_Cost_Certified": False,

        "Compensation_Approved": False,

        "Statutory_Payroll_Compliance_Certified": False,

        "Operating_System_Access_Permissions_Verified": False,

        "Business_Approval_Completed": False,

        "Public_Release_Approved": False,

        "Production_Database_Promoted": False,

        "Final_Payroll_SQL_Design_Approved": False,

        "Payroll_Source_Assessment_Passed":
            assessment_passed,

        "Ready_For_Script_45A2":
            assessment_passed,

        "Ready_For_Unconditional_SQL_Development":
            False,

        "Execution_Error":
            EXECUTION_ERROR,

        "Execution_Time_Seconds":
            round(
                time.perf_counter() - START_TIME,
                2
            ),

        "Run_Archive":
            str(RUN_ARCHIVE),

        "Report_SHA256":
            report_hashes
    }


# ============================================================
# 24. MAIN EXECUTION
# ============================================================

def main():

    global CONNECTION
    global EXECUTION_ERROR

    RUN_ARCHIVE.mkdir(

        parents=True,

        exist_ok=False
    )

    print("=" * 75)

    print(
        "PAYROLL AND COMPENSATION SOURCE ASSESSMENT"
    )

    print("=" * 75)

    print("Run ID:", RUN_ID)

    print("Script version:", SCRIPT_VERSION)

    print(
        "Previous HR certification run:",
        HR_RUN_ID
    )

    print("Database access: READ ONLY")

    print("Employee compensation export: PROHIBITED")

    print("Business KPI approval: NOT GRANTED")

    print("Public release approval: NOT GRANTED")

    print("=" * 75)

    try:

        verify_databases_before()

        verify_hr_certification()

        CONNECTION = connect_read_only()

        assess_enterprise_inventory(
            CONNECTION
        )

        discover_payroll_tables()

        profile_columns(
            CONNECTION
        )

        assess_candidate_keys(
            CONNECTION
        )

        assess_relationships(
            CONNECTION
        )

        profile_numeric_fields(
            CONNECTION
        )

        assess_temporal_fields(
            CONNECTION
        )

        assess_currency_fields(
            CONNECTION
        )

        assess_payroll_diagnostics(
            CONNECTION
        )

        build_opportunity_register()

        build_governance_register()

        consolidate_assessment()

    except Exception as error:

        EXECUTION_ERROR = (

            f"{type(error).__name__}: {error}"
        )

        log(
            f"EXECUTION ERROR: {EXECUTION_ERROR}"
        )

        control(
            "Execution",
            "Assessment completed without exception",
            True,
            False
        )

    finally:

        if CONNECTION is not None:

            try:

                CONNECTION.rollback()

            finally:

                CONNECTION.close()

                CONNECTION = None

        verify_historical_preservation()

        verify_databases_after()

    report_hashes = generate_reports()

    summary = build_summary(
        report_hashes
    )

    summary_path = write_json(

        "890_payroll_source_assessment_summary.json",

        summary
    )

    summary_hash = sha256_file(
        summary_path
    )

    print()

    print("=" * 75)

    print(
        "PAYROLL SOURCE ASSESSMENT COMPLETION"
    )

    print("=" * 75)

    for key, value in summary.items():

        if key in (

            "Database_SHA256_Before",

            "Database_SHA256_After",

            "Report_SHA256"
        ):

            continue

        print(

            key.replace("_", " ") + ":",

            value
        )

    print(
        "Summary SHA256:",
        summary_hash
    )

    print("=" * 75)

    print()

    print("FINAL SUMMARY JSON")

    print(

        json.dumps(

            summary,

            indent=2,

            ensure_ascii=False,

            default=str
        )
    )

    print("=" * 75)

    if summary["Payroll_Source_Assessment_Passed"]:

        print(
            "PAYROLL SOURCE ASSESSMENT PASSED."
        )

        print(
            "READY FOR SCRIPT 45A2."
        )

        print(
            "PAYROLL SQL DEVELOPMENT NOT YET APPROVED."
        )

    else:

        print(
            "PAYROLL SOURCE ASSESSMENT DID NOT PASS."
        )

        print(
            "REVIEW VALIDATION CONTROLS "
            "BEFORE PROCEEDING."
        )

        raise SystemExit(1)


if __name__ == "__main__":

    main()
