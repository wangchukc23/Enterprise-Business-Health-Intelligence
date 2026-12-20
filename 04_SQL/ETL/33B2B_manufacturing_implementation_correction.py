"""
Enterprise Business Health Intelligence
=======================================

Script 33B2B
Manufacturing SQL Implementation Correction

Purpose
-------
Upgrade Script 33B2 from Version 2.0 to Version 2.1
using the successful Script 33B2A diagnostic.

The correction:
1. Verifies diagnostic evidence.
2. Verifies the certified SQL package.
3. Preserves all operational databases.
4. Introduces strict SQL token comparison.
5. Retains exact comparison for existing schema.
6. Adds diagnostic certificate traceability.
7. Compiles the complete corrected implementation.
8. Archives the previous implementation.
9. Publishes the corrected Python script.

No database writes are performed.
"""

# ============================================================
# 1. IMPORT LIBRARIES
# ============================================================

import ast
import csv
import hashlib
import json
import os
import re
import shutil
import sqlite3
import sys
import traceback

from contextlib import closing
from datetime import datetime
from pathlib import Path


# ============================================================
# 2. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project"
    r"\Enterprise_Business_Health_Intelligence"
)

SQL_DIR = ROOT / "04_SQL"

ETL_DIR = SQL_DIR / "ETL"

VALIDATION_DIR = SQL_DIR / "Validation"

DATABASE_DIR = SQL_DIR / "Database"

DEVELOPMENT_DIR = DATABASE_DIR / "Development"

BACKUP_DIR = DATABASE_DIR / "Backups"

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

PREFLIGHT_RUN_ID = "20261211_185756_713775"

FAILED_RUN_ID = "20261211_191002_210017"

DIAGNOSTIC_RUN_ID = "20261211_191643_330097"

EXPECTED_PACKAGE_HASH = (
    "156CF2414B00696A1682A2E754042909"
    "363E870C33119277560F9E4F34629B28"
)

EXPECTED_VIEWS = 24

EXPECTED_ROWS = 444252

EXPECTED_CELLS = 5401444

TARGET_SCRIPT = (
    ETL_DIR
    / "33B2_manufacturing_sql_view_implementation.py"
)

DIAGNOSTIC_ARCHIVE = (
    BACKUP_DIR
    / "Manufacturing_SQL_Definition_Diagnostic_Runs"
    / DIAGNOSTIC_RUN_ID
)

DIAGNOSTIC_CERTIFICATE = (
    DIAGNOSTIC_ARCHIVE
    / "586_manufacturing_sql_diagnostic_certificate.json"
)

DIAGNOSTIC_DEFINITIONS = (
    DIAGNOSTIC_ARCHIVE
    / "581_manufacturing_sql_definition_comparison.csv"
)

DIAGNOSTIC_OUTPUTS = (
    DIAGNOSTIC_ARCHIVE
    / "582_manufacturing_sql_output_comparison.csv"
)

DIAGNOSTIC_PRESERVATION = (
    DIAGNOSTIC_ARCHIVE
    / "583_manufacturing_diagnostic_preservation.csv"
)

DIAGNOSTIC_SUMMARY = (
    DIAGNOSTIC_ARCHIVE
    / "585_manufacturing_sql_diagnostic_summary.txt"
)

SQL_PACKAGE = (
    VALIDATION_DIR
    / "552_manufacturing_sql_view_package.sql"
)

PREFLIGHT_CERTIFICATE = (
    VALIDATION_DIR
    / "565_manufacturing_sql_preflight_certificate.json"
)

PREFLIGHT_DB = (
    BACKUP_DIR
    / "Manufacturing_SQL_Preflight_Runs"
    / PREFLIGHT_RUN_ID
    / "manufacturing_preflight_test.db"
)

FAILED_CANDIDATE = (
    BACKUP_DIR
    / "Manufacturing_SQL_Implementation_Runs"
    / FAILED_RUN_ID
    / "manufacturing_implementation_candidate.db"
)

RUN_ARCHIVE = (
    BACKUP_DIR
    / "Manufacturing_SQL_Implementation_Correction_Runs"
    / RUN_ID
)

ORIGINAL_SCRIPT_BACKUP = (
    RUN_ARCHIVE
    / "33B2_version_2_0_original.py"
)

CORRECTED_SCRIPT = (
    RUN_ARCHIVE
    / "33B2_version_2_1_corrected.py"
)

TEMP_SCRIPT = (
    ETL_DIR
    / f"33B2_correction_{RUN_ID}.tmp"
)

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

    "Successful Preflight":
        PREFLIGHT_DB,

    "Failed Implementation Candidate":
        FAILED_CANDIDATE
}


# ============================================================
# 3. EXECUTION STATE
# ============================================================

CONTROLS = []

HASHES_BEFORE = {}

HASHES_AFTER = {}

EVIDENCE_HASHES = {}

CORRECTION_PUBLISHED = False

ORIGINAL_SCRIPT_HASH = None

CORRECTED_SCRIPT_HASH = None

FAILURE_MESSAGE = ""


# ============================================================
# 4. GENERAL UTILITIES
# ============================================================

def require(condition, description):

    passed = bool(condition)

    CONTROLS.append({

        "Run_ID": RUN_ID,

        "Control_ID":
            f"CTRL-{len(CONTROLS) + 1:04d}",

        "Control": description,

        "Status":
            "PASS" if passed else "FAIL"
    })

    print(
        f"{'PASS' if passed else 'FAIL'}: "
        f"{description}",
        flush=True
    )

    if not passed:

        raise RuntimeError(description)


def heading(title):

    print("\n" + "=" * 78)

    print(title)

    print("=" * 78)


def sha256(path):

    digest = hashlib.sha256()

    with Path(path).open("rb") as file:

        for block in iter(

            lambda: file.read(8 * 1024 * 1024),

            b""
        ):

            digest.update(block)

    return digest.hexdigest().upper()


def read_json(path):

    with Path(path).open(

        "r",

        encoding="utf-8-sig"
    ) as file:

        return json.load(file)


def read_csv(path):

    with Path(path).open(

        "r",

        encoding="utf-8-sig",

        newline=""
    ) as file:

        return list(csv.DictReader(file))


def write_json(path, data):

    Path(path).write_text(

        json.dumps(

            data,

            indent=4,

            ensure_ascii=False,

            default=str
        ),

        encoding="utf-8"
    )


def write_csv(path, rows):

    if not rows:

        return

    with Path(path).open(

        "w",

        encoding="utf-8-sig",

        newline=""
    ) as file:

        writer = csv.DictWriter(

            file,

            fieldnames=list(rows[0])
        )

        writer.writeheader()

        writer.writerows(rows)


def no_sidecars(path):

    return not any(

        Path(str(path) + suffix).exists()

        for suffix in (

            "-wal",

            "-shm",

            "-journal"
        )
    )


def connect_readonly(path):

    connection = sqlite3.connect(

        Path(path).resolve().as_uri()
        + "?mode=ro",

        uri=True,

        timeout=30
    )

    connection.execute(
        "PRAGMA query_only = ON"
    )

    return connection


def replace_once(
    source,
    old,
    new,
    description
):

    count = source.count(old)

    require(

        count == 1,

        f"{description}: exactly one replacement target"
    )

    return source.replace(

        old,

        new,

        1
    )


def replace_regex_once(
    source,
    pattern,
    replacement,
    description
):

    matches = list(

        re.finditer(

            pattern,

            source,

            flags=re.MULTILINE
        )
    )

    require(

        len(matches) == 1,

        f"{description}: unique replacement target"
    )

    match = matches[0]

    return (

        source[:match.start()]

        + replacement

        + source[match.end():]
    )


# ============================================================
# 5. SQL TOKEN COMPARISON
# ============================================================

TOKEN_PATTERN = re.compile(

    r"""
      (?P<SPACE>\s+)
    | (?P<LINE_COMMENT>--[^\r\n]*)
    | (?P<BLOCK_COMMENT>/\*[\s\S]*?\*/)
    | (?P<STRING>'(?:''|[^'])*')
    | (?P<QUOTED>"(?:""|[^"])*")
    | (?P<BRACKET>\[[^\]]*\])
    | (?P<BACKTICK>`(?:``|[^`])*`)
    | (?P<WORD>[A-Za-z_][A-Za-z0-9_$]*)
    | (?P<NUMBER>
        (?:\d+(?:\.\d*)?|\.\d+)
        (?:[Ee][+-]?\d+)?
      )
    | (?P<OPERATOR>
        ->>|->|>=|<=|<>|!=|==|\|\||<<|>>
      )
    | (?P<OTHER>.)
    """,

    flags=re.VERBOSE | re.DOTALL
)


def sql_definition_tokens(sql):

    if not isinstance(sql, str):

        raise TypeError(
            "SQL definition must be text"
        )

    tokens = []

    for match in TOKEN_PATTERN.finditer(sql):

        kind = match.lastgroup

        value = match.group()

        if kind in {

            "SPACE",

            "LINE_COMMENT",

            "BLOCK_COMMENT"
        }:

            continue

        tokens.append(
            (kind, value)
        )

    if tokens and tokens[-1][1] == ";":

        tokens.pop()

    return tuple(tokens)


def equivalent_sql(left, right):

    return (

        sql_definition_tokens(left)

        == sql_definition_tokens(right)
    )


# ============================================================
# 6. PREREQUISITE VALIDATION
# ============================================================

def validate_prerequisites():

    global ORIGINAL_SCRIPT_HASH

    heading("PREREQUISITE VALIDATION")

    require(

        ROOT.is_dir(),

        "Project root exists"
    )

    required_files = [

        TARGET_SCRIPT,

        DIAGNOSTIC_CERTIFICATE,

        DIAGNOSTIC_DEFINITIONS,

        DIAGNOSTIC_OUTPUTS,

        DIAGNOSTIC_PRESERVATION,

        DIAGNOSTIC_SUMMARY,

        SQL_PACKAGE,

        PREFLIGHT_CERTIFICATE
    ]

    for path in required_files:

        require(

            path.is_file(),

            f"Required file available: {path.name}"
        )

    ORIGINAL_SCRIPT_HASH = sha256(
        TARGET_SCRIPT
    )

    for path in required_files:

        if path != TARGET_SCRIPT:

            EVIDENCE_HASHES[
                str(path.resolve())
            ] = sha256(path)

    for name, path in DATABASES.items():

        require(

            path.is_file(),

            f"{name}: database available"
        )

        require(

            no_sidecars(path),

            f"{name}: no SQLite sidecars"
        )

        HASHES_BEFORE[name] = sha256(path)

    require(

        sha256(SQL_PACKAGE)
        == EXPECTED_PACKAGE_HASH,

        "Certified SQL package checksum verified"
    )

    preflight = read_json(
        PREFLIGHT_CERTIFICATE
    )

    require(

        preflight.get("Run_ID")
        == PREFLIGHT_RUN_ID,

        "Correct preflight certificate"
    )

    require(

        preflight.get(
            "Technical_Validation_Passed"
        ) is True,

        "Preflight technical validation passed"
    )

    require(

        preflight.get(
            "Ready_For_Script_33B2"
        ) is True,

        "Preflight approves Script 33B2"
    )

    require(

        str(

            preflight.get(
                "SQL_Package_SHA256",
                ""
            )

        ).upper()
        == EXPECTED_PACKAGE_HASH,

        "Preflight certificate confirms SQL package"
    )

    certified_hashes = preflight.get(
        "Database_SHA256_After",
        {}
    )

    for name in (

        "Production",

        "Finance Development",

        "Sales Development",

        "Procurement Development",

        "Manufacturing Development"
    ):

        require(

            HASHES_BEFORE[name]

            == str(
                certified_hashes.get(name, "")
            ).upper(),

            f"{name}: matches successful preflight"
        )

    require(

        not TEMP_SCRIPT.exists(),

        "No temporary script collision"
    )


# ============================================================
# 7. DIAGNOSTIC CERTIFICATE VERIFICATION
# ============================================================

def validate_diagnostic_certificate():

    heading("DIAGNOSTIC CERTIFICATE VERIFICATION")

    certificate = read_json(
        DIAGNOSTIC_CERTIFICATE
    )

    expected_values = {

        "Run_ID":
            DIAGNOSTIC_RUN_ID,

        "Previous_Preflight_Run_ID":
            PREFLIGHT_RUN_ID,

        "Failed_Implementation_Run_ID":
            FAILED_RUN_ID,

        "Diagnostic_Completed":
            True,

        "Manufacturing_Views_Assessed":
            EXPECTED_VIEWS,

        "Exact_SQL_Matches":
            0,

        "Formatting_Only_Differences":
            EXPECTED_VIEWS,

        "Unquoted_Token_Case_Differences":
            0,

        "SQL_Token_Differences_Requiring_Review":
            0,

        "Package_Preflight_Token_Differences":
            0,

        "Package_Candidate_Token_Differences":
            0,

        "Matching_View_Outputs":
            EXPECTED_VIEWS,

        "Mismatching_View_Outputs":
            0,

        "Manufacturing_Rows_Assessed":
            EXPECTED_ROWS,

        "Manufacturing_Cells_Assessed":
            EXPECTED_CELLS,

        "Formatting_Only_Explanation_Supported":
            True,

        "All_Input_Files_Preserved":
            True,

        "Database_Writes_Performed":
            False
    }

    for field, expected in expected_values.items():

        require(

            certificate.get(field)
            == expected,

            f"Diagnostic certificate: {field}"
        )

    before = certificate.get(
        "Input_SHA256_Before",
        {}
    )

    after = certificate.get(
        "Input_SHA256_After",
        {}
    )

    require(

        before == after,

        "Diagnostic input checksums agree"
    )

    for name, current_hash in (
        HASHES_BEFORE.items()
    ):

        require(

            current_hash
            == after.get(name),

            f"{name}: matches diagnostic certificate"
        )

    require(

        after.get("Certified SQL Package")
        == EXPECTED_PACKAGE_HASH,

        "Diagnostic certificate confirms SQL package"
    )

    definitions = read_csv(
        DIAGNOSTIC_DEFINITIONS
    )

    outputs = read_csv(
        DIAGNOSTIC_OUTPUTS
    )

    preservation = read_csv(
        DIAGNOSTIC_PRESERVATION
    )

    require(

        len(definitions) == EXPECTED_VIEWS,

        "24 diagnostic definition records"
    )

    require(

        len(outputs) == EXPECTED_VIEWS,

        "24 diagnostic output records"
    )

    require(

        len(preservation) == 8,

        "Eight diagnostic input preservation records"
    )

    definition_names = {

        row["View_Name"]

        for row in definitions
    }

    output_names = {

        row["View_Name"]

        for row in outputs
    }

    require(

        len(definition_names) == EXPECTED_VIEWS,

        "Diagnostic view names unique"
    )

    require(

        definition_names == output_names,

        "Diagnostic definition and output registers agree"
    )

    acceptable = {

        "EXACT_MATCH",

        "FORMATTING_OR_COMMENT_ONLY"
    }

    for row in definitions:

        name = row["View_Name"]

        require(

            row["Run_ID"] == DIAGNOSTIC_RUN_ID,

            f"{name}: correct diagnostic run"
        )

        for field in (

            "Preflight_Candidate_Comparison",

            "Package_Preflight_Comparison",

            "Package_Candidate_Comparison"
        ):

            require(

                row[field] in acceptable,

                f"{name}: {field}"
            )

    for row in outputs:

        name = row["View_Name"]

        require(

            row["Run_ID"] == DIAGNOSTIC_RUN_ID,

            f"{name}: correct output diagnostic run"
        )

        require(

            row["Status"] == "MATCH",

            f"{name}: matching diagnostic output"
        )

        for field in (

            "Column_Match",

            "Row_Count_Match",

            "Full_Content_Match"
        ):

            require(

                row[field].upper() == "TRUE",

                f"{name}: {field}"
            )

        require(

            row["Preflight_SHA256"]
            == row["Candidate_SHA256"],

            f"{name}: output fingerprints agree"
        )

    require(

        sum(

            int(row["Candidate_Rows"])

            for row in outputs
        )
        == EXPECTED_ROWS,

        "Diagnostic manufacturing row total"
    )

    require(

        sum(

            int(row["Candidate_Cells"])

            for row in outputs
        )
        == EXPECTED_CELLS,

        "Diagnostic manufacturing cell total"
    )

    for row in preservation:

        require(

            row["Run_ID"] == DIAGNOSTIC_RUN_ID,

            f"{row['Input']}: correct preservation run"
        )

        require(

            row["Unchanged"].upper() == "TRUE",

            f"{row['Input']}: preserved"
        )

        require(

            row["No_SQLite_Sidecars"].upper()
            == "TRUE",

            f"{row['Input']}: no sidecars"
        )

        require(

            row["SHA256_Before"]
            == row["SHA256_After"],

            f"{row['Input']}: matching checksums"
        )

        require(

            row["SHA256_After"]
            == after.get(row["Input"]),

            f"{row['Input']}: certificate continuity"
        )

    return definition_names


# ============================================================
# 8. RECONFIRM SQL TOKEN EQUIVALENCE
# ============================================================

def verify_archived_sql_definitions(
    expected_names
):

    heading("ARCHIVED SQL TOKEN VERIFICATION")

    with (

        closing(
            connect_readonly(PREFLIGHT_DB)
        ) as preflight,

        closing(
            connect_readonly(FAILED_CANDIDATE)
        ) as candidate
    ):

        query = """
        SELECT name, sql
        FROM sqlite_schema
        WHERE type = 'view'
          AND substr(name, 1, 7) = 'vw_mfg_'
        ORDER BY name
        """

        preflight_views = dict(
            preflight.execute(query)
        )

        candidate_views = dict(
            candidate.execute(query)
        )

        require(

            set(preflight_views)
            == expected_names,

            "Preflight manufacturing register verified"
        )

        require(

            set(candidate_views)
            == expected_names,

            "Candidate manufacturing register verified"
        )

        for name in sorted(expected_names):

            require(

                equivalent_sql(

                    preflight_views[name],

                    candidate_views[name]
                ),

                f"{name}: strict SQL token equality"
            )


# ============================================================
# 9. TOKEN COMPARISON SAFETY TESTS
# ============================================================

def test_token_comparison():

    heading("SQL TOKEN COMPARISON SAFETY TESTS")

    require(

        equivalent_sql(

            "SELECT A FROM T",

            "SELECT A\nFROM T;"
        ),

        "Whitespace differences accepted"
    )

    require(

        equivalent_sql(

            "SELECT A FROM T",

            "SELECT /* comment */ A FROM T"
        ),

        "Nonsemantic comments accepted"
    )

    require(

        not equivalent_sql(

            "SELECT 'A B' FROM T",

            "SELECT 'AB' FROM T"
        ),

        "String literal differences rejected"
    )

    require(

        not equivalent_sql(

            'SELECT "Column A" FROM T',

            'SELECT "ColumnA" FROM T'
        ),

        "Quoted identifier differences rejected"
    )

    require(

        not equivalent_sql(

            "SELECT A >= B FROM T",

            "SELECT A > B FROM T"
        ),

        "Comparison operator changes rejected"
    )

    require(

        not equivalent_sql(

            "SELECT A * 100 FROM T",

            "SELECT A * 1000 FROM T"
        ),

        "Numerical changes rejected"
    )

    require(

        not equivalent_sql(

            "SELECT SUM(A) FROM T",

            "SELECT AVG(A) FROM T"
        ),

        "Aggregation changes rejected"
    )

    require(

        not equivalent_sql(

            "SELECT A FROM T WHERE A = 1",

            "SELECT A FROM T WHERE A = 2"
        ),

        "Filter changes rejected"
    )

    require(

        not equivalent_sql(

            "SELECT A FROM T",

            "SELECT A FROM U"
        ),

        "Source table changes rejected"
    )

    require(

        not equivalent_sql(

            "SELECT A FROM T",

            "SELECT A FROM T; DROP TABLE T;"
        ),

        "Additional SQL statements rejected"
    )


# ============================================================
# 10. NEW IMPLEMENTATION FUNCTIONS
# ============================================================

# These functions are inserted into the complete
# Script 33B2 Version 2.1.

NEW_IMPLEMENTATION_FUNCTIONS = r'''

# ============================================================
# DIAGNOSTIC-CERTIFIED SQL DEFINITION COMPARISON
# ============================================================

SQL_DEFINITION_TOKEN_PATTERN = re.compile(

    r"""
      (?P<SPACE>\s+)
    | (?P<LINE_COMMENT>--[^\r\n]*)
    | (?P<BLOCK_COMMENT>/\*[\s\S]*?\*/)
    | (?P<STRING>'(?:''|[^'])*')
    | (?P<QUOTED>"(?:""|[^"])*")
    | (?P<BRACKET>\[[^\]]*\])
    | (?P<BACKTICK>`(?:``|[^`])*`)
    | (?P<WORD>[A-Za-z_][A-Za-z0-9_$]*)
    | (?P<NUMBER>
        (?:\d+(?:\.\d*)?|\.\d+)
        (?:[Ee][+-]?\d+)?
      )
    | (?P<OPERATOR>
        ->>|->|>=|<=|<>|!=|==|\|\||<<|>>
      )
    | (?P<OTHER>.)
    """,

    flags=re.VERBOSE | re.DOTALL
)


def manufacturing_sql_tokens(sql):

    if not isinstance(sql, str):

        raise TypeError(
            "SQL definition must be text"
        )

    tokens = []

    for match in (
        SQL_DEFINITION_TOKEN_PATTERN.finditer(sql)
    ):

        kind = match.lastgroup

        value = match.group()

        if kind in {

            "SPACE",

            "LINE_COMMENT",

            "BLOCK_COMMENT"
        }:

            continue

        tokens.append(
            (kind, value)
        )

    if tokens and tokens[-1][1] == ";":

        tokens.pop()

    return tuple(tokens)


def manufacturing_schema_equivalent(
    left,
    right
):

    if left is None or right is None:

        return False

    left_table, left_sql = left

    right_table, right_sql = right

    if left_table != right_table:

        return False

    if left_sql is None or right_sql is None:

        return False

    return (

        manufacturing_sql_tokens(left_sql)

        == manufacturing_sql_tokens(right_sql)
    )


def complete_schema_equivalent(
    candidate,
    preflight
):

    if set(candidate) != set(preflight):

        return False

    for key in candidate:

        object_type, object_name = key

        if (

            object_type == "view"

            and object_name in VIEW_REGISTER
        ):

            if not manufacturing_schema_equivalent(

                candidate[key],

                preflight[key]
            ):

                return False

        else:

            # Existing schema objects must remain
            # exactly identical.

            if candidate[key] != preflight[key]:

                return False

    return True


def validate_sql_definition_diagnostic():

    heading(
        "SQL DEFINITION DIAGNOSTIC VERIFICATION"
    )

    archive = (

        BACKUP_DIR

        / "Manufacturing_SQL_Definition_Diagnostic_Runs"

        / DIAGNOSTIC_RUN_ID
    )

    certificate_path = (

        archive

        / "586_manufacturing_sql_diagnostic_certificate.json"
    )

    require(

        certificate_path.is_file(),

        "Successful SQL definition diagnostic exists"
    )

    require(

        sha256(certificate_path)

        == DIAGNOSTIC_CERTIFICATE_SHA256,

        "Diagnostic certificate checksum verified"
    )

    certificate = read_json(
        certificate_path
    )

    expected = {

        "Run_ID":
            DIAGNOSTIC_RUN_ID,

        "Previous_Preflight_Run_ID":
            PREFLIGHT_RUN_ID,

        "Failed_Implementation_Run_ID":
            DIAGNOSTIC_FAILED_RUN_ID,

        "Diagnostic_Completed":
            True,

        "Manufacturing_Views_Assessed":
            EXPECTED_MFG_VIEWS,

        "Formatting_Only_Differences":
            EXPECTED_MFG_VIEWS,

        "Unquoted_Token_Case_Differences":
            0,

        "SQL_Token_Differences_Requiring_Review":
            0,

        "Package_Preflight_Token_Differences":
            0,

        "Package_Candidate_Token_Differences":
            0,

        "Matching_View_Outputs":
            EXPECTED_MFG_VIEWS,

        "Mismatching_View_Outputs":
            0,

        "Manufacturing_Rows_Assessed":
            EXPECTED_MFG_ROWS,

        "Manufacturing_Cells_Assessed":
            5401444,

        "Formatting_Only_Explanation_Supported":
            True,

        "All_Input_Files_Preserved":
            True,

        "Database_Writes_Performed":
            False
    }

    for field, value in expected.items():

        require(

            certificate.get(field) == value,

            f"Diagnostic certificate: {field}"
        )

    require(

        certificate.get("Input_SHA256_Before")

        == certificate.get("Input_SHA256_After"),

        "Diagnostic input preservation verified"
    )

    certified_hashes = certificate.get(

        "Input_SHA256_After",

        {}
    )

    for name, path in DATABASES.items():

        require(

            sha256(path)

            == certified_hashes.get(name),

            f"{name}: diagnostic database continuity"
        )

    require(

        sha256(PREFLIGHT_DB)

        == certified_hashes.get(
            "Successful Preflight"
        ),

        "Preflight database matches diagnostic"
    )

    require(

        certified_hashes.get(
            "Certified SQL Package"
        )

        == EXPECTED_PACKAGE_HASH,

        "Diagnostic SQL package continuity"
    )

    for reference, expected_hash in (
        DIAGNOSTIC_EVIDENCE_SHA256.items()
    ):

        path = Path(reference)

        require(

            path.is_file(),

            f"Diagnostic evidence exists: {path.name}"
        )

        require(

            sha256(path) == expected_hash,

            f"Diagnostic evidence preserved: {path.name}"
        )

        EVIDENCE_HASHES[
            str(path.resolve())
        ] = expected_hash

    METRICS.update({

        "SQL_Definition_Diagnostic_Run_ID":
            DIAGNOSTIC_RUN_ID,

        "SQL_Definition_Diagnostic_Verified":
            True,

        "Diagnostic_Formatting_Only_Differences":
            EXPECTED_MFG_VIEWS,

        "Diagnostic_Substantive_SQL_Differences":
            0,

        "Diagnostic_Matching_View_Outputs":
            EXPECTED_MFG_VIEWS,

        "Manufacturing_SQL_Comparison_Method":
            "Strict token equality; whitespace and comments ignored",

        "Existing_Schema_Comparison_Method":
            "Exact textual equality"
    })

    PREREQUISITES.append({

        "Run_ID": RUN_ID,

        "Prerequisite":
            "SQL definition diagnostic verification",

        "Previous_Run_ID":
            DIAGNOSTIC_RUN_ID,

        "Reference":
            str(certificate_path),

        "Status":
            "PASS"
    })

'''


# ============================================================
# 11. GENERATE COMPLETE CORRECTED SCRIPT
# ============================================================

def generate_corrected_script():

    global CORRECTED_SCRIPT_HASH

    heading("GENERATE COMPLETE SCRIPT 33B2 VERSION 2.1")

    original = TARGET_SCRIPT.read_text(
        encoding="utf-8-sig"
    )

    original_tree = ast.parse(original)

    functions_before = {

        node.name

        for node in original_tree.body

        if isinstance(
            node,
            ast.FunctionDef
        )
    }

    require(

        "validate_source_tables_and_schema"
        in functions_before,

        "Original schema validation function identified"
    )

    require(

        "install_certified_views"
        in functions_before,

        "Original SQL implementation function identified"
    )

    require(

        "validate_manufacturing_views"
        in functions_before,

        "Original manufacturing reconciliation identified"
    )

    require(

        "publish_development_database"
        in functions_before,

        "Original publication function identified"
    )

    require(

        "rollback_publication"
        in functions_before,

        "Original rollback function identified"
    )

    # --------------------------------------------------------
    # A. Upgrade script version.
    # --------------------------------------------------------

    corrected = replace_once(

        original,

        'SCRIPT_VERSION = "2.0"',

        'SCRIPT_VERSION = "2.1"',

        "Script version upgrade"
    )

    corrected = corrected.replace(

        "Version: 2.0",

        "Version: 2.1",

        1
    )

    # --------------------------------------------------------
    # B. Insert diagnostic configuration.
    # --------------------------------------------------------

    diagnostic_evidence = {

        str(path.resolve()): sha256(path)

        for path in (

            DIAGNOSTIC_CERTIFICATE,

            DIAGNOSTIC_DEFINITIONS,

            DIAGNOSTIC_OUTPUTS,

            DIAGNOSTIC_PRESERVATION,

            DIAGNOSTIC_SUMMARY
        )
    }

    diagnostic_configuration = (

        f'\nDIAGNOSTIC_RUN_ID = '
        f'{DIAGNOSTIC_RUN_ID!r}\n\n'

        f'DIAGNOSTIC_FAILED_RUN_ID = '
        f'{FAILED_RUN_ID!r}\n\n'

        f'DIAGNOSTIC_CERTIFICATE_SHA256 = '
        f'{sha256(DIAGNOSTIC_CERTIFICATE)!r}\n\n'

        f'DIAGNOSTIC_EVIDENCE_SHA256 = '
        f'{diagnostic_evidence!r}\n\n'
    )

    corrected = replace_once(

        corrected,

        "EXPECTED_SOURCE_TABLES = 85",

        diagnostic_configuration
        + "EXPECTED_SOURCE_TABLES = 85",

        "Diagnostic configuration insertion"
    )

    # --------------------------------------------------------
    # C. Insert SQL comparison and diagnostic functions.
    # --------------------------------------------------------

    corrected = replace_once(

        corrected,

        "def validate_source_tables_and_schema():",

        NEW_IMPLEMENTATION_FUNCTIONS

        + "\n\n"

        + "def validate_source_tables_and_schema():",

        "Diagnostic-certified comparison functions"
    )

    # --------------------------------------------------------
    # D. Correct individual manufacturing SQL comparisons.
    # --------------------------------------------------------

    corrected = replace_regex_once(

        corrected,

        (
            r"candidate_schema\[key\]\s*"
            r"==\s*preflight_schema\.get\(key\)"
        ),

        (
            "manufacturing_schema_equivalent(\n"

            "                    candidate_schema[key],\n"

            "                    preflight_schema.get(key)\n"

            "                )"
        ),

        "Manufacturing SQL definition comparison"
    )

    # --------------------------------------------------------
    # E. Correct complete schema comparison.
    # --------------------------------------------------------

    corrected = replace_regex_once(

        corrected,

        (
            r"candidate_schema\s*"
            r"==\s*preflight_schema,"
        ),

        (
            "complete_schema_equivalent(\n"

            "                candidate_schema,\n"

            "                preflight_schema\n"

            "            ),"
        ),

        "Complete schema comparison"
    )

    # --------------------------------------------------------
    # F. Execute diagnostic validation before implementation.
    # --------------------------------------------------------

    corrected = replace_once(

        corrected,

        "        validate_prerequisites()",

        (
            "        validate_prerequisites()\n\n"

            "        validate_sql_definition_diagnostic()"
        ),

        "Diagnostic prerequisite execution"
    )

    # --------------------------------------------------------
    # G. Add diagnostic traceability to certificate.
    # --------------------------------------------------------

    corrected = replace_once(

        corrected,

        '"Previous_Preflight_Run_ID":\n'
        '            PREFLIGHT_RUN_ID,',

        (
            '"Previous_Preflight_Run_ID":\n'

            '            PREFLIGHT_RUN_ID,\n\n'

            '        "Previous_SQL_Definition_Diagnostic_Run_ID":\n'

            '            DIAGNOSTIC_RUN_ID,\n\n'

            '        "SQL_Definition_Diagnostic_Verified":\n'

            '            METRICS.get(\n'

            '                "SQL_Definition_Diagnostic_Verified",\n'

            '                False\n'

            '            ),\n\n'

            '        "SQL_Definition_Diagnostic_Certificate_SHA256":\n'

            '            DIAGNOSTIC_CERTIFICATE_SHA256,'
        ),

        "Implementation certificate traceability"
    )

    # --------------------------------------------------------
    # H. Validate complete corrected source.
    # --------------------------------------------------------

    corrected_tree = ast.parse(
        corrected
    )

    compile(

        corrected,

        str(TARGET_SCRIPT),

        "exec"
    )

    require(

        True,

        "Complete corrected implementation compiles"
    )

    functions_after = {

        node.name

        for node in corrected_tree.body

        if isinstance(
            node,
            ast.FunctionDef
        )
    }

    require(

        functions_before.issubset(
            functions_after
        ),

        "All original implementation functions retained"
    )

    required_new_functions = {

        "manufacturing_sql_tokens",

        "manufacturing_schema_equivalent",

        "complete_schema_equivalent",

        "validate_sql_definition_diagnostic"
    }

    require(

        required_new_functions.issubset(
            functions_after
        ),

        "All four correction functions available"
    )

    # --------------------------------------------------------
    # I. Ensure unrelated functions are unchanged.
    # --------------------------------------------------------

    original_functions = {

        node.name: ast.dump(

            node,

            include_attributes=False
        )

        for node in original_tree.body

        if isinstance(
            node,
            ast.FunctionDef
        )
    }

    corrected_functions = {

        node.name: ast.dump(

            node,

            include_attributes=False
        )

        for node in corrected_tree.body

        if isinstance(
            node,
            ast.FunctionDef
        )
    }

    authorised_changes = {

        "validate_source_tables_and_schema",

        "build_certificate",

        "main"
    }

    for name in sorted(functions_before):

        if name not in authorised_changes:

            require(

                original_functions[name]

                == corrected_functions[name],

                f"Original function unchanged: {name}"
            )

    # --------------------------------------------------------
    # J. Save original and corrected complete scripts.
    # --------------------------------------------------------

    shutil.copy2(

        TARGET_SCRIPT,

        ORIGINAL_SCRIPT_BACKUP
    )

    require(

        sha256(ORIGINAL_SCRIPT_BACKUP)

        == ORIGINAL_SCRIPT_HASH,

        "Original Version 2.0 backup verified"
    )

    CORRECTED_SCRIPT.write_text(

        corrected,

        encoding="utf-8"
    )

    CORRECTED_SCRIPT_HASH = sha256(
        CORRECTED_SCRIPT
    )

    require(

        CORRECTED_SCRIPT_HASH

        != ORIGINAL_SCRIPT_HASH,

        "Corrected script differs from original"
    )

    return corrected


# ============================================================
# 12. TEST GENERATED IMPLEMENTATION FUNCTIONS
# ============================================================

def test_generated_functions(corrected):

    heading("GENERATED IMPLEMENTATION FUNCTION TESTS")

    tree = ast.parse(corrected)

    selected_nodes = []

    required_functions = {

        "manufacturing_sql_tokens",

        "manufacturing_schema_equivalent",

        "complete_schema_equivalent"
    }

    for node in tree.body:

        if isinstance(
            node,
            ast.Assign
        ):

            if any(

                isinstance(target, ast.Name)

                and target.id
                == "SQL_DEFINITION_TOKEN_PATTERN"

                for target in node.targets
            ):

                selected_nodes.append(node)

        elif isinstance(
            node,
            ast.FunctionDef
        ):

            if node.name in required_functions:

                selected_nodes.append(node)

    module = ast.Module(

        body=selected_nodes,

        type_ignores=[]
    )

    namespace = {

        "re": re,

        "VIEW_REGISTER": {

            "vw_mfg_test": (1, ["ID"])
        }
    }

    exec(

        compile(

            module,

            "<generated_sql_comparison_tests>",

            "exec"
        ),

        namespace
    )

    equivalent = namespace[
        "manufacturing_schema_equivalent"
    ]

    compare_schema = namespace[
        "complete_schema_equivalent"
    ]

    first = (

        "vw_mfg_test",

        "CREATE VIEW vw_mfg_test AS SELECT 1 AS ID"
    )

    formatted = (

        "vw_mfg_test",

        "CREATE VIEW vw_mfg_test AS\n"
        "SELECT /* comment */ 1 AS ID;"
    )

    changed = (

        "vw_mfg_test",

        "CREATE VIEW vw_mfg_test AS SELECT 2 AS ID"
    )

    require(

        equivalent(first, formatted),

        "Generated function accepts formatting differences"
    )

    require(

        not equivalent(first, changed),

        "Generated function rejects SQL calculation changes"
    )

    require(

        not equivalent(first, None),

        "Generated function rejects missing schema definitions"
    )

    existing_key = (

        "view",

        "vw_existing"
    )

    manufacturing_key = (

        "view",

        "vw_mfg_test"
    )

    existing = (

        "vw_existing",

        "CREATE VIEW vw_existing AS SELECT 1"
    )

    existing_formatted = (

        "vw_existing",

        "CREATE VIEW vw_existing AS\nSELECT 1"
    )

    require(

        compare_schema(

            {

                existing_key: existing,

                manufacturing_key: first
            },

            {

                existing_key: existing,

                manufacturing_key: formatted
            }
        ),

        "Complete schema accepts manufacturing formatting only"
    )

    require(

        not compare_schema(

            {

                existing_key: existing,

                manufacturing_key: first
            },

            {

                existing_key: existing_formatted,

                manufacturing_key: formatted
            }
        ),

        "Existing enterprise schema remains strictly compared"
    )

    require(

        not compare_schema(

            {

                existing_key: existing,

                manufacturing_key: first
            },

            {

                existing_key: existing
            }
        ),

        "Missing schema objects rejected"
    )

    # Test generated comparison against all actual
    # archived manufacturing SQL definitions.

    with (

        closing(
            connect_readonly(PREFLIGHT_DB)
        ) as preflight,

        closing(
            connect_readonly(FAILED_CANDIDATE)
        ) as candidate
    ):

        query = """
        SELECT name, tbl_name, sql
        FROM sqlite_schema
        WHERE type = 'view'
          AND substr(name, 1, 7) = 'vw_mfg_'
        """

        preflight_schema = {

            name: (table, sql)

            for name, table, sql

            in preflight.execute(query)
        }

        candidate_schema = {

            name: (table, sql)

            for name, table, sql

            in candidate.execute(query)
        }

        require(

            len(preflight_schema)
            == EXPECTED_VIEWS,

            "Generated function test population verified"
        )

        require(

            set(preflight_schema)
            == set(candidate_schema),

            "Generated function test view registers agree"
        )

        for name in sorted(preflight_schema):

            require(

                equivalent(

                    preflight_schema[name],

                    candidate_schema[name]
                ),

                f"{name}: generated comparison passed"
            )


# ============================================================
# 13. VERIFY DATABASE AND EVIDENCE PRESERVATION
# ============================================================

def verify_preservation():

    heading("DATABASE AND EVIDENCE PRESERVATION")

    for name, path in DATABASES.items():

        current_hash = sha256(path)

        HASHES_AFTER[name] = current_hash

        require(

            current_hash
            == HASHES_BEFORE[name],

            f"{name}: unchanged"
        )

        require(

            no_sidecars(path),

            f"{name}: no SQLite sidecars"
        )

    for reference, expected_hash in (
        EVIDENCE_HASHES.items()
    ):

        path = Path(reference)

        require(

            path.is_file(),

            f"Evidence remains available: {path.name}"
        )

        require(

            sha256(path) == expected_hash,

            f"Evidence unchanged: {path.name}"
        )


# ============================================================
# 14. PUBLISH CORRECTED IMPLEMENTATION
# ============================================================

def publish_corrected_script():

    global CORRECTION_PUBLISHED

    heading("PUBLISH SCRIPT 33B2 VERSION 2.1")

    require(

        sha256(TARGET_SCRIPT)

        == ORIGINAL_SCRIPT_HASH,

        "Original implementation unchanged before publication"
    )

    require(

        sha256(CORRECTED_SCRIPT)

        == CORRECTED_SCRIPT_HASH,

        "Corrected implementation checksum verified"
    )

    with CORRECTED_SCRIPT.open("rb") as source:

        with TEMP_SCRIPT.open("xb") as destination:

            shutil.copyfileobj(

                source,

                destination
            )

            destination.flush()

            os.fsync(
                destination.fileno()
            )

    require(

        sha256(TEMP_SCRIPT)

        == CORRECTED_SCRIPT_HASH,

        "Temporary corrected implementation verified"
    )

    compile(

        TEMP_SCRIPT.read_text(
            encoding="utf-8"
        ),

        str(TARGET_SCRIPT),

        "exec"
    )

    require(

        sha256(TARGET_SCRIPT)

        == ORIGINAL_SCRIPT_HASH,

        "Original script unchanged immediately before replacement"
    )

    os.replace(

        TEMP_SCRIPT,

        TARGET_SCRIPT
    )

    CORRECTION_PUBLISHED = True

    require(

        sha256(TARGET_SCRIPT)

        == CORRECTED_SCRIPT_HASH,

        "Complete Script 33B2 Version 2.1 published"
    )


# ============================================================
# 15. FAILURE RECOVERY
# ============================================================

def rollback_script():

    global CORRECTION_PUBLISHED

    TEMP_SCRIPT.unlink(
        missing_ok=True
    )

    if not CORRECTION_PUBLISHED:

        return

    if (

        sha256(TARGET_SCRIPT)

        != CORRECTED_SCRIPT_HASH
    ):

        raise RuntimeError(

            "Automatic restoration blocked: "
            "published script changed externally"
        )

    if (

        sha256(ORIGINAL_SCRIPT_BACKUP)

        != ORIGINAL_SCRIPT_HASH
    ):

        raise RuntimeError(

            "Original script backup checksum mismatch"
        )

    restore_path = (

        ETL_DIR

        / f"33B2_restore_{RUN_ID}.tmp"
    )

    with ORIGINAL_SCRIPT_BACKUP.open("rb") as source:

        with restore_path.open("xb") as destination:

            shutil.copyfileobj(
                source,
                destination
            )

            destination.flush()

            os.fsync(
                destination.fileno()
            )

    if sha256(restore_path) != ORIGINAL_SCRIPT_HASH:

        restore_path.unlink(
            missing_ok=True
        )

        raise RuntimeError(
            "Restoration candidate checksum mismatch"
        )

    os.replace(

        restore_path,

        TARGET_SCRIPT
    )

    if sha256(TARGET_SCRIPT) != ORIGINAL_SCRIPT_HASH:

        raise RuntimeError(
            "Restored script checksum mismatch"
        )

    CORRECTION_PUBLISHED = False

    print(
        "Original Script 33B2 restored."
    )


# ============================================================
# 16. GENERATE CORRECTION EVIDENCE
# ============================================================

def save_evidence(success):

    assessed = len(CONTROLS)

    passed = sum(

        row["Status"] == "PASS"

        for row in CONTROLS
    )

    failed = sum(

        row["Status"] == "FAIL"

        for row in CONTROLS
    )

    preserved = (

        len(HASHES_BEFORE)
        == len(DATABASES)

        and len(HASHES_AFTER)
        == len(DATABASES)

        and HASHES_BEFORE == HASHES_AFTER

        and all(

            no_sidecars(path)

            for path in DATABASES.values()
        )
    )

    ready = (

        success

        and CORRECTION_PUBLISHED

        and preserved

        and failed == 0
    )

    write_csv(

        RUN_ARCHIVE

        / "587_manufacturing_correction_controls.csv",

        CONTROLS
    )

    certificate = {

        "Run_ID": RUN_ID,

        "Script": "33B2B",

        "Script_Version": "1.0",

        "Previous_Implementation_Version":
            "2.0",

        "Corrected_Implementation_Version":
            "2.1",

        "Previous_Preflight_Run_ID":
            PREFLIGHT_RUN_ID,

        "Previous_Diagnostic_Run_ID":
            DIAGNOSTIC_RUN_ID,

        "Failed_Implementation_Run_ID":
            FAILED_RUN_ID,

        "Technical_Validation_Passed":
            ready,

        "Correction_Published":
            CORRECTION_PUBLISHED,

        "Validation_Controls_Assessed":
            assessed,

        "Validation_Controls_Passed":
            passed,

        "Validation_Controls_Failed":
            failed,

        "All_Databases_Unchanged":
            preserved,

        "Database_SHA256_Before":
            HASHES_BEFORE,

        "Database_SHA256_After":
            HASHES_AFTER,

        "Input_Evidence_SHA256":
            EVIDENCE_HASHES,

        "Original_Script_SHA256":
            ORIGINAL_SCRIPT_HASH,

        "Corrected_Script_SHA256":
            CORRECTED_SCRIPT_HASH,

        "Original_Script_Backup":
            str(ORIGINAL_SCRIPT_BACKUP),

        "Corrected_Complete_Script":
            str(CORRECTED_SCRIPT),

        "Published_Implementation":
            str(TARGET_SCRIPT),

        "Certified_SQL_Package_SHA256":
            EXPECTED_PACKAGE_HASH,

        "SQL_Package_Modifications":
            0,

        "Database_Writes_Performed":
            False,

        "Ready_To_Rerun_Script_33B2":
            ready,

        "Ready_For_Script_33C":
            False,

        "Failure_Message":
            FAILURE_MESSAGE,

        "Run_Archive":
            str(RUN_ARCHIVE)
    }

    summary = [

        "=" * 78,

        "MANUFACTURING SQL IMPLEMENTATION CORRECTION",

        "SCRIPT 33B2B",

        "=" * 78,

        f"Run ID: {RUN_ID}",

        f"Previous Diagnostic Run ID: "
        f"{DIAGNOSTIC_RUN_ID}",

        "",

        f"Status: {'PASSED' if ready else 'FAILED'}",

        "Previous Implementation Version: 2.0",

        "Corrected Implementation Version: 2.1",

        "",

        f"Validation Controls Assessed: {assessed}",

        f"Validation Controls Passed: {passed}",

        f"Validation Controls Failed: {failed}",

        "",

        f"All Databases Unchanged: {preserved}",

        f"Correction Published: {CORRECTION_PUBLISHED}",

        "Certified SQL Package Modified: False",

        "Database Writes Performed: False",

        "",

        f"Ready To Rerun Script 33B2: {ready}",

        "Ready For Script 33C: False",

        "",

        f"Original Script Backup: "
        f"{ORIGINAL_SCRIPT_BACKUP}",

        f"Corrected Complete Script: "
        f"{CORRECTED_SCRIPT}",

        f"Published Script: {TARGET_SCRIPT}",

        f"Failure Message: {FAILURE_MESSAGE}",

        f"Run Archive: {RUN_ARCHIVE}",

        "=" * 78
    ]

    summary_text = "\n".join(summary)

    (

        RUN_ARCHIVE

        / "588_manufacturing_correction_summary.txt"

    ).write_text(

        summary_text,

        encoding="utf-8"
    )

    write_json(

        RUN_ARCHIVE

        / "589_manufacturing_correction_certificate.json",

        certificate
    )

    print("\n" + summary_text)

    return ready


# ============================================================
# 17. MAIN EXECUTION
# ============================================================

def main():

    global FAILURE_MESSAGE

    if not ROOT.is_dir():

        print(
            f"Project root not found: {ROOT}"
        )

        return 1

    RUN_ARCHIVE.mkdir(

        parents=True,

        exist_ok=False
    )

    heading(
        "MANUFACTURING SQL IMPLEMENTATION CORRECTION"
    )

    print(f"Run ID: {RUN_ID}")

    try:

        validate_prerequisites()

        expected_names = (
            validate_diagnostic_certificate()
        )

        verify_archived_sql_definitions(
            expected_names
        )

        test_token_comparison()

        corrected = generate_corrected_script()

        test_generated_functions(
            corrected
        )

        verify_preservation()

        publish_corrected_script()

        verify_preservation()

        ready = save_evidence(
            success=True
        )

        if not ready:

            raise RuntimeError(
                "Final correction readiness check failed"
            )

        print(

            "\nSUCCESS: Script 33B2 Version 2.1 "

            "is ready for execution."
        )

        print(

            "Do not proceed to Script 33C "

            "until Script 33B2 passes."
        )

        return 0

    except Exception as error:

        FAILURE_MESSAGE = str(error)

        print(
            traceback.format_exc()
        )

        try:

            rollback_script()

        except Exception as recovery_error:

            FAILURE_MESSAGE += (

                "\nRecovery error: "

                + str(recovery_error)
            )

            print(
                traceback.format_exc()
            )

        for name, path in DATABASES.items():

            if path.is_file():

                HASHES_AFTER[name] = (
                    sha256(path)
                )

        try:

            save_evidence(
                success=False
            )

        except Exception:

            print(
                traceback.format_exc()
            )

        print(
            "\nCorrection not approved."
        )

        return 1


# ============================================================
# 18. SCRIPT ENTRY POINT
# ============================================================

if __name__ == "__main__":

    sys.exit(main())