"""
Enterprise Business Health Intelligence
Script 33B2A — Manufacturing SQL Definition Diagnostic
Version: 1.0

Purpose:
Identify SQL definition differences between the certified
SQL package, successful preflight database and failed
implementation candidate.

All database connections are read-only.
"""

import csv
import difflib
import hashlib
import json
import re
import sqlite3
import sys

from contextlib import closing
from datetime import datetime
from pathlib import Path


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(
    r"D:\Academic\Project"
    r"\Enterprise_Business_Health_Intelligence"
)

SQL_DIR = ROOT / "04_SQL"
DATABASE_DIR = SQL_DIR / "Database"
BACKUP_DIR = DATABASE_DIR / "Backups"
VALIDATION_DIR = SQL_DIR / "Validation"

PREFLIGHT_RUN_ID = "20261211_185756_713775"

FAILED_RUN_ID = "20261211_191002_210017"

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

EXPECTED_PACKAGE_HASH = (
    "156CF2414B00696A1682A2E754042909"
    "363E870C33119277560F9E4F34629B28"
)

EXPECTED_VIEWS = 24

PREFLIGHT_DB = (
    BACKUP_DIR
    / "Manufacturing_SQL_Preflight_Runs"
    / PREFLIGHT_RUN_ID
    / "manufacturing_preflight_test.db"
)

CANDIDATE_DB = (
    BACKUP_DIR
    / "Manufacturing_SQL_Implementation_Runs"
    / FAILED_RUN_ID
    / "manufacturing_implementation_candidate.db"
)

SQL_PACKAGE = (
    VALIDATION_DIR
    / "552_manufacturing_sql_view_package.sql"
)

RUN_ARCHIVE = (
    BACKUP_DIR
    / "Manufacturing_SQL_Definition_Diagnostic_Runs"
    / RUN_ID
)

DATABASES = {
    "Production":
        DATABASE_DIR
        / "enterprise_business_health.db",

    "Finance Development":
        DATABASE_DIR
        / "Development"
        / "enterprise_business_health_dev.db",

    "Sales Development":
        DATABASE_DIR
        / "Development"
        / "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DATABASE_DIR
        / "Development"
        / "enterprise_business_health_procurement_dev.db",

    "Manufacturing Development":
        DATABASE_DIR
        / "Development"
        / "enterprise_business_health_manufacturing_dev.db",

    "Successful Preflight":
        PREFLIGHT_DB,

    "Failed Implementation Candidate":
        CANDIDATE_DB,

    "Certified SQL Package":
        SQL_PACKAGE
}


# ============================================================
# 2. UTILITY FUNCTIONS
# ============================================================

def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(8 * 1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()


def text_hash(value):

    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest().upper()


def require(condition, message):

    if not condition:
        raise RuntimeError(message)

    print(f"PASS: {message}", flush=True)


def connect_readonly(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=30
    )

    connection.execute(
        "PRAGMA query_only = ON"
    )

    return connection


def no_sidecars(path):

    return not any(
        Path(str(path) + suffix).exists()
        for suffix in (
            "-wal",
            "-shm",
            "-journal"
        )
    )


def write_csv(path, rows):

    if not rows:
        return

    with path.open(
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


def quote_identifier(value):

    return '"' + value.replace('"', '""') + '"'


# ============================================================
# 3. SQL TOKENISATION
# ============================================================

# Preserve quoted identifiers and string literals.
# Ignore only comments and whitespace outside quoted values.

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


def sql_tokens(sql):

    tokens = []

    for match in TOKEN_PATTERN.finditer(sql):

        kind = match.lastgroup
        value = match.group()

        if kind in (
            "SPACE",
            "LINE_COMMENT",
            "BLOCK_COMMENT"
        ):
            continue

        tokens.append((kind, value))

    while tokens and tokens[-1][1] == ";":
        tokens.pop()

    return tokens


def normalise_sql(sql, case_insensitive=False):

    tokens = sql_tokens(sql)

    if case_insensitive:

        tokens = [
            (
                kind,
                value.upper()
                if kind == "WORD"
                else value
            )
            for kind, value in tokens
        ]

    return json.dumps(
        tokens,
        ensure_ascii=False
    )


# ============================================================
# 4. SQL PACKAGE EXTRACTION
# ============================================================

def strip_leading_comments(sql):

    remaining = sql.strip()

    while remaining:

        if remaining.startswith("--"):

            match = re.search(
                r"\r?\n",
                remaining
            )

            if match is None:
                return ""

            remaining = (
                remaining[match.end():].lstrip()
            )

        elif remaining.startswith("/*"):

            end = remaining.find("*/", 2)

            if end == -1:
                raise RuntimeError(
                    "Unterminated SQL comment"
                )

            remaining = remaining[end + 2:].lstrip()

        else:
            break

    return remaining


def split_sql_statements(sql):

    statements = []
    buffer = ""

    for character in sql:

        buffer += character

        if (
            character == ";"
            and sqlite3.complete_statement(buffer)
        ):

            cleaned = strip_leading_comments(
                buffer
            )

            if cleaned:
                statements.append(cleaned)

            buffer = ""

    if strip_leading_comments(buffer):

        raise RuntimeError(
            "Incomplete SQL statement in package"
        )

    return statements


def extract_package_views():

    sql = SQL_PACKAGE.read_text(
        encoding="utf-8-sig"
    )

    statements = split_sql_statements(sql)

    views = {}
    structure = []

    for statement in statements:

        normalised = re.sub(
            r"\s+",
            " ",
            statement.rstrip(";").strip()
        ).upper()

        if normalised in {
            "BEGIN",
            "BEGIN TRANSACTION",
            "BEGIN IMMEDIATE",
            "BEGIN IMMEDIATE TRANSACTION",
            "BEGIN DEFERRED",
            "BEGIN DEFERRED TRANSACTION",
            "BEGIN EXCLUSIVE",
            "BEGIN EXCLUSIVE TRANSACTION"
        }:

            structure.append("BEGIN")
            continue

        if normalised in {
            "COMMIT",
            "COMMIT TRANSACTION",
            "END",
            "END TRANSACTION"
        }:

            structure.append("COMMIT")
            continue

        match = re.match(
            r'CREATE\s+VIEW\s+'
            r'(?:"([^"]+)"|'
            r'\[([^\]]+)\]|'
            r'`([^`]+)`|'
            r'([A-Za-z_][A-Za-z0-9_]*))'
            r'\s*(?:AS\b|\()',
            statement,
            flags=re.I
        )

        require(
            match is not None,
            "Package statement is an approved "
            "statement type"
        )

        name = next(
            value
            for value in match.groups()
            if value is not None
        )

        require(
            name.startswith("vw_mfg_"),
            f"Manufacturing view identified: {name}"
        )

        require(
            name not in views,
            f"No duplicate package view: {name}"
        )

        views[name] = statement
        structure.append("VIEW")

    require(
        structure
        == ["BEGIN"] + ["VIEW"] * 24 + ["COMMIT"],
        "Certified SQL package structure validated"
    )

    require(
        len(views) == EXPECTED_VIEWS,
        "24 manufacturing package definitions extracted"
    )

    return views


# ============================================================
# 5. DATABASE SCHEMA EXTRACTION
# ============================================================

def extract_database_views(connection):

    return dict(
        connection.execute(
            """
            SELECT name, sql
            FROM sqlite_schema
            WHERE type = 'view'
              AND substr(name, 1, 7) = 'vw_mfg_'
            ORDER BY name
            """
        ).fetchall()
    )


def verify_integrity(connection, label):

    result = connection.execute(
        "PRAGMA integrity_check"
    ).fetchall()

    require(
        result == [("ok",)],
        f"{label}: integrity check passed"
    )

    foreign_keys = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    require(
        not foreign_keys,
        f"{label}: no foreign key violations"
    )


# ============================================================
# 6. SQL DEFINITION CLASSIFICATION
# ============================================================

def classify_difference(left, right):

    if left == right:
        return "EXACT_MATCH"

    if (
        normalise_sql(left)
        == normalise_sql(right)
    ):

        return "FORMATTING_OR_COMMENT_ONLY"

    if (
        normalise_sql(left, True)
        == normalise_sql(right, True)
    ):

        return "UNQUOTED_TOKEN_CASE_DIFFERENCE"

    return "SQL_TOKEN_DIFFERENCE_REQUIRES_REVIEW"


def unified_difference(
    left,
    right,
    left_label,
    right_label
):

    return "\n".join(
        difflib.unified_diff(
            left.splitlines(),
            right.splitlines(),
            fromfile=left_label,
            tofile=right_label,
            lineterm=""
        )
    )


# ============================================================
# 7. VIEW OUTPUT COMPARISON
# ============================================================

def fingerprint_view(connection, view):

    quoted = quote_identifier(view)

    cursor = connection.execute(
        f"SELECT * FROM {quoted} LIMIT 0"
    )

    columns = [
        item[0]
        for item in cursor.description
    ]

    ordering = []

    for column in columns:

        identifier = quote_identifier(column)

        ordering.extend([
            f"typeof({identifier})",
            f"{identifier} COLLATE BINARY"
        ])

    sql = (
        f"SELECT * FROM {quoted} "
        f"ORDER BY {', '.join(ordering)}"
    )

    digest = hashlib.sha256()

    digest.update(
        repr(columns).encode("utf-8")
    )

    row_count = 0
    cell_count = 0

    cursor = connection.execute(sql)

    while True:

        batch = cursor.fetchmany(5000)

        if not batch:
            break

        for row in batch:

            # Python representations preserve distinctions
            # between text, integers, floats and NULL.

            encoded = repr(row).encode("utf-8")

            digest.update(
                len(encoded).to_bytes(8, "big")
            )

            digest.update(encoded)

            row_count += 1
            cell_count += len(row)

    return {
        "Rows": row_count,
        "Columns": columns,
        "Cells": cell_count,
        "SHA256": digest.hexdigest().upper()
    }


# ============================================================
# 8. MAIN DIAGNOSTIC
# ============================================================

def main():

    print("=" * 75)
    print("MANUFACTURING SQL DEFINITION DIAGNOSTIC")
    print("SCRIPT 33B2A")
    print("=" * 75)
    print(f"Run ID: {RUN_ID}")
    print(f"Preflight Run: {PREFLIGHT_RUN_ID}")
    print(f"Failed Run: {FAILED_RUN_ID}")

    RUN_ARCHIVE.mkdir(
        parents=True,
        exist_ok=False
    )

    hashes_before = {}
    hashes_after = {}

    definition_results = []
    output_results = []
    preservation_results = []
    differences = []

    diagnostic_completed = False
    failure_message = ""

    try:

        # ----------------------------------------------------
        # A. Verify input files and record checksums.
        # ----------------------------------------------------

        print("\nA. INPUT VERIFICATION")

        for name, path in DATABASES.items():

            require(
                path.is_file(),
                f"{name}: input exists"
            )

            if path.suffix == ".db":

                require(
                    no_sidecars(path),
                    f"{name}: no SQLite sidecars"
                )

            hashes_before[name] = sha256(path)

        require(
            hashes_before["Certified SQL Package"]
            == EXPECTED_PACKAGE_HASH,
            "Certified SQL package checksum verified"
        )

        # ----------------------------------------------------
        # B. Extract package definitions.
        # ----------------------------------------------------

        print("\nB. SQL PACKAGE EXTRACTION")

        package_views = extract_package_views()

        # ----------------------------------------------------
        # C. Extract archived database definitions.
        # ----------------------------------------------------

        print("\nC. ARCHIVED DATABASE VALIDATION")

        with (
            closing(
                connect_readonly(PREFLIGHT_DB)
            ) as preflight,

            closing(
                connect_readonly(CANDIDATE_DB)
            ) as candidate
        ):

            verify_integrity(
                preflight,
                "Successful preflight"
            )

            verify_integrity(
                candidate,
                "Failed implementation candidate"
            )

            preflight_views = extract_database_views(
                preflight
            )

            candidate_views = extract_database_views(
                candidate
            )

            require(
                len(preflight_views) == EXPECTED_VIEWS,
                "Preflight contains 24 manufacturing views"
            )

            require(
                len(candidate_views) == EXPECTED_VIEWS,
                "Candidate contains 24 manufacturing views"
            )

            require(
                set(package_views)
                == set(preflight_views)
                == set(candidate_views),
                "All three manufacturing view registers match"
            )

            # ------------------------------------------------
            # D. Compare all 24 SQL definitions.
            # ------------------------------------------------

            print("\nD. SQL DEFINITION COMPARISON")

            for name in sorted(package_views):

                package_sql = package_views[name]
                preflight_sql = preflight_views[name]
                candidate_sql = candidate_views[name]

                preflight_candidate = classify_difference(
                    preflight_sql,
                    candidate_sql
                )

                package_preflight = classify_difference(
                    package_sql,
                    preflight_sql
                )

                package_candidate = classify_difference(
                    package_sql,
                    candidate_sql
                )

                definition_results.append({

                    "Run_ID": RUN_ID,

                    "View_Name": name,

                    "Preflight_Candidate_Comparison":
                        preflight_candidate,

                    "Package_Preflight_Comparison":
                        package_preflight,

                    "Package_Candidate_Comparison":
                        package_candidate,

                    "Preflight_SQL_SHA256":
                        text_hash(preflight_sql),

                    "Candidate_SQL_SHA256":
                        text_hash(candidate_sql),

                    "Package_SQL_SHA256":
                        text_hash(package_sql),

                    "Preflight_SQL_Length":
                        len(preflight_sql),

                    "Candidate_SQL_Length":
                        len(candidate_sql),

                    "Package_SQL_Length":
                        len(package_sql)
                })

                print(
                    f"{name}: {preflight_candidate}",
                    flush=True
                )

                if any(
                    result != "EXACT_MATCH"
                    for result in (
                        preflight_candidate,
                        package_preflight,
                        package_candidate
                    )
                ):

                    differences.extend([

                        "=" * 75,

                        name,

                        "=" * 75,

                        "PREFLIGHT VS CANDIDATE",

                        unified_difference(
                            preflight_sql,
                            candidate_sql,
                            "Preflight",
                            "Candidate"
                        ),

                        "PACKAGE VS PREFLIGHT",

                        unified_difference(
                            package_sql,
                            preflight_sql,
                            "Certified Package",
                            "Preflight"
                        ),

                        "PACKAGE VS CANDIDATE",

                        unified_difference(
                            package_sql,
                            candidate_sql,
                            "Certified Package",
                            "Candidate"
                        ),

                        "FULL PREFLIGHT SQL",

                        preflight_sql,

                        "FULL CANDIDATE SQL",

                        candidate_sql,

                        "FULL CERTIFIED PACKAGE SQL",

                        package_sql,

                        ""
                    ])

            # ------------------------------------------------
            # E. Compare every manufacturing output row.
            # ------------------------------------------------

            print("\nE. MANUFACTURING VIEW OUTPUT COMPARISON")

            for name in sorted(package_views):

                preflight_result = fingerprint_view(
                    preflight,
                    name
                )

                candidate_result = fingerprint_view(
                    candidate,
                    name
                )

                same_columns = (
                    preflight_result["Columns"]
                    == candidate_result["Columns"]
                )

                same_rows = (
                    preflight_result["Rows"]
                    == candidate_result["Rows"]
                )

                same_content = (
                    preflight_result["SHA256"]
                    == candidate_result["SHA256"]
                )

                output_results.append({

                    "Run_ID": RUN_ID,

                    "View_Name": name,

                    "Preflight_Rows":
                        preflight_result["Rows"],

                    "Candidate_Rows":
                        candidate_result["Rows"],

                    "Preflight_Columns":
                        len(preflight_result["Columns"]),

                    "Candidate_Columns":
                        len(candidate_result["Columns"]),

                    "Preflight_Cells":
                        preflight_result["Cells"],

                    "Candidate_Cells":
                        candidate_result["Cells"],

                    "Column_Match":
                        same_columns,

                    "Row_Count_Match":
                        same_rows,

                    "Full_Content_Match":
                        same_content,

                    "Preflight_SHA256":
                        preflight_result["SHA256"],

                    "Candidate_SHA256":
                        candidate_result["SHA256"],

                    "Status":
                        "MATCH"
                        if (
                            same_columns
                            and same_rows
                            and same_content
                        )
                        else "MISMATCH"
                })

                print(
                    f"{name}: "
                    f"{'MATCH' if same_content else 'MISMATCH'}",
                    flush=True
                )

        diagnostic_completed = True

    except Exception as error:

        failure_message = str(error)

        print(
            f"\nDIAGNOSTIC ERROR: {failure_message}",
            flush=True
        )

    # --------------------------------------------------------
    # F. Confirm all original inputs remain unchanged.
    # --------------------------------------------------------

    print("\nF. DATABASE AND EVIDENCE PRESERVATION")

    for name, path in DATABASES.items():

        after = sha256(path) if path.is_file() else None

        hashes_after[name] = after

        before = hashes_before.get(name)

        unchanged = (
            before is not None
            and before == after
        )

        sidecars_clear = (
            no_sidecars(path)
            if path.suffix == ".db"
            else True
        )

        preservation_results.append({

            "Run_ID": RUN_ID,

            "Input": name,

            "SHA256_Before": before,

            "SHA256_After": after,

            "Unchanged": unchanged,

            "No_SQLite_Sidecars": sidecars_clear
        })

        print(
            f"{name}: "
            f"{'UNCHANGED' if unchanged else 'REVIEW REQUIRED'}"
        )

    all_preserved = all(
        row["Unchanged"]
        and row["No_SQLite_Sidecars"]
        for row in preservation_results
    )

    # --------------------------------------------------------
    # G. Diagnostic results.
    # --------------------------------------------------------

    exact_matches = sum(
        row["Preflight_Candidate_Comparison"]
        == "EXACT_MATCH"
        for row in definition_results
    )

    formatting_matches = sum(
        row["Preflight_Candidate_Comparison"]
        == "FORMATTING_OR_COMMENT_ONLY"
        for row in definition_results
    )

    case_differences = sum(
        row["Preflight_Candidate_Comparison"]
        == "UNQUOTED_TOKEN_CASE_DIFFERENCE"
        for row in definition_results
    )

    substantive_review = sum(
        row["Preflight_Candidate_Comparison"]
        == "SQL_TOKEN_DIFFERENCE_REQUIRES_REVIEW"
        for row in definition_results
    )

    package_preflight_review = sum(
        row["Package_Preflight_Comparison"]
        == "SQL_TOKEN_DIFFERENCE_REQUIRES_REVIEW"
        for row in definition_results
    )

    package_candidate_review = sum(
        row["Package_Candidate_Comparison"]
        == "SQL_TOKEN_DIFFERENCE_REQUIRES_REVIEW"
        for row in definition_results
    )

    matching_outputs = sum(
        row["Status"] == "MATCH"
        for row in output_results
    )

    mismatching_outputs = sum(
        row["Status"] == "MISMATCH"
        for row in output_results
    )

    total_rows = sum(
        row["Candidate_Rows"]
        for row in output_results
    )

    total_cells = sum(
        row["Candidate_Cells"]
        for row in output_results
    )

    diagnostic_success = (
        diagnostic_completed
        and all_preserved
        and len(definition_results) == EXPECTED_VIEWS
        and len(output_results) == EXPECTED_VIEWS
    )

    formatting_only_supported = (
        diagnostic_success
        and substantive_review == 0
        and package_preflight_review == 0
        and package_candidate_review == 0
        and case_differences == 0
        and matching_outputs == EXPECTED_VIEWS
        and all(
            row["Package_Preflight_Comparison"]
            in {
                "EXACT_MATCH",
                "FORMATTING_OR_COMMENT_ONLY"
            }
            and row["Package_Candidate_Comparison"]
            in {
                "EXACT_MATCH",
                "FORMATTING_OR_COMMENT_ONLY"
            }
            for row in definition_results
        )
    )

    # --------------------------------------------------------
    # H. Generate diagnostic evidence.
    # --------------------------------------------------------

    write_csv(
        RUN_ARCHIVE
        / "581_manufacturing_sql_definition_comparison.csv",
        definition_results
    )

    write_csv(
        RUN_ARCHIVE
        / "582_manufacturing_sql_output_comparison.csv",
        output_results
    )

    write_csv(
        RUN_ARCHIVE
        / "583_manufacturing_diagnostic_preservation.csv",
        preservation_results
    )

    (
        RUN_ARCHIVE
        / "584_manufacturing_sql_definition_differences.txt"
    ).write_text(
        "\n".join(differences),
        encoding="utf-8"
    )

    summary = [

        "=" * 75,

        "MANUFACTURING SQL DEFINITION DIAGNOSTIC",

        "SCRIPT 33B2A",

        "=" * 75,

        f"Run ID: {RUN_ID}",

        f"Preflight Run ID: {PREFLIGHT_RUN_ID}",

        f"Failed Implementation Run ID: {FAILED_RUN_ID}",

        "",

        f"Diagnostic Completed: {diagnostic_success}",

        "",

        "SQL DEFINITION COMPARISON",

        f"Manufacturing Views Assessed: "
        f"{len(definition_results)}",

        f"Exact SQL Matches: {exact_matches}",

        f"Formatting or Comment Differences: "
        f"{formatting_matches}",

        f"Unquoted Token Case Differences: "
        f"{case_differences}",

        f"SQL Token Differences Requiring Review: "
        f"{substantive_review}",

        f"Package-Preflight Token Differences: "
        f"{package_preflight_review}",

        f"Package-Candidate Token Differences: "
        f"{package_candidate_review}",

        "",

        "VIEW OUTPUT COMPARISON",

        f"Views with Matching Output: {matching_outputs}",

        f"Views with Mismatching Output: "
        f"{mismatching_outputs}",

        f"Manufacturing Rows Assessed: {total_rows}",

        f"Manufacturing Cells Assessed: {total_cells}",

        "",

        "INDIVIDUAL VIEW RESULTS"
    ]

    for row in definition_results:

        summary.append(

            f"{row['View_Name']}: "

            f"{row['Preflight_Candidate_Comparison']}; "

            f"Package-Preflight="
            f"{row['Package_Preflight_Comparison']}; "

            f"Package-Candidate="
            f"{row['Package_Candidate_Comparison']}"
        )

    summary.extend([

        "",

        "FINAL DIAGNOSTIC STATUS",

        f"All Input Files Preserved: {all_preserved}",

        f"Formatting-Only Explanation Supported: "
        f"{formatting_only_supported}",

        "Database Modifications: None performed by diagnostic",

        "SQL Package Modifications: 0",

        "Implementation Script Modifications: 0",

        "Ready For Script 33C: False",

        f"Failure Message: {failure_message}",

        f"Run Archive: {RUN_ARCHIVE}",

        "=" * 75
    ])

    summary_text = "\n".join(summary)

    (
        RUN_ARCHIVE
        / "585_manufacturing_sql_diagnostic_summary.txt"
    ).write_text(
        summary_text,
        encoding="utf-8"
    )

    certificate = {

        "Run_ID": RUN_ID,

        "Script": "33B2A",

        "Script_Version": "1.0",

        "Previous_Preflight_Run_ID":
            PREFLIGHT_RUN_ID,

        "Failed_Implementation_Run_ID":
            FAILED_RUN_ID,

        "Diagnostic_Completed":
            diagnostic_success,

        "Manufacturing_Views_Assessed":
            len(definition_results),

        "Exact_SQL_Matches":
            exact_matches,

        "Formatting_Only_Differences":
            formatting_matches,

        "Unquoted_Token_Case_Differences":
            case_differences,

        "SQL_Token_Differences_Requiring_Review":
            substantive_review,

        "Package_Preflight_Token_Differences":
            package_preflight_review,

        "Package_Candidate_Token_Differences":
            package_candidate_review,

        "Matching_View_Outputs":
            matching_outputs,

        "Mismatching_View_Outputs":
            mismatching_outputs,

        "Manufacturing_Rows_Assessed":
            total_rows,

        "Manufacturing_Cells_Assessed":
            total_cells,

        "Formatting_Only_Explanation_Supported":
            formatting_only_supported,

        "All_Input_Files_Preserved":
            all_preserved,

        "Input_SHA256_Before":
            hashes_before,

        "Input_SHA256_After":
            hashes_after,

        "Database_Writes_Performed":
            False,

        "Ready_For_Script_33C":
            False,

        "Failure_Message":
            failure_message,

        "Run_Archive":
            str(RUN_ARCHIVE)
    }

    (
        RUN_ARCHIVE
        / "586_manufacturing_sql_diagnostic_certificate.json"
    ).write_text(
        json.dumps(
            certificate,
            indent=4
        ),
        encoding="utf-8"
    )

    print("\n" + summary_text)

    print("\nDiagnostic evidence saved to:")
    print(RUN_ARCHIVE)

    return 0 if diagnostic_success else 1


# ============================================================
# 9. SCRIPT ENTRY POINT
# ============================================================

if __name__ == "__main__":

    sys.exit(main())