
"""
Enterprise Business Health Intelligence
Script 48: Final Payroll Technical Certification
Version: 1.1

Purpose:
    Consolidate accepted payroll technical evidence.
    Authenticate historical certification reports.
    Independently verify all published payroll datasets.
    Validate analytical grains, schemas and numerical values.
    Confirm enterprise database continuity.
    Generate the final payroll technical certificate.

Database access:
    Strictly read-only.

Dependencies:
    Python standard library only.

Confidentiality:
    All payroll datasets remain restricted.
    Technical certification does not constitute business,
    statutory, accounting or public release approval.
"""

from pathlib import Path
from datetime import datetime
from collections import Counter, defaultdict
from itertools import zip_longest

import csv
import ast
import json
import hashlib
import sqlite3
import math
import os
import re
import time

# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

SQL = ROOT / "04_SQL"

DATABASE = SQL / "Database"

BACKUPS = DATABASE / "Backups"

PRODUCTION = (
    DATABASE / "enterprise_business_health.db"
)

PROCESSED = (
    ROOT / "03_Processed_Data" / "Payroll"
)

EXPORT_RUN_ID = "20261213_103817_177465"

NUMERICAL_RUN_ID = "20261213_103048_127010"

PROMOTION_RUN_ID = "20261213_081948_283143"

DESIGN_RUN_ID = "20261213_064246_607109"

DEVELOPMENT_RUN_ID = "20261213_052601_926870"

EXPORT_EVIDENCE = (
    BACKUPS
    / "Payroll_Analytical_Export_Runs"
    / EXPORT_RUN_ID
)

NUMERICAL_EVIDENCE = (
    BACKUPS
    / "Payroll_Numerical_Certification_Runs"
    / NUMERICAL_RUN_ID
)

PROMOTION_EVIDENCE = (
    BACKUPS
    / "Payroll_Production_Promotion_Runs"
    / PROMOTION_RUN_ID
)

DESIGN_EVIDENCE = (
    BACKUPS
    / "Payroll_SQL_Design_Review_Runs"
    / DESIGN_RUN_ID
)

DEVELOPMENT_EVIDENCE = (
    BACKUPS
    / "Payroll_SQL_Development_Runs"
    / DEVELOPMENT_RUN_ID
)

EXPORT_DIRECTORY = (
    PROCESSED
    / "Exports"
    / EXPORT_RUN_ID
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    BACKUPS
    / "Payroll_Final_Certification_Runs"
    / RUN_ID
)

CERTIFICATION_ROOT = (
    PROCESSED / "Certification"
)

STAGING = (
    CERTIFICATION_ROOT
    / ("_staging_" + RUN_ID)
)

PUBLISHED = (
    CERTIFICATION_ROOT / RUN_ID
)

LOCK = (
    BACKUPS / "48_payroll_final_certification.lock"
)

VERSION = "1.1"
NULL_TOKEN = "__EBHI_SQL_NULL__"

CLASSIFICATION = "RESTRICTED_PAYROLL"

csv.field_size_limit(
    64 * 1024 * 1024
)

# ============================================================
# 2. ACCEPTED HISTORICAL FINGERPRINTS
# ============================================================

EXPORT_SUMMARY_SHA = (
    "7C2CD509157B7CC287469C9FB448E11F1"
    "DECECC51D1C06878B676CA585809D69"
)

NUMERICAL_SUMMARY_SHA = (
    "12355EC11EE07183F9A607A2C55D28808"
    "A952D342C7AE65A155D87D4515F53D3"
)

PROMOTION_SUMMARY_SHA = (
    "3D655AF7F9F5BBBF70427E6366D518FF"
    "8EF059D3026A86B5065A47D86AFBC9B8"
)

DESIGN_SUMMARY_SHA = (
    "2E5F034C52F486081838964C9B34DB082"
    "709272AC46AE4FA3C093F7F9A29EB63"
)

DEVELOPMENT_SUMMARY_SHA = (
    "8A418BED0D0C48C81B27137496B6C44D"
    "34B4939549ACF3A70B4D7CDA5739A8A5"
)

PRODUCTION_SHA = (
    "2267A169252079702BE02C02DAF7230C"
    "5B66EC13FF7CA65580AA2C8BC6638A81"
)

MANIFEST_SHA = (
    "ABD461AE78D010F9EAEBF9E82321CBC60"
    "568B080F043A42669F25D7933E6783B"
)

SCHEMA_SHA = (
    "20D102EE4D488F2A8490CC4ABAF4B6AFF"
    "27CEE1B1116329B14209469AC91707D"
)

NOTICE_SHA = (
    "1ED42C17E2A2C6FEA96CAC6C72E303AF"
    "61214878E6024338A97C0B6E174DEEBA"
)

DESIGN_SQL_SHA = (
    "B3FDCE7B89671D5E56C14A9A161E2F39"
    "D3507D62E105068E262707ABAEB55703"
)

GRAIN_SHA = (
    "4BEA60989E2830B01B28DEFF41219BF2"
    "C29733E50900667B83FE2C5FC470A8D9"
)

# ============================================================
# 3. EXPECTED CERTIFICATION INVENTORY
# ============================================================

EXPECTED_DATASETS = 26

EXPECTED_COLUMNS = 278

EXPECTED_ROWS = 471887

EXPECTED_CELLS = 5237139

EXPECTED_NULLS = 467537

EXPECTED_FILES = 52

EXPECTED_COMPARISONS = 10474278

EXPECTED_EXPORT_BYTES = 191943620

EXPECTED_DATABASES = 10

EXPECTED_TABLES = 85

EXPECTED_SOURCE_ROWS = 2270350

EXPECTED_ENTERPRISE_VIEWS = 148

EXPECTED_NONPAYROLL_VIEWS = 122

EXPECTED_ENTERPRISE_COLUMNS = 1963

EXPECTED_ENTERPRISE_ROWS = 3579131

EXPECTED_ENTERPRISE_CELLS = 62745746

EXPECTED_NUMERICAL_FIELDS = 19

EXPECTED_NUMERICAL_POSITIONS = 410461

EXPECTED_NUMERICAL_NULLS = 35448

EXPECTED_AGGREGATION_CELLS = 151519

# ============================================================
# 4. GENERAL UTILITIES
# ============================================================

def sha256(path):

    with path.open("rb") as f:

        return hashlib.file_digest(
            f,
            "sha256"
        ).hexdigest().upper()

def read_json(path):

    return json.loads(
        path.read_text(
            encoding="utf-8-sig"
        )
    )

def read_jsonl(path):

    with path.open(
        encoding="utf-8"
    ) as f:

        return [
            json.loads(line)
            for line in f
        ]

def write_json(path, data):

    path.write_text(

        json.dumps(
            data,
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        ),

        encoding="utf-8"
    )

def read_csv(path):

    with path.open(
        encoding="utf-8-sig",
        newline=""
    ) as f:

        return list(
            csv.DictReader(f)
        )

def write_csv(path, records):

    if not records:

        path.write_text(
            "",
            encoding="utf-8-sig"
        )

        return

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        writer = csv.DictWriter(

            f,

            fieldnames=list(
                records[0]
            ),

            quoting=csv.QUOTE_ALL
        )

        writer.writeheader()

        writer.writerows(records)

def quote_identifier(value):

    return (
        '"'
        + value.replace('"', '""')
        + '"'
    )

def normalize_sql(value):

    return " ".join(

        value.strip()
        .rstrip(";")
        .split()
    )

def sidecars(path):

    return [

        suffix

        for suffix in (
            "-journal",
            "-wal",
            "-shm"
        )

        if Path(
            str(path) + suffix
        ).exists()
    ]

def sqlite_type(value):

    if value is None:
        return "NULL"

    if type(value) is int:
        return "INTEGER"

    if type(value) is float:
        return "REAL"

    if type(value) is str:
        return "TEXT"

    raise TypeError(
        "Unsupported SQLite value type"
    )

def exact_equal(a, b):

    if type(a) is not type(b):

        return False

    if type(a) is float:

        return (

            math.isfinite(a)

            and math.isfinite(b)

            and a.hex() == b.hex()
        )

    return a == b

def csv_encode(value):

    if value is None:

        return NULL_TOKEN

    if type(value) is float:

        if not math.isfinite(value):

            raise ValueError(
                "Nonfinite floating-point value"
            )

        return repr(value)

    if type(value) is str:

        if value == NULL_TOKEN:

            raise ValueError(
                "Reserved NULL token collision"
            )

    return str(value)

def csv_decode(value, expected):

    if value == NULL_TOKEN:

        return None

    if expected is None:

        raise ValueError(
            "CSV NULL preservation failure"
        )

    if type(expected) is int:

        return int(value)

    if type(expected) is float:

        return float(value)

    if type(expected) is str:

        return value

    raise TypeError(
        "Unsupported CSV value type"
    )

def reject_duplicate_keys(pairs):

    result = {}

    for key, value in pairs:

        if key in result:

            raise ValueError(
                "Duplicate JSON object key"
            )

        result[key] = value

    return result

def reject_constant(value):

    raise ValueError(
        "Nonstandard JSON constant"
    )

def parse_json_line(line):

    return json.loads(

        line,

        object_pairs_hook=(
            reject_duplicate_keys
        ),

        parse_constant=reject_constant
    )

def formula_like(value):

    if type(value) is not str:

        return False

    return (

        value.lstrip().startswith(
            ("=", "+", "-", "@")
        )

        or value.startswith(
            ("\t", "\r", "\n")
        )
    )

def normalize_csv_schema(row):

    result = dict(row)

    integer_fields = (

        "Ordinal",

        "Integer_Count",

        "Real_Count",

        "Text_Count",

        "NULL_Count"
    )

    for field in integer_fields:

        result[field] = int(
            result[field]
        )

    if result["Grain_Column"] not in (
        "True",
        "False"
    ):

        raise ValueError(
            "Invalid grain-column flag"
        )

    result["Grain_Column"] = (
        result["Grain_Column"] == "True"
    )

    if result["Scale"] != "":

        result["Scale"] = int(
            result["Scale"]
        )

    return result

# ============================================================
# 5. MAIN CERTIFICATION
# ============================================================



def historical_values_equal(expected, actual):
    """
    Preserve strict historical control comparisons.

    Permit semantic equality only when both values
    represent Python sets with identical elements.
    """

    if expected == actual:
        return True

    if not isinstance(expected, str):
        return False

    if not isinstance(actual, str):
        return False

    try:

        expected_value = ast.literal_eval(expected)
        actual_value = ast.literal_eval(actual)

        if (
            type(expected_value) is set
            and type(actual_value) is set
        ):

            return expected_value == actual_value

    except (ValueError, SyntaxError, TypeError):

        pass

    return False


def main():

    started = time.monotonic()

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False
    )

    controls = []

    events = []

    historical_evidence = {}

    protected_files = {}

    database_before = {}

    database_preservation = []

    file_preservation = []

    dataset_results = []

    schema_results = []

    manifest_results = []

    enterprise_results = []

    governance = []

    conn = None

    lock_fd = None

    error = None

    published = False

    certificate_sha = None

    certification_manifest_sha = None

    current_phase = "Initialization"

    # --------------------------------------------------------
    # Control recorder
    # --------------------------------------------------------

    def check(name, expected, actual):

        passed = (
            expected == actual
        )

        record = {

            "Control_ID":
                len(controls) + 1,

            "Phase":
                current_phase,

            "Control":
                name,

            "Expected":
                str(expected),

            "Actual":
                str(actual),

            "Status":
                "PASS" if passed else "FAIL"
        }

        controls.append(record)

        with (
            ARCHIVE / "controls.jsonl"
        ).open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(

                json.dumps(
                    record,
                    ensure_ascii=False
                )

                + "\n"
            )

        if not passed:

            raise RuntimeError(
                "Control failed: " + name
            )

    # --------------------------------------------------------
    # Execution events
    # --------------------------------------------------------

    def event(message):

        elapsed = round(

            time.monotonic() - started,

            2
        )

        record = {

            "Timestamp":
                datetime.now().isoformat(),

            "Elapsed_Seconds":
                elapsed,

            "Phase":
                current_phase,

            "Message":
                message
        }

        events.append(record)

        print(

            f"[{elapsed:,.2f}s] {message}",

            flush=True
        )

        with (
            ARCHIVE / "events.jsonl"
        ).open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(

                json.dumps(
                    record,
                    ensure_ascii=False
                )

                + "\n"
            )

    def phase(name):

        nonlocal current_phase

        current_phase = name

        event("=" * 70)

        event(name)

    # --------------------------------------------------------
    # Historical evidence authentication
    # --------------------------------------------------------

    def authenticate(
        path,
        expected,
        historical=True
    ):

        path = path.resolve()

        check(

            "Valid registered SHA256: "
            + path.name,

            True,

            bool(
                re.fullmatch(
                    r"[A-Fa-f0-9]{64}",
                    expected
                )
            )
        )

        expected = expected.upper()

        check(

            "File exists: " + path.name,

            True,

            path.is_file()
        )

        actual = sha256(path)

        check(

            "Fingerprint: " + path.name,

            expected,

            actual
        )

        if path in protected_files:

            check(

                "Consistent registered fingerprint: "
                + path.name,

                protected_files[path],

                expected
            )

        protected_files[path] = expected

        if historical:

            historical_evidence[path] = expected

    def authenticate_summary(
        path,
        expected
    ):

        authenticate(
            path,
            expected
        )

        summary = read_json(path)

        reports = summary.get(
            "Report_SHA256"
        )

        check(

            "Registered report dictionary: "
            + path.name,

            True,

            isinstance(reports, dict)
            and bool(reports)
        )

        for name, fingerprint in reports.items():

            check(

                "Registered report filename: "
                + name,

                name,

                Path(name).name
            )

            authenticate(

                path.parent / name,

                fingerprint
            )

        return summary

    def validate_summary(
        label,
        summary,
        expectations
    ):

        for field, expected in expectations.items():

            check(

                label + ": " + field,

                expected,

                summary.get(field)
            )

    def validate_controls(
        label,
        records,
        expected_count
    ):

        check(

            label + " control count",

            expected_count,

            len(records)
        )

        check(

            label + " failed controls",

            0,

            sum(

                row["Status"] != "PASS"

                or not historical_values_equal(row["Expected"], row["Actual"])

                for row in records
            )
        )

    def ordered_query(view, keys):

        return (

            "SELECT * FROM "

            + quote_identifier(view)

            + " ORDER BY "

            + ", ".join(

                quote_identifier(key)

                for key in keys
            )
        )

    try:

        # ====================================================
        # PHASE 1: EXECUTION PROTECTION
        # ====================================================

        phase(
            "1. Execution protection and preflight"
        )

        lock_fd = os.open(

            LOCK,

            os.O_CREAT
            | os.O_EXCL
            | os.O_WRONLY
        )

        os.write(

            lock_fd,

            str(os.getpid()).encode()
        )

        check(

            "Production database exists",

            True,

            PRODUCTION.is_file()
        )

        check(

            "Published payroll exports exist",

            True,

            EXPORT_DIRECTORY.is_dir()
        )

        check(

            "Certification destination unused",

            False,

            PUBLISHED.exists()
        )

        check(

            "Certification staging unused",

            False,

            STAGING.exists()
        )

        # ====================================================
        # PHASE 2: HISTORICAL EVIDENCE AUTHENTICATION
        # ====================================================

        phase(
            "2. Historical certification authentication"
        )

        export_summary = authenticate_summary(

            EXPORT_EVIDENCE
            / "1010_payroll_export_summary.json",

            EXPORT_SUMMARY_SHA
        )

        validate_summary(

            "Script 47",

            export_summary,

            {

                "Run_ID":
                    EXPORT_RUN_ID,

                "Controls_Assessed":
                    869,

                "Controls_Passed":
                    869,

                "Controls_Failed":
                    0,

                "Datasets_Exported":
                    EXPECTED_DATASETS,

                "Datasets_Validated":
                    EXPECTED_DATASETS,

                "Analytical_Columns":
                    EXPECTED_COLUMNS,

                "Records_Per_Format":
                    EXPECTED_ROWS,

                "Cells_Per_Format":
                    EXPECTED_CELLS,

                "Physical_Dataset_Files":
                    EXPECTED_FILES,

                "Total_Export_Cell_Comparisons":
                    EXPECTED_COMPARISONS,

                "CSV_Cell_Differences":
                    0,

                "JSONL_Cell_Differences":
                    0,

                "CSV_Serialization_Differences":
                    0,

                "Source_NULLs":
                    EXPECTED_NULLS,

                "CSV_NULLs":
                    EXPECTED_NULLS,

                "JSONL_NULLs":
                    EXPECTED_NULLS,

                "Source_Null_Keys":
                    0,

                "Source_Duplicate_Keys":
                    0,

                "Export_Null_Keys":
                    0,

                "Export_Duplicate_Keys":
                    0,

                "Restricted_Datasets":
                    EXPECTED_DATASETS,

                "Formula_Like_Text_Cells":
                    0,

                "Export_Total_Bytes":
                    EXPECTED_EXPORT_BYTES,

                "Protected_Databases":
                    EXPECTED_DATABASES,

                "All_Databases_Unchanged":
                    True,

                "Production_SHA256":
                    PRODUCTION_SHA,

                "Previous_Summary_SHA256":
                    NUMERICAL_SUMMARY_SHA,

                "Published_Manifest_SHA256":
                    MANIFEST_SHA,

                "Published_Schema_SHA256":
                    SCHEMA_SHA,

                "Business_KPIs_Certified":
                    0,

                "Public_Release_Approved":
                    False,

                "Payroll_Export_Validation_Passed":
                    True,

                "Ready_For_Script_48":
                    True,

                "Execution_Error":
                    None
            }
        )

        export_controls = read_json(

            EXPORT_EVIDENCE
            / "1008_payroll_export_controls.json"
        )

        validate_controls(

            "Script 47",

            export_controls,

            869
        )

        check(

            "Script 47 sequential control IDs",

            list(range(1, 870)),

            [
                row["Control_ID"]
                for row in export_controls
            ]
        )

        export_incremental = (
            EXPORT_EVIDENCE
            / "controls.jsonl"
        )

        check(

            "Script 47 incremental control consistency",

            export_controls,

            read_jsonl(
                export_incremental
            )
        )

        authenticate(

            export_incremental,

            sha256(export_incremental)
        )

        export_events = read_json(

            EXPORT_EVIDENCE
            / "1009_payroll_export_events.json"
        )

        export_incremental_events = (

            EXPORT_EVIDENCE
            / "events.jsonl"
        )

        check(

            "Script 47 incremental event consistency",

            export_events,

            read_jsonl(
                export_incremental_events
            )
        )

        authenticate(

            export_incremental_events,

            sha256(
                export_incremental_events
            )
        )

        numerical_summary = authenticate_summary(

            NUMERICAL_EVIDENCE
            / "1000_payroll_numerical_certification_summary.json",

            NUMERICAL_SUMMARY_SHA
        )

        validate_summary(

            "Script 46",

            numerical_summary,

            {

                "Run_ID":
                    NUMERICAL_RUN_ID,

                "Controls_Assessed":
                    227,

                "Controls_Passed":
                    227,

                "Controls_Failed":
                    0,

                "Registered_Fields_Validated":
                    EXPECTED_NUMERICAL_FIELDS,

                "Views_Profiled":
                    EXPECTED_DATASETS,

                "Independent_Reconciliation_Views":
                    10,

                "Independent_Reconciliation_Cells":
                    EXPECTED_AGGREGATION_CELLS,

                "Registered_Monetary_Precision_Certified":
                    True,

                "Registered_Aggregation_Certified":
                    True,

                "All_Databases_Unchanged":
                    True,

                "Business_KPIs_Certified":
                    0,

                "Ready_For_Script_47":
                    True,

                "Public_Release_Approved":
                    False,

                "Execution_Error":
                    None
            }
        )

        numerical_controls = read_json(

            NUMERICAL_EVIDENCE
            / "995_payroll_numerical_controls.json"
        )

        validate_controls(

            "Script 46",

            numerical_controls,

            227
        )

        numerical_incremental = (

            NUMERICAL_EVIDENCE
            / "controls.jsonl"
        )

        check(

            "Script 46 incremental control consistency",

            numerical_controls,

            read_jsonl(
                numerical_incremental
            )
        )

        authenticate(

            numerical_incremental,

            sha256(numerical_incremental)
        )

        promotion_summary = authenticate_summary(

            PROMOTION_EVIDENCE
            / "994_payroll_production_promotion_summary.json",

            PROMOTION_SUMMARY_SHA
        )

        validate_summary(

            "Script 45D",

            promotion_summary,

            {

                "Run_ID":
                    PROMOTION_RUN_ID,

                "Controls_Assessed":
                    1403,

                "Controls_Passed":
                    1403,

                "Controls_Failed":
                    0,

                "Production_After_SHA256":
                    PRODUCTION_SHA,

                "Production_Transaction_Committed":
                    True,

                "Postcommit_Verification_Passed":
                    True,

                "Execution_Error":
                    None
            }
        )

        promotion_controls = read_csv(

            PROMOTION_EVIDENCE
            / "992_payroll_promotion_controls.csv"
        )

        validate_controls(

            "Script 45D",

            promotion_controls,

            1403
        )

        design_summary = authenticate_summary(

            DESIGN_EVIDENCE
            / "984_payroll_sql_design_review_summary.json",

            DESIGN_SUMMARY_SHA
        )

        validate_summary(

            "Script 45C3",

            design_summary,

            {

                "Run_ID":
                    DESIGN_RUN_ID,

                "Controls_Assessed":
                    605,

                "Controls_Passed":
                    605,

                "Controls_Failed":
                    0,

                "Execution_Error":
                    None
            }
        )

        development_summary = authenticate_summary(

            DEVELOPMENT_EVIDENCE
            / "950_payroll_sql_development_summary.json",

            DEVELOPMENT_SUMMARY_SHA
        )

        validate_summary(

            "Script 45B",

            development_summary,

            {

                "Run_ID":
                    DEVELOPMENT_RUN_ID,

                "Controls_Assessed":
                    713,

                "Controls_Passed":
                    713,

                "Controls_Failed":
                    0,

                "Execution_Error":
                    None
            }
        )

        # Authenticate the historical evidence registry
        # previously established by Script 47.

        previous_registry = read_json(

            EXPORT_EVIDENCE
            / "1001_payroll_export_evidence.json"
        )

        check(

            "Script 47 historical evidence registry",

            19,

            len(previous_registry)
        )

        for row in previous_registry:

            path = Path(
                row["File"]
            ).resolve()

            check(

                "Historical evidence inside project",

                True,

                path.is_relative_to(
                    ROOT.resolve()
                )
            )

            authenticate(

                path,

                row["SHA256"]
            )

        grain_path = (

            DEVELOPMENT_EVIDENCE
            / "944_payroll_development_grains.csv"
        )

        authenticate(

            grain_path,

            GRAIN_SHA
        )

        sql_path = (

            DESIGN_EVIDENCE
            / "973_payroll_remediated_sql_definitions.sql"
        )

        authenticate(

            sql_path,

            DESIGN_SQL_SHA
        )

        event(

            f"Historical evidence authenticated: "
            f"{len(historical_evidence):,} files"
        )

        # ====================================================
        # PHASE 3: DATABASE FINGERPRINT PROTECTION
        # ====================================================

        phase(
            "3. Database fingerprint protection"
        )

        database_registry = read_json(

            EXPORT_EVIDENCE
            / "1006_payroll_export_database_preservation.json"
        )

        check(

            "Registered database count",

            EXPECTED_DATABASES,

            len(database_registry)
        )

        for row in database_registry:

            path = Path(
                row["Database"]
            ).resolve()

            check(

                "Protected database inside project",

                True,

                path.is_relative_to(
                    DATABASE.resolve()
                )
            )

            check(

                "Historical database preservation: "
                + path.name,

                True,

                row["Unchanged"]

                and row["Before_SHA256"]
                == row["After_SHA256"]
            )

            check(

                "Database exists: " + path.name,

                True,

                path.is_file()
            )

            check(

                "Database sidecars: " + path.name,

                [],

                sidecars(path)
            )

            actual = sha256(path)

            check(

                "Database baseline: " + path.name,

                row["After_SHA256"],

                actual
            )

            database_before[path] = actual

        check(

            "Unique protected databases",

            EXPECTED_DATABASES,

            len(database_before)
        )

        check(

            "Production fingerprint",

            PRODUCTION_SHA,

            database_before[
                PRODUCTION.resolve()
            ]
        )

        # ====================================================
        # PHASE 4: PUBLISHED METADATA AUTHENTICATION
        # ====================================================

        phase(
            "4. Published metadata authentication"
        )

        manifest_path = (

            EXPORT_DIRECTORY
            / "export_manifest.json"
        )

        schema_path = (

            EXPORT_DIRECTORY
            / "column_schema.csv"
        )

        notice_path = (

            EXPORT_DIRECTORY
            / "RESTRICTED_DATA_NOTICE.txt"
        )

        authenticate(

            manifest_path,

            MANIFEST_SHA,

            historical=False
        )

        authenticate(

            schema_path,

            SCHEMA_SHA,

            historical=False
        )

        authenticate(

            notice_path,

            NOTICE_SHA,

            historical=False
        )

        manifest = read_json(
            manifest_path
        )

        validate_summary(

            "Published manifest",

            manifest,

            {

                "Run_ID":
                    EXPORT_RUN_ID,

                "Classification":
                    CLASSIFICATION,

                "Production_SHA256":
                    PRODUCTION_SHA,

                "Previous_Certification_SHA256":
                    NUMERICAL_SUMMARY_SHA,

                "CSV_Encoding":
                    "UTF-8 with BOM",

                "CSV_Quoting":
                    "QUOTE_ALL",

                "CSV_NULL_Token":
                    NULL_TOKEN,

                "JSONL_Encoding":
                    "UTF-8",

                "JSONL_NULL_Representation":
                    "JSON null",

                "Public_Release_Approved":
                    False,

                "OS_Permissions_Verified":
                    False
            }
        )

        registered_manifest = read_json(

            EXPORT_EVIDENCE
            / "1005_payroll_export_file_manifest.json"
        )

        check(

            "Published manifest exact match",

            registered_manifest,

            manifest["Files"]
        )

        registered_schema = read_json(

            EXPORT_EVIDENCE
            / "1003_payroll_export_column_schema.json"
        )

        published_schema = [

            normalize_csv_schema(row)

            for row in read_csv(
                schema_path
            )
        ]

        check(

            "Published column schema exact match",

            registered_schema,

            published_schema
        )

        check(

            "Published column schema count",

            EXPECTED_COLUMNS,

            len(published_schema)
        )

        notice = notice_path.read_text(
            encoding="utf-8-sig"
        )

        required_notice_text = [

            "RESTRICTED PAYROLL ANALYTICAL DATASETS",

            "Do not upload these datasets",

            "GitHub",

            NULL_TOKEN,

            "Operating system access permissions "
            "have not been verified",

            "Currency, monetary units, actual payments"
        ]

        for text in required_notice_text:

            check(

                "Required confidentiality notice: "
                + text,

                True,

                text in notice
            )

        inventory = read_json(

            EXPORT_EVIDENCE
            / "1002_payroll_export_inventory.json"
        )

        inventory_by_view = {

            row["View"]: row

            for row in inventory
        }

        check(

            "Registered dataset count",

            EXPECTED_DATASETS,

            len(inventory)
        )

        check(

            "Unique registered datasets",

            EXPECTED_DATASETS,

            len(inventory_by_view)
        )

        check(

            "Registered inventory columns",

            EXPECTED_COLUMNS,

            sum(
                row["Columns"]
                for row in inventory
            )
        )

        check(

            "Registered inventory rows",

            EXPECTED_ROWS,

            sum(
                row["Rows"]
                for row in inventory
            )
        )

        check(

            "Registered inventory cells",

            EXPECTED_CELLS,

            sum(
                row["Cells"]
                for row in inventory
            )
        )

        check(

            "Registered inventory NULLs",

            EXPECTED_NULLS,

            sum(
                row["NULLs"]
                for row in inventory
            )
        )

        for row in inventory:

            view = row["View"]

            check(

                "Inventory cell arithmetic: " + view,

                row["Cells"],

                row["Rows"] * row["Columns"]
            )

            check(

                "Inventory grain integrity: " + view,

                (0, 0),

                (
                    row["Null_Keys"],
                    row["Duplicate_Keys"]
                )
            )

            check(

                "Restricted inventory: " + view,

                CLASSIFICATION,

                row["Classification"]
            )

        schema_by_view = defaultdict(list)

        for row in published_schema:

            schema_by_view[
                row["View"]
            ].append(row)

        check(

            "Schema dataset coverage",

            set(inventory_by_view),

            set(schema_by_view)
        )

        for view in schema_by_view:

            schema_by_view[view].sort(

                key=lambda row: row["Ordinal"]
            )

        grains = {

            row["View"]: row["Grain"].split("|")

            for row in read_csv(
                grain_path
            )
        }

        check(

            "Registered grain coverage",

            set(inventory_by_view),

            set(grains)
        )

        for view, row in inventory_by_view.items():

            check(

                "Published grain consistency: " + view,

                grains[view],

                row["Grain"].split("|")
            )

        # ====================================================
        # PHASE 5: PHYSICAL EXPORT FILE VERIFICATION
        # ====================================================

        phase(
            "5. Physical export file verification"
        )

        check(

            "Physical file manifest count",

            EXPECTED_FILES,

            len(registered_manifest)
        )

        manifest_by_view = defaultdict(dict)

        registered_paths = set()

        for row in registered_manifest:

            view = row["View"]

            fmt = row["Format"]

            check(

                "Registered file format: " + view,

                True,

                fmt in ("CSV", "JSONL")
            )

            check(

                "Registered export dataset: " + view,

                True,

                view in inventory_by_view
            )

            expected_relative = (

                f"Restricted/{fmt}/"

                f"{view}.{fmt.lower()}"
            )

            check(

                "Registered relative path: " + view,

                expected_relative,

                row["Relative_Path"]
            )

            path = (

                EXPORT_DIRECTORY
                / row["Relative_Path"]

            ).resolve()

            check(

                "Export path contained in directory",

                True,

                path.is_relative_to(
                    EXPORT_DIRECTORY.resolve()
                )
            )

            check(

                "Unique export file path: "
                + row["Relative_Path"],

                False,

                path in registered_paths
            )

            registered_paths.add(path)

            check(

                "Unique dataset format: "
                + view + " " + fmt,

                False,

                fmt in manifest_by_view[view]
            )

            manifest_by_view[view][fmt] = path

            authenticate(

                path,

                row["SHA256"],

                historical=False
            )

            check(

                "Export file size: "
                + row["Relative_Path"],

                row["Bytes"],

                path.stat().st_size
            )

            expected = inventory_by_view[view]

            for field in (

                "Rows",

                "Columns",

                "Cells",

                "NULLs"
            ):

                check(

                    "Manifest inventory consistency: "
                    + view + " " + fmt + " " + field,

                    expected[field],

                    row[field]
                )

            check(

                "Restricted physical export: "
                + view + " " + fmt,

                CLASSIFICATION,

                row["Classification"]
            )

            check(

                "Public release prohibited: "
                + view + " " + fmt,

                False,

                row["Public_Release_Approved"]
            )

            manifest_results.append({

                "View": view,

                "Format": fmt,

                "Relative_Path":
                    row["Relative_Path"],

                "Bytes":
                    path.stat().st_size,

                "SHA256":
                    row["SHA256"],

                "Classification":
                    CLASSIFICATION,

                "Status":
                    "PASS"
            })

        check(

            "Manifest dataset coverage",

            set(inventory_by_view),

            set(manifest_by_view)
        )

        for view, formats in manifest_by_view.items():

            check(

                "Both physical formats: " + view,

                {"CSV", "JSONL"},

                set(formats)
            )

        actual_dataset_paths = {

            path.resolve()

            for path in (

                EXPORT_DIRECTORY / "Restricted"

            ).rglob("*")

            if path.is_file()
        }

        check(

            "Exact physical dataset file coverage",

            registered_paths,

            actual_dataset_paths
        )

        check(

            "Total physical export bytes",

            EXPECTED_EXPORT_BYTES,

            sum(

                row["Bytes"]

                for row in manifest_results
            )
        )

        event(

            "All 52 physical export files "
            "authenticated successfully."
        )

        # ====================================================
        # PHASE 6: ENTERPRISE DATABASE CONTINUITY
        # ====================================================

        phase(
            "6. Enterprise database continuity"
        )

        conn = sqlite3.connect(

            PRODUCTION.as_uri()
            + "?mode=ro",

            uri=True,

            timeout=5
        )

        conn.execute(
            "PRAGMA query_only=ON"
        )

        check(

            "Read-only database protection",

            1,

            conn.execute(

                "PRAGMA query_only"

            ).fetchone()[0]
        )

        conn.execute("BEGIN")

        check(

            "Production integrity",

            ["ok"],

            [

                row[0]

                for row in conn.execute(

                    "PRAGMA integrity_check"
                )
            ]
        )

        check(

            "Foreign key violations",

            0,

            len(

                list(

                    conn.execute(

                        "PRAGMA foreign_key_check"
                    )
                )
            )
        )

        tables = [

            row[0]

            for row in conn.execute(

                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                AND name NOT LIKE 'sqlite_%'
                ORDER BY name
                """
            )
        ]

        check(

            "Enterprise source and audit tables",

            EXPECTED_TABLES,

            len(tables)
        )

        source_rows = 0

        for table in tables:

            count = conn.execute(

                "SELECT COUNT(*) FROM "

                + quote_identifier(table)

            ).fetchone()[0]

            source_rows += count

            enterprise_results.append({

                "Object": table,

                "Type": "TABLE",

                "Rows": count,

                "Columns": None,

                "Cells": None,

                "Verification":
                    "CURRENT_DATABASE"
            })

        check(

            "Enterprise source and audit rows",

            EXPECTED_SOURCE_ROWS,

            source_rows
        )

        production_views = dict(

            conn.execute(

                """
                SELECT name, sql
                FROM sqlite_master
                WHERE type = 'view'
                ORDER BY name
                """
            )
        )

        check(

            "Enterprise SQL view count",

            EXPECTED_ENTERPRISE_VIEWS,

            len(production_views)
        )

        actual_payroll_views = {

            name

            for name in production_views

            if name.startswith(
                "vw_payroll_"
            )
        }

        check(

            "Exact payroll SQL view coverage",

            set(inventory_by_view),

            actual_payroll_views
        )

        check(

            "Non-payroll SQL views",

            EXPECTED_NONPAYROLL_VIEWS,

            len(production_views)
            - len(actual_payroll_views)
        )

        promotion_inventory = read_csv(

            PROMOTION_EVIDENCE
            / "989_payroll_promotion_view_inventory.csv"
        )

        check(

            "Accepted enterprise view inventory",

            EXPECTED_ENTERPRISE_VIEWS,

            len(promotion_inventory)
        )

        check(

            "Enterprise view name continuity",

            set(production_views),

            {

                row["View"]

                for row in promotion_inventory
            }
        )

        check(

            "Accepted enterprise analytical columns",

            EXPECTED_ENTERPRISE_COLUMNS,

            sum(

                int(row["Columns"])

                for row in promotion_inventory
            )
        )

        check(

            "Accepted enterprise analytical rows",

            EXPECTED_ENTERPRISE_ROWS,

            sum(

                int(row["Rows"])

                for row in promotion_inventory
            )
        )

        check(

            "Accepted enterprise analytical cells",

            EXPECTED_ENTERPRISE_CELLS,

            sum(

                int(row["Cells"])

                for row in promotion_inventory
            )
        )

        for row in promotion_inventory:

            view = row["View"]

            columns = [

                item[0]

                for item in conn.execute(

                    "SELECT * FROM "

                    + quote_identifier(view)

                    + " LIMIT 0"

                ).description
            ]

            check(

                "Enterprise column continuity: "
                + view,

                int(row["Columns"]),

                len(columns)
            )

            enterprise_results.append({

                "Object": view,

                "Type": "VIEW",

                "Rows":
                    int(row["Rows"]),

                "Columns":
                    len(columns),

                "Cells":
                    int(row["Cells"]),

                "Verification":
                    "CURRENT_SCHEMA_AND_ACCEPTED_BASELINE"
            })

        # Verify accepted payroll SQL definitions.

        definitions = re.split(

            r'(?=CREATE VIEW ")',

            sql_path.read_text(
                encoding="utf-8-sig"
            )
        )

        registered_definitions = {}

        for value in definitions:

            if not value.strip():

                continue

            match = re.match(

                r'CREATE VIEW "([^"]+)"',

                value
            )

            if match is None:

                raise RuntimeError(

                    "Unrecognized registered SQL definition"
                )

            registered_definitions[
                match.group(1)
            ] = value

        check(

            "Registered payroll SQL definitions",

            actual_payroll_views,

            set(registered_definitions)
        )

        for view, definition in (
            registered_definitions.items()
        ):

            check(

                "Accepted SQL definition: " + view,

                normalize_sql(definition),

                normalize_sql(
                    production_views[view]
                )
            )

        event(

            "Enterprise continuity verified "
            "against accepted production fingerprint."
        )

        # ====================================================
        # PHASE 7: INDEPENDENT DATASET CERTIFICATION
        # ====================================================

        phase(
            "7. Independent dataset certification"
        )

        sentinel = object()

        for number, (view, expected) in enumerate(

            inventory_by_view.items(),

            start=1
        ):

            view_started = time.monotonic()

            event(

                f"[{number:02d}/{EXPECTED_DATASETS}] "

                f"Certifying {view}"
            )

            cursor = conn.execute(

                ordered_query(

                    view,

                    grains[view]
                )
            )

            columns = [

                item[0]

                for item in cursor.description
            ]

            registered_columns = [

                row["Column"]

                for row in schema_by_view[view]
            ]

            check(

                "Exact column order: " + view,

                registered_columns,

                columns
            )

            check(

                "Unique analytical columns: " + view,

                len(columns),

                len(set(columns))
            )

            check(

                "Registered analytical ordinals: "
                + view,

                list(
                    range(1, len(columns) + 1)
                ),

                [

                    row["Ordinal"]

                    for row in schema_by_view[view]
                ]
            )

            key_positions = [

                columns.index(key)

                for key in grains[view]
            ]

            check(

                "Registered grain column flags: "
                + view,

                set(grains[view]),

                {

                    row["Column"]

                    for row in schema_by_view[view]

                    if row["Grain_Column"]
                }
            )

            csv_path = (
                manifest_by_view[view]["CSV"]
            )

            json_path = (
                manifest_by_view[view]["JSONL"]
            )

            row_count = 0

            csv_cells = 0

            json_cells = 0

            csv_differences = 0

            json_differences = 0

            serialization_differences = 0

            source_nulls = 0

            csv_nulls = 0

            json_nulls = 0

            formula_count = 0

            source_null_keys = 0

            csv_null_keys = 0

            json_null_keys = 0

            source_duplicate_keys = 0

            csv_duplicate_keys = 0

            json_duplicate_keys = 0

            source_keys = set()

            csv_keys = set()

            json_keys = set()

            type_counts = {

                column: Counter()

                for column in columns
            }

            with csv_path.open(

                encoding="utf-8-sig",

                newline=""

            ) as csv_file, json_path.open(

                encoding="utf-8"

            ) as json_file:

                reader = csv.reader(

                    csv_file,

                    strict=True
                )

                check(

                    "Physical CSV header: " + view,

                    columns,

                    next(reader)
                )

                for source, csv_row, json_line in (

                    zip_longest(

                        cursor,

                        reader,

                        json_file,

                        fillvalue=sentinel
                    )
                ):

                    if any(

                        item is sentinel

                        for item in (

                            source,

                            csv_row,

                            json_line
                        )
                    ):

                        raise RuntimeError(

                            "Physical row coverage mismatch: "

                            + view
                        )

                    if len(csv_row) != len(columns):

                        raise RuntimeError(

                            "CSV column coverage mismatch: "

                            + view
                        )

                    json_row = parse_json_line(
                        json_line
                    )

                    if (

                        not isinstance(json_row, dict)

                        or list(json_row) != columns
                    ):

                        raise RuntimeError(

                            "JSONL column coverage mismatch: "

                            + view
                        )

                    decoded_csv = []

                    for index, column in enumerate(
                        columns
                    ):

                        source_value = source[index]

                        csv_value = csv_decode(

                            csv_row[index],

                            source_value
                        )

                        json_value = json_row[column]

                        decoded_csv.append(
                            csv_value
                        )

                        type_counts[column][

                            sqlite_type(
                                source_value
                            )

                        ] += 1

                        csv_cells += 1

                        json_cells += 1

                        source_nulls += (
                            source_value is None
                        )

                        csv_nulls += (
                            csv_value is None
                        )

                        json_nulls += (
                            json_value is None
                        )

                        formula_count += formula_like(
                            source_value
                        )

                        csv_differences += not exact_equal(

                            source_value,

                            csv_value
                        )

                        json_differences += not exact_equal(

                            source_value,

                            json_value
                        )

                        serialization_differences += (

                            csv_row[index]

                            != csv_encode(
                                source_value
                            )
                        )

                    source_key = tuple(

                        source[position]

                        for position in key_positions
                    )

                    csv_key = tuple(

                        decoded_csv[position]

                        for position in key_positions
                    )

                    json_key = tuple(

                        json_row[key]

                        for key in grains[view]
                    )

                    source_null_keys += (
                        None in source_key
                    )

                    csv_null_keys += (
                        None in csv_key
                    )

                    json_null_keys += (
                        None in json_key
                    )

                    source_duplicate_keys += (

                        source_key in source_keys
                    )

                    csv_duplicate_keys += (

                        csv_key in csv_keys
                    )

                    json_duplicate_keys += (

                        json_key in json_keys
                    )

                    source_keys.add(source_key)

                    csv_keys.add(csv_key)

                    json_keys.add(json_key)

                    row_count += 1

                    if row_count % 25000 == 0:

                        event(

                            f"{view}: "

                            f"{row_count:,} rows certified"
                        )

            check(

                "Certified dataset rows: " + view,

                expected["Rows"],

                row_count
            )

            check(

                "CSV cell coverage: " + view,

                expected["Cells"],

                csv_cells
            )

            check(

                "JSONL cell coverage: " + view,

                expected["Cells"],

                json_cells
            )

            check(

                "CSV numerical and value differences: "
                + view,

                0,

                csv_differences
            )

            check(

                "JSONL numerical and value differences: "
                + view,

                0,

                json_differences
            )

            check(

                "CSV serialization differences: "
                + view,

                0,

                serialization_differences
            )

            check(

                "Exact NULL preservation: " + view,

                (

                    expected["NULLs"],

                    expected["NULLs"],

                    expected["NULLs"]
                ),

                (

                    source_nulls,

                    csv_nulls,

                    json_nulls
                )
            )

            check(

                "Analytical NULL keys: " + view,

                (0, 0, 0),

                (

                    source_null_keys,

                    csv_null_keys,

                    json_null_keys
                )
            )

            check(

                "Analytical duplicate keys: " + view,

                (0, 0, 0),

                (

                    source_duplicate_keys,

                    csv_duplicate_keys,

                    json_duplicate_keys
                )
            )

            check(

                "Formula-like source text: " + view,

                expected["Formula_Like_Text_Cells"],

                formula_count
            )

            for registered in schema_by_view[view]:

                column = registered["Column"]

                counts = type_counts[column]

                actual = {

                    "SQLite_Types":
                        "|".join(sorted(counts)),

                    "Integer_Count":
                        counts["INTEGER"],

                    "Real_Count":
                        counts["REAL"],

                    "Text_Count":
                        counts["TEXT"],

                    "NULL_Count":
                        counts["NULL"]
                }

                for field, value in actual.items():

                    check(

                        "Column schema: "

                        + view + "." + column

                        + " " + field,

                        registered[field],

                        value
                    )

                check(

                    "Column population coverage: "

                    + view + "." + column,

                    row_count,

                    sum(counts.values())
                )

                check(

                    "Column confidentiality: "

                    + view + "." + column,

                    CLASSIFICATION,

                    registered["Classification"]
                )

                schema_results.append({

                    "View": view,

                    "Column": column,

                    "Ordinal":
                        registered["Ordinal"],

                    "Grain_Column":
                        registered["Grain_Column"],

                    "SQLite_Types":
                        actual["SQLite_Types"],

                    "Integer_Count":
                        actual["Integer_Count"],

                    "Real_Count":
                        actual["Real_Count"],

                    "Text_Count":
                        actual["Text_Count"],

                    "NULL_Count":
                        actual["NULL_Count"],

                    "Scale":
                        registered["Scale"],

                    "Classification":
                        CLASSIFICATION,

                    "Status":
                        "PASS"
                })

            dataset_results.append({

                "View": view,

                "Rows":
                    row_count,

                "Columns":
                    len(columns),

                "CSV_Cells_Compared":
                    csv_cells,

                "JSONL_Cells_Compared":
                    json_cells,

                "CSV_Differences":
                    csv_differences,

                "JSONL_Differences":
                    json_differences,

                "CSV_Serialization_Differences":
                    serialization_differences,

                "Source_NULLs":
                    source_nulls,

                "CSV_NULLs":
                    csv_nulls,

                "JSONL_NULLs":
                    json_nulls,

                "Source_Null_Keys":
                    source_null_keys,

                "CSV_Null_Keys":
                    csv_null_keys,

                "JSONL_Null_Keys":
                    json_null_keys,

                "Source_Duplicate_Keys":
                    source_duplicate_keys,

                "CSV_Duplicate_Keys":
                    csv_duplicate_keys,

                "JSONL_Duplicate_Keys":
                    json_duplicate_keys,

                "Formula_Like_Text_Cells":
                    formula_count,

                "Classification":
                    CLASSIFICATION,

                "Certification_Seconds":

                    round(

                        time.monotonic()
                        - view_started,

                        2
                    ),

                "Status":
                    "PASS"
            })

            event(

                f"Certification passed: {view}; "

                f"{row_count:,} rows"
            )

        # ====================================================
        # PHASE 8: CONSOLIDATED EXPORT CERTIFICATION
        # ====================================================

        phase(
            "8. Consolidated export certification"
        )

        check(

            "Certified payroll datasets",

            EXPECTED_DATASETS,

            len(dataset_results)
        )

        check(

            "Certified analytical columns",

            EXPECTED_COLUMNS,

            len(schema_results)
        )

        check(

            "Certified records per format",

            EXPECTED_ROWS,

            sum(

                row["Rows"]

                for row in dataset_results
            )
        )

        for field in (

            "CSV_Cells_Compared",

            "JSONL_Cells_Compared"
        ):

            check(

                "Total " + field,

                EXPECTED_CELLS,

                sum(

                    row[field]

                    for row in dataset_results
                )
            )

        for field in (

            "Source_NULLs",

            "CSV_NULLs",

            "JSONL_NULLs"
        ):

            check(

                "Total " + field,

                EXPECTED_NULLS,

                sum(

                    row[field]

                    for row in dataset_results
                )
            )

        zero_fields = (

            "CSV_Differences",

            "JSONL_Differences",

            "CSV_Serialization_Differences",

            "Source_Null_Keys",

            "CSV_Null_Keys",

            "JSONL_Null_Keys",

            "Source_Duplicate_Keys",

            "CSV_Duplicate_Keys",

            "JSONL_Duplicate_Keys",

            "Formula_Like_Text_Cells"
        )

        for field in zero_fields:

            check(

                "Total " + field,

                0,

                sum(

                    row[field]

                    for row in dataset_results
                )
            )

        total_comparisons = sum(

            row["CSV_Cells_Compared"]

            + row["JSONL_Cells_Compared"]

            for row in dataset_results
        )

        check(

            "Combined independent export comparisons",

            EXPECTED_COMPARISONS,

            total_comparisons
        )

        check(

            "Restricted dataset certification",

            EXPECTED_DATASETS,

            sum(

                row["Classification"]
                == CLASSIFICATION

                for row in dataset_results
            )
        )

        # ====================================================
        # PHASE 9: NUMERICAL EVIDENCE CONSOLIDATION
        # ====================================================

        phase(
            "9. Numerical and aggregation evidence"
        )

        numerical_fields = read_json(

            NUMERICAL_EVIDENCE
            / "996_payroll_numeric_fields.json"
        )

        numerical_aggregation = read_json(

            NUMERICAL_EVIDENCE
            / "997_payroll_aggregation_reconciliation.json"
        )

        numerical_inventory = read_json(

            NUMERICAL_EVIDENCE
            / "998_payroll_numerical_inventory.json"
        )

        check(

            "Authenticated numerical field records",

            EXPECTED_NUMERICAL_FIELDS,

            len(numerical_fields)
        )

        check(

            "Authenticated aggregation records",

            10,

            len(numerical_aggregation)
        )

        check(

            "Authenticated numerical inventory",

            EXPECTED_DATASETS,

            len(numerical_inventory)
        )

        numerical_by_view = {

            row["View"]: row

            for row in numerical_inventory
        }

        check(

            "Numerical inventory dataset coverage",

            set(inventory_by_view),

            set(numerical_by_view)
        )

        for view, expected in inventory_by_view.items():

            for field in (

                "Rows",

                "Columns",

                "Cells",

                "NULLs"
            ):

                check(

                    "Numerical inventory consistency: "

                    + view + " " + field,

                    expected[field],

                    numerical_by_view[view][field]
                )

        check(

            "Registered monetary precision certification",

            True,

            numerical_summary[

                "Registered_Monetary_Precision_Certified"
            ]
        )

        check(

            "Registered aggregation certification",

            True,

            numerical_summary[

                "Registered_Aggregation_Certified"
            ]
        )

        check(

            "Authenticated independent reconciliation cells",

            EXPECTED_AGGREGATION_CELLS,

            numerical_summary[

                "Independent_Reconciliation_Cells"
            ]
        )

        numerical_certificate = {

            "Evidence_Run_ID":
                NUMERICAL_RUN_ID,

            "Evidence_SHA256":
                NUMERICAL_SUMMARY_SHA,

            "Registered_Numerical_Fields":
                len(numerical_fields),

            "Registered_Numerical_Positions":
                EXPECTED_NUMERICAL_POSITIONS,

            "Registered_Numerical_NULLs":
                EXPECTED_NUMERICAL_NULLS,

            "Monetary_Scale":
                100,

            "Percentage_Scale":
                1000,

            "Independent_Aggregation_Views":
                len(numerical_aggregation),

            "Independent_Aggregation_Cells":
                EXPECTED_AGGREGATION_CELLS,

            "Registered_Monetary_Precision_Certified":
                True,

            "Registered_Aggregation_Certified":
                True,

            "Numerical_Evidence_Authenticated":
                True,

            "Source_Numerical_Recalculation_By_Script_48":
                False,

            "Export_Numerical_Values_Revalidated":
                True,

            "Currency_Confirmed":
                False,

            "Monetary_Unit_Confirmed":
                False
        }

        write_json(

            ARCHIVE
            / "1016_payroll_numerical_certification.json",

            numerical_certificate
        )

        # ====================================================
        # PHASE 10: GOVERNANCE CERTIFICATION
        # ====================================================

        phase(
            "10. Confidentiality and governance"
        )

        previous_governance = read_json(

            EXPORT_EVIDENCE
            / "1007_payroll_export_governance.json"
        )

        check(

            "Historical governance rules",

            23,

            len(previous_governance)
        )

        check(

            "Historical established governance conditions",

            5,

            sum(

                row["Status"] is True

                for row in previous_governance
            )
        )

        check(

            "Historical unapproved governance conditions",

            18,

            sum(

                row["Status"] is False

                for row in previous_governance
            )
        )

        governance = [

            dict(row)

            for row in previous_governance
        ]

        governance.extend([

            {

                "Rule":
                    "Historical certification chain authenticated",

                "Status":
                    True
            },

            {

                "Rule":
                    "Physical payroll export fingerprints verified",

                "Status":
                    True
            },

            {

                "Rule":
                    "Independent export cell validation passed",

                "Status":
                    True
            },

            {

                "Rule":
                    "Analytical grain integrity verified",

                "Status":
                    True
            },

            {

                "Rule":
                    "Enterprise database continuity verified",

                "Status":
                    True
            },

            {

                "Rule":
                    "Controlled enterprise integration technically ready",

                "Status":
                    True
            },

            {

                "Rule":
                    "Unrestricted enterprise integration approved",

                "Status":
                    False
            },

            {

                "Rule":
                    "Payroll business KPIs certified",

                "Status":
                    False
            }
        ])

        check(

            "Consolidated governance rules",

            31,

            len(governance)
        )

        unresolved_fields = (

            "Operating_System_Permissions_Verified",

            "Anonymization_Certified",

            "Currency_Confirmed",

            "Monetary_Unit_Confirmed",

            "Actual_Payment_Amount_Certified",

            "Payroll_To_Finance_Reconciled",

            "Payroll_Rounding_Policy_Approved",

            "Overtime_Policy_Approved",

            "Commission_Payroll_Overlap_Resolved",

            "Historical_Commission_Algorithm_Confirmed",

            "Historical_Payroll_Completeness_Confirmed",

            "Monthly_Accounting_Basis_Approved",

            "Statutory_Payroll_Compliance_Certified",

            "Business_Approval_Completed",

            "Public_Release_Approved"
        )

        for field in unresolved_fields:

            check(

                "Unresolved governance preserved: "
                + field,

                False,

                export_summary[field]
            )

        check(

            "Business KPIs certified",

            0,

            export_summary[
                "Business_KPIs_Certified"
            ]
        )

        # ====================================================
        # PHASE 11: FINAL PRESERVATION VERIFICATION
        # ====================================================

        phase(
            "11. Final database and file preservation"
        )

        conn.close()

        conn = None

        for path, expected in database_before.items():

            actual = sha256(path)

            database_preservation.append({

                "Database":
                    str(path),

                "Before_SHA256":
                    expected,

                "After_SHA256":
                    actual,

                "Unchanged":
                    actual == expected
            })

            check(

                "Final database fingerprint: "
                + path.name,

                expected,

                actual
            )

            check(

                "Final database sidecars: "
                + path.name,

                [],

                sidecars(path)
            )

        check(

            "All protected databases assessed",

            EXPECTED_DATABASES,

            len(database_preservation)
        )

        for path, expected in protected_files.items():

            actual = sha256(path)

            file_preservation.append({

                "File":
                    str(path),

                "Before_SHA256":
                    expected,

                "After_SHA256":
                    actual,

                "Unchanged":
                    actual == expected,

                "Category":

                    "HISTORICAL_EVIDENCE"

                    if path in historical_evidence

                    else "PUBLISHED_EXPORT_OR_METADATA"
            })

            check(

                "Protected file unchanged: "
                + path.name,

                expected,

                actual
            )

        check(

            "All protected files assessed",

            len(protected_files),

            len(file_preservation)
        )

        # ====================================================
        # PHASE 12: FINAL CERTIFICATE PREPARATION
        # ====================================================

        phase(
            "12. Final technical certificate preparation"
        )

        check(

            "All controls passed before certification",

            0,

            sum(

                row["Status"] != "PASS"

                for row in controls
            )
        )

        STAGING.mkdir(

            parents=True,

            exist_ok=False
        )

        certificate = {

            "Certificate_ID":

                "EBHI-PAYROLL-TECH-"

                + RUN_ID,

            "Run_ID":
                RUN_ID,

            "Script":
                "48",

            "Version":
                VERSION,

            "Department":
                "Payroll",

            "Certification_Type":
                "FINAL_TECHNICAL_CERTIFICATION",

            "Certification_Status":
                "PASS",

            "Classification":
                CLASSIFICATION,

            "Issued_At":
                datetime.now().isoformat(),

            "Production_SHA256":
                PRODUCTION_SHA,

            "Historical_Export_Run_ID":
                EXPORT_RUN_ID,

            "Historical_Export_Summary_SHA256":
                EXPORT_SUMMARY_SHA,

            "Historical_Numerical_Run_ID":
                NUMERICAL_RUN_ID,

            "Historical_Numerical_Summary_SHA256":
                NUMERICAL_SUMMARY_SHA,

            "Historical_Promotion_Run_ID":
                PROMOTION_RUN_ID,

            "Historical_Promotion_Summary_SHA256":
                PROMOTION_SUMMARY_SHA,

            "Analytical_Datasets":
                EXPECTED_DATASETS,

            "Analytical_Columns":
                EXPECTED_COLUMNS,

            "Records_Per_Format":
                EXPECTED_ROWS,

            "Cells_Per_Format":
                EXPECTED_CELLS,

            "Physical_Export_Files":
                EXPECTED_FILES,

            "Independent_Export_Cell_Comparisons":
                EXPECTED_COMPARISONS,

            "Export_Cell_Differences":
                0,

            "NULLs_Per_Format":
                EXPECTED_NULLS,

            "Null_Analytical_Keys":
                0,

            "Duplicate_Analytical_Keys":
                0,

            "Registered_Numerical_Fields":
                EXPECTED_NUMERICAL_FIELDS,

            "Registered_Monetary_Precision_Certified":
                True,

            "Registered_Aggregation_Certified":
                True,

            "Enterprise_Tables":
                EXPECTED_TABLES,

            "Enterprise_Source_And_Audit_Records":
                EXPECTED_SOURCE_ROWS,

            "Enterprise_SQL_Views":
                EXPECTED_ENTERPRISE_VIEWS,

            "Enterprise_Analytical_Rows_Accepted_Baseline":
                EXPECTED_ENTERPRISE_ROWS,

            "Enterprise_Analytical_Cells_Accepted_Baseline":
                EXPECTED_ENTERPRISE_CELLS,

            "Nonpayroll_Regression_Repeated":
                False,

            "Protected_Databases":
                EXPECTED_DATABASES,

            "All_Databases_Unchanged":
                True,

            "Protected_Files":
                len(protected_files),

            "All_Protected_Files_Unchanged":
                True,

            "Source_Data_Modifications":
                0,

            "SQL_View_Modifications":
                0,

            "New_Foreign_Keys":
                0,

            "New_Employee_Level_Exports":
                0,

            "Business_KPIs_Certified":
                0,

            "Business_Approval_Completed":
                False,

            "Statutory_Compliance_Certified":
                False,

            "Public_Release_Approved":
                False,

            "Anonymization_Certified":
                False,

            "Operating_System_Permissions_Verified":
                False,

            "Controlled_Enterprise_Integration_Ready":
                True,

            "Controlled_Semantic_Model_Ready":
                True,

            "Unrestricted_Semantic_Model_Approved":
                False,

            "Final_Payroll_Technical_Certification_Passed":
                True,

            "Ready_For_Service_Management_Source_Assessment":
                True,

            "Ready_For_Script_49A":
                True,

            "Limitations": [

                "Technical certification only.",

                "All payroll datasets remain restricted.",

                "Currency and monetary units are unconfirmed.",

                "Actual payment amounts are not certified.",

                "Payroll-to-finance reconciliation is pending.",

                "Overtime and rounding policies remain unapproved.",

                "Historical commission logic remains unconfirmed.",

                "Commission overlap remains unresolved.",

                "Statutory compliance is not certified.",

                "Operating system access permissions are unverified.",

                "Public release is prohibited.",

                "Historical numerical evidence was authenticated "
                "rather than fully recalculated from raw sources.",

                "Non-payroll view cell regression was not repeated; "
                "continuity relies on the accepted production "
                "fingerprint and current schema verification."
            ]
        }

        certificate_path = (

            STAGING

            / "payroll_technical_certificate.json"
        )

        write_json(

            certificate_path,

            certificate
        )

        write_json(

            STAGING
            / "payroll_certified_dataset_registry.json",

            dataset_results
        )

        write_csv(

            STAGING
            / "payroll_certified_column_schema.csv",

            schema_results
        )

        write_json(

            STAGING
            / "payroll_certification_governance.json",

            governance
        )

        certification_notice = """

FINAL PAYROLL TECHNICAL CERTIFICATION

Classification: RESTRICTED_PAYROLL

This certification establishes technical integrity of the
registered payroll analytical datasets.

It does not establish statutory compliance, business approval,
currency confirmation, actual payment verification, payroll
policy approval or authorization for public disclosure.

All payroll datasets remain restricted.

Do not publish employee-level compensation data, restricted
payroll exports or database backups to GitHub.

Controlled enterprise integration is technically ready,
subject to appropriate confidentiality and access controls.

Operating system access permissions have not been verified.

The final certificate is valid only when the accompanying
Script 48 execution summary confirms successful completion.

"""

        (

            STAGING
            / "CERTIFICATION_NOTICE.txt"

        ).write_text(

            certification_notice.strip() + "\n",

            encoding="utf-8"
        )

        certification_files = []

        for path in sorted(
            STAGING.iterdir()
        ):

            if path.is_file():

                certification_files.append({

                    "File":
                        path.name,

                    "Bytes":
                        path.stat().st_size,

                    "SHA256":
                        sha256(path)
                })

        certification_manifest = {

            "Run_ID":
                RUN_ID,

            "Script":
                "48",

            "Classification":
                CLASSIFICATION,

            "Production_SHA256":
                PRODUCTION_SHA,

            "Source_Export_Manifest_SHA256":
                MANIFEST_SHA,

            "Files":
                certification_files
        }

        write_json(

            STAGING
            / "certification_manifest.json",

            certification_manifest
        )

        check(

            "Certification supporting files",

            5,

            len(certification_files)
        )

        for row in certification_files:

            check(

                "Staged certificate fingerprint: "
                + row["File"],

                row["SHA256"],

                sha256(

                    STAGING / row["File"]
                )
            )

        certificate_sha = sha256(
            certificate_path
        )

        certification_manifest_sha = sha256(

            STAGING
            / "certification_manifest.json"
        )

        check(

            "Final publication destination unused",

            False,

            PUBLISHED.exists()
        )

        STAGING.rename(PUBLISHED)

        published = True

        for row in certification_files:

            check(

                "Published certificate fingerprint: "
                + row["File"],

                row["SHA256"],

                sha256(

                    PUBLISHED / row["File"]
                )
            )

        check(

            "Published certification manifest fingerprint",

            certification_manifest_sha,

            sha256(

                PUBLISHED
                / "certification_manifest.json"
            )
        )

        check(

            "Certification staging removed",

            False,

            STAGING.exists()
        )

        event(

            "Final payroll technical certificate "
            "published successfully."
        )

    except Exception as exc:

        error = (

            f"{type(exc).__name__}: {exc}"
        )

        event(error)

    finally:

        if conn is not None:

            conn.close()

        current_phase = "Final protection"

        # ----------------------------------------------------
        # Recheck database preservation on success or failure.
        # ----------------------------------------------------

        database_preservation = []

        for path, expected in database_before.items():

            try:

                actual = sha256(path)

                database_preservation.append({

                    "Database":
                        str(path),

                    "Before_SHA256":
                        expected,

                    "After_SHA256":
                        actual,

                    "Unchanged":
                        actual == expected
                })

                check(

                    "Exit database fingerprint: "
                    + path.name,

                    expected,

                    actual
                )

                check(

                    "Exit database sidecars: "
                    + path.name,

                    [],

                    sidecars(path)
                )

            except Exception as exc:

                error = (

                    (error + "; " if error else "")

                    + str(exc)
                )

        file_preservation = []

        for path, expected in protected_files.items():

            try:

                actual = sha256(path)

                file_preservation.append({

                    "File":
                        str(path),

                    "Before_SHA256":
                        expected,

                    "After_SHA256":
                        actual,

                    "Unchanged":
                        actual == expected,

                    "Category":

                        "HISTORICAL_EVIDENCE"

                        if path in historical_evidence

                        else "PUBLISHED_EXPORT_OR_METADATA"
                })

                check(

                    "Exit protected file fingerprint: "
                    + path.name,

                    expected,

                    actual
                )

            except Exception as exc:

                error = (

                    (error + "; " if error else "")

                    + str(exc)
                )

        # If final preservation fails after publication,
        # move the certificate into an unaccepted directory.

        if error is not None and published:

            try:

                quarantine = (

                    CERTIFICATION_ROOT

                    / ("_unaccepted_" + RUN_ID)
                )

                PUBLISHED.rename(quarantine)

                published = False

                event(

                    "Certificate moved to unaccepted "
                    "directory following final control failure."
                )

            except Exception as exc:

                error += (

                    "; Certificate quarantine failed: "

                    + str(exc)
                )

        if lock_fd is not None:

            try:

                os.close(lock_fd)

                LOCK.unlink()

            except Exception as exc:

                error = (

                    (error + "; " if error else "")

                    + str(exc)
                )

    # ========================================================
    # 6. FINAL ACCEPTANCE DECISION
    # ========================================================

    failed_controls = sum(

        row["Status"] != "PASS"

        for row in controls
    )

    all_databases_unchanged = (

        len(database_preservation)
        == EXPECTED_DATABASES

        and all(

            row["Unchanged"]

            for row in database_preservation
        )
    )

    all_files_unchanged = (

        bool(protected_files)

        and len(file_preservation)
        == len(protected_files)

        and all(

            row["Unchanged"]

            for row in file_preservation
        )
    )

    total_comparisons = sum(

        row["CSV_Cells_Compared"]

        + row["JSONL_Cells_Compared"]

        for row in dataset_results
    )

    total_differences = sum(

        row["CSV_Differences"]

        + row["JSONL_Differences"]

        + row["CSV_Serialization_Differences"]

        for row in dataset_results
    )

    passed = (

        error is None

        and failed_controls == 0

        and published

        and all_databases_unchanged

        and all_files_unchanged

        and len(dataset_results)
        == EXPECTED_DATASETS

        and len(schema_results)
        == EXPECTED_COLUMNS

        and len(manifest_results)
        == EXPECTED_FILES

        and total_comparisons
        == EXPECTED_COMPARISONS

        and total_differences == 0
    )

    # ========================================================
    # 7. FINAL SUPPORTING REPORTS
    # ========================================================

    report_data = {

        "1011_payroll_final_evidence.json": [

            {

                "File":
                    str(path),

                "SHA256":
                    fingerprint
            }

            for path, fingerprint in
            historical_evidence.items()
        ],

        "1012_payroll_final_dataset_certification.json":
            dataset_results,

        "1013_payroll_final_column_certification.json":
            schema_results,

        "1014_payroll_final_export_manifest.json":
            manifest_results,

        "1015_payroll_final_enterprise_continuity.json":
            enterprise_results,

        "1017_payroll_final_database_preservation.json":
            database_preservation,

        "1018_payroll_final_file_preservation.json":
            file_preservation,

        "1019_payroll_final_governance.json":
            governance,

        "1020_payroll_final_controls.json":
            controls,

        "1021_payroll_final_events.json":
            events
    }

    for name, records in report_data.items():

        write_json(

            ARCHIVE / name,

            records
        )

    report_names = list(
        report_data
    )

    numerical_report = (

        ARCHIVE
        / "1016_payroll_numerical_certification.json"
    )

    if numerical_report.is_file():

        report_names.append(
            numerical_report.name
        )

    # ========================================================
    # 8. FINAL CERTIFICATION SUMMARY
    # ========================================================

    summary = {

        "Run_ID":
            RUN_ID,

        "Script":
            "48",

        "Version":
            VERSION,

        "Previous_Run_ID":
            EXPORT_RUN_ID,

        "Previous_Summary_SHA256":
            EXPORT_SUMMARY_SHA,

        "Production_SHA256":
            PRODUCTION_SHA,

        "Controls_Assessed":
            len(controls),

        "Controls_Passed":

            sum(

                row["Status"] == "PASS"

                for row in controls
            ),

        "Controls_Failed":
            failed_controls,

        "Historical_Evidence_Files":
            len(historical_evidence),

        "Datasets_Certified":
            len(dataset_results),

        "Analytical_Columns_Certified":
            len(schema_results),

        "Records_Per_Format":

            sum(

                row["Rows"]

                for row in dataset_results
            ),

        "Physical_Export_Files_Verified":
            len(manifest_results),

        "CSV_Files_Verified":

            sum(

                row["Format"] == "CSV"

                for row in manifest_results
            ),

        "JSONL_Files_Verified":

            sum(

                row["Format"] == "JSONL"

                for row in manifest_results
            ),

        "CSV_Cell_Comparisons":

            sum(

                row["CSV_Cells_Compared"]

                for row in dataset_results
            ),

        "JSONL_Cell_Comparisons":

            sum(

                row["JSONL_Cells_Compared"]

                for row in dataset_results
            ),

        "Total_Export_Cell_Comparisons":
            total_comparisons,

        "CSV_Cell_Differences":

            sum(

                row["CSV_Differences"]

                for row in dataset_results
            ),

        "JSONL_Cell_Differences":

            sum(

                row["JSONL_Differences"]

                for row in dataset_results
            ),

        "CSV_Serialization_Differences":

            sum(

                row["CSV_Serialization_Differences"]

                for row in dataset_results
            ),

        "Source_NULLs":

            sum(

                row["Source_NULLs"]

                for row in dataset_results
            ),

        "CSV_NULLs":

            sum(

                row["CSV_NULLs"]

                for row in dataset_results
            ),

        "JSONL_NULLs":

            sum(

                row["JSONL_NULLs"]

                for row in dataset_results
            ),

        "Source_Null_Keys":

            sum(

                row["Source_Null_Keys"]

                for row in dataset_results
            ),

        "Export_Null_Keys":

            sum(

                row["CSV_Null_Keys"]

                + row["JSONL_Null_Keys"]

                for row in dataset_results
            ),

        "Source_Duplicate_Keys":

            sum(

                row["Source_Duplicate_Keys"]

                for row in dataset_results
            ),

        "Export_Duplicate_Keys":

            sum(

                row["CSV_Duplicate_Keys"]

                + row["JSONL_Duplicate_Keys"]

                for row in dataset_results
            ),

        "Formula_Like_Text_Cells":

            sum(

                row["Formula_Like_Text_Cells"]

                for row in dataset_results
            ),

        "Restricted_Datasets":

            sum(

                row["Classification"]
                == CLASSIFICATION

                for row in dataset_results
            ),

        "Registered_Numerical_Fields_Certified":

            EXPECTED_NUMERICAL_FIELDS

            if numerical_report.is_file()

            else 0,

        "Registered_Monetary_Precision_Certified":
            passed,

        "Registered_Aggregation_Certified":
            passed,

        "Enterprise_Tables":

            sum(

                row["Type"] == "TABLE"

                for row in enterprise_results
            ),

        "Enterprise_Source_And_Audit_Records":

            sum(

                row["Rows"]

                for row in enterprise_results

                if row["Type"] == "TABLE"
            ),

        "Enterprise_SQL_Views":

            sum(

                row["Type"] == "VIEW"

                for row in enterprise_results
            ),

        "Enterprise_Analytical_Rows_Accepted_Baseline":

            sum(

                row["Rows"]

                for row in enterprise_results

                if row["Type"] == "VIEW"
            ),

        "Enterprise_Analytical_Cells_Accepted_Baseline":

            sum(

                row["Cells"]

                for row in enterprise_results

                if row["Type"] == "VIEW"
            ),

        "Nonpayroll_Regression_Repeated":
            False,

        "Protected_Databases":
            len(database_preservation),

        "All_Databases_Unchanged":
            all_databases_unchanged,

        "Protected_Files":
            len(file_preservation),

        "All_Protected_Files_Unchanged":
            all_files_unchanged,

        "Governance_Rules":
            len(governance),

        "Source_Data_Modifications":
            0,

        "SQL_View_Modifications":
            0,

        "New_Foreign_Keys":
            0,

        "New_Employee_Level_Exports":
            0,

        "Operating_System_Permissions_Verified":
            False,

        "Anonymization_Certified":
            False,

        "Currency_Confirmed":
            False,

        "Monetary_Unit_Confirmed":
            False,

        "Actual_Payment_Amount_Certified":
            False,

        "Payroll_To_Finance_Reconciled":
            False,

        "Payroll_Rounding_Policy_Approved":
            False,

        "Overtime_Policy_Approved":
            False,

        "Commission_Payroll_Overlap_Resolved":
            False,

        "Historical_Commission_Algorithm_Confirmed":
            False,

        "Historical_Payroll_Completeness_Confirmed":
            False,

        "Monthly_Accounting_Basis_Approved":
            False,

        "Statutory_Payroll_Compliance_Certified":
            False,

        "Business_KPIs_Certified":
            0,

        "Business_Approval_Completed":
            False,

        "Public_Release_Approved":
            False,

        "Certificate_Published":
            published,

        "Final_Payroll_Technical_Certification_Passed":
            passed,

        "Ready_For_Controlled_Enterprise_Integration":
            passed,

        "Ready_For_Controlled_Semantic_Model":
            passed,

        "Ready_For_Service_Management_Source_Assessment":
            passed,

        "Ready_For_Script_49A":
            passed,

        "Execution_Error":
            error,

        "Execution_Time_Seconds":

            round(

                time.monotonic() - started,

                2
            ),

        "Archive":
            str(ARCHIVE),

        "Published_Certification_Directory":

            str(PUBLISHED)

            if published

            else None,

        "Certificate_SHA256":

            certificate_sha

            if passed

            else None,

        "Certification_Manifest_SHA256":

            certification_manifest_sha

            if passed

            else None,

        "Report_SHA256": {

            name: sha256(
                ARCHIVE / name
            )

            for name in report_names
        }
    }

    summary_path = (

        ARCHIVE
        / "1022_payroll_final_certification_summary.json"
    )

    write_json(

        summary_path,

        summary
    )

    # ========================================================
    # 9. TERMINAL COMPLETION REPORT
    # ========================================================

    print("\n" + "=" * 75)

    print(
        "FINAL PAYROLL TECHNICAL CERTIFICATION COMPLETION"
    )

    print("=" * 75)

    print(
        "Run ID:",
        RUN_ID
    )

    print(
        "Controls assessed:",
        summary["Controls_Assessed"]
    )

    print(
        "Controls passed:",
        summary["Controls_Passed"]
    )

    print(
        "Controls failed:",
        summary["Controls_Failed"]
    )

    print(
        "Historical evidence files:",
        summary["Historical_Evidence_Files"]
    )

    print(
        "Datasets certified:",
        summary["Datasets_Certified"]
    )

    print(
        "Analytical columns certified:",
        summary["Analytical_Columns_Certified"]
    )

    print(
        "Records per format:",
        summary["Records_Per_Format"]
    )

    print(
        "Physical export files verified:",
        summary["Physical_Export_Files_Verified"]
    )

    print(
        "Total independent export cell comparisons:",
        total_comparisons
    )

    print(
        "Total export differences:",
        total_differences
    )

    print(
        "Source NULLs:",
        summary["Source_NULLs"]
    )

    print(
        "CSV NULLs:",
        summary["CSV_NULLs"]
    )

    print(
        "JSONL NULLs:",
        summary["JSONL_NULLs"]
    )

    print(
        "Registered numerical fields certified:",
        summary[
            "Registered_Numerical_Fields_Certified"
        ]
    )

    print(
        "Registered monetary precision certified:",
        passed
    )

    print(
        "Registered aggregation certified:",
        passed
    )

    print(
        "Enterprise tables:",
        summary["Enterprise_Tables"]
    )

    print(
        "Enterprise source and audit records:",
        summary[
            "Enterprise_Source_And_Audit_Records"
        ]
    )

    print(
        "Enterprise SQL views:",
        summary["Enterprise_SQL_Views"]
    )

    print(
        "Protected databases:",
        summary["Protected_Databases"]
    )

    print(
        "All databases unchanged:",
        all_databases_unchanged
    )

    print(
        "Protected files:",
        summary["Protected_Files"]
    )

    print(
        "All protected files unchanged:",
        all_files_unchanged
    )

    print(
        "Governance rules:",
        summary["Governance_Rules"]
    )

    print(
        "Business KPIs certified:",
        0
    )

    print(
        "Public release approved:",
        False
    )

    print(
        "Final payroll technical certification passed:",
        passed
    )

    print(
        "Ready for controlled enterprise integration:",
        passed
    )

    print(
        "Ready for Script 49A:",
        passed
    )

    print(
        "Execution time:",
        summary["Execution_Time_Seconds"],
        "seconds"
    )

    print(
        "Execution error:",
        error
    )

    print(
        "Archive:",
        ARCHIVE
    )

    print(
        "Published certification directory:",
        summary[
            "Published_Certification_Directory"
        ]
    )

    print(
        "Certificate SHA256:",
        summary["Certificate_SHA256"]
    )

    print(
        "Certification manifest SHA256:",
        summary[
            "Certification_Manifest_SHA256"
        ]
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

        sha256(summary_path)
    )

    print("=" * 75)

    return 0 if passed else 1

# ============================================================
# 10. SCRIPT ENTRY POINT
# ============================================================

if __name__ == "__main__":

    raise SystemExit(main())
