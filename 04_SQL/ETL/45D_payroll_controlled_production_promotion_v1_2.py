
"""
ENTERPRISE BUSINESS HEALTH INTELLIGENCE
================================================================
Script: 45D_payroll_controlled_production_promotion.py
Version: 1.2

Purpose:
    Controlled promotion of 26 validated payroll analytical views
    into the enterprise production SQLite database.

Prerequisite:
    Accepted Script 45C3 version 1.2.

Protection:
    Verified production backup.
    Transactional SQL promotion.
    Source data preservation.
    Existing enterprise view preservation.
    Development database preservation.

Dependencies:
    Python standard library only.
================================================================
"""

from pathlib import Path
from datetime import datetime
from itertools import zip_longest
import csv
import hashlib
import json
import math
import re
import shutil
import sqlite3
import time
import traceback

# ==============================================================
# 1. PROJECT CONFIGURATION
# ==============================================================

ROOT = Path(
    r"D:\Academic\Project\Enterprise_Business_Health_Intelligence"
)

DB = ROOT / "04_SQL" / "Database"
DEV = DB / "Development"
BACKUPS = DB / "Backups"

PRODUCTION = DB / "enterprise_business_health.db"

PREVIOUS_RUN = "20261213_064246_607109"

PREVIOUS_ARCHIVE = (
    BACKUPS
    / "Payroll_SQL_Design_Review_Runs"
    / PREVIOUS_RUN
)

PREVIOUS_SUMMARY = (
    PREVIOUS_ARCHIVE
    / "984_payroll_sql_design_review_summary.json"
)

PREVIOUS_SHA256 = (
    "2E5F034C52F486081838964C9B34DB082"
    "709272AC46AE4FA3C093F7F9A29EB63"
)

CANDIDATE = (
    PREVIOUS_ARCHIVE
    / "enterprise_business_health_payroll_remediated.db"
)

CANDIDATE_SHA256 = (
    "5C917598BEF76C1843D493A463AAD2D"
    "011C3BD9D85E431CF87EC28274D78A675"
)

DEVELOPMENT_ARCHIVE = (
    BACKUPS
    / "Payroll_SQL_Development_Runs"
    / "20261213_052601_926870"
)

GRAIN_FILE = (
    DEVELOPMENT_ARCHIVE
    / "944_payroll_development_grains.csv"
)

GRAIN_SHA256 = (
    "4BEA60989E2830B01B28DEFF41219BF2"
    "C29733E50900667B83FE2C5FC470A8D9"
)

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

ARCHIVE = (
    BACKUPS
    / "Payroll_Production_Promotion_Runs"
    / RUN_ID
)

PRODUCTION_BACKUP = (
    ARCHIVE
    / "enterprise_business_health_before_payroll.db"
)

ABS_TOL = 1e-6
REL_TOL = 1e-12

EXPECTED_TABLES = 85
EXPECTED_SOURCE_ROWS = 2270350

EXPECTED_EXISTING_VIEWS = 122
EXPECTED_PAYROLL_VIEWS = 26
EXPECTED_ENTERPRISE_VIEWS = 148

EXPECTED_PAYROLL_COLUMNS = 278
EXPECTED_PAYROLL_ROWS = 471887
EXPECTED_PAYROLL_CELLS = 5237139
EXPECTED_PAYROLL_NULLS = 467537

EXPECTED_EXISTING_ROWS = 3107244
EXPECTED_EXISTING_CELLS = 57508607

EXPECTED_ENTERPRISE_ROWS = 3579131
EXPECTED_ENTERPRISE_CELLS = 62745746

# ==============================================================
# 2. PROTECTED DATABASE REGISTRY
# ==============================================================

DATABASES = {
    "Production": PRODUCTION,

    "Finance Development":
        DEV / "enterprise_business_health_dev.db",

    "Sales Development":
        DEV / "enterprise_business_health_sales_dev.db",

    "Procurement Development":
        DEV / "enterprise_business_health_procurement_dev.db",

    "Manufacturing Development":
        DEV / "enterprise_business_health_manufacturing_dev.db",

    "Inventory Development":
        DEV / "enterprise_business_health_inventory_dev.db",

    "HR Development":
        DEV / "enterprise_business_health_hr_dev.db",

    "Payroll Development":
        DEV / "enterprise_business_health_payroll_dev.db",
}

CONTROLS = []
EVENTS = []
EVIDENCE = []
PRESERVATION = []
SOURCE_COMPARISONS = []
PAYROLL_COMPARISONS = []
EXISTING_VIEW_COMPARISONS = []
VIEW_INVENTORY = []
GOVERNANCE = []

BEFORE = {}
EVIDENCE_BEFORE = {}

# ==============================================================
# 3. GENERAL UTILITIES
# ==============================================================

def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as handle:

        for block in iter(
            lambda: handle.read(1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest().upper()

def log(message):

    stamp = datetime.now().strftime("%H:%M:%S")

    print(
        f"[{stamp}] {message}",
        flush=True
    )

    EVENTS.append({
        "Time": stamp,
        "Event": message,
    })

def control(name, expected, actual, fatal=True):

    passed = expected == actual

    CONTROLS.append({
        "Control_ID": len(CONTROLS) + 1,
        "Control": name,
        "Expected": expected,
        "Actual": actual,
        "Status": "PASS" if passed else "FAIL",
    })

    if not passed and fatal:

        raise RuntimeError(
            f"Control failed: {name}; "
            f"Expected={expected}; Actual={actual}"
        )

    return passed

def identifier(name):

    return '"' + name.replace('"', '""') + '"'

def scalar(connection, sql):

    return connection.execute(sql).fetchone()[0]

def readonly(path):

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=30,
    )

    connection.execute(
        "PRAGMA query_only = ON"
    )

    return connection

def read_csv(path):

    # Historical validation reports may contain large
    # SQL definitions and serialized validation evidence.
    # Increase the parser limit without changing data.

    previous_limit = csv.field_size_limit()

    try:

        csv.field_size_limit(
            max(
                previous_limit,
                64 * 1024 * 1024,
            )
        )

        with path.open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as handle:

            return list(csv.DictReader(handle))

    finally:

        csv.field_size_limit(previous_limit)

def write_csv(path, rows):

    if not rows:

        path.write_text(
            "No_Records\n",
            encoding="utf-8-sig",
        )

        return

    fields = list(rows[0])

    for row in rows:

        for field in row:

            if field not in fields:
                fields.append(field)

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=fields,
        )

        writer.writeheader()
        writer.writerows(rows)

def write_json(path, value):

    path.write_text(
        json.dumps(
            value,
            indent=2,
            ensure_ascii=False,
            default=str,
        ),
        encoding="utf-8",
    )

def authenticate(path, expected):

    control(
        f"Evidence exists: {path.name}",
        True,
        path.is_file(),
    )

    actual = sha256(path)

    control(
        f"Evidence SHA256: {path.name}",
        expected,
        actual,
    )

    EVIDENCE_BEFORE[path] = actual

    EVIDENCE.append({
        "File": path.name,
        "Expected_SHA256": expected,
        "Actual_SHA256": actual,
        "Verified": True,
    })

def check_sidecars(path):

    for suffix in ("-wal", "-journal", "-shm"):

        control(
            f"No active sidecar: {path.name}{suffix}",
            False,
            Path(str(path) + suffix).exists(),
        )

# ==============================================================
# 4. SQL TOKEN NORMALIZATION
# ==============================================================

def normalized_sql(sql):

    pattern = re.compile(
        r"(?P<SPACE>\s+)"
        r"|(?P<LINE_COMMENT>--[^\r\n]*)"
        r"|(?P<BLOCK_COMMENT>/\*[\s\S]*?\*/)"
        r"|(?P<STRING>'(?:''|[^'])*')"
        r'|(?P<QUOTED_IDENTIFIER>"(?:""|[^"])*")'
        r"|(?P<BACKTICK>`(?:``|[^`])*`)"
        r"|(?P<BRACKET>\[[^\]]*\])"
        r"|(?P<NUMBER>"
        r"0[xX][0-9A-Fa-f]+"
        r"|(?:\d+(?:\.\d*)?|\.\d+)"
        r"(?:[eE][+-]?\d+)?"
        r")"
        r"|(?P<WORD>[A-Za-z_\u0080-\uffff]"
        r"[A-Za-z0-9_$\u0080-\uffff]*)"
        r"|(?P<OPERATOR>->>|->|<=|>=|<>|!=|==|\|\||<<|>>)"
        r"|(?P<PUNCTUATION>[(),.;+\-*/%<>=~&|?:@#$])"
    )

    tokens = []
    position = 0

    while position < len(sql):

        if sql.startswith("/*", position):

            if sql.find("*/", position + 2) == -1:

                raise ValueError(
                    "Unterminated SQL block comment"
                )

        match = pattern.match(sql, position)

        if match is None:

            raise ValueError(
                f"Unrecognized SQL token at {position}"
            )

        kind = match.lastgroup

        if kind not in {
            "SPACE",
            "LINE_COMMENT",
            "BLOCK_COMMENT",
        }:

            tokens.append(
                (kind, match.group())
            )

        position = match.end()

    if tokens and tokens[-1] == (
        "PUNCTUATION", ";"
    ):
        tokens.pop()

    return tuple(tokens)

# ==============================================================
# 5. HISTORICAL EVIDENCE AUTHENTICATION
# ==============================================================

def verify_history():

    authenticate(
        PREVIOUS_SUMMARY,
        PREVIOUS_SHA256,
    )

    summary = json.loads(
        PREVIOUS_SUMMARY.read_text(
            encoding="utf-8-sig"
        )
    )

    required = {
        "Run_ID": PREVIOUS_RUN,
        "Script": "45C3",
        "Script_Version": "1.2",
        "Historical_Evidence_Files_Verified": 48,
        "Controls_Assessed": 605,
        "Controls_Passed": 605,
        "Controls_Failed": 0,
        "Original_Payroll_Views": 26,
        "SQL_Definitions_Modified": 9,
        "SQL_Definitions_Unmodified": 17,
        "Synthetic_Tests_Assessed": 21,
        "Synthetic_Tests_Passed": 21,
        "Synthetic_Tests_Failed": 0,
        "Regression_Views": 26,
        "Regression_Columns": 278,
        "Regression_Rows": 471887,
        "Regression_Cell_Comparisons": 5237139,
        "Regression_Cell_Differences": 0,
        "Regression_Original_NULLs": 467537,
        "Regression_Candidate_NULLs": 467537,
        "Source_Tables_Compared": 85,
        "Source_Rows_Compared": 2270350,
        "Source_Row_Differences": 0,
        "Commission_Overlap_Definitions_Assessed": 6,
        "All_Protected_Databases_Unchanged": True,
        "Remediation_Database_Created": True,
        "Remediation_Database_SHA256": CANDIDATE_SHA256,
        "Remediation_Candidate_Accepted": True,
        "Source_Data_Modifications": 0,
        "Original_SQL_Definition_Modifications": 0,
        "SQL_Design_Remediation_Passed": True,
        "Ready_For_Design_Acceptance_Review": True,
        "Ready_For_Script_45D": False,
        "Production_Database_Promoted": False,
        "Execution_Error": None,
    }

    for field, expected in required.items():

        control(
            f"45C3 prerequisite: {field}",
            expected,
            summary.get(field),
        )

    reports = summary["Report_SHA256"]

    control(
        "Historical supporting report count",
        12,
        len(reports),
    )

    for filename, fingerprint in reports.items():

        control(
            "Safe historical filename",
            filename,
            Path(filename).name,
        )

        authenticate(
            PREVIOUS_ARCHIVE / filename,
            fingerprint,
        )

    controls = read_csv(
        PREVIOUS_ARCHIVE
        / "982_payroll_design_controls.csv"
    )

    control(
        "Historical control records",
        605,
        len(controls),
    )

    control(
        "Historical failed controls",
        0,
        sum(
            row["Status"] != "PASS"
            for row in controls
        ),
    )

    tests = read_csv(
        PREVIOUS_ARCHIVE
        / "976_payroll_synthetic_tests.csv"
    )

    control(
        "Historical synthetic tests",
        21,
        len(tests),
    )

    control(
        "Historical synthetic failures",
        0,
        sum(
            row["Status"] != "PASS"
            for row in tests
        ),
    )

    authenticate(
        GRAIN_FILE,
        GRAIN_SHA256,
    )

    return summary

# ==============================================================
# 6. DATABASE FINGERPRINT PROTECTION
# ==============================================================

def prepare_production_journal():
    """Clear only the authenticated, previously tested journal state."""
    baseline = "737345E8B2F1A6685F23FF4D57F574AC5841D01B719162131EBF794A8634E0E1"
    journal_hash = "47FC0A00F1C73D9886DFCBA171C7DDE6218E7EC9F1D92B8DC5A2CFBBB794B812"
    journal = Path(str(PRODUCTION) + "-journal")
    def inventory():
        return [suffix for suffix in ("-wal", "-journal", "-shm")
                if Path(str(PRODUCTION) + suffix).exists()]
    control("Production baseline before journal assessment", baseline, sha256(PRODUCTION))
    present = inventory()
    if not present:
        log("Production sidecar free; no clearance necessary")
        return
    control("Only rollback journal present", ["-journal"], present)
    actual = sha256(journal)
    log(f"Detected journal: size={journal.stat().st_size}; SHA256={actual}")
    control("Previously authenticated journal fingerprint", journal_hash, actual)
    evidence = BACKUPS / "Payroll_Production_Journal_Clearance_Runs" / "20261213_081734_044468" / "production_journal_clearance_summary.json"
    authenticate(evidence, "E08937F3D66443D94CA58F28D116474A7722D27935DFD4A77189F30655AF250A")
    report = json.loads(evidence.read_text(encoding="utf-8-sig"))
    control("Prior clearance accepted", True, report.get("Production_Clearance_Passed"))
    control("Prior clearance controls passed", 20, report.get("Controls_Passed"))
    control("Prior clearance failures", 0, report.get("Controls_Failed"))
    control("Explicit clearance authorization", "AUTHORIZE", input("Close all other database applications. Type AUTHORIZE: ").strip())
    folder = ARCHIVE / "Journal_Preflight_Evidence"
    folder.mkdir(exist_ok=False)
    db_copy = folder / PRODUCTION.name
    j_copy = folder / journal.name
    shutil.copy2(PRODUCTION, db_copy)
    shutil.copy2(journal, j_copy)
    control("Journal preflight database backup", baseline, sha256(db_copy))
    control("Journal preflight journal backup", journal_hash, sha256(j_copy))
    connection = sqlite3.connect(PRODUCTION.resolve().as_uri() + "?mode=rw", uri=True, timeout=5, isolation_level=None)
    try:
        control("Clearance journal mode", "delete", scalar(connection, "PRAGMA journal_mode").lower())
        connection.execute("BEGIN EXCLUSIVE")
        try:
            control("Clearance exclusive transaction", True, connection.in_transaction)
            control("Locked production baseline", baseline, sha256(PRODUCTION))
            control("Locked journal baseline", journal_hash, sha256(journal))
            control("Locked sidecar inventory", ["-journal"], inventory())
            check_integrity(connection, "Clearance preflight")
            control("Clearance source tables", EXPECTED_TABLES, len(source_tables(connection)))
            control("Clearance source rows", EXPECTED_SOURCE_ROWS, sum(scalar(connection, "SELECT count(*) FROM " + identifier(t)) for t in source_tables(connection)))
            control("Clearance existing views", EXPECTED_EXISTING_VIEWS, len(view_registry(connection)))
            control("Clearance probe absent", 0, scalar(connection, "SELECT count(*) FROM sqlite_master WHERE name='__isolated_clearance_probe__'"))
            connection.execute('CREATE TABLE "__isolated_clearance_probe__" (id INTEGER)')
        finally:
            if connection.in_transaction:
                connection.rollback()
        control("Clearance rollback completed", False, connection.in_transaction)
        control("Clearance probe removed", 0, scalar(connection, "SELECT count(*) FROM sqlite_master WHERE name='__isolated_clearance_probe__'"))
        check_integrity(connection, "Clearance after rollback")
    finally:
        connection.close()
    control("Clearance exact database preservation", baseline, sha256(PRODUCTION))
    control("Clearance sidecars absent", [], inventory())
    control("Clearance database evidence preserved", baseline, sha256(db_copy))
    control("Clearance journal evidence preserved", journal_hash, sha256(j_copy))


def protect_databases():

    historical = read_csv(
        PREVIOUS_ARCHIVE
        / "981_payroll_design_database_preservation.csv"
    )

    expected = {
        row["Database"]: row["After_SHA256"]
        for row in historical
    }

    control(
        "Historical database registry",
        set(DATABASES),
        set(expected),
    )

    for name, path in DATABASES.items():

        control(
            f"Database exists: {name}",
            True,
            path.is_file(),
        )

        check_sidecars(path)

        actual = sha256(path)

        BEFORE[name] = actual

        control(
            f"Registered database fingerprint: {name}",
            expected[name],
            actual,
        )

    control(
        "Remediation candidate exists",
        True,
        CANDIDATE.is_file(),
    )

    check_sidecars(CANDIDATE)

    BEFORE["Remediation Candidate"] = sha256(
        CANDIDATE
    )

    control(
        "Remediation candidate fingerprint",
        CANDIDATE_SHA256,
        BEFORE["Remediation Candidate"],
    )

# ==============================================================
# 7. DATABASE STRUCTURAL UTILITIES
# ==============================================================

def view_registry(connection):

    return dict(
        connection.execute("""
            SELECT name, sql
            FROM sqlite_master
            WHERE type = 'view'
            ORDER BY name
        """)
    )

def source_schema(connection):

    return connection.execute("""
        SELECT type, name, tbl_name, sql
        FROM sqlite_master
        WHERE type IN ('table', 'index', 'trigger')
        ORDER BY type, name
    """).fetchall()

def source_tables(connection):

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

def check_integrity(connection, label):

    control(
        f"{label}: integrity check",
        [("ok",)],
        connection.execute(
            "PRAGMA integrity_check"
        ).fetchall(),
    )

    control(
        f"{label}: foreign key violations",
        0,
        len(
            connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()
        ),
    )

# ==============================================================
# 8. ACCEPTED SQL DEFINITION REGISTRY
# ==============================================================

def load_sql_definitions():

    path = (
        PREVIOUS_ARCHIVE
        / "973_payroll_remediated_sql_definitions.sql"
    )

    text = path.read_text(
        encoding="utf-8-sig"
    )

    matches = list(
        re.finditer(
            r'CREATE VIEW "(vw_payroll_[a-z_]+)" AS',
            text,
        )
    )

    definitions = {}

    for index, match in enumerate(matches):

        end = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(text)
        )

        name = match.group(1)

        control(
            f"Unique SQL definition: {name}",
            False,
            name in definitions,
        )

        definitions[name] = (
            text[match.start():end]
            .strip()
            .rstrip(";")
            .strip()
        )

    control(
        "Accepted payroll SQL definitions",
        EXPECTED_PAYROLL_VIEWS,
        len(definitions),
    )

    return definitions

def validate_candidate(
    production,
    candidate,
    definitions
):

    check_integrity(
        production,
        "Original production"
    )

    check_integrity(
        candidate,
        "Remediation candidate"
    )

    old_views = view_registry(production)
    candidate_views = view_registry(candidate)

    control(
        "Existing production view count",
        EXPECTED_EXISTING_VIEWS,
        len(old_views),
    )

    control(
        "Candidate enterprise view count",
        EXPECTED_ENTERPRISE_VIEWS,
        len(candidate_views),
    )

    control(
        "No payroll views already in production",
        0,
        sum(
            name.startswith("vw_payroll_")
            for name in old_views
        ),
    )

    candidate_payroll = {
        name: sql
        for name, sql in candidate_views.items()
        if name.startswith("vw_payroll_")
    }

    control(
        "Candidate payroll registry",
        set(definitions),
        set(candidate_payroll),
    )

    for name, sql in definitions.items():

        control(
            f"Accepted candidate SQL: {name}",
            normalized_sql(sql)
            == normalized_sql(candidate_payroll[name]),
            True,
        )

    candidate_existing = {
        name: sql
        for name, sql in candidate_views.items()
        if not name.startswith("vw_payroll_")
    }

    control(
        "Existing enterprise definitions preserved",
        True,
        old_views == candidate_existing,
    )

    control(
        "Candidate source schema agreement",
        True,
        source_schema(production)
        == source_schema(candidate),
    )

    return old_views

# ==============================================================
# 9. VERIFIED PRODUCTION BACKUP
# ==============================================================

def create_backup():

    control(
        "Backup does not already exist",
        False,
        PRODUCTION_BACKUP.exists(),
    )

    check_sidecars(PRODUCTION)

    control(
        "Production unchanged before backup",
        BEFORE["Production"],
        sha256(PRODUCTION),
    )

    shutil.copy2(
        PRODUCTION,
        PRODUCTION_BACKUP,
    )

    control(
        "Production backup fingerprint",
        BEFORE["Production"],
        sha256(PRODUCTION_BACKUP),
    )

    control(
        "Production unchanged after backup",
        BEFORE["Production"],
        sha256(PRODUCTION),
    )

    backup = readonly(PRODUCTION_BACKUP)

    try:

        check_integrity(
            backup,
            "Production backup",
        )

        control(
            "Backup existing views",
            EXPECTED_EXISTING_VIEWS,
            len(view_registry(backup)),
        )

        control(
            "Backup source and audit tables",
            EXPECTED_TABLES,
            len(source_tables(backup)),
        )

    finally:

        backup.close()

# ==============================================================
# 10. VALUE COMPARISON
# ==============================================================

def values_equal(first, second):

    if first is None or second is None:

        return first is None and second is None

    if type(first) is not type(second):

        return False

    if isinstance(first, float):

        return math.isclose(
            first,
            second,
            abs_tol=ABS_TOL,
            rel_tol=REL_TOL,
        )

    return first == second

def exact_value_equal(first, second):

    if type(first) is not type(second):

        return False

    if isinstance(first, float):

        return first.hex() == second.hex()

    return first == second

# ==============================================================
# 11. SOURCE TABLE PRESERVATION
# ==============================================================

def compare_source_tables(
    reference,
    target,
    phase
):

    control(
        f"{phase}: source schema preserved",
        True,
        source_schema(reference)
        == source_schema(target),
    )

    tables = source_tables(reference)

    control(
        f"{phase}: source table registry",
        tables,
        source_tables(target),
    )

    control(
        f"{phase}: source table count",
        EXPECTED_TABLES,
        len(tables),
    )

    total_rows = 0
    total_differences = 0

    for name in tables:

        quoted = identifier(name)

        info = reference.execute(
            f"PRAGMA table_info({quoted})"
        ).fetchall()

        primary_keys = [
            row[1]
            for row in sorted(
                info,
                key=lambda item: item[5]
            )
            if row[5] > 0
        ]

        order_columns = (
            primary_keys
            if primary_keys
            else [row[1] for row in info]
        )

        order = ", ".join(
            identifier(column)
            for column in order_columns
        )

        sql = (
            f"SELECT * FROM {quoted} "
            f"ORDER BY {order}"
        )

        rows = 0
        differences = 0

        for first, second in zip_longest(
            reference.execute(sql),
            target.execute(sql),
        ):

            rows += 1

            if first is None or second is None:

                differences += 1
                continue

            if len(first) != len(second):

                differences += 1
                continue

            if any(
                not exact_value_equal(a, b)
                for a, b in zip(first, second)
            ):

                differences += 1

        SOURCE_COMPARISONS.append({
            "Phase": phase,
            "Table": name,
            "Rows_Compared": rows,
            "Row_Differences": differences,
        })

        control(
            f"{phase}: source preservation: {name}",
            0,
            differences,
        )

        total_rows += rows
        total_differences += differences

    control(
        f"{phase}: source records compared",
        EXPECTED_SOURCE_ROWS,
        total_rows,
    )

    control(
        f"{phase}: source row differences",
        0,
        total_differences,
    )

    return total_rows

# ==============================================================
# 12. PAYROLL GRAIN REGISTRY
# ==============================================================

def load_grains():

    rows = read_csv(GRAIN_FILE)

    grains = {
        row["View"]: row["Grain"].split("|")
        for row in rows
    }

    control(
        "Registered payroll grain count",
        EXPECTED_PAYROLL_VIEWS,
        len(grains),
    )

    return grains

# ==============================================================
# 13. COMPLETE PAYROLL REGRESSION
# ==============================================================

def compare_payroll_views(
    candidate,
    production,
    definitions,
    grains
):

    historical = read_csv(
        PREVIOUS_ARCHIVE
        / "977_payroll_snapshot_regression.csv"
    )

    expected = {
        row["View"]: row
        for row in historical
    }

    control(
        "Payroll regression registry",
        set(definitions),
        set(expected),
    )

    control(
        "Payroll grain registry",
        set(definitions),
        set(grains),
    )

    for name in definitions:

        item = expected[name]
        keys = grains[name]

        order = ", ".join(
            identifier(key)
            for key in keys
        )

        sql = (
            "SELECT * FROM "
            + identifier(name)
            + " ORDER BY "
            + order
        )

        reference_cursor = candidate.execute(sql)
        target_cursor = production.execute(sql)

        reference_columns = [
            field[0]
            for field in reference_cursor.description
        ]

        target_columns = [
            field[0]
            for field in target_cursor.description
        ]

        control(
            f"Payroll schema: {name}",
            reference_columns,
            target_columns,
        )

        positions = [
            target_columns.index(key)
            for key in keys
        ]

        rows = 0
        cells = 0
        differences = 0
        reference_nulls = 0
        target_nulls = 0
        null_keys = 0
        duplicate_keys = 0

        seen = set()

        for first, second in zip_longest(
            reference_cursor,
            target_cursor,
        ):

            if first is None or second is None:

                raise RuntimeError(
                    f"Payroll row count mismatch: {name}"
                )

            first_key = tuple(
                first[index]
                for index in positions
            )

            second_key = tuple(
                second[index]
                for index in positions
            )

            if first_key != second_key:

                raise RuntimeError(
                    f"Payroll grain mismatch: {name}"
                )

            null_keys += int(
                any(
                    value is None
                    for value in second_key
                )
            )

            duplicate_keys += int(
                second_key in seen
            )

            seen.add(second_key)

            rows += 1

            for first_value, second_value in zip(
                first,
                second,
            ):

                cells += 1

                reference_nulls += int(
                    first_value is None
                )

                target_nulls += int(
                    second_value is None
                )

                differences += int(
                    not values_equal(
                        first_value,
                        second_value,
                    )
                )

        requirements = {
            "Rows": (
                int(item["Rows"]),
                rows,
            ),

            "Columns": (
                int(item["Columns"]),
                len(target_columns),
            ),

            "Cells": (
                int(item["Cell_Comparisons"]),
                cells,
            ),

            "Differences": (
                0,
                differences,
            ),

            "Reference NULLs": (
                int(item["Candidate_NULLs"]),
                reference_nulls,
            ),

            "Production NULLs": (
                int(item["Candidate_NULLs"]),
                target_nulls,
            ),

            "NULL keys": (
                0,
                null_keys,
            ),

            "Duplicate keys": (
                0,
                duplicate_keys,
            ),
        }

        for label, pair in requirements.items():

            control(
                f"{name}: {label}",
                pair[0],
                pair[1],
            )

        PAYROLL_COMPARISONS.append({
            "View": name,
            "Rows": rows,
            "Columns": len(target_columns),
            "Cell_Comparisons": cells,
            "Differences": differences,
            "Candidate_NULLs": reference_nulls,
            "Production_NULLs": target_nulls,
            "Null_Keys": null_keys,
            "Duplicate_Keys": duplicate_keys,
        })

        log(
            f"{name}: "
            f"{rows:,} rows; "
            f"{cells:,} cells; "
            f"{differences} differences"
        )

    totals = {
        "Payroll views": (
            EXPECTED_PAYROLL_VIEWS,
            len(PAYROLL_COMPARISONS),
        ),

        "Payroll columns": (
            EXPECTED_PAYROLL_COLUMNS,
            sum(
                row["Columns"]
                for row in PAYROLL_COMPARISONS
            ),
        ),

        "Payroll rows": (
            EXPECTED_PAYROLL_ROWS,
            sum(
                row["Rows"]
                for row in PAYROLL_COMPARISONS
            ),
        ),

        "Payroll cells": (
            EXPECTED_PAYROLL_CELLS,
            sum(
                row["Cell_Comparisons"]
                for row in PAYROLL_COMPARISONS
            ),
        ),

        "Payroll NULLs": (
            EXPECTED_PAYROLL_NULLS,
            sum(
                row["Production_NULLs"]
                for row in PAYROLL_COMPARISONS
            ),
        ),
    }

    for label, pair in totals.items():

        control(
            label,
            pair[0],
            pair[1],
        )

# ==============================================================
# 14. EXISTING ENTERPRISE VIEW PRESERVATION
# ==============================================================

def compare_existing_views(
    backup,
    production,
    old_views
):

    for name in sorted(old_views):

        quoted = identifier(name)

        reference_cursor = backup.execute(
            f"SELECT * FROM {quoted} LIMIT 0"
        )

        target_cursor = production.execute(
            f"SELECT * FROM {quoted} LIMIT 0"
        )

        columns = [
            field[0]
            for field in reference_cursor.description
        ]

        target_columns = [
            field[0]
            for field in target_cursor.description
        ]

        control(
            f"Existing view schema: {name}",
            columns,
            target_columns,
        )

        # Compare complete row multisets using deterministic
        # ordering across every output column.

        order = ", ".join(
            str(index + 1)
            for index in range(len(columns))
        )

        sql = (
            f"SELECT * FROM {quoted} "
            f"ORDER BY {order}"
        )

        rows = 0
        cells = 0
        differences = 0
        original_nulls = 0
        production_nulls = 0

        for first, second in zip_longest(
            backup.execute(sql),
            production.execute(sql),
        ):

            if first is None or second is None:

                raise RuntimeError(
                    f"Existing view row mismatch: {name}"
                )

            rows += 1

            for a, b in zip(first, second):

                cells += 1

                original_nulls += int(a is None)
                production_nulls += int(b is None)

                differences += int(
                    not values_equal(a, b)
                )

        control(
            f"Existing view differences: {name}",
            0,
            differences,
        )

        control(
            f"Existing view NULL preservation: {name}",
            original_nulls,
            production_nulls,
        )

        EXISTING_VIEW_COMPARISONS.append({
            "View": name,
            "Rows": rows,
            "Columns": len(columns),
            "Cell_Comparisons": cells,
            "Differences": differences,
            "Original_NULLs": original_nulls,
            "Production_NULLs": production_nulls,
        })

        log(
            f"Preserved {name}: "
            f"{rows:,} rows; "
            f"{differences} differences"
        )

    control(
        "Existing enterprise views compared",
        EXPECTED_EXISTING_VIEWS,
        len(EXISTING_VIEW_COMPARISONS),
    )

    control(
        "Existing enterprise rows compared",
        EXPECTED_EXISTING_ROWS,
        sum(
            row["Rows"]
            for row in EXISTING_VIEW_COMPARISONS
        ),
    )

    control(
        "Existing enterprise cells compared",
        EXPECTED_EXISTING_CELLS,
        sum(
            row["Cell_Comparisons"]
            for row in EXISTING_VIEW_COMPARISONS
        ),
    )

# ==============================================================
# 15. CONTROLLED SQL PROMOTION
# ==============================================================

def promote_views(
    production,
    definitions
):

    for name, sql in definitions.items():

        control(
            f"New payroll view available: {name}",
            False,
            name in view_registry(production),
        )

        # Execute exactly one authenticated CREATE VIEW
        # statement. Do not use executescript(), which can
        # interfere with transaction boundaries.

        production.execute(sql)

        log(
            f"Created payroll view: {name}"
        )

    control(
        "Production transaction remains active",
        True,
        production.in_transaction,
    )

# ==============================================================
# 16. FINAL ENTERPRISE STRUCTURE
# ==============================================================

def validate_enterprise(
    production,
    old_views,
    definitions
):

    actual = view_registry(production)

    expected_names = (
        set(old_views)
        | set(definitions)
    )

    control(
        "Final enterprise view registry",
        expected_names,
        set(actual),
    )

    control(
        "Final enterprise view count",
        EXPECTED_ENTERPRISE_VIEWS,
        len(actual),
    )

    for name, sql in old_views.items():

        control(
            f"Existing SQL preserved: {name}",
            True,
            sql == actual[name],
        )

    for name, sql in definitions.items():

        control(
            f"Promoted SQL agreement: {name}",
            True,
            normalized_sql(sql)
            == normalized_sql(actual[name]),
        )

    for row in EXISTING_VIEW_COMPARISONS:

        VIEW_INVENTORY.append({
            "View": row["View"],
            "Classification": "Existing Enterprise",
            "Rows": row["Rows"],
            "Columns": row["Columns"],
            "Cells": row["Cell_Comparisons"],
        })

    for row in PAYROLL_COMPARISONS:

        VIEW_INVENTORY.append({
            "View": row["View"],
            "Classification": "Payroll",
            "Rows": row["Rows"],
            "Columns": row["Columns"],
            "Cells": row["Cell_Comparisons"],
        })

    control(
        "Final enterprise inventory",
        EXPECTED_ENTERPRISE_VIEWS,
        len(VIEW_INVENTORY),
    )

    control(
        "Final enterprise analytical rows",
        EXPECTED_ENTERPRISE_ROWS,
        sum(
            row["Rows"]
            for row in VIEW_INVENTORY
        ),
    )

    control(
        "Final enterprise analytical cells",
        EXPECTED_ENTERPRISE_CELLS,
        sum(
            row["Cells"]
            for row in VIEW_INVENTORY
        ),
    )

    check_integrity(
        production,
        "Promoted production",
    )

# ==============================================================
# 17. PROTECTED FILE PRESERVATION
# ==============================================================

def verify_protected_files(
    phase,
    include_production=False,
    fatal=True
):

    paths = dict(DATABASES)

    paths["Remediation Candidate"] = CANDIDATE

    for name, path in paths.items():

        if (
            name == "Production"
            and not include_production
        ):
            continue

        before = BEFORE.get(name)

        after = (
            sha256(path)
            if path.is_file()
            else None
        )

        unchanged = (
            before is not None
            and before == after
        )

        PRESERVATION.append({
            "Phase": phase,
            "Database": name,
            "Before_SHA256": before,
            "After_SHA256": after,
            "Unchanged": unchanged,
        })

        control(
            f"{phase}: protected database: {name}",
            True,
            unchanged,
            fatal=fatal,
        )

    for path, expected in EVIDENCE_BEFORE.items():

        actual = (
            sha256(path)
            if path.is_file()
            else None
        )

        control(
            f"{phase}: evidence preserved: {path.name}",
            expected,
            actual,
            fatal=fatal,
        )

    if PRODUCTION_BACKUP.is_file():

        control(
            f"{phase}: production backup preserved",
            BEFORE.get("Production"),
            sha256(PRODUCTION_BACKUP),
            fatal=fatal,
        )

# ==============================================================
# 18. GOVERNANCE REGISTER
# ==============================================================

def register_governance(committed):

    rules = {
        "Technical production promotion committed":
            committed,

        "Source data modification authorized":
            False,

        "Existing enterprise SQL modification authorized":
            False,

        "Currency confirmed":
            False,

        "Monetary unit confirmed":
            False,

        "Full monetary precision certified":
            False,

        "Final aggregation certified":
            False,

        "Payroll rounding policy approved":
            False,

        "Overtime policy approved":
            False,

        "Actual payment amount certified":
            False,

        "Payroll to finance reconciled":
            False,

        "Historical commission algorithm confirmed":
            False,

        "Commission payroll overlap resolved":
            False,

        "Actual duplicate compensation confirmed":
            False,

        "Historical payroll completeness confirmed":
            False,

        "Monthly accounting basis approved":
            False,

        "Statutory payroll compliance certified":
            False,

        "Operating system permissions verified":
            False,

        "Employee compensation publication approved":
            False,

        "Employee personal data publication approved":
            False,

        "Business KPI certification completed":
            False,

        "Business approval completed":
            False,

        "Public release approved":
            False,
    }

    for rule, status in rules.items():

        GOVERNANCE.append({
            "Governance_Rule": rule,
            "Status": status,
        })

# ==============================================================
# 19. EXECUTION CONTROLLER
# ==============================================================

def main():

    started = time.perf_counter()

    ARCHIVE.mkdir(
        parents=True,
        exist_ok=False,
    )

    production = None
    candidate = None
    backup = None

    error = None
    committed = False
    rollback_attempted = False
    rollback_completed = False
    backup_created = False
    post_commit_verified = False

    print("=" * 78)
    print("PAYROLL CONTROLLED PRODUCTION PROMOTION")
    print("=" * 78)
    print(f"Run ID: {RUN_ID}")
    print("Version: 1.2")
    print("Source data modification: PROHIBITED")
    print("Existing enterprise SQL modification: PROHIBITED")
    print("=" * 78)

    try:

        log("[1/12] Authenticating accepted evidence")

        verify_history()

        log("[2/12] Protecting database fingerprints")

        prepare_production_journal()
        protect_databases()

        log("[3/12] Loading accepted payroll SQL")

        definitions = load_sql_definitions()
        grains = load_grains()

        log("[4/12] Validating remediation candidate")

        production = readonly(PRODUCTION)
        candidate = readonly(CANDIDATE)

        old_views = validate_candidate(
            production,
            candidate,
            definitions,
        )

        log("[5/12] Comparing candidate source records")

        compare_source_tables(
            production,
            candidate,
            "Candidate Preflight",
        )

        production.close()
        production = None

        log("[6/12] Creating verified production backup")

        create_backup()
        backup_created = True

        backup = readonly(PRODUCTION_BACKUP)

        # Open the existing database only. Do not permit
        # SQLite to silently create a replacement database.

        production = sqlite3.connect(
            PRODUCTION.resolve().as_uri() + "?mode=rw",
            uri=True,
            timeout=30,
            isolation_level=None,
        )

        production.execute(
            "PRAGMA foreign_keys = ON"
        )

        control(
            "Foreign key enforcement enabled",
            1,
            scalar(
                production,
                "PRAGMA foreign_keys"
            ),
        )

        control(
            "Production journal mode",
            "delete",
            scalar(
                production,
                "PRAGMA journal_mode"
            ).lower(),
        )

        production.execute(
            "PRAGMA synchronous = FULL"
        )

        log("[7/12] Starting controlled promotion transaction")

        production.execute(
            "BEGIN EXCLUSIVE"
        )

        control(
            "Exclusive transaction active",
            True,
            production.in_transaction,
        )

        control(
            "Production fingerprint before SQL changes",
            BEFORE["Production"],
            sha256(PRODUCTION),
        )

        control(
            "Production view registry before promotion",
            True,
            old_views == view_registry(production),
        )

        check_sidecars(PRODUCTION)

        promote_views(
            production,
            definitions,
        )

        log("[8/12] Validating all promoted payroll cells")

        compare_payroll_views(
            candidate,
            production,
            definitions,
            grains,
        )

        log("[9/12] Verifying existing enterprise views")

        compare_existing_views(
            backup,
            production,
            old_views,
        )

        log("[10/12] Verifying source and audit records")

        compare_source_tables(
            backup,
            production,
            "Production Precommit",
        )

        log("[11/12] Assessing final acceptance controls")

        validate_enterprise(
            production,
            old_views,
            definitions,
        )

        verify_protected_files(
            "Precommit",
            include_production=False,
        )

        control(
            "Failed precommit controls",
            0,
            sum(
                row["Status"] != "PASS"
                for row in CONTROLS
            ),
        )

        control(
            "Transaction active before commit",
            True,
            production.in_transaction,
        )

        # Persist precommit evidence before the database
        # transaction is finalized.

        write_csv(
            ARCHIVE / "precommit_controls.csv",
            CONTROLS,
        )

        write_csv(
            ARCHIVE / "precommit_payroll_regression.csv",
            PAYROLL_COMPARISONS,
        )

        write_csv(
            ARCHIVE / "precommit_enterprise_regression.csv",
            EXISTING_VIEW_COMPARISONS,
        )

        write_csv(
            ARCHIVE / "precommit_source_preservation.csv",
            SOURCE_COMPARISONS,
        )

        write_json(
            ARCHIVE / "precommit_status.json",
            {
                "Run_ID": RUN_ID,
                "All_Precommit_Controls_Passed": True,
                "Backup_SHA256": sha256(
                    PRODUCTION_BACKUP
                ),
                "Production_Commit_Completed": False,
            },
        )

        log("All precommit controls passed")

        production.commit()
        committed = True

        production.close()
        production = None

        log("Production transaction committed")

        log("[12/12] Performing postcommit verification")

        production = readonly(PRODUCTION)

        actual = view_registry(production)

        control(
            "Postcommit enterprise view count",
            EXPECTED_ENTERPRISE_VIEWS,
            len(actual),
        )

        control(
            "Postcommit source table count",
            EXPECTED_TABLES,
            len(source_tables(production)),
        )

        for name, sql in old_views.items():

            control(
                f"Postcommit existing definition: {name}",
                True,
                actual.get(name) == sql,
            )

        for name, sql in definitions.items():

            control(
                f"Postcommit payroll definition: {name}",
                True,
                name in actual
                and normalized_sql(actual[name])
                == normalized_sql(sql),
            )

        check_integrity(
            production,
            "Postcommit production",
        )

        verify_protected_files(
            "Postcommit",
            include_production=False,
        )

        post_commit_verified = True

        log("Postcommit verification completed")

    except Exception as exc:

        error = (
            f"{type(exc).__name__}: {exc}"
        )

        log(f"EXECUTION ERROR: {error}")

        if (
            production is not None
            and production.in_transaction
            and not committed
        ):

            rollback_attempted = True

            try:

                production.rollback()

                rollback_completed = (
                    not production.in_transaction
                )

                log(
                    "Uncommitted production changes "
                    "rolled back"
                )

            except Exception as rollback_error:

                log(
                    "ROLLBACK ERROR: "
                    + str(rollback_error)
                )

        (
            ARCHIVE / "execution_error.txt"
        ).write_text(
            traceback.format_exc(),
            encoding="utf-8",
        )

    finally:

        for connection in (
            production,
            candidate,
            backup,
        ):

            if connection is not None:

                try:
                    connection.close()
                except Exception:
                    pass

    # ==========================================================
    # 20. FINAL DATABASE PRESERVATION
    # ==========================================================

    log("Verifying final database fingerprints")

    if BEFORE:

        try:

            verify_protected_files(
                "Final",
                include_production=not committed,
                fatal=False,
            )

        except Exception as exc:

            if error is None:

                error = (
                    f"{type(exc).__name__}: {exc}"
                )

    production_after = (
        sha256(PRODUCTION)
        if PRODUCTION.is_file()
        else None
    )

    production_before = BEFORE.get(
        "Production"
    )

    production_changed = (
        production_before is not None
        and production_after != production_before
    )

    PRESERVATION.append({
        "Phase": "Final Production",
        "Database": "Production",
        "Before_SHA256": production_before,
        "After_SHA256": production_after,
        "Unchanged": not production_changed,
    })

    if committed:

        for suffix in ("-wal", "-journal", "-shm"):
            control(f"Final production sidecar absent: {suffix}", False, Path(str(PRODUCTION) + suffix).exists(), fatal=False)

        control(
            "Production fingerprint changed after promotion",
            True,
            production_changed,
            fatal=False,
        )

    elif production_before is not None:

        control(
            "Uncommitted production fingerprint preserved",
            production_before,
            production_after,
            fatal=False,
        )

    final_protected = [
        row
        for row in PRESERVATION
        if row["Phase"] == "Final"
        and row["Database"] != "Production"
    ]

    protected_unchanged = (
        len(final_protected) == 8
        and all(
            row["Unchanged"]
            for row in final_protected
        )
    )

    control(
        "All seven development databases and candidate preserved",
        True,
        protected_unchanged,
        fatal=False,
    )

    register_governance(committed)

    # ==========================================================
    # 21. REPORT GENERATION
    # ==========================================================

    reports = {
        "985_payroll_promotion_evidence.csv":
            EVIDENCE,

        "986_payroll_promotion_payroll_regression.csv":
            PAYROLL_COMPARISONS,

        "987_payroll_promotion_enterprise_regression.csv":
            EXISTING_VIEW_COMPARISONS,

        "988_payroll_promotion_source_preservation.csv":
            SOURCE_COMPARISONS,

        "989_payroll_promotion_view_inventory.csv":
            VIEW_INVENTORY,

        "990_payroll_promotion_database_preservation.csv":
            PRESERVATION,

        "991_payroll_promotion_governance.csv":
            GOVERNANCE,

        "992_payroll_promotion_controls.csv":
            CONTROLS,

        "993_payroll_promotion_events.csv":
            EVENTS,
    }

    report_hashes = {}

    for filename, rows in reports.items():

        path = ARCHIVE / filename

        write_csv(path, rows)

        report_hashes[filename] = sha256(path)

    supporting_reports_verified = all(
        sha256(ARCHIVE / filename) == fingerprint
        for filename, fingerprint in report_hashes.items()
    )

    failed_controls = sum(
        row["Status"] != "PASS"
        for row in CONTROLS
    )

    promotion_passed = (
        committed
        and post_commit_verified
        and backup_created
        and protected_unchanged
        and production_changed
        and supporting_reports_verified
        and failed_controls == 0
        and error is None
    )

    recovery_required = (
        (committed and not promotion_passed)
        or (
            not committed
            and production_changed
        )
    )

    summary = {
        "Run_ID": RUN_ID,
        "Script": "45D",
        "Script_Version": "1.2",

        "Previous_Run_ID": PREVIOUS_RUN,
        "Previous_Summary_SHA256": PREVIOUS_SHA256,

        "Historical_Evidence_Files_Verified":
            len(EVIDENCE),

        "Controls_Assessed":
            len(CONTROLS),

        "Controls_Passed":
            len(CONTROLS) - failed_controls,

        "Controls_Failed":
            failed_controls,

        "Production_Backup_Created":
            backup_created,

        "Production_Backup_Path":
            str(PRODUCTION_BACKUP),

        "Production_Backup_SHA256":
            (
                sha256(PRODUCTION_BACKUP)
                if PRODUCTION_BACKUP.is_file()
                else None
            ),

        "Remediation_Candidate_SHA256":
            BEFORE.get("Remediation Candidate"),

        "Payroll_Views_Validated":
            len(PAYROLL_COMPARISONS),

        "Payroll_Columns_Validated":
            sum(
                row["Columns"]
                for row in PAYROLL_COMPARISONS
            ),

        "Payroll_Rows_Compared":
            sum(
                row["Rows"]
                for row in PAYROLL_COMPARISONS
            ),

        "Payroll_Cell_Comparisons":
            sum(
                row["Cell_Comparisons"]
                for row in PAYROLL_COMPARISONS
            ),

        "Payroll_Cell_Differences":
            sum(
                row["Differences"]
                for row in PAYROLL_COMPARISONS
            ),

        "Payroll_Production_NULLs":
            sum(
                row["Production_NULLs"]
                for row in PAYROLL_COMPARISONS
            ),

        "Existing_Enterprise_Views_Compared":
            len(EXISTING_VIEW_COMPARISONS),

        "Existing_Enterprise_Rows_Compared":
            sum(
                row["Rows"]
                for row in EXISTING_VIEW_COMPARISONS
            ),

        "Existing_Enterprise_Cell_Comparisons":
            sum(
                row["Cell_Comparisons"]
                for row in EXISTING_VIEW_COMPARISONS
            ),

        "Existing_Enterprise_Cell_Differences":
            sum(
                row["Differences"]
                for row in EXISTING_VIEW_COMPARISONS
            ),

        "Candidate_Source_Tables_Compared":
            sum(
                row["Phase"] == "Candidate Preflight"
                for row in SOURCE_COMPARISONS
            ),

        "Production_Source_Tables_Compared":
            sum(
                row["Phase"] == "Production Precommit"
                for row in SOURCE_COMPARISONS
            ),

        "Production_Source_Rows_Compared":
            sum(
                row["Rows_Compared"]
                for row in SOURCE_COMPARISONS
                if row["Phase"] == "Production Precommit"
            ),

        "Source_Row_Differences":
            sum(
                row["Row_Differences"]
                for row in SOURCE_COMPARISONS
            ),

        "Enterprise_Views_Validated":
            len(VIEW_INVENTORY),

        "Enterprise_Analytical_Rows":
            sum(
                row["Rows"]
                for row in VIEW_INVENTORY
            ),

        "Enterprise_Analytical_Cells":
            sum(
                row["Cells"]
                for row in VIEW_INVENTORY
            ),

        "Protected_Development_And_Candidate_Databases":
            len(final_protected),

        "All_Development_And_Candidate_Databases_Unchanged":
            protected_unchanged,

        "Production_Before_SHA256":
            production_before,

        "Production_After_SHA256":
            production_after,

        "Production_Fingerprint_Changed":
            production_changed,

        "Production_Transaction_Committed":
            committed,

        "Postcommit_Verification_Passed":
            post_commit_verified,

        "Rollback_Attempted":
            rollback_attempted,

        "Rollback_Completed":
            rollback_completed,

        "Manual_Recovery_Review_Required":
            recovery_required,

        "Source_Preservation_Validated":
            (
                sum(
                    row["Phase"] == "Production Precommit"
                    for row in SOURCE_COMPARISONS
                ) == EXPECTED_TABLES
                and all(
                    row["Row_Differences"] == 0
                    for row in SOURCE_COMPARISONS
                )
            ),

        "Employee_Compensation_Records_Exported": 0,
        "Employee_Personal_Records_Exported": 0,

        "Currency_Confirmed": False,
        "Monetary_Unit_Confirmed": False,
        "Full_Monetary_Precision_Certified": False,
        "Final_Aggregation_Certified": False,
        "Payroll_Rounding_Policy_Approved": False,
        "Overtime_Policy_Approved": False,
        "Actual_Payment_Amount_Certified": False,
        "Payroll_To_Finance_Reconciled": False,
        "Commission_Payroll_Overlap_Resolved": False,
        "Historical_Commission_Algorithm_Confirmed": False,
        "Historical_Payroll_Completeness_Confirmed": False,
        "Monthly_Accounting_Basis_Approved": False,
        "Statutory_Payroll_Compliance_Certified": False,
        "Operating_System_Permissions_Verified": False,

        "Business_KPIs_Certified": 0,
        "Business_Approval_Completed": False,
        "Public_Release_Approved": False,

        "Supporting_Reports_Verified":
            supporting_reports_verified,

        "Payroll_Production_Promotion_Passed":
            promotion_passed,

        "Production_Database_Promoted":
            committed,

        "Ready_For_Script_46":
            promotion_passed,

        "Execution_Error":
            error,

        "Execution_Time_Seconds":
            round(
                time.perf_counter() - started,
                2,
            ),

        "Run_Archive":
            str(ARCHIVE),

        "Report_SHA256":
            report_hashes,
    }

    summary_path = (
        ARCHIVE
        / "994_payroll_production_promotion_summary.json"
    )

    write_json(
        summary_path,
        summary,
    )

    # ==========================================================
    # 22. FINAL EXECUTION SUMMARY
    # ==========================================================

    print()
    print("=" * 78)
    print("PAYROLL PRODUCTION PROMOTION COMPLETION")
    print("=" * 78)

    for field, value in summary.items():

        if field == "Report_SHA256":
            continue

        label = field.replace("_", " ")

        print(f"{label}: {value}")

    print()
    print(
        "Summary SHA256:",
        sha256(summary_path),
    )

    print("=" * 78)
    print("FINAL SUMMARY JSON")

    print(
        json.dumps(
            summary,
            indent=2,
            default=str,
        )
    )

    print("=" * 78)

    if promotion_passed:

        print(
            "PAYROLL PRODUCTION PROMOTION PASSED."
        )

        print(
            "ALL 148 ENTERPRISE VIEWS VALIDATED."
        )

        print(
            "READY FOR SCRIPT 46."
        )

        print(
            "BUSINESS KPI CERTIFICATION REMAINS PENDING."
        )

    elif recovery_required:

        print(
            "PRODUCTION RECOVERY REVIEW REQUIRED."
        )

        print(
            "DO NOT RERUN THIS SCRIPT."
        )

        print(
            "PRESERVE THE VERIFIED PRODUCTION BACKUP."
        )

        print(
            "DO NOT PROCEED TO SCRIPT 46."
        )

    else:

        print(
            "PAYROLL PRODUCTION PROMOTION REQUIRES REVIEW."
        )

        print(
            "DO NOT PROCEED TO SCRIPT 46."
        )

    print("=" * 78)

    return 0 if promotion_passed else 1

# ==============================================================
# 23. PROGRAM ENTRY POINT
# ==============================================================

if __name__ == "__main__":

    raise SystemExit(main())