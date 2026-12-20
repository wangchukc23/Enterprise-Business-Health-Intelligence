"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
================================================================
Stage 4.7.3.3.2A
Protected Sales Development Database Setup

Script:
    19A_sales_development_setup.py

Version:
    1.0

Dependencies:
    Python standard library

Production database access:
    READ ONLY

Purpose:
    1. Verify Script 18 certification.
    2. Protect the certified production database.
    3. Create a dedicated sales development database.
    4. Preserve existing financial analytical views.
    5. Validate enterprise database structure and records.
    6. Establish a certified sales development baseline.

Outputs:
    Validation files 194-200

No sales SQL views are created.
No production database changes are permitted.
================================================================
"""

import csv
import hashlib
import json
import os
import re
import shutil
import sqlite3
import traceback

from pathlib import Path
from datetime import datetime
from decimal import Decimal, getcontext


# ==============================================================
# 1. PROJECT CONFIGURATION
# ==============================================================

getcontext().prec = 100

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL_ROOT = ROOT / "04_SQL"

DATABASE_DIR = SQL_ROOT / "Database"

PRODUCTION = (
    DATABASE_DIR
    / "enterprise_business_health.db"
)

DEVELOPMENT_DIR = (
    DATABASE_DIR
    / "Development"
)

DEVELOPMENT = (
    DEVELOPMENT_DIR
    / "enterprise_business_health_sales_dev.db"
)

FINANCIAL_DEVELOPMENT = (
    DEVELOPMENT_DIR
    / "enterprise_business_health_dev.db"
)

BACKUP_DIR = (
    DATABASE_DIR
    / "Backups"
)

VALIDATION = (
    SQL_ROOT
    / "Validation"
)

SALES_VIEW_DIR = (
    SQL_ROOT
    / "Views"
    / "02_Sales_Customer_Management"
)

for directory in [

    DEVELOPMENT_DIR,
    BACKUP_DIR,
    VALIDATION,
    SALES_VIEW_DIR

]:

    directory.mkdir(
        parents=True,
        exist_ok=True
    )


# ==============================================================
# 2. EXECUTION CONFIGURATION
# ==============================================================

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

START_TIME = datetime.now()

EXPECTED_PRODUCTION_HASH = (
    "794BCDD9B343EC053C5C9E93867D4696189E071962FD3255E2AAF14FEB3C53B0"
)

EXPECTED_BUSINESS_TABLES = 82
EXPECTED_TOTAL_TABLES = 85

EXPECTED_RECORDS = 2270230
EXPECTED_COLUMNS = 922

EXPECTED_PRIMARY_KEYS = 82
EXPECTED_FOREIGN_KEYS = 98

EXPECTED_SALES_TABLES = 25
EXPECTED_SALES_RECORDS = 180546
EXPECTED_SALES_COLUMNS = 288

EXPECTED_LEDGER_RECORDS = 815921

EXPECTED_LEDGER_TOTAL = Decimal(
    "731949908.31"
)

EXPECTED_FINANCIAL_VIEWS = {

    "vw_fin_account_mapping": 104,

    "vw_fin_journal_classification": 851,

    "vw_fin_general_ledger": 815921,

    "vw_fin_account_activity": 2247,

    "vw_fin_monthly_trial_balance": 38,

    "vw_fin_monthly_income_statement": 38,

    "vw_fin_annual_income_statement": 4,

    "vw_fin_cost_centre_expenses": 396

}

EXPECTED_AUDIT_TABLES = {

    "audit_project_metadata",

    "audit_data_loading",

    "audit_database_validation"

}

EXPECTED_SALES_VIEWS = {

    "vw_sales_customer",

    "vw_sales_order_header",

    "vw_sales_order_line",

    "vw_sales_invoice_header",

    "vw_sales_invoice_line",

    "vw_sales_shipment_line",

    "vw_sales_order_fulfilment",

    "vw_sales_return_line",

    "vw_sales_shipment_return_summary",

    "vw_sales_credit_memo",

    "vw_sales_customer_refund",

    "vw_sales_service_billing",

    "vw_sales_service_time",

    "vw_sales_service_engagement_summary",

    "vw_sales_commission_accrual",

    "vw_sales_commission_adjustment",

    "vw_sales_commission_payment",

    "vw_sales_customer_monthly_activity",

    "vw_sales_monthly_order_performance",

    "vw_sales_monthly_invoice_performance"

}


# ==============================================================
# 3. OUTPUT CONFIGURATION
# ==============================================================

OUTPUTS = {

    "baseline":

        VALIDATION
        / "194_sales_development_baseline.json",

    "tables":

        VALIDATION
        / "195_sales_development_table_reconciliation.csv",

    "views":

        VALIDATION
        / "196_sales_development_view_reconciliation.csv",

    "controls":

        VALIDATION
        / "197_sales_development_setup_controls.csv",

    "exceptions":

        VALIDATION
        / "198_sales_development_setup_exceptions.csv",

    "summary":

        VALIDATION
        / "199_sales_development_setup_summary.txt",

    "log":

        VALIDATION
        / "200_sales_development_setup_execution.log"

}

TEMP_DATABASE = (

    DEVELOPMENT_DIR

    / f".sales_development_{RUN_ID}.tmp.db"

)

controls = []
exceptions = []
table_results = []
view_results = []

statistics = {}

phase = "Initialisation"

production_connection = None
development_connection = None

production_hash_before = None
production_hash_after = None

development_hash = None
temporary_hash = None

financial_dev_hash_before = None
financial_dev_hash_after = None

financial_dev_existed = False

financial_dev_state_captured = False

development_created = False
execution_completed = False
reports_generated = False

baseline = {}


# ==============================================================
# 4. SUPPORT FUNCTIONS
# ==============================================================

def log(message):

    line = (

        f"[{datetime.now():%Y-%m-%d %H:%M:%S}] "

        f"{message}"

    )

    print(
        line,
        flush=True
    )

    with OUTPUTS["log"].open(

        "a",
        encoding="utf-8"

    ) as file:

        file.write(
            line + "\n"
        )


def issue(priority, area, message):

    exceptions.append({

        "Run_ID": RUN_ID,

        "Phase": phase,

        "Priority": priority,

        "Area": area,

        "Issue": str(message)

    })

    log(

        f"{priority.upper()}: "

        f"{area}: {message}"

    )


def check(name, expected, actual, fatal=True):

    passed = expected == actual

    controls.append({

        "Run_ID": RUN_ID,

        "Phase": phase,

        "Validation_Control": name,

        "Expected_Result": str(expected),

        "Actual_Result": str(actual),

        "Passed": passed

    })

    if passed:

        log(
            f"PASS: {name}"
        )

    else:

        message = (

            f"Expected {expected}; "

            f"received {actual}"

        )

        issue(

            "Critical",

            name,

            message

        )

        if fatal:

            raise RuntimeError(

                f"{name}: {message}"

            )

    return passed


def qi(value):

    return (

        '"'

        + str(value).replace('"', '""')

        + '"'

    )


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(

            lambda: file.read(
                8 * 1024 * 1024
            ),

            b""

        ):

            digest.update(block)

    return digest.hexdigest().upper()


def sidecars(path):

    return [

        str(Path(str(path) + suffix))

        for suffix in [

            "-journal",

            "-wal",

            "-shm"

        ]

        if Path(

            str(path) + suffix

        ).exists()

    ]


def read_csv(path):

    with path.open(

        "r",

        encoding="utf-8-sig",

        newline=""

    ) as file:

        return list(

            csv.DictReader(file)

        )


def write_csv(path, rows, fields):

    fieldnames = list(fields)

    for row in rows:

        for field in row:

            if field not in fieldnames:

                fieldnames.append(field)

    temporary = path.with_suffix(

        path.suffix + ".tmp"

    )

    with temporary.open(

        "w",

        encoding="utf-8-sig",

        newline=""

    ) as file:

        writer = csv.DictWriter(

            file,

            fieldnames=fieldnames

        )

        writer.writeheader()

        writer.writerows(rows)

    os.replace(
        temporary,
        path
    )


def write_text(path, content):

    temporary = path.with_suffix(

        path.suffix + ".tmp"

    )

    temporary.write_text(

        content,

        encoding="utf-8"

    )

    os.replace(

        temporary,

        path

    )


def certification_value(content, label):

    matches = re.findall(

        r"^"

        + re.escape(label)

        + r":[ \t]*(.*?)[ \t]*$",

        content,

        flags=re.MULTILINE

    )

    matches = [

        value.strip()

        for value in matches

    ]

    if not matches:

        raise RuntimeError(

            f"Missing certification field: {label}"

        )

    if len(set(matches)) != 1:

        raise RuntimeError(

            f"Conflicting certification field: {label}"

        )

    return matches[-1]


def connect_read_only(path):

    connection = sqlite3.connect(

        path.resolve().as_uri()

        + "?mode=ro",

        uri=True,

        timeout=120

    )

    connection.row_factory = sqlite3.Row

    connection.execute(

        "PRAGMA query_only = ON"

    )

    connection.execute(

        "PRAGMA foreign_keys = ON"

    )

    connection.execute(

        "PRAGMA busy_timeout = 120000"

    )

    connection.execute("BEGIN")

    return connection


def close_connection(connection):

    if connection is not None:

        try:

            connection.rollback()

        finally:

            connection.close()


def get_tables(connection):

    return {

        row["name"]

        for row in connection.execute("""

            SELECT name

            FROM sqlite_master

            WHERE type = 'table'

              AND name NOT GLOB 'sqlite_*'

        """)

    }


def get_views(connection):

    return {

        row["name"]: row["sql"]

        for row in connection.execute("""

            SELECT name, sql

            FROM sqlite_master

            WHERE type = 'view'

        """)

    }


def get_schema(connection):

    return [

        tuple(row)

        for row in connection.execute("""

            SELECT

                type,

                name,

                tbl_name,

                sql

            FROM sqlite_master

            WHERE name NOT GLOB 'sqlite_*'

            ORDER BY

                type,

                name

        """)

    ]


def get_table_info(connection, table):

    return [

        tuple(row)

        for row in connection.execute(

            f"PRAGMA table_info({qi(table)})"

        )

    ]


def get_foreign_keys(connection, table):

    return [

        tuple(row)

        for row in connection.execute(

            f"PRAGMA foreign_key_list({qi(table)})"

        )

    ]


def count_records(connection, table):

    return connection.execute(

        f"SELECT COUNT(*) FROM {qi(table)}"

    ).fetchone()[0]


def check_integrity(connection, label):

    results = [

        row[0]

        for row in connection.execute(

            "PRAGMA integrity_check"

        )

    ]

    check(

        f"{label}: database integrity",

        ["ok"],

        results

    )

    violations = sum(

        1

        for _ in connection.execute(

            "PRAGMA foreign_key_check"

        )

    )

    check(

        f"{label}: foreign-key violations",

        0,

        violations

    )


def decimal_value(value):

    if value is None:

        raise ValueError(

            "Unexpected missing ledger amount"

        )

    result = Decimal(str(value))

    if not result.is_finite():

        raise ValueError(

            f"Invalid numeric amount: {value}"

        )

    return result


def ledger_totals(connection):

    records = 0

    debit = Decimal("0")
    credit = Decimal("0")

    for row in connection.execute("""

        SELECT

            Debit,

            Credit

        FROM GLEntry

    """):

        records += 1

        debit += decimal_value(
            row["Debit"]
        )

        credit += decimal_value(
            row["Credit"]
        )

    return {

        "records": records,

        "debit": debit,

        "credit": credit,

        "difference": debit - credit

    }


# ==============================================================
# 5. MAIN EXECUTION
# ==============================================================

try:

    OUTPUTS["log"].write_text(

        "",

        encoding="utf-8"

    )

    log("=" * 72)

    log(
        "PROTECTED SALES DEVELOPMENT DATABASE SETUP"
    )

    log(
        f"Run ID: {RUN_ID}"
    )

    log("=" * 72)

    write_text(

        OUTPUTS["summary"],

        f"Run ID: {RUN_ID}\n"

        "Status: IN PROGRESS - NOT CERTIFIED\n"

    )

    write_text(

        OUTPUTS["baseline"],

        json.dumps({

            "Run_ID": RUN_ID,

            "Development_Baseline_Certified": False,

            "Status": "IN PROGRESS"

        }, indent=4)

    )


    # ==========================================================
    # 6. PREREQUISITE VALIDATION
    # ==========================================================

    phase = "Prerequisite validation"

    required_files = [

        PRODUCTION,

        VALIDATION

        / "145_final_financial_certification_summary.txt",

        VALIDATION

        / "148_sales_attribute_assessment.csv",

        VALIDATION

        / "179_sales_monetary_precision_assessment.csv",

        VALIDATION

        / "181_sales_analytical_join_validation.csv",

        VALIDATION

        / "188_proposed_sales_sql_view_register.csv",

        VALIDATION

        / "189_sales_kpi_implementation_readiness.csv",

        VALIDATION

        / "190_sales_preimplementation_controls.csv",

        VALIDATION

        / "191_sales_preimplementation_exceptions.csv",

        VALIDATION

        / "192_sales_sql_preimplementation_summary.txt"

    ]

    for path in required_files:

        check(

            f"Required file exists: {path.name}",

            True,

            path.is_file()

        )

    check(

        "Production database is nonempty",

        True,

        PRODUCTION.stat().st_size > 0

    )

    check(

        "Production and development paths differ",

        True,

        PRODUCTION.resolve()

        != DEVELOPMENT.resolve()

    )

    check(

        "Financial and sales development paths differ",

        True,

        FINANCIAL_DEVELOPMENT.resolve()

        != DEVELOPMENT.resolve()

    )

    check(

        "Production database sidecars absent",

        [],

        sidecars(PRODUCTION)

    )

    check(

        "Sales development sidecars absent",

        [],

        sidecars(DEVELOPMENT)

    )

    # Protect any existing sales development work.
    # This script will never overwrite an existing database.

    check(

        "Sales development destination does not exist",

        False,

        DEVELOPMENT.exists()

    )

    check(

        "Temporary database destination available",

        False,

        TEMP_DATABASE.exists()

    )

    financial_dev_existed = (

        FINANCIAL_DEVELOPMENT.exists()

    )

    if financial_dev_existed:

        check(

            "Financial development sidecars absent",

            [],

            sidecars(FINANCIAL_DEVELOPMENT)

        )

        financial_dev_hash_before = sha256_file(

            FINANCIAL_DEVELOPMENT

        )

    financial_dev_state_captured = True

    log(

        "Existing financial development database: "

        f"{financial_dev_existed}"

    )


    # ==========================================================
    # 7. SCRIPT 18 CERTIFICATION VALIDATION
    # ==========================================================

    phase = "Script 18 certification"

    previous_summary = (

        VALIDATION

        / "192_sales_sql_preimplementation_summary.txt"

    ).read_text(

        encoding="utf-8-sig"

    )

    previous_run_id = certification_value(

        previous_summary,

        "Run ID"

    )

    required_certifications = {

        "Sales SQL preimplementation assessment passed":

            "True",

        "Ready for protected sales development setup":

            "True",

        "Production database unchanged":

            "True",

        "Validation execution completed":

            "True",

        "Validation reports generated":

            "True",

        "Validation controls assessed":

            "424",

        "Validation controls passed":

            "424",

        "Validation controls failed":

            "0",

        "Critical exceptions":

            "0",

        "Review exceptions":

            "19",

        "Sales tables assessed":

            "25",

        "Sales records assessed":

            "180,546",

        "Sales attributes assessed":

            "288",

        "Monetary fields assessed":

            "42",

        "SQLite integer-compatible fields":

            "42",

        "Fields requiring precision review":

            "0",

        "Relationships assessed":

            "22",

        "Technically compatible relationships":

            "22",

        "Proposed sales SQL views":

            "20",

        "Sales KPI implementation mappings":

            "12",

        "Sales SQL views created":

            "0",

        "Sales SQL views promoted":

            "0",

        "Business metric approval completed":

            "False",

        "Production promotion approved":

            "False"

    }

    for label, expected in (

        required_certifications.items()

    ):

        check(

            f"Script 18 certification: {label}",

            expected,

            certification_value(

                previous_summary,

                label

            )

        )

    check(

        "Script 18 certified production checksum",

        EXPECTED_PRODUCTION_HASH,

        certification_value(

            previous_summary,

            "Database checksum after"

        ).upper()

    )

    previous_controls = read_csv(

        VALIDATION

        / "190_sales_preimplementation_controls.csv"

    )

    check(

        "Script 18 control register count",

        424,

        len(previous_controls)

    )

    check(

        "Script 18 failed control records",

        0,

        sum(

            row["Passed"].strip().lower()

            != "true"

            for row in previous_controls

        )

    )

    check(

        "Script 18 control run consistency",

        {previous_run_id},

        {

            row["Run_ID"]

            for row in previous_controls

        }

    )

    previous_exceptions = read_csv(

        VALIDATION

        / "191_sales_preimplementation_exceptions.csv"

    )

    check(

        "Script 18 critical exception records",

        0,

        sum(

            row["Priority"].lower()

            == "critical"

            for row in previous_exceptions

        )

    )

    check(

        "Script 18 review exception records",

        19,

        sum(

            row["Priority"].lower()

            == "review"

            for row in previous_exceptions

        )

    )

    check(

        "Script 18 exception run consistency",

        {previous_run_id},

        {

            row["Run_ID"]

            for row in previous_exceptions

        }

    )


    # ==========================================================
    # 8. SALES DEVELOPMENT EVIDENCE
    # ==========================================================

    phase = "Sales development evidence"

    precision_register = read_csv(

        VALIDATION

        / "179_sales_monetary_precision_assessment.csv"

    )

    relationship_register = read_csv(

        VALIDATION

        / "181_sales_analytical_join_validation.csv"

    )

    proposed_views = read_csv(

        VALIDATION

        / "188_proposed_sales_sql_view_register.csv"

    )

    kpi_register = read_csv(

        VALIDATION

        / "189_sales_kpi_implementation_readiness.csv"

    )

    evidence_registers = {

        "Monetary precision":

            precision_register,

        "Analytical relationships":

            relationship_register,

        "Proposed SQL views":

            proposed_views,

        "KPI implementation":

            kpi_register

    }

    for label, rows in evidence_registers.items():

        check(

            f"{label}: evidence run consistency",

            {previous_run_id},

            {

                row["Run_ID"]

                for row in rows

            }

        )

    check(

        "Monetary precision register coverage",

        42,

        len(precision_register)

    )

    check(

        "Unique monetary field mappings",

        42,

        len({

            (

                row["Table_Name"],

                row["Column_Name"]

            )

            for row in precision_register

        })

    )

    check(

        "Incompatible SQLite monetary conversions",

        0,

        sum(

            row[

                "SQLite_Conversion_Compatible"

            ].strip().lower() != "true"

            for row in precision_register

        )

    )

    check(

        "Relationship register coverage",

        22,

        len(relationship_register)

    )

    check(

        "Technically incompatible relationships",

        0,

        sum(

            row[

                "Technical_Join_Compatible"

            ].strip().lower() != "true"

            for row in relationship_register

        )

    )

    check(

        "Proposed SQL view count",

        20,

        len(proposed_views)

    )

    check(

        "Proposed SQL view names",

        EXPECTED_SALES_VIEWS,

        {

            row["View_Name"]

            for row in proposed_views

        }

    )

    check(

        "Proposed KPI count",

        12,

        len(kpi_register)

    )

    check(

        "Proposed KPI identifiers",

        {

            f"SAL{number:02d}"

            for number in range(1, 13)

        },

        {

            row["KPI_ID"]

            for row in kpi_register

        }

    )

    check(

        "Certified sales KPIs",

        0,

        sum(

            row["KPI_Certified"].lower()

            == "true"

            for row in kpi_register

        )

    )

    evidence_hashes = {

        path.name: sha256_file(path)

        for path in required_files

        if path != PRODUCTION

    }


    # ==========================================================
    # 9. PRODUCTION DATABASE PROTECTION
    # ==========================================================

    phase = "Production database protection"

    production_hash_before = sha256_file(

        PRODUCTION

    )

    check(

        "Certified production database checksum",

        EXPECTED_PRODUCTION_HASH,

        production_hash_before

    )

    production_size = PRODUCTION.stat().st_size

    check(

        "Available development disk space",

        True,

        shutil.disk_usage(

            DEVELOPMENT_DIR

        ).free >= production_size * 2

    )

    production_connection = connect_read_only(

        PRODUCTION

    )

    check(

        "Production query-only mode",

        1,

        production_connection.execute(

            "PRAGMA query_only"

        ).fetchone()[0]

    )

    check_integrity(

        production_connection,

        "Production"

    )

    production_tables = get_tables(

        production_connection

    )

    production_business_tables = {

        table

        for table in production_tables

        if not table.startswith("audit_")

    }

    production_audit_tables = {

        table

        for table in production_tables

        if table.startswith("audit_")

    }

    check(

        "Production total tables",

        EXPECTED_TOTAL_TABLES,

        len(production_tables)

    )

    check(

        "Production business tables",

        EXPECTED_BUSINESS_TABLES,

        len(production_business_tables)

    )

    check(

        "Production audit tables",

        EXPECTED_AUDIT_TABLES,

        production_audit_tables

    )

    production_views = get_views(

        production_connection

    )

    check(

        "Production financial view inventory",

        set(EXPECTED_FINANCIAL_VIEWS),

        set(production_views)

    )

    check(

        "Existing production sales views",

        set(),

        set(production_views)

        & EXPECTED_SALES_VIEWS

    )

    production_schema = get_schema(

        production_connection

    )

    log(

        "Production database size: "

        f"{production_size / (1024 ** 2):,.2f} MB"

    )


    # ==========================================================
    # 10. SALES SOURCE BASELINE
    # ==========================================================

    phase = "Sales source baseline"

    attribute_profile = read_csv(

        VALIDATION

        / "148_sales_attribute_assessment.csv"

    )

    sales_tables = {

        row["Table_Name"]

        for row in attribute_profile

    }

    check(

        "Sales source table count",

        EXPECTED_SALES_TABLES,

        len(sales_tables)

    )

    check(

        "Sales source attribute count",

        EXPECTED_SALES_COLUMNS,

        len(attribute_profile)

    )

    check(

        "Unique sales source attributes",

        EXPECTED_SALES_COLUMNS,

        len({

            (

                row["Table_Name"],

                row["Column_Name"]

            )

            for row in attribute_profile

        })

    )

    check(

        "Sales source tables available",

        True,

        sales_tables.issubset(

            production_business_tables

        )

    )

    for table in sorted(sales_tables):

        expected_fields = {

            row["Column_Name"]

            for row in attribute_profile

            if row["Table_Name"] == table

        }

        actual_fields = {

            row[1]

            for row in get_table_info(

                production_connection,

                table

            )

        }

        check(

            f"{table}: sales source schema",

            expected_fields,

            actual_fields

        )


    # ==========================================================
    # 11. CREATE PROTECTED TEMPORARY COPY
    # ==========================================================

    phase = "Protected database copy"

    check(

        "Production sidecars absent before copying",

        [],

        sidecars(PRODUCTION)

    )

    check(

        "Production checksum before copying",

        EXPECTED_PRODUCTION_HASH,

        sha256_file(PRODUCTION)

    )

    log(

        "Creating protected temporary database copy..."

    )

    # Copy bytes directly because the certified production
    # database has no WAL or rollback-journal sidecars.
    #
    # The source connection remains read-only.
    # The temporary copy is validated before publication.

    shutil.copyfile(

        PRODUCTION,

        TEMP_DATABASE

    )

    check(

        "Temporary database created",

        True,

        TEMP_DATABASE.is_file()

    )

    check(

        "Temporary database file size",

        production_size,

        TEMP_DATABASE.stat().st_size

    )

    temporary_hash = sha256_file(

        TEMP_DATABASE

    )

    check(

        "Temporary database checksum",

        EXPECTED_PRODUCTION_HASH,

        temporary_hash

    )

    check(

        "Production checksum after copying",

        EXPECTED_PRODUCTION_HASH,

        sha256_file(PRODUCTION)

    )

    check(

        "Production sidecars absent after copying",

        [],

        sidecars(PRODUCTION)

    )


    # ==========================================================
    # 12. DEVELOPMENT DATABASE INTEGRITY
    # ==========================================================

    phase = "Development database integrity"

    development_connection = connect_read_only(

        TEMP_DATABASE

    )

    check(

        "Development validation query-only mode",

        1,

        development_connection.execute(

            "PRAGMA query_only"

        ).fetchone()[0]

    )

    check_integrity(

        development_connection,

        "Development"

    )

    development_tables = get_tables(

        development_connection

    )

    check(

        "Development table inventory",

        production_tables,

        development_tables

    )

    check(

        "Complete database schema preserved",

        production_schema,

        get_schema(

            development_connection

        )

    )

    development_views = get_views(

        development_connection

    )

    check(

        "Existing financial SQL definitions preserved",

        production_views,

        development_views

    )

    check(

        "Unexpected sales views",

        set(),

        set(development_views)

        & EXPECTED_SALES_VIEWS

    )


    # ==========================================================
    # 13. ENTERPRISE TABLE RECONCILIATION
    # ==========================================================

    phase = "Enterprise table reconciliation"

    enterprise_records = 0
    enterprise_columns = 0

    enterprise_primary_keys = 0
    enterprise_foreign_keys = 0

    sales_records = 0
    sales_columns = 0

    for table in sorted(production_tables):

        production_info = get_table_info(

            production_connection,

            table

        )

        development_info = get_table_info(

            development_connection,

            table

        )

        production_count = count_records(

            production_connection,

            table

        )

        development_count = count_records(

            development_connection,

            table

        )

        production_fks = get_foreign_keys(

            production_connection,

            table

        )

        development_fks = get_foreign_keys(

            development_connection,

            table

        )

        check(

            f"{table}: record count preserved",

            production_count,

            development_count

        )

        check(

            f"{table}: column definitions preserved",

            production_info,

            development_info

        )

        check(

            f"{table}: foreign-key definitions preserved",

            production_fks,

            development_fks

        )

        primary_key_fields = [

            row[1]

            for row in development_info

            if row[5] > 0

        ]

        primary_key_valid = None

        if table in production_business_tables:

            enterprise_records += development_count

            enterprise_columns += len(

                development_info

            )

            enterprise_foreign_keys += len(

                development_fks

            )

            check(

                f"{table}: single primary key",

                1,

                len(primary_key_fields)

            )

            primary_key = primary_key_fields[0]

            result = development_connection.execute(

                f"""

                SELECT

                    COUNT(*) AS TotalRecords,

                    COUNT(

                        DISTINCT {qi(primary_key)}

                    ) AS DistinctKeys,

                    SUM(

                        CASE

                            WHEN {qi(primary_key)} IS NULL

                              OR TRIM(

                                  CAST(

                                      {qi(primary_key)}

                                      AS TEXT

                                  )

                              ) = ''

                            THEN 1

                            ELSE 0

                        END

                    ) AS MissingKeys

                FROM {qi(table)}

                """

            ).fetchone()

            missing_keys = (

                result["MissingKeys"] or 0

            )

            check(

                f"{table}: missing primary keys",

                0,

                missing_keys

            )

            check(

                f"{table}: unique primary keys",

                development_count,

                result["DistinctKeys"]

            )

            primary_key_valid = True

            enterprise_primary_keys += 1

        if table in sales_tables:

            sales_records += development_count

            sales_columns += len(

                development_info

            )

        table_results.append({

            "Run_ID": RUN_ID,

            "Table_Name": table,

            "Table_Type": (

                "Business"

                if table in production_business_tables

                else "Audit"

            ),

            "Sales_Source_Table": (

                table in sales_tables

            ),

            "Production_Records":

                production_count,

            "Development_Records":

                development_count,

            "Record_Difference":

                development_count - production_count,

            "Production_Columns":

                len(production_info),

            "Development_Columns":

                len(development_info),

            "Primary_Key":

                "; ".join(primary_key_fields),

            "Primary_Key_Valid":

                primary_key_valid,

            "Production_Foreign_Keys":

                len(production_fks),

            "Development_Foreign_Keys":

                len(development_fks),

            "Schema_Match":

                production_info == development_info,

            "Foreign_Key_Definition_Match":

                production_fks == development_fks,

            "Record_Count_Match":

                production_count == development_count,

            "Validation_Passed": True

        })

    check(

        "Enterprise record count",

        EXPECTED_RECORDS,

        enterprise_records

    )

    check(

        "Enterprise column count",

        EXPECTED_COLUMNS,

        enterprise_columns

    )

    check(

        "Enterprise primary-key count",

        EXPECTED_PRIMARY_KEYS,

        enterprise_primary_keys

    )

    check(

        "Enterprise foreign-key count",

        EXPECTED_FOREIGN_KEYS,

        enterprise_foreign_keys

    )

    check(

        "Sales source record count",

        EXPECTED_SALES_RECORDS,

        sales_records

    )

    check(

        "Sales source column count",

        EXPECTED_SALES_COLUMNS,

        sales_columns

    )

    statistics.update({

        "total_tables":

            len(development_tables),

        "business_tables":

            len(production_business_tables),

        "audit_tables":

            len(production_audit_tables),

        "enterprise_records":

            enterprise_records,

        "enterprise_columns":

            enterprise_columns,

        "primary_keys":

            enterprise_primary_keys,

        "foreign_keys":

            enterprise_foreign_keys,

        "sales_tables":

            len(sales_tables),

        "sales_records":

            sales_records,

        "sales_columns":

            sales_columns

    })


    # ==========================================================
    # 14. FINANCIAL VIEW PRESERVATION
    # ==========================================================

    phase = "Financial view preservation"

    for view, expected_count in (

        EXPECTED_FINANCIAL_VIEWS.items()

    ):

        production_count = count_records(

            production_connection,

            view

        )

        development_count = count_records(

            development_connection,

            view

        )

        production_info = get_table_info(

            production_connection,

            view

        )

        development_info = get_table_info(

            development_connection,

            view

        )

        definition_match = (

            production_views[view]

            == development_views[view]

        )

        check(

            f"{view}: certified production row count",

            expected_count,

            production_count

        )

        check(

            f"{view}: development row count",

            expected_count,

            development_count

        )

        check(

            f"{view}: column definitions preserved",

            production_info,

            development_info

        )

        check(

            f"{view}: SQL definition preserved",

            True,

            definition_match

        )

        view_results.append({

            "Run_ID": RUN_ID,

            "View_Name": view,

            "Expected_Records": expected_count,

            "Production_Records": production_count,

            "Development_Records": development_count,

            "Record_Difference": (

                development_count - production_count

            ),

            "Column_Count": len(development_info),

            "SQL_Definition_Match": definition_match,

            "Column_Definition_Match": (

                production_info == development_info

            ),

            "Validation_Passed": True

        })

    check(

        "Financial views preserved",

        8,

        len(view_results)

    )


    # ==========================================================
    # 15. EXACT FINANCIAL LEDGER RECONCILIATION
    # ==========================================================

    phase = "Exact financial ledger reconciliation"

    log(

        "Calculating exact production ledger totals..."

    )

    production_ledger = ledger_totals(

        production_connection

    )

    log(

        "Calculating exact development ledger totals..."

    )

    development_ledger = ledger_totals(

        development_connection

    )

    for label, totals in [

        ("Production", production_ledger),

        ("Development", development_ledger)

    ]:

        check(

            f"{label}: general ledger record count",

            EXPECTED_LEDGER_RECORDS,

            totals["records"]

        )

        check(

            f"{label}: exact debit total",

            EXPECTED_LEDGER_TOTAL,

            totals["debit"]

        )

        check(

            f"{label}: exact credit total",

            EXPECTED_LEDGER_TOTAL,

            totals["credit"]

        )

        check(

            f"{label}: general ledger balance",

            Decimal("0"),

            totals["difference"]

        )

    check(

        "Production and development ledger totals",

        production_ledger,

        development_ledger

    )

    # Additional check against the certified integer-based
    # financial analytical view.

    minor_totals = development_connection.execute("""

        SELECT

            COUNT(*) AS RecordCount,

            SUM(DebitMinor) AS TotalDebitMinor,

            SUM(CreditMinor) AS TotalCreditMinor

        FROM vw_fin_general_ledger

    """).fetchone()

    expected_minor_total = int(

        EXPECTED_LEDGER_TOTAL * Decimal("100")

    )

    check(

        "Financial ledger view record count",

        EXPECTED_LEDGER_RECORDS,

        minor_totals["RecordCount"]

    )

    check(

        "Financial ledger view exact debit minor units",

        expected_minor_total,

        minor_totals["TotalDebitMinor"]

    )

    check(

        "Financial ledger view exact credit minor units",

        expected_minor_total,

        minor_totals["TotalCreditMinor"]

    )

    statistics.update({

        "ledger_records":

            development_ledger["records"],

        "ledger_debit":

            str(development_ledger["debit"]),

        "ledger_credit":

            str(development_ledger["credit"]),

        "ledger_difference":

            str(development_ledger["difference"]),

        "ledger_debit_minor":

            minor_totals["TotalDebitMinor"],

        "ledger_credit_minor":

            minor_totals["TotalCreditMinor"]

    })


    # ==========================================================
    # 16. SALES DEVELOPMENT LIMITATIONS
    # ==========================================================

    phase = "Development review requirements"

    review_requirements = [

        (

            "Business KPI approval",

            "The twelve sales KPI definitions remain "

            "provisional or deferred."

        ),

        (

            "Reporting currency",

            "Enterprise reporting currency remains "

            "unconfirmed."

        ),

        (

            "Monetary precision",

            "Use the field-specific integer scales "

            "validated by Script 18."

        ),

        (

            "Pricing formula",

            "Retain recorded monetary amounts. "

            "The 166 existing pricing differences "

            "remain diagnostic exceptions."

        ),

        (

            "Join fan-out",

            "Fifteen assessed relationships present "

            "parent-measure duplication risk."

        ),

        (

            "Transaction eligibility",

            "No business status exclusions have "

            "received approval."

        ),

        (

            "Fulfilment aggregation",

            "Preserve item classifications and units "

            "of measure. Enterprise quantity "

            "aggregation remains unapproved."

        ),

        (

            "Commercial revenue reconciliation",

            "The invoice subtotal-to-ledger difference "

            "of 621267.34 remains unresolved."

        ),

        (

            "Commission adjustment treatment",

            "Preserve recorded amounts and separately "

            "document the candidate sign convention."

        ),

        (

            "Service profitability",

            "Service billing less recorded labour cost "

            "must not be labelled full profitability."

        ),

        (

            "Production promotion",

            "Development setup does not authorise "

            "production promotion."

        )

    ]

    for area, message in review_requirements:

        issue(

            "Review",

            area,

            message

        )


    # ==========================================================
    # 17. FINAL PREPUBLICATION VALIDATION
    # ==========================================================

    phase = "Prepublication validation"

    check(

        "Production connection database changes",

        0,

        production_connection.total_changes

    )

    check(

        "Development validation database changes",

        0,

        development_connection.total_changes

    )

    check(

        "Complete table reconciliation coverage",

        EXPECTED_TOTAL_TABLES,

        len(table_results)

    )

    check(

        "Failed table reconciliations",

        0,

        sum(

            not row["Validation_Passed"]

            for row in table_results

        )

    )

    check(

        "Failed financial view reconciliations",

        0,

        sum(

            not row["Validation_Passed"]

            for row in view_results

        )

    )

    check(

        "Prior evidence files unchanged",

        evidence_hashes,

        {

            path.name: sha256_file(path)

            for path in required_files

            if path != PRODUCTION

        }

    )

    close_connection(

        development_connection

    )

    development_connection = None

    close_connection(

        production_connection

    )

    production_connection = None

    check(

        "Temporary database sidecars absent",

        [],

        sidecars(TEMP_DATABASE)

    )

    check(

        "Validated temporary database checksum",

        EXPECTED_PRODUCTION_HASH,

        sha256_file(TEMP_DATABASE)

    )

    check(

        "Production database checksum before publication",

        EXPECTED_PRODUCTION_HASH,

        sha256_file(PRODUCTION)

    )

    check(

        "Production database sidecars before publication",

        [],

        sidecars(PRODUCTION)

    )

    check(

        "Sales development destination still available",

        False,

        DEVELOPMENT.exists()

    )


    # ==========================================================
    # 18. PUBLISH PROTECTED DEVELOPMENT DATABASE
    # ==========================================================

    phase = "Development database publication"

    # On Windows, os.rename does not overwrite an existing
    # destination file.
    #
    # Both paths are inside the same development directory.

    if os.name != "nt":

        raise RuntimeError(

            "This publication procedure is designed "

            "for the project's Windows environment."

        )

    os.rename(

        TEMP_DATABASE,

        DEVELOPMENT

    )

    development_created = True

    check(

        "Sales development database published",

        True,

        DEVELOPMENT.is_file()

    )

    development_hash = sha256_file(

        DEVELOPMENT

    )

    check(

        "Published development database checksum",

        EXPECTED_PRODUCTION_HASH,

        development_hash

    )

    check(

        "Published development database size",

        production_size,

        DEVELOPMENT.stat().st_size

    )

    check(

        "Published development database sidecars",

        [],

        sidecars(DEVELOPMENT)

    )

    statistics.update({

        "production_size_bytes":

            production_size,

        "development_size_bytes":

            DEVELOPMENT.stat().st_size,

        "proposed_sales_views":

            len(proposed_views),

        "proposed_sales_kpis":

            len(kpi_register),

        "monetary_fields":

            len(precision_register),

        "analytical_relationships":

            len(relationship_register)

    })

    execution_completed = True

    log(

        "Protected sales development database "

        "created successfully."

    )


# ==============================================================
# 19. ERROR HANDLING
# ==============================================================

except BaseException as error:

    execution_completed = False

    issue(

        "Critical",

        "Execution",

        f"{type(error).__name__}: {error}"

    )

    log(

        traceback.format_exc()

    )


# ==============================================================
# 20. FINAL DATABASE PROTECTION
# ==============================================================

finally:

    phase = "Final database protection"

    for connection in [

        development_connection,

        production_connection

    ]:

        if connection is not None:

            try:

                close_connection(connection)

            except Exception as error:

                execution_completed = False

                issue(

                    "Critical",

                    "Database closure",

                    str(error)

                )

    try:

        if PRODUCTION.is_file():

            production_hash_after = sha256_file(

                PRODUCTION

            )

        check(

            "Production database unchanged",

            True,

            (

                production_hash_before is not None

                and production_hash_before

                == production_hash_after

                == EXPECTED_PRODUCTION_HASH

            ),

            fatal=False

        )

        check(

            "Final production sidecars absent",

            [],

            sidecars(PRODUCTION),

            fatal=False

        )

        if financial_dev_state_captured:

            check(

                "Financial development file existence preserved",

                financial_dev_existed,

                FINANCIAL_DEVELOPMENT.exists(),

                fatal=False

            )

            if financial_dev_existed:

                if FINANCIAL_DEVELOPMENT.is_file():

                    financial_dev_hash_after = sha256_file(

                        FINANCIAL_DEVELOPMENT

                    )

                check(

                    "Previous financial development database unchanged",

                    financial_dev_hash_before,

                    financial_dev_hash_after,

                    fatal=False

                )

        if development_created:

            development_hash = sha256_file(

                DEVELOPMENT

            )

            check(

                "Final sales development checksum",

                EXPECTED_PRODUCTION_HASH,

                development_hash,

                fatal=False

            )

            check(

                "Final sales development sidecars absent",

                [],

                sidecars(DEVELOPMENT),

                fatal=False

            )

    except Exception as error:

        execution_completed = False

        issue(

            "Critical",

            "Final protection",

            str(error)

        )

    # Preserve any failed temporary database for inspection.
    # Never delete or overwrite an existing development file.

    if TEMP_DATABASE.exists():

        log(

            "Temporary database retained for inspection: "

            f"{TEMP_DATABASE}"

        )


# ==============================================================
# 21. GENERATE VALIDATION REPORTS
# ==============================================================

phase = "Validation report generation"

try:

    write_csv(

        OUTPUTS["tables"],

        table_results,

        [

            "Run_ID",

            "Table_Name",

            "Table_Type",

            "Production_Records",

            "Development_Records",

            "Validation_Passed"

        ]

    )

    write_csv(

        OUTPUTS["views"],

        view_results,

        [

            "Run_ID",

            "View_Name",

            "Expected_Records",

            "Production_Records",

            "Development_Records",

            "Validation_Passed"

        ]

    )

    write_csv(

        OUTPUTS["controls"],

        controls,

        [

            "Run_ID",

            "Phase",

            "Validation_Control",

            "Expected_Result",

            "Actual_Result",

            "Passed"

        ]

    )

    write_csv(

        OUTPUTS["exceptions"],

        exceptions,

        [

            "Run_ID",

            "Phase",

            "Priority",

            "Area",

            "Issue"

        ]

    )

    reports_generated = all(

        OUTPUTS[key].is_file()

        for key in [

            "tables",

            "views",

            "controls",

            "exceptions"

        ]

    )

except BaseException as error:

    reports_generated = False

    issue(

        "Critical",

        "Report generation",

        str(error)

    )

    log(

        traceback.format_exc()

    )


# ==============================================================
# 22. FINAL CERTIFICATION STATUS
# ==============================================================

passed_controls = sum(

    row["Passed"]

    for row in controls

)

failed_controls = (

    len(controls)

    - passed_controls

)

critical_exceptions = sum(

    row["Priority"] == "Critical"

    for row in exceptions

)

review_exceptions = sum(

    row["Priority"] == "Review"

    for row in exceptions

)

success_rate = (

    passed_controls / len(controls) * 100

    if controls

    else 0

)

production_unchanged = (

    production_hash_before is not None

    and production_hash_before

    == production_hash_after

    == EXPECTED_PRODUCTION_HASH

)

financial_dev_unchanged = (

    financial_dev_state_captured

    and FINANCIAL_DEVELOPMENT.exists()

        == financial_dev_existed

    and (

        not financial_dev_existed

        or (

            financial_dev_hash_before is not None

            and financial_dev_hash_before

            == financial_dev_hash_after

        )

    )

)

development_baseline_certified = (

    execution_completed

    and reports_generated

    and development_created

    and production_unchanged

    and financial_dev_unchanged

    and development_hash

        == EXPECTED_PRODUCTION_HASH

    and failed_controls == 0

    and critical_exceptions == 0

    and len(table_results)

        == EXPECTED_TOTAL_TABLES

    and len(view_results)

        == len(EXPECTED_FINANCIAL_VIEWS)

)


# ==============================================================
# 23. DEVELOPMENT BASELINE MANIFEST
# ==============================================================

baseline = {

    "Project":

        "Enterprise Business Health Intelligence",

    "Stage":

        "4.7.3.3.2A",

    "Script":

        "19A_sales_development_setup.py",

    "Version":

        "1.0",

    "Run_ID":

        RUN_ID,

    "Created_At":

        datetime.now().isoformat(),

    "Production_Database":

        str(PRODUCTION),

    "Sales_Development_Database":

        str(DEVELOPMENT),

    "Previous_Financial_Development_Database":

        str(FINANCIAL_DEVELOPMENT),

    "Sales_SQL_View_Directory":

        str(SALES_VIEW_DIR),

    "Production_SHA256":

        production_hash_after,

    "Development_Baseline_SHA256":

        development_hash,

    "Previous_Financial_Development_SHA256":

        financial_dev_hash_after,

    "Production_Database_Unchanged":

        production_unchanged,

    "Previous_Financial_Development_Unchanged":

        financial_dev_unchanged,

    "Enterprise_Statistics":

        statistics,

    "Expected_Financial_Views":

        EXPECTED_FINANCIAL_VIEWS,

    "Proposed_Sales_Views":

        sorted(EXPECTED_SALES_VIEWS),

    "Previous_Evidence_SHA256":

        locals().get(

            "evidence_hashes",

            {}

        ),

    "Script_18_Run_ID":

        locals().get(

            "previous_run_id",

            None

        ),

    "Validation_Controls":

        len(controls),

    "Validation_Controls_Passed":

        passed_controls,

    "Validation_Controls_Failed":

        failed_controls,

    "Critical_Exceptions":

        critical_exceptions,

    "Review_Exceptions":

        review_exceptions,

    "Development_Baseline_Certified":

        development_baseline_certified,

    "Ready_For_Sales_View_Development":

        development_baseline_certified,

    "Sales_Views_Created":

        0,

    "Sales_KPIs_Certified":

        0,

    "Business_Metrics_Approved":

        False,

    "Reporting_Currency_Confirmed":

        False,

    "Production_Promotion_Approved":

        False

}


# ==============================================================
# 24. EXECUTIVE SUMMARY
# ==============================================================

elapsed = (

    datetime.now() - START_TIME

).total_seconds()

summary = [

    "=" * 72,

    "ENTERPRISE BUSINESS HEALTH INTELLIGENCE",

    "PROTECTED SALES DEVELOPMENT DATABASE SETUP",

    "STAGE 4.7.3.3.2A",

    "=" * 72,

    f"Run ID: {RUN_ID}",

    "",

    "DATABASE PROTECTION",

    "-" * 72,

    f"Production database: {PRODUCTION}",

    f"Sales development database: {DEVELOPMENT}",

    f"Production checksum before: "

    f"{production_hash_before}",

    f"Production checksum after: "

    f"{production_hash_after}",

    f"Development baseline checksum: "

    f"{development_hash}",

    f"Production database unchanged: "

    f"{production_unchanged}",

    f"Previous financial development database existed: "

    f"{financial_dev_existed}",

    f"Previous financial development database unchanged: "

    f"{financial_dev_unchanged}",

    f"Sales development database created: "

    f"{development_created}",

    f"Production database size MB: "

    f"{statistics.get('production_size_bytes', 0) / 1024**2:.2f}",

    f"Development database size MB: "

    f"{statistics.get('development_size_bytes', 0) / 1024**2:.2f}",

    "",

    "ENTERPRISE DATABASE BASELINE",

    "-" * 72,

    f"Total tables: "

    f"{statistics.get('total_tables', 0)}",

    f"Business tables: "

    f"{statistics.get('business_tables', 0)}",

    f"Audit tables: "

    f"{statistics.get('audit_tables', 0)}",

    f"Enterprise records: "

    f"{statistics.get('enterprise_records', 0):,}",

    f"Enterprise columns: "

    f"{statistics.get('enterprise_columns', 0)}",

    f"Primary keys validated: "

    f"{statistics.get('primary_keys', 0)}",

    f"Foreign keys preserved: "

    f"{statistics.get('foreign_keys', 0)}",

    f"Table reconciliations completed: "

    f"{len(table_results)}",

    "",

    "FINANCIAL VIEW PRESERVATION",

    "-" * 72,

    f"Financial views preserved: "

    f"{len(view_results)}"

]

for row in view_results:

    summary.append(

        f"{row['View_Name']}: "

        f"{row['Development_Records']:,} records"

    )

summary.extend([

    "",

    "EXACT FINANCIAL RECONCILIATION",

    "-" * 72,

    f"General ledger records: "

    f"{statistics.get('ledger_records', 0):,}",

    f"Exact debit total: "

    f"{statistics.get('ledger_debit', '')}",

    f"Exact credit total: "

    f"{statistics.get('ledger_credit', '')}",

    f"Ledger balance difference: "

    f"{statistics.get('ledger_difference', '')}",

    f"Debit minor units: "

    f"{statistics.get('ledger_debit_minor', 0)}",

    f"Credit minor units: "

    f"{statistics.get('ledger_credit_minor', 0)}",

    "",

    "SALES DEVELOPMENT BASELINE",

    "-" * 72,

    f"Sales source tables: "

    f"{statistics.get('sales_tables', 0)}",

    f"Sales source records: "

    f"{statistics.get('sales_records', 0):,}",

    f"Sales source columns: "

    f"{statistics.get('sales_columns', 0)}",

    f"Validated monetary field mappings: "

    f"{statistics.get('monetary_fields', 0)}",

    f"Technically compatible relationships: "

    f"{statistics.get('analytical_relationships', 0)}",

    f"Proposed sales SQL views: "

    f"{statistics.get('proposed_sales_views', 0)}",

    f"Proposed sales KPIs: "

    f"{statistics.get('proposed_sales_kpis', 0)}",

    "Sales SQL views created: 0",

    "Sales KPIs certified: 0",

    "",

    "=" * 72,

    "FINAL DEVELOPMENT SETUP STATUS",

    "=" * 72,

    f"Validation controls assessed: {len(controls)}",

    f"Validation controls passed: {passed_controls}",

    f"Validation controls failed: {failed_controls}",

    f"Validation success rate: {success_rate:.2f}%",

    f"Critical exceptions: {critical_exceptions}",

    f"Review exceptions: {review_exceptions}",

    f"Production database unchanged: "

    f"{production_unchanged}",

    f"Previous financial development database unchanged: "

    f"{financial_dev_unchanged}",

    f"Validation execution completed: "

    f"{execution_completed}",

    f"Validation reports generated: "

    f"{reports_generated}",

    f"Sales development baseline certified: "

    f"{development_baseline_certified}",

    f"Ready for sales SQL view development: "

    f"{development_baseline_certified}",

    "Business metric approval completed: False",

    "Enterprise reporting currency confirmed: False",

    "Production promotion approved: False",

    f"Execution time in seconds: {elapsed:.2f}",

    f"Completion date: "

    f"{datetime.now():%Y-%m-%d %H:%M:%S}"

])

summary_text = "\n".join(summary)


# ==============================================================
# 25. PUBLISH FINAL CERTIFICATION
# ==============================================================

try:

    write_csv(

        OUTPUTS["exceptions"],

        exceptions,

        [

            "Run_ID",

            "Phase",

            "Priority",

            "Area",

            "Issue"

        ]

    )

    write_text(

        OUTPUTS["summary"],

        summary_text

    )

    log(

        f"Summary saved: "

        f"{OUTPUTS['summary'].name}"

    )

    log(

        "Sales development baseline certified: "

        f"{development_baseline_certified}"

    )

    # Publish the machine-readable certification last.

    write_text(

        OUTPUTS["baseline"],

        json.dumps(

            baseline,

            indent=4,

            ensure_ascii=False

        )

    )

    print(

        "\n" + summary_text,

        flush=True

    )

except BaseException as error:

    development_baseline_certified = False

    baseline["Development_Baseline_Certified"] = False

    baseline["Ready_For_Sales_View_Development"] = False

    baseline["Publication_Error"] = str(error)

    try:

        write_text(

            OUTPUTS["baseline"],

            json.dumps(

                baseline,

                indent=4

            )

        )

        write_text(

            OUTPUTS["summary"],

            f"Run ID: {RUN_ID}\n"

            f"Publication error: {error}\n"

            "Sales development baseline certified: False\n"

            "Ready for sales SQL view development: False\n"

        )

    except Exception:

        pass

    print(

        f"Final publication failed: {error}",

        flush=True

    )


# ==============================================================
# 26. EXECUTION EXIT STATUS
# ==============================================================

if not development_baseline_certified:

    raise SystemExit(1)

raise SystemExit(0)